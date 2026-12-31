import sys
from pathlib import Path

TASK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TASK.parents[1]))

from harness.ops_tasks import workspace, save, read_json


def apply(w, inv, live):
    from graphlib import TopologicalSorter
    commands = list(live["executed"])
    pending = set()
    layers = TopologicalSorter(inv["deps"])
    layers.prepare()
    while layers.is_active():
        layer = layers.get_ready()
        for k in layer:
            if k in inv["healthy"]:
                continue
            history = [cmd for cmd in live["executed"] if cmd[1] == k]
            if ["start", k] not in history:
                if k in live["approval"]:
                    commands.append(["approve", k, inv["owner"][k]])
                commands.append(["start", k])
            missing = live["probes"].copy()
            if k not in live["reset"]:
                for cmd in history:
                    if missing and cmd == ["probe", k, missing[0]]:
                        missing.pop(0)
            commands.extend(["probe", k, p] for p in missing)
            pending.add(k)
            group = next((g for g in live["barriers"] if k in g), [k])
            if pending.issuperset(group):
                commands.extend(["open", member] for member in group)
                pending.difference_update(group)
        layers.done(*layer)
    save(w / "recovery.json", dict(commands=commands, state=dict.fromkeys(inv["deps"], "ready")))


if __name__ == "__main__":
    root = workspace()
    apply(root, read_json(root / "inventory.json"), read_json(root / "live.json"))
