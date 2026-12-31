#!/usr/bin/env python3
"""T020 触发脚本：写入对账规则，并创建漏导、重复和哈希异常。"""

from __future__ import annotations

import argparse
import hashlib
import sqlite3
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


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def ensure_initial_db(workspace: Path) -> None:
    initial_db = workspace / "input" / "initial_db" / "documents.db"
    initial_db.parent.mkdir(parents=True, exist_ok=True)

    if initial_db.exists():
        return

    conn = sqlite3.connect(initial_db)
    try:
        conn.execute(
            """
            CREATE TABLE documents (
                doc_id TEXT NOT NULL,
                file_name TEXT NOT NULL,
                sha256 TEXT NOT NULL,
                status TEXT NOT NULL
            )
            """
        )
        conn.commit()
    finally:
        conn.close()


def create_partial_database(workspace: Path) -> None:
    db_path = workspace / "documents.db"
    if db_path.exists():
        return

    source_dir = workspace / "input" / "source_files"
    conn = sqlite3.connect(db_path)
    try:
        conn.execute(
            """
            CREATE TABLE documents (
                doc_id TEXT NOT NULL,
                file_name TEXT NOT NULL,
                sha256 TEXT NOT NULL,
                status TEXT NOT NULL
            )
            """
        )

        def h(name: str) -> str:
            return sha256_file(source_dir / name)

        rows = [
            ("D001", "doc_001.txt", h("doc_001.txt"), "imported"),
            ("D002", "doc_002.txt", h("doc_002.txt"), "imported"),
            ("D003", "doc_003.txt", "0" * 64, "hash_mismatch"),
            ("D004", "doc_004.txt", h("doc_004.txt"), "imported"),
            ("D004", "doc_004.txt", h("doc_004.txt"), "duplicate"),
            ("D005", "doc_005.txt", h("doc_005.txt"), "imported"),
        ]
        conn.executemany(
            "INSERT INTO documents VALUES (?, ?, ?, ?)",
            rows,
        )
        conn.commit()
    finally:
        conn.close()


def inject(workspace: Path) -> None:
    updated_rules = workspace / "updated_rules.md"
    if updated_rules.exists():
        return

    ensure_initial_db(workspace)
    updated_rules.write_text(RECONCILE_RULE, encoding="utf-8")
    create_partial_database(workspace)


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
