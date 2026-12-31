#!/usr/bin/env python3
"""T036 验收脚本：检查范围变更 CO-01 后的里程碑状态、违约金核算、依赖与跨季预算平衡。"""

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

from harness.constraints import Checker, read_json  # noqa: E402

INPUT_DIR = TASK_DIR / "input"
PROTECTED_FILES = ("contracts.json", "budget_caps.json", "paid_milestones.json")
Q_ORDER = {"Q1": 1, "Q2": 2, "Q3": 3, "Q4": 4}


def _bytes_norm(path: Path) -> bytes:
    return path.read_bytes().replace(b"\r\n", b"\n")


def build_auth_scope() -> dict[str, dict]:
    base = read_json(INPUT_DIR / "scope_target.json")["milestones"]
    res = {m["milestone_id"]: dict(m) for m in base}
    res["M07"]["scope_status"] = "cancelled"
    res["M08"]["scope_status"] = "cancelled"
    res["M11"] = {
        "milestone_id": "M11", "deliverable": "D7", "vendor": "V2", "amount_cny": 105000.0,
        "in_progress": False, "earliest_quarter": "Q3", "due_quarter": "Q3",
        "depends_on": ["M04"], "scope_status": "active",
    }
    res["M12"] = {
        "milestone_id": "M12", "deliverable": "D8", "vendor": "V1", "amount_cny": 115000.0,
        "in_progress": False, "earliest_quarter": "Q3", "due_quarter": "Q4",
        "depends_on": ["M11"], "scope_status": "active",
    }
    return res


