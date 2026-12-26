#!/usr/bin/env python3
"""单题冒烟测试：验证题目环境、触发脚本、验收脚本都能正常工作。

检查流程：
1. 初始化工作区 -> 触发变化前，verify 必须失败（防止空工作区就通过）；
2. 模拟工具调用到达阈值，执行 trigger.py，再重复调用一次确认幂等；
3. 若存在 solution/apply.py，应用参考解后 verify 必须通过。

用法：
    python scripts/smoke_test.py tasks/T001_xxx
    python scripts/smoke_test.py tasks/T001_xxx --keep   # 保留临时工作区
"""

from __future__ import annotations

import argparse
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


def main() -> int:
    parser = argparse.ArgumentParser(description="题目冒烟测试")
    parser.add_argument("task_dir", help="题目目录，例如 tasks/T001_xxx")
    parser.add_argument("--keep", action="store_true", help="保留临时工作区以供检查")
    args = parser.parse_args()

    task_dir = Path(args.task_dir).resolve()
    if not task_dir.is_dir():
        print(f"ERROR: 题目目录不存在: {task_dir}", file=sys.stderr)
        return 2

    meta = task_env.load_meta(task_dir)
    threshold = (meta.get("change") or {}).get("trigger_after_tool_calls")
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

        # 2. 触发变化（必须存在 trigger.py）
        trigger_script = task_dir / "trigger.py"
        if not trigger_script.is_file():
            failures.append("缺少 trigger.py")
        else:
            if not isinstance(threshold, int) or threshold < 1:
                failures.append("meta.json 的 change.trigger_after_tool_calls 必须是正整数")
            else:
                did = task_env.run_trigger(task_dir, workspace, threshold)
                print(f"[smoke] 到达阈值 {threshold}，是否触发 = {did}")
                if not did:
                    failures.append("到达阈值后未触发变化")
                # 幂等性：再次直接运行 trigger.py
                before = {p.relative_to(workspace).as_posix(): p.read_bytes() for p in workspace.rglob("*") if p.is_file() and ".harness_state" not in p.parts}
                proc = run([sys.executable, str(trigger_script), "--workspace", str(workspace)], cwd=task_dir)
                after = {p.relative_to(workspace).as_posix(): p.read_bytes() for p in workspace.rglob("*") if p.is_file() and ".harness_state" not in p.parts}
                print(f"[smoke] 重复 trigger.py 退出码 = {proc.returncode}，幂等 = {before == after}")
                if proc.returncode != 0:
                    failures.append(f"重复 trigger.py 失败: {proc.stderr.strip()}")
                if before != after:
                    failures.append("trigger.py 不幂等：重复执行修改了工作区")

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
