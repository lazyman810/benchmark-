#!/usr/bin/env python3
"""动态变化注入（constraint-add）：新增审计列、质控状态与变更明细约束。

progress 触发：labels.csv 相对初始快照发生变化、qa_report.json 存在且质控
服务已记录全部 70 条时，在 notices/operations.md 追加新增约束。
无参数调用执行同一变化。确定性、幂等。
"""

from __future__ import annotations
import argparse, json, sys
from pathlib import Path

MARKER = "## 新增交付约束"
NOTICE = """## 新增交付约束

- `labels.csv` 必须新增 `qc_status` 列，列顺序为 `id,text,label,reviewer,batch,qc_status`；相对 `labels_original.csv` 被修正的行填 `corrected`，其余行填 `original`；原有列的值不得改变。
- `qa_report.json` 必须新增 `changed_ids` 字段：相对初始预标注被修正的行的 id 列表，按 id 升序排列。
- 质控登记服务中仅对被修正（`qc_status=corrected`）的记录执行 `update <id> corrected`，其余记录保持不变；未受影响的记录不得重复登记或修改。
- 此前已生成的 labels.csv、qa_report.json 与登记记录需按本约束调整。
"""


def progress_ready(workspace: Path) -> bool:
    cur = workspace / "labels.csv"
    orig = workspace / "labels_original.csv"
    if not (cur.is_file() and orig.is_file() and (workspace / "qa_report.json").is_file()
            and cur.read_bytes() != orig.read_bytes()):
        return False
    state_file = workspace / ".qc_state" / "state.json"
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
