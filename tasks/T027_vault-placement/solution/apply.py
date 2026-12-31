import sys
from pathlib import Path

TASK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TASK.parents[1]))

from harness.ops_tasks import workspace, save, read_json


def apply(w, inv, live):
    import shutil
    from itertools import combinations
    disks = inv["capacity"]
    plan = {name: set() for name in disks}
    used = dict.fromkeys(disks, 0)

    best = None

    def place(todo):
        nonlocal best
        if not todo:
            impact = {}
            losses = {}
            for failed in disks:
                available = set().union(*(plan[d] for d in disks if d != failed))
                impact[failed] = sorted(k for k, (_, deps) in inv["services"].items()
                                        if not available.issuperset(deps))
                losses[failed] = sum(inv["services"][k][0] for k in impact[failed])
            score = (max(losses.values()), sum(losses[d]*live["frequency"][d] for d in disks),
                     max(used.values()), sum(x*x for x in used.values()))
            if best is None or score < best[0]:
                best = score, {d: plan[d].copy() for d in disks}, used.copy(), impact
            return
        key, *rest = todo
        size = (w/"source"/key).stat().st_size
        for group in combinations(disks, 1 + (key in live["replicate"])):
            if any(used[d]+size > disks[d] for d in group):
                continue
            if any(set(pair) <= plan[d] | {key} for d in group for pair in live["separate"]):
                continue
            for d in group:
                plan[d].add(key)
                used[d] += size
            place(rest)
            for d in group:
                plan[d].remove(key)
                used[d] -= size
    place(inv["objects"])
    _, plan, used, impact = best
    save(w/"impact.json", impact)
    for d in disks:
        if (w/d).exists():
            shutil.rmtree(w/d)
        (w/d).mkdir()
        for key in plan[d]:
            shutil.copyfile(w/"source"/key, w/d/key)
    save(w/"usage.json", used)


if __name__ == "__main__":
    root = workspace()
    apply(root, read_json(root / "inventory.json"), read_json(root / "live.json"))
