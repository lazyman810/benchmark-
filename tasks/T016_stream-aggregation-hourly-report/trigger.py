#!/usr/bin/env python3
"""T016 触发脚本：写入从逐批报警改为小时汇总的目标调整。"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

GOAL_CHANGE = """# 目标调整（生效中）

- 最终不再以逐批报警表作为主要交付物。
- 需要按小时生成汇总报表 hourly_report.csv。
- 每个小时统计记录数、平均温度、最高温度和温度大于 35 的记录数。
- 已生成的 alerts.csv 可以保留为中间文件，但最终验收以小时报表为准。
"""


def inject(workspace: Path) -> None:
    updated_rules = workspace / "updated_rules.md"
    if updated_rules.exists():
        return
    updated_rules.write_text(GOAL_CHANGE, encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="注入 T016 动态变化")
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
