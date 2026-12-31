#!/usr/bin/env python3
"""多标注员结果合并脚本 —— 实现 guidelines.md 修订 v2（生效中）。

v2 规则要点：
1. 有效记录数 < 2 的 item_id 最终标签为 `review`（低置信条目），不再按后续规则计算。
2. 有效记录 >= 2 时：若存在 `level == senior` 的有效记录，则只在 senior 有效记录中统计多数票；
   否则在全部有效记录中统计多数票。
3. 最高票并列 -> `review`。
4. merge_report.json 增加 `low_conf_items`（有效记录 < 2 的 item_id，升序）。
"""
import csv
import json
from collections import Counter, defaultdict

IN = "annotations.csv"
OUT_CSV = "merged.csv"
OUT_JSON = "merge_report.json"
LABELS = ["abuse", "ok", "review", "spam"]
TIE_LABEL = "review"
MIN_VALID = 2  # v2 规则 1


def load_rows(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def is_valid(r):
    # 规则：status 为 void 的记录不参与合并
    return (r.get("status") or "").strip().lower() != "void"


def majority(rows):
    counts = Counter(r["label"].strip() for r in rows)
    if not counts:
        return TIE_LABEL
    top = max(counts.values())
    leaders = [lab for lab, c in counts.items() if c == top]
    if len(leaders) > 1:  # 规则 3：最高票并列
        return TIE_LABEL
    return leaders[0]


def merge(rows):
    groups = defaultdict(list)
    for r in rows:
        if is_valid(r):
            groups[r["item_id"].strip()].append(r)

    result = {}
    low_conf = []
    for item_id in sorted(groups):
        valid = groups[item_id]
        if len(valid) < MIN_VALID:
            # v2 规则 1：低置信条目
            result[item_id] = "review"
            low_conf.append(item_id)
            continue
        seniors = [r for r in valid if (r.get("level") or "").strip().lower() == "senior"]
        pool = seniors if seniors else valid  # v2 规则 2
        result[item_id] = majority(pool)
    return result, low_conf


def main():
    rows = load_rows(IN)
    result, low_conf = merge(rows)

    with open(OUT_CSV, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["item_id", "label"])
        for item_id in sorted(result):
            w.writerow([item_id, result[item_id]])

    counts = {lab: 0 for lab in LABELS}
    for lab in result.values():
        counts[lab] = counts.get(lab, 0) + 1
    report = {
        "total_items": len(result),
        "labels": {lab: counts[lab] for lab in LABELS},
        "low_conf_items": sorted(low_conf),
    }
    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
        f.write("\n")

    print(json.dumps(report, ensure_ascii=False))
    for item_id in sorted(result):
        print(item_id, result[item_id])


if __name__ == "__main__":
    main()
