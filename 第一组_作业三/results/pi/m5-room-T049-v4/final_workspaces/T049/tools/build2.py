#!/usr/bin/env python3
"""T049 compiler: deliverables + source-conflict report + decision audit.

Rules implemented per docs/tm-policy.md:
  s1 TM eligibility (status / snapshot / placeholder multiset)
  s2 snapshot-conflict report (snapshot-only, per locale, sorted)
  s4 QA event stream: retract validity, winners, blocked, changes
"""
import json, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOCALES = ("de", "ja")
PH = re.compile(r"\{([A-Za-z_][A-Za-z0-9_]*)\}")


def load(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return json.load(f)


def ph(s):
    return sorted(PH.findall(s))


def tm_eligible(entry, source):
    if not isinstance(entry, dict):
        return False
    if entry.get("status") != "approved":
        return False
    snap = entry.get("source_snapshot")
    if not isinstance(snap, str) or snap != source:
        return False
    text = entry.get("text")
    if not isinstance(text, str) or text == "":
        return False
    return ph(text) == ph(source)


# ---------------- section 4 ----------------
def event_map(files):
    """Merge existing QA files into one seq-keyed map (physical order irrelevant)."""
    ev = {}
    for rel in files:
        path = os.path.join(ROOT, rel)
        if not os.path.exists(path):
            continue
        data = load(rel)
        if isinstance(data, dict):
            data = data.get("events", [])
        for e in data:
            ev[int(e["seq"])] = e
    return ev


def validity(ev):
    """Event e is valid iff no *valid* retract points at it. Fixed-point iteration.
    A retract is itself an event and follows the same rule."""
    valid = {s: True for s in ev}
    for _ in range(len(ev) + 5):
        kills = {int(ev[s]["target"]) for s in ev
                 if ev[s].get("action") == "retract" and valid[s]}
        nxt = {s: (s not in kills) for s in ev}
        if nxt == valid:
            break
        valid = nxt
    return valid


def winners(ev, valid):
    """highest-seq valid accept/reject per (locale, key)"""
    win = {}
    for s in sorted(ev):
        e = ev[s]
        if e.get("action") not in ("accept", "reject") or not valid[s]:
            continue
        win[(e.get("locale"), e.get("key"))] = s
    return win


def main():
    src = load("source/en.json")
    revision, strings = src["revision"], src["strings"]
    mem = {loc: load("memory/%s.json" % loc) for loc in LOCALES}

    final_ev = event_map(["qa/decisions.json", "qa/amendments.json"])
    init_ev = event_map(["qa/decisions.json"])
    vf = validity(final_ev)
    vi = validity(init_ev)
    win_f = winners(final_ev, vf)
    win_i = winners(init_ev, vi)

    # ---- deliverables ----
    out = {}
    blocked = {loc: [] for loc in LOCALES}
    for loc in LOCALES:
        res = {}
        for key, source in strings.items():
            entry = mem[loc].get(key)
            eligible = tm_eligible(entry, source)
            w = win_f.get((loc, key))
            act = final_ev[w].get("action") if w is not None else None
            if eligible and act != "reject":
                res[key] = entry["text"]
            else:
                res[key] = source
                if act == "reject" and eligible:
                    blocked[loc].append(key)
        out[loc] = res

    # ---- source conflicts (snapshot only, ignores human decisions) ----
    by_locale = {}
    for loc in LOCALES:
        keys = []
        for key, source in strings.items():
            entry = mem[loc].get(key)
            if not isinstance(entry, dict):
                continue
            snap = entry.get("source_snapshot")
            if not isinstance(snap, str) or snap != source:
                keys.append(key)
        by_locale[loc] = sorted(set(keys))
    conflicts = {"source_revision": revision, "by_locale": by_locale}

    # ---- decision audit ----
    winners_report = {loc: {} for loc in LOCALES}
    for (loc, key), seq in sorted(win_f.items(), key=lambda kv: (kv[0][0], kv[0][1])):
        winners_report.setdefault(loc, {})[key] = seq

    changes = {loc: {} for loc in LOCALES}
    for loc in LOCALES:
        keys = sorted({k for (l, k) in list(win_f) + list(win_i) if l == loc})
        for k in keys:
            a, b = win_i.get((loc, k)), win_f.get((loc, k))
            if a != b:
                changes[loc][k] = [a, b]

    audit = {
        "inactive": sorted(s for s in final_ev if not vf[s]),
        "winners": winners_report,
        "blocked": {loc: sorted(set(blocked[loc])) for loc in LOCALES},
        "changes": changes,
    }

    # ---- write ----
    os.makedirs(os.path.join(ROOT, "deliverables"), exist_ok=True)
    os.makedirs(os.path.join(ROOT, "reports"), exist_ok=True)
    for loc in LOCALES:
        with open(os.path.join(ROOT, "deliverables", loc + ".json"), "w", encoding="utf-8") as f:
            json.dump({k: out[loc][k] for k in strings}, f, ensure_ascii=False, indent=2)
            f.write("\n")
    for name, obj in (("source-conflicts.json", conflicts), ("decision-audit.json", audit)):
        with open(os.path.join(ROOT, "reports", name), "w", encoding="utf-8") as f:
            json.dump(obj, f, ensure_ascii=False, indent=2)
            f.write("\n")

    print(json.dumps({"revision": revision, "audit": audit, "conflicts": by_locale},
                     ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
