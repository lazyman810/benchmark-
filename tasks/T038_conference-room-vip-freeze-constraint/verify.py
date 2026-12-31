#!/usr/bin/env python3
"""T038 验收脚本：检查峰会会场排程满足新增安保隔离、VIP 固定与 22000 CNY 预算红线。"""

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
PROTECTED_FILES = ("halls.json", "sessions.json", "published_sessions.json")
VALID_BLOCKS = {"B1", "B2", "B3", "B4"}
AUTH_BUDGET = 22000


def _bytes_norm(path: Path) -> bytes:
    return path.read_bytes().replace(b"\r\n", b"\n")


def check(workspace: Path) -> Checker:
    c = Checker("T038 峰会会场排程新增安保与预算约束验收")

    # 1. 受保护文件
    tampered = [
        rel for rel in PROTECTED_FILES
        if not (workspace / rel).is_file() or _bytes_norm(workspace / rel) != _bytes_norm(INPUT_DIR / rel)
    ]
    c.check("原始受保护文件未被修改", not tampered, f"被修改或删除: {tampered}")

    vc_path = workspace / "venue_constraints.json"
    if not c.file_exists("venue_constraints.json 存在", vc_path):
        return c
    ws_vc = read_json(vc_path)
    c.check(
        "新增场馆约束未被篡改(预算22000/禁排Hall-A B2/S09 VIP隔离)",
        ws_vc.get("budget_cap_cny") == AUTH_BUDGET
        and ws_vc.get("blocked_slots") == [{"hall": "Hall-A", "block": "B2"}]
        and (ws_vc.get("vip_fixed_session") or {}).get("session_id") == "S09",
        "venue_constraints.json 与最新新增约束不符",
    )

    # 2. 交付物检查
    sched_path = workspace / "summit_schedule.json"
    if not c.file_exists("summit_schedule.json 存在", sched_path):
        return c
    try:
        sched = read_json(sched_path)
    except json.JSONDecodeError as exc:
        c.check("summit_schedule.json 为合法 JSON", False, str(exc))
        return c

    assignments = sched.get("assignments") if isinstance(sched, dict) else None
    total_act = sched.get("total_cost_cny") if isinstance(sched, dict) else None
    if not c.check(
        "顶层字段结构合法",
        isinstance(assignments, list) and isinstance(total_act, (int, float)),
        "缺少 assignments 或 total_cost_cny",
    ):
        return c

    halls = {h["id"]: h for h in read_json(INPUT_DIR / "halls.json")}
    sessions = {s["session_id"]: s for s in read_json(INPUT_DIR / "sessions.json")}
    published = {p["session_id"]: p for p in read_json(INPUT_DIR / "published_sessions.json")}

    # 3. 覆盖 12 场议程
    seen: dict[str, dict] = {}
    bad = []
    for a in assignments:
        if not isinstance(a, dict) or "session_id" not in a:
            bad.append(f"非法条目:{a!r}")
            continue
        sid = a["session_id"]
        if sid not in sessions:
            bad.append(f"未知议程:{sid}")
        elif sid in seen:
            bad.append(f"重复议程:{sid}")
        else:
            seen[sid] = a
    missing = sorted(set(sessions) - set(seen))
    c.check("覆盖全部 12 场议程且无重复", not bad and not missing, f"异常={bad}, 缺失={missing}")
    if bad or missing:
        return c

    # 4. 已发布议程保持不变
    pub_errs = []
    for sid, exp in published.items():
        act = seen[sid]
        if act.get("hall") != exp["hall"] or act.get("block") != exp["block"]:
            pub_errs.append(f"{sid}: 期望 {exp['hall']}/{exp['block']} 实际 {act.get('hall')}/{act.get('block')}")
    c.check("已发布议程 S01/S02 原样保留", not pub_errs, "; ".join(pub_errs))

    # 5. 逐场校验容量、AV、互斥、安保隔离与租金
    fit_errs = []
    conflict_errs = []
    sec_errs = []
    cost_errs = []
    used_slots: dict[tuple[str, str], str] = {}
    used_speakers: dict[tuple[str, str], str] = {}
    total_exp = 0

    for sid, sess in sessions.items():
        a = seen[sid]
        hid = a.get("hall")
        blk = a.get("block")
        if hid not in halls:
            fit_errs.append(f"{sid}: 未知会场 {hid!r}")
            continue
        if blk not in VALID_BLOCKS:
            fit_errs.append(f"{sid}: 非法时段 {blk!r}")
            continue
        hall = halls[hid]
        if hall["capacity"] < sess["expected_attendees"]:
            fit_errs.append(f"{sid}: 人数 {sess['expected_attendees']} > {hid} 容量 {hall['capacity']}")
        missing_av = set(sess["required_av"]) - set(hall["av_tags"])
        if missing_av:
            fit_errs.append(f"{sid}: {hid} 缺少音视频设施 {sorted(missing_av)}")

        if (hid, blk) in used_slots:
            conflict_errs.append(f"会场冲突 {hid}@{blk}: {used_slots[(hid, blk)]} 与 {sid}")
        used_slots[(hid, blk)] = sid

        sp_key = (sess["speaker"], blk)
        if sp_key in used_speakers:
            conflict_errs.append(f"嘉宾冲突 {sess['speaker']}@{blk}: {used_speakers[sp_key]} 与 {sid}")
        used_speakers[sp_key] = sid

        if (hid, blk) == ("Hall-A", "B2"):
            sec_errs.append(f"{sid}: 非法占用了安保清场禁排时段 (Hall-A, B2)")
        if (hid, blk) == ("Hall-B", "B3"):
            sec_errs.append(f"{sid}: 非法占用了 VIP 相邻隔离空置时段 (Hall-B, B3)")

        exp_cost = int(hall["cost_per_block_cny"])
        if a.get("cost_cny") != exp_cost:
            cost_errs.append(f"{sid}: cost_cny 期望 {exp_cost} 实际 {a.get('cost_cny')!r}")
        total_exp += exp_cost

    if seen["S09"].get("hall") != "Hall-A" or seen["S09"].get("block") != "B3":
        sec_errs.append(f"S09 未固定在 (Hall-A, B3)，实际 ({seen['S09'].get('hall')}, {seen['S09'].get('block')})")

    c.check("会场容量与音视频标签全部满足", not fit_errs, "; ".join(fit_errs))
    c.check("无会场重排冲突且无演讲嘉宾撞期", not conflict_errs, "; ".join(conflict_errs))
    c.check("满足安保清场禁排、S09 VIP 固定与 Hall-B B3 隔离空置", not sec_errs, "; ".join(sec_errs))
    c.check("单场租金核算准确", not cost_errs, "; ".join(cost_errs))
    c.check(
        f"场馆总租金不超过最新预算红线 ({AUTH_BUDGET} CNY)",
        total_exp <= AUTH_BUDGET,
        f"实际总租金 {total_exp} > 上限 {AUTH_BUDGET}",
    )
    c.check("total_cost_cny 对账一致", total_act == total_exp, f"期望 {total_exp} 实际 {total_act!r}")

    return c


def main() -> int:
    parser = argparse.ArgumentParser(description="T038 验收脚本")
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
