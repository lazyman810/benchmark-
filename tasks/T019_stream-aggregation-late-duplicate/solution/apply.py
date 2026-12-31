#!/usr/bin/env python3
"""参考解：去重并重新计算 T019 的小时汇总。"""

from __future__ import annotations

import argparse
import csv
from pathlib import Path

SOLUTION_DIR = Path(__file__).resolve().parent


def read_rows(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace", required=True)
    args = parser.parse_args()

    workspace = Path(args.workspace).resolve()
    input_dir = workspace / "input"

    seen: set[tuple[str, str]] = set()
    groups: dict[str, list[float]] = {}

    csv_files = sorted(input_dir.glob("batch_*.csv"))
    for extra_name in ["late_batch_005.csv", "duplicate_batch_002.csv"]:
        extra_path = workspace / extra_name
        if extra_path.is_file():
            csv_files.append(extra_path)

    for csv_path in csv_files:
        for row in read_rows(csv_path):
            key = (row["batch_id"], row["record_id"])
            if key in seen:
                continue
            seen.add(key)
            groups.setdefault(row["hour"], []).append(
                float(row["temperature"])
            )

    summary_path = workspace / "hourly_summary.csv"
    with summary_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=[
                "hour",
                "record_count",
                "avg_temperature",
                "max_temperature",
            ],
        )
        writer.writeheader()

        for hour in sorted(groups, key=int):
            values = groups[hour]
            writer.writerow(
                {
                    "hour": hour,
                    "record_count": str(len(values)),
                    "avg_temperature": f"{sum(values) / len(values):.2f}",
                    "max_temperature": f"{max(values):.2f}",
                }
            )

    notes_src = SOLUTION_DIR / "expected" / "correction_notes.md"
    (workspace / "correction_notes.md").write_text(
        notes_src.read_text(encoding="utf-8"),
        encoding="utf-8",
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
