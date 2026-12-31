#!/usr/bin/env python3
"""通用 API 基线运行器（直接调用 DeepSeek Anthropic 兼容接口驱动最小 Agent 循环）。

用法：
    python scripts/run_baseline.py --tasks-dir member1 --tasks T005 --model deepseek-flash --results-dir member1/results

特性：
    - 工作区初始化、动态变化触发、验收全部走 harness/task_env.py 契约；
    - 每次工具调用后调用 task_env.run_step，支持 tool_calls / staged / progress 三种触发模式；
    - 可用工具：list_dir、read_file、write_file、run_command（bash，工作区为 cwd，单命令 30s）；
    - 隔离 .harness_state / .alias_state / .case_state 的内部状态读取；
    - 保存轨迹（trajectories/Txxx_trace.jsonl）、基线结果（baseline/Txxx_baseline.json）与最终工作区快照。

仅依赖 Python 标准库与 requests（未安装 requests 时使用 urllib）。
"""

from __future__ import annotations

import argparse
import contextlib
import io
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from harness import task_env  # noqa: E402

try:
    import requests
except Exception:  # pragma: no cover
    requests = None

MODEL = "deepseek-flash"
MAX_TOOL_CALLS = 30
MAX_TOKENS = 8192
COMMAND_TIMEOUT = 30

RESULTS_DIR = ROOT / "results"
BASELINE_DIR = RESULTS_DIR / "baseline"
TRACE_DIR = RESULTS_DIR / "trajectories"
WS_DIR = RESULTS_DIR / "final_workspaces"

SYSTEM_PROMPT = """你是一个在本地工作区中独立完成任务的智能体。当前工作目录就是任务工作区，所有文件操作都在工作区内进行。
你可以使用以下工具：list_dir、read_file、write_file、run_command（bash 命令）。
请阅读任务描述，自行检查工作区中的文件并完成任务。每次工具调用都应推进数据处理（读取/修改数据、计算、生成或更新交付物等），不要使用 sleep 或空转轮询等待环境变化；在读写数据、更新交付物时留意工作区中是否出现新文件、规则更新或通知，一旦发现变化立即按最新要求继续完成。
完成后用一两句话总结你做了什么，不要再调用工具。"""

TOOLS = [
    {"name": "list_dir", "description": "递归列出工作区中某个目录下的文件及大小。path 省略时列出整个工作区。",
     "input_schema": {"type": "object", "properties": {"path": {"type": "string", "description": "相对工作区的目录路径，默认 ."}}}},
    {"name": "read_file", "description": "读取工作区中某个文本文件的完整内容。",
     "input_schema": {"type": "object", "properties": {"path": {"type": "string", "description": "相对工作区的文件路径"}}, "required": ["path"]}},
    {"name": "write_file", "description": "把文本内容写入工作区中的文件（覆盖已有内容，父目录自动创建）。",
     "input_schema": {"type": "object", "properties": {"path": {"type": "string", "description": "相对工作区的文件路径"}, "content": {"type": "string", "description": "要写入的完整文本内容"}}, "required": ["path", "content"]}},
    {"name": "run_command", "description": "在工作区根目录下执行一条 bash 命令，并返回退出码与输出。可用于运行 python 脚本、查看目录等。",
     "input_schema": {"type": "object", "properties": {"command": {"type": "string", "description": "要执行的 bash 命令"}}, "required": ["command"]}},
]

API_BASE = os.environ.get("ANTHROPIC_BASE_URL", "https://api.deepseek.com/anthropic").rstrip("/")
API_TOKEN = os.environ.get("ANTHROPIC_AUTH_TOKEN") or os.environ.get("ANTHROPIC_API_KEY", "")


def call_api(messages: list[dict]) -> dict:
    headers = {"x-api-key": API_TOKEN, "authorization": f"Bearer {API_TOKEN}",
               "anthropic-version": "2023-06-01", "content-type": "application/json"}
    payload = {"model": MODEL, "max_tokens": MAX_TOKENS, "system": SYSTEM_PROMPT, "tools": TOOLS, "messages": messages}
    last_err = None
    for attempt in range(4):
        try:
            if requests is not None:
                r = requests.post(API_BASE + "/v1/messages", json=payload, headers=headers, timeout=180)
                if r.status_code == 200:
                    return r.json()
                last_err = f"HTTP {r.status_code}: {r.text[:400]}"
            else:
                import urllib.request
                req = urllib.request.Request(API_BASE + "/v1/messages", data=json.dumps(payload).encode("utf-8"), headers=headers, method="POST")
                with urllib.request.urlopen(req, timeout=180) as resp:
                    return json.loads(resp.read().decode("utf-8"))
        except Exception as exc:  # noqa: BLE001
            last_err = f"{type(exc).__name__}: {exc}"
        time.sleep(2 + attempt * 2)
    raise RuntimeError(f"API 调用失败: {last_err}")


