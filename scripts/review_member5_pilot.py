"""Recheck the member 5 pilot without an API call or modifying the recorded runs."""
from pathlib import Path
import argparse
import ast
import json
import shutil
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.check_pi import review


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--v1", action="store_true", help="regrade the first 10 archived tasks at 15984c6")
    args = parser.parse_args()
    runs = ROOT / "results/pi"
    original = ROOT / "results/analysis/m5-v2-original"

    # The first T046 used fixed thresholds. Reconstruct v2 in a temporary copy.
    with tempfile.TemporaryDirectory() as temp:
        group = Path(temp) / "member5"
        shutil.copytree(ROOT / "harness", Path(temp) / "harness")
        if args.v1:
            with zipfile.ZipFile(ROOT / "results/analysis/member5-v1-tasks.zip") as archive:
                archive.extractall(temp)
            for start in ("T041", "T046", "T050"):
                review(runs / ("ds-1231-140454-" + start), group)
            return
        with zipfile.ZipFile(ROOT / "results/analysis/member5-pilot-tasks.zip") as archive:
            archive.extractall(temp)
        review(runs / "m5-v2-pilot-T041", group)
        review(runs / "m5-v3-retest-T046", group)
        for snapshot in original.glob("T046_*"):
            shutil.copytree(snapshot, group / snapshot.name, dirs_exist_ok=True)
        review(runs / "m5-v2-pilot-T046", group)

    # Distinguish an actual prohibited import from a mention in comments.
    run = runs / "m5-v2-pilot-T041"
    path = run / "final_workspaces/T045/tests/test_billing.py"
    tree = ast.parse(path.read_bytes())
    imports = [node.lineno for node in ast.walk(tree) if isinstance(node, ast.Import)
               and any(a.name == "acme_billing.billing_v1" for a in node.names)]
    if not imports:
        raise ValueError("T045 old import not reproduced")
    print("T045 legacy import at lines", imports)

    rows = []
    for name in ["m5-v2-pilot-T041", "m5-v2-pilot-T046", "m5-v3-retest-T046"]:
        rows.extend(json.loads((runs/name/"baseline_summary_raw.json").read_bytes()))
    current = [r for r in rows if r["task_id"] != "T046" or r["version"] == 3]
    print("Latest versions:", len(current), "passed:", sum(r["passed"] is True for r in current))
    for group in [current, rows]:
        print("Runs:", len(group), "tools:", sum(r["tool_calls"] for r in group),
              "tokens:", sum(r["tokens"] for r in group))


if __name__ == "__main__":
    main()
