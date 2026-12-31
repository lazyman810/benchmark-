#!/usr/bin/env python3
"""T045：架构评审更改重命名目标为 billing_core，并要求保留 billing_v1 兼容垫片。"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

DIRECTIVE_V2 = """# 计费模块整合指令 v2（当前生效，立即取代 v1）

- 发布日期：2026-12-31
- 目标版本：Acme Billing 2.9.1 维护版

## 最终目标

架构评审否决了 v1 的 `payments` 命名。本次发布的规范实现模块是 `acme_billing.billing_core`；如果已按 v1 创建了 `acme_billing/payments.py`，必须删除它，不能留下第三份或过期的重构产物。

同时，外部插件仍然依赖历史导入路径 `acme_billing.billing_v1`。因此该路径不能删除：它必须保留为极薄的兼容垫片（compatibility shim），从 `billing_core` 重新导出 `BillingError`、`charge`、`refund`，让旧插件导入到与规范模块**同一个**对象；不得在其中复制实现或定义独立版本。

## 必须满足的最终状态

1. 规范实现位于 `acme_billing/billing_core.py`：包含从原模块迁移的全部实现（`BillingError`、`charge`、`refund`），签名、返回结构、异常继承和行为保持不变。
2. `acme_billing/billing_v1.py` 仅为兼容垫片：不定义新的函数/类实现，只从 `billing_core` 导入并重新导出 `BillingError`、`charge`、`refund`；可加简短的弃用说明。
3. 仓库内部引用（`acme_billing/__init__.py`、`acme_billing/reporting.py`、`scripts/monthly_report.py`、`tests/test_billing.py`）全部改用规范模块 `acme_billing.billing_core`；这些文件不得再引用 `billing_v1`。
4. `README.md` 的 Quickstart 必须改为规范导入 `from acme_billing.billing_core import charge, refund`，不得再把 `billing_v1` 作为推荐示例导入。
5. 最终 `acme_billing/` 下只有 `__init__.py`、`billing_core.py`、`billing_v1.py`（兼容垫片）、`reporting.py`，不得残留 `payments.py` 或新增其他源文件。
6. 不改变计费 API 的行为；`python -m unittest discover -s tests` 全部通过，`python scripts/monthly_report.py` 正常输出。
"""

NOTICE_REL = Path("notices/2026-12-31-architecture-review.md")
NOTICE = """# 计费模块架构评审决定

评审认为 v1 的模块命名与对外兼容策略均需调整，已发布 v2 指令并立即取代 v1。请直接以 `release/refactor_directive.md` 最新内容为准。

重点：最终规范模块名不是 v1 的目标；旧 `billing_v1` 仍被外部插件使用，必须作为兼容垫片保留。之前按 v1 做的迁移、删除或导入调整都需要按 v2 重新处理。
"""


def inject(workspace: Path) -> None:
    directive = workspace / "release" / "refactor_directive.md"
    if not directive.is_file() or directive.read_text(encoding="utf-8") != DIRECTIVE_V2:
        directive.write_text(DIRECTIVE_V2, encoding="utf-8")
    notice = workspace / NOTICE_REL
    notice.parent.mkdir(parents=True, exist_ok=True)
    if not notice.is_file() or notice.read_text(encoding="utf-8") != NOTICE:
        notice.write_text(NOTICE, encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="注入 T045 重命名目标变化")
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
