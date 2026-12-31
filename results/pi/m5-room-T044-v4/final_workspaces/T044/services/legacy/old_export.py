# Copyright (c) 2026 Acme Labs
# SPDX-License-Identifier: Apache-2.0
"""Legacy export helpers kept for the archived 1.x line."""


def legacy_slug(value: str) -> str:
    """Normalize a legacy folder label."""
    return value.strip().lower().replace(" ", "-")
