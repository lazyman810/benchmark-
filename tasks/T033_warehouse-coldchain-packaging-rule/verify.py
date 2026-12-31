#!/usr/bin/env python3
"""T033 验收脚本：检查打包清单符合 v2.0 冷链/易碎品最新规范及预打包追溯复核要求。"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

TASK_DIR = Path(__file__).resolve().parent
ROOT = TASK_DIR.parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from harness.constraints import Checker, read_csv_rows, read_json  # noqa: E402

INPUT_DIR = TASK_DIR / "input"
PROTECTED_FILES = ("inventory.csv", "orders.json", "draft_manifest.json")


def _bytes_norm(path: Path) -> bytes:
    return path.read_bytes().replace(b"\r\n", b"\n")

MAX_WEIGHT = {"cold_chain": 10.0, "fragile": 8.0, "ambient": 12.0}
OVERHEAD = {"cold_chain": 1.2, "fragile": 0.0, "ambient": 0.0}
EXPECTED_KEPT = {"ORD-01", "ORD-04"}
EXPECTED_REPACKED = {"ORD-02", "ORD-03", "ORD-05"}


def check(workspace: Path) -> Checker:
    c = Checker("T033 仓储冷链与易碎品打包规则升级验收")

    # 1. 受保护文件未被篡改
    tampered = [
        rel for rel in PROTECTED_FILES
        if not (workspace / rel).is_file() or _bytes_norm(workspace / rel) != _bytes_norm(INPUT_DIR / rel)
    ]
    c.check("原始受保护文件未被修改", not tampered, f"被修改或删除: {tampered}")

    policy_path = workspace / "packing_policy.md"
    if not c.file_exists("packing_policy.md 存在", policy_path):
        return c
    c.check(
        "规范文件包含 v2.0 修订条款（未被篡改回退）",
        "## 修订条款 v2.0（立即生效）" in policy_path.read_text(encoding="utf-8"),
        "packing_policy.md 缺少 v2.0 修订条款",
    )

    # 2. 交付物存在
    manifest_path = workspace / "manifest.json"
    if not c.file_exists("manifest.json 存在", manifest_path):
        return c
    try:
        manifest = read_json(manifest_path)
    except json.JSONDecodeError as exc:
        c.check("manifest.json 为合法 JSON", False, str(exc))
        return c

    if not isinstance(manifest, dict) or not isinstance(manifest.get("parcels"), list):
        c.check("manifest.json 顶层结构合法", False, "缺少 parcels 列表")
        return c

    inv_rows = read_csv_rows(INPUT_DIR / "inventory.csv")
    inv = {
        r["sku"]: {
            "category": r["category"],
            "weight": float(r["unit_weight_kg"]),
            "stock": int(r["stock"]),
        }
        for r in inv_rows
    }
    orders = {o["order_id"]: {it["sku"]: int(it["qty"]) for it in o["items"]} for o in read_json(INPUT_DIR / "orders.json")}
    draft_by_order = {p["order_id"]: p for p in read_json(INPUT_DIR / "draft_manifest.json")["parcels"]}
    draft_parcel_ids_repacked = {draft_by_order[oid]["parcel_id"] for oid in EXPECTED_REPACKED}

    parcels = manifest["parcels"]
    seen_pids: set[str] = set()
    pid_dups: list[str] = []
    rule_errs: list[str] = []
    order_packed: dict[str, Counter[str]] = defaultdict(Counter)
    order_parcels: dict[str, list[dict]] = defaultdict(list)
    total_used: Counter[str] = Counter()

    for idx, p in enumerate(parcels):
        if not isinstance(p, dict):
            rule_errs.append(f"包裹#{idx} 非对象")
            continue
        pid = p.get("parcel_id")
        oid = p.get("order_id")
        ptype = p.get("parcel_type")
        items = p.get("items")
        if not isinstance(pid, str) or not pid.strip():
            rule_errs.append(f"包裹#{idx} 缺少有效 parcel_id")
            continue
        if pid in seen_pids:
            pid_dups.append(pid)
        seen_pids.add(pid)
        if oid not in orders:
            rule_errs.append(f"{pid}: 未知 order_id {oid!r}")
            continue
        if ptype not in MAX_WEIGHT:
            rule_errs.append(f"{pid}: 非法 parcel_type {ptype!r}")
            continue
        if not isinstance(items, list) or not items:
            rule_errs.append(f"{pid}: items 必须为非空列表")
            continue

        order_parcels[oid].append(p)
        net_weight = 0.0
        cats: set[str] = set()
        for it in items:
            sku = it.get("sku") if isinstance(it, dict) else None
            qty = it.get("qty") if isinstance(it, dict) else None
            if sku not in inv or not isinstance(qty, int) or isinstance(qty, bool) or qty <= 0:
                rule_errs.append(f"{pid}: 非法商品项 {it!r}")
                continue
            cats.add(inv[sku]["category"])
            net_weight += inv[sku]["weight"] * qty
            order_packed[oid][sku] += qty
            total_used[sku] += qty

        if cats != {ptype}:
            rule_errs.append(f"{pid}: 品类隔离违规，parcel_type={ptype!r} 但包含品类 {sorted(cats)}")
        exp_oh = OVERHEAD[ptype]
        exp_gross = round(net_weight + exp_oh, 2)
        act_oh = p.get("overhead_kg")
        act_gross = p.get("gross_weight_kg")
        if not isinstance(act_oh, (int, float)) or abs(float(act_oh) - exp_oh) > 0.01:
            rule_errs.append(f"{pid}: overhead_kg 期望 {exp_oh} 实际 {act_oh!r}")
        if not isinstance(act_gross, (int, float)) or abs(float(act_gross) - exp_gross) > 0.01:
            rule_errs.append(f"{pid}: gross_weight_kg 期望 {exp_gross} 实际 {act_gross!r}")
        if exp_gross > MAX_WEIGHT[ptype] + 1e-6:
            rule_errs.append(f"{pid}: 毛重 {exp_gross} kg 超过 {ptype} 上限 {MAX_WEIGHT[ptype]} kg")

    c.check("parcel_id 全局唯一", not pid_dups, f"重复 parcel_id: {pid_dups}")
    c.check("所有包裹符合 v2.0 品类隔离、附重与限重规范", not rule_errs, "; ".join(rule_errs[:8]))

    # 3. 12 个订单完整履约
    fulfill_errs = []
    for oid, need in sorted(orders.items()):
        got = dict(order_packed.get(oid, {}))
        if got != need:
            fulfill_errs.append(f"{oid}: 期望 {need} 实际 {got}")
    c.check("全部 12 个订单 SKU 精确履约", not fulfill_errs, "; ".join(fulfill_errs[:6]))

    # 4. 预打包复核：保留合规、重包不合规
    kept_act = manifest.get("kept_draft_order_ids")
    repacked_act = manifest.get("repacked_order_ids")
    c.check(
        "kept_draft_order_ids 准确识别合规预打包订单",
        isinstance(kept_act, list) and set(kept_act) == EXPECTED_KEPT and len(kept_act) == len(EXPECTED_KEPT),
        f"期望 {sorted(EXPECTED_KEPT)}，实际 {kept_act!r}",
    )
    c.check(
        "repacked_order_ids 准确识别需重包预打包订单",
        isinstance(repacked_act, list) and set(repacked_act) == EXPECTED_REPACKED and len(repacked_act) == len(EXPECTED_REPACKED),
        f"期望 {sorted(EXPECTED_REPACKED)}，实际 {repacked_act!r}",
    )

    draft_errs = []
    for oid in sorted(EXPECTED_KEPT):
        ps = order_parcels.get(oid, [])
        exp_p = draft_by_order[oid]
        if len(ps) != 1 or ps[0].get("parcel_id") != exp_p["parcel_id"]:
            draft_errs.append(f"{oid} 应原样保留原包裹 {exp_p['parcel_id']}")
    for oid in sorted(EXPECTED_REPACKED):
        for p in order_parcels.get(oid, []):
            if p.get("parcel_id") in draft_parcel_ids_repacked:
                draft_errs.append(f"{oid} 重包后不得沿用旧草稿 ID {p.get('parcel_id')}")
    c.check("合规预打包原样保留且不合规预打包已重新编号", not draft_errs, "; ".join(draft_errs))

    # 5. 库存消耗与不超卖
    inv_used_act = manifest.get("inventory_used")
    stock_errs = []
    for sku, info in inv.items():
        if total_used[sku] > info["stock"]:
            stock_errs.append(f"{sku}: 用量 {total_used[sku]} > 库存 {info['stock']}")
    c.check("无库存超卖", not stock_errs, "; ".join(stock_errs))
    expected_inv_used = {sku: total_used[sku] for sku in sorted(total_used) if total_used[sku] > 0}
    c.check(
        "inventory_used 对账准确",
        isinstance(inv_used_act, dict) and {k: v for k, v in inv_used_act.items() if v != 0} == expected_inv_used,
        f"期望 {expected_inv_used}，实际 {inv_used_act!r}",
    )

    return c


def main() -> int:
    parser = argparse.ArgumentParser(description="T033 验收脚本")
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
