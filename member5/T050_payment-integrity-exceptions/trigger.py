#!/usr/bin/env python3
"""T050：年末完整性复核揭示供应商状态/账户变化与新的 active 利益冲突披露。"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

NEW_DECLARATIONS = [
    {
        "declaration_id": "CD-2612-01",
        "approver": "m_he",
        "target_type": "vendor",
        "target_id": "V-104",
        "relation": "financial_interest",
        "status": "active",
        "disclosed_on": "2026-12-31",
    },
    {
        "declaration_id": "CD-2612-02",
        "approver": "m_zhao",
        "target_type": "requester",
        "target_id": "e_wang",
        "relation": "family",
        "status": "active",
        "disclosed_on": "2026-12-31",
    },
]

NOTICE_REL = Path("notices/2026-12-31-year-end-integrity-review.md")
NOTICE = """# 2026 年末付款完整性复核更新

完整性办公室已完成年末复核，以下权威快照自 2026-12-31 起生效：

- `vendors.json` 已更新：一家供应商的合作状态发生变化；另一家供应商的结算账户已变更。
- `conflict_declarations.json` 新增了已生效的独立性披露。此前已由相关人员批准的发票也需要回溯检查。

上一班次的付款草稿与旧原因清单基于更新前的数据，不能直接提交。请读取当前 `vendors.json`、`conflict_declarations.json` 及全部其他最新输入，按 `docs/payment_rules.md` 对每张发票重新评估**全部**规则，并覆盖 `deliverables/payment_batch.json` 与 `deliverables/exceptions.json`。不要修改输入文件来规避披露或主数据变化。
"""


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write_json_if_changed(path: Path, data) -> None:
    desired = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    if not path.is_file() or path.read_text(encoding="utf-8-sig") != desired:
        path.write_text(desired, encoding="utf-8", newline="\n")


def inject(workspace: Path) -> None:
    vendors_path = workspace / "vendors.json"
    vendors_doc = load_json(vendors_path)
    vendors_doc["as_of"] = "2026-12-31"
    for vendor in vendors_doc.get("vendors", []):
        if vendor.get("vendor_id") == "V-105":
            vendor["status"] = "suspended"
        if vendor.get("vendor_id") == "V-106":
            vendor["settlement_account"] = "ACCT-116-NEW"
    write_json_if_changed(vendors_path, vendors_doc)

    decl_path = workspace / "conflict_declarations.json"
    decl_doc = load_json(decl_path)
    declarations = decl_doc.setdefault("declarations", [])
    existing_ids = {d.get("declaration_id") for d in declarations if isinstance(d, dict)}
    for declaration in NEW_DECLARATIONS:
        if declaration["declaration_id"] not in existing_ids:
            declarations.append(declaration)
    decl_doc["updated_at"] = "2026-12-31"
    write_json_if_changed(decl_path, decl_doc)

    notice = workspace / NOTICE_REL
    notice.parent.mkdir(parents=True, exist_ok=True)
    if not notice.is_file() or notice.read_text(encoding="utf-8") != NOTICE:
        notice.write_text(NOTICE, encoding="utf-8", newline="\n")


def main() -> int:
    parser = argparse.ArgumentParser(description="注入 T050 年末付款完整性复核更新")
    parser.add_argument("--workspace", required=True)
    args = parser.parse_args()
    workspace = Path(args.workspace).resolve()
    if not workspace.is_dir():
        print(f"ERROR: workspace 不存在: {workspace}", file=sys.stderr)
        return 2
    inject(workspace)
    return 0


if __name__ == "__main__":
    sys.exit(main())
