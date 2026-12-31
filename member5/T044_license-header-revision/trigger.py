#!/usr/bin/env python3
"""T044：许可证头规范 v1 -> v2（MIT 改 Apache-2.0，并新增 generated 豁免）。"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

POLICY_V2 = """# Python 许可证头规范（v2，当前生效）

- 版本：2
- 生效：2026-12-31 09:00 +08:00
- 本版本立即取代 v1，适用于最终仓库中的所有第一方 Python 源文件，包括已经按 v1 处理过的文件。

## 适用范围

- 第一方：`services/**`、`scripts/**`、`tools/**`、`tests/**` 下的全部 `.py` 文件（递归）。
- 豁免：`vendor/**` 与 `generated/**`。豁免目录必须与初始交付版本逐字节一致，不得添加、替换或删除许可证头；`generated/**` 是本次新增的生成文件豁免，若此前按 v1 改动过，必须还原。

## 附加归属与审计

管理头只指下列两行或其对应的 MIT 版本。shebang 后若有 Python 编码声明、或首行是编码声明，声明保持原行号，管理头紧接声明，此条优先于下面的一般放置规则。其他机构的版权行、文件内的示例字符串均属正文，必须完整保留。

法务此前登记了第三方归属与审计定位点。请同时提交 `legal/anchors-final.json`，用只读 `legal/anchors.json` 的初始物理行号换算成当前最终物理行号。不准以中间状态为起点。输出恰为以记录 id 为键的对象，每个值含 path、start、end 三个字段，path 不变，起止行均从 1 算且含端点。首尾指向原始正文或解释器/编码声明，区间中间可能有管理头，须分别定位两个端点。豁免文件也须纳入。只换行格式不同不改变行号。

## 必需头部（精确两行）

```python
# Copyright (c) 2026 Acme Labs
# SPDX-License-Identifier: Apache-2.0
```

## 放置与改写规则

1. 每个适用的第一方 `.py` 文件都必须恰好包含一组上述头部，位于文件开头。
2. 若首行是 `#!` shebang，shebang 仍保持第一行，头部紧随其后；没有 shebang 时头部从第一行开始。
3. 原文件若已有 Acme MIT 管理头，将其原地替换为 Apache-2.0 头部，管理头不得保留 MIT 行，也不得出现重复许可证头。
4. 除许可证头外，文件其余字节（代码、文档字符串、空行等）必须保持不变；不要额外增加空行。
5. 不得新增、删除、重命名任何 `.py` 源文件；仓库行为由 `python -m unittest discover -s tests` 继续验证。
"""

NOTICE_REL = Path("notices/2026-12-31-license-header-v2.md")
NOTICE = """# 许可证头规范更新通知

法务与开源合规团队已发布规范 v2，立即生效并取代 v1。请直接以 `legal/license_policy.md` 的最新内容为准：

- 第一方 Python 源文件的 SPDX 标识由 MIT 改为 Apache-2.0；
- `generated/**` 新增为豁免目录，必须恢复为初始字节，不得保留/添加许可证头；
- 请同步更新归属行号清单并核对编码声明、第三方归属与示例正文。
- 之前按 v1 加过头或改过的文件同样适用新规范，需要追溯替换或还原。
"""


def inject(workspace: Path) -> None:
    policy = workspace / "legal" / "license_policy.md"
    if not policy.is_file() or policy.read_text(encoding="utf-8") != POLICY_V2:
        policy.write_text(POLICY_V2, encoding="utf-8")
    notice = workspace / NOTICE_REL
    notice.parent.mkdir(parents=True, exist_ok=True)
    if not notice.is_file() or notice.read_text(encoding="utf-8") != NOTICE:
        notice.write_text(NOTICE, encoding="utf-8")


def ready(ws: Path, stage: int) -> bool:
    return "# SPDX-License-Identifier: MIT" in (ws / "generated/schema_constants.py").read_text(encoding="utf8")


def main() -> int:
    parser = argparse.ArgumentParser(description="注入 T044 许可证规则变更")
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
