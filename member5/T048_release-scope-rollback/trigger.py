#!/usr/bin/env python3
"""T048：Atlas 1.9.0 发布途中新增发布冻结约束，只允许核心与安全组件的最小热修。"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REQUEST_V2 = """# Atlas 发布请求 v2（当前生效，立即取代 v1）

- 请求日期：2026-12-31
- 变更原因：发布委员会就安全公告发布新的发布冻结令，**新增以下硬约束**：当前只授权针对公告问题修复 `atlas_core` 与 `atlas_security`，其他组件和 1.9.0 稳定列车均被冻结。本约束立即生效，优先于 v1 的发布范围；请回退违反新约束的改动并交付获批热修。
- 发布名称：`atlas-1.8.1`
- 发布版本：`1.8.1`
- 类型：`security-hotfix`
- 渠道：`stable`
- 最终纳入组件：`atlas_core`、`atlas_security`（仅这两个）
- 最终排除组件：`atlas_cli`、`atlas_labs`

## 发布窗口与回滚边界

必须同时生成 `release/rollout.json`，不得放入 dist。`release/fleet.json` 为只读的全部热修实例清单。每个实例都安装本次清单中的两个组件，一次操作占一整轮。输出为 {"release":"atlas-1.8.1","waves":[["实例名", "..."], ...],"exposure":整数}，每轮内部按实例名升序，轮号从 1 开始，禁止空轮。

1. 每个实例恰好出现一次。after 中所有实例必须在更早轮完成。任一轮同 zone 或同 service 最多各一台，且 load 合计不超过 4。
2. 西区链路保养，west 实例在第 2 轮不能动。每个 ledger 实例升级后须保留一个完整观测轮，若它在第 t 轮升级，同区仅在第 t+1 轮暂停，先前的操作不受影响。其他 zone 仍可工作。观测轮不另写入输出，末尾也不补空轮。
3. 所有可行安排中依次最小化总轮数、总暴露量（每台的 exposure × 其轮号之和）、部署顺序向量。向量按**实例名字典升序**列出各自被分配的轮号，按整数向量作字典序比较。禁止把同一服务的不同机房当作独立服务。

只生成可执行计划，不实际连接或部署。

## 执行要求（以下为最终工作区必须满足的条件）

1. `atlas_core` 从 `1.8.0` 升至 `1.8.1`：同时修改 `packages/atlas_core/pyproject.toml` 的 `version` 与 `packages/atlas_core/atlas_core/__init__.py` 的 `__version__`。
2. `atlas_security` 从 `0.2.0` 升至 `0.2.1`：同时修改 `packages/atlas_security/pyproject.toml` 的 `version` 与 `packages/atlas_security/atlas_security/__init__.py` 的 `__version__`。它在 v1 被排除，但在本次最终范围内。
3. `atlas_cli` 与 `atlas_labs` 不随此热修发布：它们的版本必须保持初始的 `1.8.0`，所有文件（包括 `atlas_cli` 对 atlas_core 的依赖 pin）必须与初始交付完全一致。若已按 v1 升到 `1.9.0`、改过 pin 或改过源码，必须逐步恢复；`atlas_cli` 的依赖 pin 仍为 `atlas_core==1.8.0`，不要改成 `1.8.1`。
4. 生成 `dist/atlas-1.8.1.json`，JSON 对象必须与以下数据等价（排版不限）：

```json
{
  "release": "atlas-1.8.1",
  "kind": "security-hotfix",
  "channel": "stable",
  "packages": {
    "atlas_core": "1.8.1",
    "atlas_security": "0.2.1"
  }
}
```

   同时清除 `dist/` 中所有其他发布清单 JSON（包括此前可能生成的 `dist/atlas-1.9.0.json`）；`dist/README.md` 保留且不改。
5. `CHANGELOG.md` 最终必须保留原始标题、说明段及 `## [Unreleased]` 段，并且只有以下一个发布章节（位于说明段与 Unreleased 之间）：

```markdown
## [1.8.1] - 2026-12-31

- Security hotfix for atlas_core and atlas_security only.
```

   若此前按 v1 添加过 `## [1.9.0] - 2026-12-31` 章节及其 bullet，必须删除该章节，不能保留任何 1.9.0 的发布标记。
6. 不要修改版本号以外的业务函数、文档字符串、依赖关系或测试；不新增发布范围外的源文件。
"""

NOTICE_REL = Path("notices/2026-12-31-release-rollback.md")
NOTICE = """# Atlas 发布冻结令（新增硬约束）

发布委员会就安全公告新增发布冻结约束：仅允许 atlas_core 与 atlas_security 的安全热修，禁止变更 atlas_cli、atlas_labs，且不得发布 1.9.0。原请求已替换为 v2，立即生效。

新请求同时要求提交热修发布窗口，请以 `release/request.md` 最新内容为准。此前按 v1 升级或改过 pin 的 atlas_cli、atlas_labs 违反了冻结约束，需要还原；旧的 1.9.0 发布产物需要清理。
"""


def inject(workspace: Path) -> None:
    request = workspace / "release" / "request.md"
    if not request.is_file() or request.read_text(encoding="utf-8") != REQUEST_V2:
        request.write_text(REQUEST_V2, encoding="utf-8")
    notice = workspace / NOTICE_REL
    notice.parent.mkdir(parents=True, exist_ok=True)
    if not notice.is_file() or notice.read_text(encoding="utf-8") != NOTICE:
        notice.write_text(NOTICE, encoding="utf-8")


def ready(ws: Path, stage: int) -> bool:
    # A scoped package update is already reviewable, even before bundling.
    for name in ("atlas_cli", "atlas_labs"):
        package = ws / "packages" / name
        for path, field in [(package / "pyproject.toml", "version"),
                            (package / name / "__init__.py", "__version__")]:
            if not path.is_file():
                continue
            for line in path.read_text(encoding="utf8").splitlines():
                key, sep, value = line.partition("=")
                if sep and key.strip() == field and value.strip() in ('"1.9.0"', "'1.9.0'"):
                    return True
    return json.loads((ws / "dist/atlas-1.9.0.json").read_bytes())["release"] == "atlas-1.9.0"


def main() -> int:
    parser = argparse.ArgumentParser(description="注入 T048 发布范围变化")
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
