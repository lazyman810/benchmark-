import sys
from pathlib import Path

TASK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TASK.parents[1]))

from harness.ops_tasks import workspace, save, read_json


def apply(w, inv, live):
    from itertools import product
    from graphlib import TopologicalSorter
    versions = inv["versions"]
    old = inv["current"]
    options = []
    for values in product(*(map(int, vs) for vs in versions.values())):
        lock = dict(zip(versions, values))
        if any(lock[k] != v for k, v in inv["pin"].items()):
            continue
        if any(all(lock[k] == v for k, v in bad.items()) for bad in live["incompatible"]):
            continue
        graph = {k: versions[k][str(v)] for k, v in lock.items()}
        if all(lock[d] in allowed for deps in graph.values() for d, allowed in deps.items()):
            order = TopologicalSorter(graph).static_order()
            rows = [[k, old[k], lock[k]] for k in order if old[k] != lock[k]]
            options.append((rows, lock))
    def score(option):
        changes, _ = option
        chunks = {c for k, _, v in changes for c in inv["chunks"][k][str(v)]}
        return len(changes), sum(inv["sizes"][c] for c in chunks)

    rows, lock = min(options, key=score)
    save(w/"transaction.json", dict(lock=lock, upgrade=rows,
                                    rollback=[[k, b, a] for k, a, b in reversed(rows)]))


if __name__ == "__main__":
    root = workspace()
    apply(root, read_json(root / "inventory.json"), read_json(root / "live.json"))
