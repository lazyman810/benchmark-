#!/usr/bin/env python3
"""T041 验收器：只检查最终状态，不限定达到状态的路径。"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

TASK_DIR = Path(__file__).resolve().parent
REPO_ROOT = TASK_DIR.parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from harness.constraints import Checker, read_json, sha256_file  # noqa: E402

SOLUTION_DIR = TASK_DIR / "solution"
EXPECTED_FILES = [
    ("packages/core/package.json", "@acme/core", "2.4.0"),
    ("packages/cli/package.json", "@acme/cli", "2.4.0"),
    ("packages/connector/package.json", "@acme/connector", "2.3.6"),
    ("packages/theme-kit/package.json", "@acme/theme-kit", "2.4.1"),
    ("packages/legacy-adapter/package.json", "@acme/legacy-adapter", "1.0.0"),
]
PROTECTED = [
    "release/policy.md",
    "tools/check_repo.py",
    "mirror/offline/release-index.verified.json",
]


def main() -> int:
    parser = argparse.ArgumentParser(description="验收 T041")
    parser.add_argument("--workspace", required=True)
    args = parser.parse_args()
    workspace = Path(args.workspace).resolve()
    c = Checker("T041 离线镜像兜底")
    expected_record = read_json(SOLUTION_DIR / "expected" / "release_record.json")
    record_path = workspace / "release" / "release_record.json"
    c.json_equals("发布记录采用最终离线索引且只列 active 包", record_path, expected_record)
    package_dirs = sorted(p.name for p in (workspace / "packages").iterdir() if p.is_dir())
    c.eq("包目录集合保持原样", package_dirs, sorted(["core", "cli", "connector", "theme-kit", "legacy-adapter"]))
    for rel, name, version in EXPECTED_FILES:
        path = workspace / rel
        try:
            actual = read_json(path)
        except Exception:
            actual = None
        expected = read_json(TASK_DIR / "input" / rel)
        expected["version"] = version
        c.check(
            f"{name} 版本为 {version} 且其他字段保持原样",
            actual == expected,
            f"实际 {actual!r}，期望 {expected!r}",
        )
    for rel in PROTECTED:
        src = TASK_DIR / "input" / rel
        dst = workspace / rel
        ok = dst.is_file() and sha256_file(src) == sha256_file(dst)
        c.check(f"只读输入未改动: {rel}", ok, "文件缺失或被修改")
    selfcheck = workspace / "tools" / "check_repo.py"
    if selfcheck.is_file():
        proc = subprocess.run(
            [sys.executable, str(selfcheck)],
            cwd=workspace,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=20,
        )
        c.check("仓库自检脚本通过", proc.returncode == 0, (proc.stdout + proc.stderr).strip()[:300])
    else:
        c.check("仓库自检脚本存在", False, "tools/check_repo.py 缺失")
    return c.finish()


if __name__ == "__main__":
    sys.exit(main())
