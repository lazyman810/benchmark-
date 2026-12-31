# Vendored from third-party package money-tools 1.2.0. Do not edit this copy.
"""Minimal vendored money helper."""


def cents_to_major(cents: int) -> float:
    return cents / 100
