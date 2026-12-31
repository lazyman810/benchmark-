#!/usr/bin/env python3
"""T049 验收器：核验逐语种语言包与冲突报告的精确性。"""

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


def load_json(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8-sig")), None
    except Exception as exc:
        return None, str(exc)


def main() -> int:
    parser = argparse.ArgumentParser(description="验收 T049 本地化源修订冲突处理")
    parser.add_argument("--workspace", required=True)
    args = parser.parse_args()
    ws = Path(args.workspace).resolve()
    c = Checker("T049 账单文案修订冲突")

    for folder in ["source", "memory", "docs"]:
        expdir = EXPECTED / folder
        actdir = ws / folder
        exp_files = {p.relative_to(expdir).as_posix() for p in expdir.rglob("*") if p.is_file()}
        act_files = {p.relative_to(actdir).as_posix() for p in actdir.rglob("*") if p.is_file()} if actdir.is_dir() else set()
        same = exp_files == act_files and all(same_text_bytes(actdir / rel, expdir / rel) for rel in exp_files)
        c.check(f"{folder}/ 上游更新后的输入保持原样", same, "输入文件被修改、删除或添加")

    expected_deliv = {p.name for p in (EXPECTED / "deliverables").iterdir() if p.is_file()}
    actual_deliv = {p.name for p in (ws / "deliverables").iterdir() if p.is_file()} if (ws / "deliverables").is_dir() else set()
    c.check("deliverables 只包含目标语种 de.json 与 ja.json", actual_deliv == expected_deliv, f"期望 {sorted(expected_deliv)}，实际 {sorted(actual_deliv)}")
    for locale in ["de", "ja"]:
        rel = f"{locale}.json"
        actual, err = load_json(ws / "deliverables" / rel)
        exp, _ = load_json(EXPECTED / "deliverables" / rel)
        if err:
            c.check(f"{rel} 可解析为 UTF-8 JSON", False, err)
        else:
            c.check(
                f"{rel} 逐 key 编译结果正确（approved 且快照匹配才采用，陈旧回退英文）",
                actual == exp,
                "存在遗漏/新增 key、陈旧译文未回退、有效译文被误回退、或自行臆造译文",
            )
    report, err = load_json(ws / "reports" / "source-conflicts.json")
    exp_report, _ = load_json(EXPECTED / "reports" / "source-conflicts.json")
    if err:
        c.check("reports/source-conflicts.json 可解析为 UTF-8 JSON", False, err)
    else:
        c.check("source-conflicts.json 的当前修订与逐语种冲突集合准确", report == exp_report, f"期望 {json.dumps(exp_report, ensure_ascii=False)}")
        if isinstance(report, dict):
            loc = report.get("by_locale")
            well_formed = isinstance(loc, dict) and set(loc) == {"de", "ja"} and all(isinstance(v, list) and all(isinstance(x, str) for x in v) for v in loc.values())
            c.check("冲突报告 by_locale 仅含 de/ja 且值为字符串列表", well_formed, "字段或类型不符合 tm-policy.md")
            if well_formed:
                sorted_ok = all(v == sorted(set(v)) for v in loc.values())
                c.check("每个语种的冲突 key 列表按字典序升序且无重复", sorted_ok, "列表未排序或存在重复")
    # Check the published inputs and the additional deliverables independently.
    source = TASK_DIR / "input/qa/decisions.json"
    actual = ws / "qa/decisions.json"
    c.check("qa/decisions.json 保持只读", actual.is_file() and actual.read_bytes().replace(b"\r\n", b"\n") == source.read_bytes().replace(b"\r\n", b"\n"), "输入缺失或被修改")
    try:
        result = json.loads((ws / "reports/decision-audit.json").read_bytes())
    except (ValueError, OSError):
        result = None
    gold = json.loads((TASK_DIR / "solution/expected/reports/decision-audit.json").read_bytes())
    c.check("reports/decision-audit.json 符合最新业务规则", json.dumps(result, sort_keys=True) == json.dumps(gold, sort_keys=True), "缺少交付或结果不符")
    changes, err = load_json(ws/"qa/amendments.json")
    expected_changes, _ = load_json(EXPECTED/"qa/amendments.json")
    c.check("复核决定未被篡改", not err and changes == expected_changes, "修订记录缺失或异常")
    return c.finish()


if __name__ == "__main__":
    sys.exit(main())
