"""Test data fixtures: create a record, hand it to the test, always delete it afterwards."""

from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Any

import pytest

from framework.api.services import (
    BillersService,
    BillsService,
    PaymentMethodsService,
    UsersService,
)
from framework.data import BillerFactory, BillFactory, PaymentMethodFactory, UserFactory
from framework.utils import assert_status


@pytest.fixture
async def created_user(users_service: UsersService) -> AsyncIterator[dict[str, Any]]:
    resp = await users_service.create(UserFactory.build())
    assert_status(resp, 201)
    user: dict[str, Any] = resp.json()["data"]
    yield user
    await users_service.delete(user["id"])


@pytest.fixture
async def created_biller(billers_service: BillersService) -> AsyncIterator[dict[str, Any]]:
    resp = await billers_service.create(BillerFactory.build())
    assert_status(resp, 201)
    biller: dict[str, Any] = resp.json()["data"]
    yield biller
    await billers_service.delete(biller["id"])


@pytest.fixture
async def created_bill(
    bills_service: BillsService,
    created_user: dict[str, Any],
    created_biller: dict[str, Any],
) -> AsyncIterator[dict[str, Any]]:
    payload = BillFactory.build(user_id=created_user["id"], biller_id=created_biller["id"])
    resp = await bills_service.create(payload)
    assert_status(resp, 201)
    bill: dict[str, Any] = resp.json()["data"]
    yield bill
    await bills_service.delete(bill["id"])


@pytest.fixture
async def created_upi_method(
    payment_methods_service: PaymentMethodsService, created_user: dict[str, Any]
) -> AsyncIterator[dict[str, Any]]:
    resp = await payment_methods_service.create(
        PaymentMethodFactory.build_upi(user_id=created_user["id"])
    )
    assert_status(resp, 201)
    method: dict[str, Any] = resp.json()["data"]
    yield method
    await payment_methods_service.delete(method["id"])
