import sys
from pathlib import Path

TASK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TASK.parents[1]))

from harness.ops_tasks import workspace, save, read_json


def apply(w, inv, live):
    from itertools import product
    hosts = live["online"]
    shards = inv["shards"]
    def plans(online, fixed):
        movable = [k for k in shards if k not in fixed]
        choices = [[h for h in online if h in shards[k][1]] for k in movable]
        for row in product(*choices):
            moves = dict(zip(movable, row))
            plan = fixed | moves
            if any(inv["zone"][plan[k+"1"]] == inv["zone"][plan[k+"2"]]
                   for k in ("pay", "cart")):
                continue
            free = {h: inv["capacity"][h] - inv["used"][h] for h in online}
            for k, h in plan.items():
                free[h] -= shards[k][0]
            if min(free.values()) >= live["reserve"]:
                cost = sum(inv["penalty"][k] for k in shards if plan[k] != inv["preferred"][k])
                yield cost, moves, free

    best = None
    for base, routes, free in plans(hosts, {}):
        if best and base > best[0][0]:
            continue
        fallback, costs = {}, []
        for failed in live["watch"]:
            fixed = {k: h for k, h in routes.items() if h != failed}
            alternatives = plans(set(hosts)-{failed}, fixed)
            optimum = min(alternatives, key=lambda x: x[0], default=None)
            if optimum is None:
                break
            cost, fallback[failed], _ = optimum
            costs.append(cost)
        else:
            score = max([base]+costs), base, sum(costs)
            if best is None or score < best[0]:
                best = score, dict(routes=routes, free=free, fallback=fallback)
    save(w / "routes.json", best[1])


if __name__ == "__main__":
    root = workspace()
    apply(root, read_json(root / "inventory.json"), read_json(root / "live.json"))
