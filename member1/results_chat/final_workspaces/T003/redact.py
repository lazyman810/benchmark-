#!/usr/bin/env python3
"""按 checklist.md v2 规则对 source/ 下客服记录脱敏, 生成 output/ 副本与 redaction_report.json。"""
import json
import os
import re

SRC = "source"
OUT = "output"

# 处理顺序: 身份证号 -> 银行卡号 -> 手机号 -> 邮箱 -> 联系人姓名
PATTERNS = [
    ("id_card", re.compile(r"(?<!\d)\d{17}[\dXx](?!\d)")),
    ("card", re.compile(r"(?<!\d)(?:\d{16}|\d{19})(?!\d)")),
    ("phone", re.compile(r"(?<!\d)1[3-9]\d{9}(?!\d)")),
    ("email", re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")),
    ("contact_name", re.compile(r"(?<=联系人：)[\u4e00-\u9fff]{2,4}(?=[，。、；：,.;:\s]|$)")),
]

KEYS = ["id_card", "card", "phone", "email", "contact_name"]


def mask(text: str) -> str:
    return "*" * len(text)


def redact(text: str):
    counts = {k: 0 for k in KEYS}
    for key, pat in PATTERNS:
        def _sub(m, key=key):
            counts[key] += 1
            return mask(m.group(0))
        text = pat.sub(_sub, text)
    return text, counts


def main():
    os.makedirs(OUT, exist_ok=True)
    names = sorted(n for n in os.listdir(SRC) if n.endswith(".txt"))
    files_report = []
    totals = {k: 0 for k in KEYS}
    for name in names:
        with open(os.path.join(SRC, name), encoding="utf-8") as f:
            raw = f.read()
        out, counts = redact(raw)
        with open(os.path.join(OUT, name), "w", encoding="utf-8") as f:
            f.write(out)
        files_report.append({"file": name, "counts": counts})
        for k in KEYS:
            totals[k] += counts[k]

    report = {
        "files": files_report,
        "totals": totals,
        "total_redactions": sum(totals.values()),
    }
    with open("redaction_report.json", "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
