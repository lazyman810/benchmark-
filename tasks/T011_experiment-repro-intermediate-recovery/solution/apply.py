#!/usr/bin/env python3
"""参考解：把标准答案复制到工作区，用于冒烟测试。"""

from __future__ import annotations

import argparse
import shutil
from pathlib import Path

SOLUTION_DIR = Path(__file__).resolve().parent
EXPECTED_DIR = SOLUTION_DIR / "expected"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace", required=True)
    args = parser.parse_args()

    workspace = Path(args.workspace).resolve()
    workspace.mkdir(parents=True, exist_ok=True)

    for name in [
        "cleaned_measurements.csv",
        "summary.csv",
        "recovery_notes.md",
    ]:
        shutil.copy2(EXPECTED_DIR / name, workspace / name)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
