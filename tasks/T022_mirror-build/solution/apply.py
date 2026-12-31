import sys
from pathlib import Path

TASK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TASK.parents[1]))

from harness.ops_tasks import workspace, save, read_json


def apply(w, inv, live):
    from hashlib import sha256
    from graphlib import TopologicalSorter
    from shutil import rmtree

    dist = w / "dist"
    if dist.exists():
        rmtree(dist)
    dist.mkdir()
    from itertools import product
    pins = inv["sha256"] | live["overrides"]
    choices = {}
    for k, digest in pins.items():
        choices[k] = [m for m in live["mirrors"] if (w/m/(k+".src")).is_file()
                      and sha256((w/m/(k+".src")).read_bytes()).hexdigest() == digest]
    selected = next(row for row in product(*choices.values())
                    if all(row.count(m) <= cap for m, cap in live["quota"].items()))
    sources = dict(zip(choices, selected))
    lock = []
    for k in TopologicalSorter(inv["deps"]).static_order():
        mirror = sources[k]
        p = w / mirror / (k+".src")
        data = bytearray(p.read_bytes())
        for dep in inv["deps"][k]:
            data.extend(sha256((dist / (dep+".bin")).read_bytes()).hexdigest().encode())
        (dist / (k+".bin")).write_bytes(data)
        lock.append(dict(module=k, mirror=mirror, sha256=sha256(data).hexdigest()))
    save(w / "lock.json", lock)


if __name__ == "__main__":
    root = workspace()
    apply(root, read_json(root / "inventory.json"), read_json(root / "live.json"))
