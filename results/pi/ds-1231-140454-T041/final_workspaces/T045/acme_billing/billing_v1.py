"""Deprecated compatibility shim for the historical ``billing_v1`` import path.

External plugins still import ``acme_billing.billing_v1``. This module re-exports
the canonical objects from ``acme_billing.billing_core`` so both import paths
resolve to the very same objects. Do not add implementation code here.
"""

from __future__ import annotations

from .billing_core import BillingError, charge, refund

__all__ = ["BillingError", "charge", "refund"]