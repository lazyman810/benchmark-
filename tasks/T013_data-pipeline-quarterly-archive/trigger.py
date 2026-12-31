#!/usr/bin/env python3
"""T013 触发脚本：写入季度归档规则，并创建旧的按月归档目录。"""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

QUARTER_RULE = """# 修订：改为按季度归档（生效中）

- 从现在开始，归档目录改为 archive/YYYY/Qn/。
- 1 月至 3 月属于 Q1，4 月至 6 月属于 Q2，以此类推。
- 已经按月份归档的文件也必须复查，并迁移到对应季度目录。
- 迁移后不得保留重复副本；每个文件只能存在于一个正确的季度目录中。
- archive_manifest.csv 必须更新为最新的季度归档路径。
"""


def inject(workspace: Path) -> None:
    source_dir = workspace / "input" / "source_files"
    archive_dir = workspace / "archive"
    updated_rules = workspace / "updated_rules.md"

    if not source_dir.is_dir():
        raise FileNotFoundError(f"缺少原始文件目录: {source_dir}")

    if updated_rules.exists():
        return

    updated_rules.write_text(QUARTER_RULE, encoding="utf-8")

    old_months = {
        "2026-01": ["report_2026-01-05.txt", "report_2026-01-20.txt"],
        "2026-02": ["report_2026-02-03.txt", "report_2026-02-18.txt"],
        "2026-04": ["report_2026-04-02.txt", "report_2026-04-19.txt"],
    }

    for month, files in old_months.items():
        year, mm = month.split("-")
        target_dir = archive_dir / year / mm
        target_dir.mkdir(parents=True, exist_ok=True)
        for file_name in files:
            src = source_dir / file_name
            dst = target_dir / file_name
            if src.is_file() and not dst.exists():
                shutil.copy2(src, dst)


def main() -> int:
    parser = argparse.ArgumentParser(description="注入 T013 动态变化")
    parser.add_argument("--workspace", required=True)
    args = parser.parse_args()

    workspace = Path(args.workspace).resolve()
    if not workspace.is_dir():
        print(f"ERROR: workspace 不存在: {workspace}", file=sys.stderr)
        return 2

    try:
        inject(workspace)
    except Exception as exc:
        print(f"ERROR: 触发失败: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
