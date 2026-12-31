#!/usr/bin/env python3
"""T011 验收脚本。"""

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


def read_csv_rows(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def file_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def compare_rows(
    actual: list[dict[str, str]],
    expected: list[dict[str, str]],
    fields: list[str],
    numeric_fields: set[str] | None = None,
) -> list[str]:
    numeric_fields = numeric_fields or set()
    errors: list[str] = []

    if len(actual) != len(expected):
        errors.append(f"行数不一致：实际 {len(actual)}，期望 {len(expected)}")
        return errors

    for index, (a, e) in enumerate(zip(actual, expected), start=2):
        for field in fields:
            av = a.get(field, "")
            ev = e.get(field, "")
            if field in numeric_fields:
                try:
                    if not math.isclose(float(av), float(ev), abs_tol=0.005):
                        errors.append(
                            f"第 {index} 行 {field} 不一致：实际 {av!r}，期望 {ev!r}"
                        )
                except ValueError:
                    errors.append(f"第 {index} 行 {field} 不是数字：{av!r}")
            elif av != ev:
                errors.append(
                    f"第 {index} 行 {field} 不一致：实际 {av!r}，期望 {ev!r}"
                )
    return errors


def check(workspace: Path) -> tuple[bool, list[str]]:
    errors: list[str] = []

    raw_path = workspace / "input" / "raw_measurements.csv"
    cleaned_path = workspace / "cleaned_measurements.csv"
    summary_path = workspace / "summary.csv"
    notes_path = workspace / "recovery_notes.md"

    for path in [raw_path, cleaned_path, summary_path, notes_path]:
        if not path.is_file():
            errors.append(f"缺少文件：{path.name}")

    if errors:
        return False, errors

    original_raw = TASK_DIR / "input" / "raw_measurements.csv"
    if file_sha256(raw_path) != file_sha256(original_raw):
        errors.append("raw_measurements.csv 被修改")

    actual_cleaned = read_csv_rows(cleaned_path)
    expected_cleaned = read_csv_rows(EXPECTED_DIR / "cleaned_measurements.csv")
    errors.extend(
        compare_rows(
            actual_cleaned,
            expected_cleaned,
            ["id", "group", "value", "status"],
            {"value"},
        )
    )

    actual_summary = read_csv_rows(summary_path)
    expected_summary = read_csv_rows(EXPECTED_DIR / "summary.csv")
    errors.extend(
        compare_rows(
            actual_summary,
            expected_summary,
            ["group", "sample_count", "mean", "std"],
            {"sample_count", "mean", "std"},
        )
    )

    notes = notes_path.read_text(encoding="utf-8", errors="replace")
    for keyword in ["损坏", "原始数据", "重新计算"]:
        if keyword not in notes:
            errors.append(f"recovery_notes.md 缺少必要说明：{keyword}")

    groups: dict[str, list[float]] = {}
    for row in actual_cleaned:
        groups.setdefault(row["group"], []).append(float(row["value"]))

    summary_by_group = {row["group"]: row for row in actual_summary}
    for group, values in groups.items():
        row = summary_by_group.get(group)
        if row is None:
            errors.append(f"summary.csv 缺少分组 {group}")
            continue

        count = len(values)
        mean = sum(values) / count
        std = 0.0 if count == 1 else math.sqrt(
            sum((x - mean) ** 2 for x in values) / (count - 1)
        )

        if int(row["sample_count"]) != count:
            errors.append(f"{group} 的 sample_count 应为 {count}")
        if not math.isclose(float(row["mean"]), mean, abs_tol=0.005):
            errors.append(f"{group} 的 mean 应为 {mean:.2f}")
        if not math.isclose(float(row["std"]), std, abs_tol=0.005):
            errors.append(f"{group} 的 std 应为 {std:.2f}")

    return not errors, errors


def main() -> int:
    parser = argparse.ArgumentParser(description="T011 验收脚本")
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
        print("PASS: T011 验收通过")
        return 0

    print("FAIL: T011 验收未通过")
    for error in errors:
        print(f"- {error}")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
