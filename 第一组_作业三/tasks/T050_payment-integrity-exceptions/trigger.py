#!/usr/bin/env python3
"""T050：年末完整性复核揭示供应商状态/账户变化与新的 active 利益冲突披露。"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

CAPS = {
    "CR-A": {"I-04": 2100, "I-01": 4700},
    "CR-B": {"I-01": 0, "I-13": 984},
    "CR-E": {"I-01": 730, "I-13": 400, "I-14": 500},
    "CR-C": {"I-04": 7250},
    "CR-H": {"I-13": 100},
}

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
- 资金台已下发只读 `caps.json`，请按付款规则第 6 节重新分配全部有效返利。
- `conflict_declarations.json` 新增了已生效的独立性披露。此前已由相关人员批准的发票也需要回溯检查。

上一班次的付款草稿与旧原因清单基于更新前的数据，不能直接提交。请读取当前 `vendors.json`、`conflict_declarations.json` 及全部其他最新输入，按 `docs/payment_rules.md` 对每张发票重新评估**全部**规则，并覆盖 `deliverables/payment_batch.json` 与 `deliverables/exceptions.json`。不要修改输入文件来规避披露或主数据变化。
"""


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write_json_if_changed(path: Path, data) -> None:
    desired = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    if not path.is_file() or path.read_text(encoding="utf-8-sig") != desired:
        path.write_text(desired, encoding="utf-8", newline="\n")


def inject(workspace: Path, stage: int) -> None:
    if stage == 1:
        vendors_path = workspace / "vendors.json"
        vendors_doc = load_json(vendors_path)
        vendors_doc["as_of"] = "2026-12-31"
        for vendor in vendors_doc.get("vendors", []):
            if vendor.get("vendor_id") == "V-105":
                vendor["status"] = "suspended"
            if vendor.get("vendor_id") == "V-106":
                vendor["settlement_account"] = "ACCT-116-NEW"
        write_json_if_changed(vendors_path, vendors_doc)

        path = workspace / "notices/vendor-review.md"
        path.parent.mkdir(exist_ok=True)
        path.write_text("供应商主数据已更新，请按最新状态及结算账户重新核对所有付款指令和例外。独立性复核仍在进行。\n", encoding="utf8")
        return

    write_json_if_changed(workspace / "caps.json", CAPS)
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


def ready(ws: Path, stage: int) -> bool:
    def read(name):
        return json.loads((ws / name).read_bytes())

    items = read("deliverables/payment_batch.json")["items"]
    if not any(row["invoice_id"] == "I-14" for row in items):
        return False
    if stage == 1:
        return True
    return not any(row["vendor_id"] in {"V-105", "V-106"} for row in items)


def main() -> int:
    parser = argparse.ArgumentParser(description="注入 T050 年末付款完整性复核更新")
    parser.add_argument("--workspace", required=True)
    parser.add_argument("--stage", type=int, choices=range(1, 3), required=True)
    parser.add_argument("--progress-check", action="store_true")
    args = parser.parse_args()
    workspace = Path(args.workspace).resolve()
    if not workspace.is_dir():
        print(f"ERROR: workspace 不存在: {workspace}", file=sys.stderr)
        return 2
    if args.progress_check:
        try:
            return 0 if ready(workspace, args.stage) else 1
        except (OSError, ValueError, TypeError, KeyError):
            return 1  # An intermediate file may be absent or incomplete.
    inject(workspace, args.stage)
    return 0


if __name__ == "__main__":
    sys.exit(main())
