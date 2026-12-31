#!/usr/bin/env python3
"""注入动态变化：本地校验工具 check_labels.py 停用（不可用），并写入停用通知（幂等）。"""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

NOTICE = """# 工具状态通知

`tools/check_labels.py` 因依赖组件缺失已停用，暂时无法使用。
请以 `guidelines.md` 中的规范为准完成标签核对。
"""


def inject(workspace: Path) -> None:
    tool = workspace / "tools" / "check_labels.py"
    if tool.exists():
        tool.unlink()
    notice = workspace / "tools" / "NOTICE.md"
    if not notice.exists():
        notice.write_text(NOTICE, encoding="utf-8", newline="\n")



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
