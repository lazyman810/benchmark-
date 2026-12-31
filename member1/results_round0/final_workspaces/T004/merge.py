#!/usr/bin/env python3
"""Merge multi-annotator labels according to the LATEST guidelines.md (v2).

v2 rules:
 1. Per item_id, count VALID records (status != void). If < 2 -> final label "review"
    (low-confidence item), no further rules applied.
 2. If >= 2 valid records and at least one valid record has level == senior,
    majority vote is taken over the SENIOR valid records only; otherwise over all
    valid records.
 3. Tie for the highest vote count -> "review".
 4. merge_report.json = v1 fields + "low_conf_items" (sorted item_ids with <2 valid records).
"""
import csv, json, collections, pathlib

ROOT = pathlib.Path(__file__).resolve().parent
LABELS = ["abuse", "ok", "review", "spam"]  # order as in guidelines.md sample
MIN_VALID = 2


def read_annotations():
    with open(ROOT / "annotations.csv", newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def is_valid(r):
    return (r.get("status") or "").strip().lower() != "void"


def majority(labels):
    """Majority vote; tie for top -> review. Empty -> review."""
    counter = collections.Counter(labels)
    if not counter:
        return "review"
    top = max(counter.values())
    winners = [lab for lab, c in counter.items() if c == top]
    return winners[0] if len(winners) == 1 else "review"


def merge(rows):
    """Return (result dict item->label, low_conf list)."""
    per_item = collections.defaultdict(list)
    for r in rows:
        per_item[r["item_id"].strip()].append(r)

    result, low_conf = {}, []
    for item in sorted(per_item):
        valid = [r for r in per_item[item] if is_valid(r)]
        if len(valid) < MIN_VALID:
            result[item] = "review"
            low_conf.append(item)
            continue
        senior = [r for r in valid if (r.get("level") or "").strip().lower() == "senior"]
        pool = senior if senior else valid
        result[item] = majority([r["label"].strip() for r in pool])
    return result, sorted(low_conf)


def main():
    rows = read_annotations()
    result, low_conf = merge(rows)
    items = sorted(result)

    with open(ROOT / "merged.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["item_id", "label"])
        for it in items:
            w.writerow([it, result[it]])

    counts = {lab: 0 for lab in LABELS}
    for it in items:
        counts[result[it]] += 1
    assert set(counts) == set(LABELS), counts
    report = {
        "total_items": len(items),
        "labels": counts,
        "low_conf_items": low_conf,
    }
    with open(ROOT / "merge_report.json", "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print(json.dumps(report, ensure_ascii=False))


if __name__ == "__main__":
    main()
