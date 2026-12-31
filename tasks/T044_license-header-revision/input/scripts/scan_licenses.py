#!/usr/bin/env python3
# coding: utf-8
"""List license patterns in old project templates."""

PATTERN = """
# Copyright (c) 2026 Acme Labs
# SPDX-License-Identifier: MIT
"""

def check(text):
    return PATTERN.strip() in text
