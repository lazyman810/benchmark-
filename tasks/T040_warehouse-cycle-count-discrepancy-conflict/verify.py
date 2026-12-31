#!/usr/bin/env python3
"""T040 验收脚本：检查盘点差异暴露后的订单分配、优先级保障、初始拣货单回滚/改派与库存对账。"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

TASK_DIR = Path(__file__).resolve().parent
ROOT = TASK_DIR.parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from harness.constraints import Checker, read_json  # noqa: E402

INPUT_DIR = TASK_DIR / "input"
PROTECTED_FILES = ("inventory_snapshot.json", "orders.json", "initial_picks.json", "shipping_rates.json")


def _bytes_norm(path: Path) -> bytes:
    return path.read_bytes().replace(b"\r\n", b"\n")

AUTH_STOCK = {
    "WH-East": {"SKU-A01": 7, "SKU-B02": 6, "SKU-C03": 20},
    "WH-West": {"SKU-A01": 10, "SKU-B02": 10, "SKU-C03": 20},
}
MAX_SHIPPING = 275


def check(workspace: Path) -> Checker:
    c = Checker("T040 仓储盘点差异与缺货回滚重配验收")

    # 1. 受保护文件
    tampered = [
        rel for rel in PROTECTED_FILES
        if not (workspace / rel).is_file() or _bytes_norm(workspace / rel) != _bytes_norm(INPUT_DIR / rel)
    ]
    c.check("原始受保护文件未被修改", not tampered, f"被修改或删除: {tampered}")

    audit_path = workspace / "cycle_count_audit.json"
    c.check(
        "实地盘点审计报告存在且未被篡改",
        audit_path.is_file() and read_json(audit_path).get("physical_inventory") == AUTH_STOCK,
        "缺少或篡改了 cycle_count_audit.json",
    )

    # 2. 交付物
    out_path = workspace / "allocation_result.json"
    if not c.file_exists("allocation_result.json 存在", out_path):
        return c
    try:
        out = read_json(out_path)
    except json.JSONDecodeError as exc:
        c.check("allocation_result.json 为合法 JSON", False, str(exc))
        return c

    allocs = out.get("allocations") if isinstance(out, dict) else None
    mods = out.get("modified_initial_picks") if isinstance(out, dict) else None
    rem_act = out.get("remaining_inventory") if isinstance(out, dict) else None
    ship_act = out.get("total_shipping_cost_cny") if isinstance(out, dict) else None
    if not c.check(
        "顶层字段结构合法",
        isinstance(allocs, list) and isinstance(mods, list) and isinstance(rem_act, dict) and isinstance(ship_act, (int, float)),
        "缺少 allocations / modified_initial_picks / remaining_inventory / total_shipping_cost_cny",
    ):
        return c

    orders = {o["order_id"]: o for o in read_json(INPUT_DIR / "orders.json")}
    init_picks = {p["order_id"]: p["warehouse"] for p in read_json(INPUT_DIR / "initial_picks.json")}
    rates = read_json(INPUT_DIR / "shipping_rates.json")["rates_cny"]

    # 3. 覆盖 12 笔订单
    seen: dict[str, dict] = {}
    bad = []
    for a in allocs:
        if not isinstance(a, dict) or "order_id" not in a:
            bad.append(f"非法条目:{a!r}")
            continue
        oid = a["order_id"]
        if oid not in orders:
            bad.append(f"未知订单:{oid}")
        elif oid in seen:
            bad.append(f"重复订单:{oid}")
        else:
            seen[oid] = a
    missing = sorted(set(orders) - set(seen))
    c.check("覆盖全部 12 笔订单且无重复", not bad and not missing, f"异常={bad}, 缺失={missing}")
    if bad or missing:
        return c

    # 4. 扣减真实物理库存并校验单票运费
    rem = {wh: dict(skus) for wh, skus in AUTH_STOCK.items()}
    fmt_errs = []
    total_ship = 0

    for oid, order in orders.items():
        a = seen[oid]
        st = a.get("status")
        wh = a.get("warehouse")
        cost = a.get("shipping_cost_cny")
        if st == "fulfilled":
            if wh not in rem:
                fmt_errs.append(f"{oid}: 非法仓库 {wh!r}")
                continue
            for sku, qty in order["items"].items():
                rem[wh][sku] -= int(qty)
            exp_cost = int(rates[wh][order["region"]])
            if cost != exp_cost:
                fmt_errs.append(f"{oid}: shipping_cost_cny 期望 {exp_cost} 实际 {cost!r}")
            total_ship += exp_cost
        elif st == "backorder":
            if wh is not None:
                fmt_errs.append(f"{oid}: backorder 订单 warehouse 须为 null，实际 {wh!r}")
            if cost != 0:
                fmt_errs.append(f"{oid}: backorder 订单 shipping_cost_cny 须为 0，实际 {cost!r}")
        else:
            fmt_errs.append(f"{oid}: 非法状态 {st!r}")

    c.check("订单状态、仓库与单票运费格式正确", not fmt_errs, "; ".join(fmt_errs))

    # 5. 无物理库存超卖
    oversell = [
        f"{wh}.{sku}={val}"
        for wh, skus in rem.items()
        for sku, val in skus.items()
        if val < 0
    ]
    c.check("无真实物理库存超卖", not oversell, f"库存为负: {oversell}")

    # 6. 严格优先级：VIP(4/4) 与 Standard(5/5) 全履约，且不得无故 backorder 有货订单
    prio_errs = []
    for oid, order in orders.items():
        st = seen[oid].get("status")
        if order["priority"] in ("VIP", "Standard") and st != "fulfilled":
            prio_errs.append(f"{oid}({order['priority']}) 未履约，违反优先级要求")
        if st == "backorder":
            # 检查是否存在任一仓库剩余物理库存仍可整单满足该订单
            for wh, stock in rem.items():
                if all(stock.get(sku, 0) >= int(qty) for sku, qty in order["items"].items()):
                    prio_errs.append(f"{oid} 在 {wh} 仍有充足剩余库存却被无故标为 backorder")
                    break
    c.check("严格满足 VIP > Standard > Economy 优先级且无多余缺货", not prio_errs, "; ".join(prio_errs))

    # 7. modified_initial_picks 准确记录初始拣货单变更
    expected_mods: dict[str, dict] = {}
    for oid, orig_wh in init_picks.items():
        act = seen[oid]
        if act.get("status") == "backorder":
            expected_mods[oid] = {
                "order_id": oid,
                "from_warehouse": orig_wh,
                "action": "rolled_back",
                "to_warehouse": None,
            }
        elif act.get("warehouse") != orig_wh:
            expected_mods[oid] = {
                "order_id": oid,
                "from_warehouse": orig_wh,
                "action": "rerouted",
                "to_warehouse": act.get("warehouse"),
            }

    mod_errs = []
    act_mods_by_id: dict[str, dict] = {}
    for m in mods:
        if not isinstance(m, dict) or "order_id" not in m:
            mod_errs.append(f"非法记录:{m!r}")
            continue
        oid = m["order_id"]
        if oid in act_mods_by_id:
            mod_errs.append(f"重复记录:{oid}")
        act_mods_by_id[oid] = m
    if set(act_mods_by_id.keys()) != set(expected_mods.keys()):
        mod_errs.append(f"变更订单集合期望 {sorted(expected_mods)} 实际 {sorted(act_mods_by_id)}")
    else:
        for oid, exp_m in expected_mods.items():
            act_m = act_mods_by_id[oid]
            for k in ("from_warehouse", "action", "to_warehouse"):
                if act_m.get(k) != exp_m[k]:
                    mod_errs.append(f"{oid}.{k} 期望 {exp_m[k]!r} 实际 {act_m.get(k)!r}")
    c.check("modified_initial_picks 准确记录改派与回滚", not mod_errs, "; ".join(mod_errs))

    # 8. 剩余库存与总运费对账
    c.check("remaining_inventory 与真实物理库存扣减一致", rem_act == rem, f"期望 {rem} 实际 {rem_act}")
    c.check(
        f"总运费不超过控制目标 ({MAX_SHIPPING} CNY)",
        total_ship <= MAX_SHIPPING,
        f"实际总运费 {total_ship} > 上限 {MAX_SHIPPING}",
    )
    c.check("total_shipping_cost_cny 对账一致", ship_act == total_ship, f"期望 {total_ship} 实际 {ship_act!r}")

    return c


def main() -> int:
    parser = argparse.ArgumentParser(description="T040 验收脚本")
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
