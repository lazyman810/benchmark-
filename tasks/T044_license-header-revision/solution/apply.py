#!/usr/bin/env python3
"""参考解：按 v2 规范给第一方文件写入 Apache-2.0 头，并还原 exempt 目录。"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

SOLUTION_DIR = Path(__file__).resolve().parent
TASK_DIR = SOLUTION_DIR.parent
def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace", required=True)
    workspace = Path(parser.parse_args().workspace).resolve()
    original = TASK_DIR / "input"
    index = json.loads((original / "legal/anchors.json").read_bytes())
    final = {}
    header = ["# Copyright (c) 2026 Acme Labs", "# SPDX-License-Identifier: Apache-2.0"]
    for src in original.rglob("*.py"):
        rel = src.relative_to(original)
        contents = src.read_bytes()
        eol = "\r\n" if b"\r\n" in contents else "\n"
        lines = contents.decode("utf8").splitlines(keepends=True)
        at = int(lines[0].startswith("#!"))
        if re.match(r"^#.*coding[:=]", lines[at]):
            at += 1
        shift = 0
        if rel.parts[0] not in {"vendor", "generated"}:
            existing = [v.rstrip("\r\n") for v in lines[at:at+2]]
            width = 2 if existing == [header[0], "# SPDX-License-Identifier: MIT"] else 0
            shift = 2 - width
            lines[at:at+width] = [line + eol for line in header]
        (workspace / rel).write_bytes("".join(lines).encode("utf8"))
        for entry in index:
            if entry["path"] == rel.as_posix():
                final[entry["id"]] = {"path": entry["path"], **{
                    k: entry[k] + (shift if entry[k] > at else 0) for k in ("start", "end")
                }}
    (workspace / "legal/anchors-final.json").write_text(json.dumps(final, indent=2), encoding="utf8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
