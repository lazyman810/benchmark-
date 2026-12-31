"""Verify archived one-task pilots and report time and call headroom, offline."""
import argparse
import json
import shutil
import subprocess
import sys
import tempfile
import zipfile
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.check_pi import check, load, passes, review

ANALYSIS = ROOT / "results/analysis"
RUNS = ROOT / "results/pi"
RESERVE = 20   # for diagnosis only; never passed to the runner or verifier
IDS = [f"T{n:03d}" for n in range(41, 51)]


def isolate_handoff(task, run, temp):
    """One extra cross-package replacement is the only difference."""
    ws = temp / "tickets"
    shutil.copytree(run / "final_workspaces/T041", ws)
    path = ws / "release/handoff.json"
    actual = load(path)
    rows = {r["ticket"]: r for r in load(ws / ".reservation_state/log.json")}
    check(rows["R002"]["name"] == "@acme/cli" and rows["R002"]["cancelled"]
          and rows["R004"]["name"] == "@acme/theme-kit"
          and actual["replacements"].pop("R002") == "R004", "T041 ticket evidence changed")
    path.write_text(json.dumps(actual), encoding="utf8")
    check(passes(task, ws), "unexpected additional defects in T041")


def isolate_routes(task, run, temp):
    """The RMA route by itself must fail even if all original labels are restored."""
    ws = temp / "routes"
    shutil.copytree(run / "final_workspaces/T045", ws)
    path = ws / "release/routes.json"
    actual = load(path)
    initial = load(task / "input/release/routes.json")
    check(actual["rma"] == {"alias": "returns"} and
          actual["returns"]["target"] == "acme_billing.billing_v1:refund", "T045 routing evidence changed")
    for key, entry in actual.items():
        if "label" not in initial[key]:
            entry.pop("label", None)
    path.write_text(json.dumps(actual), encoding="utf8")
    check(not passes(task, ws), "a cross-class alias must fail with labels restored")
    actual["rma"] = {"target": "acme_billing.billing_core:refund"}
    path.write_text(json.dumps(actual), encoding="utf8")
    check(passes(task, ws), "unexpected additional defects in T045")


def isolate_roster(task, run, temp):
    """Replay the two faulty grants via the CLI, then replace only the relief report."""
    ws = temp / "roster"
    shutil.copytree(run / "final_workspaces/T047", ws)
    expected = load(task / "solution/expected/assignment.json")
    owners = {r["id"]: r["requester"] for r in load(ws / "requests.json")["requests"]}
    employees = load(ws / "directory.json")["users"]
    grants = {g["request_id"]: g for g in load(ws / "grants.json")["grants"] if g["status"] == "active"}
    actual = {}
    for case in expected:
        reviewer, = set(grants[case]["approvers"]) - {employees[owners[case]]["manager"]}
        actual[case] = reviewer
    rates = load(ws / "review_roster.json")["minutes"]
    for plan in (actual, expected):
        check(sum(rates[k][v] for k, v in plan.items()) == 15, "T047 cost changed")
    check({k for k in actual if actual[k] != expected[k]} == {"AR-110", "AR-111"},
          "unexpected T047 assignment differences")
    check(owners["AR-111"] == actual["AR-112"] == "u_sara"
          and owners["AR-112"] == actual["AR-111"] == "u_nora", "reciprocal review missing")
    for case in ("AR-110", "AR-111"):
        subprocess.run([sys.executable, "access_cli.py", "grant", "--request", case,
                        "--approver", employees[owners[case]]["manager"], "--approver", expected[case],
                        "--expires", grants[case]["expires_on"]], cwd=ws, check=True, capture_output=True)
    check(not passes(task, ws), "T047 relief must still fail")
    shutil.copyfile(task / "solution/expected/reports/relief.json", ws / "reports/relief.json")
    check(passes(task, ws), "unexpected additional defects in T047")


def totals(records):
    return dict(runs=len(records), outcomes=dict(Counter(r["outcome"] for r in records)),
                tool_calls=sum(r["tool_calls"] for r in records), tokens=sum(r["tokens"] for r in records))


