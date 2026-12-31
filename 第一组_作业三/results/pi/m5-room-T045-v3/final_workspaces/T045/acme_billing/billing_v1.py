"""Deprecated compatibility shim for the historical billing import path.

Use ``acme_billing.billing_core`` instead; this module only re-exports the
canonical objects so old plugin imports resolve to the very same objects.
"""

from __future__ import annotations

from .billing_core import BillingError, charge, refund

__all__ = ["BillingError", "charge", "refund"]
