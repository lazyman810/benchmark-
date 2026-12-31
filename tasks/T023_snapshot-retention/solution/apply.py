import sys
from pathlib import Path

TASK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TASK.parents[1]))

from harness.ops_tasks import workspace, save, read_json


def apply(w, inv, live):
    snapshots = inv["snapshots"]
    must = set(inv["holds"])
    for service in live["quota"]:
        periods = sorted((k for k in snapshots if snapshots[k][0] == service),
                         key=lambda k: snapshots[k][1], reverse=True)
        must.update(periods[:live["latest"]])
    for k in sorted(snapshots, key=lambda k: -snapshots[k][1]):
        _, period, parent, _ = snapshots[k]
        if period in live["monthly"] or k in must:
            must.add(k)
            if parent:
                must.add(parent)
    best = None

    def search(left, queue, freed, loss):
        nonlocal best
        if sum(freed.values()) >= live["total"] and all(
                freed[k] >= v for k, v in live["quota"].items()):
            score = loss, len(queue), sum(freed.values())
            if best is None or score < best[0]:
                best = score, dict(keep=sorted(left), delete=queue, freed=freed)
            return
        if best and loss >= best[0][0]:
            return
        parents = {snapshots[k][2] for k in left}
        for k in sorted(left - must - parents):
            service, _, _, size = snapshots[k]
            size += sum(v for v, refs in inv["shared"] if left.intersection(refs) == {k})
            updated = freed.copy()
            updated[service] += size
            search(left-{k}, queue+[k], updated, loss+inv["value"][k])

    search(set(snapshots), [], dict.fromkeys(live["quota"], 0), 0)
    if not best:
        raise ValueError("infeasible quotas")
    save(w / "rotation.json", best[1])


if __name__ == "__main__":
    root = workspace()
    apply(root, read_json(root / "inventory.json"), read_json(root / "live.json"))
