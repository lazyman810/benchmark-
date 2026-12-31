"""Regrade archived Pi outputs and reconcile tool events, without calling Pi."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def load(path):
    return json.loads(path.read_bytes())


def check(condition, error):
    if not condition:
        raise ValueError(error)


def passes(task, workspace):
    proc = subprocess.run([sys.executable, str(task/"verify.py"), "--workspace", str(workspace)],
                          capture_output=True, timeout=30)
    check(proc.returncode in (0, 1), f"verifier error {proc.stderr!r}")
    return proc.returncode == 0


def review(folder, task_dir):
    config = load(folder/"config.json")
    records = load(folder/"baseline_summary_raw.json")
    check(config["tasks"] == [r["task_id"] for r in records], "incomplete batch")
    for row in records:
        tid = row["task_id"]
        task, = task_dir.glob(tid+"_*")
        meta = load(task/"meta.json")
        check(row == load(folder/"baseline"/f"{tid}_baseline.json"), "summary mismatch")
        check(meta["version"] == row["version"], "different task version")
        events = [json.loads(line) for line in (ROOT/row["trajectory"]).read_bytes().splitlines()]
        steps = [e for e in events if e["type"]=="step"]
        log = [json.loads(line) for line in (folder/"logs"/f"{tid}_steps.jsonl").read_bytes().splitlines()]
        check(steps == [e for e in log if e["type"]=="step"], "step log mismatch")
        check([s["n"] for s in steps] == list(range(1,row["tool_calls"]+1)), "step count")
        check([e["toolCallId"] for e in events if e["type"]=="toolResult"] ==
              [s["id"] for s in steps], "tool result mismatch")
        changes = [s["n"] for s in steps if s["injected"]]
        check(bool(changes) == row["change_triggered"], "inconsistent trigger flag")
        if meta["change"].get("trigger_mode","tool_calls") == "tool_calls":
            threshold = meta["change"]["trigger_after_tool_calls"]
            check(changes == ([threshold] if len(steps)>=threshold else []), "trigger threshold")
        final = passes(task, folder/"final_workspaces"/tid)
        check(final == row["passed"] == (events[-1]["returncode"] == 0), "verdict mismatch")
        print(folder.name, tid, f"trigger={changes} final={final}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runs", nargs="+")
    parser.add_argument("--tasks-dir",type=Path,default=ROOT/"tasks")
    args = parser.parse_args()
    for run in args.runs:
        review(ROOT/"results/pi"/run, args.tasks_dir.resolve())
