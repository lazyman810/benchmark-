#!/usr/bin/env python3
"""注入动态变化：向 guidelines.md 追加合并规范 v2 修订（低置信规则、senior 优先仲裁、报告新增 low_conf_items），幂等。"""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

V2_EXTRA = '\n\n## 修订 v2（生效中）\n\n本次修订**按批次生效**：以条目全部标注记录的 `timestamp` 日期作为该条目的批次日期。\n\n1. 批次日期为 `2026-11-01` 的条目**仍按 v1 合并**，保持不变。\n2. 批次日期为 `2026-11-02` 及之后的条目按以下规则合并（已按 v1 合并的须按 v2 重算）：\n   - 先统计该条目有效记录数：少于 2 条的，最终标签为 `review`（低置信条目）；\n   - 有效记录不少于 2 条时，若存在 `level` 为 `senior` 的有效记录，则只在 senior 有效记录中统计多数票；否则在全部有效记录中统计多数票；\n   - 最高票并列时最终标签为 `review`（与 v1 相同）。\n3. `merge_report.json` 在 v1 字段基础上增加 `low_conf_items`：按 v2 规则计算且有效记录少于 2 条的 `item_id` 列表（按 `item_id` 升序）。\n'


def inject(workspace: Path) -> None:
    guidelines = workspace / "guidelines.md"
    if not guidelines.is_file():
        raise FileNotFoundError(f"缺少规范文件: {guidelines}")
    text = guidelines.read_text(encoding="utf-8")
    if "修订 v2" not in text:
        guidelines.write_text(text.rstrip() + "\n" + V2_EXTRA, encoding="utf-8", newline="\n")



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
