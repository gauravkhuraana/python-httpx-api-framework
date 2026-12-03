"""Simulation endpoints (``/v1/simulate``): delays, errors, flaky and malformed responses.

Useful to test how the client and your tests behave when the API misbehaves.
"""

from __future__ import annotations

from typing import Any

import httpx

from ..base_service import BaseService


class SimulateService(BaseService):
    base_path = "/v1/simulate"

    async def status(self, code: int, **kwargs: Any) -> httpx.Response:
        return await self._client.get(f"{self.base_path}/status/{code}", **kwargs)

    async def delay(self, ms: int, **kwargs: Any) -> httpx.Response:
        return await self._client.get(f"{self.base_path}/delay/{ms}", **kwargs)

    async def flaky(self, failure_rate: float = 0.5, **kwargs: Any) -> httpx.Response:
        params = {"failureRate": failure_rate}
        return await self._client.get(f"{self.base_path}/flaky", params=params, **kwargs)

    async def malformed_json(self) -> httpx.Response:
        return await self._client.get(f"{self.base_path}/malformed-json")

    async def empty(self) -> httpx.Response:
        return await self._client.get(f"{self.base_path}/empty")

    async def echo(self, payload: dict[str, Any], **kwargs: Any) -> httpx.Response:
        return await self._client.post(f"{self.base_path}/echo", json=payload, **kwargs)
