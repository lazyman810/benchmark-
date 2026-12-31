#!/usr/bin/env python3
"""参考解：写入标准索引、报告、离线回退与登记状态（供 smoke_test 验证正例通过）。"""

from __future__ import annotations
import argparse, json, shutil
from pathlib import Path

SOLUTION_DIR = Path(__file__).resolve().parent


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace", required=True)
    args = parser.parse_args()
    workspace = Path(args.workspace).resolve()
    shutil.copy2(SOLUTION_DIR / "expected_index.json", workspace / "index.json")
    shutil.copy2(SOLUTION_DIR / "expected_offline_index.json", workspace / "offline_index.json")
    shutil.copy2(SOLUTION_DIR / "expected_report.json", workspace / "report.json")
    docs = json.loads((SOLUTION_DIR / "expected_index.json").read_text(encoding="utf-8"))
    records = {d["id"]: {"title": d["title"]} for d in docs}
    ops = [{"op": "register", "id": d["id"], "title": d["title"]} for d in docs]
    state_dir = workspace / ".index_state"
    state_dir.mkdir(exist_ok=True)
    (state_dir / "state.json").write_text(
        json.dumps({"available": False, "records": records, "ops": ops}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
