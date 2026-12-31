#!/usr/bin/env python3
"""参考解：写入标准答案（供 smoke_test 验证正例通过）。"""

from __future__ import annotations
import argparse, csv, json, shutil
from pathlib import Path

SOLUTION_DIR = Path(__file__).resolve().parent


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace", required=True)
    args = parser.parse_args()
    workspace = Path(args.workspace).resolve()
    shutil.copy2(SOLUTION_DIR / "expected_labels.csv", workspace / "labels.csv")
    shutil.copy2(SOLUTION_DIR / "expected_qa_report.json", workspace / "qa_report.json")
    shutil.copy2(SOLUTION_DIR / "expected_offline_registry.json", workspace / "offline_registry.json")
    with open(SOLUTION_DIR / "expected_labels.csv", encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    records = {r["id"]: {"label": r["label"]} for r in rows}
    ops = [{"op": "register", "id": r["id"], "label": r["label"]} for r in rows]
    state_dir = workspace / ".registry_state"
    state_dir.mkdir(exist_ok=True)
    (state_dir / "state.json").write_text(
        json.dumps({"available": False, "records": records, "ops": ops}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
