"""AsyncApiClient behaviour, tested offline with httpx.MockTransport (no network)."""

from __future__ import annotations

from collections.abc import Callable

import httpx
import pytest

from framework.api import (
    ApiKeyAuth,
    AsyncApiClient,
    BasicAuth,
    BearerAuth,
    OAuth2ClientCredentialsAuth,
)
from framework.config import Settings
from framework.config.settings import RetryPolicy

Handler = Callable[[httpx.Request], httpx.Response]


@pytest.fixture
def fast_settings() -> Settings:
    """Settings with no backoff, so retry tests run instantly."""
    return Settings(
        api_base_url="https://api.test",
        retry=RetryPolicy(max_attempts=3, backoff_factor=0, retry_on_status=[503]),
    )


def make_client(settings: Settings, handler: Handler, **kwargs: object) -> AsyncApiClient:
    return AsyncApiClient(
        settings=settings,
        transport=httpx.MockTransport(handler),
        **kwargs,  # type: ignore[arg-type]
    )


class Recorder:
    """A MockTransport handler that returns the given responses in order and keeps requests."""

    def __init__(self, *responses: httpx.Response) -> None:
        self.responses = list(responses)
        self.requests: list[httpx.Request] = []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        return self.responses.pop(0) if len(self.responses) > 1 else self.responses[0]


async def test_retries_until_success(fast_settings: Settings) -> None:
    handler = Recorder(httpx.Response(503), httpx.Response(503), httpx.Response(200))
    async with make_client(fast_settings, handler) as client:
        resp = await client.get("/things")

    assert resp.status_code == 200
    assert len(handler.requests) == 3


async def test_returns_last_response_when_retries_run_out(fast_settings: Settings) -> None:
    handler = Recorder(httpx.Response(503, json={"error": "down"}))
    async with make_client(fast_settings, handler) as client:
        resp = await client.get("/things")

    assert resp.status_code == 503
    assert len(handler.requests) == 3


async def test_retry_false_sends_once(fast_settings: Settings) -> None:
    handler = Recorder(httpx.Response(503))
    async with make_client(fast_settings, handler) as client:
        resp = await client.get("/things", retry=False)

    assert resp.status_code == 503
    assert len(handler.requests) == 1


async def test_status_not_in_retry_list_is_not_retried(fast_settings: Settings) -> None:
    handler = Recorder(httpx.Response(500))
    async with make_client(fast_settings, handler) as client:
        await client.get("/things")

    assert len(handler.requests) == 1


async def test_network_error_is_retried_then_raised(fast_settings: Settings) -> None:
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        raise httpx.ConnectError("boom", request=request)

    async with make_client(fast_settings, handler) as client:
        with pytest.raises(httpx.ConnectError):
            await client.get("/things")

    assert calls == 3


async def test_expected_status_message(fast_settings: Settings) -> None:
    handler = Recorder(httpx.Response(404, text="nope"))
    async with make_client(fast_settings, handler) as client:
        with pytest.raises(
            AssertionError, match=r"GET /things: expected 200, got 404\. Body: nope"
        ):
            await client.get("/things", expected_status=200)


async def test_every_request_gets_a_unique_request_id(fast_settings: Settings) -> None:
    handler = Recorder(httpx.Response(200))
    async with make_client(fast_settings, handler) as client:
        await client.get("/a")
        await client.get("/b")

    ids = [r.headers["X-Request-Id"] for r in handler.requests]
    assert len(set(ids)) == 2


@pytest.mark.parametrize(
    ("auth", "header", "value"),
    [
        (ApiKeyAuth("k1"), "X-API-Key", "k1"),
        (BearerAuth("t1"), "Authorization", "Bearer t1"),
        (BasicAuth("demo", "password123"), "Authorization", "Basic ZGVtbzpwYXNzd29yZDEyMw=="),
    ],
    ids=["api-key", "bearer", "basic"],
)
async def test_auth_header_is_added(
    fast_settings: Settings, auth: object, header: str, value: str
) -> None:
    handler = Recorder(httpx.Response(200))
    async with make_client(fast_settings, handler, auth=auth) as client:
        await client.get("/me")

    assert handler.requests[0].headers[header] == value


async def test_oauth2_fetches_token_once(fast_settings: Settings) -> None:
    token_calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal token_calls
        if request.url.path == "/oauth/token":
            token_calls += 1
            return httpx.Response(200, json={"access_token": "abc", "expires_in": 3600})
        assert request.headers["Authorization"] == "Bearer abc"
        return httpx.Response(200)

    auth = OAuth2ClientCredentialsAuth("id", "secret")
    async with make_client(fast_settings, handler, auth=auth) as client:
        await client.get("/a")
        await client.get("/b")

    assert token_calls == 1


async def test_oauth2_refreshes_expired_token(fast_settings: Settings) -> None:
    tokens = iter(["first", "second"])

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/oauth/token":
            return httpx.Response(200, json={"access_token": next(tokens), "expires_in": 3600})
        return httpx.Response(200, json={"auth": request.headers["Authorization"]})

    auth = OAuth2ClientCredentialsAuth("id", "secret")
    async with make_client(fast_settings, handler, auth=auth) as client:
        await client.get("/a")
        auth.expires_at = 0  # pretend the token expired
        resp = await client.get("/b")

    assert resp.json()["auth"] == "Bearer second"
