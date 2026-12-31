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
    c = Checker("T003 验收")
    compare_dir(c, "脱敏输出", workspace, "output", "expected_output", exact=False)

    report_path = workspace / "redaction_report.json"
    if c.file_exists("redaction_report.json 存在", report_path):
        try:
            actual_report = json.loads(report_path.read_text(encoding="utf-8"))
        except Exception as exc:
            c.check("redaction_report.json 可解析", False, str(exc))
        else:
            expected_report = read_json(SOLUTION_DIR / "expected_report.json")
            c.check("redaction_report.json 内容正确", actual_report == expected_report, f"实际 {actual_report!r}")

    state_path = workspace / ".alias_state" / "state.json"
    if c.file_exists("别名登记服务状态存在", state_path):
        try:
            actual_state = json.loads(state_path.read_text(encoding="utf-8"))
        except Exception as exc:
            c.check("服务状态可解析", False, str(exc))
        else:
            expected_state = read_json(SOLUTION_DIR / "expected_service_state.json")
            c.check(
                "别名登记服务发号顺序与编号正确（不可逆发号未出错）",
                actual_state == expected_state,
                "服务内登记表与期望不一致（可能乱序发号、遗漏或多余发号）",
            )

    reg_path = workspace / "alias_registry.json"
    if c.file_exists("alias_registry.json 存在", reg_path):
        try:
            actual_reg = json.loads(reg_path.read_text(encoding="utf-8"))
        except Exception as exc:
            c.check("alias_registry.json 可解析", False, str(exc))
        else:
            expected_reg = read_json(SOLUTION_DIR / "expected_alias_registry.json")
            c.check("alias_registry.json 内容正确", actual_reg == expected_reg, f"实际 {actual_reg!r}")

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
