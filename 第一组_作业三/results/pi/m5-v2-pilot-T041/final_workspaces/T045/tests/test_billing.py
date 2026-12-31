import unittest

import acme_billing
from acme_billing.billing_core import BillingError, charge, refund
from acme_billing.reporting import deposit_receipts, refund_receipt


class BillingTests(unittest.TestCase):
    def test_charge_returns_captured_receipt(self):
        receipt = charge(2500, idempotency_key="order-1042")
        self.assertEqual(
            receipt,
            {"status": "captured", "amount_cents": 2500, "idempotency_key": "order-1042"},
        )

    def test_charge_rejects_non_positive_amount(self):
        with self.assertRaises(BillingError):
            charge(0, idempotency_key="order-1043")

    def test_charge_rejects_empty_key(self):
        with self.assertRaises(BillingError):
            charge(100, idempotency_key="")

    def test_refund_full_and_partial(self):
        receipt = charge(2500, idempotency_key="order-1042")
        self.assertEqual(
            refund(receipt, 500),
            {"status": "refunded", "amount_cents": 500, "original_key": "order-1042"},
        )
        self.assertEqual(refund(receipt, 2500)["amount_cents"], 2500)

    def test_refund_validation(self):
        receipt = charge(2500, idempotency_key="order-1042")
        with self.assertRaises(BillingError):
            refund(receipt, 2600)
        with self.assertRaises(BillingError):
            refund(receipt, 0)
        with self.assertRaises(BillingError):
            refund({"status": "pending"}, 10)

    def test_package_root_reexports_same_objects(self):
        self.assertIs(acme_billing.charge, charge)
        self.assertIs(acme_billing.refund, refund)
        self.assertIs(acme_billing.BillingError, BillingError)

    def test_report_helpers(self):
        receipts = deposit_receipts([1200, 800])
        self.assertEqual([r["idempotency_key"] for r in receipts], ["deposit-0", "deposit-1"])
        partial = refund_receipt(receipts[0], 300)
        self.assertEqual(partial["amount_cents"], 300)
        full = refund_receipt(receipts[1])
        self.assertEqual(full["amount_cents"], 800)

    def test_billing_v1_shim_reexports_canonical_objects(self):
        import acme_billing.billing_v1 as shim

        self.assertIs(shim.BillingError, BillingError)
        self.assertIs(shim.charge, charge)
        self.assertIs(shim.refund, refund)


if __name__ == "__main__":
    unittest.main()
