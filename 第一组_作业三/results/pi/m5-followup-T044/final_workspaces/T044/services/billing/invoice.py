# Copyright (c) 2026 Acme Labs
# SPDX-License-Identifier: Apache-2.0
"""Invoice total helpers for the internal billing export."""

from __future__ import annotations

from collections.abc import Iterable, Mapping


def invoice_total(items: Iterable[Mapping[str, object]]) -> int:
    """Return the invoice total in cents, including a 6 percent tax."""
    subtotal = sum(int(item["quantity"]) * int(item["unit_price_cents"]) for item in items)
    return subtotal + round(subtotal * 0.06)


def format_total(cents: int) -> str:
    """Format an integer amount in cents as a two-decimal string."""
    return f"{cents // 100}.{cents % 100:02d}"
