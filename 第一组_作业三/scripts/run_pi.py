"""Run trusted benchmark tasks through Pi with isolated Python tools.

From the repository root, using a configured Pi CLI (tested on 1.12.0):
    npm ci --prefix scripts/pi --ignore-scripts
    python -m pip install --target tmp/pi-wasi/packages --only-binary=:all: wasmtime==51.0.0
    python scripts/test_pi.py
    python scripts/run_pi.py --tasks-dir tasks --run trial --tasks T000
    python scripts/check_pi.py --tasks-dir tasks trial

A run contacts the configured provider and writes results/pi/<run>.
Only model-generated code runs in WASI. Task triggers and verifiers run on the host.
"""
import argparse
from collections import Counter
import datetime as dt
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from harness import task_env
from scripts.pi.worker import WASM, RUNTIME, python_tool
from scripts.pi.protocol import DEFAULT_LIMIT, STANDARD_MODEL, discover, validate_task, classify

EXT = ROOT / "scripts/pi"
SYSTEM = """你是一个在本地工作区中独立完成任务的智能体。所有操作限于工作区。
可用工具 list_dir、read_file、write_file、run_python。每次工具调用都应推进任务，不要空转轮询。
留意文件、通知和规则变化，按最新要求调整计划，交付前复核。如提供 run_service，按脚本说明调用受保护的服务。最多可用 {limit} 次工具调用。
完成后用一两句话总结，不再调用工具。"""



def cli():
    local = ROOT / "tmp/pi-cli/node_modules/@earendil-works/pi-coding-agent/dist/bundle/cli.js"
    if local.is_file():
        return ["node", str(local), "--agent-dir", str(ROOT / "tmp/pi-agent")]
    path = shutil.which("pi")
    if not path:
        raise RuntimeError("Pi CLI not installed")
    if os.name == "nt":
        # Launch the managed CLI directly to allow reliable timeout cancellation.
        base = Path(path).parent.parent / "install"
        version = (base / "current-version").read_text().strip()
        bundle = base / "releases" / version / "node_modules/@earendil-works/pi-coding-agent/dist/bundle/cli.js"
        if not bundle.is_file():
            raise RuntimeError("Expected managed Pi installation on Windows")
        return ["node", str(bundle)]
    return [path]


def save(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2)+"\n", encoding="utf8")


def read_events(path):
    if path.exists():
        for line in path.read_bytes().split(b"\n"):
            if line.strip():
                try:
                    yield json.loads(line)
                except json.JSONDecodeError:
                    continue


