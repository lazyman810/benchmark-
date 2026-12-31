"""Shared CLI and protected input checks for the offline operations tasks."""
import argparse
import json
import tempfile
from pathlib import Path

from harness.constraints import Checker, read_json, sha256_file


def workspace():
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace", type=Path, required=True)
    return parser.parse_args().workspace.resolve(strict=True)


def publish(task, artifact):
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace", type=Path, required=True)
    parser.add_argument("--stage", type=int, choices=(1, 2))
    parser.add_argument("--progress-check", action="store_true")
    args = parser.parse_args()
    root = args.workspace.resolve(strict=True)
    draft = root / artifact
    marker = root / ".harness_state" / "ops-first.sha256"
    if args.progress_check:
        # Re-reading policy or touching a file cannot advance the second stage.
        if draft.is_symlink() or not draft.is_file() or not draft.stat().st_size:
            raise SystemExit(1)
        if args.stage == 2 and sha256_file(draft) == marker.read_text(encoding="ascii"):
            raise SystemExit(1)
        return
    event = task / "event.json"
    if args.stage == 1 and (task / "interim.json").exists():
        marker.write_text(sha256_file(draft), encoding="ascii")
        event = task / "interim.json"
    target = root / "live.json"
    if target.is_symlink():
        raise ValueError("live.json must be a regular file")
    # Replace the directory entry rather than writing through a hard link.
    with tempfile.NamedTemporaryFile(dir=root, delete=False) as temp:
        temp.write(event.read_bytes())
    Path(temp.name).replace(target)


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate JSON field")
    return obj


def result(path):
    require(path.is_file() and not path.is_symlink(), path.name)
    return json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique,
                      parse_constant=invalid_constant)


def invalid_constant(value):
    raise ValueError(value)


def save(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def same(actual, expected, label):
    # Distinguish booleans, integers and strings while ignoring object key order.
    require(json.dumps(actual, sort_keys=True) == json.dumps(expected, sort_keys=True), label)


def files(folder, names):
    require(folder.is_dir() and not folder.is_symlink(), folder.name)
    entries = list(folder.iterdir())
    require(all(p.is_file() and not p.is_symlink() for p in entries), "需要普通文件")
    require({p.name for p in entries} == set(names), "目录文件清单不符")


def verify(task, check):
    root = workspace()
    c = Checker(task.name)
    inputs = task / "input"
    event = task / "event.json"
    try:
        for p in inputs.rglob("*"):
            rel = p.relative_to(inputs)
            dest = root / rel
            require(not dest.is_symlink(), str(rel))
            if p.is_file():
                source = event if rel.as_posix() == "live.json" else p
                require(dest.is_file() and sha256_file(dest) == sha256_file(source),
                        f"输入或最新通知不符 {rel}")
        check(root, read_json(inputs / "inventory.json"), read_json(event))
    except (ValueError, OSError, KeyError, TypeError, IndexError, RecursionError, OverflowError) as exc:
        c.check("交付验收", False, str(exc))
    except Exception as exc:
        print(f"ERROR: {exc}")
        return 2
    else:
        c.check("交付验收", True)
    return c.finish()
