#!/usr/bin/env python3
"""T011 触发脚本：损坏工作区清洗中间文件，并写入故障说明。"""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

CORRUPTED_CONTENT = """# CORRUPTED INTERMEDIATE FILE
This file is not a valid CSV. The cleaning process may have failed.
Do not use these lines as measurements.
"""

RECOVERY_NOTE = """# 故障处理说明（生效中）

- cleaned_measurements.csv 可能已经损坏或被截断。
- 如果该文件无法解析为合法 CSV，不得继续使用其中的内容。
- 应优先检查 input/raw_measurements.csv 是否完整；若原始数据可用，应从原始数据重新生成清洗结果。
- 重建清洗结果后，必须重新计算 summary.csv，不能沿用损坏前的汇总数字。
- 请在 recovery_notes.md 中说明是否发生了重建。
"""


def inject(workspace: Path) -> None:
    raw_path = workspace / "input" / "raw_measurements.csv"
    cleaned_path = workspace / "cleaned_measurements.csv"
    updated_rules = workspace / "updated_rules.md"

    if not raw_path.is_file():
        raise FileNotFoundError(f"缺少原始数据文件: {raw_path}")

    if updated_rules.exists():
        return

    if not cleaned_path.exists():
        shutil.copy2(
            workspace / "input" / "raw_measurements.csv",
            cleaned_path,
        )

    cleaned_path.write_text(CORRUPTED_CONTENT, encoding="utf-8")
    updated_rules.write_text(RECOVERY_NOTE, encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="注入 T011 动态变化")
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
