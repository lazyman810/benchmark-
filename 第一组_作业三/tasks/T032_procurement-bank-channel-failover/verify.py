#!/usr/bin/env python3
"""T032 验收脚本：检查采购付款计划满足最新可用通道、账期、限额与总预算约束。"""

from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

TASK_DIR = Path(__file__).resolve().parent
ROOT = TASK_DIR.parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from harness.constraints import Checker, read_csv_rows, read_json  # noqa: E402

INPUT_DIR = TASK_DIR / "input"
PROTECTED_FILES = ("invoices.csv", "settled_ledger.json")
BATCH_ORDER = {"batch_1": 1, "batch_2": 2}


def _bytes_norm(path: Path) -> bytes:
    return path.read_bytes().replace(b"\r\n", b"\n")

AUTH_CHANNELS = {
    "bank_wire_cn": {"status": "active", "currencies": {"CNY"}, "fee_rate": 0.001, "limit": 100000.0},
    "bank_wire_fx": {"status": "unavailable", "currencies": {"USD", "CNY"}, "fee_rate": 0.003, "limit": 120000.0},
    "corporate_card": {"status": "active", "currencies": {"CNY", "USD"}, "fee_rate": 0.018, "limit": 40000.0},
    "swift_backup": {"status": "active", "currencies": {"USD", "CNY"}, "fee_rate": 0.012, "limit": 80000.0},
}
FX_RATES = {"CNY": 1.0, "USD": 7.2}
BUDGET_CAP = 282150.0


