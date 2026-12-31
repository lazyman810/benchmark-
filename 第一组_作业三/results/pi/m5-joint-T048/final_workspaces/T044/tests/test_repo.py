# Copyright (c) 2026 Acme Labs
# SPDX-License-Identifier: Apache-2.0
import unittest

from services.billing.invoice import format_total, invoice_total
from services.ledger.report import summarize
from scripts.export_report import render_csv


class BillingTests(unittest.TestCase):
    def test_total_includes_tax(self):
        items = [
            {"quantity": 2, "unit_price_cents": 1000},
            {"quantity": 1, "unit_price_cents": 250},
        ]
        self.assertEqual(invoice_total(items), 2385)

    def test_format_total(self):
        self.assertEqual(format_total(2385), "23.85")

    def test_report_summary_sorted(self):
        entries = [
            {"account": "b", "amount_cents": 120},
            {"account": "a", "amount_cents": -20},
            {"account": "b", "amount_cents": 30},
        ]
        self.assertEqual(summarize(entries), {"a": -20, "b": 150})

    def test_export_columns(self):
        text = render_csv([{"account": "a", "total": "23.85"}])
        self.assertEqual(text.splitlines(), ["account,total", "a,23.85"])


if __name__ == "__main__":
    unittest.main()
