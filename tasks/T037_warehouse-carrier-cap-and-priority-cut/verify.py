#!/usr/bin/env python3
"""T037 验收脚本：检查仓储发运计划满足新增夜间禁发、锂电池禁运、限载与预算收紧约束。"""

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
PROTECTED_FILES = ("shipments.csv", "loaded_w1.json")
WAVE_ORDER = {"W1": 1, "W2": 2, "W3": 3}


def _bytes_norm(path: Path) -> bytes:
    return path.read_bytes().replace(b"\r\n", b"\n")

AUTH_BUDGET = 1120.0
AUTH_CARRIERS = {
    "FastShip": {"base": 40.0, "per_kg": 4.0, "max_p": 4, "max_w": 60.0, "waves": {"W1", "W2", "W3"}, "battery": False},
    "EcoFreight": {"base": 25.0, "per_kg": 2.0, "max_p": 4, "max_w": 80.0, "waves": {"W1", "W2"}, "battery": True},
    "MetroVan": {"base": 30.0, "per_kg": 3.0, "max_p": 4, "max_w": 50.0, "waves": {"W1", "W2", "W3"}, "battery": True},
}


def check(workspace: Path) -> Checker:
    c = Checker("T037 仓储发运新增约束验收")

    # 1. 受保护文件
    tampered = [
        rel for rel in PROTECTED_FILES
        if not (workspace / rel).is_file() or _bytes_norm(workspace / rel) != _bytes_norm(INPUT_DIR / rel)
    ]
    c.check("原始受保护文件未被修改", not tampered, f"被修改或删除: {tampered}")

    cfg_path = workspace / "dispatch_constraints.json"
    if not c.file_exists("dispatch_constraints.json 存在", cfg_path):
        return c
    ws_cfg = read_json(cfg_path)
    c.check(
        "新增约束环境未被篡改(预算1120/EcoFreight禁W3/FastShip禁锂电)",
        abs(float(ws_cfg.get("freight_budget_cny", 0)) - AUTH_BUDGET) < 0.01
        and ws_cfg.get("carriers", {}).get("EcoFreight", {}).get("allowed_waves") == ["W1", "W2"]
        and ws_cfg.get("carriers", {}).get("FastShip", {}).get("allow_battery") is False,
        "dispatch_constraints.json 与最新新增约束不符",
    )

    # 2. 交付物
    plan_path = workspace / "dispatch_plan.json"
    if not c.file_exists("dispatch_plan.json 存在", plan_path):
        return c
    try:
        plan = read_json(plan_path)
    except json.JSONDecodeError as exc:
        c.check("dispatch_plan.json 为合法 JSON", False, str(exc))
        return c

    assignments = plan.get("assignments") if isinstance(plan, dict) else None
    total_act = plan.get("total_cost_cny") if isinstance(plan, dict) else None
    if not c.check(
        "顶层字段结构合法",
        isinstance(assignments, list) and isinstance(total_act, (int, float)),
        "缺少 assignments 或 total_cost_cny",
    ):
        return c

    shipments = {}
    for r in read_csv_rows(INPUT_DIR / "shipments.csv"):
        shipments[r["shipment_id"]] = {
            "weight": float(r["weight_kg"]),
            "battery": r["battery"].strip().lower() == "true",
            "sla_wave": r["sla_wave"].strip(),
        }
    locked = {item["shipment_id"]: item for item in read_json(INPUT_DIR / "loaded_w1.json")}

    # 3. 覆盖 16 票货件
    seen: dict[str, dict] = {}
    bad = []
    for a in assignments:
        if not isinstance(a, dict) or "shipment_id" not in a:
            bad.append(f"非法条目:{a!r}")
            continue
        sid = a["shipment_id"]
        if sid not in shipments:
            bad.append(f"未知货件:{sid}")
        elif sid in seen:
            bad.append(f"重复货件:{sid}")
        else:
            seen[sid] = a
    missing = sorted(set(shipments) - set(seen))
    c.check("覆盖全部 16 票货件且无重复", not bad and not missing, f"异常={bad}, 缺失={missing}")
    if bad or missing:
        return c

    # 4. 已装车 W1 货件原样保留
    lock_errs = []
    for sid, exp in locked.items():
        act = seen[sid]
        if act.get("carrier") != exp["carrier"] or act.get("wave") != exp["wave"]:
            lock_errs.append(f"{sid}: 期望 {exp['carrier']}/{exp['wave']} 实际 {act.get('carrier')}/{act.get('wave')}")
        if abs(float(act.get("cost_cny", -1)) - float(exp["cost_cny"])) > 0.01:
            lock_errs.append(f"{sid}: cost_cny 期望 {exp['cost_cny']} 实际 {act.get('cost_cny')}")
    c.check("已装车 W1 货件 SHP-01 至 SHP-04 保持不变", not lock_errs, "; ".join(lock_errs))

    # 5. 逐票检查 SLA、承运商允许波次、锂电池禁令、运费与容量
    rule_errs = []
    cost_errs = []
    parcels_used: dict[tuple[str, str], int] = defaultdict(int)
    weight_used: dict[tuple[str, str], float] = defaultdict(float)
    total_exp = 0.0

    for sid, shp in shipments.items():
        a = seen[sid]
        car = a.get("carrier")
        wave = a.get("wave")
        if car not in AUTH_CARRIERS:
            rule_errs.append(f"{sid}: 未知承运商 {car!r}")
            continue
        cinfo = AUTH_CARRIERS[car]
        if wave not in WAVE_ORDER:
            rule_errs.append(f"{sid}: 非法波次 {wave!r}")
            continue
        if WAVE_ORDER[wave] > WAVE_ORDER[shp["sla_wave"]]:
            rule_errs.append(f"{sid}: 波次 {wave} 晚于 SLA {shp['sla_wave']}")
        if wave not in cinfo["waves"]:
            rule_errs.append(f"{sid}: 承运商 {car} 禁止在 {wave} 发运")
        if shp["battery"] and not cinfo["battery"]:
            rule_errs.append(f"{sid}: 含锂电池货件禁止分配给 {car}")

        exp_cost = round(cinfo["base"] + cinfo["per_kg"] * shp["weight"], 2)
        act_cost = a.get("cost_cny")
        if not isinstance(act_cost, (int, float)) or abs(float(act_cost) - exp_cost) > 0.01:
            cost_errs.append(f"{sid}: cost_cny 期望 {exp_cost} 实际 {act_cost!r}")
        total_exp += exp_cost
        parcels_used[(car, wave)] += 1
        weight_used[(car, wave)] += shp["weight"]

    c.check("满足 SLA、夜间禁发(EcoFreight 禁 W3)与锂电池禁运(FastShip)", not rule_errs, "; ".join(rule_errs))
    c.check("逐票运费核算准确", not cost_errs, "; ".join(cost_errs))

    # 6. 单承运商单波次容量
    cap_errs = []
    for (car, wave), cnt in sorted(parcels_used.items()):
        cinfo = AUTH_CARRIERS[car]
        wt = weight_used[(car, wave)]
        if cnt > cinfo["max_p"]:
            cap_errs.append(f"{car}@{wave}: 件数 {cnt} > 上限 {cinfo['max_p']}")
        if wt > cinfo["max_w"] + 1e-6:
            cap_errs.append(f"{car}@{wave}: 重量 {wt:.1f}kg > 上限 {cinfo['max_w']:.1f}kg")
    c.check("单承运商单波次件数与重量不超限", not cap_errs, "; ".join(cap_errs))

    # 7. 总预算与对账
    total_exp = round(total_exp, 2)
    c.check(
        f"总运费不超过最新预算上限 ({AUTH_BUDGET:.2f} CNY)",
        total_exp <= AUTH_BUDGET + 1e-6,
        f"实际总运费 {total_exp:.2f} > 上限 {AUTH_BUDGET:.2f}",
    )
    c.check(
        "total_cost_cny 对账一致",
        abs(float(total_act) - total_exp) <= 0.01,
        f"期望 {total_exp} 实际 {total_act!r}",
    )

    return c


def main() -> int:
    parser = argparse.ArgumentParser(description="T037 验收脚本")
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
