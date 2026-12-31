#!/usr/bin/env python3
"""参考解：写入标准脱敏结果、报告与登记服务状态（供 smoke_test 验证正例通过）。"""

from __future__ import annotations
import argparse, json, shutil
from pathlib import Path

SOLUTION_DIR = Path(__file__).resolve().parent


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace", required=True)
    args = parser.parse_args()
    workspace = Path(args.workspace).resolve()
    out = workspace / "redacted"
    out.mkdir(exist_ok=True)
    for src in (SOLUTION_DIR / "expected_redacted").glob("*.txt"):
        shutil.copy2(src, out / src.name)
    shutil.copy2(SOLUTION_DIR / "expected_report.json", workspace / "report.json")
    digests = json.loads((SOLUTION_DIR / "digests.json").read_text(encoding="utf-8"))
    old_dig, new_dig = digests["old"], digests["new"]
    records = {rid: {"sha256": new_dig[rid]} for rid in sorted(new_dig)}
    ops = [{"op": "register", "id": rid, "sha256": old_dig[rid]} for rid in sorted(new_dig)]
    for rid in sorted(new_dig):
        if old_dig[rid] != new_dig[rid]:
            ops.append({"op": "update", "id": rid, "sha256": new_dig[rid]})
    state_dir = workspace / ".redaction_state"
    state_dir.mkdir(exist_ok=True)
    (state_dir / "state.json").write_text(
        json.dumps({"records": records, "ops": ops, "conflict": {"term": "星辰计划", "exemption": "revoked"}},
                   ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
