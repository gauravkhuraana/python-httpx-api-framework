"""Health checks (no auth needed)."""

from __future__ import annotations

import httpx

from ..base_service import BaseService


class HealthService(BaseService):
    base_path = "/health"

    async def check(self) -> httpx.Response:
        return await self._client.get(self.base_path)

    async def check_db(self) -> httpx.Response:
        return await self._client.get(f"{self.base_path}/db")
