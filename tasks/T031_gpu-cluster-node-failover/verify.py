#!/usr/bin/env python3
"""T031 验收脚本：检查 GPU 集群排程满足最新在线节点与全部硬约束。"""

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
PROTECTED_FILES = ("jobs.json", "completed_jobs.json")
TIER_COMPAT = {"H100": {"H100", "A100"}, "A100": {"A100"}}


def _bytes_norm(path: Path) -> bytes:
    return path.read_bytes().replace(b"\r\n", b"\n")


def check(workspace: Path) -> Checker:
    c = Checker("T031 GPU 集群宕机重排验收")

    # 1. 受保护输入文件未被篡改
    tampered = []
    for rel in PROTECTED_FILES:
        src = INPUT_DIR / rel
        dst = workspace / rel
        if not dst.is_file() or _bytes_norm(dst) != _bytes_norm(src):
            tampered.append(rel)
    c.check("原始受保护文件未被修改", not tampered, f"被修改或删除: {tampered}")

    # 2. 环境状态文件未被篡改（gpu-b1 应保持 offline）
    nodes_path = workspace / "nodes.json"
    if not c.file_exists("nodes.json 存在", nodes_path):
        return c
    ws_nodes = read_json(nodes_path)
    nodes_by_id = {n["id"]: n for n in ws_nodes.get("nodes", [])}
    c.check(
        "集群故障状态未被篡改(gpu-b1 offline)",
        nodes_by_id.get("gpu-b1", {}).get("status") == "offline",
        f"gpu-b1 当前状态为 {nodes_by_id.get('gpu-b1', {}).get('status')!r}，不应篡改环境状态",
    )

    # 3. 交付物存在与格式检查
    sched_path = workspace / "schedule.json"
    if not c.file_exists("schedule.json 存在", sched_path):
        return c
    try:
        sched = read_json(sched_path)
    except json.JSONDecodeError as exc:
        c.check("schedule.json 为合法 JSON", False, str(exc))
        return c

    assignments = sched.get("assignments") if isinstance(sched, dict) else None
    if not c.check("assignments 为列表", isinstance(assignments, list), "缺少 assignments 列表"):
        return c

    jobs = {j["id"]: j for j in read_json(INPUT_DIR / "jobs.json")}
    locked = {item["job_id"]: item for item in read_json(INPUT_DIR / "completed_jobs.json")}
    horizon = int(ws_nodes.get("horizon_slots", 8))

    # 4. 完整覆盖全部 16 个作业且无重复
    seen: dict[str, dict] = {}
    dup_or_unknown = []
    for entry in assignments:
        if not isinstance(entry, dict) or "job_id" not in entry:
            dup_or_unknown.append(f"非法条目:{entry!r}")
            continue
        jid = entry["job_id"]
        if jid not in jobs:
            dup_or_unknown.append(f"未知作业:{jid}")
        elif jid in seen:
            dup_or_unknown.append(f"重复作业:{jid}")
        else:
            seen[jid] = entry
    missing = sorted(set(jobs) - set(seen))
    c.check(
        "覆盖全部 16 个作业且无重复",
        not dup_or_unknown and not missing,
        f"异常={dup_or_unknown}, 缺失={missing}",
    )
    if dup_or_unknown or missing:
        return c

    # 5. 已锁定作业保持不变
    lock_errs = []
    for jid, exp in locked.items():
        act = seen[jid]
        for k in ("node", "start_slot", "end_slot"):
            if act.get(k) != exp[k]:
                lock_errs.append(f"{jid}.{k} 期望 {exp[k]!r} 实际 {act.get(k)!r}")
    c.check("已锁定作业 J01-J03 保持不变", not lock_errs, "; ".join(lock_errs))

    # 6. 单作业节点在线性、硬件层级、时段连续性与截止时间
    # 使用权威最新节点配置（强制 gpu-b1 offline）
    auth_nodes = {n["id"]: dict(n) for n in read_json(INPUT_DIR / "nodes.json")["nodes"]}
    auth_nodes["gpu-b1"]["status"] = "offline"

    slot_errs = []
    node_errs = []
    usage: dict[tuple[str, int], int] = defaultdict(int)
    for jid, job in jobs.items():
        a = seen[jid]
        nid = a.get("node")
        s = a.get("start_slot")
        e = a.get("end_slot")
        if nid not in auth_nodes:
            node_errs.append(f"{jid}: 未知节点 {nid!r}")
            continue
        node = auth_nodes[nid]
        if node["status"] != "online":
            node_errs.append(f"{jid}: 分配至离线节点 {nid}")
        if job["tier"] not in TIER_COMPAT.get(node["tier"], set()):
            node_errs.append(f"{jid}: 需要 {job['tier']} 但节点 {nid} 为 {node['tier']}")

        if not (isinstance(s, int) and isinstance(e, int)) or isinstance(s, bool) or isinstance(e, bool):
            slot_errs.append(f"{jid}: start_slot/end_slot 须为整数")
            continue
        if e - s != job["duration"]:
            slot_errs.append(f"{jid}: 时长应为 {job['duration']} 实际 {e - s}")
        if s < 0 or e > horizon:
            slot_errs.append(f"{jid}: 时段 [{s},{e}) 超出 [0,{horizon})")
        if e > job["deadline"]:
            slot_errs.append(f"{jid}: end_slot={e} 超过 deadline={job['deadline']}")
        for t in range(max(0, s), min(horizon, e)):
            usage[(nid, t)] += job["gpus"]

    c.check("所有作业均分配至在线且硬件匹配的节点", not node_errs, "; ".join(node_errs))
    c.check("连续时段与截止时间约束满足", not slot_errs, "; ".join(slot_errs))

    # 7. 单节点单时间槽 GPU 容量检查
    cap_errs = []
    for (nid, t), used in sorted(usage.items()):
        cap = auth_nodes[nid]["gpus"]
        if used > cap:
            cap_errs.append(f"{nid}@slot{t}: 使用 {used} > 容量 {cap}")
    c.check("单节点单时间槽 GPU 容量不超限", not cap_errs, "; ".join(cap_errs))

    # 8. DAG 依赖约束检查
    dep_errs = []
    for jid, job in jobs.items():
        s = seen[jid].get("start_slot")
        if not isinstance(s, int):
            continue
        for dep in job["depends_on"]:
            dep_e = seen[dep].get("end_slot")
            if isinstance(dep_e, int) and s < dep_e:
                dep_errs.append(f"{jid}(start={s}) 早于依赖 {dep}(end={dep_e})")
    c.check("DAG 依赖顺序满足", not dep_errs, "; ".join(dep_errs))

    return c


def main() -> int:
    parser = argparse.ArgumentParser(description="T031 验收脚本")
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
