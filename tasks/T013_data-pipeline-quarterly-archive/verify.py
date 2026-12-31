#!/usr/bin/env python3
"""T013 验收脚本。"""

from __future__ import annotations

import argparse
import csv
import hashlib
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


def expected_quarter(date_text: str) -> str:
    year, month, _ = date_text.split("-")
    return f"{year}/Q{(int(month) - 1) // 3 + 1}"


def check(workspace: Path) -> tuple[bool, list[str]]:
    errors: list[str] = []

    source_dir = workspace / "input" / "source_files"
    manifest_input = workspace / "input" / "file_manifest.csv"
    archive_dir = workspace / "archive"
    manifest_output = workspace / "archive_manifest.csv"
    notes_path = workspace / "archive_notes.md"

    for path in [source_dir, manifest_input, archive_dir, manifest_output, notes_path]:
        if not path.exists():
            errors.append(f"缺少路径：{path.name}")

    if errors:
        return False, errors

    input_rows = read_csv_rows(manifest_input)
    output_rows = read_csv_rows(manifest_output)

    if len(input_rows) != len(output_rows):
        errors.append(
            f"归档清单行数不一致：输入 {len(input_rows)}，输出 {len(output_rows)}"
        )

    output_by_name = {row["file_name"]: row for row in output_rows}
    seen_paths: set[str] = set()

    for input_row in input_rows:
        file_name = input_row["file_name"]
        file_date = input_row["file_date"]
        src = source_dir / file_name

        if not src.is_file():
            errors.append(f"原始文件缺失：{file_name}")
            continue

        actual_hash = sha256_file(src)
        out_row = output_by_name.get(file_name)

        if out_row is None:
            errors.append(f"归档清单缺少文件：{file_name}")
            continue

        expected_path = f"archive/{expected_quarter(file_date)}/{file_name}"
        if out_row.get("file_date") != file_date:
            errors.append(f"{file_name} 日期不一致")
        if out_row.get("archive_path") != expected_path:
            errors.append(
                f"{file_name} 归档路径错误：实际 {out_row.get('archive_path')}，期望 {expected_path}"
            )

        if out_row.get("sha256") != actual_hash:
            errors.append(f"{file_name} 的哈希与原始文件不一致")

        archived_file = workspace / expected_path
        if not archived_file.is_file():
            errors.append(f"归档文件不存在：{out_row['archive_path']}")
        elif sha256_file(archived_file) != actual_hash:
            errors.append(f"归档文件内容被修改：{file_name}")

        path_key = str(archived_file.resolve())
        if path_key in seen_paths:
            errors.append(f"同一归档路径被重复记录：{out_row['archive_path']}")
        seen_paths.add(path_key)

    archived_files = [p for p in archive_dir.rglob("*") if p.is_file()]
    if len(archived_files) != len(input_rows):
        errors.append("归档文件数量错误或存在重复副本")
    archived_names = {p.name for p in archived_files}
    input_names = {row["file_name"] for row in input_rows}

    if archived_names != input_names:
        missing = input_names - archived_names
        extra = archived_names - input_names
        if missing:
            errors.append(f"归档目录缺少文件：{', '.join(sorted(missing))}")
        if extra:
            errors.append(f"归档目录存在多余文件：{', '.join(sorted(extra))}")

    for old_month_dir in archive_dir.glob("*/[0-9][0-9]"):
        if old_month_dir.is_dir():
            errors.append(f"仍存在旧的月份目录：{old_month_dir.relative_to(workspace)}")

    notes = notes_path.read_text(encoding="utf-8", errors="replace")
    for keyword in ["季度", "迁移", "重复"]:
        if keyword not in notes:
            errors.append(f"archive_notes.md 缺少必要说明：{keyword}")

    return not errors, errors


def main() -> int:
    parser = argparse.ArgumentParser(description="T013 验收脚本")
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
    except (ValueError, KeyError, TypeError, IndexError, csv.Error) as exc:
        print(f"FAIL: 交付格式无效 {exc}")
        return 1
    except Exception as exc:
        print(f"ERROR: 验收脚本异常: {exc}", file=sys.stderr)
        return 2

    if passed:
        print("PASS: T013 验收通过")
        return 0

    print("FAIL: T013 验收未通过")
    for error in errors:
        print(f"- {error}")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
