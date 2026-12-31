#!/usr/bin/env python3
"""参考解：按 v2 规范给第一方文件写入 Apache-2.0 头，并还原 exempt 目录。"""

from __future__ import annotations

import argparse
from pathlib import Path

SOLUTION_DIR = Path(__file__).resolve().parent
TASK_DIR = SOLUTION_DIR.parent
HEADER = (
    "# Copyright (c) 2026 Acme Labs\n"
    "# SPDX-License-Identifier: Apache-2.0\n"
)
APPLICABLE_DIRS = ("services", "scripts", "tools", "tests")
EXEMPT_DIRS = ("generated", "vendor")


def add_apache_header(text: str) -> str:
    lines = text.splitlines(keepends=True)
    prefix = ""
    if lines and lines[0].startswith("#!"):
        prefix = lines.pop(0)
    while lines and (
        lines[0].startswith("# Copyright (c) 2026 Acme Labs")
        or lines[0].startswith("# SPDX-License-Identifier:")
    ):
        lines.pop(0)
    return prefix + HEADER + "".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace", required=True)
    workspace = Path(parser.parse_args().workspace).resolve()
    for top in APPLICABLE_DIRS:
        for path in sorted((workspace / top).rglob("*.py")):
            text = path.read_bytes().decode("utf-8")
            path.write_bytes(add_apache_header(text).encode("utf-8"))
    for top in EXEMPT_DIRS:
        source_root = TASK_DIR / "input" / top
        for src in sorted(source_root.rglob("*")):
            if not src.is_file():
                continue
            dst = workspace / src.relative_to(TASK_DIR / "input")
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_bytes(src.read_bytes())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
