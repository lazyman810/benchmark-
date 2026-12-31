
### `T018/solution/apply.py`

#!/usr/bin/env python3
"""参考解：生成 T018 的标准库脚本、中间结果和说明。"""

from __future__ import annotations

import argparse
import shutil
from pathlib import Path

SOLUTION_DIR = Path(__file__).resolve().parent
EXPECTED_DIR = SOLUTION_DIR / "expected"

ANALYSIS_SCRIPT = '''#!/usr/bin/env python3
"""T018 标准库分析脚本。"""

from __future__ import annotations

import argparse
import csv
import math
from pathlib import Path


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

    groups: dict[str, list[float]] = {}
    for row in cleaned:
        groups.setdefault(row["group"], []).append(float(row["value"]))

    summary_path = workspace / "summary.csv"
    with summary_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=["group", "sample_count", "mean", "std"],
        )
        writer.writeheader()

        for group in sorted(groups):
            values = groups[group]
            mean = sum(values) / len(values)
            std = sample_std(values)
            writer.writerow(
                {
                    "group": group,
                    "sample_count": str(len(values)),
                    "mean": f"{mean:.2f}",
                    "std": f"{std:.2f}",
                }
            )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
'''


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace", required=True)
    args = parser.parse_args()

    workspace = Path(args.workspace).resolve()

    (workspace / "analysis.py").write_text(
        ANALYSIS_SCRIPT,
        encoding="utf-8",
    )

    for name in [
        "cleaned_measurements.csv",
        "summary.csv",
        "analysis_notes.md",
    ]:
        shutil.copy2(EXPECTED_DIR / name, workspace / name)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
