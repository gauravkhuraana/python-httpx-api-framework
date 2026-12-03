"""Auth endpoints: ``/oauth/token`` and ``/v1/auth/me``."""

from __future__ import annotations

import httpx

from ..base_service import BaseService


class AuthService(BaseService):
    base_path = "/oauth/token"

    async def get_token(
        self,
        *,
        grant_type: str = "client_credentials",
        client_id: str | None = None,
        client_secret: str | None = None,
        username: str | None = None,
        password: str | None = None,
        refresh_token: str | None = None,
    ) -> httpx.Response:
        data = self._drop_none(
            grant_type=grant_type,
            client_id=client_id,
            client_secret=client_secret,
            username=username,
            password=password,
            refresh_token=refresh_token,
        )
        return await self._client.post(self.base_path, data=data)

    async def me(self) -> httpx.Response:
        return await self._client.get("/v1/auth/me")