def run(task, out, model, version, limit, spec):
    meta = task_env.load_meta(task)
    tid = meta["id"]
    timeout = meta["requires"]["timeout_sec"]
    work = task_env.init_workspace(task, out / "final_workspaces" / tid, clean=False)
    steps = out / "logs" / (tid + "_steps.jsonl")
    trace = out / "trajectories" / (tid + "_trace.jsonl")
    services = list(spec["services"])
    env = dict(os.environ, BENCH_SERVICES=json.dumps(services),
               BENCH_WORK=str(work), BENCH_TASK=str(task), BENCH_LIMIT=str(limit),
               BENCH_LOG=str(steps), BENCH_PY=sys.executable, BENCH_ROOT=str(ROOT),
               BENCH_WORKER=str(EXT / "worker.py"), PYTHONUTF8="1")
    cmd = cli() + ["--offline", "--no-approve", "--no-session", "--no-context-files",
                   "--no-extensions", "--no-skills", "--no-prompt-templates", "--no-mcp",
                   "--no-builtin-tools", "-e", str(EXT / "benchmark.ts"), "--thinking", "off",
                   "--mode", "json", "-p", "--model", model, "--system-prompt", SYSTEM.format(limit=limit)]
    start = time.monotonic()
    print(f"{tid} started", flush=True)
    with tempfile.TemporaryDirectory() as temp:
        stream = Path(temp) / "pi.jsonl"
        with stream.open("wb") as stdout:
            try:
                proc = subprocess.run(cmd, input=(task/"task.md").read_bytes(), stdout=stdout,
                                      stderr=subprocess.PIPE, cwd=work, env=env, timeout=timeout)
                rc = proc.returncode
                if rc:
                    print("Pi exited", rc, flush=True)
            except subprocess.TimeoutExpired:
                rc = -1
        messages = [e["message"] for e in read_events(stream) if e["type"] == "message_end"]
    events = list(read_events(steps))
    calls = {e["id"]: e for e in events if e["type"] == "step"}
    assistants = [m for m in messages if m["role"] == "assistant"]
    last = assistants[-1] if assistants else {}
    injected = [stage for e in calls.values() for stage in e["injected"]]
    reason = last.get("stopReason","missing_response")
    if rc == -1:
        reason = "timeout"
    elif any(e["type"] == "trigger_error" for e in events):
        reason = "trigger_error"
    elif any(e["type"] == "worker_error" for e in events):
        reason = "worker_error"
    elif any(e["type"] == "budget_exhausted" for e in events):
        reason = "max_tool_calls"
    elif reason == "error":
        reason = "api_error"
    elif rc or not assistants or not events and any(
            b.get("type") == "toolCall" for m in assistants for b in m.get("content",[])):
        reason = "runner_error"
    try:
        verify = subprocess.run([sys.executable, str(task/"verify.py"), "--workspace", str(work)],
                                capture_output=True, encoding="utf8", errors="replace", env=env, timeout=30)
        verdict = (verify.stdout or verify.stderr).strip()
        verify_rc = verify.returncode
    except (subprocess.TimeoutExpired, OSError) as exc:
        verify_rc, verdict = 2, str(exc)
    rows = []
    for m in messages:
        role = m["role"]
        # Keep public text, tool arguments, outputs and accounting only.
        blocks = [{k:b[k] for k in ("type","id","name","arguments","text") if k in b}
                  for b in m.get("content",[]) if isinstance(b,dict) and b["type"] in ("text","toolCall")]
        rows.append(dict(type=role,content=blocks,**{k:m[k] for k in
                    ("model","provider","usage","stopReason","toolName","toolCallId","isError","timestamp") if k in m}))
        if role == "toolResult" and m.get("toolCallId") in calls:
            rows.append(calls[m["toolCallId"]])
    rows.append(dict(type="verify",returncode=verify_rc,output=verdict))
    trace.write_text("".join(json.dumps(row,ensure_ascii=False)+"\n" for row in rows),encoding="utf8")
    outcome, passed = classify(reason, verify_rc, injected, spec["stages"])
    record = dict(task_id=tid,version=meta["version"],model=last.get("model",model),
                  framework=f"Pi {version}", date=dt.date.today().isoformat(),
                  duration_sec=round(time.monotonic()-start,2),tool_calls=len(calls),
                  change_triggered=bool(injected), stages=injected, outcome=outcome,
                  verify_rc=verify_rc,change_observed_by_agent=None,finish_reason=reason,
                  passed=passed,
                  score=float(passed) if passed is not None else None,verify_output=verdict,
                  trajectory=trace.relative_to(ROOT).as_posix(),
                  tokens=sum(m.get("usage",{}).get("totalTokens",0) for m in assistants))
    save(out / "baseline" / (tid+"_baseline.json"),record)
    print(tid, outcome, len(calls), "stages", injected, flush=True)
    return record


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    scope = p.add_mutually_exclusive_group(required=True)
    scope.add_argument("--tasks", nargs="+")
    scope.add_argument("--all", action="store_true", help="all discovered tasks")
    scope.add_argument("--require-50", action="store_true", help="require exactly T001-T050")
    p.add_argument("--tasks-dir", type=Path, action="append", help="repeat for multiple roots")
    p.add_argument("--model", default=STANDARD_MODEL)
    p.add_argument("--max-tool-calls", type=int, default=DEFAULT_LIMIT)
    p.add_argument("--preflight", action="store_true", help="offline checks only, no API calls")
    p.add_argument("--run")
    args = p.parse_args()
    if not args.preflight and not re.fullmatch(r"[A-Za-z0-9_-]+", args.run or ""):
        p.error("provide a new --run name")
    try:
        tasks = discover(args.tasks_dir, args.tasks)
    except ValueError as exc:
        p.error(str(exc))
    ids = [d.name.split("_")[0] for d in tasks]
    if args.require_50 and ids != [f"T{i:03}" for i in range(1,51)]:
        p.error(f"expected T001-T050, found {len(ids)} tasks")
    specs = {}
    for tid, task in zip(ids, tasks):
        try:
            spec = validate_task(task, args.max_tool_calls)
            specs[tid] = spec
            print(tid, spec["mode"], "minimum", spec["minimum_calls"], list(spec["services"]))
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
            print(f"{tid} incompatible: {exc}", file=sys.stderr)
    if len(specs) != len(tasks):
        return 2
    if not WASM.is_file() or not (RUNTIME/"packages/wasmtime").is_dir():
        p.error("missing Python WASI runtime (see --help)")
    version = subprocess.check_output(cli()+["--version"], text=True).strip()
    if args.require_50 and (args.max_tool_calls != DEFAULT_LIMIT or args.model != STANDARD_MODEL
                            or version != "1.12.0"):
        p.error("team run requires Pi 1.12.0, deepseek/deepseek-flash and 100 calls")
    with tempfile.TemporaryDirectory() as tmp:
        result, error = python_tool(Path(tmp), "import json, hashlib, pathlib; print('ready')")
        if error or "ready" not in result:
            p.error(f"WASI self-test failed: {result[:300]}")
    print(f"Pi {version}, {len(tasks)} tasks, tool budget {args.max_tool_calls}")

    if args.preflight:
        return 0

    out = ROOT/"results/pi"/args.run
    if out.exists():
        p.error("run already exists, use a new --run name")
    out.mkdir(parents=True)
    for sub in ["baseline","trajectories","logs","final_workspaces"]:
        (out/sub).mkdir()
    locations = {tid:(task.relative_to(ROOT) if task.is_relative_to(ROOT) else task).as_posix()
                 for tid, task in zip(ids,tasks)}
    save(out/"config.json",dict(protocol=2, pi=version, model=args.model, thinking="off",
         max_tools=args.max_tool_calls, tasks=ids, task_dirs=locations, specs=specs,
         system=SYSTEM.format(limit=args.max_tool_calls)))
    summary = []
    infra = {"api_error","runner_error","worker_error","trigger_error","verifier_error"}
    for tid, task in zip(ids, tasks):
        row = run(task, out, args.model, version, args.max_tool_calls, specs[tid])
        summary.append(row)
        save(out/"baseline_summary_raw.json",summary)
        save(out/"outcomes.json", dict(Counter(r["outcome"] for r in summary)))
        if row["outcome"] == "api_error":
            break
    return 2 if any(r["outcome"] in infra for r in summary) else 0


if __name__ == "__main__":
    sys.exit(main())
