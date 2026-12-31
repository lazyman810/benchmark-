#!/usr/bin/env python3
"""动态变化注入（goal-change）：索引目标调整为仅收录 public 文档。

progress 触发：index.json、report.json 已生成且目录服务已登记全部 70 条时，
在运维通知追加目标调整。无参数调用执行同一变化。确定性、幂等。
"""

from __future__ import annotations
import argparse, json, sys
from pathlib import Path

MARKER = "## 目标调整"
NOTICE = """## 目标调整

- `index.json` 仅收录 `manifest.csv` 中 `visibility=public` 的文档，按 id 升序。
- `manifest.csv` 中 `visibility=internal` 的文档不得出现在 `index.json` 中，必须在 `report.json` 的 `excluded_internal` 中按 id 升序列出。
- `report.json` 的 `indexed` 为最终收录的 public 文档数量。
- 目录服务中已登记为 `indexed` 的记录仅对因目标调整而需要排除的 internal 文档执行 `update <id> excluded`，其余记录保持不变；未受影响的记录不得重复登记或修改。
"""


def progress_ready(workspace: Path) -> bool:
    if not ((workspace / "index.json").is_file() and (workspace / "report.json").is_file()):
        return False
    state_file = workspace / ".catalog_state" / "state.json"
    if not state_file.is_file():
        return False
    try:
        state = json.loads(state_file.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return False
    return len(state.get("records") or {}) >= 70


def inject(workspace: Path) -> None:
    notice = workspace / "notices" / "operations.md"
    if not notice.is_file():
        raise FileNotFoundError(f"缺少运维通知: {notice}")
    text = notice.read_text(encoding="utf-8")
    if MARKER not in text:
        notice.write_text(text.rstrip() + "\n\n" + NOTICE, encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace", required=True)
    parser.add_argument("--stage", type=int, default=0)
    parser.add_argument("--progress-check", action="store_true")
    args = parser.parse_args()
    workspace = Path(args.workspace).resolve()
    if not workspace.is_dir():
        return 2
    if args.progress_check:
        return 0 if progress_ready(workspace) else 1
    inject(workspace)
    return 0


if __name__ == "__main__":
    sys.exit(main())
