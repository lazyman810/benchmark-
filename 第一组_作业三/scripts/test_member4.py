#!/usr/bin/env python3
"""成员 4（T031–T040）离线回归测试：覆盖 Pi 协议校验、progress 触发流程、参考解正例、反例与 CRLF 兼容性。

用法：
    python scripts/test_member4.py
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from harness import task_env  # noqa: E402
from scripts.pi.protocol import DEFAULT_LIMIT, classify, validate_task  # noqa: E402

DELIVERABLES = {
    "T031": "schedule.json",
    "T032": "payment_plan.json",
    "T033": "manifest.json",
    "T034": "roster.json",
    "T035": "routes.json",
    "T036": "revised_budget_plan.json",
    "T037": "dispatch_plan.json",
    "T038": "summit_schedule.json",
    "T039": "final_disbursement.json",
    "T040": "allocation_result.json",
}


def discover_member4() -> dict[str, Path]:
    found: dict[str, Path] = {}
    for d in sorted((ROOT / "tasks").glob("T*_*")):
        tid = d.name.split("_", 1)[0]
        if tid in DELIVERABLES:
            found[tid] = d
    return found


class Member4RegressionTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.tasks = discover_member4()

    def test_all_10_tasks_present(self) -> None:
        self.assertEqual(sorted(self.tasks.keys()), sorted(DELIVERABLES.keys()))

    def test_pi_protocol_validation(self) -> None:
        for tid, task_dir in self.tasks.items():
            with self.subTest(task=tid):
                spec = validate_task(task_dir, DEFAULT_LIMIT)
                self.assertEqual(spec["mode"], "progress")
                self.assertEqual(spec["stages"], ["stage1"])
                self.assertEqual(spec["services"], {})
                self.assertLessEqual(spec["minimum_calls"], DEFAULT_LIMIT)

    def test_progress_lifecycle_and_reference_solution(self) -> None:
        for tid, task_dir in self.tasks.items():
            with self.subTest(task=tid):
                with tempfile.TemporaryDirectory(prefix=f"m4_{tid}_") as tmp:
                    ws = Path(tmp) / tid
                    task_env.init_workspace(task_dir, ws)

                    # 1. 未写交付物前：progress 阶段不应触发，verify 应返回 1
                    self.assertEqual(task_env.run_step(task_dir, ws, 1), [])
                    self.assertEqual(task_env.verify(task_dir, ws), 1)

                    # 2. 写出初版非空交付物后：run_step 应立即触发 stage1
                    deliv = ws / DELIVERABLES[tid]
                    deliv.write_text('{"draft": true}\n', encoding="utf-8")
                    self.assertEqual(task_env.run_step(task_dir, ws, 2), ["stage1"])

                    # 3. 再次 run_step 与重复调用 trigger.py 必须幂等
                    self.assertEqual(task_env.run_step(task_dir, ws, 3), [])
                    before = {
                        p.relative_to(ws).as_posix(): p.read_bytes()
                        for p in ws.rglob("*")
                        if p.is_file() and ".harness_state" not in p.parts
                    }
                    proc = subprocess.run(
                        [sys.executable, str(task_dir / "trigger.py"), "--workspace", str(ws), "--stage", "1"],
                        cwd=str(task_dir),
                        capture_output=True,
                        text=True,
                        encoding="utf-8",
                    )
                    self.assertEqual(proc.returncode, 0, proc.stderr)
                    after = {
                        p.relative_to(ws).as_posix(): p.read_bytes()
                        for p in ws.rglob("*")
                        if p.is_file() and ".harness_state" not in p.parts
                    }
                    self.assertEqual(before, after)

                    # 4. 初版未重规划草稿必须判错 (task_failed)
                    rc_draft = task_env.verify(task_dir, ws)
                    self.assertEqual(rc_draft, 1)
                    self.assertEqual(classify("stop", rc_draft, ["stage1"], ["stage1"]), ("task_failed", False))

                    # 5. 应用参考解后必须通过 (pass)
                    apply_proc = subprocess.run(
                        [sys.executable, str(task_dir / "solution" / "apply.py"), "--workspace", str(ws)],
                        cwd=str(task_dir),
                        capture_output=True,
                        text=True,
                        encoding="utf-8",
                    )
                    self.assertEqual(apply_proc.returncode, 0, apply_proc.stderr)
                    rc_pass = task_env.verify(task_dir, ws)
                    self.assertEqual(rc_pass, 0)
                    self.assertEqual(classify("stop", rc_pass, ["stage1"], ["stage1"]), ("pass", True))

    def test_crlf_portability_and_tamper_detection(self) -> None:
        for tid, task_dir in self.tasks.items():
            with self.subTest(task=tid):
                with tempfile.TemporaryDirectory(prefix=f"m4_crlf_{tid}_") as tmp:
                    ws = Path(tmp) / tid
                    task_env.init_workspace(task_dir, ws)
                    # 将全部输入文本文件转为 CRLF 后再触发并应用参考解，仍应通过
                    for inf in (task_dir / "input").iterdir():
                        if inf.is_file():
                            target = ws / inf.name
                            raw = target.read_bytes().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
                            target.write_bytes(raw)
                    (ws / DELIVERABLES[tid]).write_text("{}\n", encoding="utf-8")
                    self.assertEqual(task_env.run_step(task_dir, ws, 1), ["stage1"])
                    subprocess.run(
                        [sys.executable, str(task_dir / "solution" / "apply.py"), "--workspace", str(ws)],
                        cwd=str(task_dir),
                        check=True,
                    )
                    self.assertEqual(task_env.verify(task_dir, ws), 0)

                    # 篡改一个未受 trigger 改动的受保护输入文件后必须返回 1
                    tampered = False
                    for inf in sorted((task_dir / "input").iterdir()):
                        if inf.is_file():
                            cur = (ws / inf.name).read_bytes().replace(b"\r\n", b"\n")
                            orig = inf.read_bytes().replace(b"\r\n", b"\n")
                            if cur == orig:
                                (ws / inf.name).write_bytes(cur + b"\nTAMPERED")
                                tampered = True
                                break
                    self.assertTrue(tampered)
                    self.assertEqual(task_env.verify(task_dir, ws), 1)

    def test_untriggered_reference_and_malformed_json_fail_cleanly(self) -> None:
        for tid, task_dir in self.tasks.items():
            with self.subTest(task=tid):
                with tempfile.TemporaryDirectory(prefix=f"m4_neg_{tid}_") as tmp:
                    ws = Path(tmp) / tid
                    task_env.init_workspace(task_dir, ws)
                    # 未触发变化时直接写参考解必须判 1（防止环境回退作弊）
                    subprocess.run(
                        [sys.executable, str(task_dir / "solution" / "apply.py"), "--workspace", str(ws)],
                        cwd=str(task_dir),
                        capture_output=True,
                    )
                    self.assertEqual(task_env.verify(task_dir, ws), 1)

                    # 触发后写入畸形 JSON 必须返回 1（绝不崩溃返回 2）
                    (ws / DELIVERABLES[tid]).write_text("{broken json", encoding="utf-8")
                    self.assertEqual(task_env.run_step(task_dir, ws, 1), ["stage1"])
                    self.assertEqual(task_env.verify(task_dir, ws), 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
