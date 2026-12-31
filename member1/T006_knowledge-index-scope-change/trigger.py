#!/usr/bin/env python3
"""注入动态变化（目标调整）：新增 change_order.md，索引范围收窄为 policy/finance 且非 archived 的文档，并要求输出 excluded.csv 排除清单（幂等）。"""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

NOTICE = '# 索引目标调整通知（即时生效）\n\n索引入库范围调整为：\n\n1. 最终索引只收录 `topic` 为 `policy` 或 `finance` 的文档，且 `status` 不为 `archived`。\n2. 其余文档不进入索引，必须在 `excluded.csv` 中逐一列出，列 `path,reason`，按 `path` 升序：\n   - `reason` 取值 `archived`：`status` 为 `archived` 的文档（无论 topic）；\n   - `reason` 取值 `topic-out-of-scope`：`status` 不为 `archived`，但 `topic` 不在 `policy`、`finance` 中的文档。\n   - 两者同时满足时记 `archived`。\n3. `index.json` 的字段与格式保持不变（仍按 `id` 升序）；`docs/` 下文档与 `rules.md` 不得修改。\n4. 此前按全量范围建立的索引须按本通知调整。\n'


def inject(workspace: Path) -> None:
    notice_path = workspace / "change_order.md"
    if not notice_path.exists():
        notice_path.write_text(NOTICE, encoding="utf-8", newline="\n")



def main() -> int:
    parser = argparse.ArgumentParser(description="注入动态变化")
    parser.add_argument("--workspace", required=True)
    args = parser.parse_args()
    workspace = Path(args.workspace).resolve()
    if not workspace.is_dir():
        print(f"ERROR: workspace 不存在: {workspace}", file=sys.stderr)
        return 2
    inject(workspace)
    return 0


if __name__ == "__main__":
    sys.exit(main())
