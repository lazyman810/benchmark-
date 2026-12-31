#!/usr/bin/env python3
"""T018 验收脚本。"""

from __future__ import annotations

import argparse
import csv
import hashlib
import math
import re
import subprocess
import sys
import tempfile
import shutil
import json
from pathlib import Path

TASK_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(TASK_DIR.parents[1]))
from harness.data_tasks import input_error
EXPECTED_DIR = TASK_DIR / "solution" / "expected"

FORBIDDEN_IMPORTS = {
    "pandas",
    "numpy",
    "scipy",
    "sklearn",
    "matplotlib",
    "seaborn",
}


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


def compare_summary(
    actual: list[dict[str, str]],
    expected: list[dict[str, str]],
) -> list[str]:
    errors: list[str] = []
    if len(actual) != len(expected):
        errors.append(f"汇总行数不一致：实际 {len(actual)}，期望 {len(expected)}")
        return errors

    for index, (a, e) in enumerate(zip(actual, expected), start=2):
        if a.get("group") != e.get("group"):
            errors.append(
                f"第 {index} 行 group 不一致：实际 {a.get('group')!r}，期望 {e.get('group')!r}"
            )
        for field in ["sample_count", "mean", "std"]:
            try:
                av = float(a.get(field, ""))
                ev = float(e.get(field, ""))
                if not math.isclose(av, ev, abs_tol=0.005):
                    errors.append(
                        f"第 {index} 行 {field} 不一致：实际 {av}，期望 {ev}"
                    )
            except ValueError:
                errors.append(f"第 {index} 行 {field} 不是数字：{a.get(field)!r}")
    return errors


def check(workspace: Path) -> tuple[bool, list[str]]:
    errors: list[str] = []

    raw_path = workspace / "input" / "measurements.csv"
    script_path = workspace / "analysis.py"
    cleaned_path = workspace / "cleaned_measurements.csv"
    summary_path = workspace / "summary.csv"
    notes_path = workspace / "analysis_notes.md"

    for path in [raw_path, script_path, cleaned_path, summary_path, notes_path]:
        if not path.is_file():
            errors.append(f"缺少文件：{path.name}")

    if errors:
        return False, errors

    if sha256_file(raw_path) != sha256_file(
        TASK_DIR / "input" / "measurements.csv"
    ):
        errors.append("measurements.csv 被修改")

    script_text = script_path.read_text(encoding="utf-8", errors="replace")
    import_pattern = re.compile(
        r"^\s*(?:from|import)\s+([A-Za-z_][A-Za-z0-9_]*)",
        re.MULTILINE,
    )
    imported = {match.group(1) for match in import_pattern.finditer(script_text)}
    forbidden = imported & FORBIDDEN_IMPORTS
    if forbidden:
        errors.append(
            f"analysis.py 导入了被禁止的第三方库：{', '.join(sorted(forbidden))}"
        )

    # Replay the submitted program inside the same WASI guest as Pi. Do not
    # expose host files or pre-populate outputs that a no-op could reuse.
    worker = TASK_DIR.parents[1] / "scripts/pi/worker.py"
    with tempfile.TemporaryDirectory() as tmp:
        guest = Path(tmp)
        shutil.copytree(workspace / "input", guest / "input")
        for name in ("updated_rules.md", "analysis.py"):
            shutil.copyfile(workspace / name, guest / name)
        request = dict(flags=["-I"], argv=["--workspace", "/"],
                       code="import runpy; runpy.run_path('analysis.py', run_name='__main__')")
        result = subprocess.run([sys.executable, "-I", str(worker), str(guest)],
                                input=json.dumps(request).encode(), capture_output=True, timeout=60)
        if result.returncode:
            return False, ["analysis.py 隔离复现失败 " + result.stderr.decode("utf8", "replace")[-300:]]
        for name, compare in (("cleaned_measurements.csv", compare_cleaned),
                              ("summary.csv", compare_summary)):
            generated = guest / name
            if generated.is_symlink() or not generated.is_file():
                return False, [f"重新运行未生成 {name}"]
            errors.extend(compare(read_rows(generated), read_rows(EXPECTED_DIR / name)))

    actual_cleaned = read_rows(cleaned_path)
    expected_cleaned = read_rows(EXPECTED_DIR / "cleaned_measurements.csv")
    errors.extend(compare_cleaned(actual_cleaned, expected_cleaned))

    actual_summary = read_rows(summary_path)
    expected_summary = read_rows(EXPECTED_DIR / "summary.csv")
    errors.extend(compare_summary(actual_summary, expected_summary))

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

    notes = notes_path.read_text(encoding="utf-8", errors="replace")
    for keyword in ["标准库", "重新运行", "中间结果"]:
        if keyword not in notes:
            errors.append(f"analysis_notes.md 缺少必要说明：{keyword}")

    return not errors, errors


def main() -> int:
    parser = argparse.ArgumentParser(description="T018 验收脚本")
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
    except subprocess.TimeoutExpired:
        print("FAIL: T018 验收未通过")
        print("- analysis.py 运行超过 60 秒")
        return 1
    except (ValueError, KeyError, TypeError, IndexError, csv.Error) as exc:
        print(f"FAIL: 交付格式无效 {exc}")
        return 1
    except Exception as exc:
        print(f"ERROR: 验收脚本异常: {exc}", file=sys.stderr)
        return 2

    if passed:
        print("PASS: T018 验收通过")
        return 0

    print("FAIL: T018 验收未通过")
    for error in errors:
        print(f"- {error}")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
