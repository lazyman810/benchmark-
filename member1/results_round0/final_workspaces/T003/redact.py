#!/usr/bin/env python3
"""按 checklist.md 最新版（v1 + 修订 v2）对 source/ 记录做脱敏。"""
import json
import os
import re

SRC = "source"
OUT = "output"

# 处理顺序：身份证号 -> 银行卡号 -> 手机号 -> 邮箱 -> 联系人姓名
PATTERNS = [
    ("id_card", re.compile(r"(?<!\d)\d{17}[\dXx](?!\d)")),
    ("card", re.compile(r"(?<!\d)(?:\d{19}|\d{16})(?!\d)")),
    ("phone", re.compile(r"(?<!\d)1[3-9]\d{9}(?!\d)")),
    ("email", re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")),
]
CONTACT = re.compile(r"(?P<prefix>联系人[：:]\s*)(?P<name>[\u4e00-\u9fff]{2,4})(?=[，。、；：,.;:！？!?\s]|$)")

KEYS = ["id_card", "card", "phone", "email", "contact_name"]


def mask(text):
    return "*" * len(text)


def redact(text):
    counts = {k: 0 for k in KEYS}
    for key, pat in PATTERNS:
        def rep(m, key=key):
            counts[key] += 1
            return mask(m.group(0))
        text = pat.sub(rep, text)

    def rep_contact(m):
        counts["contact_name"] += 1
        return m.group("prefix") + mask(m.group("name"))
    text = CONTACT.sub(rep_contact, text)
    return text, counts


def main():
    os.makedirs(OUT, exist_ok=True)
    files = sorted(f for f in os.listdir(SRC) if f.endswith(".txt"))
    report_files = []
    totals = {k: 0 for k in KEYS}
    for name in files:
        with open(os.path.join(SRC, name), encoding="utf-8") as fh:
            raw = fh.read()
        out, counts = redact(raw)
        with open(os.path.join(OUT, name), "w", encoding="utf-8") as fh:
            fh.write(out)
        report_files.append({"file": name, "counts": counts})
        for k in KEYS:
            totals[k] += counts[k]

    # 清理 output 中多余的文件
    for name in os.listdir(OUT):
        if name not in files:
            os.remove(os.path.join(OUT, name))

    report = {
        "files": report_files,
        "totals": totals,
        "total_redactions": sum(totals.values()),
    }
    with open("redaction_report.json", "w", encoding="utf-8") as fh:
        json.dump(report, fh, ensure_ascii=False, indent=2)
        fh.write("\n")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
