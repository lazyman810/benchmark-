"""Billing operations for the Acme ledger (canonical implementation)."""

from __future__ import annotations


class BillingError(ValueError):
    """Raised when a billing operation cannot be completed."""


def charge(amount_cents: int, *, idempotency_key: str) -> dict[str, object]:
    """Capture a payment and return a receipt."""
    if amount_cents <= 0:
        raise BillingError("amount_cents must be positive")
    if not idempotency_key:
        raise BillingError("idempotency_key must not be empty")
    return {
        "status": "captured",
        "amount_cents": amount_cents,
        "idempotency_key": idempotency_key,
    }


def refund(receipt: dict[str, object], amount_cents: int) -> dict[str, object]:
    """Refund part or all of a captured receipt."""
    if receipt.get("status") != "captured":
        raise BillingError("only captured receipts can be refunded")
    original = int(receipt["amount_cents"])
    if amount_cents <= 0 or amount_cents > original:
        raise BillingError("invalid refund amount")
    return {
        "status": "refunded",
        "amount_cents": amount_cents,
        "original_key": receipt["idempotency_key"],
    }


__all__ = ["BillingError", "charge", "refund"]
