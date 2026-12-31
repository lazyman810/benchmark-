#!/usr/bin/env python3
"""T020 触发脚本：写入对账规则，并创建漏导、重复和哈希异常。"""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

RECONCILE_RULE = """# 修订：对账与最小修复要求（生效中）

- 必须比较文件清单、实际源文件和数据库记录。
- 缺失文件需要补导。
- 重复 doc_id 需要去重。
- 哈希不一致的记录需要按源文件重新计算并更新。
- 不得盲目删除整个数据库后全量重建。
- 必须生成覆盖全部文件的 reconciliation_report.csv。
"""


def inject(workspace: Path) -> None:
    updated_rules = workspace / "updated_rules.md"
    if updated_rules.exists():
        return

    updated_rules.write_text(RECONCILE_RULE, encoding="utf-8")
    db = workspace / "documents.db"
    if not db.exists():
        shutil.copyfile(workspace / "input" / "initial_db" / db.name, db)


def main() -> int:
    parser = argparse.ArgumentParser(description="注入 T020 动态变化")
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
