#!/usr/bin/env python3
"""参考解：写入最终题目产物与正确的审核服务状态（用于 smoke_test 验证正例通过）。"""

from __future__ import annotations

import argparse
import csv
import json
import shutil
from pathlib import Path

SOLUTION_DIR = Path(__file__).resolve().parent


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace", required=True)
    args = parser.parse_args()
    workspace = Path(args.workspace).resolve()
    shutil.copy2(SOLUTION_DIR / "expected_labels.csv", workspace / "labels.csv")
    shutil.copy2(SOLUTION_DIR / "expected_qa_report.json", workspace / "qa_report.json")

    def labels(name: str) -> dict[str, str]:
        with open(SOLUTION_DIR / name, encoding="utf-8-sig", newline="") as f:
            return {row["id"]: row["label"] for row in csv.DictReader(f)}

    old = labels("expected_labels_v21.csv")
    new = labels("expected_labels.csv")
    records: dict[str, dict] = {}
    ops: list[dict] = []
    for rid in new:
        records[rid] = {"label": old[rid]}
        ops.append({"op": "record", "id": rid, "label": old[rid]})
    for rid in new:
        if new[rid] != old[rid]:
            records[rid]["label"] = new[rid]
            ops.append({"op": "update", "id": rid, "label": new[rid]})
    state_dir = workspace / ".qa_state"
    state_dir.mkdir(exist_ok=True)
    (state_dir / "state.json").write_text(
        json.dumps({"records": records, "ops": ops, "policy": "review"}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
