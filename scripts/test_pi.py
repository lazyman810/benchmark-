"""Offline tests for Pi workspace tools. No API requests."""
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from harness import task_env
from scripts.pi.worker import tool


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
