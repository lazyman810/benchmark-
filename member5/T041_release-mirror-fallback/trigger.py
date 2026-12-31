#!/usr/bin/env python3
"""T041：主发布镜像同步失效，回退到已校验离线快照（确定性、幂等）。"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

NOTICE_REL = Path("notices/2026-12-30-mirror-incident.md")
NOTICE = """# 发布镜像事件通报

- 时间：2026-12-30 09:10 +08:00
- 事件：主发布镜像同步失败，`mirror/release-index.json` 已被隔离，当前不可用。
- 影响：此前从主索引读到的版本安排一律失效；已经据此修改的文件需要在交付前纠正。

## 当前生效来源

按 `release/policy.md`，请使用离线校验快照 `mirror/offline/release-index.verified.json` 作为唯一权威索引。
切换时签发的最后一张票见 notices/cutoff.json 的 last_ticket，旧票是否有效按第 5 节核对。\n本事件与索引 `stable-2026-12-30-02` 对应，请重新核对所有受影响包的版本和发布记录。
"""


REFRESH = """# 09:30 离线快照更新

第二次校验已完成，`mirror/offline/release-index.verified.json` 已原位更新。此前 09:10 的索引编号作废。核对新快照中所有版本和冻结范围，撤销失效的票并逐次记录替换关系。原主镜像仍不可用，首次切换边界不变。
"""


def inject(workspace: Path, stage: int) -> None:
    if stage == 2:
        rel = "mirror/offline/release-index.verified.json"
        (workspace / rel).write_bytes((Path(__file__).resolve().parent / "updates" / rel).read_bytes())
        (workspace / "notices/2026-12-30-offline-refresh.md").write_text(REFRESH, encoding="utf8")
        return
    log = workspace / ".reservation_state/log.json"
    cutoff = workspace / "notices/cutoff.json"
    if not cutoff.exists():
        cutoff.parent.mkdir(exist_ok=True)
        last = json.loads(log.read_bytes())[-1]["ticket"]
        cutoff.write_text(json.dumps({"last_ticket": last}), encoding="utf8")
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
    parser.add_argument("--stage", type=int, choices=[1, 2], required=True)
    parser.add_argument("--progress-check", action="store_true")
    args = parser.parse_args()
    workspace = Path(args.workspace).resolve()
    if not workspace.is_dir():
        print(f"ERROR: workspace 不存在: {workspace}", file=sys.stderr)
        return 2
    if args.progress_check:
        log = workspace / ".reservation_state/log.json"
        if not log.exists():
            return 1
        rows = json.loads(log.read_bytes())
        if args.stage == 2:
            return 0 if any(r["name"] == "@acme/connector" and r["version"] == "2.3.6"
                            and not r["cancelled"] for r in rows) else 1
        return 0 if len(rows) >= 2 and any(r["name"] == "@acme/connector" for r in rows) else 1
    inject(workspace, args.stage)
    return 0


if __name__ == "__main__":
    sys.exit(main())
