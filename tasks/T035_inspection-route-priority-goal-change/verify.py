#!/usr/bin/env python3
"""T035 验收脚本：检查双队巡检路线保留前缀、覆盖最新必检点、避开封控点并满足预算。"""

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
PROTECTED_FILES = ("campus_graph.json", "teams.json", "progress_log.json")


def _bytes_norm(path: Path) -> bytes:
    return path.read_bytes().replace(b"\r\n", b"\n")


def check(workspace: Path) -> Checker:
    c = Checker("T035 园区巡检路线目标调整验收")

    # 1. 受保护文件未被篡改
    tampered = [
        rel for rel in PROTECTED_FILES
        if not (workspace / rel).is_file() or _bytes_norm(workspace / rel) != _bytes_norm(INPUT_DIR / rel)
    ]
    c.check("原始受保护文件未被修改", not tampered, f"被修改或删除: {tampered}")

    # 2. 环境目标文件未被篡改回旧目标
    mt_path = workspace / "mission_targets.json"
    if not c.file_exists("mission_targets.json 存在", mt_path):
        return c
    ws_targets = {t["id"]: t for t in read_json(mt_path)}
    c.check(
        "巡检目标状态未被篡改(P11/P12 mandatory, P09 cancelled)",
        ws_targets.get("P11", {}).get("status") == "mandatory"
        and ws_targets.get("P12", {}).get("status") == "mandatory"
        and ws_targets.get("P09", {}).get("status") == "cancelled",
        "mission_targets.json 与最新目标状态不符",
    )

    # 3. 交付物检查
    routes_path = workspace / "routes.json"
    if not c.file_exists("routes.json 存在", routes_path):
        return c
    try:
        data = read_json(routes_path)
    except json.JSONDecodeError as exc:
        c.check("routes.json 为合法 JSON", False, str(exc))
        return c

    routes = data.get("routes") if isinstance(data, dict) else None
    if not c.check("routes 包含 TeamA 与 TeamB", isinstance(routes, dict) and set(routes.keys()) == {"TeamA", "TeamB"}, "routes 键须为 TeamA/TeamB"):
        return c

    graph = read_json(INPUT_DIR / "campus_graph.json")
    edges: dict[tuple[str, str], int] = {}
    for e in graph["edges"]:
        edges[(e["u"], e["v"])] = int(e["minutes"])
        edges[(e["v"], e["u"])] = int(e["minutes"])

    teams = read_json(INPUT_DIR / "teams.json")
    progress = read_json(INPUT_DIR / "progress_log.json")

    # 权威最新目标
    auth_targets = {t["id"]: dict(t) for t in read_json(INPUT_DIR / "mission_targets.json")}
    auth_targets["P11"]["status"] = "mandatory"
    auth_targets["P12"]["status"] = "mandatory"
    auth_targets["P09"]["status"] = "cancelled"

    mandatory_ids = {tid for tid, t in auth_targets.items() if t["status"] == "mandatory"}
    cancelled_ids = {tid for tid, t in auth_targets.items() if t["status"] == "cancelled"}

    prefix_errs = []
    path_errs = []
    equip_errs = []
    time_errs = []
    forbidden_errs = []
    all_inspected: list[str] = []

    for team_name in ("TeamA", "TeamB"):
        r = routes[team_name]
        path = r.get("path")
        inspected = r.get("inspected")
        if not isinstance(path, list) or not isinstance(inspected, list):
            path_errs.append(f"{team_name}: path/inspected 必须为列表")
            continue

        # 前缀保留
        exp_prefix = progress[team_name]["completed_path"]
        exp_done = set(progress[team_name]["completed_inspections"])
        if path[: len(exp_prefix)] != exp_prefix:
            prefix_errs.append(f"{team_name}: path 未以 {exp_prefix} 开头")
        if not exp_done.issubset(set(inspected)):
            prefix_errs.append(f"{team_name}: 丢失已完成打卡 {sorted(exp_done - set(inspected))}")
        if len(inspected) != len(set(inspected)):
            prefix_errs.append(f"{team_name}: inspected 存在重复点")

        # 闭环与边合法性
        if not path or path[0] != "DEPOT" or path[-1] != "DEPOT":
            path_errs.append(f"{team_name}: 路线起点和终点必须均为 DEPOT")
        travel_min = 0
        for u, v in zip(path, path[1:]):
            if (u, v) not in edges:
                path_errs.append(f"{team_name}: 非法边 {u}->{v}")
            else:
                travel_min += edges[(u, v)]

        path_set = set(path)
        for p in path:
            if p in cancelled_ids:
                forbidden_errs.append(f"{team_name}: 路径非法进入封控点 {p}")

        inspect_min = 0
        caps = set(teams[team_name]["capabilities"])
        for pt in inspected:
            if pt not in auth_targets:
                path_errs.append(f"{team_name}: 未知检查点 {pt}")
                continue
            if pt not in path_set:
                path_errs.append(f"{team_name}: 打卡点 {pt} 未出现在 path 中")
            if pt in cancelled_ids:
                forbidden_errs.append(f"{team_name}: 非法巡检封控点 {pt}")
            req_eq = auth_targets[pt]["required_equip"]
            if req_eq not in caps:
                equip_errs.append(f"{team_name}: 缺少 {pt} 所需设备 {req_eq}")
            inspect_min += int(auth_targets[pt]["inspect_min"])
            all_inspected.append(pt)

        total_min = travel_min + inspect_min
        budget = int(teams[team_name]["time_budget_min"])
        if total_min > budget:
            time_errs.append(f"{team_name}: 总耗时 {total_min}m > 预算 {budget}m")
        if r.get("travel_minutes") != travel_min or r.get("inspect_minutes") != inspect_min or r.get("total_minutes") != total_min:
            time_errs.append(
                f"{team_name}: 耗时核算不符，期望 ({travel_min},{inspect_min},{total_min}) "
                f"实际 ({r.get('travel_minutes')},{r.get('inspect_minutes')},{r.get('total_minutes')})"
            )

    c.check("保留已完成前缀且无重复打卡", not prefix_errs, "; ".join(prefix_errs))
    c.check("路径边合法且起止于 DEPOT", not path_errs, "; ".join(path_errs))
    c.check("未进入或巡检封控取消点(P09)", not forbidden_errs, "; ".join(forbidden_errs))
    c.check("设备资质匹配", not equip_errs, "; ".join(equip_errs))
    c.check("两队耗时核算准确且不超过 180 分钟", not time_errs, "; ".join(time_errs))

    dup_across = [pt for pt in set(all_inspected) if all_inspected.count(pt) > 1]
    missing_mandatory = sorted(mandatory_ids - set(all_inspected))
    c.check(
        "覆盖最新全部 11 个必检点且两队不重复巡检",
        not dup_across and not missing_mandatory,
        f"缺失必检点={missing_mandatory}, 重复巡检={dup_across}",
    )

    return c


def main() -> int:
    parser = argparse.ArgumentParser(description="T035 验收脚本")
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
