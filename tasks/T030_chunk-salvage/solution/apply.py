import sys
from pathlib import Path

TASK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TASK.parents[1]))

from harness.ops_tasks import workspace, save, read_json


def apply(w, inv, live):
    import hashlib
    import shutil
    folder = w/"restored"
    if folder.exists():
        shutil.rmtree(folder)
    folder.mkdir()
    good = {}
    for k, volumes in inv["copies"].items():
        for v in volumes:
            data = (w/v/k).read_bytes()
            if hashlib.sha256(data).hexdigest() == live["sha256"][k]:
                good[k] = v
                break
    content = {k: (w/v/k).read_bytes() for k, v in good.items()}
    for _ in inv["recipes"]:
        for k, parts in inv["recipes"].items():
            if k not in good and all(p in content for p in parts):
                data = b"".join(content[p] for p in parts)
                if hashlib.sha256(data).hexdigest() == live["sha256"][k]:
                    good[k], content[k] = "build", data
    sources, missing = {}, {}
    for name, keys in inv["objects"].items():
        lost = sorted(set(keys)-good.keys())
        if lost:
            missing[name] = lost
        else:
            sources[name] = [good[k] for k in keys]
            (folder/name).write_bytes(b"".join(content[k] for k in keys))
    save(w/"report.json", dict(sources=sources, missing=missing))


if __name__ == "__main__":
    root = workspace()
    apply(root, read_json(root / "inventory.json"), read_json(root / "live.json"))
