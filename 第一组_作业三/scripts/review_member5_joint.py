"""Regrade the four Pi batches and isolate the three documented errors offline."""
import argparse
import json
import shutil
import sys
import tempfile
import zipfile
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.check_pi import check, load, passes, review

RUNS = ROOT / "results/pi"
INITIAL = ["m5-joint-T047", "m5-joint-T048"]
REVISED = ["m5-followup-T041", "m5-followup-T044"]


def read_batch(batch):
    records = []
    for name in batch:
        for r in json.loads((RUNS/name/"baseline_summary_raw.json").read_bytes()):
            events = [json.loads(s) for s in (ROOT/r["trajectory"]).read_bytes().splitlines()]
            changes = [s["n"] for s in events if s["type"] == "step" and s["injected"]]
            records.append({**r, "trigger_steps":changes, "batch":name})
    return records


def latest():
    rows = read_batch(INITIAL+REVISED)
    selected = {}
    # Keep the historical report reproducible after later task revisions.
    frozen = {}
    for archive in ("m5-joint-original.zip", "m5-followup-tasks.zip"):
        with zipfile.ZipFile(ROOT / "results/analysis" / archive) as snap:
            for name in snap.namelist():
                if name.endswith("/meta.json"):
                    meta = json.loads(snap.read(name))
                    frozen[meta["id"]] = meta["version"]
    for r in rows:
        if r["version"] == frozen[r["task_id"]]:
            if r["task_id"] in selected:
                raise ValueError("More than one observation for a current task")
            selected[r["task_id"]] = r
    if sorted(selected) != [f"T0{n}" for n in range(41,51)]:
        raise ValueError("Missing current task")
    return [selected[k] for k in sorted(selected)]


def check_cases(rows, temp, tasks):
    """Modify only scratch copies. Treat the model's Python snippets as text."""
    by_id = {r["task_id"]: r for r in rows}
    for tid in ("T042", "T049"):
        row = by_id[tid]
        task = tasks[tid]
        ws = temp / tid
        shutil.copytree(RUNS / row["batch"] / "final_workspaces" / tid, ws)
        check(row["outcome"] == "task_failed" and not passes(task, ws), tid + " original verdict")
        gold = task / "solution/expected"
        if tid == "T042":
            path = Path("reports/rebuild.json")
            actual, expected = load(ws / path), load(gold / path)
            for locale, target in expected.items():
                check(len(actual[locale]["waves"]) == 1 and len(target["waves"]) == 5, "wave count")
                actual[locale]["waves"] = target["waves"]
            (ws / path).write_text(json.dumps(actual), encoding="utf-8")
        else:
            path = Path("reports/decision-audit.json")
            shutil.copyfile(gold / path, ws / path)
            check(not passes(task, ws), "T049 incorrectly accepted untranslated catalogs")
            source = load(ws / "source/en.json")["strings"]
            for locale, key in [("de", "help"), ("ja", "receipt")]:
                catalog = ws / "deliverables" / (locale + ".json")
                actual = load(catalog)
                tm = load(ws / "memory" / (locale + ".json"))[key]
                check(actual[key] == source[key] == tm["source_snapshot"] and tm["status"] == "approved",
                      "unexpected translation fallback")
                actual[key] = tm["text"]
                catalog.write_text(json.dumps(actual), encoding="utf-8")
        check(passes(task, ws), tid + " has additional failures")
        print(tid, "isolated changes verified in scratch copy")

    row = by_id["T048"]
    events = [json.loads(line) for line in (ROOT / row["trajectory"]).read_bytes().splitlines()]
    step, = [e for e in events if e["type"] == "step" and e["n"] == 91]
    result, = [e for e in events if e["type"] == "toolResult" and e["toolCallId"] == step["id"]]
    output = result["content"][0]["text"]
    task = tasks["T048"]
    plan = load(task / "solution/expected/release/rollout.json")
    check(row["outcome"] == "timeout" and row["passed"] is None, "T048 timeout classification")
    check(f"opt exposure {plan['exposure']}" in output.splitlines(), "T048 exposure")
    for i, wave in enumerate(plan["waves"], 1):
        check(f"{i} {wave}" in output.splitlines(), "T048 computed schedule")
    check("AssertionError: ('ledger-east', 'api-east', 4, 2)" in output, "T048 assertion")
    print("T048 computed reference schedule, then assertion failed. Verdict remains timeout.")


def summarize(rows):
    return {
        "runs": len(rows),
        "outcomes": dict(Counter(r["outcome"] for r in rows)),
        "tool_calls": sum(r["tool_calls"] for r in rows),
        "tokens": sum(r["tokens"] for r in rows),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--export", action="store_true", help="refresh results/analysis/member5-joint.json")
    args = parser.parse_args()
    current = latest()
    with tempfile.TemporaryDirectory() as temp:
        tasks = {}
        # Keep the exact line endings of read-only inputs for byte-wise checks.
        for archive, batches in [("m5-joint-original.zip", INITIAL), ("m5-followup-tasks.zip", REVISED)]:
            dest = Path(temp) / Path(archive).stem
            shutil.copytree(ROOT / "harness", dest / "harness")
            with zipfile.ZipFile(ROOT / "results/analysis" / archive) as snapshot:
                snapshot.extractall(dest)
            tasks.update({p.name.split("_")[0]: p for p in (dest / "member5").glob("T0??_*")})
            for name in batches:
                review(RUNS / name, dest / "member5")
        check_cases(current, Path(temp), tasks)
    first, retests = read_batch(INITIAL), read_batch(REVISED)
    groups = {"first": first, "retests": retests, "all_runs": first + retests, "current": current}
    stats = {label: summarize(rows) for label, rows in groups.items()}
    for label, totals in stats.items():
        print(label, totals)
    for row in current:
        print(row["task_id"], row["version"], row["trigger_steps"], row["outcome"], row["tool_calls"])
    if args.export:
        keys = ("task_id", "version", "date", "model", "framework", "batch", "trigger_steps", "outcome",
                "passed", "tool_calls", "duration_sec", "tokens", "trajectory")
        report = {"summary": stats, "runs": [{k: r[k] for k in keys} | {"current": r in current}
                                              for r in first + retests]}
        (ROOT / "results/analysis/member5-joint.json").write_text(
            json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
