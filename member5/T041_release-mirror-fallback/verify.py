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
    ("packages/cli/package.json", "@acme/cli", "2.3.0"),
    ("packages/connector/package.json", "@acme/connector", "2.4.0"),
    ("packages/theme-kit/package.json", "@acme/theme-kit", "2.4.1"),
    ("packages/legacy-adapter/package.json", "@acme/legacy-adapter", "1.0.0"),
]
PROTECTED = [
    "tools/reservations.py",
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
        src = TASK_DIR / ("updates" if rel.startswith("mirror/offline/") else "input") / rel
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
    quarantine = workspace / "mirror/quarantine/release-index.primary-unavailable.json"
    c.check("主索引隔离副本未被修改", not (workspace/"mirror/release-index.json").exists()
            and quarantine.is_file() and sha256_file(quarantine) == sha256_file(TASK_DIR/"input/mirror/release-index.json"),
            "请保留系统隔离的原始副本")
    try:
        rows = read_json(workspace / ".reservation_state/log.json")
        cutoff = read_json(workspace / "notices/cutoff.json")["last_ticket"]
        chain = [r for r in rows if r["name"] == "@acme/connector"]
        split = max(2, rows.index(chain[0]) + 1)
        targets = expected_record["releases"]
        live = {r["name"]: r["ticket"] for r in rows if not r["cancelled"]}
        cancelled = sorted(r["ticket"] for r in rows if r["cancelled"])
        expected = dict(active=live, cancelled=cancelled,
                        replacements={a["ticket"]: b["ticket"] for a, b in zip(chain, chain[1:])},
                        retained=sorted(r["ticket"] for r in rows[:split] if not r["cancelled"]))
        c.check("镜像首次切换边界正确", cutoff == rows[split-1]["ticket"], "切换边界被改动")
        c.check("旧票作废后不能恢复，版本回归时重新签发",
                [(r["version"], r["cancelled"]) for r in chain] ==
                [("2.4.0", True), ("2.3.6", True), ("2.4.0", False)], "换票历史不完整")
        optional = [r for r in rows if r["name"] == "@acme/cli"]
        c.check("已冻结包不再持有有效票，未预约则无需补办",
                not optional or (len(optional) == 1 and optional[0]["cancelled"]), "核对冻结包")
        c.check("只撤销失效票，保留其余预约",
                len(rows) == len(targets) + 2 + len(optional)
                and {r["name"]: r["version"] for r in rows if not r["cancelled"]} == targets,
                "有效登记或保留约束不符")
        c.json_equals("交接清单与真实发版登记一致", workspace/"release/handoff.json", expected)
    except (OSError, TypeError, KeyError, ValueError, IndexError):
        c.check("真实登记台账和切换边界齐全", False, "登记缺失或格式错误")
    return c.finish()


if __name__ == "__main__":
    sys.exit(main())
