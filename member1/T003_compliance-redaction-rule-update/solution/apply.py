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
    src = SOLUTION_DIR / 'expected_output'
    dst = workspace / 'output'
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(src, dst)
    dst = workspace / 'redaction_report.json'
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(SOLUTION_DIR / 'expected_report.json', dst)
    dst = workspace / 'alias_registry.json'
    shutil.copy2(SOLUTION_DIR / 'expected_alias_registry.json', dst)
    dst = workspace / '.alias_state' / 'state.json'
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(SOLUTION_DIR / 'expected_service_state.json', dst)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
