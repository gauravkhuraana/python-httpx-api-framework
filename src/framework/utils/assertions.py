"""Assertions with failure messages that say what went wrong without opening the report."""

from __future__ import annotations

from typing import Any

import httpx
from pydantic import BaseModel, ValidationError

from .timing import elapsed_ms


def _describe(resp: httpx.Response) -> str:
    return f"{resp.request.method} {resp.request.url.path} -> {resp.status_code}"


def assert_status(resp: httpx.Response, expected: int) -> None:
    assert resp.status_code == expected, (
        f"{_describe(resp)}, expected {expected}. Body: {resp.text[:500]}"
    )


def assert_response_time(resp: httpx.Response, max_ms: float) -> None:
    """Fail when the server took longer than ``max_ms`` (time until the response arrived)."""
    took_ms = elapsed_ms(resp)
    assert took_ms <= max_ms, f"{_describe(resp)} took {took_ms:.0f} ms, limit is {max_ms:.0f} ms"


def assert_error(resp: httpx.Response, status: int, code: str | None = None) -> dict[str, Any]:
    """Check an error response: status, ``success: false`` and optionally ``error.code``.

    Returns the ``error`` object so the test can check more fields.
    """
    assert_status(resp, status)
    body = resp.json()
    assert body.get("success") is False, f"{_describe(resp)}: expected success=false, got {body}"
    error: dict[str, Any] = body["error"]
    if code is not None:
        assert error.get("code") == code, f"{_describe(resp)}: expected {code}, got {error}"
    return error


def assert_matches_model[M: BaseModel](resp: httpx.Response, model: type[M]) -> M:
    """Validate the JSON body against a Pydantic model and return the parsed model."""
    try:
        return model.model_validate(resp.json())
    except ValidationError as exc:
        raise AssertionError(
            f"{_describe(resp)}: body does not match {model.__name__}\n{exc}"
        ) from None
