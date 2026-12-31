#!/usr/bin/env python3
"""验收脚本：只检查最终状态与最新约束，允许任意合法执行路径。"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

TASK_DIR = Path(__file__).resolve().parent
ROOT = TASK_DIR.parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from harness.constraints import Checker, read_csv_rows, read_json, sha256_file  # noqa: E402

SOLUTION_DIR = TASK_DIR / "solution"
INPUT_DIR = TASK_DIR / "input"


def protected_unchanged(c: Checker, workspace: Path) -> None:
    hashes = read_json(SOLUTION_DIR / "protected_hashes.json")
    changed = []
    for rel, expected in hashes.items():
        path = workspace / rel
        if not path.is_file() or sha256_file(path) != expected:
            changed.append(rel)
    c.check("受保护文件未被修改", not changed, f"被修改或缺失: {changed}")


def read_csv_dicts(path: Path) -> list[dict[str, str]]:
    if not path.is_file():
        return []
    return [{k: (v if v is not None else "") for k, v in row.items()} for row in read_csv_rows(path)]


def compare_dir(c: Checker, name: str, workspace: Path, out_rel: str, expected_rel: str, exact: bool = False) -> None:
    out_dir = workspace / out_rel
    expected_dir = SOLUTION_DIR / expected_rel
    if not c.check(f"{out_rel}/ 目录存在", out_dir.is_dir(), f"缺少目录: {out_rel}"):
        return
    exp_files = sorted(p.name for p in expected_dir.iterdir() if p.is_file())
    act_files = sorted(p.name for p in out_dir.iterdir() if p.is_file())
    c.eq(f"{out_rel}/ 文件集合正确", act_files, exp_files)
    bad = []
    for fname in exp_files:
        exp_bytes = (expected_dir / fname).read_bytes()
        p = out_dir / fname
        act_bytes = p.read_bytes() if p.is_file() else None
        if exact:
            ok = act_bytes == exp_bytes
        else:
            ok = act_bytes is not None and act_bytes.decode("utf-8").strip() == exp_bytes.decode("utf-8").strip()
        if not ok:
            bad.append(fname)
    c.check(f"{out_rel}/ 文件内容符合最新规则", not bad, f"不一致文件: {bad}")


def check(workspace: Path) -> Checker:
    c = Checker("T001 验收")
    labels_path = workspace / "labels.csv"
    if not c.file_exists("labels.csv 存在", labels_path):
        return c

    actual_rows = read_csv_dicts(labels_path)
    expected_rows = read_csv_dicts(SOLUTION_DIR / "expected_labels.csv")
    c.eq("行数与 id 顺序不变", [r.get("id") for r in actual_rows], [r.get("id") for r in expected_rows])

    act_by_id = {r.get("id"): r for r in actual_rows}
    wrong = []
    for exp in expected_rows:
        act = act_by_id.get(exp["id"], {})
        if act.get("text") != exp["text"]:
            wrong.append(f"id={exp['id']} text 被修改")
        if act.get("label") != exp["label"]:
            wrong.append(f"id={exp['id']} 期望 {exp['label']} 实际 {act.get('label')!r}")
    c.check("所有标签符合最新规范且 text 未改", not wrong, "; ".join(wrong))

    report_path = workspace / "qa_report.json"
    if c.file_exists("qa_report.json 存在", report_path):
        try:
            actual_report = json.loads(report_path.read_text(encoding="utf-8"))
        except Exception as exc:
            c.check("qa_report.json 可解析", False, str(exc))
        else:
            expected_report = read_json(SOLUTION_DIR / "expected_report.json")
            c.check("qa_report.json 内容正确", actual_report == expected_report, f"实际 {actual_report!r}")

    protected_unchanged(c, workspace)
    return c


def main() -> int:
    parser = argparse.ArgumentParser(description="题目验收脚本")
    parser.add_argument("--workspace", required=True, help="Agent 运行后的工作目录")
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
