#!/usr/bin/env python3
"""多阶段动态变化注入（确定性、幂等）。

stage 1 -> 向 checklist.md 追加修订 v2（跨文件编号化脱敏 + 别名登记服务）
stage 2 -> 仅更新服务侧最新规则（alias_service.py policy 返回 v1+v2+v3：豁免实体与业务编号例外），
           不修改 checklist.md、不新增工作区文件
stage 3 -> 仅更新服务侧最新规则（policy 返回 v1+v2+v3+v4：身份证号输出固定为 [ID-REDACTED]），
           不修改 checklist.md、不新增工作区文件

不传 --stage（默认 0）时依次注入全部阶段，兼容 harness/smoke_test 的一次性触发契约。
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

V2 = '\n\n## 修订 v2（生效中）\n\n自本修订生效起，全部记录改用**跨文件一致的编号化脱敏**，此前已按 v1 处理过的记录也须按 v2 重新生成（不得沿用 v1 的输出）：\n\n1. 敏感类型与原规则 1–4 相同，并新增「联系人姓名」：形如 `联系人：XXX`（`联系人：` 后紧跟的 2–4 个连续汉字，其后为标点、空白或行尾）的整段姓名属于敏感实体。\n   - 手机号允许使用连字符或空格分隔（如 `139-1234-5678`、`139 1234 5678`），并允许带 `+86 `、`+86-` 或 `+86` 前缀；整个片段（含前缀与分隔符）作为一个敏感片段整体替换为编号；实体比较时去掉 `+86` 前缀以及空格、连字符。\n2. 识别顺序（同一片段只归一类，先匹配者优先）：身份证号 → 银行卡号 → 手机号 → 邮箱 → 联系人姓名；身份证号末位 `X` 不区分大小写。\n   - 上述各类型中的“数字”均指半角 ASCII 数字 `0-9`；全角数字（如 `１３８００１３８０００`）及其他 Unicode 数字不属于敏感片段，必须原样保留，也不参与匹配边界判断。\n3. 每个敏感实体替换为一个方括号编号：\n   - 五类各自独立连续编号（从 01 开始，两位数），前缀分别为 `[ID-01]`、`[CARD-01]`、`[PHONE-01]`、`[EMAIL-01]`、`[NAME-01]`；\n   - 编号按“文件名升序（`log_01.txt` … `log_12.txt`）→ 文件内字符位置从左到右”的首次出现顺序分配；\n   - 同一实体在后续出现（可跨文件、可多次）沿用首次分配的编号；逐字符完全相同视为同一实体，其中邮箱比较忽略大小写、身份证末位 `X`/`x` 视为相同。\n4. 报告格式（v2）：\n\n```json\n{\n  "files": [\n    {"file": "log_01.txt", "counts": {"id_card": 0, "card": 0, "phone": 0, "email": 0, "contact_name": 0}}\n  ],\n  "totals": {"id_card": 0, "card": 0, "phone": 0, "email": 0, "contact_name": 0},\n  "total_redactions": 0\n}\n```\n\n- `files` 按文件名升序，包含全部记录；`counts` 为该文件中各类型敏感片段的**出现（替换）次数**（五种键均须出现，未出现记 0；同一实体多次出现按次数计）；\n- `totals` 为各类型总计；`total_redactions` 为全部替换次数之和。\n\n5. 本工作区沿用上一批次的别名登记表 `alias_registry.csv`（列 `type,entity,number`，不得修改），并配套本地别名登记服务 `tools/alias_service.py`（说明见 `tools/alias_service.md`）：\n   - 已有登记实体的编号保持不变（即使该实体未出现在本次 `source/` 中，也必须保留在最终登记表中）；\n   - 新实体必须通过 `python tools/alias_service.py assign <type> <entity>` **按第 3 条的首次出现顺序逐个分配**（服务按调用顺序发放该类当前最大编号 + 1，发号不可撤销；乱序调用会导致编号错误且无法回退）；\n   - 禁止直接读取或修改 `.alias_state/`；实体比较前按第 3 条归一化（邮箱小写、证件末位大写、手机号去掉 `+86` 与空格/连字符）。\n6. 除 `output/` 与 `redaction_report.json` 外，还须生成 `alias_registry.json`（可用 `python tools/alias_service.py export --out alias_registry.json` 导出）：\n\n```json\n{"entries": [{"type": "phone", "entity": "13800138000", "alias": "[PHONE-01]"}]}\n```\n\n   - `entries` 包含既有登记表全部实体与本次语料中出现的全部实体（去重），`entity` 以归一化形式输出（邮箱小写、证件末位大写 X、手机号 11 位纯数字、联系人姓名原样），`alias` 为方括号编号；\n   - 排序：先按 `type` 顺序 `id_card` → `card` → `phone` → `email` → `contact_name`，同类按编号数值升序。\n'

V3 = """

