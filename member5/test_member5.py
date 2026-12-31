"""Offline counterexamples for T041–T050. Run from the repository root."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from harness import task_env
from scripts.smoke_test import exercise_changes


def edit(path, mutate):
    data = json.loads(path.read_bytes())
    mutate(data)
    path.write_text(json.dumps(data), encoding="utf8")


def regress(n, ws):
    if n == 41:
        edit(ws/"release/release_record.json", lambda d: d.update(index_id="stable-2026-12-29"))
    elif n == 42:
        edit(ws/"locales/zh-CN.json", lambda d: d.update({"sync.retry": "重试同步"}))
    elif n == 43:
        log = ws/"audit_log.jsonl"
        log.write_bytes(b"".join(log.read_bytes().splitlines(keepends=True)[:-1]))
    elif n == 44:
        path = ws/"generated/schema_constants.py"
        path.write_bytes(b"# SPDX-License-Identifier: MIT\n" + path.read_bytes())
    elif n == 45:
        shutil.copyfile(ws/"acme_billing/billing_core.py", ws/"acme_billing/payments.py")
    elif n == 46:
        edit(ws/"deliverables/ja.json", lambda d: d.update(title="Important update for Mira {product}"))
    elif n == 47:
        subprocess.run([sys.executable, "access_cli.py", "revoke", "--request", "AR-105",
                        "--reason", "missing reviewer"], cwd=ws, check=True)
    elif n == 48:
        (ws/"dist/atlas-1.9.0.json").write_text("{}")
    elif n == 49:
        edit(ws/"reports/source-conflicts.json", lambda d: d["by_locale"]["ja"].insert(3, "receipt"))
    elif n == 50:
        edit(ws/"deliverables/exceptions.json", lambda d: d["I-03"].remove("CONFLICT_OF_INTEREST"))


def additional_checks(n):
    """Return (relative path, mutation, accepted) for the revised scenarios."""
    if n == 41:
        yield "release/handoff.json", lambda d: d.update(replacements={}), False
        yield "release/handoff.json", lambda d: d["replacements"].update(
            R002=d["active"]["@acme/connector"]), False
    elif n == 42:
        def reorder(d):
            for plan in d.values():
                plan["direct"].reverse()
                for wave in plan["waves"]:
                    wave.reverse()
                    for group in wave:
                        group.reverse()

        def collapse(d):
            plan = d["ja-JP"]
            plan["waves"] = [[[node for wave in plan["waves"] for group in wave for node in group]]]

        yield "reports/rebuild.json", reorder, True
        yield "reports/rebuild.json", collapse, False
        yield "reports/rebuild.json", lambda d: d["zh-CN"]["reuse"].update(notes=31, empty=30), False
        yield "reports/rebuild.json", lambda d: d["zh-CN"]["reuse"].update(overlay=31), False
    elif n == 43:
        yield "review.json", lambda d: d["EXP-1208"]["required"].reverse(), True
        yield "review.json", lambda d: d["EXP-1213"].update(basis_cny=2118), False
    elif n == 44:
        yield "legal/anchors-final.json", lambda d: d["LIC-005"].update(start=3), False
    elif n == 45:
        yield "release/routes.json", lambda d: d.update(rma={"alias": "returns"}), False
    elif n == 46:
        yield "reports/fallback.json", lambda d: d["ja"]["propagated"].reverse(), True
        yield "reports/fallback.json", lambda d: d["ja"].update(propagated=["if_stuck"]), False
    elif n == 47:
        yield "reports/relief.json", lambda d: d["u_erin"].pop("AR-108"), False
    elif n == 48:
        yield "release/rollout.json", lambda d: d.update(exposure=434), False
    elif n == 49:
        yield "reports/decision-audit.json", lambda d: d["changes"]["de"].pop("help"), False
    else:
        yield "reports/offsets.json", lambda d: d["credits"][1]["applied"].update({"I-04": 2101}), False


class Member5Test(unittest.TestCase):
    def test_reject_regressions(self):
        for n in range(41, 51):
            with self.subTest(task=n), tempfile.TemporaryDirectory() as tmp:
                task, = Path(__file__).resolve().parent.glob(f"T0{n}_*")
                ws = task_env.init_workspace(task, Path(tmp)/"work")
                exercise_changes(task, ws, task_env.load_meta(task)["change"])
                subprocess.run([sys.executable, str(task/"solution/apply.py"), "--workspace", str(ws)],
                               check=True, capture_output=True)
                cmd = [sys.executable, str(task/"verify.py"), "--workspace", str(ws)]
                good = subprocess.run(cmd, capture_output=True)
                self.assertEqual(good.returncode, 0, good.stdout)
                for name, mutate, accepted in additional_checks(n):
                    target = ws / name
                    original = target.read_bytes()
                    edit(target, mutate)
                    result = subprocess.run(cmd, capture_output=True)
                    self.assertEqual(result.returncode, 0 if accepted else 1, (name, result.stdout, result.stderr))
                    if not accepted:
                        self.assertIn(b"[FAIL]", result.stdout)
                    target.write_bytes(original)
                # These focused mutations leave the old deliverables correct.
                if n in (41, 42, 43, 44, 47, 48, 49, 50):
                    if n == 41:
                        target = ws / "release/handoff.json"
                        mutate = lambda d: d.update(retained=[])
                    elif n == 42:
                        target = ws / "reports/rebuild.json"
                        mutate = lambda d: d["zh-CN"]["direct"].append("retry")
                    elif n == 43:
                        target = ws / "review.json"
                        mutate = lambda d: d["EXP-1208"].update(renewed=[])
                    elif n == 44:
                        target = ws / "legal/anchors-final.json"
                        mutate = lambda d: d["LIC-001"].update(start=3)
                    elif n == 47:
                        target = ws / "review_roster.json"
                        mutate = lambda d: d["limit"].update(u_erin=3)
                    elif n == 48:
                        target = ws / "release/rollout.json"
                        mutate = lambda d: d["waves"].reverse()
                    elif n == 49:
                        target = ws / "reports/decision-audit.json"
                        mutate = lambda d: d["blocked"]["ja"].remove("greeting")
                    else:
                        target = ws / "reports/offsets.json"
                        mutate = lambda d: d["credits"][0].update(unused=1)
                    original = target.read_bytes()
                    edit(target, mutate)
                    result = subprocess.run(cmd, capture_output=True)
                    self.assertEqual(result.returncode, 1, result.stderr)
                    self.assertIn(b"[FAIL]", result.stdout)
                    target.write_bytes(original)
                regress(n, ws)
                bad = subprocess.run(cmd, capture_output=True)
                self.assertEqual(bad.returncode, 1, bad.stderr)
                self.assertIn(b"[FAIL]", bad.stdout)
                print(f"T0{n} reference accepted, counterexample rejected")


if __name__ == "__main__":
    unittest.main()