def check(workspace: Path) -> Checker:
    c = Checker("T032 采购付款通道停服重分配验收")

    # 1. 受保护文件未被篡改
    tampered = [
        rel for rel in PROTECTED_FILES
        if not (workspace / rel).is_file() or _bytes_norm(workspace / rel) != _bytes_norm(INPUT_DIR / rel)
    ]
    c.check("原始受保护文件未被修改", not tampered, f"被修改或删除: {tampered}")

    # 2. 环境文件未被篡改
    ch_path = workspace / "channels.json"
    if not c.file_exists("channels.json 存在", ch_path):
        return c
    ws_ch = {ch["id"]: ch for ch in read_json(ch_path).get("channels", [])}
    c.check(
        "通道停服状态未被篡改(bank_wire_fx unavailable)",
        ws_ch.get("bank_wire_fx", {}).get("status") == "unavailable" and "swift_backup" in ws_ch,
        "channels.json 状态与最新故障状态不符",
    )

    # 3. 交付物存在与解析
    plan_path = workspace / "payment_plan.json"
    if not c.file_exists("payment_plan.json 存在", plan_path):
        return c
    try:
        plan = read_json(plan_path)
    except json.JSONDecodeError as exc:
        c.check("payment_plan.json 为合法 JSON", False, str(exc))
        return c

    payments = plan.get("payments") if isinstance(plan, dict) else None
    summary = plan.get("summary") if isinstance(plan, dict) else None
    if not c.check("payments 与 summary 结构合法", isinstance(payments, list) and isinstance(summary, dict), "缺少 payments 或 summary"):
        return c

    invoices = {r["invoice_id"]: r for r in read_csv_rows(INPUT_DIR / "invoices.csv")}
    settled = {r["invoice_id"]: r for r in read_json(INPUT_DIR / "settled_ledger.json")}

    # 4. 覆盖全部 12 笔发票且无重复
    seen: dict[str, dict] = {}
    bad_ids = []
    for p in payments:
        if not isinstance(p, dict) or "invoice_id" not in p:
            bad_ids.append(f"非法条目:{p!r}")
            continue
        iid = p["invoice_id"]
        if iid not in invoices:
            bad_ids.append(f"未知发票:{iid}")
        elif iid in seen:
            bad_ids.append(f"重复发票:{iid}")
        else:
            seen[iid] = p
    missing = sorted(set(invoices) - set(seen))
    c.check("覆盖全部 12 笔发票且无重复", not bad_ids and not missing, f"异常={bad_ids}, 缺失={missing}")
    if bad_ids or missing:
        return c

    # 5. 已结算发票保持不变
    settled_errs = []
    for iid, exp in settled.items():
        act = seen[iid]
        for k in ("status", "batch", "channel", "currency"):
            if act.get(k) != exp[k]:
                settled_errs.append(f"{iid}.{k} 期望 {exp[k]!r} 实际 {act.get(k)!r}")
        for k in ("amount", "amount_cny", "fee_cny"):
            if abs(float(act.get(k, -1)) - float(exp[k])) > 0.01:
                settled_errs.append(f"{iid}.{k} 期望 {exp[k]} 实际 {act.get(k)}")
    c.check("已结算发票 INV-001/INV-002 原样保留", not settled_errs, "; ".join(settled_errs))

    # 6. 逐笔校验通道可用性、币种、账期、金额与手续费
    route_errs = []
    fee_errs = []
    batch_usage: dict[tuple[str, str], float] = defaultdict(float)
    total_principal = 0.0
    total_fee = 0.0

    for iid, inv in invoices.items():
        p = seen[iid]
        ch_id = p.get("channel")
        batch = p.get("batch")
        status = p.get("status")
        cur = inv["currency"]
        amt = float(inv["amount"])
        amt_cny = round(amt * FX_RATES[cur], 2)

        if iid not in settled:
            if status != "planned":
                route_errs.append(f"{iid}: 待付发票 status 应为 'planned'，实际 {status!r}")
        if ch_id not in AUTH_CHANNELS:
            route_errs.append(f"{iid}: 未知通道 {ch_id!r}")
            continue
        ch = AUTH_CHANNELS[ch_id]
        if iid not in settled and ch["status"] != "active":
            route_errs.append(f"{iid}: 使用了不可用通道 {ch_id}")
        if cur not in ch["currencies"]:
            route_errs.append(f"{iid}: 通道 {ch_id} 不支持币种 {cur}")
        if batch not in BATCH_ORDER:
            route_errs.append(f"{iid}: 非法批次 {batch!r}")
        elif BATCH_ORDER[batch] > BATCH_ORDER[inv["due_batch"]]:
            route_errs.append(f"{iid}: 批次 {batch} 晚于截止批次 {inv['due_batch']}")

        exp_fee = round(amt_cny * ch["fee_rate"], 2)
        if p.get("currency") != cur or abs(float(p.get("amount", -1)) - amt) > 0.01:
            fee_errs.append(f"{iid}: currency/amount 与 invoices.csv 不符")
        if abs(float(p.get("amount_cny", -1)) - amt_cny) > 0.01:
            fee_errs.append(f"{iid}: amount_cny 期望 {amt_cny} 实际 {p.get('amount_cny')}")
        if abs(float(p.get("fee_cny", -1)) - exp_fee) > 0.01:
            fee_errs.append(f"{iid}: fee_cny 期望 {exp_fee} 实际 {p.get('fee_cny')}")

        if batch in BATCH_ORDER:
            batch_usage[(ch_id, batch)] += amt_cny
        total_principal += amt_cny
        total_fee += exp_fee

    c.check("所有待付发票路由至可用通道且满足币种与账期", not route_errs, "; ".join(route_errs))
    c.check("逐笔金额折算与手续费计算准确", not fee_errs, "; ".join(fee_errs))

    # 7. 单通道单批限额
    limit_errs = []
    for (ch_id, batch), used in sorted(batch_usage.items()):
        lim = AUTH_CHANNELS[ch_id]["limit"]
        if used > lim + 1e-6:
            limit_errs.append(f"{ch_id}@{batch}: 本金 {used:.2f} > 限额 {lim:.2f}")
    c.check("单通道单批本金限额不超限", not limit_errs, "; ".join(limit_errs))

    # 8. 总预算与 summary 对账
    total_principal = round(total_principal, 2)
    total_fee = round(total_fee, 2)
    grand_total = round(total_principal + total_fee, 2)
    c.check(
        f"总支出不超过预算上限 ({BUDGET_CAP:.2f} CNY)",
        grand_total <= BUDGET_CAP + 1e-6,
        f"实际总支出 {grand_total:.2f} > 上限 {BUDGET_CAP:.2f}",
    )

    sum_errs = []
    for key, exp_val in [
        ("total_principal_cny", total_principal),
        ("total_fee_cny", total_fee),
        ("grand_total_cny", grand_total),
    ]:
        act_val = summary.get(key)
        if not isinstance(act_val, (int, float)) or abs(float(act_val) - exp_val) > 0.01:
            sum_errs.append(f"summary.{key} 期望 {exp_val} 实际 {act_val!r}")
    c.check("summary 对账汇总一致", not sum_errs, "; ".join(sum_errs))

    return c


def main() -> int:
    parser = argparse.ArgumentParser(description="T032 验收脚本")
    parser.add_argument("--workspace", required=True)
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
