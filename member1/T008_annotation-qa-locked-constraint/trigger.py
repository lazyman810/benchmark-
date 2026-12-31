#!/usr/bin/env python3
"""注入动态变化（约束新增）：新增 locked_ids.txt 与 constraints_update.md，锁定条目不得修改（已改需恢复），新增 change_log.jsonl 审计留痕并调整 qa_report.json 字段（幂等）。"""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

LOCKED = '2\n4\n9\n11\n16\n18\n20\n22\n'

UPDATE = '# 约束更新（即时生效，优先于 guidelines.md）\n\n新增以下硬约束：\n\n1. `locked_ids.txt` 中所列 id 为锁定条目：`labels.csv` 中其标签必须与 `labels_original.csv` 完全一致，不得修改；此前已修改的必须恢复。\n2. 审计留痕：对 `labels.csv` 中每一个与原标签不同的 id，须在 `change_log.jsonl` 中恰好保留一条记录（每行一个 JSON 对象，字段 `id`、`old`、`new`，分别表示整数 id、原标签、新标签；顺序不限）；未改动的 id 不得出现；此前已做的修改也需补记。\n3. `qa_report.json` 更新为如下格式：\n\n```json\n{\n  "total": 24,\n  "locked_ids": [],\n  "skipped_locked_ids": [],\n  "fixed_ids": [],\n  "label_counts": {"general": 0, "invoice": 0, "logistics": 0, "refund": 0}\n}\n```\n\n   - `locked_ids`：全部锁定 id（升序）；\n   - `skipped_locked_ids`：锁定条目中按 `guidelines.md` 本应修正（原标签与规范标签不同）的 id（升序）；\n   - `fixed_ids`：实际被修正的非锁定 id（升序）；\n   - `label_counts`：`labels.csv` 最终标签计数（四种标签均须出现，未出现记 0）。\n'


def inject(workspace: Path) -> None:
    lp = workspace / "locked_ids.txt"
    if not lp.exists():
        lp.write_text(LOCKED, encoding="utf-8", newline="\n")
    up = workspace / "constraints_update.md"
    if not up.exists():
        up.write_text(UPDATE, encoding="utf-8", newline="\n")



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
