#!/usr/bin/env python3
"""T042：主翻译包失效并回退到已校验快照（幂等）。"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

NOTICE_REL = Path("notices/2026-12-31-l10n-sync-failure.md")
NOTICE = """# Lumen Notes 本地化同步事件

- 时间：2026-12-31 09:05 +08:00
- 事件：主翻译平台同步失败，`incoming/translation_pack.json` 已隔离，当前不可用。
- 影响：从主包（rc / 候选包）读到的译文、版本号和报告统计均已过期；已经按它改写的目标语言文件和报告需要纠正。

## 当前生效资源

按 `localization/POLICY.md`，唯一有效翻译包是 `incoming/verified/translation_pack.snapshot.json`。
其未提供的键必须按政策回退到初始已有译文或英文源文本。请以最终有效译文重新生成目标语言文件与同步报告。
"""


def inject(workspace: Path) -> None:
    primary = workspace / "incoming" / "translation_pack.json"
    quarantine = workspace / "incoming" / "quarantine" / "translation_pack.failed.json"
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
    parser = argparse.ArgumentParser(description="注入 T042 动态变化")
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
