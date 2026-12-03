"""Payments (``/v1/payments``)."""

from __future__ import annotations

from typing import Any

import httpx

from ..base_service import BaseService


class PaymentsService(BaseService):
    base_path = "/v1/payments"

    async def list(self, **filters: Any) -> httpx.Response:
        return await self._client.get(self.base_path, params=self._drop_none(**filters))

    async def stats(self, *, user_id: str | None = None) -> httpx.Response:
        params = self._drop_none(user_id=user_id)
        return await self._client.get(f"{self.base_path}/stats", params=params)

    async def get(self, payment_id: str) -> httpx.Response:
        return await self._client.get(f"{self.base_path}/{payment_id}")

    async def create(self, payload: dict[str, Any]) -> httpx.Response:
        return await self._client.post(self.base_path, json=payload)

    async def delete(self, payment_id: str) -> httpx.Response:
        return await self._client.delete(f"{self.base_path}/{payment_id}")

    async def refund(
        self, payment_id: str, *, amount: float | None = None, reason: str | None = None
    ) -> httpx.Response:
        body = self._drop_none(amount=amount, reason=reason)
        return await self._client.post(f"{self.base_path}/{payment_id}/refund", json=body)

    async def cancel(self, payment_id: str) -> httpx.Response:
        return await self._client.post(f"{self.base_path}/{payment_id}/cancel")
