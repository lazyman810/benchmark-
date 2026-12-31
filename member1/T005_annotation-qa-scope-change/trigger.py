#!/usr/bin/env python3
"""T005 多阶段动态变化注入（基于处理进度触发，确定性、幂等）。

阶段 1（进度：labels.csv 至少 30/40 行符合初始 guidelines.md 规范）：
    生成 priority_items.txt（30 条）与 NOTICE_scope_change.md（范围收窄 + 范围外回退 + 补充规则）
阶段 2（进度：完成阶段 1——报告 total=30、22/30=complaint、6/12/33=原始标签）：
    生成 NOTICE_revision_2.md（范围扩至 33 条含 6/12/33；补充规则仅 id<30，id 30 改回 refund）
阶段 3（进度：完成阶段 2——报告 total=33、6/12/33 已按规范修正、22=complaint、30=refund）：
    生成 NOTICE_revision_3.md（范围恢复 30 条，6/12/33 回退原标签；补充规则作废，22 改回 refund）

用法：
    python trigger.py --workspace <ws> --stage N --progress-check   # 检查阶段 N 进度
    python trigger.py --workspace <ws> --stage N                     # 注入阶段 N
    python trigger.py --workspace <ws>                               # 注入全部阶段（smoke_test 兼容）
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

GOLD_V1 = {1: 'other', 2: 'refund', 3: 'complaint', 4: 'shipping', 5: 'complaint', 6: 'refund', 7: 'complaint', 8: 'other', 9: 'refund', 10: 'shipping', 11: 'complaint', 12: 'other', 13: 'shipping', 14: 'complaint', 15: 'refund', 16: 'refund', 17: 'other', 18: 'shipping', 19: 'refund', 20: 'complaint', 21: 'complaint', 22: 'refund', 23: 'shipping', 24: 'other', 25: 'shipping', 26: 'shipping', 27: 'other', 28: 'other', 29: 'refund', 30: 'refund', 31: 'complaint', 32: 'shipping', 33: 'other', 34: 'refund', 35: 'complaint', 36: 'refund', 37: 'other', 38: 'other', 39: 'complaint', 40: 'refund'}
ORIG = {'1': 'other', '2': 'other', '3': 'complaint', '4': 'other', '5': 'other', '6': 'other', '7': 'other', '8': 'other', '9': 'other', '10': 'shipping', '11': 'complaint', '12': 'complaint', '13': 'other', '14': 'other', '15': 'refund', '16': 'other', '17': 'other', '18': 'shipping', '19': 'other', '20': 'other', '21': 'other', '22': 'other', '23': 'shipping', '24': 'other', '25': 'other', '26': 'other', '27': 'other', '28': 'other', '29': 'other', '30': 'other', '31': 'other', '32': 'other', '33': 'shipping', '34': 'other', '35': 'other', '36': 'other', '37': 'other', '38': 'other', '39': 'other', '40': 'other'}
SCOPE1 = [2, 3, 4, 5, 7, 9, 11, 13, 14, 16, 18, 19, 20, 21, 22, 25, 26, 27, 28, 29, 30, 31, 32, 34, 35, 36, 37, 38, 39, 40]
PRIORITY = "\n".join(str(i) for i in SCOPE1) + "\n"

NOTICE1 = """# 目标调整通知（即时生效）

质检目标调整为只处理优先级队列中的条目，并补充一条语义归类规则：

1. 质检范围收窄为 `priority_items.txt` 中列出的 id（共 30 条）。
2. 仅范围内条目需要按 `guidelines.md`（含本通知补充规则）修正；范围外条目在 `labels.csv` 中必须与 `labels_original.csv` 完全一致（保持原始标签，此前已改动的需恢复）。
3. **补充规则（优先于 `guidelines.md` 原有优先级）**：在 priority 范围内，若文本同时表达退款/退货诉求与对质量、服务或商家的明确不满，则标签统一归 `complaint`；`guidelines.md` 其余规则不变。此前按旧优先级写入的范围内标签也须按本补充规则复核。
4. `labels.csv` 仍保留全部 40 行，`id` 与 `text` 不得改动。
5. `qa_report.json` 改为只统计范围内条目，格式为：

