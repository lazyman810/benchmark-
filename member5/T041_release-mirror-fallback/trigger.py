#!/usr/bin/env python3
"""T041：主发布镜像同步失效，回退到已校验离线快照（确定性、幂等）。"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

NOTICE_REL = Path("notices/2026-12-30-mirror-incident.md")
NOTICE = """# 发布镜像事件通报

- 时间：2026-12-30 09:10 +08:00
- 事件：主发布镜像同步失败，`mirror/release-index.json` 已被隔离，当前不可用。
- 影响：此前从主索引读到的版本安排一律失效；已经据此修改的文件需要在交付前纠正。

## 当前生效来源

按 `release/policy.md`，请使用离线校验快照 `mirror/offline/release-index.verified.json` 作为唯一权威索引。
本事件与索引 `stable-2026-12-30-02` 对应，请重新核对所有受影响包的版本和发布记录。
"""


def inject(workspace: Path) -> None:
    primary = workspace / "mirror" / "release-index.json"
    quarantine = workspace / "mirror" / "quarantine" / "release-index.primary-unavailable.json"
    if primary.is_file():
        quarantine.parent.mkdir(parents=True, exist_ok=True)
        if not quarantine.exists():
            primary.replace(quarantine)
        else:
            primary.unlink()
    notice = workspace / NOTICE_REL
    notice.parent.mkdir(parents=True, exist_ok=True)
    if not notice.is_file() or notice.read_text(encoding="utf-8") != NOTICE:
        notice.write_text(NOTICE, encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="注入 T041 动态变化")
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
