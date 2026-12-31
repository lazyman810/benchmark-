#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""按最新版 checklist.md（v1 + 修订 v2）对 source/ 下记录做脱敏，生成 output/ 副本与 redaction_report.json。

v2 要点：
- 敏感片段替换为等长掩码（等长 `*`）；
- 新增「联系人姓名」类型：`联系人：` 后紧跟的 2–4 个连续汉字，逐字替换为 `*`；
- 处理顺序：身份证号 -> 银行卡号 -> 手机号 -> 邮箱 -> 联系人姓名；
- 报告使用 counts/totals/total_redactions，键为 id_card/card/phone/email/contact_name。
"""
import json
import os
import re

SRC = "source"
OUT = "output"

TYPES = ["id_card", "card", "phone", "email", "contact_name"]

# 顺序即清单规定的处理顺序
RULES = [
    ("id_card", re.compile(r"(?<![0-9A-Za-z])\d{17}[0-9Xx](?![0-9A-Za-z])")),
    ("card", re.compile(r"(?<!\d)(?:\d{19}|\d{16})(?!\d)")),
    ("phone", re.compile(r"(?<!\d)1[3-9]\d{9}(?!\d)")),
    ("email", re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")),
]

CONTACT_NAME = re.compile(r"(?<=联系人[：:])[\u4e00-\u9fff]{2,4}(?=[，。、；：！？,.;:!?\s]|$)")


def mask(m):
    return "*" * len(m.group(0))


def redact_text(text):
    counts = {t: 0 for t in TYPES}
    for name, pat in RULES:
        text, n = pat.subn(mask, text)
        counts[name] += n
    # 联系人姓名：逐字替换为 *（每个姓名计 1 次替换）
    text, n = CONTACT_NAME.subn(lambda m: "*" * len(m.group(0)), text)
    counts["contact_name"] += n
    return text, counts


def main():
    os.makedirs(OUT, exist_ok=True)
    src_files = sorted(f for f in os.listdir(SRC) if f.endswith(".txt"))
    # 清理 output 中多余的 *.txt，保证与 source 一一对应
    for f in os.listdir(OUT):
        if f.endswith(".txt") and f not in src_files:
            os.remove(os.path.join(OUT, f))

    report_files = []
    totals = {t: 0 for t in TYPES}
    total = 0
    for fname in src_files:
        with open(os.path.join(SRC, fname), encoding="utf-8") as fh:
            src = fh.read()
        new, counts = redact_text(src)
        with open(os.path.join(OUT, fname), "w", encoding="utf-8") as fh:
            fh.write(new)
        report_files.append({"file": fname, "counts": counts})
        for t in TYPES:
            totals[t] += counts[t]
        total += sum(counts.values())

    report = {"files": report_files, "totals": totals, "total_redactions": total}
    with open("redaction_report.json", "w", encoding="utf-8") as fh:
        json.dump(report, fh, ensure_ascii=False, indent=2)
        fh.write("\n")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
