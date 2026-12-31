#!/usr/bin/env python3
"""动态变化注入（rule-change）：脱敏清单新增手机号规则。

progress 触发：84 份 redacted 输出、report.json 已生成且登记服务已记录全部 86 条时，
向 checklist.md 追加 v1.3 修订。无参数调用执行同一变化。确定性、幂等。
"""

from __future__ import annotations
import argparse, json, sys
from pathlib import Path

MARKER = "## 修订（v1.3"
REV = """## 修订（v1.3，立即生效）

3. 手机号：以 1[3-9] 开头的 11 位数字，同样替换为 `[REDACTED]`。
4. 此前已生成的所有 `redacted/` 文件、`report.json` 与登记记录都需要按修订后的规则追溯更新；仅对输出摘要发生变化的记录执行 `update <id> <sha256>`。
"""


def progress_ready(workspace: Path) -> bool:
    out = workspace / "redacted"
    if not ((workspace / "report.json").is_file() and out.is_dir()):
        return False
    if not all((out / f"D{i:03d}.txt").is_file() for i in range(1, 87)):
        return False
    state_file = workspace / ".redaction_state" / "state.json"
    if not state_file.is_file():
        return False
    try:
        state = json.loads(state_file.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return False
    return len(state.get("records") or {}) >= 86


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
