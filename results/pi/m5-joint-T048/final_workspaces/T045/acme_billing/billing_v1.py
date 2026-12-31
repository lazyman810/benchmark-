"""Compatibility shim for the legacy ``acme_billing.billing_v1`` import path.

Deprecated: use :mod:`acme_billing.billing_core` instead.  This module only
re-exports the canonical objects so legacy plugins share the same types.
"""

from .billing_core import BillingError, charge, refund

__all__ = ["BillingError", "charge", "refund"]
