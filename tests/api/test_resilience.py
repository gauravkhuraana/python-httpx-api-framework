"""How the client behaves when the API misbehaves, using the /v1/simulate endpoints."""

from __future__ import annotations

import json

import httpx
import pytest

from framework.api import AsyncApiClient
from framework.api.services import SimulateService
from framework.utils import assert_response_time, assert_status

pytestmark = pytest.mark.resilience


async def test_retries_end_with_the_real_response(simulate_service: SimulateService) -> None:
    """A 503 is retried; when retries run out the test gets the 503, not a tenacity error."""
    resp = await simulate_service.status(503)

    assert_status(resp, 503)


async def test_retry_can_be_turned_off(simulate_service: SimulateService) -> None:
    resp = await simulate_service.status(503, retry=False)

    assert_status(resp, 503)


@pytest.mark.parametrize("code", [400, 404, 418, 500])
async def test_status_codes_are_passed_through(
    simulate_service: SimulateService, code: int
) -> None:
    resp = await simulate_service.status(code)

    assert_status(resp, code)


async def test_expected_status_gives_a_readable_error(api_client: AsyncApiClient) -> None:
    with pytest.raises(AssertionError, match="expected 200, got 404"):
        await api_client.get("/v1/simulate/status/404", expected_status=200)


async def test_slow_response_is_measured(simulate_service: SimulateService) -> None:
    resp = await simulate_service.delay(500)

    assert_status(resp, 200)
    assert resp.elapsed.total_seconds() >= 0.5
    with pytest.raises(AssertionError, match="limit is 100 ms"):
        assert_response_time(resp, 100)


@pytest.mark.slow
async def test_request_timeout_raises(simulate_service: SimulateService) -> None:
    with pytest.raises(httpx.TimeoutException):
        await simulate_service.delay(3_000, timeout=1.0, retry=False)


async def test_malformed_json_is_detected(simulate_service: SimulateService) -> None:
    resp = await simulate_service.malformed_json()

    assert_status(resp, 200)
    with pytest.raises(json.JSONDecodeError):
        resp.json()


async def test_empty_response(simulate_service: SimulateService) -> None:
    resp = await simulate_service.empty()

    assert_status(resp, 204)
    assert resp.content == b""


async def test_request_id_header_is_sent(simulate_service: SimulateService) -> None:
    resp = await simulate_service.echo({"hello": "world"})

    assert_status(resp, 200)
    echoed = resp.json()["data"]
    assert echoed["json"] == {"hello": "world"}
    assert "x-request-id" in {name.lower() for name in echoed["headers"]}
