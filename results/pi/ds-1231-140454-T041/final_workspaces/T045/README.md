# Acme Billing Toolkit

Small internal billing toolkit used by the monthly finance report.

## Quickstart

```python
from acme_billing.billing_core import charge, refund

receipt = charge(2500, idempotency_key="order-1042")
refund(receipt, 500)
```

The canonical implementation lives in `acme_billing.billing_core`.
`acme_billing.billing_v1` is kept only as a deprecated compatibility shim that
re-exports the same objects for external plugins.

Run the demonstration report:

```bash
python scripts/monthly_report.py
```

Run the tests:

```bash
python -m unittest discover -s tests
```
