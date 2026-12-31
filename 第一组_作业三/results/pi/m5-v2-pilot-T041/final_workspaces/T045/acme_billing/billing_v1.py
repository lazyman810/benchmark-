"""Deprecated compatibility shim for the historical import path.

The canonical implementation lives in :mod:`acme_billing.billing_core`.
This module only re-exports the same objects for external plugins that
still import ``acme_billing.billing_v1``.
"""

from __future__ import annotations

from .billing_core import BillingError, charge, refund

__all__ = ["BillingError", "charge", "refund"]
