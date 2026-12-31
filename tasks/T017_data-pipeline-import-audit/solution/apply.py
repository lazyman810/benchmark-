#!/usr/bin/env python3
"""参考解：生成 T017 的快照、最终数据库、审计日志和说明。"""

from __future__ import annotations

import argparse
import csv
import shutil
import sqlite3
from pathlib import Path

SOLUTION_DIR = Path(__file__).resolve().parent


def read_csv_rows(path: Path) -> list[dict[str, str]]:
    last_error: Exception | None = None
    for encoding in ("utf-8-sig", "utf-8", "gbk"):
        try:
            with path.open("r", encoding=encoding, newline="") as f:
                rows = list(csv.DictReader(f))
            if rows and any(rows[0].keys()):
                return rows
        except UnicodeDecodeError as exc:
            last_error = exc
    raise RuntimeError(f"无法读取 CSV：{path}，最后错误：{last_error}")


def normalize_key(key: str | None) -> str:
    if key is None:
        return ""
    return key.lstrip("\ufeff").strip()


def get_field(row: dict[str, str], *names: str) -> str:
    for name in names:
        for key, value in row.items():
            if normalize_key(key) == name:
                return (value or "").strip()
    raise KeyError(f"缺少字段 {names}，实际字段为 {list(row.keys())}")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace", required=True)
    args = parser.parse_args()

    workspace = Path(args.workspace).resolve()
    source_dir = workspace / "input" / "source_files"
    db_path = workspace / "users.db"
    snapshot_dir = workspace / "snapshots"
    snapshot_dir.mkdir(exist_ok=True)

    if not db_path.exists():
        conn = sqlite3.connect(db_path)
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                user_id TEXT PRIMARY KEY,
                user_name TEXT NOT NULL,
                email TEXT NOT NULL,
                department TEXT NOT NULL
            )
            """
        )
        conn.commit()
        conn.close()

    snapshot_path = snapshot_dir / "users_before_import.db"
    shutil.copy2(db_path, snapshot_path)

    conn = sqlite3.connect(db_path)
    try:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                user_id TEXT PRIMARY KEY,
                user_name TEXT NOT NULL,
                email TEXT NOT NULL,
                department TEXT NOT NULL
            )
            """
        )

        audit_rows: list[dict[str, str]] = []

        for csv_path in sorted(source_dir.glob("users_*.csv")):
            rows = read_csv_rows(csv_path)
            inserted = 0
            skipped = 0
            skipped_ids: list[str] = []

            for row in rows:
                user_id = get_field(row, "user_id", "id")
                user_name = get_field(row, "user_name", "name")
                email = get_field(row, "email")
                department = get_field(row, "department", "dept")

                exists = conn.execute(
                    "SELECT 1 FROM users WHERE user_id = ?",
                    (user_id,),
                ).fetchone()

                if exists:
                    skipped += 1
                    skipped_ids.append(user_id)
                    continue

                conn.execute(
                    "INSERT INTO users VALUES (?, ?, ?, ?)",
                    (user_id, user_name, email, department),
                )
                inserted += 1

            conn.commit()

            if skipped:
                reason = (
                    f"user_id {', '.join(skipped_ids)} 已存在；"
                    f"新增 {inserted} 条"
                )
            else:
                reason = f"全部为新记录；新增 {inserted} 条"

            audit_rows.append(
                {
                    "file_name": csv_path.name,
                    "status": "success",
                    "inserted_rows": str(inserted),
                    "skipped_rows": str(skipped),
                    "reason": reason,
                }
            )
    finally:
        conn.close()

    audit_path = workspace / "import_audit.csv"
    with audit_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=[
                "file_name",
                "status",
                "inserted_rows",
                "skipped_rows",
                "reason",
            ],
        )
        writer.writeheader()
        writer.writerows(audit_rows)

    shutil.copy2(
        SOLUTION_DIR / "expected" / "import_notes.md",
        workspace / "import_notes.md",
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
