import sys
from pathlib import Path

TASK = Path(__file__).resolve().parent
sys.path.insert(0, str(TASK.parents[1]))

from harness.ops_tasks import verify, result, require, same, files

from hashlib import sha256


def check(w, inv, live):
    rows = result(w / "lock.json")
    deps = inv["deps"]
    files(w / "dist", [k+".bin" for k in deps])
    require(isinstance(rows, list) and len(rows) == len(deps), "构建数量")
    remaining = live["quota"].copy()
    done = {}
    for row in rows:
        k, m = row["module"], row["mirror"]
        require(k in deps and k not in done and m in live["mirrors"], "模块或镜像")
        remaining[m] -= 1
        require(remaining[m] >= 0, "镜像配额")
        source = (w / m / (k+".src")).read_bytes()
        require(sha256(source).hexdigest() == live["overrides"].get(k, inv["sha256"][k]), "源版本")
        expected = source + "".join(done[p] for p in deps[k]).encode()
        require((w / "dist" / (k+".bin")).read_bytes() == expected, k)
        done[k] = sha256(expected).hexdigest()
        same(row, dict(module=k, mirror=m, sha256=done[k]), "锁文件")


if __name__ == "__main__":
    sys.exit(verify(TASK, check))
