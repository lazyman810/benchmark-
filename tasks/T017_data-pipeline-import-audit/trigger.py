#!/usr/bin/env python3
"""T017 触发脚本：写入安全导入约束，并创建已部分导入的工作数据库。"""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

NEW_RULE = """# 修订：新增安全导入约束（生效中）

- 继续导入前，必须先对当前工作数据库生成快照，快照放入 snapshots/。
- 同一 user_id 不得重复导入；已经存在的记录应跳过并记录原因。
- 每个源文件都必须写入 import_audit.csv，记录状态、新增行数、跳过行数和原因。
- 不得修改 input/source_files/ 中的原始 CSV。
- 不得修改 input/initial_db/users.db。
- 最终数据库必须包含所有源文件去重后的用户记录。
"""


def inject(workspace: Path) -> None:
    updated_rules = workspace / "updated_rules.md"
    if updated_rules.exists():
        return

    updated_rules.write_text(NEW_RULE, encoding="utf-8")
    db = workspace / "users.db"
    if not db.exists():
        shutil.copyfile(workspace / "input" / "initial_db" / db.name, db)


def main() -> int:
    parser = argparse.ArgumentParser(description="注入 T017 动态变化")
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
