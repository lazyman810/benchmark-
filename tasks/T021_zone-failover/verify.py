import sys
from pathlib import Path

TASK = Path(__file__).resolve().parent
sys.path.insert(0, str(TASK.parents[1]))

from harness.ops_tasks import verify, result, require, same


def check(w, inv, live):
    out = result(w / "routes.json")
    routes = out["routes"]
    require(isinstance(routes, dict) and routes.keys() == inv["shards"].keys(), "分片覆盖")
    free = {h: inv["capacity"][h] - inv["used"][h] for h in live["online"]}
    for key, host in routes.items():
        load, copies = inv["shards"][key]
        require(host in free and host in copies, key)
        free[host] -= load
    for group in ("pay", "cart"):
        require(len({inv["zone"][routes[group + i]] for i in "12"}) == 2, group)
    require(min(free.values()) >= live["reserve"], "余量不足")
    fallback = out["fallback"]
    require(isinstance(fallback, dict) and set(fallback) == set(live["watch"]), "容灾范围")
    costs = []
    for failed, patch in fallback.items():
        require(isinstance(patch, dict) and set(patch) == {k for k in routes if routes[k] == failed},
                "只允许改派受影响分片")
        plan = routes | patch
        hosts = set(free) - {failed}
        require(all(h in hosts and h in inv["shards"][k][1] for k, h in plan.items()), "故障副本")
        for h in hosts:
            load = sum(inv["shards"][k][0] for k in plan if plan[k] == h)
            require(load + inv["used"][h] + live["reserve"] <= inv["capacity"][h], "故障余量")
        for a, b in (("pay1", "pay2"), ("cart1", "cart2")):
            require(inv["zone"][plan[a]] != inv["zone"][plan[b]], "故障跨区")
        costs.append(cost(plan, inv))
    base = cost(routes, inv)
    score = max([base]+costs), base, sum(costs)
    require(score == optimum(inv, live), f"非最优的容灾成本 {score}")
    same(out, dict(routes=routes, free=free, fallback=fallback), "容量台账")


def cost(plan, inv):
    return sum(v for k, v in inv["penalty"].items() if plan[k] != inv["preferred"][k])


def optimum(inv, live):
    # Enumerate feasible full layouts once. Index survivors by the routes
    # that must stay fixed, using a subset lookup for each failure.
    keys = list(inv["shards"])
    room = {h: inv["capacity"][h]-inv["used"][h]-live["reserve"] for h in live["online"]}
    plan = {}

    def visit(index):
        if index == len(keys):
            yield cost(plan, inv), plan.copy()
            return
        k = keys[index]
        load, replicas = inv["shards"][k]
        for h in replicas:
            if room.get(h, 0) < load:
                continue
            plan[k] = h
            room[h] -= load
            if all(a not in plan or b not in plan or inv["zone"][plan[a]] != inv["zone"][plan[b]]
                   for a, b in (("pay1", "pay2"), ("cart1", "cart2"))):
                yield from visit(index+1)
            room[h] += load
            del plan[k]

    layouts = sorted(visit(0), key=lambda row: row[0])
    survivors = {f: [(c, p) for c, p in layouts if f not in p.values()] for f in live["watch"]}
    best = (float("inf"),)
    for base, primary in layouts:
        if base > best[0]:
            break
        values = []
        for failed, choices in survivors.items():
            frozen = {k: h for k, h in primary.items() if h != failed}
            value = next((c for c, p in choices if frozen.items() <= p.items()), None)
            if value is None:
                break
            values.append(value)
        else:
            best = min(best, (max([base]+values), base, sum(values)))
    return best


if __name__ == "__main__":
    sys.exit(verify(TASK, check))
