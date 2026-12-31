"""在冒烟工作区模拟真实中间操作，参数为工作区和阶段编号。"""
import json
import sys
from pathlib import Path

ws = Path(sys.argv[1]).resolve()
packages = ["atlas_core", "atlas_cli", "atlas_labs"]
for name in packages:
    base = ws / "packages" / name
    for p in [base / "pyproject.toml", base / name / "__init__.py"]:
        p.write_bytes(p.read_bytes().replace(b"1.8.0", b"1.9.0"))
manifest = dict(release="atlas-1.9.0", kind="stable", channel="stable", packages=dict.fromkeys(packages, "1.9.0"))
(ws / "dist/atlas-1.9.0.json").write_text(json.dumps(manifest), encoding="utf8")
