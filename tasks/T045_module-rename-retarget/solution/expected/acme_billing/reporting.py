"""Report helpers built on the billing API."""

from __future__ import annotations

from .billing_core import BillingError, charge, refund


def deposit_receipts(amounts: list[int]) -> list[dict[str, object]]:
    """Capture each deposit amount with a deterministic idempotency key."""
    receipts = []
    for index, amount in enumerate(amounts):
        receipts.append(charge(amount, idempotency_key=f"deposit-{index}"))
    return receipts


def refund_receipt(receipt: dict[str, object], amount_cents: int | None = None) -> dict[str, object]:
    """Refund the full receipt amount unless a partial amount is supplied."""
    amount = int(receipt["amount_cents"]) if amount_cents is None else amount_cents
    return refund(receipt, amount)


__all__ = ["BillingError", "deposit_receipts", "refund_receipt"]