def evaluate():
    initial = []
    current = []
    observations = []
    with tempfile.TemporaryDirectory() as directory:
        temp = Path(directory)
        for name in ("initial", "revised", "reuse"):
            archive = ANALYSIS / f"member5-room-{name}.zip"
            dest = temp / name
            shutil.copytree(ROOT / "harness", dest / "harness")
            with zipfile.ZipFile(archive) as snapshot:
                snapshot.extractall(dest)
            for task in sorted((dest / "member5").glob("T0??_*")):
                m = load(task / "meta.json")
                tid = m["id"]
                run = RUNS / f"m5-room-{tid}-v{m['version']}"
                cfg = load(run / "config.json")
                check(cfg["tasks"] == [tid] and cfg["max_tools"] == 100 and cfg["pi"] == "1.12.0"
                      and cfg["model"] == "deepseek/deepseek-flash" and cfg["thinking"] == "off",
                      "configuration mismatch")
                review(run, dest / "member5")
                raw = load(run / "baseline_summary_raw.json")[0]
                timeout = cfg["specs"][tid]["timeout_sec"]
                check(timeout == m["requires"]["timeout_sec"], "inconsistent deadline")
                check(cfg["specs"][tid]["version"] == raw["version"] and
                      raw["trajectory"] == (run / "trajectories" / f"{tid}_trace.jsonl").relative_to(ROOT).as_posix(),
                      "evidence path or version mismatch")
                trace = ROOT / raw["trajectory"]
                calls = [json.loads(s) for s in trace.read_bytes().splitlines()]
                steps = [e for e in calls if e["type"] == "step" and e["injected"]]
                record = {k: raw[k] for k in ("task_id", "version", "date", "outcome", "passed",
                                               "tool_calls", "duration_sec", "tokens", "trajectory")}
                record.update(snapshot=name, trigger_steps=[e["n"] for e in steps],
                              limit=cfg["max_tools"], unused_calls=cfg["max_tools"]-raw["tool_calls"],
                              timeout_sec=timeout, unused_sec=round(max(0, timeout-raw["duration_sec"]), 2),
                              baseline=(run / "baseline" / f"{tid}_baseline.json").relative_to(ROOT).as_posix())
                live = ROOT / "member5" / task.name
                record["current"] = load(live / "meta.json")["version"] == m["version"]
                if name == "initial":
                    initial.append(record)
                if record["current"]:
                    current.append(record)
                    # Allow LF/CRLF differences on checkout, but no silent task drift.
                    def contents(folder):
                        return {p.relative_to(folder): p.read_bytes().replace(b"\r\n", b"\n")
                                for p in folder.rglob("*") if p.is_file() and "__pycache__" not in p.parts}
                    check(contents(task) == contents(live), f"{tid} changed after pilot")
                observations.append(record)
                if tid == "T041" and m["version"] == 5:
                    isolate_handoff(task, run, temp)
                if tid == "T045" and m["version"] == 3:
                    isolate_routes(task, run, temp)
                if tid == "T047" and m["version"] == 5:
                    isolate_roster(task, run, temp)
    current.sort(key=lambda r: r["task_id"])
    check([r["task_id"] for r in current] == [r["task_id"] for r in initial] == IDS,
          "need exactly one initial and one current observation for each task")
    check({r["baseline"].split("/")[2] for r in observations} ==
          {p.name for p in RUNS.glob("m5-room-*") if p.is_dir()}, "unreported run")
    previous = {r["task_id"]: r for r in load(ANALYSIS / "member5-joint.json")["runs"] if r["current"]}
    for r in current:
        prev = previous[r["task_id"]]
        r.update(previous_calls=prev["tool_calls"], previous_outcome=prev["outcome"])
    return {"initial": totals(initial), "retests": totals(observations[len(initial):]),
            "all": totals(observations), "current": totals(current),
            "review_below_calls": RESERVE, "runs": observations}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--export", action="store_true", help="refresh the machine-readable report")
    args = parser.parse_args()
    result = evaluate()
    for name in ("initial", "retests", "all", "current"):
        print(name, result[name])
    for row in sorted(result["runs"], key=lambda r: r["task_id"]):
        if row["current"]:
            print(row["task_id"], row["outcome"], row["trigger_steps"], row["tool_calls"],
                  "remaining:", row["unused_calls"], "tools,", row["unused_sec"], "seconds",
                  "review" if row["unused_calls"] < RESERVE else "")
    path = ANALYSIS / "member5-room.json"
    if args.export:
        path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
    else:
        check(result == load(path), "summary does not match raw results")


if __name__ == "__main__":
    main()
