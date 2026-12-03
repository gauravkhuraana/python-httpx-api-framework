"""Authentication: every supported method, the OAuth2 token endpoint, and rejections."""

from __future__ import annotations

import pytest

from framework.api import (
    ApiKeyAuth,
    AsyncApiClient,
    AuthStrategy,
    BasicAuth,
    BearerAuth,
    OAuth2ClientCredentialsAuth,
)
from framework.api.models import TokenResponse
from framework.api.services import AuthService
from framework.config import Settings
from framework.utils import assert_error, assert_matches_model, assert_status


def _auth_for(method: str, settings: Settings) -> AuthStrategy:
    return {
        "api_key": ApiKeyAuth(settings.api_key),
        "bearer": BearerAuth(settings.bearer_token),
        "basic": BasicAuth(settings.basic_auth_username, settings.basic_auth_password),
    }[method]


@pytest.mark.smoke
@pytest.mark.parametrize("method", ["api_key", "bearer", "basic"])
async def test_each_auth_method_is_accepted(method: str, settings: Settings) -> None:
    async with AsyncApiClient(auth=_auth_for(method, settings)) as client:
        resp = await client.get("/v1/auth/me")

    assert_status(resp, 200)
    assert resp.json()["data"]["authMethod"] == method


async def test_api_key_in_query_string(
    anonymous_client: AsyncApiClient, settings: Settings
) -> None:
    resp = await anonymous_client.get("/v1/auth/me", params={"api_key": settings.api_key})

    assert_status(resp, 200)
    assert resp.json()["data"]["authMethod"] == "api_key"


@pytest.mark.contract
async def test_get_oauth_token(auth_service: AuthService, settings: Settings) -> None:
    resp = await auth_service.get_token(
        client_id=settings.oauth_client_id, client_secret=settings.oauth_client_secret
    )

    assert_status(resp, 200)
    token = assert_matches_model(resp, TokenResponse)
    assert token.access_token
    assert token.token_type.lower() == "bearer"
    assert token.expires_in > 0


async def test_oauth2_token_is_fetched_once_and_reused(settings: Settings) -> None:
    auth = OAuth2ClientCredentialsAuth(settings.oauth_client_id, settings.oauth_client_secret)
    async with AsyncApiClient(auth=auth) as client:
        first = await client.get("/v1/auth/me")
        token = auth.access_token
        second = await client.get("/v1/auth/me")

    assert first.status_code == second.status_code == 200
    assert token is not None
    assert auth.access_token == token, "token should be cached, not fetched again"


@pytest.mark.negative
async def test_missing_credentials_are_rejected(anonymous_client: AsyncApiClient) -> None:
    resp = await anonymous_client.get("/v1/billers")

    assert_error(resp, 401, "MISSING_AUTHENTICATION")


@pytest.mark.negative
async def test_wrong_api_key_is_rejected() -> None:
    async with AsyncApiClient(auth=ApiKeyAuth("wrong-key")) as client:
        resp = await client.get("/v1/billers")

    assert_error(resp, 401, "INVALID_API_KEY")


@pytest.mark.negative
async def test_oauth_token_with_wrong_secret_is_rejected(
    auth_service: AuthService, settings: Settings
) -> None:
    resp = await auth_service.get_token(
        client_id=settings.oauth_client_id, client_secret="wrong-secret"
    )

    assert_error(resp, 401, "INVALID_CLIENT")
