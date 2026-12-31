#!/usr/bin/env python3
"""参考解：写入标准索引、报告与服务状态（供 smoke_test 验证正例通过）。"""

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
    records = {f"D{i:03d}": {"title": ("文档25：修订标题" if i == 25 else f"文档{i:02d}：标准标题")}
               for i in range(1, 93)}
    ops = [{"op": "register", "id": f"D{i:03d}", "title": f"文档{i:02d}：标准标题"} for i in range(1, 93)]
    ops.append({"op": "update", "id": "D025", "title": "文档25：修订标题"})
    state_dir = workspace / ".conflict_state"
    state_dir.mkdir(exist_ok=True)
    (state_dir / "state.json").write_text(json.dumps({"records": records, "ops": ops,
        "conflict": {"id": "D025", "title": "文档25：修订标题", "path": "docs/revisions/D025_v2.md"}},
        ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
