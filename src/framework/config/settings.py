"""Typed settings for the framework.

Where a value comes from (first match wins):

1. Environment variables, e.g. ``API_TIMEOUT_S=60 pytest``
2. ``.env`` file in the project root
3. ``config/<APP_ENV>.yaml``  (APP_ENV defaults to ``dev``)
4. The defaults written below
"""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from typing import Literal

from dotenv import load_dotenv
from pydantic import BaseModel
from pydantic_settings import (
    BaseSettings,
    PydanticBaseSettingsSource,
    SettingsConfigDict,
    YamlConfigSettingsSource,
)

PROJECT_ROOT = Path(__file__).resolve().parents[3]
CONFIG_DIR = PROJECT_ROOT / "config"


class RetryPolicy(BaseModel):
    """Retry behaviour for API calls (network errors and the status codes below)."""

    max_attempts: int = 3
    backoff_factor: float = 0.5
    retry_on_status: list[int] = [429, 502, 503, 504]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_nested_delimiter="__", extra="ignore")

    app_env: Literal["dev", "stage", "prod"] = "dev"

    api_base_url: str = "https://billpay-api.gauravkhurana-practice-api.workers.dev"
    api_timeout_s: float = 30.0
    #: Upper limit for ``assert_response_time``; generous because the API is on the internet.
    max_response_time_ms: int = 5_000
    retry: RetryPolicy = RetryPolicy()

    #: Which auth the default ``api_client`` fixture uses.
    auth_method: Literal["api_key", "bearer", "basic", "oauth2"] = "api_key"
    #: Header that carries the API key (``api_key`` auth).
    api_key_header: str = "X-API-Key"
    #: Token endpoint for ``oauth2`` auth, relative to ``api_base_url`` or absolute.
    oauth_token_url: str = "/oauth/token"

    # Secrets: demo values for the public practice API. Override via env/.env or Key Vault.
    use_keyvault: bool = False
    keyvault_name: str | None = None
    api_key: str = "demo-api-key-123"
    bearer_token: str = "demo-jwt-token-456"
    oauth_client_id: str = "demo-client"
    oauth_client_secret: str = "demo-secret-789"
    basic_auth_username: str = "demo"
    basic_auth_password: str = "password123"

    @classmethod
    def settings_customise_sources(
        cls,
        settings_cls: type[BaseSettings],
        init_settings: PydanticBaseSettingsSource,
        env_settings: PydanticBaseSettingsSource,
        dotenv_settings: PydanticBaseSettingsSource,
        file_secret_settings: PydanticBaseSettingsSource,
    ) -> tuple[PydanticBaseSettingsSource, ...]:
        yaml_file = CONFIG_DIR / f"{os.getenv('APP_ENV', 'dev')}.yaml"
        yaml_settings = YamlConfigSettingsSource(settings_cls, yaml_file=yaml_file)
        # Order = precedence. The dotenv file is already loaded into the environment.
        return init_settings, env_settings, yaml_settings


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Load settings once per test session."""
    load_dotenv(PROJECT_ROOT / ".env")  # never overrides real environment variables
    return Settings()
