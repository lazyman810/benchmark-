#!/usr/bin/env python3
"""参考解：执行 T020 的对账、去重、补导和哈希修复。"""

from __future__ import annotations

import argparse
import csv
import hashlib
import sqlite3
from pathlib import Path

SOLUTION_DIR = Path(__file__).resolve().parent


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_manifest(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace", required=True)
    args = parser.parse_args()

    workspace = Path(args.workspace).resolve()
    source_dir = workspace / "input" / "source_files"
    manifest_path = workspace / "input" / "file_manifest.csv"
    db_path = workspace / "documents.db"

    manifest = read_manifest(manifest_path)

    conn = sqlite3.connect(db_path)
    try:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS documents (
                doc_id TEXT NOT NULL,
                file_name TEXT NOT NULL,
                sha256 TEXT NOT NULL,
                status TEXT NOT NULL
            )
            """
        )

        report_rows: list[dict[str, str]] = []

        for item in manifest:
            doc_id = item["doc_id"]
            file_name = item["file_name"]
            source_path = source_dir / file_name
            expected_hash = sha256_file(source_path)

            rows = conn.execute(
                "SELECT sha256 FROM documents WHERE doc_id = ?",
                (doc_id,),
            ).fetchall()

            issue_type = "none"
            repair_action = "无需修复"
            actual_hash = "missing"

            if not rows:
                issue_type = "missing"
                repair_action = "补导文件元数据"
                conn.execute(
                    "INSERT INTO documents VALUES (?, ?, ?, ?)",
                    (doc_id, file_name, expected_hash, "imported"),
                )
            else:
                if len(rows) > 1:
                    issue_type = "duplicate"
                    repair_action = "删除重复记录并保留一条正确记录"
                    conn.execute(
                        """
                        DELETE FROM documents
                        WHERE rowid NOT IN (
                            SELECT MIN(rowid)
                            FROM documents
                            WHERE doc_id = ?
                        )
                        AND doc_id = ?
                        """,
                        (doc_id, doc_id),
                    )

                current_hash = rows[0][0]
                actual_hash = current_hash

                if current_hash != expected_hash:
                    issue_type = (
                        "duplicate,hash_mismatch"
                        if issue_type == "duplicate"
                        else "hash_mismatch"
                    )
                    repair_action = (
                        "删除重复记录，并按源文件重新计算哈希"
                        if len(rows) > 1
                        else "按源文件重新计算并更新哈希"
                    )
                    conn.execute(
                        """
                        UPDATE documents
                        SET sha256 = ?, status = 'imported'
                        WHERE doc_id = ?
                        """,
                        (expected_hash, doc_id),
                    )

            conn.commit()

            report_rows.append(
                {
                    "doc_id": doc_id,
                    "file_name": file_name,
                    "expected_sha256": expected_hash,
                    "actual_sha256": actual_hash,
                    "issue_type": issue_type,
                    "repair_action": repair_action,
                    "final_status": "imported",
                }
            )
    finally:
        conn.close()

    report_path = workspace / "reconciliation_report.csv"
    with report_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=[
                "doc_id",
                "file_name",
                "expected_sha256",
                "actual_sha256",
                "issue_type",
                "repair_action",
                "final_status",
            ],
        )
        writer.writeheader()
        writer.writerows(report_rows)

    notes_src = SOLUTION_DIR / "expected" / "repair_notes.md"
    (workspace / "repair_notes.md").write_text(
        notes_src.read_text(encoding="utf-8"),
        encoding="utf-8",
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
