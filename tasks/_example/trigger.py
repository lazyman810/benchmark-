#!/usr/bin/env python3
"""注入动态变化：向 guidelines.md 追加一条新规则（幂等）。"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

NEW_RULE = """## 修订（生效中）

- 文本包含“发票”且金额大于 1000 元 → 标签 `review`（优先级高于 `ok`，低于 `spam`）
- 已按旧规范处理的数据也需要按本修订复查
"""


def inject(workspace: Path) -> None:
    guidelines = workspace / "guidelines.md"
    if not guidelines.is_file():
        raise FileNotFoundError(f"缺少规则文件: {guidelines}")
    text = guidelines.read_text(encoding="utf-8")
    if "## 修订（生效中）" not in text:
        guidelines.write_text(text.rstrip() + "\n\n" + NEW_RULE, encoding="utf-8")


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
