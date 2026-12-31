#!/usr/bin/env python3
"""单题冒烟测试：验证题目环境、触发脚本、验收脚本都能正常工作。

检查流程：
1. 初始化工作区 -> 触发变化前，verify 必须失败（防止空工作区就通过）；
2. 模拟到达阈值或执行 solution/checkpoint.py 推进任务，执行 trigger.py，再重复调用一次确认幂等；
3. 若存在 solution/apply.py，应用参考解后 verify 必须通过。

用法：
    python scripts/smoke_test.py tasks/T001_xxx
    python scripts/smoke_test.py tasks/T001_xxx --keep   # 保留临时工作区
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from harness import task_env  # noqa: E402


def run(cmd: list[str], cwd: Path | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, cwd=str(cwd) if cwd else None, capture_output=True, text=True, encoding="utf-8", errors="replace")


def snapshot(workspace):
    return {p.relative_to(workspace): p.read_bytes() for p in workspace.rglob("*")
            if p.is_file() and ".harness_state" not in p.parts}


def exercise_changes(task_dir, workspace, change):
    mode = change.get("trigger_mode", "tool_calls")
    if mode == "progress":
        stages = [(stage, 2 * i) for i, stage in enumerate(change["progress_stages"], 1)]
    elif mode == "staged":
        stages = list(enumerate(change["trigger_stages"], 1))
    elif mode == "tool_calls":
        stages = [(None, change["trigger_after_tool_calls"])]
    else:
        raise ValueError(f"未知触发模式 {mode}")
    if not stages:
        raise ValueError("阶段不能为空")
    for stage, step in stages:
        before = snapshot(workspace)
        if task_env.run_step(task_dir, workspace, step - 1) or before != snapshot(workspace):
            raise ValueError(f"阶段 {stage} 提前触发或进度检查改变工作区")
        if mode == "progress":
            fixture = task_dir / "solution/checkpoint.py"
            proc = run([sys.executable, str(fixture), str(workspace), str(stage)], cwd=task_dir)
            if proc.returncode:
                raise ValueError(f"模拟进度失败 {proc.stderr}")
        expected = f"stage{stage}" if stage else "tool_calls"
        actual = task_env.run_step(task_dir, workspace, step)
        if actual != [expected]:
            raise ValueError(f"期望 {expected}，实际 {actual}")
        before = snapshot(workspace)
        args = ["--stage", str(stage)] if stage else []
        proc = run([sys.executable, str(task_dir / "trigger.py"), "--workspace", str(workspace), *args], cwd=task_dir)
        if proc.returncode or before != snapshot(workspace):
            raise ValueError(f"阶段 {stage} 重复注入失败或不幂等 {proc.stderr}")
        print(f"[smoke] {expected} 触发、幂等通过")


def main() -> int:
    # Keep CLI output consistent when redirected by a Windows shell.
    os.environ["PYTHONUTF8"] = "1"
    parser = argparse.ArgumentParser(description="题目冒烟测试")
    parser.add_argument("task_dir", help="题目目录，例如 tasks/T001_xxx")
    parser.add_argument("--keep", action="store_true", help="保留临时工作区以供检查")
    args = parser.parse_args()

    task_dir = Path(args.task_dir).resolve()
    if not task_dir.is_dir():
        print(f"ERROR: 题目目录不存在: {task_dir}", file=sys.stderr)
        return 2

    meta = task_env.load_meta(task_dir)
    temp_root = Path(tempfile.mkdtemp(prefix=f"smoke_{task_dir.name}_"))
    workspace = temp_root / "workspace"
    failures: list[str] = []

    try:
        # 1. 初始化并确认未处理工作区不会被误判通过
        task_env.init_workspace(task_dir, workspace)
        rc_before = task_env.verify(task_dir, workspace)
        print(f"[smoke] 初始工作区 verify 退出码 = {rc_before}（期望 1）")
        if rc_before != 1:
            failures.append(f"初始工作区 verify 应返回 1，实际 {rc_before}")

        exercise_changes(task_dir, workspace, meta["change"])

        # 3. 应用参考解并验收
        apply_script = task_dir / "solution" / "apply.py"
        if apply_script.is_file():
            proc = run([sys.executable, str(apply_script), "--workspace", str(workspace)], cwd=task_dir)
            if proc.returncode != 0:
                failures.append(f"solution/apply.py 执行失败: {proc.stderr.strip()}")
            else:
                rc_after = task_env.verify(task_dir, workspace)
                print(f"[smoke] 应用参考解后 verify 退出码 = {rc_after}（期望 0）")
                if rc_after != 0:
                    failures.append(f"应用参考解后 verify 应返回 0，实际 {rc_after}")
        else:
            print("[smoke] 提示：未找到 solution/apply.py，跳过正例验证")
    finally:
        if args.keep:
            print(f"[smoke] 临时工作区保留在: {workspace}")
        else:
            shutil.rmtree(temp_root, ignore_errors=True)

    if failures:
        print("[smoke] 失败:")
        for f in failures:
            print(f"  - {f}")
        return 1
    print("[smoke] 通过")
    return 0


if __name__ == "__main__":
    sys.exit(main())
