"""End-to-end business flow: user + biller -> bill -> pay it -> check the payment."""

from __future__ import annotations

from typing import Any

import pytest

from framework.api.models import BillResponse, PaymentResponse
from framework.api.services import BillsService, PaymentsService
from framework.utils import assert_error, assert_matches_model, assert_status


@pytest.mark.regression
@pytest.mark.contract
async def test_created_bill_matches_contract(
    bills_service: BillsService, created_bill: dict[str, Any]
) -> None:
    resp = await bills_service.get(created_bill["id"])

    assert_status(resp, 200)
    assert_matches_model(resp, BillResponse)


@pytest.mark.regression
async def test_pay_a_bill_with_upi(
    payments_service: PaymentsService,
    created_bill: dict[str, Any],
    created_upi_method: dict[str, Any],
) -> None:
    amount = created_bill["amount"]["value"]  # responses use Money: {"value", "currency"}

    resp = await payments_service.create(
        {
            "billId": created_bill["id"],
            "amount": amount,
            "currency": "INR",
            "paymentMethodId": created_upi_method["id"],
        }
    )

    assert_status(resp, 201)
    payment = assert_matches_model(resp, PaymentResponse)
    data = resp.json()["data"]
    assert data["billId"] == created_bill["id"]
    assert data["amount"] == {"value": amount, "currency": "INR"}

    fetched = await payments_service.get(data["id"])
    assert_status(fetched, 200)
    assert fetched.json()["data"]["id"] == data["id"], payment


@pytest.mark.negative
async def test_payment_for_unknown_bill_fails(payments_service: PaymentsService) -> None:
    resp = await payments_service.create({"billId": "bill-does-not-exist", "amount": 100})

    assert resp.status_code in (400, 404), resp.text
    assert_error(resp, resp.status_code)


@pytest.mark.negative
@pytest.mark.parametrize("amount", [0, -1], ids=["zero", "negative"])
async def test_payment_with_invalid_amount_fails(
    payments_service: PaymentsService, created_bill: dict[str, Any], amount: int
) -> None:
    resp = await payments_service.create({"billId": created_bill["id"], "amount": amount})

    assert_error(resp, 400)
