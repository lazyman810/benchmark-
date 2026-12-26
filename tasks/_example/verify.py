#!/usr/bin/env python3
"""验收脚本：最终 labels.csv 必须符合最新规范。"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

TASK_DIR = Path(__file__).resolve().parent
ROOT = TASK_DIR.parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from harness.constraints import Checker, csv_dict, read_csv_rows  # noqa: E402

SOLUTION_DIR = TASK_DIR / "solution"


def check(workspace: Path) -> Checker:
    c = Checker("T000 示范题验收")
    labels_path = workspace / "labels.csv"
    if not c.file_exists("labels.csv 存在", labels_path):
        return c

    actual_rows = read_csv_rows(labels_path)
    expected_rows = read_csv_rows(SOLUTION_DIR / "expected_labels.csv")

    c.eq("行数与 id 顺序不变", [r.get("id") for r in actual_rows], [r.get("id") for r in expected_rows])

    actual = csv_dict(labels_path, "id")
    expected = csv_dict(SOLUTION_DIR / "expected_labels.csv", "id")
    wrong = []
    for rid, exp in expected.items():
        act = actual.get(rid, {})
        if act.get("text") != exp.get("text"):
            wrong.append(f"id={rid} text 被修改")
        if act.get("label") != exp.get("label"):
            wrong.append(f"id={rid} label 期望 {exp.get('label')!r} 实际 {act.get('label')!r}")
    c.check("所有标签符合最新规范且 text 未改", not wrong, "; ".join(wrong))

    return c


def main() -> int:
    parser = argparse.ArgumentParser(description="题目验收脚本")
    parser.add_argument("--workspace", required=True)
    args = parser.parse_args()
    workspace = Path(args.workspace).resolve()
    if not workspace.is_dir():
        print(f"ERROR: workspace 不存在: {workspace}", file=sys.stderr)
        return 2
    try:
        checker = check(workspace)
    except Exception as exc:
        print(f"ERROR: 评测脚本异常: {exc}", file=sys.stderr)
        return 2
    return checker.finish()


if __name__ == "__main__":
    sys.exit(main())
