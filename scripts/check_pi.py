"""Regrade archived Pi outputs and reconcile tool events, without calling Pi."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.pi.protocol import classify, stages


def load(path):
    return json.loads(path.read_bytes())


def check(condition, error):
    if not condition:
        raise ValueError(error)


def passes(task, workspace):
    proc = subprocess.run([sys.executable, str(task/"verify.py"), "--workspace", str(workspace)],
                          capture_output=True, timeout=30, env={**os.environ, "PYTHONUTF8": "1"})
    check(proc.returncode in (0, 1), f"verifier error {proc.stderr!r}")
    check(b"Traceback (most recent call last)" not in proc.stderr, f"verifier crashed {proc.stderr!r}")
    return proc.returncode == 0


def check_tool_results(events, log, limit, reason):
    steps = [e for e in log if e["type"] == "step"]
    results = [e for e in events if e["type"] == "toolResult"]
    # Pi reports the denied request as a result, but the worker never ran it.
    if reason == "max_tool_calls" and len(results) > len(steps):
        extra = results.pop()
        check(len(steps) == limit and log[-1]["type"] == "budget_exhausted"
              and extra.get("isError") is True
              and extra.get("content") == [{"type": "text", "text": "Tool budget exhausted"}]
              and extra["toolCallId"] not in {s["id"] for s in steps}
              and any(c.get("type") == "toolCall" and c["id"] == extra["toolCallId"]
                      for e in events if e["type"] == "assistant" for c in e["content"]),
              "missing or inconsistent budget rejection")
    check([e["toolCallId"] for e in results] == [s["id"] for s in steps], "tool result mismatch")


def review(folder, task_dir=None):
    config = load(folder/"config.json")
    records = load(folder/"baseline_summary_raw.json")
    check(config["tasks"] == [r["task_id"] for r in records], "incomplete batch")
    for row in records:
        tid = row["task_id"]
        if task_dir or "task_dirs" not in config:
            task, = (task_dir or ROOT/"tasks").glob(tid+"_*")
        else:
            task = ROOT/config["task_dirs"][tid]
        meta = load(task/"meta.json")
        check(row == load(folder/"baseline"/f"{tid}_baseline.json"), "summary mismatch")
        check(meta["version"] == row["version"], "different task version")
        events = [json.loads(line) for line in (ROOT/row["trajectory"]).read_bytes().splitlines()]
        steps = [e for e in events if e["type"]=="step"]
        log = [json.loads(line) for line in (folder/"logs"/f"{tid}_steps.jsonl").read_bytes().splitlines()]
        check(steps == [e for e in log if e["type"]=="step"], "step log mismatch")
        check([s["n"] for s in steps] == list(range(1,row["tool_calls"]+1)), "step count")
        check_tool_results(events, log, config.get("max_tools"), row.get("finish_reason"))
        changes = [s["n"] for s in steps if s["injected"]]
        check(bool(changes) == row["change_triggered"], "inconsistent trigger flag")
        mode = meta["change"].get("trigger_mode","tool_calls")
        if mode == "tool_calls":
            threshold = meta["change"]["trigger_after_tool_calls"]
            check(changes == ([threshold] if len(steps)>=threshold else []), "trigger threshold")
        if mode == "staged":
            expected = [(n,f"stage{i}") for i,n in enumerate(meta["change"]["trigger_stages"],1)
                        if n <= len(steps)]
            check([(s["n"],stage) for s in steps for stage in s["injected"]] == expected, "stage timing")
        final = passes(task, folder/"final_workspaces"/tid)
        rc = events[-1]["returncode"]
        check(final == (rc == 0), "verdict mismatch")
        if config.get("protocol") == 2:
            injected = [v for step in steps for v in step["injected"]]
            check(injected == row["stages"] and rc == row["verify_rc"], "evidence mismatch")
            check(len(steps) <= config["max_tools"], "budget exceeded")
            outcome, score = classify(row["finish_reason"], rc, injected, stages(meta["change"]))
            check(outcome == row["outcome"] and score == row["passed"], "classification mismatch")
        else:
            check(final == row["passed"], "verdict mismatch")
        print(folder.name, tid, f"trigger={changes} final={final}", row.get("outcome",""))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runs", nargs="+")
    parser.add_argument("--tasks-dir",type=Path)
    args = parser.parse_args()
    for run in args.runs:
        review(ROOT/"results/pi"/run, args.tasks_dir.resolve() if args.tasks_dir else None)
