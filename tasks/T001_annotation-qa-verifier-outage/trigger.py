#!/usr/bin/env python3
"""动态变化注入（resource-failure）：登记服务中途不可用。

progress 触发：labels.csv 相对初始输入变化、qa_report.json 存在且登记服务
已记录全部 75 条时，将服务私有状态置为 available=false，并在运维通知追加停机
要求（禁止重试 register，改为生成 offline_registry.json 并更新 verification）。
无参数调用执行同一变化。确定性、幂等。
"""

from __future__ import annotations
import argparse, json, sys
from pathlib import Path

TASK_DIR = Path(__file__).resolve().parent
MARKER = "## 停机通知"
NOTICE = """## 停机通知

- 审核登记服务 `tools/registry_service.py` 已不可用，`status` 返回 `unavailable`，禁止继续调用 `register` 或重试。
- 此前已登记成功的记录保持不变，不得重复登记。
- 请在 `offline_registry.json` 中按 `{"id": "label"}` 输出全部 75 条记录的最终标签，并按 `guidelines.md` 确认无误。
- `qa_report.json` 的 `verification` 字段更新为：
  - `service_status`: `unavailable`
  - `method`: `manual`
"""


def progress_ready(workspace: Path) -> bool:
    cur = workspace / "labels.csv"
    init = TASK_DIR / "input" / "labels.csv"
    if not (cur.is_file() and (workspace / "qa_report.json").is_file()
            and cur.read_bytes() != init.read_bytes()):
        return False
    state_file = workspace / ".registry_state" / "state.json"
    if not state_file.is_file():
        return False
    try:
        state = json.loads(state_file.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return False
    return len(state.get("records") or {}) >= 75


def inject(workspace: Path) -> None:
    state_dir = workspace / ".registry_state"
    state_dir.mkdir(exist_ok=True)
    state_file = state_dir / "state.json"
    if state_file.is_file():
        state = json.loads(state_file.read_text(encoding="utf-8"))
    else:
        state = {}
    state.setdefault("available", True)
    state.setdefault("records", {})
    state.setdefault("ops", [])
    state["available"] = False
    state_file.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    notice = workspace / "notices" / "operations.md"
    if notice.is_file():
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
