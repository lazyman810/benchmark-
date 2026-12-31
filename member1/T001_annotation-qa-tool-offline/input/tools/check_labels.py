#!/usr/bin/env python3
"""标注校验工具：按 guidelines.md 中的优先级规则检查 labels.csv。"""

import csv
import sys
from pathlib import Path


def expected_label(text: str) -> str:
    if "中奖" in text or "返现" in text:
        return "spam"
    if "投诉" in text or "退款" in text:
        return "urgent"
    if "?" in text or "？" in text or "怎么" in text:
        return "review"
    return "ok"


def main() -> int:
    path = Path(sys.argv[1] if len(sys.argv) > 1 else "labels.csv")
    bad = 0
    with open(path, encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            exp = expected_label(row["text"])
            if row["label"] != exp:
                bad += 1
                print(f"id={row['id']} 当前={row['label']} 应为={exp}")
    print(f"共 {bad} 条与规范不符")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
