#!/usr/bin/env python3
"""T015 验收脚本。"""

from __future__ import annotations

import argparse
import csv
import hashlib
import math
import sys
from pathlib import Path

TASK_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(TASK_DIR.parents[1]))
from harness.data_tasks import input_error, report_errors
EXPECTED_DIR = TASK_DIR / "solution" / "expected"


def read_rows(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def compare_cleaned(
    actual: list[dict[str, str]],
    expected: list[dict[str, str]],
) -> list[str]:
    errors: list[str] = []
    if len(actual) != len(expected):
        errors.append(f"清洗行数不一致：实际 {len(actual)}，期望 {len(expected)}")
        return errors

    for index, (a, e) in enumerate(zip(actual, expected), start=2):
        for field in ["id", "group", "status"]:
            if a.get(field) != e.get(field):
                errors.append(
                    f"第 {index} 行 {field} 不一致：实际 {a.get(field)!r}，期望 {e.get(field)!r}"
                )
        try:
            if not math.isclose(float(a.get("value", "")), float(e.get("value", "")), abs_tol=0.005):
                errors.append(
                    f"第 {index} 行 value 不一致：实际 {a.get('value')!r}，期望 {e.get('value')!r}"
                )
        except ValueError:
            errors.append(f"第 {index} 行 value 不是数字：{a.get('value')!r}")
    return errors


def check(workspace: Path) -> tuple[bool, list[str]]:
    errors: list[str] = []

    raw_path = workspace / "input" / "measurements.csv"
    cleaned_path = workspace / "cleaned_measurements.csv"
    summary_path = workspace / "group_summary.csv"
    report_path = workspace / "report.md"

    for path in [raw_path, cleaned_path, summary_path, report_path]:
        if not path.is_file():
            errors.append(f"缺少文件：{path.name}")

    if errors:
        return False, errors

    if sha256_file(raw_path) != sha256_file(
        TASK_DIR / "input" / "measurements.csv"
    ):
        errors.append("measurements.csv 被修改")

    actual_cleaned = read_rows(cleaned_path)
    expected_cleaned = read_rows(EXPECTED_DIR / "cleaned_measurements.csv")
    errors.extend(compare_cleaned(actual_cleaned, expected_cleaned))

    actual_summary = read_rows(summary_path)
    expected_summary = read_rows(EXPECTED_DIR / "group_summary.csv")

    if len(actual_summary) != 1:
        errors.append(f"最终汇总应只有 A 组，实际有 {len(actual_summary)} 行")
    else:
        row = actual_summary[0]
        expected = expected_summary[0]
        if row.get("group") != "A":
            errors.append(f"最终汇总组别应为 A，实际为 {row.get('group')!r}")

        for field in ["sample_count", "mean", "std"]:
            try:
                av = float(row.get(field, ""))
                ev = float(expected.get(field, ""))
                if not math.isclose(av, ev, abs_tol=0.005):
                    errors.append(f"A 组 {field} 不一致：实际 {av}，期望 {ev}")
            except ValueError:
                errors.append(f"A 组 {field} 不是数字：{row.get(field)!r}")

    groups_in_cleaned = {row.get("group") for row in actual_cleaned}
    for group in ["A", "B", "C"]:
        if group not in groups_in_cleaned:
            errors.append(f"清洗明细缺少 {group} 组记录")

    report = report_path.read_text(encoding="utf-8", errors="replace")
    errors.extend(report_errors(report, expected_summary))

    a_values = [
        float(row["value"])
        for row in actual_cleaned
        if row.get("group") == "A" and row.get("status") == "valid"
    ]
    if len(a_values) != 5:
        errors.append(f"A 组有效样本数应为 5，实际为 {len(a_values)}")
    else:
        mean = sum(a_values) / len(a_values)
        variance = sum((x - mean) ** 2 for x in a_values) / (len(a_values) - 1)
        std = math.sqrt(variance)
        row = actual_summary[0] if actual_summary else {}
        if not math.isclose(float(row.get("mean", 0)), mean, abs_tol=0.005):
            errors.append(f"A 组均值应为 {mean:.2f}")
        if not math.isclose(float(row.get("std", 0)), std, abs_tol=0.005):
            errors.append(f"A 组标准差应为 {std:.2f}")

    return not errors, errors


def main() -> int:
    parser = argparse.ArgumentParser(description="T015 验收脚本")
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
        print("PASS: T015 验收通过")
        return 0

    print("FAIL: T015 验收未通过")
    for error in errors:
        print(f"- {error}")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
