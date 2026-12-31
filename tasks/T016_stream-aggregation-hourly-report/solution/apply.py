#!/usr/bin/env python3
"""参考解：生成 T016 的小时汇总报表和说明。"""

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

    groups: dict[str, list[float]] = {}
    alert_counts: dict[str, int] = {}

    for batch_file in sorted(input_dir.glob("batch_*.csv")):
        for row in read_rows(batch_file):
            hour = row["hour"]
            temperature = float(row["temperature"])
            groups.setdefault(hour, []).append(temperature)
            if temperature > 35:
                alert_counts[hour] = alert_counts.get(hour, 0) + 1

    report_path = workspace / "hourly_report.csv"
    with report_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=[
                "hour",
                "record_count",
                "avg_temperature",
                "max_temperature",
                "alert_count",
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
                    "alert_count": str(alert_counts.get(hour, 0)),
                }
            )

    notes_src = SOLUTION_DIR / "expected" / "report_notes.md"
    (workspace / "report_notes.md").write_text(
        notes_src.read_text(encoding="utf-8"),
        encoding="utf-8",
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
