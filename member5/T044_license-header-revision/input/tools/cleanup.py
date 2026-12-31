#!/usr/bin/env python3
"""Remove stale temporary export folders."""

from __future__ import annotations

from pathlib import Path


def stale_markers(root: Path) -> list[Path]:
    """Return marker files left behind by interrupted exports."""
    return sorted(root.glob("*.export.partial"))
