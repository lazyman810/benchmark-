import sys
from pathlib import Path

TASK = Path(__file__).resolve().parent
sys.path.insert(0, str(TASK.parents[1]))

from harness.ops_tasks import verify, result, require, files

def check(w, inv, live):
    folder = w / "release"
    require(not folder.is_symlink() and folder.is_dir(), "发布目录")
    require(not any(p.is_symlink() for p in folder.iterdir()), "发布文件")
    expected = set()
    targets = live["products"] | {k: inv["installed"][k] for k in live["restore"]}
    for channel, roots in targets.items():
        name = channel+".json"
        expected.add(name)
        plan = result(w / "release" / name)
        require(set(plan) == {"install", "remove", "final"}, "字段")
        for seq in plan.values():
            require(isinstance(seq, list) and len(seq) == len(set(seq)), "清单重复")
        goal = set(roots)
        if channel in live["products"]:
            for _ in inv["deps"]:
                goal |= {dep for k in goal for dep in inv["deps"][k]}
        actions = {k: op for c, op, k in live["applied"] if c == channel}
        installed = {k for k in inv["deps"] if actions.get(k, "install" if k in
                     inv["installed"][channel] else "remove") == "install"}
        pending = installed - goal
        require(set(plan["remove"]) == pending, "移除范围")
        for k in plan["remove"]:
            require(all(k not in inv["deps"][other] for other in pending), "卸载次序")
            pending.remove(k)
        installed &= goal
        invalid = set(live["invalidate"].get(channel, []))

        def reusable(k):
            return k not in invalid and all(reusable(dep) for dep in inv["deps"][k])

        installed = {k for k in installed if reusable(k)}
        for k in plan["install"]:
            require(k in goal - installed and installed.issuperset(goal.intersection(inv["deps"][k])), "安装依赖")
            installed.add(k)
            filename = k+".dat"
            expected.add(filename)
            require((w/"release"/filename).read_bytes() == (w/"payload"/filename).read_bytes(), k)
        require(installed == goal == set(plan["final"]), "渠道目标")
    files(w / "release", expected)


if __name__ == "__main__":
    sys.exit(verify(TASK, check))
