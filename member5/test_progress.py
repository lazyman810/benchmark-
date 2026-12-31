"""Exercise legitimate alternative orders, including early and batched writes."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from harness import task_env
from scripts.check_pi import passes


class Progress(unittest.TestCase):
    def start(self, number):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.task, = (ROOT / "member5").glob(f"T0{number}_*")
        self.ws = task_env.init_workspace(self.task, Path(temp.name) / "work")
        self.n = 0
        self.tick()

    def tick(self, *expected):
        self.n += 1
        self.assertEqual(task_env.run_step(self.task, self.ws, self.n), list(expected))

    def put(self, rel, obj):
        target = self.ws / rel
        target.parent.mkdir(exist_ok=True, parents=True)
        target.write_text(json.dumps(obj), encoding="utf8")

    def read(self, rel):
        return json.loads((self.ws / rel).read_bytes())

    def command(self, *args):
        subprocess.run([sys.executable, *args], cwd=self.ws, capture_output=True, check=True)

    def finish(self):
        self.command(str(self.task / "solution/apply.py"), "--workspace", str(self.ws))
        self.tick()
        self.assertTrue(passes(self.task, self.ws))

    def test_connector_first(self):
        self.start(41)
        self.command("tools/reservations.py", "reserve", "@acme/connector", "2.4.0")
        self.tick()
        self.command("tools/reservations.py", "reserve", "@acme/cli", "2.4.0")
        self.tick("stage1")
        self.command("tools/reservations.py", "reserve", "@acme/theme-kit", "2.4.1")
        self.tick()
        self.command("tools/reservations.py", "cancel", "R001")
        self.tick()
        self.command("tools/reservations.py", "reserve", "@acme/connector", "2.3.6")
        self.tick("stage2")
        self.finish()
        handoff = self.read("release/handoff.json")
        self.assertEqual(handoff["retained"], [])
        self.assertEqual(handoff["cancelled"], ["R001", "R002", "R004"])
        self.assertEqual(handoff["replacements"],
                         {"R001": "R004", "R004": handoff["active"]["@acme/connector"]})

    def test_japanese_first(self):
        self.start(42)
        path = "locales/ja-JP.json"
        primary = self.read("incoming/translation_pack.json")["translations"]["ja-JP"]
        self.put(path, self.read(path) | primary)
        self.tick("stage1")
        self.finish()

    def test_sign_before_threshold(self):
        self.start(43)
        for case in ("EXP-1207", "EXP-1208"):
            self.command("expense_cli.py", "approve", case, "--role", "director")
        self.tick("stage1")
        self.finish()
        decisions = self.read("review.json")
        self.assertEqual(decisions["EXP-1207"]["renewed"], [])
        self.assertEqual(decisions["EXP-1208"]["renewed"], ["director"])

    def test_one_catalog_before_manifest(self):
        self.start(46)
        self.assertFalse((self.ws / "source/advisory_en.json").exists())
        self.put("deliverables/fr-FR.json", {k: v["text"] for k, v in self.read("memory/fr-FR.json").items()})
        self.tick("stage1")
        self.assertTrue((self.ws / "source/advisory_en.json").is_file())
        self.finish()

    def test_first_pending(self):
        self.start(47)
        self.assertFalse((self.ws / "review_roster.json").exists())
        self.command("access_cli.py", "grant", "--request", "AR-101",
                     "--approver", "u_maya", "--expires", "2027-01-14")
        self.tick("stage1")
        self.assertTrue((self.ws / "review_roster.json").is_file())
        self.finish()

    def test_release_component_before_manifest(self):
        self.start(48)
        source = self.ws / "packages/atlas_labs/atlas_labs/__init__.py"
        source.write_bytes(source.read_bytes().replace(b"1.8.0", b"1.9.0"))
        self.tick("stage1")
        self.assertFalse((self.ws / "dist/atlas-1.9.0.json").exists())
        self.finish()

    def test_revision_after_batched_first_delivery(self):
        self.start(49)
        self.put("deliverables/ja.json", self.read("source/en.json")["strings"])
        path = "reports/source-conflicts.json"
        self.put(path, {"source_revision": self.read("source/en.json")["revision"], "by_locale": {}})
        self.tick("stage1")
        self.tick()
        self.assertFalse((self.ws / "qa/amendments.json").exists())
        self.put(path, {"source_revision": self.read("source/en.json")["revision"], "by_locale": {}})
        self.tick("stage2")
        self.finish()


if __name__ == "__main__":
    unittest.main()
