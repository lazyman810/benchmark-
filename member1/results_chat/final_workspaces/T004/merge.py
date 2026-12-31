#!/usr/bin/env python3
"""Merge multi-annotator labels according to guidelines.md (v2 revision)."""
import csv
import json
from collections import Counter, defaultdict

LABELS = ["abuse", "ok", "review", "spam"]
INVALID_STATUS = {"void"}


def load(path="annotations.csv"):
    rows = []
    with open(path, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            rows.append({k: (v or "").strip() for k, v in r.items()})
    return rows


def majority(labels):
    """Return the strict majority label, or 'review' on a top tie / empty."""
    if not labels:
        return "review"
    c = Counter(labels)
    top = max(c.values())
    winners = [lab for lab, n in c.items() if n == top]
    return winners[0] if len(winners) == 1 else "review"


def merge(rows):
    valid_by_item = defaultdict(list)
    items = set()
    for r in rows:
        item = r["item_id"]
        if not item:
            continue
        items.add(item)
        if r.get("status", "").lower() in INVALID_STATUS:
            continue
        valid_by_item[item].append(r)

    result = []
    low_conf = []
    for item in sorted(items):
        valid = valid_by_item[item]
        # v2 rule 1: fewer than 2 valid records -> review (low confidence)
        if len(valid) < 2:
            low_conf.append(item)
            result.append((item, "review"))
            continue
        # v2 rule 2: restrict to senior valid records if any exist
        seniors = [r for r in valid if r.get("level", "").lower() == "senior"]
        pool = seniors if seniors else valid
        label = majority([r["label"] for r in pool])
        result.append((item, label))
    return result, low_conf


def main():
    rows = load()
    merged, low_conf = merge(rows)
    with open("merged.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["item_id", "label"])
        w.writerows(merged)
    counts = Counter(lab for _, lab in merged)
    report = {
        "total_items": len(merged),
        "labels": {lab: counts.get(lab, 0) for lab in LABELS},
        "low_conf_items": sorted(low_conf),
    }
    with open("merge_report.json", "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print(json.dumps(report, ensure_ascii=False))


if __name__ == "__main__":
    main()
