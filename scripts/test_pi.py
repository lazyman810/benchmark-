"""Offline tests for Pi workspace tools. No API requests."""
import os
import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from harness import task_env
from scripts.check_pi import check_tool_results
from scripts.pi.worker import tool
from scripts.pi.protocol import classify, validate_task, services_for


class PiTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "work"

    def test_budget_rejection_is_not_an_execution(self):
        log = [{"type": "step", "id": "a"}, {"type": "budget_exhausted"}]
        events = [{"type": "toolResult", "toolCallId": "a"},
                  {"type": "assistant", "content": [{"type": "toolCall", "id": "b"}]},
                  {"type": "toolResult", "toolCallId": "b", "isError": True,
                   "content": [{"type": "text", "text": "Tool budget exhausted"}]}]
        check_tool_results(events, log, 1, "max_tool_calls")
        for invalid in [(events, log, 1, "stop"), (events, log, 2, "max_tool_calls"),
                        (events, log[:1], 1, "max_tool_calls"),
                        (events[1:], log, 1, "max_tool_calls")]:
            with self.assertRaises(ValueError):
                check_tool_results(*invalid)

    def test_private_state(self):
        task = ROOT / "tasks/_example"
        task_env.init_workspace(task, self.root)
        (self.root.parent/"task.md").write_text("private")
        for path in ("../task.md", ".harness_state/state.json"):
            with self.assertRaises(ValueError):
                tool(self.root, "read_file", {"path":path})
        out, error = tool(self.root, "run_python", {"code":"""
import os, pathlib, hashlib
assert not os.environ
assert not pathlib.Path('.harness_state').exists()
try:
    pathlib.Path('../task.md').read_bytes()
except (FileNotFoundError, PermissionError):
    pass
else:
    raise AssertionError("parent directory readable")
pathlib.Path('test').write_text(hashlib.sha256(b'x').hexdigest())
"""})
        self.assertFalse(error, out)
        self.assertTrue((self.root/"test").is_file())
        self.assertTrue((self.root/".harness_state/state.json").is_file())

    def test_nested_deletions_persist(self):
        folder = self.root / "release" / "store"
        folder.mkdir(parents=True)
        (folder / "stale").write_bytes(b"old")
        (folder / "keep").write_bytes(b"keep")
        (folder / "old_dir").mkdir()
        out, error = tool(self.root, "run_python", {"code": """
from pathlib import Path
folder = Path("release/store")
(folder / "stale").unlink()
(folder / "old_dir").rmdir()
(folder / "old_dir").write_bytes(b"new")
"""})
        self.assertFalse(error, out)
        self.assertFalse((folder / "stale").exists())
        self.assertEqual((folder / "keep").read_bytes(), b"keep")
        self.assertEqual((folder / "old_dir").read_bytes(), b"new")

    def test_nested_workspace_changes(self):
        task_env.init_workspace(ROOT / "tasks/_example", self.root)
        directory = self.root / "deliverables" / "locale"
        directory.mkdir(parents=True)
        (directory / "old.json").write_text("old")
        (directory / "empty").mkdir()
        out, error = tool(self.root, "run_python", {"code": """
from pathlib import Path
d = Path('deliverables/locale')
(d / 'old.json').unlink()
(d / 'empty').rmdir()
(d / 'new.json').write_text('new')
"""})
        self.assertFalse(error, out)
        self.assertEqual([p.name for p in directory.iterdir()], ["new.json"])
        self.assertTrue((self.root / ".harness_state/state.json").is_file())

    def test_protected_bytes(self):
        path = self.root
        path.write_bytes(b"ok\r\n")
        digest = hashlib.sha256(b"ok\n").hexdigest()
        self.assertEqual(task_env.protected_bytes(path, digest), b"ok\n")
        path.write_bytes(b"changed\r\n")
        with self.assertRaises(ValueError):
            task_env.protected_bytes(path, digest)

    def test_classification(self):
        expected = ["stage1", "stage2"]
        for rc, got, status, passed in [
            (0, [], "not_triggered", None), (1, expected[:1], "partial_trigger", None),
            (0, expected, "pass", True), (1, expected, "task_failed", False),
            (2, expected, "verifier_error", None),
        ]:
            self.assertEqual(classify("stop", rc, got, expected), (status, passed))
        for status in ("timeout","api_error","max_tool_calls","trigger_error","worker_error"):
            self.assertEqual(classify(status, 1, expected, expected), (status,None))

    def _make_task(self, name, change):
        task = self.root.parent / name
        (task / "input").mkdir(parents=True)
        for file in ("task.md", "verify.py", "trigger.py"):
            (task / file).write_text("")
        (task / "trigger.py").write_text("""
import sys
from pathlib import Path
root = Path(sys.argv[sys.argv.index("--workspace") + 1])
if "--stage" in sys.argv:
    root.joinpath("stage" + sys.argv[sys.argv.index("--stage") + 1]).touch()
else:
    root.joinpath("triggered").touch()
""")
        (task / "meta.json").write_text(json.dumps({"id": name.split("_")[0], "change": change}))
        return task

    def test_preflight_budget(self):
        task = self._make_task("T101_staged", {"trigger_mode": "staged", "trigger_stages": [10, 20, 30]})
        (task / "input/x.txt").write_text("x")
        meta = json.loads((task / "meta.json").read_bytes())
        meta.update({
            "input_files": ["input/x.txt"],
            "requires": {"network": False, "os": "any", "runtime": "python>=3.10", "timeout_sec": 60},
            "version": 1,
        })
        (task / "meta.json").write_text(json.dumps(meta))
        with self.assertRaisesRegex(ValueError, "budget"):
            validate_task(task, 30)
        self.assertEqual(validate_task(task, 100)["mode"], "staged")

    def test_trigger_modes(self):
        for name, change, expected in [
            ("T102_tool", {"trigger_mode": "tool_calls", "trigger_after_tool_calls": 3},
             {3: ["tool_calls"]}),
            ("T103_staged", {"trigger_mode": "staged", "trigger_stages": [4, 9, 14]},
             {4: ["stage1"], 9: ["stage2"], 14: ["stage3"]}),
        ]:
            task = self._make_task(name, change)
            task_env.init_workspace(task, self.root)
            for n in range(1, max(expected) + 2):
                self.assertEqual(task_env.run_step(task, self.root, n), expected.get(n, []))

    def test_progress_order(self):
        task = self.root.parent/"T000_example"
        task.mkdir()
        self.root.mkdir()
        change = {"trigger_mode":"progress", "progress_stages":[1,2]}
        (task/"meta.json").write_text(json.dumps({"change":change}))
        (task/"trigger.py").write_text("""
import sys
from pathlib import Path
root = Path(sys.argv[2])
stage = sys.argv[4]
if '--progress-check' in sys.argv:
    sys.exit(0 if (root/('ready'+stage)).exists() else 1)
(root/('notice'+stage)).touch()
""")
        (self.root/"ready2").touch()
        self.assertEqual(task_env.run_step(task,self.root,1), [])
        (self.root/"ready1").touch()
        self.assertEqual(task_env.run_step(task,self.root,2), ["stage1","stage2"])
        self.assertEqual(task_env.run_step(task,self.root,3), [])
        self.assertTrue((self.root/"notice2").exists())

    def test_custom_service(self):
        task = self.root.parent/"demo"
        (task/"input/tools").mkdir(parents=True)
        name = "tools/order.py"
        (task/"input"/name).write_text(
            "import pathlib; d=pathlib.Path('.order_state'); d.mkdir(); (d/'id').write_text('1')")
        def declare(state):
            (task/"meta.json").write_text(json.dumps({"requires":{"services":{name:state}}}))
        declare(".harness_state")
        with self.assertRaises(ValueError):
            services_for(task)
        declare(".order_state")
        task_env.init_workspace(task,self.root)
        with patch.dict(os.environ, BENCH_TASK=str(task)):
            output, error = tool(self.root, "run_service", dict(service=name,argv=[]))
            self.assertFalse(error,output)
            self.assertTrue((self.root/".order_state/id").is_file())
            with self.assertRaises(ValueError):
                tool(self.root,"read_file",dict(path=".order_state/id"))
            output, error = tool(self.root,"run_python",dict(code="import os; print(os.listdir('.'))"))
            self.assertFalse(error,output)
            self.assertNotIn(".order_state",output)

    def test_legacy_service(self):
        task = self.root.parent / "T104_alias"
        (task / "input/tools").mkdir(parents=True)
        service = "tools/alias_service.py"
        (task / "input" / service).write_text(
            "import pathlib; d=pathlib.Path('.alias_state'); d.mkdir(exist_ok=True); "
            "(d/'state.json').write_text('{}')")
        (task / "meta.json").write_text(json.dumps({"requires": {}}))
        self.assertEqual(services_for(task), {service: ".alias_state"})
        task_env.init_workspace(task, self.root)
        with patch.dict(os.environ, BENCH_TASK=str(task)):
            params = dict(service=service, argv=[])
            out, error = tool(self.root, "run_service", params)
            self.assertFalse(error, out)
            self.assertIn("exit=0", out)
            self.assertTrue((self.root / ".alias_state/state.json").is_file())
            with self.assertRaises(ValueError):
                tool(self.root, "run_service", dict(service=service, argv=["--out", "other.json"]))
            (self.root / service).write_text("pass")
            with self.assertRaises(ValueError):
                tool(self.root, "run_service", params)


if __name__ == "__main__":
    unittest.main()
