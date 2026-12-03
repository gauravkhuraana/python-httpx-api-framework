"""Health endpoints (no auth needed)."""

from __future__ import annotations

import pytest

from framework.api import AsyncApiClient
from framework.api.models import HealthResponse
from framework.api.services import HealthService
from framework.config import Settings
from framework.utils import assert_matches_model, assert_response_time, assert_status


@pytest.mark.smoke
@pytest.mark.contract
async def test_health_is_healthy(health_service: HealthService, settings: Settings) -> None:
    resp = await health_service.check()

    assert_status(resp, 200)
    assert_response_time(resp, settings.max_response_time_ms)
    health = assert_matches_model(resp, HealthResponse)
    assert resp.json()["data"]["status"] == "healthy", health


async def test_health_needs_no_auth(anonymous_client: AsyncApiClient) -> None:
    resp = await anonymous_client.get("/health")

    assert_status(resp, 200)


async def test_health_db_reports_a_status(health_service: HealthService) -> None:
    resp = await health_service.check_db()

    assert resp.status_code in (200, 503)
    assert "data" in resp.json()