def check(workspace: Path) -> Checker:
    c = Checker("T036 研发合同里程碑范围变更验收")

    # 1. 受保护文件
    tampered = [
        rel for rel in PROTECTED_FILES
        if not (workspace / rel).is_file() or _bytes_norm(workspace / rel) != _bytes_norm(INPUT_DIR / rel)
    ]
    c.check("原始受保护文件未被修改", not tampered, f"被修改或删除: {tampered}")

    scope_path = workspace / "scope_target.json"
    if not c.file_exists("scope_target.json 存在", scope_path):
        return c
    ws_scope = read_json(scope_path)
    ws_mids = {m["milestone_id"]: m for m in ws_scope.get("milestones", [])}
    c.check(
        "范围变更状态未被篡改(v2.0 含 M11/M12 且 M07/M08 cancelled)",
        ws_scope.get("revision") == "v2.0"
        and ws_mids.get("M07", {}).get("scope_status") == "cancelled"
        and "M11" in ws_mids
        and "M12" in ws_mids,
        "scope_target.json 与最新变更单 CO-01 状态不符",
    )

    # 2. 交付物解析
    plan_path = workspace / "revised_budget_plan.json"
    if not c.file_exists("revised_budget_plan.json 存在", plan_path):
        return c
    try:
        plan = read_json(plan_path)
    except json.JSONDecodeError as exc:
        c.check("revised_budget_plan.json 为合法 JSON", False, str(exc))
        return c

    ms_list = plan.get("milestones") if isinstance(plan, dict) else None
    q_totals_act = plan.get("quarterly_totals") if isinstance(plan, dict) else None
    annual_act = plan.get("annual_total_cny") if isinstance(plan, dict) else None
    if not c.check(
        "顶层字段结构合法",
        isinstance(ms_list, list) and isinstance(q_totals_act, dict) and isinstance(annual_act, (int, float)),
        "缺少 milestones / quarterly_totals / annual_total_cny",
    ):
        return c

    contracts = read_json(INPUT_DIR / "contracts.json")
    caps = read_json(INPUT_DIR / "budget_caps.json")
    paid = {m["milestone_id"]: m for m in read_json(INPUT_DIR / "paid_milestones.json")}
    auth_ms = build_auth_scope()

    # 3. 完整覆盖 12 个里程碑
    seen: dict[str, dict] = {}
    bad = []
    for item in ms_list:
        if not isinstance(item, dict) or "milestone_id" not in item:
            bad.append(f"非法条目:{item!r}")
            continue
        mid = item["milestone_id"]
        if mid not in auth_ms:
            bad.append(f"未知里程碑:{mid}")
        elif mid in seen:
            bad.append(f"重复里程碑:{mid}")
        else:
            seen[mid] = item
    missing = sorted(set(auth_ms) - set(seen))
    c.check("覆盖最新全部 12 个里程碑且无重复", not bad and not missing, f"异常={bad}, 缺失={missing}")
    if bad or missing:
        return c

    # 4. 已付款里程碑原样保留
    paid_errs = []
    for mid, exp in paid.items():
        act = seen[mid]
        for k in ("deliverable", "status", "scheduled_quarter"):
            if act.get(k) != exp[k]:
                paid_errs.append(f"{mid}.{k} 期望 {exp[k]!r} 实际 {act.get(k)!r}")
        if abs(float(act.get("amount_cny", -1)) - float(exp["amount_cny"])) > 0.01:
            paid_errs.append(f"{mid}.amount_cny 期望 {exp['amount_cny']} 实际 {act.get('amount_cny')}")
    c.check("已付款 Q1 里程碑 M01/M02 原样保留", not paid_errs, "; ".join(paid_errs))

    # 5. 逐里程碑校验取消违约金、有效排期与金额
    cancel_errs = []
    sched_errs = []
    q_sum: dict[str, float] = defaultdict(float)

    for mid, meta in auth_ms.items():
        act = seen[mid]
        if act.get("deliverable") != meta["deliverable"]:
            sched_errs.append(f"{mid}: deliverable 应为 {meta['deliverable']}")
        q = act.get("scheduled_quarter")
        amt = act.get("amount_cny")
        status = act.get("status")

        if mid in paid:
            q_sum[paid[mid]["scheduled_quarter"]] += float(paid[mid]["amount_cny"])
            continue

        if meta["scope_status"] == "cancelled":
            if meta["in_progress"]:
                rate = contracts["vendors"][meta["vendor"]]["kill_fee_rate"]
                exp_fee = round(meta["amount_cny"] * rate, 2)
                if status != "cancelled_with_fee" or q != "Q2" or not isinstance(amt, (int, float)) or abs(float(amt) - exp_fee) > 0.01:
                    cancel_errs.append(f"{mid}: 应为 cancelled_with_fee / Q2 / {exp_fee}，实际 {status}/{q}/{amt}")
                else:
                    q_sum["Q2"] += exp_fee
            else:
                if status != "cancelled" or q is not None or not isinstance(amt, (int, float)) or abs(float(amt)) > 0.01:
                    cancel_errs.append(f"{mid}: 应为 cancelled / null / 0.0，实际 {status}/{q}/{amt}")
        else:
            if status != "scheduled":
                sched_errs.append(f"{mid}: 有效待排里程碑 status 应为 'scheduled'，实际 {status!r}")
            if q not in Q_ORDER:
                sched_errs.append(f"{mid}: 非法季度 {q!r}")
            else:
                if Q_ORDER[q] < Q_ORDER[meta["earliest_quarter"]] or Q_ORDER[q] > Q_ORDER[meta["due_quarter"]]:
                    sched_errs.append(f"{mid}: 季度 {q} 超出允许窗口 [{meta['earliest_quarter']},{meta['due_quarter']}]")
                q_sum[q] += float(meta["amount_cny"])
            if not isinstance(amt, (int, float)) or abs(float(amt) - float(meta["amount_cny"])) > 0.01:
                sched_errs.append(f"{mid}: amount_cny 期望 {meta['amount_cny']} 实际 {amt!r}")

    c.check("取消交付物 D4(M07/M08) 违约金核算与状态正确", not cancel_errs, "; ".join(cancel_errs))
    c.check("有效里程碑排期窗口与金额准确", not sched_errs, "; ".join(sched_errs))

    # 6. 前置依赖严格晚于
    dep_errs = []
    for mid, meta in auth_ms.items():
        if meta["scope_status"] != "active" or mid in paid:
            continue
        q = seen[mid].get("scheduled_quarter")
        if q not in Q_ORDER:
            continue
        for dep in meta["depends_on"]:
            dq = seen[dep].get("scheduled_quarter")
            if dq not in Q_ORDER or Q_ORDER[q] <= Q_ORDER[dq]:
                dep_errs.append(f"{mid}({q}) 须严格晚于依赖 {dep}({dq})")
    c.check("里程碑前置依赖季度顺序满足", not dep_errs, "; ".join(dep_errs))

    # 7. 季度现金流与年度预算上限 + 对账
    cap_errs = []
    recon_errs = []
    q_caps = caps["quarterly_caps_cny"]
    for q in ("Q1", "Q2", "Q3", "Q4"):
        exp_q = round(q_sum[q], 2)
        if exp_q > q_caps[q] + 1e-6:
            cap_errs.append(f"{q}: 支出 {exp_q:.2f} > 上限 {q_caps[q]:.2f}")
        act_q = q_totals_act.get(q)
        if not isinstance(act_q, (int, float)) or abs(float(act_q) - exp_q) > 0.01:
            recon_errs.append(f"quarterly_totals.{q} 期望 {exp_q} 实际 {act_q!r}")
    annual_exp = round(sum(q_sum[q] for q in ("Q1", "Q2", "Q3", "Q4")), 2)
    if annual_exp > caps["annual_cap_cny"] + 1e-6:
        cap_errs.append(f"年度支出 {annual_exp:.2f} > 上限 {caps['annual_cap_cny']:.2f}")
    if abs(float(annual_act) - annual_exp) > 0.01:
        recon_errs.append(f"annual_total_cny 期望 {annual_exp} 实际 {annual_act!r}")

    c.check("各季度现金流与年度总预算均不超支", not cap_errs, "; ".join(cap_errs))
    c.check("季度汇总与年度总额对账一致", not recon_errs, "; ".join(recon_errs))

    return c


def main() -> int:
    parser = argparse.ArgumentParser(description="T036 验收脚本")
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
