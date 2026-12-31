#!/usr/bin/env python3
"""兼容封装：转调公共脚本 scripts/run_baseline.py（默认运行 member1/ 下题目，结果写入 member1/results/）。

用法示例：python member1/baseline_runner.py --tasks T005 --model deepseek-flash
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent


def main() -> int:
    args = sys.argv[1:]
    if "--tasks-dir" not in args:
        args += ["--tasks-dir", str(HERE)]
    if "--results-dir" not in args:
        args += ["--results-dir", str(HERE / "results")]
    return subprocess.call([sys.executable, str(ROOT / "scripts" / "run_baseline.py")] + args)


if __name__ == "__main__":
    raise SystemExit(main())
