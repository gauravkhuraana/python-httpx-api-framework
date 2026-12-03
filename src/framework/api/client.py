"""Async HTTP client used by every service object.

On top of :class:`httpx.AsyncClient` it adds:

* pluggable auth (see :mod:`framework.api.auth`)
* an ``X-Request-Id`` header on every call, for tracing in logs
* retries on network errors and on the status codes in ``settings.retry``
* the request and response attached to the Allure report, with secrets masked
* an optional ``expected_status`` check with a readable error message
"""

from __future__ import annotations

import contextlib
import json
import logging
import uuid
from types import TracebackType
from typing import Any, Self

import allure
import httpx
from tenacity import (
    AsyncRetrying,
    RetryCallState,
    retry_if_exception_type,
    retry_if_result,
    stop_after_attempt,
    wait_exponential,
)

from ..config import Settings, get_settings
from ..utils.masking import mask_headers, mask_text, mask_url
from ..utils.timing import elapsed_ms
from .auth import AuthStrategy

log = logging.getLogger(__name__)

_MAX_BODY_CHARS = 4_000


class AsyncApiClient:
    def __init__(
        self,
        *,
        auth: AuthStrategy | None = None,
        base_url: str | None = None,
        settings: Settings | None = None,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        """``transport`` lets unit tests plug in :class:`httpx.MockTransport` (no network)."""
        self._settings = settings or get_settings()
        self._auth = auth
        self._client = httpx.AsyncClient(
            base_url=base_url or self._settings.api_base_url,
            timeout=self._settings.api_timeout_s,
            http2=transport is None,
            headers={"Accept": "application/json"},
            transport=transport,
        )

    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        await self.aclose()

    async def aclose(self) -> None:
        await self._client.aclose()

    async def request(
        self,
        method: str,
        url: str,
        *,
        expected_status: int | None = None,
        retry: bool = True,
        **kwargs: Any,
    ) -> httpx.Response:
        """Send a request.

        ``kwargs`` go straight to httpx (``params``, ``json``, ``data``, ``files``,
        ``headers``, ``cookies``, ``timeout``). Pass ``retry=False`` to test a status
        that would normally be retried, such as 503.
        """
        policy = self._settings.retry
        headers = {"X-Request-Id": str(uuid.uuid4()), **(kwargs.pop("headers", None) or {})}

        async def send_once() -> httpx.Response:
            request = self._client.build_request(method, url, headers=headers, **kwargs)
            if self._auth:
                await self._auth.apply(request, self._client)
            response = await self._client.send(request)
            log.info(
                "%s %s -> %s (%.0f ms)",
                method,
                mask_url(request.url),
                response.status_code,
                elapsed_ms(response),
            )
            _attach_to_allure(request, response)
            return response

        def log_retry(state: RetryCallState) -> None:
            outcome = state.outcome
            if outcome is None:
                reason = "unknown"
            elif outcome.failed:
                reason = repr(outcome.exception())
            else:
                reason = f"status {outcome.result().status_code}"
            log.warning(
                "%s %s: attempt %d failed (%s), retrying", method, url, state.attempt_number, reason
            )

        retrying = AsyncRetrying(
            stop=stop_after_attempt(policy.max_attempts if retry else 1),
            wait=wait_exponential(multiplier=policy.backoff_factor, max=10),
            retry=retry_if_exception_type(httpx.TransportError)
            | retry_if_result(lambda r: r.status_code in policy.retry_on_status),
            before_sleep=log_retry,
            # When retries run out, return the last response (or raise the last error)
            # instead of tenacity's RetryError, so tests see the real failure.
            retry_error_callback=lambda state: state.outcome.result(),  # type: ignore[union-attr]
        )
        response: httpx.Response = await retrying(send_once)

        if expected_status is not None and response.status_code != expected_status:
            raise AssertionError(
                f"{method} {url}: expected {expected_status}, got {response.status_code}. "
                f"Body: {response.text[:500]}"
            )
        return response

    async def get(self, url: str, **kwargs: Any) -> httpx.Response:
        return await self.request("GET", url, **kwargs)

    async def post(self, url: str, **kwargs: Any) -> httpx.Response:
        return await self.request("POST", url, **kwargs)

    async def put(self, url: str, **kwargs: Any) -> httpx.Response:
        return await self.request("PUT", url, **kwargs)

    async def patch(self, url: str, **kwargs: Any) -> httpx.Response:
        return await self.request("PATCH", url, **kwargs)

    async def delete(self, url: str, **kwargs: Any) -> httpx.Response:
        return await self.request("DELETE", url, **kwargs)

    async def head(self, url: str, **kwargs: Any) -> httpx.Response:
        return await self.request("HEAD", url, **kwargs)


def _body_text(content: bytes) -> str:
    """Pretty-print JSON when possible, then mask secrets and cut long bodies."""
    text = content.decode(errors="replace")
    with contextlib.suppress(ValueError):
        text = json.dumps(json.loads(text), indent=2, ensure_ascii=False)
    return mask_text(text)[:_MAX_BODY_CHARS]


def _format_headers(headers: httpx.Headers) -> str:
    return "\n".join(f"{k}: {v}" for k, v in mask_headers(dict(headers)).items())


def _attach_to_allure(request: httpx.Request, response: httpx.Response) -> None:
    allure.attach(
        f"{request.method} {mask_url(request.url)}\n\n"
        f"{_format_headers(request.headers)}\n\n{_body_text(request.content)}",
        name=f"{request.method} {request.url.path}",
        attachment_type=allure.attachment_type.TEXT,
    )
    took_ms = elapsed_ms(response)
    allure.attach(
        f"Status: {response.status_code}  ({took_ms:.0f} ms)\n\n"
        f"{_format_headers(response.headers)}\n\n{_body_text(response.content)}",
        name=f"Response {response.status_code}",
        attachment_type=allure.attachment_type.TEXT,
    )
