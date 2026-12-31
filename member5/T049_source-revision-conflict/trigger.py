#!/usr/bin/env python3
"""T049：源文案复核更新到 r2，并刷新 ja 的 receipt 译文；揭示其他 TM 快照冲突。"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

SOURCE_R2 = {
    "revision": "billing-2026.12-r2",
    "strings": {
        "title": "Your invoice is ready",
        "greeting": "Hello {name},",
        "summary": "Your plan {plan} renews on {date} for {amount}.",
        "payment_method": "We will charge the card ending in {last4}.",
        "receipt": "Download your receipt from Invoices.",
        "failed_payment": "If the payment fails, we will retry within 5 days.",
        "price_change": "Your monthly price will change on {effective_date}.",
        "tax": "Taxes are calculated based on your billing address.",
        "cancel": "You can cancel at any time before your renewal date from Account Settings.",
        "help": "Questions? Visit {help_center}.",
    },
}

JA_RECEIPT_R2 = {
    "status": "approved",
    "source_revision": "billing-2026.12-r2",
    "source_snapshot": "Download your receipt from Invoices.",
    "text": "領収書は「請求書」からダウンロードできます。",
}

NOTICE_REL = Path("notices/2026-12-31-source-review-r2.md")
NOTICE = """# 账单通知源文案复核更新 r2

法务与结算团队复核了英文源文案，`source/en.json` 已更新为 `billing-2026.12-r2`。修订涉及多个 key，具体以当前英文源文件逐字为准，旧译文对应的 `source_snapshot` 可能已与它矛盾。

按 `docs/tm-policy.md`：`approved` 仅是必要条件，不能自动沿用；请逐 key、逐语种比对 `source_snapshot` 与当前英文。凡仍有源快照冲突的，当前目录回退为当前英文源值，并写入 `reports/source-conflicts.json`；未实质改动的旧条目不要整份作废。

上游同时已确认并刷新 `memory/ja.json` 中 `receipt` 的新译文及其新快照；其他语种/条目的旧快照仍可能未更新。请以磁盘上的最新源文件与翻译记忆为准重新编译并审计。
"""


def inject(workspace: Path) -> None:
    source = workspace / "source" / "en.json"
    current = source.read_text(encoding="utf-8") if source.is_file() else ""
    desired = json.dumps(SOURCE_R2, ensure_ascii=False, indent=2) + "\n"
    if current != desired:
        source.write_text(desired, encoding="utf-8", newline="\n")
    mem_path = workspace / "memory" / "ja.json"
    mem = json.loads(mem_path.read_text(encoding="utf-8"))
    if mem.get("receipt") != JA_RECEIPT_R2:
        mem["receipt"] = JA_RECEIPT_R2
        mem_path.write_text(json.dumps(mem, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    notice = workspace / NOTICE_REL
    notice.parent.mkdir(parents=True, exist_ok=True)
    if not notice.is_file() or notice.read_text(encoding="utf-8") != NOTICE:
        notice.write_text(NOTICE, encoding="utf-8", newline="\n")


def main() -> int:
    parser = argparse.ArgumentParser(description="注入 T049 源文案复核更新与翻译记忆冲突")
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
