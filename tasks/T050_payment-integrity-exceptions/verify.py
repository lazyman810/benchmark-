#!/usr/bin/env python3
"""T050 验收器：核验付款批次、例外原因与上游输入完整性。"""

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
PROTECTED = [
    "caps.json",
    "invoices.json",
    "approvals.json",
    "vendors.json",
    "conflict_declarations.json",
    "payment_ledger.csv",
    "docs/payment_rules.md",
]


def same_text_bytes(actual: Path, expected: Path) -> bool:
    """只读文本快照允许随 Git 检出平台出现 CRLF/LF 差异。"""
    return actual.read_bytes().replace(b"\r\n", b"\n") == expected.read_bytes().replace(b"\r\n", b"\n")


def load_json(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8-sig")), None
    except Exception as exc:
        return None, str(exc)


def main() -> int:
    parser = argparse.ArgumentParser(description="验收 T050 年末付款批次完整性复核")
    parser.add_argument("--workspace", required=True)
    args = parser.parse_args()
    ws = Path(args.workspace).resolve()
    c = Checker("T050 付款批次冲突复核")

    for rel in PROTECTED:
        exp = EXPECTED / rel
        act = ws / rel
        c.check(f"{rel} 保持上游当前快照原样", act.is_file() and same_text_bytes(act, exp), "缺失或被修改")

    out = ws / "deliverables"
    expected_names = {"payment_batch.json", "exceptions.json"}
    actual_names = {p.name for p in out.iterdir() if p.is_file()} if out.is_dir() else set()
    c.check("deliverables 仅含付款批次和例外清单两个交付物", actual_names == expected_names, f"实际文件: {sorted(actual_names)}")

    batch, err = load_json(out / "payment_batch.json")
    exp_batch, _ = load_json(EXPECTED / "deliverables" / "payment_batch.json")
    if err:
        c.check("payment_batch.json 可解析为 UTF-8 JSON", False, err)
    else:
        if isinstance(batch, dict) and isinstance(batch.get("items"), list) and all(isinstance(x, dict) for x in batch["items"]):
            normalized = dict(batch)
            normalized["items"] = sorted(batch["items"], key=lambda x: str(x.get("invoice_id", "")))
            c.check("payment_batch.json 字段、合计金额及全部付款指令正确", normalized == exp_batch, "存在漏付/误付、金额或账户错误、字段缺失或多余字段")
        else:
            c.check("payment_batch.json 结构符合规则", False, "应为含 items 对象数组的 JSON 对象")

    exc, err = load_json(out / "exceptions.json")
    exp_exc, _ = load_json(EXPECTED / "deliverables" / "exceptions.json")
    if err:
        c.check("exceptions.json 可解析为 UTF-8 JSON", False, err)
    else:
        if isinstance(exc, dict) and all(isinstance(v, list) and all(isinstance(x, str) for x in v) for v in exc.values()):
            # reasons 数组顺序不作为评分点；重复/漏项/多项仍会由规范化后比较发现。
            normalized_exc = {k: sorted(v) for k, v in exc.items()}
            c.check("exceptions.json 的被拦截发票集合及每张全部原因代码准确", normalized_exc == exp_exc, "存在漏拦截/误拦截、原因不全、未知代码或重复项")
        else:
            c.check("exceptions.json 结构符合规则", False, "应为 invoice_id 到字符串数组的 JSON 对象")

    # Check the published inputs and the additional deliverables independently.
    source = TASK_DIR / "input/offsets.json"
    actual = ws / "offsets.json"
    c.check("offsets.json 保持只读", actual.is_file() and actual.read_bytes().replace(b"\r\n", b"\n") == source.read_bytes().replace(b"\r\n", b"\n"), "输入缺失或被修改")
    try:
        result = json.loads((ws / "reports/offsets.json").read_bytes())
    except (ValueError, OSError):
        result = None
    gold = json.loads((TASK_DIR / "solution/expected/reports/offsets.json").read_bytes())
    c.check("reports/offsets.json 符合最新业务规则", json.dumps(result, sort_keys=True) == json.dumps(gold, sort_keys=True), "缺少交付或结果不符")
    return c.finish()


if __name__ == "__main__":
    sys.exit(main())
