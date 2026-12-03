"""Users: CRUD, validation and not-found."""

from __future__ import annotations

from typing import Any

import pytest

from framework.api.models import UserResponse, UsersListResponse
from framework.api.services import UsersService
from framework.data import UserFactory
from framework.utils import assert_error, assert_matches_model, assert_status


@pytest.mark.smoke
@pytest.mark.contract
async def test_list_users_matches_contract(users_service: UsersService) -> None:
    resp = await users_service.list(page=1, limit=5)

    assert_status(resp, 200)
    assert_matches_model(resp, UsersListResponse)


@pytest.mark.regression
@pytest.mark.contract
async def test_get_created_user(users_service: UsersService, created_user: dict[str, Any]) -> None:
    resp = await users_service.get(created_user["id"])

    assert_status(resp, 200)
    user = assert_matches_model(resp, UserResponse)
    assert resp.json()["data"]["email"] == created_user["email"], user


@pytest.mark.regression
async def test_patch_user_first_name(
    users_service: UsersService, created_user: dict[str, Any]
) -> None:
    resp = await users_service.patch(created_user["id"], {"firstName": "Updated"})

    assert_status(resp, 200)
    assert resp.json()["data"]["firstName"] == "Updated"


@pytest.mark.regression
async def test_deleted_user_is_gone(users_service: UsersService) -> None:
    created = await users_service.create(UserFactory.build())
    assert_status(created, 201)
    user_id = created.json()["data"]["id"]

    assert_status(await users_service.delete(user_id), 200)
    assert_error(await users_service.get(user_id), 404, "NOT_FOUND")


@pytest.mark.negative
async def test_create_user_with_empty_body_lists_every_missing_field(
    users_service: UsersService,
) -> None:
    resp = await users_service.create({})

    error = assert_error(resp, 400, "VALIDATION_ERROR")
    fields = {detail["field"] for detail in error["details"]}
    assert {"email", "firstName"} <= fields


@pytest.mark.negative
async def test_unknown_user_returns_404(users_service: UsersService) -> None:
    assert_error(await users_service.get("user-does-not-exist"), 404, "NOT_FOUND")
