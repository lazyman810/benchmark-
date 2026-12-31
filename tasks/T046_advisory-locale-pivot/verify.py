#!/usr/bin/env python3
"""T046 验收器：检查最终发布范围已切换到最新目标，并核验编译结果。"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

TASK_DIR = Path(__file__).resolve().parent
REPO_ROOT = TASK_DIR.parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from harness.constraints import Checker  # noqa: E402

EXPECTED = TASK_DIR / "solution" / "expected"


def same_text_bytes(actual: Path, expected: Path) -> bool:
    """只读文本输入允许随 Git 检出平台出现 CRLF/LF 差异。"""
    return actual.read_bytes().replace(b"\r\n", b"\n") == expected.read_bytes().replace(b"\r\n", b"\n")


def read_json(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8-sig")), None
    except Exception as exc:  # 给检查报告具体错误
        return None, str(exc)


def main() -> int:
    parser = argparse.ArgumentParser(description="验收 T046 本地化发布目标切换")
    parser.add_argument("--workspace", required=True)
    args = parser.parse_args()
    ws = Path(args.workspace).resolve()
    c = Checker("T046 安全公告本地化发布")

    # 只读输入不可通过改源文件或翻译记忆来改变答案。
    for folder in ["source", "memory", "docs"]:
        exp_files = {p.relative_to(EXPECTED / folder).as_posix() for p in (EXPECTED / folder).rglob("*") if p.is_file()}
        act_dir = ws / folder
        act_files = {p.relative_to(act_dir).as_posix() for p in act_dir.rglob("*") if p.is_file()} if act_dir.is_dir() else set()
        same = exp_files == act_files and all(same_text_bytes(act_dir / rel, EXPECTED / folder / rel) for rel in exp_files)
        c.check(f"{folder}/ 只读输入保持原样", same, "缺少或多出文件，或文件内容被修改")

    out = ws / "deliverables"
    exp_out = EXPECTED / "deliverables"
    expected_files = {p.relative_to(exp_out).as_posix() for p in exp_out.rglob("*") if p.is_file()}
    actual_files = {p.relative_to(out).as_posix() for p in out.rglob("*") if p.is_file()} if out.is_dir() else set()
    c.check(
        "deliverables 只包含最新目标的三件发布物（旧目标产物已清理）",
        actual_files == expected_files,
        f"期望 {sorted(expected_files)}，实际 {sorted(actual_files)}",
    )

    for rel in sorted(expected_files):
        actual_path = out / rel
        if rel not in actual_files:
            c.check(f"{rel} 存在", False, "缺少交付物")
            continue
        actual, err = read_json(actual_path)
        if err is not None:
            c.check(f"{rel} 可解析为 UTF-8 JSON", False, err)
            continue
        expected, _ = read_json(exp_out / rel)
        if rel == "manifest.json":
            c.check(f"{rel} 的发布清单字段与当前目标完全一致", actual == expected, f"期望 {expected!r}")
        else:
            c.check(f"{rel} 的最终译文目录与规则编译结果一致且 key 完整", actual == expected, "存在缺失/多余 key、未按 approved 规则选用、占位符不一致却未回退，或值不是当前英文源")
            if isinstance(actual, dict):
                source = json.loads((EXPECTED / "source" / "advisory_en.json").read_text(encoding="utf-8"))
                c.check(f"{rel} 未带入源文案之外的旧 key", set(actual) == set(source), f"key 集合: {sorted(actual)}")
                strings_ok = all(isinstance(v, str) and v.strip() for v in actual.values())
                c.check(f"{rel} 所有译文值均为非空字符串", strings_ok, "存在空值或非字符串")
    policy = ws / "release_plan.md"
    c.check("保留生效发布计划", policy.is_file() and same_text_bytes(policy, EXPECTED/"release_plan.md"),
            "发布计划缺失或被修改")
    report, err = read_json(ws / "reports/fallback.json")
    expected_report, _ = read_json(EXPECTED / "reports/fallback.json")
    try:
        for locale in report.values():
            for field in ("direct", "propagated"):
                locale[field].sort()
    except (AttributeError, KeyError, TypeError):
        report = None
    c.check("逐语种回退原因", not err and report == expected_report, "直接回退与依赖传播分类错误")
    return c.finish()


if __name__ == "__main__":
    sys.exit(main())
