"""Run trusted benchmark tasks through Pi with isolated Python tools.

From the repository root, using a configured Pi CLI (tested on 1.12.0):
    npm ci --prefix scripts/pi --ignore-scripts
    python -m pip install --target tmp/pi-wasi/packages --only-binary=:all: wasmtime==51.0.0
    python scripts/test_pi.py
    python scripts/run_pi.py --tasks-dir member1 --run trial --tasks T001
    python scripts/check_pi.py --tasks-dir member1 trial

A run contacts the configured provider and writes results/pi/<run>.
Only model-generated code runs in WASI. Task triggers and verifiers run on the host.
"""
import argparse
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
from scripts.pi.worker import SERVICES, WASM, RUNTIME

EXT = ROOT / "scripts/pi"
SYSTEM = """你是一个在本地工作区中独立完成任务的智能体。所有操作限于工作区。
可用工具 list_dir、read_file、write_file、run_python。每次工具调用都应推进任务，不要空转轮询。
留意文件、通知和规则变化，按最新要求调整计划，交付前复核。最多可用 30 次工具调用。
完成后用一两句话总结，不再调用工具。"""
LIMIT = 30


def cli():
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


def run(task, out, model, version):
    meta = task_env.load_meta(task)
    tid = meta["id"]
    timeout = meta["requires"]["timeout_sec"]
    work = task_env.init_workspace(task, out / "final_workspaces" / tid, clean=False)
    steps = out / "logs" / (tid + "_steps.jsonl")
    trace = out / "trajectories" / (tid + "_trace.jsonl")
    services = [s for s in SERVICES if (task/"input"/s).is_file()]
    env = dict(os.environ, BENCH_SERVICES=json.dumps(services),
               BENCH_WORK=str(work), BENCH_TASK=str(task), BENCH_LIMIT=str(LIMIT),
               BENCH_LOG=str(steps), BENCH_PY=sys.executable, BENCH_ROOT=str(ROOT),
               BENCH_WORKER=str(EXT / "worker.py"), PYTHONUTF8="1")
    cmd = cli() + ["--offline", "--no-approve", "--no-session", "--no-context-files",
                   "--no-extensions", "--no-skills", "--no-prompt-templates", "--no-mcp",
                   "--no-builtin-tools", "-e", str(EXT / "benchmark.ts"), "--thinking", "off",
                   "--mode", "json", "-p", "--model", model, "--system-prompt", SYSTEM]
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
    triggered = any(e["injected"] for e in calls.values())
    reason = last.get("stopReason","missing_response")
    if rc == -1:
        reason = "timeout"
    elif any(e["type"] == "worker_error" for e in events):
        reason = "worker_error"
    elif any(e["type"] == "budget_exhausted" for e in events):
        reason = "max_tool_calls"
    elif rc or reason == "error":
        reason = "api_error"
    verify = subprocess.run([sys.executable, str(task/"verify.py"), "--workspace", str(work)],
                            capture_output=True, encoding="utf8", errors="replace", env=env, timeout=30)
    verdict = verify.stdout.strip()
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
    rows.append(dict(type="verify",returncode=verify.returncode,output=verdict))
    trace.write_text("".join(json.dumps(row,ensure_ascii=False)+"\n" for row in rows),encoding="utf8")
    valid = reason in ("stop","max_tool_calls","timeout") and verify.returncode in (0,1) and bool(assistants)
    record = dict(task_id=tid,version=meta["version"],model=last.get("model",model),
                  framework=f"Pi {version}", date=dt.date.today().isoformat(),
                  duration_sec=round(time.monotonic()-start,2),tool_calls=len(calls),
                  change_triggered=triggered,change_observed_by_agent=None,finish_reason=reason,
                  passed=verify.returncode==0 if valid else None,
                  score=float(verify.returncode==0) if valid else None,verify_output=verdict,
                  trajectory=trace.relative_to(ROOT).as_posix(),
                  tokens=sum(m.get("usage",{}).get("totalTokens",0) for m in assistants))
    save(out / "baseline" / (tid+"_baseline.json"),record)
    print(tid,reason,len(calls),"triggered",triggered,"passed",record["passed"],flush=True)
    if not valid:
        error = re.sub(r"sk-[a-zA-Z0-9_-]+","[redacted]",last.get("errorMessage",""))
        print(error[:400], flush=True)
    return record


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--tasks",nargs="+",required=True)
    p.add_argument("--tasks-dir",type=Path,default=ROOT/"tasks")
    p.add_argument("--model",default="deepseek/deepseek-flash")
    p.add_argument("--run",required=True)
    args = p.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9_-]+",args.run):
        p.error("invalid run name")
    if not WASM.is_file() or not (RUNTIME / "packages/wasmtime").is_dir():
        p.error("missing Python WASI runtime")
    version = subprocess.check_output(cli()+["--version"],text=True).strip()
    tasks = []
    for tid in args.tasks:
        if not re.fullmatch(r"T[0-9]{3}",tid):
            p.error("invalid task ID")
        task, = args.tasks_dir.resolve().glob(tid+"_*")
        if task_env.load_meta(task)["id"] != tid or task in tasks:
            p.error("duplicate or inconsistent task ID")
        tasks.append(task)
    out = ROOT / "results/pi" / args.run
    out.mkdir(parents=True,exist_ok=False)
    for sub in ["baseline","trajectories","logs","final_workspaces"]:
        (out/sub).mkdir()
    save(out/"config.json",dict(pi=version,model=args.model,thinking="off",max_tools=LIMIT,
         services={d.name:[s for s in SERVICES if (d/"input"/s).is_file()] for d in tasks},
         tasks=args.tasks,system=SYSTEM,tools=["list_dir","read_file","write_file","run_python"]))
    summary = []
    for task in tasks:
        summary.append(run(task,out,args.model,version))
        save(out/"baseline_summary_raw.json",summary)
        if summary[-1]["passed"] is None:
            return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
