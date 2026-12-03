"""Auth strategies. Each one adds credentials to an outgoing request.

Pick one and pass it to ``AsyncApiClient(auth=...)``:

* :class:`ApiKeyAuth`  -> ``X-API-Key`` header
* :class:`BearerAuth`  -> ``Authorization: Bearer <token>``
* :class:`BasicAuth`   -> ``Authorization: Basic <base64>``
* :class:`OAuth2ClientCredentialsAuth` -> fetches a token once, reuses it until it expires
"""

from __future__ import annotations

import base64
import time
from dataclasses import dataclass, field
from typing import Protocol

import httpx


class AuthStrategy(Protocol):
    async def apply(self, request: httpx.Request, client: httpx.AsyncClient) -> None: ...


@dataclass
class ApiKeyAuth:
    api_key: str = field(repr=False)  # repr=False keeps secrets out of logs and reports
    header_name: str = "X-API-Key"

    async def apply(self, request: httpx.Request, client: httpx.AsyncClient) -> None:
        request.headers[self.header_name] = self.api_key


@dataclass
class BearerAuth:
    token: str = field(repr=False)

    async def apply(self, request: httpx.Request, client: httpx.AsyncClient) -> None:
        request.headers["Authorization"] = f"Bearer {self.token}"


@dataclass
class BasicAuth:
    username: str
    password: str = field(repr=False)

    async def apply(self, request: httpx.Request, client: httpx.AsyncClient) -> None:
        token = base64.b64encode(f"{self.username}:{self.password}".encode()).decode()
        request.headers["Authorization"] = f"Basic {token}"


@dataclass
class OAuth2ClientCredentialsAuth:
    client_id: str
    client_secret: str = field(repr=False)
    token_url: str = "/oauth/token"
    access_token: str | None = field(default=None, repr=False)
    expires_at: float = 0.0

    async def apply(self, request: httpx.Request, client: httpx.AsyncClient) -> None:
        # Refresh 30s early so a token never expires mid-request.
        if not self.access_token or time.time() > self.expires_at - 30:
            await self._fetch_token(client)
        request.headers["Authorization"] = f"Bearer {self.access_token}"

    async def _fetch_token(self, client: httpx.AsyncClient) -> None:
        resp = await client.post(
            self.token_url,
            data={
                "grant_type": "client_credentials",
                "client_id": self.client_id,
                "client_secret": self.client_secret,
            },
        )
        resp.raise_for_status()
        payload = resp.json()
        self.access_token = payload["access_token"]
        self.expires_at = time.time() + float(payload.get("expires_in", 3600))
