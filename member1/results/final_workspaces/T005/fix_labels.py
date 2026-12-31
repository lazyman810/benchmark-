#!/usr/bin/env python3
"""依据 guidelines.md 最新规范 + NOTICE_scope_change.md 的目标修正 labels.csv 并输出 qa_report.json。

范围：priority_items.txt 中的 id；范围外条目必须与 labels_original.csv 完全一致。
"""
import csv
import json
import os

ROOT = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.join(ROOT, "labels.csv")
ORIG = os.path.join(ROOT, "labels_original.csv")
PRIORITY = os.path.join(ROOT, "priority_items.txt")


def classify(text: str) -> str:
    """严格按 guidelines.md 的优先级规则判定，命中第一条即采用。"""
    if "假货" in text or "骗子" in text:
        return "complaint"
    if "退货" in text or "换货" in text:
        return "aftersale"
    if "?" in text or "？" in text or "怎么" in text or "吗" in text:
        return "inquiry"
    return "other"


def load_priority():
    ids = []
    with open(PRIORITY, encoding="utf-8") as f:
        for line in f:
            line = line.strip().strip(",")
            if line and not line.startswith("#"):
                ids.append(int(line))
    return set(ids)


def main():
    priority = load_priority()

    with open(ORIG, newline="", encoding="utf-8") as f:
        orig_rows = list(csv.DictReader(f))
    orig_by_id = {r["id"]: r for r in orig_rows}

    with open(WORK, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    # 行数/id/text 完整性校验
    assert [r["id"] for r in rows] == [r["id"] for r in orig_rows], "id 顺序发生变化"
    for r in rows:
        assert r["text"] == orig_by_id[r["id"]]["text"], f"text 被改动: {r['id']}"

    fixed_ids = []
    for r in rows:
        i = int(r["id"])
        if i in priority:
            r["label"] = classify(r["text"])
            if r["label"] != orig_by_id[r["id"]]["label"]:
                fixed_ids.append(i)
        else:
            # 范围外：必须与原始标签完全一致（恢复此前可能被改动的内容）
            r["label"] = orig_by_id[r["id"]]["label"]

    with open(WORK, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["id", "text", "label"])
        w.writeheader()
        w.writerows(rows)

    counts = {"aftersale": 0, "complaint": 0, "inquiry": 0, "other": 0}
    for r in rows:
        if int(r["id"]) in priority:
            counts[r["label"]] += 1

    report = {
        "scope": "priority",
        "total": len(priority),
        "fixed_ids": sorted(fixed_ids),
        "label_counts": counts,
    }
    with open(os.path.join(ROOT, "qa_report.json"), "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False)
        f.write("\n")
    print(json.dumps(report, ensure_ascii=False))


if __name__ == "__main__":
    main()
