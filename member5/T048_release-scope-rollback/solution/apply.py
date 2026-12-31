#!/usr/bin/env python3
"""参考解：按 v2 热修范围回退 1.9.0 痕迹，升级 core/security 并写最终清单。"""

from __future__ import annotations

import argparse
import shutil
from pathlib import Path

SOLUTION_DIR = Path(__file__).resolve().parent
EXPECTED = SOLUTION_DIR / "expected"
MODIFIED = [
    "CHANGELOG.md",
    "packages/atlas_core/pyproject.toml",
    "packages/atlas_core/atlas_core/__init__.py",
    "packages/atlas_cli/pyproject.toml",
    "packages/atlas_cli/atlas_cli/__init__.py",
    "packages/atlas_labs/pyproject.toml",
    "packages/atlas_labs/atlas_labs/__init__.py",
    "packages/atlas_security/pyproject.toml",
    "packages/atlas_security/atlas_security/__init__.py",
    "dist/README.md",
    "dist/atlas-1.8.1.json",
]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace", required=True)
    workspace = Path(parser.parse_args().workspace).resolve()
    dist = workspace / "dist"
    if dist.is_dir():
        for item in list(dist.iterdir()):
            if item.name not in {"README.md", "atlas-1.8.1.json"}:
                if item.is_dir():
                    shutil.rmtree(item)
                else:
                    item.unlink()
    for rel in MODIFIED:
        shutil.copy2(EXPECTED / rel, workspace / rel)
    from reconcile import generate
    generate(workspace)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
