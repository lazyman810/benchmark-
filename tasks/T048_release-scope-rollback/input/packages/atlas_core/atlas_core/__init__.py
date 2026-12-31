"""Atlas core primitives."""

__version__ = "1.8.0"


def normalize_account(value: str) -> str:
    """Return the canonical account label used by Atlas services."""
    return value.strip().upper()
