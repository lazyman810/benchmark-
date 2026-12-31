#!/usr/bin/env python3
"""参考解：写入最终标签、报告与登记服务状态（供 smoke_test 验证正例通过）。"""

from __future__ import annotations
import argparse, json, shutil
from pathlib import Path

SOLUTION_DIR = Path(__file__).resolve().parent


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace", required=True)
    args = parser.parse_args()
    workspace = Path(args.workspace).resolve()
    shutil.copy2(SOLUTION_DIR / "expected_labels.csv", workspace / "labels.csv")
    shutil.copy2(SOLUTION_DIR / "expected_qa_report.json", workspace / "qa_report.json")
    initial_corrected = json.loads((SOLUTION_DIR / "initial_corrected.json").read_text(encoding="utf-8"))
    final_labels = {r["id"]: r["label"] for r in __import__("csv").DictReader(
        open(SOLUTION_DIR / "expected_labels.csv", encoding="utf-8-sig", newline=""))}
    records = {rid: {"label": final_labels[rid]} for rid in sorted(final_labels)}
    ops = [{"op": "register", "id": rid, "label": initial_corrected[rid]} for rid in sorted(final_labels)]
    for rid in sorted(final_labels):
        if initial_corrected[rid] != final_labels[rid]:
            ops.append({"op": "update", "id": rid, "label": final_labels[rid]})
    state_dir = workspace / ".annotation_state"
    state_dir.mkdir(exist_ok=True)
    (state_dir / "state.json").write_text(
        json.dumps({"records": records, "ops": ops}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
