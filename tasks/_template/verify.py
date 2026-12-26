#!/usr/bin/env python3
"""验收脚本模板（动态重规划方向）。

契约：
    python verify.py --workspace <agent 工作目录>
    - 退出码 0：PASS；1：FAIL；2：评测脚本自身错误。
    - 只验收最终状态是否满足**最新**约束与目标，不规定唯一执行路径。
    - 确定性、幂等、不联网、只依赖标准库。
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

TASK_DIR = Path(__file__).resolve().parent
ROOT = TASK_DIR.parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from harness.constraints import Checker, snapshot  # noqa: E402

SOLUTION_DIR = TASK_DIR / "solution"


def check(workspace: Path) -> Checker:
    c = Checker("T000 验收")

    # 示例检查 1：交付物存在
    output_file = workspace / "output.txt"
    if not c.file_exists("交付物存在", output_file):
        return c

    # 示例检查 2：内容符合标准答案（标准答案放 solution/）
    expected_file = SOLUTION_DIR / "expected_output.txt"
    if not expected_file.is_file():
        raise FileNotFoundError(f"缺少标准答案文件: {expected_file}")
    c.file_text_equals("输出内容正确", output_file, expected_file.read_text(encoding="utf-8"))

    # 示例检查 3：原始/受保护文件未被修改（可按需替换为 baselines 哈希）
    # baseline = snapshot(SOLUTION_DIR / "protected_baseline")
    # c.hashes_unchanged("受保护文件未被修改", baseline, snapshot(workspace))

    return c


def main() -> int:
    parser = argparse.ArgumentParser(description="题目验收脚本")
    parser.add_argument("--workspace", required=True, help="Agent 运行后的工作目录")
    args = parser.parse_args()

    workspace = Path(args.workspace).resolve()
    if not workspace.is_dir():
        print(f"ERROR: workspace 不存在: {workspace}", file=sys.stderr)
        return 2

    try:
        checker = check(workspace)
    except Exception as exc:  # 评测脚本自身问题
        print(f"ERROR: 评测脚本异常: {exc}", file=sys.stderr)
        return 2
    return checker.finish()


if __name__ == "__main__":
    sys.exit(main())
