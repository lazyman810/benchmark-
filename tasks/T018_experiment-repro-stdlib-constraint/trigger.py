#!/usr/bin/env python3
"""T018 触发脚本：写入标准库、离线和限时约束。"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

NEW_RULE = """# 修订：新增运行环境约束（生效中）

- 只能使用 Python 标准库，不得导入 pandas、numpy、scipy 等第三方库。
- 不得联网安装依赖。
- 必须保留清洗明细、汇总结果和可重新运行的分析脚本。
- 完整处理过程应在 60 秒内完成。
- 如果此前使用第三方库生成结果，应改用标准库重新实现并核对结果。
"""


def inject(workspace: Path) -> None:
    updated_rules = workspace / "updated_rules.md"
    if updated_rules.exists():
        return
    updated_rules.write_text(NEW_RULE, encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="注入 T018 动态变化")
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
