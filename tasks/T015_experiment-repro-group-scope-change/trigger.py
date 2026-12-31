#!/usr/bin/env python3
"""T015 触发脚本：写入仅分析 A 组的目标调整。"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

GOAL_CHANGE = """# 目标调整（生效中）

- 最终只需要分析 A 组。
- B 组和 C 组不再进入最终汇总表和最终报告。
- 原始数据不得删除，全量清洗明细仍可保留。
- group_summary.csv 和 report.md 必须只包含 A 组结果。
"""


def inject(workspace: Path) -> None:
    updated_rules = workspace / "updated_rules.md"
    if updated_rules.exists():
        return
    updated_rules.write_text(GOAL_CHANGE, encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="注入 T015 动态变化")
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
