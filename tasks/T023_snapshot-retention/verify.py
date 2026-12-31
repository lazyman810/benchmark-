import sys
from pathlib import Path

TASK = Path(__file__).resolve().parent
sys.path.insert(0, str(TASK.parents[1]))

from harness.ops_tasks import verify, result, require, same


def check(w, inv, live):
    plan = result(w / "rotation.json")
    snaps = inv["snapshots"]
    ids = set(snaps)
    services = {s[0] for s in snaps.values()}
    protected = set(inv["holds"])
    for k, (svc, period, _, _) in snaps.items():
        newer = sum(s == svc and t > period for s, t, *_ in snaps.values())
        if newer < live["latest"] or period in live["monthly"]:
            protected.add(k)
    for k in list(protected):
        while (k := snaps[k][2]):
            protected.add(k)
    keep, queue = plan["keep"], plan["delete"]
    require(isinstance(keep, list) and isinstance(queue, list), "清单格式")
    require(protected <= set(keep) and len(set(keep)) == len(keep), "保留范围")
    freed = dict.fromkeys(services, 0)
    for key in queue:
        require(all(snaps[k][2] != key for k in ids), "子链尚在")
        ids.remove(key)
        for size, refs in inv["shared"]:
            if key in refs and ids.isdisjoint(refs):
                freed[snaps[key][0]] += size
        freed[snaps[key][0]] += snaps[key][3]
    require(ids == set(keep), "删除范围")
    same(plan, dict(keep=keep, delete=queue, freed=freed), "空间核算")
    require(all(freed[k] >= v for k, v in live["quota"].items()), "业务配额")
    require(sum(freed.values()) >= live["total"], "总量配额")
    score = sum(inv["value"][k] for k in queue), len(queue), sum(freed.values())

    # Subset DP: the same deleted IDs can have different last-reference owners.
    names = sorted(services)
    states = {(frozenset(), (0,)*len(names))}
    while states:
        following = set()
        for removed, totals in states:
            loss = sum(inv["value"][k] for k in removed)
            if sum(totals) >= live["total"] and all(
                    n >= live["quota"][s] for s, n in zip(names, totals)):
                require((loss, len(removed), sum(totals)) >= score, "存在损失更低的轮换方案")
                continue
            if loss >= score[0]:
                continue
            for k in snaps.keys() - protected - removed:
                if any(row[2] == k and child not in removed for child, row in snaps.items()):
                    continue
                updated = list(totals)
                bonus = sum(v for v, refs in inv["shared"] if k in refs and set(refs)-{k} <= removed)
                updated[names.index(snaps[k][0])] += snaps[k][3] + bonus
                following.add((removed | {k}, tuple(updated)))
        states = following


if __name__ == "__main__":
    sys.exit(verify(TASK, check))
