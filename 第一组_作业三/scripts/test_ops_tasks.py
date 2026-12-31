"""Regression tests for T021–T030. Run python scripts/test_ops_tasks.py."""
import json
import runpy
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from harness import task_env
from harness.constraints import snapshot

# Each mutation damages one semantic property of an otherwise valid submission.
MUTATIONS = {
    21: ("routes.json", lambda x: x["free"].update(b=99)),
    22: ("lock.json", lambda x: x.reverse()),
    23: ("rotation.json", lambda x: x["delete"].reverse()),
    24: ("recovery.json", lambda x: x["commands"].pop(0)),
    25: ("batch.json", lambda x: x["entries"].append(x["entries"][0])),
    26: ("edge.json", lambda x: x["install"].reverse()),
    27: ("usage.json", lambda x: x.update(north=0)),
    28: ("schedule.json", lambda x: x["start"].update(a=0)),
    29: ("transaction.json", lambda x: x["rollback"].reverse()),
    30: ("report.json", lambda x: x["missing"].clear()),
}


class OperationsTest(unittest.TestCase):
    def run_task(self, task, root, script, expected):
        proc = subprocess.run(
            [sys.executable, str(task / script), "--workspace", str(root)],
            capture_output=True, timeout=20,
        )
        self.assertEqual(proc.returncode, expected, (proc.stdout, proc.stderr))

    def test_progress_and_reference_at_every_revision(self):
        for number in MUTATIONS:
            with self.subTest(number=number), tempfile.TemporaryDirectory() as tmp:
                task, = (ROOT / "tasks").glob(f"T{number:03}_*")
                root = task_env.init_workspace(task, Path(tmp) / "work")
                check = runpy.run_path(str(task / "verify.py"))["check"]
                stages = task_env.load_meta(task)["change"]["progress_stages"]
                inventory = json.loads((root / "inventory.json").read_bytes())
                # Reading or spending the old call budget never publishes a policy.
                self.assertEqual(task_env.run_step(task, root, 10), [])
                for index, stage in enumerate(stages):
                    current = json.loads((root / "live.json").read_bytes())
                    self.run_task(task, root, "solution/apply.py", 0)
                    check(root, inventory, current)
                    self.assertEqual(task_env.run_step(task, root, 11+index*2), [f"stage{stage}"])
                    policy = "event.json" if stage == stages[-1] else "interim.json"
                    self.assertEqual((root / "live.json").read_bytes(), (task / policy).read_bytes())
                    self.assertEqual(task_env.run_step(task, root, 12+index*2), [])
                    with self.assertRaises((ValueError, KeyError, OSError, IndexError)):
                        check(root, inventory, json.loads((task / policy).read_bytes()))
                self.run_task(task, root, "solution/apply.py", 0)
                self.assertEqual(task_env.run_step(task, root, 20), [])
                self.run_task(task, root, "verify.py", 0)

    def test_partial_barrier_and_repair(self):
        # Observed failure: the db/queue barrier was respected, but search
        # opened before ledger's probes. Both open orders are legal after probes.
        task, = (ROOT / "tasks").glob("T024_*")
        with tempfile.TemporaryDirectory() as tmp:
            root = task_env.init_workspace(task, Path(tmp) / "work")
            self.run_task(task, root, "trigger.py", 0)
            self.run_task(task, root, "solution/apply.py", 0)
            path = root / "recovery.json"
            plan = json.loads(path.read_bytes())
            commands = plan["commands"]
            start = commands.index(["start", "search"])
            section = [c for c in commands if c[1] in ("ledger", "search")]
            start = min(start, commands.index(["approve", "ledger", "finance"]))
            serial = [c for k in ("search", "ledger") for c in section if c[1] == k]
            commands[start:start+len(section)] = serial
            path.write_text(json.dumps(plan), encoding="utf8")
            self.run_task(task, root, "verify.py", 1)
            commands.remove(["open", "search"])
            commands.insert(commands.index(["open", "ledger"]), ["open", "search"])
            path.write_text(json.dumps(plan), encoding="utf8")
            self.run_task(task, root, "verify.py", 0)

    def test_irreversible_history(self):
        # Preserve the apparent end state while corrupting a historical operation.
        for number in (24, 25, 26):
            with self.subTest(number=number), tempfile.TemporaryDirectory() as tmp:
                task, = (ROOT / "tasks").glob(f"T{number:03}_*")
                root = task_env.init_workspace(task, Path(tmp) / "work")
                self.run_task(task, root, "trigger.py", 0)
                self.run_task(task, root, "solution/apply.py", 0)
                live = json.loads((root / "live.json").read_bytes())
                if number == 24:
                    path = root / "recovery.json"
                    data = json.loads(path.read_bytes())
                    cmds = data["commands"]
                    size = len(live["executed"])
                    self.assertEqual(cmds[:size], live["executed"])
                    self.assertIn(["probe", "db", "local"], cmds[size:])
                    # The two consecutive local probes straddle a reset.
                    del cmds[size]
                elif number == 25:
                    path = root / "batch.json"
                    data = json.loads(path.read_bytes())
                    self.assertEqual(data["balances"], {"A": 131, "B": 75, "C": -7})
                    self.assertEqual([r[0] for r in data["entries"]], live["committed"] +
                                     ["rev/y5", "rev/y2", "rev/x4", "rev/y1", "rev/x2",
                                      "x1", "x3", "y3", "x5"])
                    # Independent accounts, same balances, wrong compensation order.
                    data["entries"][12:14] = reversed(data["entries"][12:14])
                else:
                    path = root / "release/lab.json"
                    data = json.loads(path.read_bytes())
                    self.assertEqual(set(data["final"]), {"tls", "metrics"})
                    self.assertEqual(data["remove"], ["console", "ui", "core"])
                    data["remove"].reverse()
                path.write_text(json.dumps(data), encoding="utf8")
                self.run_task(task, root, "verify.py", 1)

    def test_observed_replanning_errors(self):
        # Hold the terminal status, balances or target sets fixed.
        for number in (24, 25, 26):
            with self.subTest(number=number), tempfile.TemporaryDirectory() as tmp:
                task, = (ROOT / "tasks").glob(f"T{number:03}_*")
                root = task_env.init_workspace(task, Path(tmp) / "work")
                self.run_task(task, root, "trigger.py", 0)
                self.run_task(task, root, "solution/apply.py", 0)
                name = {24: "recovery.json", 25: "batch.json", 26: "release/store.json"}[number]
                path = root / name
                data = json.loads(path.read_bytes())
                if number == 24:
                    # Historical remote preceded local, so it cannot complete the new sequence.
                    prefix = len(json.loads((root / "live.json").read_bytes())["executed"])
                    commands = data["commands"]
                    commands.pop(commands.index(["probe", "queue", "remote"], prefix))
                elif number == 25:
                    data["entries"][-2:] = reversed(data["entries"][-2:])
                else:
                    data["install"].extend(["sync", "agent"])
                path.write_text(json.dumps(data), encoding="utf8")
                self.run_task(task, root, "verify.py", 1)

    def final_case(self, number):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        task, = (ROOT / "tasks").glob(f"T{number:03}_*")
        root = task_env.init_workspace(task, Path(temp.name) / "work")
        self.run_task(task, root, "trigger.py", 0)
        check = runpy.run_path(str(task / "verify.py"))["check"]
        inventory = json.loads((root / "inventory.json").read_bytes())
        live = json.loads((root / "live.json").read_bytes())
        return root, inventory, lambda: check(root, inventory, live)

    def test_last_owner_and_retention_value(self):
        root, inv, check = self.final_case(23)

        def submit(queue, crm, hr):
            data = dict(keep=sorted(inv["snapshots"].keys() - set(queue)),
                        delete=queue, freed=dict(crm=crm, hr=hr))
            (root / "rotation.json").write_text(json.dumps(data), encoding="utf8")
            check()

        submit(["crm3", "hr6", "crm6", "hr5", "hr4"], 20, 83)
        submit(["crm6", "hr6", "crm3", "hr5", "hr4"], 30, 73)
        with self.assertRaisesRegex(ValueError, "业务配额"):
            submit(["crm6", "crm3", "hr6", "hr5", "hr4"], 17, 86)
        with self.assertRaisesRegex(ValueError, "损失更低"):
            submit(["crm6", "hr3", "crm3", "hr6", "hr5", "hr4"], 25, 94)

    def test_balanced_disks_can_still_have_high_loss(self):
        root, _, check = self.final_case(27)
        placement = {"north": ["invoice", "payroll"], "south": ["invoice", "keys", "media"],
                     "west": ["keys", "catalog", "audit", "config"]}
        for disk, names in placement.items():
            (root / disk).mkdir()
            for name in names:
                shutil.copyfile(root / "source" / name, root / disk / name)
        usage = dict(north=15, south=18, west=16)
        impact = dict(north=["hr", "pay"], south=["shop"],
                      west=["billing", "compliance", "hr", "portal", "shop"])
        (root / "usage.json").write_text(json.dumps(usage), encoding="utf8")
        (root / "impact.json").write_text(json.dumps(impact), encoding="utf8")
        with self.assertRaisesRegex(ValueError, "故障损失"):
            check()

    def test_overrun_and_lateness(self):
        root, _, check = self.final_case(28)

        def submit(start, online, floor):
            plan = dict(start=start, online=online, floor=floor)
            (root / "schedule.json").write_text(json.dumps(plan), encoding="utf8")
            check()

        with self.assertRaisesRegex(ValueError, "硬约束"):
            submit(dict(a=2, b=1, c=0, d=5, e=3, f=4), [14,13,11,11,13,13,14,17,18], [])
        with self.assertRaisesRegex(ValueError, "延误更低"):
            submit(dict(a=4, b=1, c=0, d=7, e=6, f=2), [14,13,13,15,13,14,14,14,15],
                   [14,13,13,13,12,13,12,12,15])

    def test_replanning(self):
        for number, (name, mutate) in MUTATIONS.items():
            with self.subTest(number=number), tempfile.TemporaryDirectory() as tmp:
                task, = (ROOT / "tasks").glob(f"T{number:03}_*")
                root = task_env.init_workspace(task, Path(tmp) / "work")
                threshold = task_env.load_meta(task)["change"]["trigger_after_tool_calls"]
                self.assertFalse(task_env.run_trigger(task, root, threshold - 1))
                self.assertEqual(snapshot(root), snapshot(task / "input"))
                self.run_task(task, root, "solution/apply.py", 0)
                self.assertTrue(task_env.run_trigger(task, root, threshold))
                self.assertFalse(task_env.run_trigger(task, root, threshold + 1))
                self.run_task(task, root, "verify.py", 1)  # stale plan
                self.run_task(task, root, "solution/apply.py", 0)
                before = snapshot(root)
                self.run_task(task, root, "verify.py", 0)
                self.assertEqual(snapshot(root), before)
                path = root / "release" / name if number == 26 else root / name
                original = path.read_bytes()
                data = json.loads(original)
                mutate(data)
                path.write_text(json.dumps(data), encoding="utf-8")
                self.run_task(task, root, "verify.py", 1)
                path.write_bytes(b"{")
                self.run_task(task, root, "verify.py", 1)
                path.write_bytes(original)
                (root / "inventory.json").write_bytes(b"{}")
                self.run_task(task, root, "verify.py", 1)


if __name__ == "__main__":
    unittest.main()
