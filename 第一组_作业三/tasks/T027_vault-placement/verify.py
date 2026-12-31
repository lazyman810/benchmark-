import sys
from pathlib import Path

TASK = Path(__file__).resolve().parent
sys.path.insert(0, str(TASK.parents[1]))

from harness.ops_tasks import verify, result, require, same, files


def check(w, inv, live):
    count = dict.fromkeys(inv["objects"], 0)
    usage = {}
    placement = {k: [] for k in count}
    for disk, limit in inv["capacity"].items():
        folder = w / disk
        require(not folder.is_symlink() and folder.is_dir(), disk)
        names = {p.name for p in folder.iterdir()}
        files(folder, names)
        require(names <= count.keys(), "未知文件")
        require(not any(set(pair) <= names for pair in live["separate"]), "同卷冲突")
        used = 0
        for key in names:
            data = (folder / key).read_bytes()
            require(data == (w/"source"/key).read_bytes(), key)
            used += len(data)
            count[key] += 1
            placement[key].append(disk)
        require(used <= limit, disk)
        usage[disk] = used
    for key, copies in count.items():
        require(copies == 1 + (key in live["replicate"]), key)
    from itertools import combinations, product
    choices = [list(combinations(usage, 1 + (k in live["replicate"]))) for k in count]
    sizes = {k: (w/"source"/k).stat().st_size for k in count}

    def assess(locations, used):
        # A replicated object cannot be lost in a single failure.
        failures = {d: set() for d in used}
        for service, (_, needs) in inv["services"].items():
            for obj in needs:
                if len(locations[obj]) == 1:
                    failures[locations[obj][0]].add(service)
        loss = {d: sum(inv["services"][k][0] for k in names) for d, names in failures.items()}
        score = (max(loss.values()), sum(rate*loss[d] for d, rate in live["frequency"].items()),
                 max(used.values()), sum(v*v for v in used.values()))
        return score, {d: sorted(names) for d, names in failures.items()}

    score, expected = assess(placement, usage)
    same(result(w / "impact.json"), expected, "业务中断清单")
    for assignment in product(*choices):
        groups = dict(zip(count, assignment))
        if any(set(groups[a]).intersection(groups[b]) for a, b in live["separate"]):
            continue
        loads = {d: sum(sizes[k] for k in count if d in groups[k]) for d in usage}
        if all(loads[d] <= inv["capacity"][d] for d in usage):
            require(assess(groups, loads)[0] >= score, "存在故障损失或负载更低的分卷方案")
    same(result(w / "usage.json"), usage, "容量台账")


if __name__ == "__main__":
    sys.exit(verify(TASK, check))
