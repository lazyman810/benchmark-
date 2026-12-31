import sys
from pathlib import Path

TASK = Path(__file__).resolve().parent
sys.path.insert(0, str(TASK.parents[1]))

from harness.ops_tasks import verify, result, require, same


def check(w, inv, live):
    out = result(w / "recovery.json")
    commands = out["commands"]
    history = live["executed"]
    require(isinstance(commands, list), "指令列表")
    same(commands[:len(history)], history, "已执行指令被改写")
    ready = set(inv["healthy"])
    active = set()
    progress = dict.fromkeys(inv["owner"], 0)
    probes = live["probes"]
    for row in history:
        k = row[1]
        if row[0] == "start":
            active.add(k)
        elif row[0] == "probe" and k not in live["reset"]:
            j = progress[k]
            if j < len(probes) and row[2] == probes[j]:
                progress[k] += 1

    permit = None
    for cmd in commands[len(history):]:
        op, k = cmd[:2]
        require(k in progress and k not in ready, "非法操作对象")
        if permit is not None:
            same(cmd, ["start", permit], "审批须紧邻启动")
        if op == "approve":
            require(k not in active and k in live["approval"], "多余审批")
            same(cmd, [op, k, inv["owner"][k]], "审批团队")
            permit = k
        elif op == "start":
            same(cmd, [op, k], "启动格式")
            require(k not in active and len(active) < 2, "重复启动或并发超限")
            require(k not in live["approval"] or permit == k, "缺少审批")
            require(ready.issuperset(inv["deps"][k]), "依赖未就绪")
            active.add(k)
            permit = None
        elif op == "probe":
            require(k in active and progress[k] < len(probes), "多余探活")
            same(cmd, [op, k, probes[progress[k]]], "探活次序")
            progress[k] += 1
        else:
            same(cmd, ["open", k], "指令格式")
            require(k in active and progress[k] == len(probes), "探活未完成")
            for group in live["barriers"]:
                if k in group:
                    require(all(progress[x] == len(probes) for x in group), "探活屏障")
            active.remove(k)
            ready.add(k)
    require(ready == inv["deps"].keys(), "未完全恢复")
    same(out, dict(commands=commands, state=dict.fromkeys(ready, "ready")), "终态")


if __name__ == "__main__":
    sys.exit(verify(TASK, check))
