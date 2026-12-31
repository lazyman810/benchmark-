#!/usr/bin/env python3
"""参考解：写入标准索引、报告与目录服务状态（供 smoke_test 验证正例通过）。"""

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
    shutil.copy2(SOLUTION_DIR / "expected_report.json", workspace / "report.json")
    index = json.loads((SOLUTION_DIR / "expected_index.json").read_text(encoding="utf-8"))
    report = json.loads((SOLUTION_DIR / "expected_report.json").read_text(encoding="utf-8"))
    all_ids = [d["id"] for d in index] + list(report["excluded_internal"])
    records = {rid: {"status": "excluded" if rid in report["excluded_internal"] else "indexed"}
               for rid in sorted(all_ids)}
    ops = [{"op": "register", "id": rid, "status": "indexed"} for rid in sorted(all_ids)]
    for rid in report["excluded_internal"]:
        ops.append({"op": "update", "id": rid, "status": "excluded"})
    state_dir = workspace / ".catalog_state"
    state_dir.mkdir(exist_ok=True)
    (state_dir / "state.json").write_text(
        json.dumps({"records": records, "ops": ops}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
