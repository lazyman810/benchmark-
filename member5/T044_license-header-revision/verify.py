#!/usr/bin/env python3
"""T044 验收器：逐文件比对最新规范要求的精确头与正文，并运行回归测试。"""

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

from harness.constraints import Checker, read_json  # noqa: E402

EXPECTED = TASK_DIR / "solution" / "expected"


def text_of(path: Path) -> str | None:
    try:
        return path.read_bytes().decode("utf-8").replace("\r\n", "\n")
    except Exception:
        return None


def main() -> int:
    parser = argparse.ArgumentParser(description="验收 T044")
    parser.add_argument("--workspace", required=True)
    args = parser.parse_args()
    workspace = Path(args.workspace).resolve()
    c = Checker("T044 许可证头规范修订")

    policy_actual = text_of(workspace / "legal" / "license_policy.md")
    policy_expected = text_of(EXPECTED / "legal" / "license_policy.md")
    c.check("legal/license_policy.md 为最新 v2", policy_actual == policy_expected, "规范文件不是最新生效版本")

    initial_py = sorted(
        p.relative_to(TASK_DIR / "input").as_posix()
        for p in (TASK_DIR / "input").rglob("*.py")
    )
    actual_py = sorted(
        p.relative_to(workspace).as_posix()
        for p in workspace.rglob("*.py")
        if "__pycache__" not in p.parts
    )
    c.check("Python 源文件集合不增删、不重命名", actual_py == initial_py, f"实际: {actual_py!r}")
    for rel in initial_py:
        actual = text_of(workspace / rel)
        expected = text_of(EXPECTED / rel)
        detail = "文件缺失或无法读取"
        if actual is not None and expected is not None and actual != expected:
            a_lines, e_lines = actual.splitlines(), expected.splitlines()
            first_diff = next(
                (i + 1 for i, (a, e) in enumerate(zip(a_lines, e_lines)) if a != e),
                min(len(a_lines), len(e_lines)) + 1,
            )
            detail = f"第 {first_diff} 行起与最新规范的精确结果不一致"
        c.check(f"{rel} 的头与正文符合最新规范", actual == expected, detail)

    proc = subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-s", "tests"],
        cwd=workspace,
        capture_output=True,
        text=True,
        timeout=30,
    )
    c.check(
        "仓库 unittest 全部通过",
        proc.returncode == 0,
        (proc.stdout + proc.stderr).strip()[-500:],
    )
    # Check the published inputs and the additional deliverables independently.
    source = TASK_DIR / "input/legal/anchors.json"
    actual = workspace / "legal/anchors.json"
    c.check("legal/anchors.json 保持只读", actual.is_file() and actual.read_bytes().replace(b"\r\n", b"\n") == source.read_bytes().replace(b"\r\n", b"\n"), "输入缺失或被修改")
    try:
        result = json.loads((workspace / "legal/anchors-final.json").read_bytes())
    except (ValueError, OSError):
        result = None
    gold = json.loads((TASK_DIR / "solution/expected/legal/anchors-final.json").read_bytes())
    c.check("legal/anchors-final.json 符合最新业务规则", json.dumps(result, sort_keys=True) == json.dumps(gold, sort_keys=True), "缺少交付或结果不符")
    return c.finish()


if __name__ == "__main__":
    sys.exit(main())
