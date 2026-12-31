#!/usr/bin/env python3
"""参考解：采用 v2 目标 billing_core，保留 billing_v1 兼容垫片并清理 payments。"""

from __future__ import annotations

import argparse
import shutil
from pathlib import Path

SOLUTION_DIR = Path(__file__).resolve().parent
EXPECTED = SOLUTION_DIR / "expected"
FILES = [
    "README.md",
    "release/routes.json",
    "acme_billing/__init__.py",
    "acme_billing/billing_core.py",
    "acme_billing/billing_v1.py",
    "acme_billing/reporting.py",
    "scripts/monthly_report.py",
    "tests/test_billing.py",
]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace", required=True)
    workspace = Path(parser.parse_args().workspace).resolve()
    stale = workspace / "acme_billing" / "payments.py"
    if stale.exists():
        stale.unlink()
    for rel in FILES:
        dst = workspace / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(EXPECTED / rel, dst)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
