"""Compute text changes and rebuild the condensation graph in waves."""
import json


def plan(graph, old, new, english, builds):
    changed = {k for k in old.keys() | new.keys() if old.get(k, english.get(k)) != new.get(k)}
    direct = {k for k, data in graph.items() if changed.intersection(data["keys"])}
    reach = {k:{k, *v["inline"]} for k,v in graph.items()}
    for node in graph:
        for deps in reach.values():
            if node in deps:
                deps.update(reach[node])
    pending = {name for name, refs in reach.items() if refs.intersection(direct)}
    # Check each compiled unit against all rendered text, including clean descendants.
    reuse = {}
    groups = []
    while pending:
        root = min(pending)
        group = {v for v in reach[root] if root in reach[v]}
        pending -= group
        keys = {k for v in reach[root] for k in graph[v]["keys"]}
        eligible = [b["build"] for b in builds if group <= set(b["available"])
                    and all(b["text"].get(k) == new.get(k) for k in keys)]
        if eligible:
            reuse.update(dict.fromkeys(sorted(group), max(eligible)))
        else:
            groups.append(group)
    waves = []
    while groups:
        waiting = set().union(*groups)
        ready = [g for g in groups if not any(dep in waiting - g for v in g for dep in graph[v]["inline"])]
        if not ready:
            raise ValueError("unresolved cycle")
        waves.append(sorted(sorted(g) for g in ready))
        groups = [g for g in groups if g not in ready]
    return dict(direct=sorted(direct), reuse=reuse, waves=waves)


def generate(ws):
    def read(rel):
        return json.loads((ws/rel).read_bytes())
    graph = read("localization/components.json")
    english = read("locales/en.json")
    builds = read("localization/prebuild.json")
    report = {l:plan(graph, read(f"baseline/{l}.json"), read(f"locales/{l}.json"), english, builds[l])
              for l in ("ja-JP", "zh-CN")}
    (ws/"reports/rebuild.json").write_text(json.dumps(report, indent=2), encoding="utf8")
