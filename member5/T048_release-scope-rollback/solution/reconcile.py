"""Shortest schedule by breadth-first search with dominance per boundary state."""
import json
from itertools import combinations


def plan(fleet):
    names = sorted(fleet)
    nodes = [fleet[n] for n in names]
    count = len(nodes)
    goal = (1 << count) - 1
    needs = [sum(1 << names.index(n) for n in a["after"]) for a in nodes]
    # Within one layer, identical completed jobs and cooldowns have identical futures.
    states = {(0, frozenset()): (0, (0,) * count)}
    for wave in range(1, count + 1):
        following = {}
        for (done, cooling), (cost, times) in states.items():
            available = [j for j, node in enumerate(nodes)
                         if not done & (1 << j) and not needs[j] & ~done
                         and node["zone"] not in cooling
                         and not (wave == 2 and node["zone"] == "west")]
            for size in range(1, min(3, len(available)) + 1):
                for batch in combinations(available, size):
                    jobs = [nodes[j] for j in batch]
                    if any(len({n[field] for n in jobs}) < size for field in ("zone", "service")):
                        continue
                    if sum(n["load"] for n in jobs) > 4:
                        continue
                    mask = done | sum(1 << j for j in batch)
                    chill = frozenset(n["zone"] for n in jobs if n["service"] == "ledger")
                    new_cost = cost + wave * sum(n["exposure"] for n in jobs)
                    key = mask, chill
                    vector = tuple(wave if j in batch else times[j] for j in range(count))
                    if key not in following or (new_cost, vector) < following[key]:
                        following[key] = new_cost, vector
        states = following
        complete = [v for (mask, _), v in states.items() if mask == goal]
        if complete:
            cost, times = min(complete)
            return {"release":"atlas-1.8.1", "exposure":cost,
                    "waves":[[name for name, t in zip(names, times) if t == w] for w in range(1, wave+1)]}
    raise ValueError("infeasible fleet")


def generate(ws):
    data = plan(json.loads((ws/"release/fleet.json").read_bytes()))
    (ws/"release/rollout.json").write_text(json.dumps(data, indent=2), encoding="utf8")
