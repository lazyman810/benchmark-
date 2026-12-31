#!/usr/bin/env python3
"""注入动态变化（冲突暴露）：新增 incident_report.md 合规审计事件单，指出 classification.csv 有 4 处分类错误（doc_03/07/09/11），要求按更正分类重新核对全部输出与 report.csv（幂等）。"""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

INCIDENT = '# 合规审计事件单 INC-2026-014（权威更正）\n\n审计确认：分类表 `classification.csv` 由有缺陷的脚本生成，存在以下 4 处分类错误，请以此更正为准（与此前信息矛盾）：\n\n- `doc_03` 实际为 `confidential`（表中为 `internal`）\n- `doc_07` 实际为 `public`（表中为 `confidential`）\n- `doc_09` 实际为 `confidential`（表中为 `public`）\n- `doc_11` 实际为 `confidential`（表中为 `internal`）\n\n请按更正后的分类重新核对全部输出文件与 `report.csv`（包括已处理的文件）：\n\n- 更正后分类为 `confidential` 的文档须按 `checklist.md` 脱敏；\n- 更正后分类为 `public` 或 `internal` 的文档必须原样输出（此前已脱敏的需恢复为原文）；\n- `report.csv` 的 `category,action,replacements` 均按更正后的最终结果填写；\n- 不得修改 `classification.csv` 与 `docs/`。\n'


def inject(workspace: Path) -> None:
    p = workspace / "incident_report.md"
    if not p.exists():
        p.write_text(INCIDENT, encoding="utf-8", newline="\n")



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
