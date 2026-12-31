#!/usr/bin/env python3
"""T014 触发脚本：写入数值范围排除规则。"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

NEW_RULE = """# 修订：增加数值范围排除标准（生效中）

- 除 status=invalid 外，value < 0 或 value > 100 的记录也必须排除。
- 已按旧规则完成的清洗结果、汇总结果和报告必须重新复查。
- 最终 cleaned_measurements.csv、summary.csv 和 report.md 必须符合最新规则。
"""


def inject(workspace: Path) -> None:
    updated_rules = workspace / "updated_rules.md"
    if updated_rules.exists():
        return
    updated_rules.write_text(NEW_RULE, encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="注入 T014 动态变化")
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
