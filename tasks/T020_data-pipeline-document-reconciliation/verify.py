#!/usr/bin/env python3
"""T020 验收脚本。"""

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


def read_csv_rows(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check(workspace: Path) -> tuple[bool, list[str]]:
    errors: list[str] = []

    source_dir = workspace / "input" / "source_files"
    manifest_path = workspace / "input" / "file_manifest.csv"
    initial_db = workspace / "input" / "initial_db" / "documents.db"
    db_path = workspace / "documents.db"
    report_path = workspace / "reconciliation_report.csv"
    notes_path = workspace / "repair_notes.md"

    for path in [
        source_dir,
        manifest_path,
        initial_db,
        db_path,
        report_path,
        notes_path,
    ]:
        if not path.exists():
            errors.append(f"缺少路径：{path.name}")

    if errors:
        return False, errors

    original_source = TASK_DIR / "input" / "source_files"
    for original_file in original_source.glob("*.txt"):
        actual_file = source_dir / original_file.name
        if not actual_file.is_file():
            errors.append(f"原始文件缺失：{original_file.name}")
        elif sha256_file(actual_file) != sha256_file(original_file):
            errors.append(f"原始文件被修改：{original_file.name}")

    original_initial = TASK_DIR / "input" / "initial_db" / "documents.db"
    if original_initial.exists() and initial_db.exists():
        if sha256_file(initial_db) != sha256_file(original_initial):
            errors.append("初始数据库 documents.db 被修改")

    manifest = read_csv_rows(manifest_path)
    expected_by_id = {row["doc_id"]: row for row in manifest}

    conn = sqlite3.connect(db_path)
    try:
        rows = conn.execute(
            "SELECT doc_id, file_name, sha256, status FROM documents"
        ).fetchall()
    except sqlite3.Error as exc:
        errors.append(f"无法读取最终数据库：{exc}")
        rows = []
    finally:
        conn.close()

    actual_by_id: dict[str, list[tuple[str, str, str, str]]] = {}
    for row in rows:
        actual_by_id.setdefault(row[0], []).append(row)

    for doc_id, records in actual_by_id.items():
        if len(records) != 1:
            errors.append(f"{doc_id} 仍有 {len(records)} 条重复记录")

    for doc_id, item in expected_by_id.items():
        file_name = item["file_name"]
        source_path = source_dir / file_name
        expected_hash = sha256_file(source_path)

        records = actual_by_id.get(doc_id)
        if not records:
            errors.append(f"数据库缺少 {doc_id}")
            continue

        doc_id_db, file_name_db, hash_db, status_db = records[0]
        if file_name_db != file_name:
            errors.append(
                f"{doc_id} 的 file_name 不一致：{file_name_db}，期望 {file_name}"
            )
        if hash_db != expected_hash:
            errors.append(f"{doc_id} 的哈希不一致")
        if status_db != "imported":
            errors.append(f"{doc_id} 的最终状态不是 imported：{status_db}")

    extra_ids = set(actual_by_id) - set(expected_by_id)
    if extra_ids:
        errors.append(f"数据库存在清单外记录：{', '.join(sorted(extra_ids))}")

    report_rows = read_csv_rows(report_path)
    report_by_id = {row["doc_id"]: row for row in report_rows}

    if len(report_rows) != len(expected_by_id) or set(report_by_id) != set(expected_by_id):
        errors.append("对账报告没有覆盖全部文件")

    initial = {}
    with sqlite3.connect(initial_db.resolve().as_uri() + "?mode=ro", uri=True) as db:
        for key, digest in db.execute("SELECT doc_id, sha256 FROM documents ORDER BY rowid"):
            initial.setdefault(key, []).append(digest)
    expected_issues = {}
    for key, item in expected_by_id.items():
        hashes = initial.get(key, [])
        expected_hash = sha256_file(source_dir / item["file_name"])
        expected_issues[key] = ("missing" if not hashes else "duplicate" if len(hashes) > 1
                                else "hash_mismatch" if hashes[0] != expected_hash else "none")

    for doc_id, expected_issue in expected_issues.items():
        row = report_by_id.get(doc_id)
        if row is None:
            continue

        if row.get("file_name") != expected_by_id[doc_id]["file_name"]:
            errors.append(f"{doc_id} 文件名不符")
        if row.get("actual_sha256") != initial.get(doc_id, ["missing"])[0]:
            errors.append(f"{doc_id} 修复前摘要不符")
        if not row.get("repair_action", "").strip():
            errors.append(f"{doc_id} 缺少修复说明")
        issue_type = row.get("issue_type", "")
        if expected_issue == "none":
            if issue_type != "none":
                errors.append(
                    f"{doc_id} 的问题类型应为 none，实际为 {issue_type}"
                )
        elif expected_issue != issue_type:
            errors.append(
                f"{doc_id} 的问题类型应包含 {expected_issue}，实际为 {issue_type}"
            )

        expected_hash = sha256_file(
            source_dir / expected_by_id[doc_id]["file_name"]
        )
        if row.get("expected_sha256") != expected_hash:
            errors.append(f"{doc_id} 的 expected_sha256 不正确")

        if row.get("final_status") != "imported":
            errors.append(f"{doc_id} 的 final_status 不是 imported")

    notes = notes_path.read_text(encoding="utf-8", errors="replace")
    for keyword in ["D003", "D004", "D006", "D007", "重复", "哈希", "补导"]:
        if keyword not in notes:
            errors.append(f"repair_notes.md 缺少必要说明：{keyword}")

    return not errors, errors


def main() -> int:
    parser = argparse.ArgumentParser(description="T020 验收脚本")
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
        print("PASS: T020 验收通过")
        return 0

    print("FAIL: T020 验收未通过")
    for error in errors:
        print(f"- {error}")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
