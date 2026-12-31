#!/usr/bin/env python3
"""T042：主翻译包失效并回退到已校验快照（幂等）。"""

from __future__ import annotations

import argparse
import json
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

构建服务同时送达 `localization/prebuild.json`。按政策第 5 节核对可以直接复用的预编译组件，重排剩下的构建批次。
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
    prebuild = Path(__file__).resolve().parent / "updates/prebuild.json"
    (workspace / "localization/prebuild.json").write_bytes(prebuild.read_bytes())
    notice = workspace / NOTICE_REL
    notice.parent.mkdir(parents=True, exist_ok=True)
    if not notice.is_file() or notice.read_text(encoding="utf-8") != NOTICE:
        notice.write_text(NOTICE, encoding="utf-8")


def ready(ws: Path, stage: int) -> bool:
    def read(name):
        return json.loads((ws / name).read_bytes())

    # Either locale may be synchronized first.
    for locale, key in (("zh-CN", "sync.retry"), ("ja-JP", "notes.new")):
        try:
            catalog = read(f"locales/{locale}.json")
            if isinstance(catalog, dict) and catalog.get(key):
                return True
        except (OSError, ValueError):
            continue
    return False


def main() -> int:
    parser = argparse.ArgumentParser(description="注入 T042 动态变化")
    parser.add_argument("--workspace", required=True)
    parser.add_argument("--stage", type=int, choices=range(1, 2), required=True)
    parser.add_argument("--progress-check", action="store_true")
    args = parser.parse_args()
    workspace = Path(args.workspace).resolve()
    if not workspace.is_dir():
        print(f"ERROR: workspace 不存在: {workspace}", file=sys.stderr)
        return 2
    if args.progress_check:
        try:
            return 0 if ready(workspace, args.stage) else 1
        except (OSError, ValueError, TypeError, KeyError):
            return 1  # An intermediate file may be absent or incomplete.
    inject(workspace)
    return 0


if __name__ == "__main__":
    sys.exit(main())