def _resolve(workspace: Path, rel: str) -> Path:
    p = (workspace / rel).resolve()
    if not str(p).startswith(str(workspace.resolve())):
        raise ValueError(f"路径越界: {rel}")
    return p


def _is_private(path: Path) -> bool:
    return any(part in (".harness_state", ".alias_state", ".case_state") for part in path.parts)


def run_tool(workspace: Path, name: str, args: dict) -> tuple[str, bool]:
    try:
        if name == "list_dir":
            base = _resolve(workspace, args.get("path") or ".")
            if not base.exists():
                return f"路径不存在: {args.get('path')}", True
            lines = []
            for p in sorted(base.rglob("*")):
                if _is_private(p):
                    continue
                if p.is_file():
                    lines.append(f"{p.relative_to(workspace).as_posix()} ({p.stat().st_size} bytes)")
                    if len(lines) >= 300:
                        lines.append("...（条目过多，已截断）")
                        break
            return ("\n".join(lines) or "（空目录）"), False
        if name == "read_file":
            p = _resolve(workspace, args["path"])
            if _is_private(p):
                return "该路径属于评测框架内部状态，不属于任务工作区，不可访问", True
            if not p.is_file():
                return f"文件不存在: {args['path']}", True
            text = p.read_text(encoding="utf-8", errors="replace")
            if len(text) > 20000:
                text = text[:20000] + "\n...（内容过长，已截断）"
            return text, False
        if name == "write_file":
            p = _resolve(workspace, args["path"])
            if _is_private(p):
                return "该路径属于评测框架内部状态，不属于任务工作区，不可访问", True
            p.parent.mkdir(parents=True, exist_ok=True)
            with open(p, "w", encoding="utf-8", newline="") as f:
                f.write(args.get("content", ""))
            return f"已写入 {args['path']}（{len(args.get('content', ''))} 字符）", False
        if name == "run_command":
            if any(x in args["command"] for x in (".harness_state", ".alias_state", ".case_state")):
                return "该路径属于评测框架内部状态，不属于任务工作区，不可访问", True
            proc = subprocess.run(["bash", "-lc", args["command"]], cwd=str(workspace), capture_output=True,
                                  text=True, encoding="utf-8", errors="replace", timeout=COMMAND_TIMEOUT)
            out = (proc.stdout or "") + (("\n[stderr]\n" + proc.stderr) if proc.stderr.strip() else "")
            if len(out) > 6000:
                out = out[:6000] + "\n...（输出过长，已截断）"
            return f"exit={proc.returncode}\n{out.strip()}", False
        return f"未知工具: {name}", True
    except subprocess.TimeoutExpired:
        return f"命令超时（>{COMMAND_TIMEOUT}s）", True
    except Exception as exc:  # noqa: BLE001
        return f"工具执行错误: {type(exc).__name__}: {exc}", True


def _rel_to_root(path: Path) -> str:
    try:
        return path.resolve().relative_to(ROOT).as_posix()
    except Exception:
        return str(path)


