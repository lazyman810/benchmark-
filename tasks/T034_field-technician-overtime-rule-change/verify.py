#!/usr/bin/env python3
"""T034 验收脚本：检查现场运维排班表满足 v2.0 工时、高压认证、冷却与跨区缓冲规范。"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

TASK_DIR = Path(__file__).resolve().parent
ROOT = TASK_DIR.parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from harness.constraints import Checker, read_json  # noqa: E402

INPUT_DIR = TASK_DIR / "input"
PROTECTED_FILES = ("technicians.json", "work_orders.json", "dispatched_lock.json")


def _bytes_norm(path: Path) -> bytes:
    return path.read_bytes().replace(b"\r\n", b"\n")
DAY_ORDER = {"Day1": 1, "Day2": 2}
TIME_RE = re.compile(r"^(\d{2}):(\d{2})$")

WINDOW_START = 8 * 60
WINDOW_END = 18 * 60
MAX_DAILY_MIN = 420
MIN_HV_LEVEL = 2
HV_COOLDOWN_MIN = 30
CROSS_ZONE_MIN = 45


def parse_time(val: object) -> int | None:
    if not isinstance(val, str):
        return None
    m = TIME_RE.match(val)
    if not m:
        return None
    hh, mm = int(m.group(1)), int(m.group(2))
    if not (0 <= hh <= 23 and 0 <= mm <= 59):
        return None
    return hh * 60 + mm


def check(workspace: Path) -> Checker:
    c = Checker("T034 现场运维排班新规验收")

    # 1. 受保护输入未被修改
    tampered = [
        rel for rel in PROTECTED_FILES
        if not (workspace / rel).is_file() or _bytes_norm(workspace / rel) != _bytes_norm(INPUT_DIR / rel)
    ]
    c.check("原始受保护文件未被修改", not tampered, f"被修改或删除: {tampered}")

    rules_path = workspace / "dispatch_rules.md"
    if not c.file_exists("dispatch_rules.md 存在", rules_path):
        return c
    c.check(
        "规范文件包含 v2.0 修订条款（未被篡改回退）",
        "## 安全与工时修订（v2.0 立即生效）" in rules_path.read_text(encoding="utf-8"),
        "dispatch_rules.md 缺少 v2.0 修订条款",
    )

    # 2. 交付物检查
    roster_path = workspace / "roster.json"
    if not c.file_exists("roster.json 存在", roster_path):
        return c
    try:
        roster = read_json(roster_path)
    except json.JSONDecodeError as exc:
        c.check("roster.json 为合法 JSON", False, str(exc))
        return c

    assignments = roster.get("assignments") if isinstance(roster, dict) else None
    if not c.check("assignments 为列表", isinstance(assignments, list), "缺少 assignments 列表"):
        return c

    techs = {t["id"]: t for t in read_json(INPUT_DIR / "technicians.json")}
    orders = {o["order_id"]: o for o in read_json(INPUT_DIR / "work_orders.json")}
    locked = {item["order_id"]: item for item in read_json(INPUT_DIR / "dispatched_lock.json")}

    # 3. 覆盖全部 16 个工单且无重复
    seen: dict[str, dict] = {}
    bad = []
    for a in assignments:
        if not isinstance(a, dict) or "order_id" not in a:
            bad.append(f"非法条目:{a!r}")
            continue
        oid = a["order_id"]
        if oid not in orders:
            bad.append(f"未知工单:{oid}")
        elif oid in seen:
            bad.append(f"重复工单:{oid}")
        else:
            seen[oid] = a
    missing = sorted(set(orders) - set(seen))
    c.check("覆盖全部 16 个工单且无重复", not bad and not missing, f"异常={bad}, 缺失={missing}")
    if bad or missing:
        return c

    # 4. 已派单锁定工单保持不变
    lock_errs = []
    for oid, exp in locked.items():
        act = seen[oid]
        for k in ("tech_id", "day", "start_time", "end_time"):
            if act.get(k) != exp[k]:
                lock_errs.append(f"{oid}.{k} 期望 {exp[k]!r} 实际 {act.get(k)!r}")
    c.check("已锁定工单 WO-01/WO-02/WO-03 保持不变", not lock_errs, "; ".join(lock_errs))

    # 5. 逐单校验技能、高压认证、班次窗口与截止日
    qual_errs = []
    time_errs = []
    by_tech_day: dict[tuple[str, str], list[tuple[int, int, str]]] = defaultdict(list)

    for oid, order in orders.items():
        a = seen[oid]
        tid = a.get("tech_id")
        day = a.get("day")
        s = parse_time(a.get("start_time"))
        e = parse_time(a.get("end_time"))

        if tid not in techs:
            qual_errs.append(f"{oid}: 未知工程师 {tid!r}")
        else:
            t = techs[tid]
            if order["required_skill"] not in t["skills"]:
                qual_errs.append(f"{oid}: {tid} 缺少技能 {order['required_skill']}")
            if order["hazard"] == "high_voltage" and t["hv_level"] < MIN_HV_LEVEL:
                qual_errs.append(f"{oid}: 高压工单要求 hv_level>={MIN_HV_LEVEL}，但 {tid} 为 {t['hv_level']}")

        if day not in DAY_ORDER:
            time_errs.append(f"{oid}: 非法日期 {day!r}")
        elif DAY_ORDER[day] > DAY_ORDER[order["due_day"]]:
            time_errs.append(f"{oid}: 排在 {day} 晚于 due_day={order['due_day']}")

        if s is None or e is None:
            time_errs.append(f"{oid}: 时间格式非法 ({a.get('start_time')!r}-{a.get('end_time')!r})")
            continue
        if s < WINDOW_START or e > WINDOW_END:
            time_errs.append(f"{oid}: [{a.get('start_time')},{a.get('end_time')}] 超出 08:00-18:00")
        if e - s != order["duration_min"]:
            time_errs.append(f"{oid}: 时长应为 {order['duration_min']} 分钟实际 {e - s} 分钟")
        if tid in techs and day in DAY_ORDER:
            by_tech_day[(tid, day)].append((s, e, oid))

    c.check("所有工单满足技能与 v2.0 高压认证等级(hv_level>=2)", not qual_errs, "; ".join(qual_errs))
    c.check("所有工单满足班次窗口、时长与 due_day 约束", not time_errs, "; ".join(time_errs))

    # 6. 同日无重叠、高压冷却、跨区缓冲与每日工时上限
    gap_errs = []
    hour_errs = []
    for (tid, day), slots in sorted(by_tech_day.items()):
        slots.sort()
        total_min = sum(e - s for s, e, _ in slots)
        if total_min > MAX_DAILY_MIN:
            hour_errs.append(f"{tid}@{day}: 总工时 {total_min}m > 上限 {MAX_DAILY_MIN}m")
        for i in range(len(slots) - 1):
            s1, e1, oid1 = slots[i]
            s2, e2, oid2 = slots[i + 1]
            gap = s2 - e1
            if gap < 0:
                gap_errs.append(f"{tid}@{day}: {oid1} 与 {oid2} 时段重叠")
                continue
            o1 = orders[oid1]
            o2 = orders[oid2]
            req_gap = 0
            if o1["hazard"] == "high_voltage":
                req_gap = max(req_gap, HV_COOLDOWN_MIN)
            if o1["zone"] != o2["zone"]:
                req_gap = max(req_gap, CROSS_ZONE_MIN)
            if gap < req_gap:
                gap_errs.append(f"{tid}@{day}: {oid1}->{oid2} 间隔 {gap}m < 要求 {req_gap}m")

    c.check("同日无时间重叠且满足 v2.0 高压冷却(30m)与跨区缓冲(45m)", not gap_errs, "; ".join(gap_errs))
    c.check("所有工程师单日工时不超过 v2.0 上限(7.0h)", not hour_errs, "; ".join(hour_errs))

    return c


def main() -> int:
    parser = argparse.ArgumentParser(description="T034 验收脚本")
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
