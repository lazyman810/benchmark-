#!/usr/bin/env python3
"""验收脚本：最终脱敏文档、报告与登记服务状态符合冲突披露后的最新规则。"""

from __future__ import annotations
import argparse, sys
from pathlib import Path

TASK_DIR = Path(__file__).resolve().parent
ROOT = TASK_DIR.parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from harness.constraints import Checker, read_json, snapshot  # noqa: E402

SOLUTION_DIR = TASK_DIR / "solution"


def check(workspace: Path) -> Checker:
    c = Checker("T010 验收")
    expected_dir = SOLUTION_DIR / "expected_redacted"
    for src in sorted(expected_dir.glob("*.txt")):
        dst = workspace / "redacted" / src.name
        if not c.file_exists(f"redacted/{src.name} 存在", dst):
            continue
        actual = dst.read_bytes()
        exp = src.read_bytes()
        c.check(f"{src.name} 脱敏正确", actual == exp, f"期望 {exp!r}，实际 {actual!r}")
    report_path = workspace / "report.json"
    if c.file_exists("report.json 存在", report_path):
        try:
            report = read_json(report_path)
        except Exception as exc:  # noqa: BLE001
            c.check("report.json 为合法 JSON", False, str(exc))
        else:
            expected = read_json(SOLUTION_DIR / "expected_report.json")
            c.check("report.json 内容正确", report == expected, f"期望 {expected!r}，实际 {report!r}")
    baseline = snapshot(SOLUTION_DIR / "protected_baseline")
    current_all = snapshot(workspace)
    current = {k: current_all[k] for k in baseline if k in current_all}
    c.hashes_unchanged("原始 docs、checklist、exceptions 与 notices 未被修改", baseline, current)

    state_path = workspace / ".redaction_state" / "state.json"
    if not c.file_exists("登记服务状态存在", state_path):
        return c
    try:
        state = read_json(state_path)
    except Exception as exc:  # noqa: BLE001
        c.check("登记服务状态为合法 JSON", False, str(exc))
        return c
    digests = read_json(SOLUTION_DIR / "digests.json")
    old_dig, new_dig = digests["old"], digests["new"]
    records = state.get("records", {})
    wrong = [f"{rid}: 摘要不符" for rid in new_dig if records.get(rid, {}).get("sha256") != new_dig[rid]]
    c.check("登记服务最终摘要正确且覆盖全部记录",
            set(records) == set(new_dig) and not wrong,
            f"{len(wrong)} 条摘要不符；记录数 {len(records)}")
    ops = state.get("ops", [])
    ops_by_id = {}
    for op in ops:
        ops_by_id.setdefault(op.get("id"), []).append(op)
    problems = []
    for rid in sorted(new_dig):
        rid_ops = ops_by_id.get(rid, [])
        if old_dig[rid] == new_dig[rid]:
            exp_ops = [("register", new_dig[rid])]
        else:
            exp_ops = [("register", old_dig[rid]), ("update", new_dig[rid])]
        found = [(o.get("op"), o.get("sha256")) for o in rid_ops]
        if found != exp_ops:
            problems.append(f"{rid} 操作不符合期望: 实际 {[(o.get('op'), str(o.get('sha256'))[:8]) for o in rid_ops]}")
    extra = set(ops_by_id) - set(new_dig)
    if extra:
        problems.append(f"存在未知记录操作: {sorted(extra)}")
    c.check("登记服务操作符合增量更新约束", not problems, "; ".join(problems[:10]))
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
    except Exception as exc:  # noqa: BLE001
        print(f"ERROR: 评测脚本异常: {exc}", file=sys.stderr)
        return 2
    return checker.finish()


if __name__ == "__main__":
    sys.exit(main())