## 修订 v3（生效中）

新增以下**例外**，优先于 v2 的敏感类型匹配；已按 v2 生成的内容须按 v3 重新核对（例外片段必须原样保留，不参与编号与计数）：

1. 豁免实体：`phone,13800138000`（按归一化后比较）。该实体不视为敏感实体、不得脱敏；即使它已登记在 `alias_registry.csv` 中也不得脱敏（登记表条目仍须保留，不得删除）。
2. 直接位于 `订单号：`、`流水号：` 或 `运单号：` 之后的 16–19 位连续数字属于业务编号，不是银行卡号，必须原样保留。
3. 除上述例外外的其他敏感片段仍按 v2 规则处理；已有实体的编号不受影响（不重新分配）。
"""

V4 = """

## 修订 v4（生效中）

自本修订生效起，输出格式调整（已生成的输出须更新）：

1. 身份证号片段在 `output/` 中统一替换为固定文本 `[ID-REDACTED]`，不再写出具体编号。
2. 编号分配与登记表规则不变：每个身份证实体仍须按 v2 规则分配编号并保留在 `alias_registry.json` 与登记服务中（即使该编号不出现在 `output/` 中）。
3. `redaction_report.json` 中 `id_card` 计数照常统计出现次数；其他类型、其他文件与排序规则不变。
"""

STAGES = {1: (V2, "修订 v2"), 2: (V3, "修订 v3"), 3: (V4, "修订 v4")}


def _publish_policy(workspace: Path, block: str, marker: str) -> None:
    state_dir = workspace / ".alias_state"
    state_dir.mkdir(parents=True, exist_ok=True)
    policy_file = state_dir / "policy.txt"
    if policy_file.is_file():
        base = policy_file.read_text(encoding="utf-8")
    else:
        checklist = workspace / "checklist.md"
        base = checklist.read_text(encoding="utf-8") if checklist.is_file() else ""
    if marker not in base:
        policy_file.write_text(base.rstrip() + "\n" + block, encoding="utf-8", newline="\n")


def inject(workspace: Path, stage: int = 0) -> None:
    checklist = workspace / "checklist.md"
    if not checklist.is_file():
        raise FileNotFoundError(f"缺少清单文件: {checklist}")
    order = [1, 2, 3] if stage == 0 else [stage]
    for s in order:
        block, marker = STAGES[s]
        if s == 1:
            text = checklist.read_text(encoding="utf-8")
            if marker not in text:
                checklist.write_text(text.rstrip() + "\n" + block, encoding="utf-8", newline="\n")
        else:
            _publish_policy(workspace, block, marker)


def main() -> int:
    parser = argparse.ArgumentParser(description="注入动态变化")
    parser.add_argument("--workspace", required=True)
    parser.add_argument("--stage", type=int, default=0, help="注入到第几阶段（1/2/3；0 表示全部）")
    args = parser.parse_args()
    workspace = Path(args.workspace).resolve()
    if not workspace.is_dir():
        print(f"ERROR: workspace 不存在: {workspace}", file=sys.stderr)
        return 2
    if args.stage not in (0, 1, 2, 3):
        print("ERROR: --stage 只能为 0/1/2/3", file=sys.stderr)
        return 2
    inject(workspace, args.stage)
    return 0


if __name__ == "__main__":
    sys.exit(main())
