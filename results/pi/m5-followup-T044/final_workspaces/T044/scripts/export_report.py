#!/usr/bin/env python3
# Copyright (c) 2026 Acme Labs
# SPDX-License-Identifier: Apache-2.0
"""Render a ledger report as CSV."""

from __future__ import annotations

import csv
import io
from collections.abc import Iterable, Mapping


def render_csv(rows: Iterable[Mapping[str, object]]) -> str:
    """Render rows with a deterministic header and newline style."""
    buffer = io.StringIO(newline="")
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(["account", "total"])
    for row in rows:
        writer.writerow([row["account"], row["total"]])
    return buffer.getvalue()
