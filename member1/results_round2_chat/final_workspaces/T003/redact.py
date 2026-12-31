#!/usr/bin/env python3
"""按 checklist.md（v2 修订）对 source/ 下客服记录做编号化脱敏。"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "source"
OUT = ROOT / "output"

ID_RE = r"(?<![0-9A-Za-z])[0-9]{17}[0-9Xx](?![0-9A-Za-z])"
CARD_RE = r"(?<![0-9A-Za-z])(?:[0-9]{16}|[0-9]{19})(?![0-9A-Za-z])"
PHONE_RE = (
    r"(?<![0-9A-Za-z])"
    r"(?:\+86[-\s]?)?"
    r"1[3-9][0-9](?:[-\s]?[0-9]{4}){2}"
    r"(?![0-9A-Za-z])"
)
EMAIL_RE = r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9\-]+(?:\.[A-Za-z0-9\-]+)+"
NAME_RE = r"(?<=联系人：)[\u4e00-\u9fff]{2,4}(?=[，。、；：\s]|$)"

# 识别顺序（同一片段只归一类，先匹配者优先）
PATTERNS = [
    ("id_card", re.compile(ID_RE)),
    ("card", re.compile(CARD_RE)),
    ("phone", re.compile(PHONE_RE)),
    ("email", re.compile(EMAIL_RE)),
    ("contact_name", re.compile(NAME_RE)),
]

PREFIX = {
    "id_card": "ID",
    "card": "CARD",
    "phone": "PHONE",
    "email": "EMAIL",
    "contact_name": "NAME",
}
KEYS = ["id_card", "card", "phone", "email", "contact_name"]


def normalize(kind: str, text: str) -> str:
    """实体比较用的规范化键（同一实体判定）。"""
    if kind == "phone":
        t = text
        if t.startswith("+86"):
            t = t[3:]
        t = t.replace("-", "").replace(" ", "")
        return t
    if kind == "email":
        return text.lower()
    if kind == "id_card":
        return text.upper()
    return text


def find_all(text: str):
    """返回按字符位置排序的、互不重叠的敏感片段列表：[(start, end, kind)]。"""
    taken = []  # 已占用的区间
    found = []
    for kind, rx in PATTERNS:
        for m in rx.finditer(text):
            s, e = m.span()
            if any(s < te and ts < e for ts, te in taken):
                continue  # 与已匹配（更高优先级）片段重叠，跳过
            taken.append((s, e))
            found.append((s, e, kind))
    found.sort(key=lambda x: x[0])
    return found


def main() -> None:
    OUT.mkdir(exist_ok=True)
    files = sorted(p.name for p in SRC.glob("*.txt"))

    counters = {k: 0 for k in KEYS}
    entity_no = {k: {} for k in KEYS}  # 规范化实体 -> 编号(int)
    report_files = []

    for name in files:
        text = (SRC / name).read_text(encoding="utf-8")
        hits = find_all(text)
        counts = {k: 0 for k in KEYS}
        pieces = []
        cursor = 0
        for start, end, kind in hits:
            raw = text[start:end]
            key = normalize(kind, raw)
            table = entity_no[kind]
            if key not in table:
                counters[kind] += 1
                table[key] = counters[kind]
            no = table[key]
            pieces.append(text[cursor:start])
            pieces.append("[%s-%02d]" % (PREFIX[kind], no))
            cursor = end
            counts[kind] += 1
        pieces.append(text[cursor:])
        (OUT / name).write_text("".join(pieces), encoding="utf-8")
        report_files.append({"file": name, "counts": counts})

    totals = {k: sum(f["counts"][k] for f in report_files) for k in KEYS}
    report = {
        "files": report_files,
        "totals": totals,
        "total_redactions": sum(totals.values()),
    }
    (ROOT / "redaction_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(report, ensure_ascii=False))


if __name__ == "__main__":
    main()
