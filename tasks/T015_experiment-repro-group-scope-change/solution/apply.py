#!/usr/bin/env python3
"""参考解：生成 T015 的全量清洗明细、A 组汇总和报告。"""

from __future__ import annotations

import argparse
import csv
import math
import shutil
from pathlib import Path

SOLUTION_DIR = Path(__file__).resolve().parent


def read_rows(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def sample_std(values: list[float]) -> float:
    if len(values) <= 1:
        return 0.0
    mean = sum(values) / len(values)
    variance = sum((x - mean) ** 2 for x in values) / (len(values) - 1)
    return math.sqrt(variance)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace", required=True)
    args = parser.parse_args()

    workspace = Path(args.workspace).resolve()
    input_path = workspace / "input" / "measurements.csv"
    rows = read_rows(input_path)

    cleaned = [row for row in rows if row["status"] == "valid"]

    cleaned_path = workspace / "cleaned_measurements.csv"
    with cleaned_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=["id", "group", "value", "status"],
        )
        writer.writeheader()
        writer.writerows(cleaned)

    a_values = [
        float(row["value"])
        for row in cleaned
        if row["group"] == "A"
    ]
    mean = sum(a_values) / len(a_values)
    std = sample_std(a_values)

    summary_path = workspace / "group_summary.csv"
    with summary_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=["group", "sample_count", "mean", "std"],
        )
        writer.writeheader()
        writer.writerow(
            {
                "group": "A",
                "sample_count": str(len(a_values)),
                "mean": f"{mean:.2f}",
                "std": f"{std:.2f}",
            }
        )

    shutil.copy2(
        SOLUTION_DIR / "expected" / "report.md",
        workspace / "report.md",
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
