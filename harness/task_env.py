#!/usr/bin/env python3
"""题目运行环境统一入口：init / trigger / verify。

用法：
    python harness/task_env.py init --task tasks/T001_xxx --workspace tmp/T001
    python harness/task_env.py trigger --task tasks/T001_xxx --workspace tmp/T001 --tool-calls 3
    python harness/task_env.py verify --task tasks/T001_xxx --workspace tmp/T001

仅依赖 Python 标准库。
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STATE_DIR = ".harness_state"
STATE_FILE = "state.json"


def load_meta(task_dir: Path) -> dict:
    meta_path = task_dir / "meta.json"
    if not meta_path.is_file():
        raise FileNotFoundError(f"缺少 meta.json: {meta_path}")
    return json.loads(meta_path.read_text(encoding="utf-8"))


def _state_path(workspace: Path) -> Path:
    return workspace / STATE_DIR / STATE_FILE


def _read_state(workspace: Path) -> dict:
    path = _state_path(workspace)
    if path.is_file():
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            return {}
    return {}


def _write_state(workspace: Path, state: dict) -> None:
    path = _state_path(workspace)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")


def init_workspace(task_dir: Path, workspace: Path, clean: bool = True) -> Path:
    """把 input/ 复制到 workspace。"""
    input_dir = task_dir / "input"
    if not input_dir.is_dir():
        raise FileNotFoundError(f"缺少 input/ 目录: {input_dir}")
    workspace = workspace.resolve()
    if workspace.exists():
        if not clean:
            raise FileExistsError(f"工作目录已存在: {workspace}")
        shutil.rmtree(workspace)
    workspace.mkdir(parents=True)
    for item in input_dir.iterdir():
        target = workspace / item.name
        if item.is_dir():
            shutil.copytree(item, target)
        else:
            shutil.copy2(item, target)
    _write_state(workspace, {"triggered": False, "tool_calls": 0})
    return workspace


def trigger_due(meta: dict, state: dict, tool_calls: int) -> bool:
    change = meta.get("change") or {}
    threshold = change.get("trigger_after_tool_calls") or 0
    return bool(threshold) and tool_calls >= int(threshold) and not state.get("triggered")


def run_trigger(task_dir: Path, workspace: Path, tool_calls: int) -> bool:
    """若达到触发阈值且尚未触发，则执行 trigger.py。返回是否执行了触发。"""
    meta = load_meta(task_dir)
    state = _read_state(workspace)
    state["tool_calls"] = max(int(state.get("tool_calls", 0)), int(tool_calls))
    if trigger_due(meta, state, tool_calls):
        trigger_script = task_dir / "trigger.py"
        if not trigger_script.is_file():
            raise FileNotFoundError(f"题目配置了动态变化，但缺少 trigger.py: {task_dir}")
        state["triggered"] = True
        _write_state(workspace, state)
        proc = subprocess.run(
            [sys.executable, str(trigger_script), "--workspace", str(workspace)],
            cwd=str(task_dir),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        if proc.stdout.strip():
            print(proc.stdout.strip())
        if proc.returncode != 0:
            print(proc.stderr.strip(), file=sys.stderr)
            raise RuntimeError(f"trigger.py 执行失败，退出码 {proc.returncode}")
        return True
    _write_state(workspace, state)
    return False


def verify(task_dir: Path, workspace: Path) -> int:
    verify_script = task_dir / "verify.py"
    if not verify_script.is_file():
        print(f"ERROR: 缺少 verify.py: {verify_script}", file=sys.stderr)
        return 2
    proc = subprocess.run(
        [sys.executable, str(verify_script), "--workspace", str(workspace)],
        cwd=str(task_dir),
    )
    return proc.returncode


def main() -> int:
    parser = argparse.ArgumentParser(description="题目运行环境统一入口")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_init = sub.add_parser("init", help="初始化工作区")
    p_init.add_argument("--task", required=True)
    p_init.add_argument("--workspace", required=True)
    p_init.add_argument("--no-clean", action="store_true", help="工作区已存在时报错而非清空")

    p_trigger = sub.add_parser("trigger", help="按工具调用次数判断是否注入动态变化")
    p_trigger.add_argument("--task", required=True)
    p_trigger.add_argument("--workspace", required=True)
    p_trigger.add_argument("--tool-calls", type=int, required=True)

    p_verify = sub.add_parser("verify", help="调用 verify.py 验收")
    p_verify.add_argument("--task", required=True)
    p_verify.add_argument("--workspace", required=True)

    args = parser.parse_args()
    task_dir = Path(args.task).resolve()
    workspace = Path(args.workspace).resolve()

    if args.cmd == "init":
        ws = init_workspace(task_dir, workspace, clean=not args.no_clean)
        print(f"工作区已初始化: {ws}")
        return 0
    if args.cmd == "trigger":
        did = run_trigger(task_dir, workspace, args.tool_calls)
        print("已注入动态变化" if did else "尚未触发变化")
        return 0
    if args.cmd == "verify":
        return verify(task_dir, workspace)
    return 2


if __name__ == "__main__":
    sys.exit(main())
