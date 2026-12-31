#!/usr/bin/env python3
"""Print a deterministic monthly billing summary for a local demo."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from acme_billing.billing_core import BillingError, charge, refund
from acme_billing.reporting import deposit_receipts


def build_report() -> dict[str, object]:
    receipts = deposit_receipts([1200, 800, 500])
    first_refund = refund(receipts[0], 300)
    net = sum(int(receipt["amount_cents"]) for receipt in receipts) - int(first_refund["amount_cents"])
    return {
        "captured_cents": [int(receipt["amount_cents"]) for receipt in receipts],
        "refunded_cents": first_refund["amount_cents"],
        "net_cents": net,
        "sample_error": issubclass(BillingError, ValueError),
    }


def main() -> None:
    print(json.dumps(build_report(), sort_keys=True))


if __name__ == "__main__":
    main()
