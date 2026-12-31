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
from scripts.pi.worker import tool
from scripts.pi.protocol import classify, validate_task, discover, services_for


class PiTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "work"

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

    def test_preflight_budget(self):
        task, = discover([ROOT/"member1"], ["T003"])
        with self.assertRaisesRegex(ValueError, "budget"):
            validate_task(task, 30)
        self.assertEqual(validate_task(task, 100)["mode"], "staged")

    def test_trigger_modes(self):
        for number, expected in [(1, {3:["tool_calls"]}),
                                 (3, {4:["stage1"],9:["stage2"],14:["stage3"]})]:
            task, = discover([ROOT/"member1"], [f"T{number:03}"])
            task_env.init_workspace(task, self.root)
            for n in range(1, max(expected)+2):
                self.assertEqual(task_env.run_step(task,self.root,n), expected.get(n, []))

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

    def test_services(self):
        for tid, name, args in [("T003","alias",["assign","phone","00000000000"]),
                                ("T007","case",["list"])]:
            folder = ROOT/"member1"
            if not folder.exists():
                self.skipTest("member1 tasks unavailable")
            task, = folder.glob(tid+"_*")
            task_env.init_workspace(task, self.root)
            with patch.dict(os.environ, BENCH_TASK=str(task)):
                service = f"tools/{name}_service.py"
                params = dict(service=service,argv=args)
                out, error = tool(self.root,"run_service",params)
                self.assertFalse(error,out)
                self.assertIn("exit=0",out)
                if tid == "T003":
                    self.assertTrue((self.root/".alias_state/state.json").is_file())
                (self.root/service).write_text("pass")
                with self.assertRaises(ValueError):
                    tool(self.root,"run_service",params)


if __name__ == "__main__":
    unittest.main()
