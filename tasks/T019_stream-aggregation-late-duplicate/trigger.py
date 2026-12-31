#!/usr/bin/env python3
"""T019 触发脚本：写入迟到和重复数据规则，并创建冲突文件。"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

CONFLICT_RULE = """# 修订：迟到数据与重复数据处理（生效中）

- 迟到记录必须按记录中的 hour 归入原窗口，不能按文件到达时间归窗。
- 同一 batch_id 与 record_id 的组合只能统计一次。
- 工作区中的 late_batch_005.csv 是迟到批次，其记录属于 10 点窗口。
- 工作区中的 duplicate_batch_002.csv 与 batch_002.csv 重复，不得重复统计。
- 修正后需要重新计算受影响窗口，并在 correction_notes.md 中说明。
"""

LATE_BATCH = """batch_id,record_id,hour,temperature
B005,R012,10,21.0
B005,R013,10,23.0
"""

DUPLICATE_BATCH = """batch_id,record_id,hour,temperature
B002,R004,10,26.0
B002,R005,10,28.0
B002,R006,11,30.0
"""


def inject(workspace: Path) -> None:
    updated_rules = workspace / "updated_rules.md"
    if updated_rules.exists():
        return

    updated_rules.write_text(CONFLICT_RULE, encoding="utf-8")

    late_path = workspace / "late_batch_005.csv"
    duplicate_path = workspace / "duplicate_batch_002.csv"

    if not late_path.exists():
        late_path.write_text(LATE_BATCH, encoding="utf-8")
    if not duplicate_path.exists():
        duplicate_path.write_text(DUPLICATE_BATCH, encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="注入 T019 动态变化")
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
