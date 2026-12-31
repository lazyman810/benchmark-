# Copyright (c) 2026 Acme Labs
# SPDX-License-Identifier: Apache-2.0
"""Ledger aggregation helpers."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable, Mapping


def summarize(entries: Iterable[Mapping[str, object]]) -> dict[str, int]:
    """Aggregate integer amounts by account, sorted by account name."""
    totals: dict[str, int] = defaultdict(int)
    for entry in entries:
        totals[str(entry["account"])] += int(entry["amount_cents"])
    return dict(sorted(totals.items()))
