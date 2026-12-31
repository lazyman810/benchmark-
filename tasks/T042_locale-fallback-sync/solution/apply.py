#!/usr/bin/env python3
"""参考解：完全采用离线校验快照重建目标语言与同步报告。"""

from __future__ import annotations

import argparse
import shutil
from pathlib import Path

SOLUTION_DIR = Path(__file__).resolve().parent


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace", required=True)
    workspace = Path(parser.parse_args().workspace).resolve()
    expected = SOLUTION_DIR / "expected"
    for name in ("zh-CN.json", "ja-JP.json"):
        shutil.copy2(expected / "locales" / name, workspace / "locales" / name)
    report = workspace / "reports" / "locale_sync_report.json"
    report.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(expected / "reports" / "locale_sync_report.json", report)
    from reconcile import generate
    generate(workspace)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
