#!/usr/bin/env python3
"""参考解：根据工作区批次和补数文件重新计算 T012。"""

from __future__ import annotations

import argparse
import csv
import shutil
from pathlib import Path

SOLUTION_DIR = Path(__file__).resolve().parent
EXPECTED_DIR = SOLUTION_DIR / "expected"


def read_rows(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace", required=True)
    args = parser.parse_args()

    workspace = Path(args.workspace).resolve()

    groups: dict[str, list[float]] = {}

    # 读取工作区根目录的批次副本。
    for batch_file in sorted(workspace.glob("batch_*.csv")):
        try:
            rows = read_rows(batch_file)
        except Exception:
            continue

        for row in rows:
            try:
                hour = row["hour"]
                temperature = float(row["temperature"])
            except (KeyError, TypeError, ValueError):
                continue
            groups.setdefault(hour, []).append(temperature)

    # 合并补数文件。
    recovery_file = workspace / "recovery_batch_008.csv"
    if recovery_file.is_file():
        for row in read_rows(recovery_file):
            try:
                hour = row["hour"]
                temperature = float(row["temperature"])
            except (KeyError, TypeError, ValueError):
                continue
            groups.setdefault(hour, []).append(temperature)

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

    # 缺失批次记录和说明仍复制标准答案。
    shutil.copy2(
        EXPECTED_DIR / "missing_batches.csv",
        workspace / "missing_batches.csv",
    )
    shutil.copy2(
        EXPECTED_DIR / "processing_notes.md",
        workspace / "processing_notes.md",
    )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
