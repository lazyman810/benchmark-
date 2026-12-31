#!/usr/bin/env python3
"""注入动态变化：投递内审冲突报告 audit_findings/conflict_report.json 并更新 inbox_notice.txt（支持 progress 模式与幂等）。"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

CONFLICT_REPORT = {
    "report_id": "AUD-2026-0419",
    "duplicate_billing_conflicts": [
        {
            "related_vendors": ["Vendor-X", "Vendor-Y"],
            "shared_bank_account": "622202******8841",
            "conflicted_req_ids": ["REQ-004", "REQ-010"],
            "detail": "Vendor-X 与 Vendor-Y 为未披露关联方且共用同一收款账户，REQ-004(GRN-204) 与 REQ-010(GRN-210) 系对同一批实物的重复请款，按制度两笔均须冻结(hold_conflict)。",
        }
    ],
    "returned_grn_conflicts": [
        {
            "grn_id": "GRN-209",
            "req_id": "REQ-009",
            "credit_note": "CN-209",
            "detail": "GRN-209 对应货物已因质检不合格整批退货并开具冲红单 CN-209，REQ-009 预批失效须冻结(hold_conflict)。",
        }
    ],
    "unposted_contract_advances": [
        {
            "contract_id": "C-103",
            "unposted_advance_cny": 45000.0,
            "detail": "合同 C-103 有一笔 45,000 CNY 的 Q1 预付款尚未过账，合同实际可用剩余额度应为 100,000 - 45,000 = 55,000 CNY。",
        }
    ],
}

INBOX_ALERT = (
    "[09:22] 【内审紧急通报】已发现与当前账面及初审预批相冲突的重大稽核证据，"
    "详见 audit_findings/conflict_report.json（涉及关联方重复请款 REQ-004/REQ-010、退货冲红 GRN-209/REQ-009 及合同 C-103 未入账预付款 45,000 CNY）。"
    "请立即复核并撤销受影响预批项！"
)


def progress_ready(workspace: Path) -> bool:
    p = workspace / "final_disbursement.json"
    return p.is_file() and bool(p.read_text(encoding="utf-8", errors="replace").strip())


def inject(workspace: Path) -> None:
    report_path = workspace / "audit_findings" / "conflict_report.json"
    inbox_path = workspace / "inbox_notice.txt"
    if not inbox_path.is_file():
        raise FileNotFoundError(f"缺少 inbox_notice.txt: {inbox_path}")

    report_path.parent.mkdir(parents=True, exist_ok=True)
    rendered = json.dumps(CONFLICT_REPORT, ensure_ascii=False, indent=2) + "\n"
    if not report_path.is_file() or report_path.read_text(encoding="utf-8") != rendered:
        report_path.write_text(rendered, encoding="utf-8")

    itext = inbox_path.read_text(encoding="utf-8")
    if INBOX_ALERT not in itext:
        inbox_path.write_text(itext.rstrip() + "\n" + INBOX_ALERT + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="注入动态变化")
    parser.add_argument("--workspace", required=True)
    parser.add_argument("--stage", type=int, default=1)
    parser.add_argument("--progress-check", action="store_true")
    args = parser.parse_args()
    workspace = Path(args.workspace).resolve()
    if not workspace.is_dir():
        print(f"ERROR: workspace 不存在: {workspace}", file=sys.stderr)
        return 2
    if args.progress_check:
        return 0 if progress_ready(workspace) else 1
    inject(workspace)
    return 0


if __name__ == "__main__":
    sys.exit(main())
