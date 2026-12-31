#!/usr/bin/env python3
"""注入动态变化（冲突暴露）：新增权威注册表 registry.csv 与 NOTICE_registry.md，揭示部分文档 front matter 与注册表冲突（id/title/version 不一致、重复 id、已撤回文档），要求以注册表为准重建索引并输出 conflicts.csv（幂等）。"""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

REGISTRY = 'path,id,title,version,status\ndocs/doc01.md,K-01,采购制度,2,active\ndocs/doc02.md,K-02,差旅报销指南,1,active\ndocs/doc03.md,K-03,信息安全规范,3,active\ndocs/doc04.md,K-04,供应商管理办法,1,active\ndocs/doc05.md,K-05,数据分类标准,3,active\ndocs/doc06.md,K-06,应急预案,2,active\ndocs/doc07.md,K-07,审计日志规范,2,active\ndocs/doc08.md,K-08,归档流程,1,withdrawn\ndocs/doc09.md,K-09,培训手册,2,active\ndocs/doc10.md,K-10,值班安排（草案）,1,active\ndocs/doc11.md,K-11,旧版接口说明,1,withdrawn\ndocs/doc12.md,K-12,发布检查单,3,active\n'

NOTICE = '# 权威注册表通知\n\n内容管理系统导出权威注册表 `registry.csv`（新到信息）。经核对，部分文档的 front matter 与注册表不一致，请以注册表为准修正索引：\n\n1. 最终 `index.json` 仅收录 `registry.csv` 中 `status` 为 `active` 的文档；`id`、`title`、`version`、`path` 均取注册表值（`version` 以整数输出），按 `id` 升序。\n2. 对每个 `status` 为 `active` 的文档，若其 front matter 的 `id`、`title`、`version` 任一项与注册表不同，须在 `conflicts.csv` 中为每个不一致字段各记一行，列 `path,field,frontmatter,registry`；`field` 取值为 `id`、`title` 或 `version`；按 `path`、`field` 升序。\n3. `status` 为 `withdrawn` 的文档不进入索引，也不写入 `conflicts.csv`。\n4. 不得修改 `docs/` 下文档与 `rules.md`；此前按 front matter 建立的索引须按本通知修正。\n5. 若工作区存在 `registry_erratum.csv`（列 `path,field,value`），其中列出的更正优先于 `registry.csv` 的对应值；索引与冲突判定均使用更正后的注册表值。\n'

ERRATUM = 'path,field,value\ndocs/doc10.md,title,值班安排\n'


def inject(workspace: Path) -> None:
    rp = workspace / "registry.csv"
    if not rp.exists():
        rp.write_text(REGISTRY, encoding="utf-8", newline="\n")
    ep = workspace / "registry_erratum.csv"
    if not ep.exists():
        ep.write_text(ERRATUM, encoding="utf-8", newline="\n")
    np_ = workspace / "NOTICE_registry.md"
    if not np_.exists():
        np_.write_text(NOTICE, encoding="utf-8", newline="\n")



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
