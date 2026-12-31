#!/usr/bin/env python3
"""参考解：生成 T013 的最终归档目录、清单和说明。"""

from __future__ import annotations

import argparse
import csv
import hashlib
import shutil
from pathlib import Path

SOLUTION_DIR = Path(__file__).resolve().parent


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def quarter_of(month: int) -> str:
    return f"Q{(month - 1) // 3 + 1}"


def read_rows(path: Path) -> list[dict[str, str]]:
    # 兼容 UTF-8 BOM、UTF-8 和 GBK 编码。
    last_error: Exception | None = None
    for encoding in ("utf-8-sig", "utf-8", "gbk"):
        try:
            with path.open("r", encoding=encoding, newline="") as f:
                rows = list(csv.DictReader(f))
            if rows and any(rows[0].keys()):
                return rows
        except UnicodeDecodeError as exc:
            last_error = exc
    raise RuntimeError(f"无法读取 CSV：{path}，最后错误：{last_error}")


def normalize_key(key: str | None) -> str:
    if key is None:
        return ""
    return key.lstrip("\ufeff").strip()


def get_field(row: dict[str, str], *names: str) -> str:
    for name in names:
        for key, value in row.items():
            if normalize_key(key) == name:
                return (value or "").strip()
    raise KeyError(f"缺少字段 {names}，实际字段为 {list(row.keys())}")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace", required=True)
    args = parser.parse_args()

    workspace = Path(args.workspace).resolve()
    source_dir = workspace / "input" / "source_files"
    archive_dir = workspace / "archive"
    manifest_input = workspace / "input" / "file_manifest.csv"

    if not manifest_input.is_file():
        raise FileNotFoundError(f"缺少文件清单：{manifest_input}")

    rows = read_rows(manifest_input)
    if not rows:
        raise RuntimeError("file_manifest.csv 没有数据行")

    if archive_dir.exists():
        shutil.rmtree(archive_dir)

    archive_dir.mkdir(parents=True, exist_ok=True)

    output_rows: list[dict[str, str]] = []

    for row in rows:
        file_name = get_field(row, "file_name", "filename", "name")
        file_date = get_field(row, "file_date", "date")

        year, month, _ = file_date.split("-")
        quarter = quarter_of(int(month))

        target_dir = archive_dir / year / quarter
        target_dir.mkdir(parents=True, exist_ok=True)

        src = source_dir / file_name
        if not src.is_file():
            raise FileNotFoundError(f"原始文件不存在：{src}")

        dst = target_dir / file_name
        shutil.copy2(src, dst)

        output_rows.append(
            {
                "file_name": file_name,
                "file_date": file_date,
                "archive_path": f"archive/{year}/{quarter}/{file_name}",
                "sha256": sha256_file(dst),
            }
        )

    manifest_path = workspace / "archive_manifest.csv"
    with manifest_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=["file_name", "file_date", "archive_path", "sha256"],
        )
        writer.writeheader()
        writer.writerows(output_rows)

    shutil.copy2(
        SOLUTION_DIR / "expected" / "archive_notes.md",
        workspace / "archive_notes.md",
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
