"""The assertion helpers give clear messages."""

from __future__ import annotations

from datetime import timedelta

import httpx
import pytest
from pydantic import BaseModel

from framework.utils import assert_error, assert_matches_model, assert_response_time, assert_status


def response(status: int, json: object = None, elapsed_ms: int = 10) -> httpx.Response:
    resp = httpx.Response(status, json=json, request=httpx.Request("GET", "https://api.test/x"))
    resp.elapsed = timedelta(milliseconds=elapsed_ms)
    return resp


class Thing(BaseModel):
    id: str
    count: int


def test_assert_status_message() -> None:
    with pytest.raises(AssertionError, match=r"GET /x -> 500, expected 200"):
        assert_status(response(500, {"oops": 1}), 200)


def test_assert_response_time() -> None:
    assert_response_time(response(200, elapsed_ms=50), 100)
    with pytest.raises(AssertionError, match="took 150 ms, limit is 100 ms"):
        assert_response_time(response(200, elapsed_ms=150), 100)


def test_assert_error_returns_error_object() -> None:
    body = {"success": False, "error": {"code": "NOT_FOUND", "message": "gone"}}

    error = assert_error(response(404, body), 404, "NOT_FOUND")

    assert error["message"] == "gone"


def test_assert_error_wrong_code() -> None:
    body = {"success": False, "error": {"code": "NOT_FOUND"}}
    with pytest.raises(AssertionError, match="expected VALIDATION_ERROR"):
        assert_error(response(404, body), 404, "VALIDATION_ERROR")


def test_assert_matches_model_returns_parsed_model() -> None:
    thing = assert_matches_model(response(200, {"id": "a", "count": 2}), Thing)

    assert thing.count == 2


def test_assert_matches_model_reports_bad_field() -> None:
    with pytest.raises(AssertionError, match=r"does not match Thing[\s\S]*count"):
        assert_matches_model(response(200, {"id": "a", "count": "many"}), Thing)
