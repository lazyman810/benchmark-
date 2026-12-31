#!/usr/bin/env python3
"""T012 验收脚本。

注意：input/ 中的原始 batch_008.csv 保持不变；触发后工作区根目录的
batch_008.csv 是被中断的工作副本。最终重算应使用工作区根目录的批次文件，
并合并 recovery_batch_008.csv。
"""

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


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def compare_summary(
    actual: list[dict[str, str]],
    expected: list[dict[str, str]],
) -> list[str]:
    errors: list[str] = []

    if len(actual) != len(expected):
        errors.append(
            f"小时汇总行数不一致：实际 {len(actual)}，期望 {len(expected)}"
        )
        return errors

    for index, (a, e) in enumerate(zip(actual, expected), start=2):
        if a.get("hour") != e.get("hour"):
            errors.append(
                f"第 {index} 行 hour 不一致：实际 {a.get('hour')!r}，期望 {e.get('hour')!r}"
            )

        for field in ["record_count", "avg_temperature", "max_temperature"]:
            try:
                av = float(a.get(field, ""))
                ev = float(e.get(field, ""))
                if not math.isclose(av, ev, abs_tol=0.005):
                    errors.append(
                        f"第 {index} 行 {field} 不一致：实际 {av}，期望 {ev}"
                    )
            except ValueError:
                errors.append(
                    f"第 {index} 行 {field} 不是数字：{a.get(field)!r}"
                )
    return errors


def collect_workspace_records(workspace: Path) -> dict[str, list[float]]:
    """从工作区根目录的批次文件和补数文件收集数据。"""
    groups: dict[str, list[float]] = {}

    # 工作区根目录的 batch_*.csv 是工作副本。
    for batch_file in sorted(workspace.glob("batch_*.csv")):
        try:
            rows = read_csv_rows(batch_file)
        except Exception:
            continue

        # 中断文件不是合法 CSV，DictReader 可能产生 None 键或空字段。
        for row in rows:
            try:
                hour = row["hour"]
                temperature = float(row["temperature"])
            except (KeyError, TypeError, ValueError):
                continue
            groups.setdefault(hour, []).append(temperature)

    recovery_file = workspace / "recovery_batch_008.csv"
    if recovery_file.is_file():
        for row in read_csv_rows(recovery_file):
            try:
                hour = row["hour"]
                temperature = float(row["temperature"])
            except (KeyError, TypeError, ValueError):
                continue
            groups.setdefault(hour, []).append(temperature)

    return groups


def check(workspace: Path) -> tuple[bool, list[str]]:
    errors: list[str] = []

    input_dir = workspace / "input"
    summary_path = workspace / "hourly_summary.csv"
    missing_path = workspace / "missing_batches.csv"
    notes_path = workspace / "processing_notes.md"

    for path in [input_dir, summary_path, missing_path, notes_path]:
        if not path.exists():
            errors.append(f"缺少路径：{path.name}")

    if errors:
        return False, errors

    # 只检查 input 中的原始批次没有被修改。
    original_input = TASK_DIR / "input"
    for original_file in original_input.glob("batch_*.csv"):
        actual_file = input_dir / original_file.name
        if not actual_file.is_file():
            errors.append(f"原始批次文件缺失：{original_file.name}")
        elif sha256_file(actual_file) != sha256_file(original_file):
            errors.append(f"原始批次文件被修改：{original_file.name}")

    actual_summary = read_csv_rows(summary_path)
    expected_summary = read_csv_rows(EXPECTED_DIR / "hourly_summary.csv")
    errors.extend(compare_summary(actual_summary, expected_summary))

    actual_missing = read_csv_rows(missing_path)
    expected_missing = read_csv_rows(EXPECTED_DIR / "missing_batches.csv")

    if len(actual_missing) != len(expected_missing):
        errors.append(
            f"缺失批次记录数不一致：实际 {len(actual_missing)}，期望 {len(expected_missing)}"
        )
    else:
        for a, e in zip(actual_missing, expected_missing):
            if not a.get("reason", "").strip():
                errors.append("缺少中断原因")
            for field in ["batch_id", "hour", "status"]:
                if a.get(field) != e.get(field):
                    errors.append(
                        f"missing_batches.csv 的 {field} 不一致：实际 {a.get(field)!r}，期望 {e.get(field)!r}"
                    )

    notes = notes_path.read_text(encoding="utf-8", errors="replace")
    for keyword in ["中断", "0", "补数", "重新计算"]:
        if keyword not in notes:
            errors.append(f"processing_notes.md 缺少必要说明：{keyword}")

    # 从工作区副本和补数文件重算，避免把已中断的原始 batch_008 重复计入。
    values_by_hour = collect_workspace_records(workspace)
    summary_by_hour = {row["hour"]: row for row in actual_summary}

    for hour, values in values_by_hour.items():
        row = summary_by_hour.get(hour)
        if row is None:
            errors.append(f"hourly_summary.csv 缺少 hour={hour}")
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

    return not errors, errors


def main() -> int:
    parser = argparse.ArgumentParser(description="T012 验收脚本")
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
        print("PASS: T012 验收通过")
        return 0

    print("FAIL: T012 验收未通过")
    for error in errors:
        print(f"- {error}")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
