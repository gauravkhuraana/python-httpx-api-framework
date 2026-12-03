"""Billers: full CRUD, filtering, pagination, contract and validation."""

from __future__ import annotations

from typing import Any

import pytest

from framework.api.models import BillerResponse, BillersListResponse, CategoriesResponse
from framework.api.services import BillersService
from framework.data import BillerFactory
from framework.utils import assert_error, assert_matches_model, assert_status


@pytest.mark.smoke
@pytest.mark.contract
async def test_list_billers_matches_contract(billers_service: BillersService) -> None:
    resp = await billers_service.list(page=1, limit=5)

    assert_status(resp, 200)
    body = assert_matches_model(resp, BillersListResponse)
    assert len(body.data) <= 5


@pytest.mark.regression
async def test_biller_crud_lifecycle(billers_service: BillersService) -> None:
    """create -> read -> update -> patch -> delete -> read gives 404."""
    payload = BillerFactory.build()

    created = await billers_service.create(payload)
    assert_status(created, 201)
    biller_id = created.json()["data"]["id"]
    try:
        got = await billers_service.get(biller_id)
        assert_status(got, 200)
        assert_matches_model(got, BillerResponse)
        assert got.json()["data"]["name"] == payload["name"]

        updated = await billers_service.update(
            biller_id, {**payload, "displayName": "Updated Biller"}
        )
        assert_status(updated, 200)
        assert updated.json()["data"]["displayName"] == "Updated Biller"

        patched = await billers_service.patch(biller_id, {"isActive": False})
        assert_status(patched, 200)
        assert patched.json()["data"]["isActive"] is False
    finally:
        deleted = await billers_service.delete(biller_id)

    assert_status(deleted, 200)
    assert_status(await billers_service.get(biller_id), 404)


async def test_created_biller_exists_via_head(
    billers_service: BillersService, created_biller: dict[str, Any]
) -> None:
    resp = await billers_service.exists(created_biller["id"])

    assert_status(resp, 200)
    assert resp.content == b"", "HEAD must not return a body"


@pytest.mark.parametrize("category", ["telecom", "electricity", "water"])
async def test_filter_billers_by_category(billers_service: BillersService, category: str) -> None:
    resp = await billers_service.list(category=category, limit=20)

    assert_status(resp, 200)
    categories = {biller["category"] for biller in resp.json()["data"]}
    assert categories <= {category}


async def test_pages_do_not_overlap(billers_service: BillersService) -> None:
    page1 = await billers_service.list(page=1, limit=5)
    page2 = await billers_service.list(page=2, limit=5)

    ids1 = {b["id"] for b in page1.json()["data"]}
    ids2 = {b["id"] for b in page2.json()["data"]}
    assert ids1.isdisjoint(ids2)
    pagination = page2.json()["meta"]["pagination"]
    assert pagination["page"] == 2
    assert pagination["hasPrev"] is True


@pytest.mark.negative
@pytest.mark.parametrize(("requested", "applied"), [(1000, 100), (0, 1)])
async def test_limit_is_clamped(
    billers_service: BillersService, requested: int, applied: int
) -> None:
    resp = await billers_service.list(limit=requested)

    assert_status(resp, 200)
    assert resp.json()["meta"]["pagination"]["limit"] == applied


@pytest.mark.contract
async def test_list_biller_categories(billers_service: BillersService) -> None:
    resp = await billers_service.categories()

    assert_status(resp, 200)
    assert_matches_model(resp, CategoriesResponse)


@pytest.mark.negative
@pytest.mark.parametrize(
    "missing_field", ["name", "displayName", "category"], ids=lambda f: f"without-{f}"
)
async def test_create_biller_without_required_field(
    billers_service: BillersService, missing_field: str
) -> None:
    payload = BillerFactory.build()
    del payload[missing_field]

    resp = await billers_service.create(payload)

    error = assert_error(resp, 400, "VALIDATION_ERROR")
    assert missing_field in str(error)


@pytest.mark.negative
async def test_unknown_biller_returns_404(billers_service: BillersService) -> None:
    assert_error(await billers_service.get("biller-does-not-exist"), 404, "NOT_FOUND")
