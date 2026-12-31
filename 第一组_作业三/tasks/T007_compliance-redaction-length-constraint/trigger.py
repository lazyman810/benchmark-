#!/usr/bin/env python3
"""动态变化注入（constraint-add）：脱敏清单新增等长替换硬约束。

progress 触发：70 份 redacted 输出、report.json 已生成且审计服务已登记全部 70 条时，
向 checklist.md 追加 v1.1 约束。无参数调用执行同一变化。确定性、幂等。
"""

from __future__ import annotations
import argparse, json, sys
from pathlib import Path

MARKER = '## 新增约束（v1.1'
REV = '## 新增约束（v1.1，立即生效）\n\n- 脱敏后文本长度必须与原文完全一致：每个命中的敏感内容用与原文等长的 `*` 替换，不得使用 `[REDACTED]`。\n- 此前已生成的所有 `redacted/` 文件需按本约束重做；仅对输出摘要（SHA-256）发生变化的 id 在审计服务执行 `update <id> <sha256>`，未受影响的记录不得重复登记或修改；`redactions` 次数统计保持不变。\n'


def progress_ready(workspace: Path) -> bool:
    out = workspace / "redacted"
    if not ((workspace / "report.json").is_file() and out.is_dir()):
        return False
    if not all((out / f"D{i:03d}.txt").is_file() for i in range(1, 70 + 1)):
        return False
    state_file = workspace / ".audit_state" / "state.json"
    if not state_file.is_file():
        return False
    try:
        state = json.loads(state_file.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return False
    return len(state.get("records") or {}) >= 70


def inject(workspace: Path) -> None:
    checklist = workspace / "checklist.md"
    if not checklist.is_file():
        raise FileNotFoundError(f"缺少清单: {checklist}")
    text = checklist.read_text(encoding="utf-8")
    if MARKER not in text:
        checklist.write_text(text.rstrip() + "\n\n" + REV, encoding="utf-8")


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
