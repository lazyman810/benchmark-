import sys
from pathlib import Path

TASK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TASK.parents[1]))

from harness.ops_tasks import workspace, save, read_json


def apply(w, inv, live):
    from graphlib import TopologicalSorter
    nodes = inv["nodes"]
    order = list(TopologicalSorter({k: inv["after"].get(k, []) for k in nodes}).static_order())
    slots = inv["slots"]
    scenarios = [None] + live["delay"]
    capacity = sum(row[1] for row in nodes.values())
    online = {s: [capacity]*slots for s in scenarios}
    racks = {s: [set() for _ in range(slots)] for s in scenarios}
    plan = {}
    best = None

    def search(index):
        nonlocal best
        if index == len(order):
            peak = weighted = 0
            for s in scenarios:
                late = {k: max(0, plan[k]+nodes[k][0]+(s == k)-inv["due"][k]) for k in order}
                peak = max(peak, max(late.values()))
                weighted = max(weighted, sum(late[k]*inv["weight"][k] for k in order))
            if best is None or (peak, weighted) < best[0]:
                floor = list(map(min, zip(*online.values())))
                best = (peak, weighted), dict(start=plan.copy(), online=online[None].copy(), floor=floor)
            return
        k = order[index]
        duration, load, rack = nodes[k]
        earliest = max((plan[p]+nodes[p][0]+(p in live["delay"])
                        for p in inv["after"].get(k, [])), default=0)
        longest = duration + (k in live["delay"])
        for t in range(earliest, slots-longest+1):
            if live["locked"].get(k, t) != t:
                continue
            if any(j in live["blocked"].get(k, []) for j in range(t, t+longest)):
                continue
            affected = []
            for s in scenarios:
                end = t + duration + (s == k)
                for j in range(t, min(slots, end+1)):
                    affected.append((s, j, load if j < end else inv["warmup"][k], j < end))
            if any(online[s][j]-loss < live["min_online"][j] or
                   (down and (rack in racks[s][j] or len(racks[s][j]) >= inv["max_parallel"]))
                   for s, j, loss, down in affected):
                continue
            plan[k] = t
            for s, j, loss, down in affected:
                online[s][j] -= loss
                if down:
                    racks[s][j].add(rack)
            search(index+1)
            for s, j, loss, down in affected:
                online[s][j] += loss
                if down:
                    racks[s][j].remove(rack)

    search(0)
    if best is None:
        raise ValueError("no robust schedule")
    save(w / "schedule.json", best[1])


if __name__ == "__main__":
    root = workspace()
    apply(root, read_json(root / "inventory.json"), read_json(root / "live.json"))
