"""Base class for API service objects (one service per API resource)."""

from __future__ import annotations

from typing import Any

from .client import AsyncApiClient


class BaseService:
    #: Path prefix of the resource, e.g. ``/v1/billers``
    base_path: str = ""

    def __init__(self, client: AsyncApiClient) -> None:
        self._client = client

    @staticmethod
    def _drop_none(**params: Any) -> dict[str, Any]:
        """Build query params / form data, skipping values that were not given."""
        return {k: v for k, v in params.items() if v is not None}
