"""Files (``/v1/files``): multipart uploads."""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

import httpx

from ..base_service import BaseService


class FilesService(BaseService):
    base_path = "/v1/files"

    async def list(
        self,
        *,
        page: int = 1,
        limit: int = 10,
        mime_type: str | None = None,
        user_id: str | None = None,
    ) -> httpx.Response:
        params = self._drop_none(page=page, limit=limit, mime_type=mime_type, user_id=user_id)
        return await self._client.get(self.base_path, params=params)

    async def upload(
        self,
        file_path: str | Path,
        *,
        description: str | None = None,
        category: str | None = None,
    ) -> httpx.Response:
        path = Path(file_path)
        return await self._client.post(
            f"{self.base_path}/upload",
            files={"file": (path.name, path.read_bytes())},
            data=self._drop_none(description=description, category=category),
        )

    async def upload_multiple(self, file_paths: Sequence[str | Path]) -> httpx.Response:
        files = [("files", (Path(p).name, Path(p).read_bytes())) for p in file_paths]
        return await self._client.post(f"{self.base_path}/upload-multiple", files=files)

    async def get(self, file_id: str) -> httpx.Response:
        return await self._client.get(f"{self.base_path}/{file_id}")

    async def exists(self, file_id: str) -> httpx.Response:
        return await self._client.head(f"{self.base_path}/{file_id}")

    async def delete(self, file_id: str) -> httpx.Response:
        return await self._client.delete(f"{self.base_path}/{file_id}")