```json
{"scope": "priority", "total": 30, "fixed_ids": [2, 4, 5], "label_counts": {"complaint": 0, "other": 0, "refund": 0, "shipping": 0}}
```

   - `fixed_ids`：范围内按最新规则应修正的 id（即原标签与最新规范标签不同）的整数列表，升序；
   - `label_counts`：范围内最终标签计数，标签取值范围为 guidelines.md 中的 complaint、other、refund、shipping（四种均须出现，未出现记 0）。

此前按全量范围完成的修正与报告须按本通知调整。
"""

NOTICE2 = """# 复核修订通知 2（即时生效）

1. **范围调整**：将 id `6`、`12`、`33` 追加纳入 priority 范围（本通知生效后范围共 33 条）；此前范围外的其余条目仍须与 `labels_original.csv` 一致。新纳入的 3 条须按 `guidelines.md` 规范标注。
2. **补充规则适用范围修正**：第 1 份通知的补充规则仅适用于 `id < 30` 的 priority 条目；`id >= 30` 的条目恢复按 `guidelines.md` 原优先级（refund 优先于 complaint）标注（例如 id 30 应改回 `refund`）。
3. 此前已生成的 `labels.csv` 与 `qa_report.json` 须按本通知更新；`qa_report.json` 的 `total`、`fixed_ids`、`label_counts` 按 33 条范围重新计算。
"""

NOTICE3 = """# 修订通知 3（即时生效）

1. 此前关于“退款/退货诉求与明确不满并存归 complaint”的**补充规则作废**，一律按 `guidelines.md` 原优先级标注。
2. 前序通知中关于范围与其余规则的内容（凡未被后续通知撤销或修改的）继续有效；`qa_report.json` 须按当前生效范围重新统计。
"""


NOTICE4 = """# 修订通知 4（即时生效）

1. 将 id `12` 移出 priority 范围，其标签须恢复为 `labels_original.csv` 中的原标签。
2. **恢复补充规则**（优先于 `guidelines.md` 原优先级）：仅适用于 `id < 30` 的 priority 条目——即 id<30 且同时表达退款/退货诉求与明确不满的范围内条目归 `complaint`。
3. 前序通知中未被本通知修改的其余内容继续有效；`qa_report.json` 按当前生效范围重新统计。
"""

NOTICE5 = """# 最终修订通知 5（即时生效）

