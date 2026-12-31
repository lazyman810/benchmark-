#!/usr/bin/env python3
"""题目运行环境统一入口：init / trigger / step / verify。

用法：
    python harness/task_env.py init --task tasks/T001_xxx --workspace tmp/T001
    python harness/task_env.py trigger --task tasks/T001_xxx --workspace tmp/T001 --tool-calls 3
    python harness/task_env.py step --task tasks/T001_xxx --workspace tmp/T001 --tool-calls 3
    python harness/task_env.py verify --task tasks/T001_xxx --workspace tmp/T001

触发模式（由 meta.json 的 change.trigger_mode 决定，默认 tool_calls）：
    - tool_calls : 工具调用次数达到 change.trigger_after_tool_calls 后执行一次 trigger.py
    - staged     : change.trigger_stages 为各阶段的调用次数阈值，达到后依次执行 trigger.py --stage N
    - progress   : change.progress_stages 为阶段编号列表；每次工具调用后运行
                   `trigger.py --stage N --progress-check`，返回 0 时执行 `trigger.py --stage N`
                   注入该阶段变化（进度未达前不注入）

仅依赖 Python 标准库。
"""

from __future__ import annotations

import argparse
import hashlib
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


def protected_bytes(source: Path, digest: str) -> bytes:
    """Accept checkout line-ending conversion only if the exact pinned bytes are recovered."""
    data = source.read_bytes()
    if hashlib.sha256(data).hexdigest() == digest:
        return data
    lf = data.replace(b"\r\n", b"\n")
    if hashlib.sha256(lf).hexdigest() == digest:
        return lf
    raise ValueError(f"Protected input hash mismatch: {source}")


def protected_inputs(task_dir: Path):
    manifest = task_dir / "solution/protected_hashes.json"
    if manifest.is_file():
        base = (task_dir / "input").resolve()
        for name, digest in json.loads(manifest.read_bytes()).items():
            source = (base / name).resolve()
            rel = source.relative_to(base)
            yield rel, protected_bytes(source, digest)


def init_workspace(task_dir: Path, workspace: Path, clean: bool = True) -> Path:
    """默认复制 input/ 的内容到根目录。启用 preserve_input_dir 时保留 input/ 层级。"""
    input_dir = task_dir / "input"
    if not input_dir.is_dir():
        raise FileNotFoundError(f"缺少 input/ 目录: {input_dir}")
    workspace = workspace.resolve()
    if workspace.exists():
        if not clean:
            raise FileExistsError(f"工作目录已存在: {workspace}")
        shutil.rmtree(workspace)
    workspace.mkdir(parents=True)
    # Some tasks distinguish immutable input/ from working copies at the root.
    meta = load_meta(task_dir) if (task_dir / "meta.json").is_file() else {}
    nested = meta.get("requires", {}).get("preserve_input_dir", False)
    destination = workspace / "input" if nested else workspace
    destination.mkdir(exist_ok=True)
    for item in input_dir.iterdir():
        target = destination / item.name
        if item.is_dir():
            shutil.copytree(item, target)
        else:
            shutil.copy2(item, target)
    for rel, data in protected_inputs(task_dir):
        if (destination / rel).read_bytes() != data:
            (destination / rel).write_bytes(data)
    _write_state(workspace, {"triggered": False, "tool_calls": 0, "staged_done": [], "progress_done": []})
    return workspace


def _run_trigger_script(task_dir: Path, workspace: Path, extra_args: list[str] | None = None) -> subprocess.CompletedProcess:
    trigger_script = task_dir / "trigger.py"
    if not trigger_script.is_file():
        raise FileNotFoundError(f"题目配置了动态变化，但缺少 trigger.py: {task_dir}")
    cmd = [sys.executable, str(trigger_script), "--workspace", str(workspace)] + (extra_args or [])
    return subprocess.run(
        cmd,
        cwd=str(task_dir),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )


def trigger_due(meta: dict, state: dict, tool_calls: int) -> bool:
    change = meta.get("change") or {}
    threshold = change.get("trigger_after_tool_calls") or 0
    return bool(threshold) and tool_calls >= int(threshold) and not state.get("triggered")


