#!/usr/bin/env python3
"""参考解：将标准答案复制到工作区（用于 smoke_test 验证正例通过）。"""

from __future__ import annotations

import argparse
import shutil
from pathlib import Path

SOLUTION_DIR = Path(__file__).resolve().parent


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace", required=True)
    args = parser.parse_args()
    workspace = Path(args.workspace).resolve()
    shutil.copy2(SOLUTION_DIR / "expected_labels.csv", workspace / "labels.csv")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
