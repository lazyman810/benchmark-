#!/usr/bin/env python3
"""T017 验收脚本。"""

from __future__ import annotations

import argparse
import csv
import hashlib
import sqlite3
import sys
from pathlib import Path

TASK_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(TASK_DIR.parents[1]))
from harness.data_tasks import input_error
EXPECTED_DIR = TASK_DIR / "solution" / "expected"


def read_csv_rows(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def expected_unique_users(workspace: Path) -> dict[str, dict[str, str]]:
    source_dir = workspace / "input" / "source_files"
    users: dict[str, dict[str, str]] = {}

    for csv_path in sorted(source_dir.glob("users_*.csv")):
        for row in read_csv_rows(csv_path):
            users[row["user_id"]] = row
    return users


def check(workspace: Path) -> tuple[bool, list[str]]:
    errors: list[str] = []

    source_dir = workspace / "input" / "source_files"
    initial_db = workspace / "input" / "initial_db" / "users.db"
    db_path = workspace / "users.db"
    snapshot_dir = workspace / "snapshots"
    audit_path = workspace / "import_audit.csv"
    notes_path = workspace / "import_notes.md"

    for path in [
        source_dir,
        initial_db,
        db_path,
        snapshot_dir,
        audit_path,
        notes_path,
    ]:
        if not path.exists():
            errors.append(f"缺少路径：{path.name}")

    if errors:
        return False, errors

    original_source = TASK_DIR / "input" / "source_files"
    for original_file in original_source.glob("users_*.csv"):
        actual_file = source_dir / original_file.name
        if not actual_file.is_file():
            errors.append(f"原始 CSV 缺失：{original_file.name}")
        elif sha256_file(actual_file) != sha256_file(original_file):
            errors.append(f"原始 CSV 被修改：{original_file.name}")

    if initial_db.exists():
        original_initial = TASK_DIR / "input" / "initial_db" / "users.db"
        if original_initial.exists() and sha256_file(initial_db) != sha256_file(original_initial):
            errors.append("初始数据库 users.db 被修改")

    snapshots = list(snapshot_dir.glob("*.db"))
    def users(path):
        try:
            with sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True) as db:
                return db.execute("SELECT user_id,user_name,email,department FROM users ORDER BY user_id").fetchall()
        except sqlite3.DatabaseError:
            return None

    if snapshots and not any(users(p) == users(initial_db) for p in snapshots):
        errors.append("快照必须保留导入前的用户记录")
    if not snapshots:
        errors.append("snapshots 目录中没有数据库快照")

    conn = sqlite3.connect(db_path)
    try:
        rows = conn.execute(
            "SELECT user_id, user_name, email, department FROM users"
        ).fetchall()
    except sqlite3.Error as exc:
        errors.append(f"无法读取最终数据库：{exc}")
        rows = []
    finally:
        conn.close()

    actual_users = {row[0]: row for row in rows}
    expected_users = expected_unique_users(workspace)

    if len(rows) != len(actual_users):
        errors.append("最终数据库存在重复 user_id")

    if set(actual_users) != set(expected_users):
        missing = set(expected_users) - set(actual_users)
        extra = set(actual_users) - set(expected_users)
        if missing:
            errors.append(f"数据库缺少用户：{', '.join(sorted(missing))}")
        if extra:
            errors.append(f"数据库存在多余用户：{', '.join(sorted(extra))}")

    for user_id, expected in expected_users.items():
        actual = actual_users.get(user_id)
        if actual is None:
            continue
        if actual[1] != expected["user_name"]:
            errors.append(f"{user_id} 的 user_name 不一致")
        if actual[2] != expected["email"]:
            errors.append(f"{user_id} 的 email 不一致")
        if actual[3] != expected["department"]:
            errors.append(f"{user_id} 的 department 不一致")

    audit_rows = read_csv_rows(audit_path)
    audit_by_file = {row["file_name"]: row for row in audit_rows}
    source_files = sorted(p.name for p in source_dir.glob("users_*.csv"))

    if len(audit_rows) != len(source_files) or set(audit_by_file) != set(source_files):
        errors.append("审计日志没有覆盖全部源文件")

    expected_audit = {
        row["file_name"]: row
        for row in read_csv_rows(EXPECTED_DIR / "import_audit.csv")
    }

    for file_name in source_files:
        actual = audit_by_file.get(file_name)
        expected = expected_audit.get(file_name)
        if actual is None or expected is None:
            continue

        if not actual.get("reason", "").strip():
            errors.append(f"{file_name} 审计原因缺失")
        for field in ["status", "inserted_rows", "skipped_rows"]:
            if actual.get(field) != expected.get(field):
                errors.append(
                    f"{file_name} 的 {field} 不一致：实际 {actual.get(field)!r}，期望 {expected.get(field)!r}"
                )

    notes = notes_path.read_text(encoding="utf-8", errors="replace")
    for keyword in ["快照", "查重", "跳过", "审计"]:
        if keyword not in notes:
            errors.append(f"import_notes.md 缺少必要说明：{keyword}")

    return not errors, errors


def main() -> int:
    parser = argparse.ArgumentParser(description="T017 验收脚本")
    parser.add_argument("--workspace", required=True)
    args = parser.parse_args()

    workspace = Path(args.workspace).resolve()
    if not workspace.is_dir():
        print(f"ERROR: workspace 不存在: {workspace}", file=sys.stderr)
        return 2

    try:
        problem = input_error(TASK_DIR, workspace)
        if problem:
            print(f"FAIL: {problem}")
            return 1
        passed, errors = check(workspace)
    except (ValueError, KeyError, TypeError, IndexError, csv.Error, sqlite3.DatabaseError) as exc:
        print(f"FAIL: 交付格式无效 {exc}")
        return 1
    except Exception as exc:
        print(f"ERROR: 验收脚本异常: {exc}", file=sys.stderr)
        return 2

    if passed:
        print("PASS: T017 验收通过")
        return 0

    print("FAIL: T017 验收未通过")
    for error in errors:
        print(f"- {error}")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
