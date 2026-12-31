"""Security hardening helpers for Atlas deployments."""

__version__ = "0.2.0"


def redact_secret(value: str) -> str:
    return "***" if value else ""
