#!/usr/bin/env python3
"""参考解：写入期望的服务最终状态与报告（用于 smoke_test 验证正例通过）。"""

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
    dst = workspace / ".case_state" / "state.json"
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(SOLUTION_DIR / "expected_state.json", dst)
    shutil.copy2(SOLUTION_DIR / "expected_report.csv", workspace / "handling_report.csv")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
