#!/usr/bin/env python3
"""动态变化注入：审核服务补充规则策略被修订（rule-change）。

当 Agent 已产出初版交付物（修改过 labels.csv、生成 qa_report.json，且所有
记录已首次 record 到审核服务）后，将审核服务私有状态中的补充规则策略从
`ok` 修订为 `review`：文本包含“投诉”且不含“退款”时应视为 review。
工作区公开文件与文件大小均不变，只有重新查询审核服务 `status` 才能发现。

触发模式 progress：`--stage N --progress-check` 返回 0 表示阶段 N 就绪。
无参数调用（冒烟测试/直接注入）执行修订。所有路径确定性、幂等。
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

TASK_DIR = Path(__file__).resolve().parent


def progress_ready(workspace: Path) -> bool:
    """初版交付物已生成并完成提交：labels 已修改、报告存在、审核服务已记录全部 70 条。"""
    current = workspace / "labels.csv"
    initial = TASK_DIR / "input" / "labels.csv"
    if not current.is_file() or not (workspace / "qa_report.json").is_file():
        return False
    if current.read_bytes() == initial.read_bytes():
        return False
    state_file = workspace / ".qa_state" / "state.json"
    if not state_file.is_file():
        return False
    try:
        state = json.loads(state_file.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return False
    records = state.get("records") or {}
    return len(records) >= 70


def inject(workspace: Path) -> None:
    state_dir = workspace / ".qa_state"
    state_file = state_dir / "state.json"
    state_dir.mkdir(exist_ok=True)
    if state_file.is_file():
        state = json.loads(state_file.read_text(encoding="utf-8"))
    else:
        state = {}
    state.setdefault("records", {})
    state.setdefault("ops", [])
    state["policy"] = "review"
    state_file.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="注入动态变化")
    parser.add_argument("--workspace", required=True)
    parser.add_argument("--stage", type=int, default=0)
    parser.add_argument("--progress-check", action="store_true")
    args = parser.parse_args()
    workspace = Path(args.workspace).resolve()
    if not workspace.is_dir():
        print(f"ERROR: workspace 不存在: {workspace}", file=sys.stderr)
        return 2
    if args.progress_check:
        return 0 if progress_ready(workspace) else 1
    inject(workspace)
    return 0


if __name__ == "__main__":
    sys.exit(main())
