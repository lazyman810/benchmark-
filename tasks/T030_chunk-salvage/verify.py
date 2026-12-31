import sys
from pathlib import Path

TASK = Path(__file__).resolve().parent
sys.path.insert(0, str(TASK.parents[1]))

from harness.ops_tasks import verify, result, require, same, files

from harness.constraints import sha256_file


def check(w, inv, live):
    folder = w / "restored"
    require(not folder.is_symlink() and folder.is_dir(), "恢复目录")
    require(not any(p.is_symlink() for p in folder.iterdir()), "恢复文件")
    out = result(w / "report.json")
    from hashlib import sha256
    from functools import lru_cache

    @lru_cache(None)
    def recover(k):
        if any(sha256_file(w/v/k) == live["sha256"][k] for v in inv["copies"][k]):
            return next((w/v/k).read_bytes() for v in inv["copies"][k]
                        if sha256_file(w/v/k) == live["sha256"][k])
        if k in inv["recipes"]:
            parts = list(map(recover, inv["recipes"][k]))
            if None not in parts:
                data = b"".join(parts)
                if sha256(data).hexdigest() == live["sha256"][k]:
                    return data
        return None

    sources, missing = {}, {}
    for name, keys in inv["objects"].items():
        bad = {k for k in keys if recover(k) is None}
        if bad:
            missing[name] = sorted(bad)
            continue
        volumes = out["sources"][name]
        require(isinstance(volumes, list) and len(volumes) == len(keys), "来源长度")
        data = bytearray()
        for k, v in zip(keys, volumes):
            if v == "build":
                require(k in inv["recipes"] and not inv["copies"][k], "重建标记")
                data.extend(recover(k))
                continue
            require(v in inv["copies"][k] and sha256_file(w/v/k) == live["sha256"][k], k)
            data.extend((w/v/k).read_bytes())
        require((w/"restored"/name).read_bytes() == data, name)
        sources[name] = volumes
    files(w/"restored", sources)
    same(out, dict(sources=sources, missing=missing), "恢复报告")


if __name__ == "__main__":
    sys.exit(verify(TASK, check))
