import sys
from pathlib import Path

TASK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TASK.parents[1]))

from harness.ops_tasks import workspace, save, read_json


def apply(w, inv, live):
    import shutil
    out = w / "release"
    if out.exists():
        shutil.rmtree(out)
    out.mkdir()
    from graphlib import TopologicalSorter
    topo = list(TopologicalSorter(inv["deps"]).static_order())
    current = {c: set(mods) for c, mods in inv["installed"].items()}
    for channel, action, k in live["applied"]:
        if action == "install":
            current[channel].add(k)
        else:
            current[channel].discard(k)
    for channel in list(live["products"]) + live["restore"]:
        roots = live["products"].get(channel, [])
        order = []
        def visit(k):
            if k not in order:
                for parent in inv["deps"][k]:
                    visit(parent)
                order.append(k)
        for k in roots:
            visit(k)
        if channel in live["restore"]:
            order = [k for k in topo if k in inv["installed"][channel]]
        old = current[channel]
        dirty = set(live["invalidate"].get(channel, []))
        for k in order:
            if not dirty.isdisjoint(inv["deps"][k]):
                dirty.add(k)
        add = [k for k in order if k not in old or k in dirty]
        for k in add:
            shutil.copyfile(w/"payload"/(k+".dat"), out/(k+".dat"))
        remove = [k for k in reversed(topo) if k in old and k not in order]
        save(out/(channel+".json"), dict(install=add, remove=remove, final=order))


if __name__ == "__main__":
    root = workspace()
    apply(root, read_json(root / "inventory.json"), read_json(root / "live.json"))
