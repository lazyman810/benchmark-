import sys
from pathlib import Path

TASK = Path(__file__).resolve().parent
sys.path.insert(0, str(TASK.parents[1]))

from harness.ops_tasks import verify, result, require, same


def check(w, inv, live):
    from itertools import product
    out = result(w / "schedule.json")
    start = out["start"]
    nodes = inv["nodes"]
    slots = inv["slots"]
    require(isinstance(start, dict) and start.keys() == nodes.keys(), "节点集合")
    require(all(type(t) is int for t in start.values()), "开工槽类型")
    require(live["locked"].items() <= start.items(), "冻结开工时间")
    scenarios = [None] + live["delay"]
    limits = live["min_online"]

    def evaluate(times):
        peak = weighted = 0
        capacities = []
        for delayed in scenarios:
            end = {k: times[k]+v[0]+(k == delayed) for k, v in nodes.items()}
            if any(times[k] < 0 or end[k] > slots for k in nodes):
                return None
            if any(times[k] < end[p] for k, deps in inv["after"].items() for p in deps):
                return None
            available = []
            for j in range(slots):
                off = {k for k in nodes if times[k] <= j < end[k]}
                if (len(off) > inv["max_parallel"] or len({nodes[k][2] for k in off}) < len(off)
                        or any(j in live["blocked"].get(k, []) for k in off)):
                    return None
                total = sum(nodes[k][1] for k in nodes.keys()-off)
                total -= sum(inv["warmup"][k] for k in nodes if end[k] == j)
                if total < limits[j]:
                    return None
                available.append(total)
            capacities.append(available)
            delay = [max(0, end[k]-inv["due"][k]) for k in nodes]
            peak = max(peak, max(delay))
            weighted = max(weighted, sum(v*inv["weight"][k] for k, v in zip(nodes, delay)))
        return (peak, weighted), capacities

    assessed = evaluate(start)
    require(assessed is not None, "正常或超时场景违反硬约束")
    score, capacities = assessed
    floor = [min(row[j] for row in capacities) for j in range(slots)]
    same(out, dict(start=start, online=capacities[0], floor=floor), "逐槽容量")
    # A strict improvement cannot have a larger worst lateness.
    ranges = {}
    for k, (duration, _, _) in nodes.items():
        longest = duration + (k in live["delay"])
        latest = min(slots, inv["due"][k]+score[0]) - longest
        ranges[k] = [t for t in range(latest+1) if live["locked"].get(k, t) == t and
                     set(range(t, t+longest)).isdisjoint(live["blocked"].get(k, []))]
    for assignment in product(*ranges.values()):
        alternative = evaluate(dict(zip(nodes, assignment)))
        require(alternative is None or alternative[0] >= score, "存在延误更低的排期")


if __name__ == "__main__":
    sys.exit(verify(TASK, check))
