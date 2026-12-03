"""Secret lookup: Azure Key Vault when enabled, otherwise plain settings/env vars."""

from __future__ import annotations

from .keyvault import get_secret

__all__ = ["get_secret"]
