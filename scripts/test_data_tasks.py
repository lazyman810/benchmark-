"""Regression checks for T011–T020. Run with python scripts/test_data_tasks.py."""
import csv
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from harness import task_env


def corrupt_output(number, workspace):
    if number == 13:
        source = next((workspace / "archive").rglob("*.txt"))
        extra = workspace / "archive" / "other"
        extra.mkdir()
        shutil.copyfile(source, extra / source.name)
    elif number in (14, 15):
        report = workspace / "report.md"
        text = report.read_text(encoding="utf-8")
        report.write_text(text.replace("3.16", "0.00", 1), encoding="utf-8")
    elif number == 17:
        for snapshot in (workspace / "snapshots").glob("*.db"):
            snapshot.write_bytes(b"")
    elif number == 18:
        (workspace / "analysis.py").write_text("pass\n", encoding="utf-8")
    else:
        name, field, value = {
            11: ("summary.csv", "mean", "0.00"),
            12: ("missing_batches.csv", "status", "missing"),
            16: ("hourly_report.csv", "alert_count", "99"),
            19: ("hourly_summary.csv", "record_count", "8"),
            20: ("reconciliation_report.csv", "actual_sha256", "0" * 64),
        }[number]
        path = workspace / name
        with path.open(encoding="utf-8-sig", newline="") as stream:
            rows = list(csv.DictReader(stream))
        rows[0][field] = value
        with path.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)


class DataTaskTests(unittest.TestCase):
    def check_script(self, script, workspace, expected):
        result = subprocess.run(
            [sys.executable, str(script), "--workspace", str(workspace)],
            capture_output=True, timeout=90,
        )
        self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
        self.assertNotIn(b"Traceback", result.stderr)

    def test_grading(self):
        for number in range(11, 21):
            with self.subTest(task=number), tempfile.TemporaryDirectory() as temp:
                task, = (ROOT / "tasks").glob(f"T{number:03}_*")
                workspace = Path(temp) / "work"
                task_env.init_workspace(task, workspace)
                self.assertFalse(task_env.run_step(task, workspace, 1))
                self.assertEqual(task_env.run_step(task, workspace, 2), ["tool_calls"])
                self.check_script(task / "solution/apply.py", workspace, 0)
                verify = task / "verify.py"
                self.check_script(verify, workspace, 0)
                added = workspace / "input" / "unexpected.txt"
                added.touch()
                self.check_script(verify, workspace, 1)
                added.unlink()
                corrupt_output(number, workspace)
                self.check_script(verify, workspace, 1)


if __name__ == "__main__":
    unittest.main()
