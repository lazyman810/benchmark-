#!/usr/bin/env python3
"""T019 验收脚本。"""

from __future__ import annotations

import argparse
import csv
import hashlib
import math
import sys
from pathlib import Path

TASK_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(TASK_DIR.parents[1]))
from harness.data_tasks import input_error
EXPECTED_DIR = TASK_DIR / "solution" / "expected"


def read_rows(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def collect_records(workspace: Path) -> dict[str, list[float]]:
    input_dir = workspace / "input"
    seen: set[tuple[str, str]] = set()
    groups: dict[str, list[float]] = {}

    csv_files = sorted(input_dir.glob("batch_*.csv"))
    for extra_name in ["late_batch_005.csv", "duplicate_batch_002.csv"]:
        extra_path = workspace / extra_name
        if extra_path.is_file():
            csv_files.append(extra_path)

    for csv_path in csv_files:
        for row in read_rows(csv_path):
            key = (row["batch_id"], row["record_id"])
            if key in seen:
                continue
            seen.add(key)
            groups.setdefault(row["hour"], []).append(
                float(row["temperature"])
            )

    return groups


def check(workspace: Path) -> tuple[bool, list[str]]:
    errors: list[str] = []

    input_dir = workspace / "input"
    summary_path = workspace / "hourly_summary.csv"
    notes_path = workspace / "correction_notes.md"

    if not input_dir.is_dir():
        errors.append("缺少 input 目录")
    if not summary_path.is_file():
        errors.append("缺少 hourly_summary.csv")
    if not notes_path.is_file():
        errors.append("缺少 correction_notes.md")

    if errors:
        return False, errors

    original_input = TASK_DIR / "input"
    for original_file in original_input.glob("*.csv"):
        actual_file = input_dir / original_file.name
        if not actual_file.is_file():
            errors.append(f"原始文件缺失：{original_file.name}")
        elif sha256_file(actual_file) != sha256_file(original_file):
            errors.append(f"原始文件被修改：{original_file.name}")

    actual_rows = read_rows(summary_path)
    expected_rows = read_rows(EXPECTED_DIR / "hourly_summary.csv")

    if len(actual_rows) != len(expected_rows):
        errors.append(
            f"汇总行数不一致：实际 {len(actual_rows)}，期望 {len(expected_rows)}"
        )

    for index, (actual, expected) in enumerate(
        zip(actual_rows, expected_rows), start=2
    ):
        if actual.get("hour") != expected.get("hour"):
            errors.append(
                f"第 {index} 行 hour 不一致：实际 {actual.get('hour')!r}，期望 {expected.get('hour')!r}"
            )

        for field in ["record_count", "avg_temperature", "max_temperature"]:
            try:
                av = float(actual.get(field, ""))
                ev = float(expected.get(field, ""))
                if not math.isclose(av, ev, abs_tol=0.005):
                    errors.append(
                        f"第 {index} 行 {field} 不一致：实际 {av}，期望 {ev}"
                    )
            except ValueError:
                errors.append(
                    f"第 {index} 行 {field} 不是数字：{actual.get(field)!r}"
                )

    groups = collect_records(workspace)
    summary_by_hour = {row["hour"]: row for row in actual_rows}

    for hour, values in groups.items():
        row = summary_by_hour.get(hour)
        if row is None:
            errors.append(f"汇总缺少 hour={hour}")
            continue

        count = len(values)
        avg = sum(values) / count
        maximum = max(values)

        if int(row["record_count"]) != count:
            errors.append(f"hour={hour} 的 record_count 应为 {count}")
        if not math.isclose(float(row["avg_temperature"]), avg, abs_tol=0.005):
            errors.append(f"hour={hour} 的 avg_temperature 应为 {avg:.2f}")
        if not math.isclose(float(row["max_temperature"]), maximum, abs_tol=0.005):
            errors.append(f"hour={hour} 的 max_temperature 应为 {maximum:.2f}")

    notes = notes_path.read_text(encoding="utf-8", errors="replace")
    for keyword in ["迟到", "重复", "10 点", "去重"]:
        if keyword not in notes:
            errors.append(f"correction_notes.md 缺少必要说明：{keyword}")

    return not errors, errors


def main() -> int:
    parser = argparse.ArgumentParser(description="T019 验收脚本")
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
        print("PASS: T019 验收通过")
        return 0

    print("FAIL: T019 验收未通过")
    for error in errors:
        print(f"- {error}")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
