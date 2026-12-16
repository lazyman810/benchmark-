#!/usr/bin/env python3
"""验收脚本模板。

契约：
    python verify.py --workspace <agent 工作目录>
    - 退出码 0：PASS
    - 退出码 1：FAIL（未通过）
    - 退出码 2：评测脚本自身错误

要求：确定性、幂等、不联网、只依赖标准库（或 meta.json 中声明的运行时）。
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

TASK_DIR = Path(__file__).resolve().parent
SOLUTION_DIR = TASK_DIR / "solution"


def check(workspace: Path) -> list[tuple[str, bool, str]]:
    """返回 [(检查项名称, 是否通过, 失败原因)]。"""

    results: list[tuple[str, bool, str]] = []

    # --- 示例检查：交付物是否存在 ---
    output_file = workspace / "output.txt"
    if not output_file.exists():
        results.append(("交付物存在", False, "缺少 output.txt"))
        return results
    results.append(("交付物存在", True, ""))

    # --- 示例检查：内容是否符合标准答案 ---
    # 标准答案放在 solution/ 目录，例如 solution/expected_output.txt
    expected_file = SOLUTION_DIR / "expected_output.txt"
    if not expected_file.exists():
        raise FileNotFoundError(f"缺少标准答案文件: {expected_file}")
    actual = output_file.read_text(encoding="utf-8").strip()
    expected = expected_file.read_text(encoding="utf-8").strip()
    if actual == expected:
        results.append(("输出内容正确", True, ""))
    else:
        results.append(("输出内容正确", False, f"期望 {expected!r}，实际 {actual!r}"))

    return results


def main() -> int:
    parser = argparse.ArgumentParser(description="题目验收脚本")
    parser.add_argument("--workspace", required=True, help="Agent 运行后的工作目录")
    args = parser.parse_args()

    workspace = Path(args.workspace).resolve()
    if not workspace.is_dir():
        print(f"ERROR: workspace 不存在: {workspace}", file=sys.stderr)
        return 2

    try:
        results = check(workspace)
    except Exception as exc:  # 评测脚本自身问题
        print(f"ERROR: 评测脚本异常: {exc}", file=sys.stderr)
        return 2

    for name, ok, reason in results:
        print(f"[{'PASS' if ok else 'FAIL'}] {name}" + (f" - {reason}" if reason else ""))

    all_ok = all(ok for _, ok, _ in results) and len(results) > 0
    if all_ok:
        print("PASS")
        return 0

    failed = [name for name, ok, _ in results if not ok]
    print(f"FAIL: {', '.join(failed)}")
    return 1


if __name__ == "__main__":
    sys.exit(main())
