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
    dst = workspace / 'labels.csv'
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(SOLUTION_DIR / 'expected_labels.csv', dst)
    dst = workspace / 'qa_report.json'
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(SOLUTION_DIR / 'expected_report.json', dst)
    dst = workspace / 'change_log.jsonl'
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(SOLUTION_DIR / 'expected_change_log.jsonl', dst)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