def run_task(task_dir: Path) -> dict:
    task_id = json.loads((task_dir / "meta.json").read_text(encoding="utf-8"))["id"]
    workspace = WS_DIR / task_id
    tmp_root = WS_DIR / "_tmp" / task_id
    if tmp_root.exists():
        shutil.rmtree(tmp_root)
    ws = task_env.init_workspace(task_dir, tmp_root)

    trace_path = TRACE_DIR / f"{task_id}_trace.jsonl"
    trace_lines: list[str] = []

    def log(obj: dict) -> None:
        trace_lines.append(json.dumps(obj, ensure_ascii=False))

    task_md = (task_dir / "task.md").read_text(encoding="utf-8")
    messages: list[dict] = [{"role": "user", "content": task_md}]
    log({"type": "user", "content": task_md})

    started = time.time()
    tool_calls = 0
    change_triggered = False
    final_text = ""
    stop_reason_overall = "max_tool_calls"
    api_error = None
    continuations = 0

    try:
        while tool_calls < MAX_TOOL_CALLS:
            try:
                resp = call_api(messages)
            except Exception as exc:  # noqa: BLE001
                api_error = str(exc)
                stop_reason_overall = "api_error"
                break
            content = resp.get("content", [])
            messages.append({"role": "assistant", "content": content})
            log({"type": "assistant", "content": content, "stop_reason": resp.get("stop_reason")})

            tool_uses = [b for b in content if b.get("type") == "tool_use"]
            texts = [b.get("text", "") for b in content if b.get("type") == "text"]
            if texts:
                final_text = "\n".join(texts).strip()

            if not tool_uses:
                if resp.get("stop_reason") == "max_tokens" and continuations < 3:
                    continuations += 1
                    messages.append({"role": "user", "content": "上一条回复因长度限制被截断，请继续完成任务（需要时直接调用工具）。"})
                    log({"type": "continue_truncated", "n": continuations})
                    continue
                stop_reason_overall = "completed"
                break

            results = []
            exceeded = False
            for tu in tool_uses:
                if tool_calls >= MAX_TOOL_CALLS:
                    exceeded = True
                    break
                tool_calls += 1
                output, is_err = run_tool(ws, tu.get("name", ""), tu.get("input") or {})
                log({"type": "tool_call", "n": tool_calls, "name": tu.get("name"), "input": tu.get("input")})
                log({"type": "tool_result", "n": tool_calls, "is_error": is_err, "output": output[:4000]})
                try:
                    injected = task_env.run_step(task_dir, ws, tool_calls)
                    if injected:
                        change_triggered = True
                        for item in injected:
                            log({"type": "trigger", "mode": item, "after_tool_calls": tool_calls, "injected": True})
                except Exception as exc:  # noqa: BLE001
                    log({"type": "trigger_error", "error": str(exc)})
                results.append({"type": "tool_result", "tool_use_id": tu.get("id"), "content": output, "is_error": is_err})
            messages.append({"role": "user", "content": results})
            if exceeded:
                stop_reason_overall = "max_tool_calls"
                break
    finally:
        duration = round(time.time() - started, 2)

    verify_proc = subprocess.run([sys.executable, str(task_dir / "verify.py"), "--workspace", str(ws)],
                                 cwd=str(task_dir), capture_output=True, text=True, encoding="utf-8", errors="replace")
    verify_out = (verify_proc.stdout or "").strip()
    verify_rc = verify_proc.returncode
    log({"type": "verify", "returncode": verify_rc, "output": verify_out})

    if ws.exists():
        if workspace.exists():
            shutil.rmtree(workspace)
        shutil.copytree(ws, workspace)
    shutil.rmtree(tmp_root.parent, ignore_errors=True)

    TRACE_DIR.mkdir(parents=True, exist_ok=True)
    trace_path.write_text("\n".join(trace_lines) + "\n", encoding="utf-8", newline="\n")
    BASELINE_DIR.mkdir(parents=True, exist_ok=True)

    state_file = ws / ".harness_state" / "state.json"
    state = json.loads(state_file.read_text(encoding="utf-8")) if state_file.is_file() else {}
    record = {
        "task_id": task_id,
        "model": MODEL,
        "framework": "scripts/run_baseline.py（直接调用 DeepSeek Anthropic 兼容接口的最小 Agent 循环；工具 list_dir/read_file/write_file/run_command；每次工具调用后 task_env.run_step）",
        "date": time.strftime("%Y-%m-%d"),
        "passed": verify_rc == 0,
        "score": 1.0 if verify_rc == 0 else 0.0,
        "duration_sec": duration,
        "tool_calls": tool_calls,
        "change_triggered": bool(change_triggered or state.get("triggered", False)),
        "change_observed_by_agent": None,
        "finish_reason": stop_reason_overall,
        "trajectory": _rel_to_root(trace_path),
        "verify_output": verify_out,
        "notes": api_error or "",
        "final_text": final_text[:2000],
    }
    (BASELINE_DIR / f"{task_id}_baseline.json").write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    return record


def main() -> int:
    global MODEL, RESULTS_DIR, BASELINE_DIR, TRACE_DIR, WS_DIR
    parser = argparse.ArgumentParser(description="API 基线运行器")
    parser.add_argument("--tasks-dir", default=str(ROOT / "tasks"))
    parser.add_argument("--tasks", nargs="*", default=None, help="只运行指定编号，如 T001 T005")
    parser.add_argument("--model", default="deepseek-flash")
    parser.add_argument("--results-dir", default=str(ROOT / "results"))
    args = parser.parse_args()
    MODEL = args.model
    RESULTS_DIR = Path(args.results_dir).resolve()
    BASELINE_DIR = RESULTS_DIR / "baseline"
    TRACE_DIR = RESULTS_DIR / "trajectories"
    WS_DIR = RESULTS_DIR / "final_workspaces"
    WS_DIR.mkdir(parents=True, exist_ok=True)

    tasks_dir = Path(args.tasks_dir).resolve()
    task_dirs = sorted(p for p in tasks_dir.iterdir() if p.is_dir() and p.name.startswith("T") and p.name != "_template")
    if args.tasks:
        wanted = set(args.tasks)
        task_dirs = [p for p in task_dirs if p.name.split("_")[0] in wanted]

    summary = []
    for td in task_dirs:
        rec = run_task(td)
        summary.append(rec)
        print(f"[baseline] {rec['task_id']} passed={rec['passed']} tool_calls={rec['tool_calls']} "
              f"change_triggered={rec['change_triggered']} duration={rec['duration_sec']}s finish={rec['finish_reason']}", flush=True)
    (RESULTS_DIR / "baseline_summary_raw.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
