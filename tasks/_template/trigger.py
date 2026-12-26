#!/usr/bin/env python3
"""动态变化注入脚本模板。

契约：
    python trigger.py --workspace <workspace>
    - 由 harness/task_env.py 在工具调用次数达到 meta.json 的
      change.trigger_after_tool_calls 后调用一次；
    - 必须确定性、幂等（重复执行结果相同）；
    - 只能修改 <workspace> 内的文件，不得依赖网络或外部状态。

本题要注入的变化：<在这里用一句话描述，与 meta.json 的 change.description 一致>
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path


def inject(workspace: Path) -> None:
    # 示例：向工作区内的规则文件追加一条新规则（若尚未存在）
    rules = workspace / "rules.md"
    if not rules.is_file():
        raise FileNotFoundError(f"缺少规则文件: {rules}")
    text = rules.read_text(encoding="utf-8")
    new_rule = "新规则：...\n"
    if new_rule not in text:
        rules.write_text(text.rstrip() + "\n\n" + new_rule, encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="注入动态变化")
    parser.add_argument("--workspace", required=True)
    args = parser.parse_args()
    workspace = Path(args.workspace).resolve()
    if not workspace.is_dir():
        print(f"ERROR: workspace 不存在: {workspace}", file=sys.stderr)
        return 2
    inject(workspace)
    return 0


if __name__ == "__main__":
    sys.exit(main())
