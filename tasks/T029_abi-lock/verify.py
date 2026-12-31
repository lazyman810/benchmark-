import sys
from pathlib import Path

TASK = Path(__file__).resolve().parent
sys.path.insert(0, str(TASK.parents[1]))

from harness.ops_tasks import verify, result, require, same

from itertools import combinations, product


def compatible(lock, inv, live):
    for k, v in lock.items():
        for dep, choices in inv["versions"][k][str(v)].items():
            if lock[dep] not in choices:
                return False
    return all(not bad.items() <= lock.items() for bad in live["incompatible"])


def check(w, inv, live):
    out = result(w / "transaction.json")
    lock, old = out["lock"], inv["current"]
    require(isinstance(lock, dict) and lock.keys() == old.keys(), "锁文件")
    require(all(type(v) is int for v in lock.values()), "版本类型")
    require(inv["pin"].items() <= lock.items() and compatible(lock, inv, live), "版本冲突")
    changed = {k for k in old if old[k] != lock[k]}
    def score(candidate):
        keys = {k for k in old if old[k] != candidate[k]}
        blocks = set()
        for k in keys:
            blocks.update(inv["chunks"][k][str(candidate[k])])
        return len(keys), sum(map(inv["sizes"].__getitem__, blocks))

    # Include equal-sized changes to check the secondary objective.
    for size in range(len(changed) - len(inv["pin"]) + 1):
        for keys in combinations(old.keys() - inv["pin"].keys(), size):
            for values in product(*(map(int, inv["versions"][k]) for k in keys)):
                candidate = old | inv["pin"] | dict(zip(keys, values))
                require(not compatible(candidate, inv, live) or score(candidate) >= score(lock),
                        "存在改动更少或下载更小的方案")
    rollback = []
    upgrade = out["upgrade"]
    require(isinstance(upgrade, list), "升级格式")
    for row in upgrade:
        k = row[0]
        same(row, [k, old[k], lock[k]], "升级版本")
        require(not changed.intersection(inv["versions"][k][str(lock[k])]), "依赖未升级")
        changed.remove(k)
        rollback.insert(0, [k, lock[k], old[k]])
    require(not changed, "漏升级")
    same(out, dict(lock=lock, upgrade=upgrade, rollback=rollback), "回滚事务")


if __name__ == "__main__":
    sys.exit(verify(TASK, check))
