"""Read secrets from Azure Key Vault, falling back to the value from settings.

Enabled with ``USE_KEYVAULT=true`` and ``KEYVAULT_NAME=<vault>``. Secret names are
prefixed with the environment, e.g. ``dev-api-key``. Login uses
``DefaultAzureCredential``: ``az login`` locally, GitHub OIDC in CI.
"""

from __future__ import annotations

import logging
from functools import lru_cache
from typing import Any

from ..config import get_settings

log = logging.getLogger(__name__)


@lru_cache(maxsize=1)
def _vault_client() -> Any:
    from azure.identity import DefaultAzureCredential
    from azure.keyvault.secrets import SecretClient

    url = f"https://{get_settings().keyvault_name}.vault.azure.net"
    return SecretClient(vault_url=url, credential=DefaultAzureCredential())


def get_secret(name: str, default: str) -> str:
    """Return secret ``<env>-<name>`` from Key Vault, or ``default`` if Key Vault is off."""
    settings = get_settings()
    if not (settings.use_keyvault and settings.keyvault_name):
        return default

    full_name = f"{settings.app_env}-{name}"
    try:
        value: str | None = _vault_client().get_secret(full_name).value
    except Exception as exc:
        log.warning("Key Vault lookup failed for %s (%s); using default", full_name, exc)
        return default
    return value or default
