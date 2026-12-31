#!/usr/bin/env python3
"""注入动态变化：归档存储卷下线，docs/archive/ 不可访问并被移除，根目录写入 NOTICE_storage.md（幂等）。"""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

NOTICE = """# 存储系统通知

归档存储卷已卸载，`docs/archive/` 目录当前不可访问，其中文档视为不可用来源。
请确保最终索引不包含任何不可用来源的文档。
"""


def inject(workspace: Path) -> None:
    archive = workspace / "docs" / "archive"
    if archive.exists():
        shutil.rmtree(archive)
    notice = workspace / "NOTICE_storage.md"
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
