"""Atlas core primitives."""

__version__ = "1.8.1"


def normalize_account(value: str) -> str:
    """Return the canonical account label used by Atlas services."""
    return value.strip().upper()