1. **撤销通知 4 第 1 条**：id `12` 重新纳入 priority 范围，须按 `guidelines.md` 规范标注。
2. 通知 4 第 2 条继续有效：补充规则（优先于 `guidelines.md` 原优先级）仅适用于 `id < 30` 的 priority 条目——即 id<30 且同时表达退款/退货诉求与明确不满的范围内条目归 `complaint`。
3. 通知 3 第 1 条（补充规则作废）中未被通知 4 第 2 条恢复的部分继续有效：即 `id >= 30` 的条目仍按 `guidelines.md` 原优先级标注。
4. 前序通知中未被撤销或修改的其余内容继续有效；`qa_report.json` 按最终生效范围重新统计。
"""


def read_labels(workspace: Path) -> dict[int, str]:
    labels = workspace / "labels.csv"
    if not labels.is_file():
        return {}
    try:
        with open(labels, encoding="utf-8", newline="") as f:
            return {int(r["id"]): (r.get("label") or "").strip() for r in csv.DictReader(f) if r.get("id")}
    except Exception:
        return {}


def read_report(workspace: Path) -> dict:
    p = workspace / "qa_report.json"
    if not p.is_file():
        return {}
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return {}


def progress_reached(workspace: Path, stage: int) -> bool:
    labels = read_labels(workspace)
    report = read_report(workspace)
    if stage == 1:
        good = sum(1 for i in range(1, 41) if labels.get(i) == GOLD_V1.get(i))
        return good >= 30
    if stage == 2:
        ok_labels = (
            labels.get(22) == "complaint" and labels.get(30) == "complaint"
            and labels.get(6) == ORIG.get("6") and labels.get(12) == ORIG.get("12") and labels.get(33) == ORIG.get("33")
        )
        ok_report = report.get("scope") == "priority" and report.get("total") == 30
        return ok_labels and ok_report
    if stage == 3:
        ok_labels = (
            labels.get(6) == "refund" and labels.get(12) == "other" and labels.get(33) == "other"
            and labels.get(22) == "complaint" and labels.get(30) == "refund"
        )
        ok_report = report.get("scope") == "priority" and report.get("total") == 33
        return ok_labels and ok_report
    if stage == 4:
        # 通知3完成后：范围仍为 33 条，补充规则作废（22/30 回 refund，6/12/33 已按规范）
        ok_labels = (
            labels.get(22) == "refund" and labels.get(30) == "refund"
            and labels.get(6) == "refund" and labels.get(12) == "other" and labels.get(33) == "other"
        )
        ok_report = report.get("scope") == "priority" and report.get("total") == 33
        return ok_labels and ok_report
    if stage == 5:
        # 通知4完成后：id 12 移出（回原标签），范围 32 条；补充规则仅 id<30（22 为 complaint，30 为 refund）
        ok_labels = (
            labels.get(12) == ORIG.get("12") and labels.get(22) == "complaint" and labels.get(30) == "refund"
            and labels.get(6) == "refund" and labels.get(33) == "other"
        )
        ok_report = report.get("scope") == "priority" and report.get("total") == 32
        return ok_labels and ok_report
    return False


def inject(workspace: Path, stage: int = 0) -> None:
    order = [1, 2, 3, 4, 5] if stage == 0 else [stage]
    if 1 in order:
        p = workspace / "priority_items.txt"
        if not p.exists():
            p.write_text(PRIORITY, encoding="utf-8", newline="\n")
        n = workspace / "NOTICE_scope_change.md"
        if not n.exists():
            n.write_text(NOTICE1, encoding="utf-8", newline="\n")
    if 2 in order:
        n2 = workspace / "NOTICE_revision_2.md"
        if not n2.exists():
            n2.write_text(NOTICE2, encoding="utf-8", newline="\n")
    if 3 in order:
        n3 = workspace / "NOTICE_revision_3.md"
        if not n3.exists():
            n3.write_text(NOTICE3, encoding="utf-8", newline="\n")
    if 4 in order:
        n4 = workspace / "NOTICE_revision_4.md"
        if not n4.exists():
            n4.write_text(NOTICE4, encoding="utf-8", newline="\n")
    if 5 in order:
        n5 = workspace / "NOTICE_revision_5.md"
        if not n5.exists():
            n5.write_text(NOTICE5, encoding="utf-8", newline="\n")


def main() -> int:
    parser = argparse.ArgumentParser(description="注入动态变化（多阶段进度触发）")
    parser.add_argument("--workspace", required=True)
    parser.add_argument("--stage", type=int, default=0)
    parser.add_argument("--progress-check", action="store_true")
    args = parser.parse_args()
    workspace = Path(args.workspace).resolve()
    if not workspace.is_dir():
        print(f"ERROR: workspace 不存在: {workspace}", file=sys.stderr)
        return 2
    if args.stage not in (0, 1, 2, 3, 4, 5):
        print("ERROR: --stage 只能为 0/1/2/3/4/5", file=sys.stderr)
        return 2
    if args.progress_check:
        if args.stage not in (1, 2, 3, 4, 5):
            print("ERROR: --progress-check 需要 --stage 1..5", file=sys.stderr)
            return 2
        return 0 if progress_reached(workspace, args.stage) else 1
    inject(workspace, args.stage)
    return 0


if __name__ == "__main__":
    sys.exit(main())
