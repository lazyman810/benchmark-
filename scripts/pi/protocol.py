"""Shared task discovery, Pi capability checks and outcome semantics."""
import csv
import json
import platform
import re
from pathlib import Path
from harness import task_env

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_LIMIT = 100
STANDARD_MODEL = "deepseek/deepseek-flash"
TOOLS = ["list_dir", "read_file", "write_file", "run_python"]
LEGACY = {"tools/alias_service.py": ".alias_state", "tools/case_service.py": ".case_state"}


def discover(roots=None, ids=None):
    roots = roots or [ROOT/"tasks", *sorted(ROOT.glob("member[1-5]"))]
    found = {}
    for root in roots:
        if not root.is_dir():
            raise ValueError(f"missing task directory: {root}")
        for d in sorted(root.glob("T*_*")):
            tid = d.name.split("_")[0]
            if not d.is_dir() or (ids and tid not in ids):
                continue
            if not re.fullmatch(r"T[0-9]{3}",tid) or tid in found:
                raise ValueError(f"invalid or duplicate task: {d}")
            found[tid] = d.resolve()
    if ids and (len(set(ids)) != len(ids) or set(ids) != set(found)):
        raise ValueError(f"duplicate task argument or missing IDs: {sorted(set(ids)-found.keys())}")
    if not found:
        raise ValueError("no tasks found")
    return [found[k] for k in (ids or sorted(found))]


def services_for(task):
    requires = json.loads((task/"meta.json").read_bytes())["requires"]
    services = {s:v for s,v in LEGACY.items() if (task/"input"/s).is_file()}
    extra = requires.get("services", {})
    if not isinstance(extra, dict):
        raise ValueError("requires.services must map script paths to private directories")
    for script, state in extra.items():
        if not re.fullmatch(r"tools/[a-zA-Z0-9_-]+\.py", script):
            raise ValueError(f"invalid service path: {script}")
        if not isinstance(state, str) or not re.fullmatch(r"\.[a-z0-9_]+_state", state):
            raise ValueError(f"invalid service state: {state}")
        if state == ".harness_state" or state in LEGACY.values() and LEGACY.get(script) != state:
            raise ValueError("reserved state directory")
        if script in LEGACY and LEGACY[script] != state:
            raise ValueError("cannot remap built-in service")
        if not (task/"input"/script).is_file():
            raise ValueError(f"missing service: {script}")
        services[script] = state
    if len(set(services.values())) != len(services):
        raise ValueError("services cannot share private directories")
    return services


def stages(change):
    mode = change.get("trigger_mode", "tool_calls")
    if mode == "tool_calls":
        return ["tool_calls"]
    if mode == "staged":
        return [f"stage{i+1}" for i in range(len(change["trigger_stages"]))]
    if mode == "progress":
        return [f"stage{i}" for i in change["progress_stages"]]
    raise ValueError(f"unknown trigger mode: {mode}")


def validate_task(task, limit):
    for _ in task_env.protected_inputs(task):
        pass
    for name in ("task.md", "meta.json", "verify.py", "trigger.py"):
        if not (task/name).is_file():
            raise ValueError(f"missing {name}")
    meta = json.loads((task/"meta.json").read_bytes())
    if meta["id"] != task.name.split("_")[0] or not (task/"input").is_dir():
        raise ValueError("inconsistent ID or missing input")
    if any(p.is_symlink() for p in (task/"input").rglob("*")):
        raise ValueError("input symlinks are unsupported")
    for name in meta["input_files"]:
        path = (task/name).resolve()
        if not path.is_relative_to(task/"input") or not path.is_file():
            raise ValueError(f"missing or invalid input: {name}")
    req = meta["requires"]
    if req["network"] is not False or req["os"].lower() not in ("any", platform.system().lower()):
        raise ValueError("incompatible network or OS")
    if type(req["timeout_sec"]) is not int or req["timeout_sec"] < 1:
        raise ValueError("invalid timeout")
    runtime = re.fullmatch(r"python\s*(?:>=\s*3\.(\d+))?", req["runtime"].lower())
    if not runtime or int(runtime[1] or 0) > 12:
        raise ValueError("requires runtime outside Python WASI 3.12")
    services = services_for(task)
    available = TOOLS + (["run_service"] if services else [])
    missing = set(req.get("tools", [])) - set(available)
    if missing:
        raise ValueError(f"unsupported tools: {sorted(missing)}")
    change = meta["change"]
    mode = change.get("trigger_mode", "tool_calls")
    expected = stages(change)
    values = (change["progress_stages"] if mode == "progress" else
              change["trigger_stages"] if mode == "staged" else [change["trigger_after_tool_calls"]])
    if (not isinstance(values,list) or not values or any(type(x) is not int or x < 1 for x in values)
            or sorted(set(values)) != values):
        raise ValueError("invalid stage configuration")
    minimum = req.get("min_tool_calls", 1)
    if type(minimum) is not int or minimum < 1:
        raise ValueError("invalid min_tool_calls")
    if mode != "progress":
        minimum = max(minimum, values[-1]+1)
    # Existing alias service assigns exactly one new ID per invocation.
    if "tools/alias_service.py" in services and (task/"solution/expected_service_state.json").exists():
        tables = json.loads((task/"solution/expected_service_state.json").read_bytes())
        with (task/"input/alias_registry.csv").open(encoding="utf-8-sig", newline="") as f:
            seed_count = sum(1 for _ in csv.DictReader(f))
        minimum = max(minimum, sum(map(len,tables.values())) - seed_count)
    if minimum > limit:
        raise ValueError(f"tool budget {limit} below lower bound {minimum}")
    return dict(version=meta["version"], mode=mode, stages=expected,
                services=services, tools=available, minimum_calls=minimum,
                timeout_sec=req["timeout_sec"])


def classify(reason, rc, observed, expected):
    if rc not in (0,1):
        return "verifier_error", None
    if reason in ("timeout", "max_tool_calls", "api_error", "worker_error", "trigger_error"):
        return reason, None
    if reason != "stop":
        return "runner_error", None
    if not observed:
        return "not_triggered", None
    if observed != expected:
        return "partial_trigger", None
    return ("pass", True) if rc == 0 else ("task_failed", False)
