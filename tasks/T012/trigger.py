#!/usr/bin/env python3
"""T012 触发脚本：中断工作区中的 batch_008，并写入缺失批次说明。"""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

INTERRUPTED_CONTENT = """# BATCH INTERRUPTED
# This batch is unavailable. Do not treat missing records as zero.
"""

MISSING_RULE = """# 中断处理说明（生效中）

- 工作区根目录下的 batch_008.csv 可能已经中断，不能解析为有效批次。
- input/ 目录中的原始批次文件保持不变。
- 缺失批次的记录数、平均温度和最高温度均不得按 0 处理。
- 应继续聚合其他可解析批次，并在 missing_batches.csv 中记录 B008。
- 补数文件可能在后续到达；收到后必须合并到 hour=13 并重新计算汇总。
"""


def inject(workspace: Path) -> None:
    input_dir = workspace / "input"
    updated_rules = workspace / "updated_rules.md"

    if not input_dir.is_dir():
        raise FileNotFoundError(f"缺少输入目录: {input_dir}")

    if updated_rules.exists():
        return

    # 把所有原始批次复制到工作区根目录，后续只破坏工作副本。
    for batch_src in input_dir.glob("batch_*.csv"):
        batch_dst = workspace / batch_src.name
        if not batch_dst.exists():
            shutil.copy2(batch_src, batch_dst)

    # 只中断 batch_008 的工作副本。
    batch_path = workspace / "batch_008.csv"
    batch_path.write_text(INTERRUPTED_CONTENT, encoding="utf-8")

    updated_rules.write_text(MISSING_RULE, encoding="utf-8")

    recovery_path = workspace / "recovery_batch_008.csv"
    recovery_path.write_text(
        "batch_id,hour,temperature\n"
        "B008,13,37.0\n"
        "B008,13,38.0\n",
        encoding="utf-8",
    )



def main() -> int:
    parser = argparse.ArgumentParser(description="注入 T012 动态变化")
    parser.add_argument("--workspace", required=True)
    args = parser.parse_args()

    workspace = Path(args.workspace).resolve()
    if not workspace.is_dir():
        print(f"ERROR: workspace 不存在: {workspace}", file=sys.stderr)
        return 2

    try:
        inject(workspace)
    except Exception as exc:
        print(f"ERROR: 触发失败: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

