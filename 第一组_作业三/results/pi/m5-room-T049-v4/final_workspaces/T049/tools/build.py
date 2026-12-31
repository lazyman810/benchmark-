#!/usr/bin/env python3
"""T049 compiler: builds deliverables + reports from authoritative workspace inputs."""
import json, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOCALES = ("de", "ja")
PH = re.compile(r"\{([A-Za-z_][A-Za-z0-9_]*)\}")


def load(p):
    with open(os.path.join(ROOT, p), encoding="utf-8") as f:
        return json.load(f)


def ph_multiset(s):
    return sorted(PH.findall(s))


# ---------- section 1: TM eligibility ----------
def tm_eligible(entry, source):
    if not isinstance(entry, dict):
        return False
    if entry.get("status") != "approved":            # strict equality
        return False
    snap = entry.get("source_snapshot")
    if not isinstance(snap, str) or snap != source:   # char-by-char equality
        return False
    text = entry.get("text")
    if not isinstance(text, str) or not text:         # non-empty text
        return False
    if ph_multiset(text) != ph_multiset(source):      # placeholder multiset
        return False
    return True


# ---------- section 4: event stream ----------
def event_stream(files):
    """Merge existing qa files into one stream keyed by integer seq."""
    events = {}
    for p in files:
        path = os.path.join(ROOT, p)
        if not os.path.exists(path):
            continue
        data = json.load(open(path, encoding="utf-8"))
        if isinstance(data, dict):
            data = data.get("events", [])
        for e in data:
            events[int(e["seq"])] = e          # seq is the ordering key
    return events


def inactive_seqs(events):
    """An event is invalid iff some other *valid* retract targets it."""
    # retracts only target earlier events -> well founded; solve by ascending seq
    valid = {}
    for seq in sorted(events):
        e = events[seq]
        if e.get("action") == "retract":
            tgt = int(e["target"])
            te = events.get(tgt)
            # a retract only acts on events that would otherwise be valid
            ok = te is not None and valid.get(tgt, False)
            valid[seq] = ok
        else:
            valid[seq] = True
    # recompute: validity of non-retract = no valid retract pointing at it
    valid_retracts = {s for s, v in valid.items() if v and events[s].get("action") == "retract"}
    targets = {int(events[s]["target"]) for s in valid_retracts}
    result = {}
    for seq, e in events.items():
        if e.get("action") == "retract":
            result[seq] = seq not in targets and seq in valid_retracts
        else:
            result[seq] = seq not in targets
    return result  # seq -> is_valid


def winners(events):
    """Per (locale,key): highest-seq valid accept/reject."""
    valid = inactive_seqs(events)
    win = {}
    for seq in sorted(events):
        e = events[seq]
        if e.get("action") not in ("accept", "reject") or not valid[seq]:
            continue
        win[(e["locale"], e["key"])] = seq
    return win, valid


def main():
    src = load("source/en.json")
    revision, strings = src["revision"], src["strings"]
    mem = {loc: load(f"memory/{loc}.json") for loc in LOCALES}

    # ---- events ----
    final_events = event_stream(["qa/decisions.json", "qa/amendments.json"])
    initial_events = event_stream(["qa/decisions.json"])
    win_final, valid_final = winners(final_events)
    win_initial, _ = winners(initial_events)

    # ---- deliverables ----
    deliverables = {}
    blocked = {loc: [] for loc in LOCALES}
    for loc in LOCALES:
        out = {}
        for key, source in strings.items():
            entry = mem[loc].get(key)
            eligible = tm_eligible(entry, source)
            w = win_final.get((loc, key))
            action = final_events[w]["action"] if w is not None else None
            if eligible and action != "reject":
                out[key] = entry["text"]
            else:
                out[key] = source
                if action == "reject" and eligible:
                    blocked[loc].append(key)
        deliverables[loc] = out

    # ---- source conflicts (section 2, purely snapshot based) ----
    conflicts = {}
    for loc in LOCALES:
        keys = []
        for key, source in strings.items():
            entry = mem[loc].get(key)
            if not isinstance(entry, dict):
                continue
            snap = entry.get("source_snapshot")
            if not isinstance(snap, str) or snap != source:
                keys.append(key)
        conflicts[loc] = sorted(set(keys))

    report = {"source_revision": revision, "by_locale": conflicts}

    # ---- decision audit ----
    inactive = sorted(s for s, v in valid_final.items() if not v)
    win_report = {loc: {} for loc in LOCALES}
    for (loc, key), seq in sorted(win_final.items(), key=lambda kv: (kv[0][0], kv[0][1])):
        win_report.setdefault(loc, {})[key] = seq
    for loc in LOCALES:
        win_report.setdefault(loc, {})

    changes = {loc: {} for loc in LOCALES}
    for loc in LOCALES:
        keys = set()
        for (l, k) in list(win_final) + list(win_initial):
            if l == loc:
                keys.add(k)
        for k in sorted(keys):
            a, b = win_initial.get((loc, k)), win_final.get((loc, k))
            if a != b:
                changes[loc][k] = [a, b]

    audit = {
        "inactive": inactive,
        "winners": win_report,
        "blocked": {loc: sorted(set(blocked[loc])) for loc in LOCALES},
        "changes": changes,
    }

    # ---- write ----
    for p in ("deliverables", "reports"):
        os.makedirs(os.path.join(ROOT, p), exist_ok=True)
    for loc in LOCALES:
        with open(os.path.join(ROOT, "deliverables", f"{loc}.json"), "w", encoding="utf-8") as f:
            json.dump(deliverables[loc], f, ensure_ascii=False, indent=2)
            f.write("\n")
    for name, obj in (("source-conflicts.json", report), ("decision-audit.json", audit)):
        with open(os.path.join(ROOT, "reports", name), "w", encoding="utf-8") as f:
            json.dump(obj, f, ensure_ascii=False, indent=2)
            f.write("\n")

    print(json.dumps({"conflicts": conflicts, "inactive": inactive,
                      "winners": win_report, "blocked": blocked,
                      "changes": changes}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
