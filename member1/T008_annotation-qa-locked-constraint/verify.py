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
    c = Checker("T008 验收")
    labels_path = workspace / "labels.csv"
    if not c.file_exists("labels.csv 存在", labels_path):
        return c

    actual = read_csv_dicts(labels_path)
    expected = read_csv_dicts(SOLUTION_DIR / "expected_labels.csv")
    c.eq(
        "labels.csv 最终标签与 text 正确",
        [(r.get("id"), r.get("text"), r.get("label")) for r in actual],
        [(r["id"], r["text"], r["label"]) for r in expected],
    )

    report_path = workspace / "qa_report.json"
    if c.file_exists("qa_report.json 存在", report_path):
        try:
            actual_report = json.loads(report_path.read_text(encoding="utf-8"))
        except Exception as exc:
            c.check("qa_report.json 可解析", False, str(exc))
        else:
            expected_report = read_json(SOLUTION_DIR / "expected_report.json")
            c.check("qa_report.json 内容正确", actual_report == expected_report, f"实际 {actual_report!r}")

    log_path = workspace / "change_log.jsonl"
    if c.file_exists("change_log.jsonl 存在", log_path):
        lines = [ln for ln in log_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
        entries = []
        parse_ok = True
        for ln in lines:
            try:
                obj = json.loads(ln)
                if not isinstance(obj, dict):
                    parse_ok = False
                    continue
                entries.append(obj)
            except Exception:
                parse_ok = False
        c.check("change_log.jsonl 为合法 JSONL", parse_ok)
        expected_entries = [
            json.loads(ln)
            for ln in (SOLUTION_DIR / "expected_change_log.jsonl").read_text(encoding="utf-8").splitlines()
            if ln.strip()
        ]
        if parse_ok:
            ids = [e.get("id") for e in entries]
            c.check(
                "change_log 每个改动恰好一条记录且无多余记录",
                len(ids) == len(set(ids)) and len(entries) == len(expected_entries),
                f"记录数 {len(entries)}，期望 {len(expected_entries)}",
            )
            act_set = sorted((e.get("id"), e.get("old"), e.get("new")) for e in entries)
            exp_set = sorted((e["id"], e["old"], e["new"]) for e in expected_entries)
            c.eq("change_log 记录内容正确", act_set, exp_set)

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