def run_trigger(task_dir: Path, workspace: Path, tool_calls: int) -> bool:
    """仅按 tool_calls 模式触发：若达到触发阈值且尚未触发，则执行 trigger.py。返回是否执行了触发。"""
    meta = load_meta(task_dir)
    state = _read_state(workspace)
    state["tool_calls"] = max(int(state.get("tool_calls", 0)), int(tool_calls))
    if trigger_due(meta, state, tool_calls):
        state["triggered"] = True
        _write_state(workspace, state)
        proc = _run_trigger_script(task_dir, workspace)
        if proc.stdout.strip():
            print(proc.stdout.strip())
        if proc.returncode != 0:
            print(proc.stderr.strip(), file=sys.stderr)
            raise RuntimeError(f"trigger.py 执行失败，退出码 {proc.returncode}")
        return True
    _write_state(workspace, state)
    return False


def run_step(task_dir: Path, workspace: Path, tool_calls: int) -> list[str]:
    """每次工具调用后统一入口：按 meta.change.trigger_mode 处理触发。返回本次注入的阶段描述列表。"""
    meta = load_meta(task_dir)
    change = meta.get("change") or {}
    mode = change.get("trigger_mode") or "tool_calls"
    state = _read_state(workspace)
    state["tool_calls"] = max(int(state.get("tool_calls", 0)), int(tool_calls))
    state.setdefault("staged_done", [])
    state.setdefault("progress_done", [])
    injected: list[str] = []

    if mode == "tool_calls":
        state["tool_calls"] = max(int(state.get("tool_calls", 0)), int(tool_calls))
        if trigger_due(meta, state, tool_calls):
            proc = _run_trigger_script(task_dir, workspace)
            if proc.returncode != 0:
                raise RuntimeError(f"trigger.py 执行失败: {proc.stderr.strip()}")
            state["triggered"] = True
            injected.append("tool_calls")
        state["triggered"] = bool(state.get("triggered"))
        _write_state(workspace, state)
        return injected

    if mode == "staged":
        thresholds = change.get("trigger_stages") or []
        for idx, at in enumerate(thresholds, start=1):
            if idx in state["staged_done"]:
                continue
            if tool_calls >= int(at):
                proc = _run_trigger_script(task_dir, workspace, ["--stage", str(idx)])
                if proc.returncode != 0:
                    raise RuntimeError(f"trigger.py --stage {idx} 执行失败: {proc.stderr.strip()}")
                state["staged_done"].append(idx)
                state["triggered"] = True
                injected.append(f"stage{idx}")
        _write_state(workspace, state)
        return injected

    if mode == "progress":
        stages = change.get("progress_stages") or []
        for st in stages:
            st = int(st)
            if st in state["progress_done"]:
                continue
            chk = _run_trigger_script(task_dir, workspace, ["--stage", str(st), "--progress-check"])
            if chk.returncode == 0:
                proc = _run_trigger_script(task_dir, workspace, ["--stage", str(st)])
                if proc.returncode != 0:
                    raise RuntimeError(f"trigger.py --stage {st} 执行失败: {proc.stderr.strip()}")
                state["progress_done"].append(st)
                state["triggered"] = True
                injected.append(f"stage{st}")
            elif chk.returncode == 1:
                break  # Later phases cannot precede an unmet prerequisite.
            else:
                raise RuntimeError(f"trigger.py --stage {st} --progress-check 异常: {chk.stderr.strip()}")
        _write_state(workspace, state)
        return injected

    raise ValueError(f"未知的 trigger_mode: {mode}")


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

    p_trigger = sub.add_parser("trigger", help="按工具调用次数判断是否注入动态变化（tool_calls 模式）")
    p_trigger.add_argument("--task", required=True)
    p_trigger.add_argument("--workspace", required=True)
    p_trigger.add_argument("--tool-calls", type=int, required=True)

    p_step = sub.add_parser("step", help="每次工具调用后的统一触发入口（支持 tool_calls/staged/progress）")
    p_step.add_argument("--task", required=True)
    p_step.add_argument("--workspace", required=True)
    p_step.add_argument("--tool-calls", type=int, required=True)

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
    if args.cmd == "step":
        injected = run_step(task_dir, workspace, args.tool_calls)
        print("已注入: " + ", ".join(injected) if injected else "未触发变化")
        return 0
    if args.cmd == "verify":
        return verify(task_dir, workspace)
    return 2


if __name__ == "__main__":
    sys.exit(main())
