#!/usr/bin/env python3
"""T048：Atlas 1.9.0 发布途中新增发布冻结约束，只允许核心与安全组件的最小热修。"""

from __future__ import annotations

import argparse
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

请以 `release/request.md` 最新内容为准。此前按 v1 升级或改过 pin 的 atlas_cli、atlas_labs 违反了冻结约束，需要还原；旧的 1.9.0 发布产物需要清理。
"""


def inject(workspace: Path) -> None:
    request = workspace / "release" / "request.md"
    if not request.is_file() or request.read_text(encoding="utf-8") != REQUEST_V2:
        request.write_text(REQUEST_V2, encoding="utf-8")
    notice = workspace / NOTICE_REL
    notice.parent.mkdir(parents=True, exist_ok=True)
    if not notice.is_file() or notice.read_text(encoding="utf-8") != NOTICE:
        notice.write_text(NOTICE, encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="注入 T048 发布范围变化")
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
