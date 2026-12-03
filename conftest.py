"""Shared pytest fixtures and hooks.

``api_client`` and one fixture per service live here so every test folder can use them.
Data fixtures that create and clean up records live in ``tests/api/conftest.py``.
"""

from __future__ import annotations

import os
from collections.abc import AsyncIterator
from pathlib import Path

import pytest

from framework.api import (
    ApiKeyAuth,
    AsyncApiClient,
    AuthStrategy,
    BasicAuth,
    BearerAuth,
    OAuth2ClientCredentialsAuth,
)
from framework.api.services import (
    AuthService,
    BillersService,
    BillsService,
    FilesService,
    HealthService,
    PaymentMethodsService,
    PaymentsService,
    SimulateService,
    UsersService,
)
from framework.config import Settings, get_settings
from framework.secrets import get_secret

# ---------- settings -----------------------------------------------------------------


@pytest.fixture(scope="session")
def settings() -> Settings:
    return get_settings()


# ---------- auth + client --------------------------------------------------------------


@pytest.fixture
def auth(settings: Settings) -> AuthStrategy:
    """Auth used by ``api_client``, chosen by ``AUTH_METHOD``. Override it in a module to switch."""
    match settings.auth_method:
        case "bearer":
            return BearerAuth(get_secret("bearer-token", default=settings.bearer_token))
        case "basic":
            return BasicAuth(
                settings.basic_auth_username,
                get_secret("basic-auth-password", default=settings.basic_auth_password),
            )
        case "oauth2":
            return OAuth2ClientCredentialsAuth(
                client_id=settings.oauth_client_id,
                client_secret=get_secret(
                    "oauth-client-secret", default=settings.oauth_client_secret
                ),
                token_url=settings.oauth_token_url,
            )
        case _:
            return ApiKeyAuth(
                api_key=get_secret("api-key", default=settings.api_key),
                header_name=settings.api_key_header,
            )


@pytest.fixture
async def api_client(auth: AuthStrategy) -> AsyncIterator[AsyncApiClient]:
    async with AsyncApiClient(auth=auth) as client:
        yield client


@pytest.fixture
async def anonymous_client() -> AsyncIterator[AsyncApiClient]:
    """Client without credentials, for 401 tests and public endpoints."""
    async with AsyncApiClient() as client:
        yield client


# ---------- one fixture per service -------------------------------------------------


@pytest.fixture
def health_service(api_client: AsyncApiClient) -> HealthService:
    return HealthService(api_client)


@pytest.fixture
def auth_service(api_client: AsyncApiClient) -> AuthService:
    return AuthService(api_client)


@pytest.fixture
def billers_service(api_client: AsyncApiClient) -> BillersService:
    return BillersService(api_client)


@pytest.fixture
def bills_service(api_client: AsyncApiClient) -> BillsService:
    return BillsService(api_client)


@pytest.fixture
def payments_service(api_client: AsyncApiClient) -> PaymentsService:
    return PaymentsService(api_client)


@pytest.fixture
def payment_methods_service(api_client: AsyncApiClient) -> PaymentMethodsService:
    return PaymentMethodsService(api_client)


@pytest.fixture
def users_service(api_client: AsyncApiClient) -> UsersService:
    return UsersService(api_client)


@pytest.fixture
def files_service(api_client: AsyncApiClient) -> FilesService:
    return FilesService(api_client)


@pytest.fixture
def simulate_service(api_client: AsyncApiClient) -> SimulateService:
    return SimulateService(api_client)


# ---------- hooks -----------------------------------------------------------------------


def pytest_collection_modifyitems(items: list[pytest.Item]) -> None:
    """Tag tests by folder, so ``-m api`` / ``-m unit`` always work."""
    for item in items:
        folder = Path(item.path).parent.name
        if folder in ("api", "unit"):
            item.add_marker(folder)


def pytest_sessionstart(session: pytest.Session) -> None:
    """Show the environment on the Allure report's overview page."""
    settings = get_settings()
    results_dir = Path("reports/allure-results")
    results_dir.mkdir(parents=True, exist_ok=True)
    (results_dir / "environment.properties").write_text(
        f"app_env={settings.app_env}\n"
        f"api_base_url={settings.api_base_url}\n"
        f"auth_method={settings.auth_method}\n"
        f"ci={os.getenv('CI', 'false')}\n",
        encoding="utf-8",
    )
