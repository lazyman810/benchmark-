#!/usr/bin/env python3
"""参考解：依据失效后的离线校验快照写回包版本与发布记录。"""

from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

SOLUTION_DIR = Path(__file__).resolve().parent
TARGETS = {
    "core": "2.4.0",
    "cli": "2.3.0",
    "connector": "2.4.0",
    "theme-kit": "2.4.1",
    "legacy-adapter": "1.0.0",
}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace", required=True)
    workspace = Path(parser.parse_args().workspace).resolve()
    for package, version in TARGETS.items():
        path = workspace / "packages" / package / "package.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        data["version"] = version
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    out = workspace / "release" / "release_record.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(SOLUTION_DIR / "expected" / "release_record.json", out)
    from reconcile import generate
    generate(workspace)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
