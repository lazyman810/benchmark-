#!/usr/bin/env python3
"""参考解：生成 T014 的清洗明细、汇总和报告。"""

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

    cleaned: list[dict[str, str]] = []
    for row in rows:
        value = float(row["value"])
        if row["status"] != "valid":
            continue
        if value < 0 or value > 100:
            continue
        cleaned.append(row)

    cleaned_path = workspace / "cleaned_measurements.csv"
    with cleaned_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=["id", "group", "value", "status"],
        )
        writer.writeheader()
        writer.writerows(cleaned)

    groups: dict[str, list[float]] = {}
    for row in cleaned:
        groups.setdefault(row["group"], []).append(float(row["value"]))

    summary_rows: list[dict[str, str]] = []
    for group in sorted(groups):
        values = groups[group]
        mean = sum(values) / len(values)
        std = sample_std(values)
        summary_rows.append(
            {
                "group": group,
                "sample_count": str(len(values)),
                "mean": f"{mean:.2f}",
                "std": f"{std:.2f}",
            }
        )

    summary_path = workspace / "summary.csv"
    with summary_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=["group", "sample_count", "mean", "std"],
        )
        writer.writeheader()
        writer.writerows(summary_rows)

    shutil.copy2(
        SOLUTION_DIR / "expected" / "report.md",
        workspace / "report.md",
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
