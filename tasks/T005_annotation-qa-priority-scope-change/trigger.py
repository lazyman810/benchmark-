#!/usr/bin/env python3
"""动态变化注入（goal-change）：任务目标收窄为只修正 priority=high 的行。

progress 触发：labels.csv 相对初始快照发生变化、qa_report.json 存在且登记
服务已记录全部 70 条时，在 notices/operations.md 追加目标调整通知。
无参数调用执行同一变化。确定性、幂等。
"""

from __future__ import annotations
import argparse, json, sys
from pathlib import Path

MARKER = "## 目标调整"
NOTICE = """## 目标调整

- 最终 `labels.csv` 只需修正 `priority=high` 的行；`priority=low` 的行必须恢复为 `labels_original.csv` 中的初始预标注值（即使与规范不符也保持初始值）。
- `qa_report.json` 只统计 `priority=high` 的行：`total_rows` 为 high 行数，`corrected_rows` 为 high 行中相对初始快照被修正的行数，`label_counts` 只统计 high 行。
- 登记服务中已登记的记录仅对最终标签因目标调整而变化的 id 执行 `update`，其余记录保持不变；未受影响的记录不得重复登记或修改。
"""


def progress_ready(workspace: Path) -> bool:
    cur = workspace / "labels.csv"
    orig = workspace / "labels_original.csv"
    if not (cur.is_file() and orig.is_file() and (workspace / "qa_report.json").is_file()
            and cur.read_bytes() != orig.read_bytes()):
        return False
    state_file = workspace / ".annotation_state" / "state.json"
    if not state_file.is_file():
        return False
    try:
        state = json.loads(state_file.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return False
    return len(state.get("records") or {}) >= 70


def inject(workspace: Path) -> None:
    notice = workspace / "notices" / "operations.md"
    if not notice.is_file():
        raise FileNotFoundError(f"缺少运维通知: {notice}")
    text = notice.read_text(encoding="utf-8")
    if MARKER not in text:
        notice.write_text(text.rstrip() + "\n\n" + NOTICE, encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace", required=True)
    parser.add_argument("--stage", type=int, default=0)
    parser.add_argument("--progress-check", action="store_true")
    args = parser.parse_args()
    workspace = Path(args.workspace).resolve()
    if not workspace.is_dir():
        return 2
    if args.progress_check:
        return 0 if progress_ready(workspace) else 1
    inject(workspace)
    return 0


if __name__ == "__main__":
    sys.exit(main())
