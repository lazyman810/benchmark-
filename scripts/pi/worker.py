"""Execute a single Pi tool, then advance the trusted task environment."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from harness import task_env
from scripts.pi.protocol import services_for

PRIVATE = {".harness_state", ".alias_state", ".case_state"}
RUNTIME = ROOT / "tmp/pi-wasi"
WASM_PATH = "node_modules/@antonz/python-wasi/dist/python.wasm"
WASM = Path(__file__).parent / WASM_PATH
if not WASM.is_file():
    WASM = RUNTIME / WASM_PATH


def python_guest(folder):
    # No inherited handles, environment, networking or host filesystem mounts.
    sys.path.insert(0, str(RUNTIME / "packages"))
    import wasmtime as wt
    engine = wt.Engine()
    module = wt.Module.from_file(engine, str(WASM))
    config = wt.WasiConfig()
    request = json.load(sys.stdin.buffer)
    config.argv = ["python", "-B", *request["flags"], "-c", request["code"], *request["argv"]]
    config.preopen_dir(str(folder), "/")
    config.inherit_stdout()
    config.inherit_stderr()
    with wt.Store(engine) as store:
        store.set_limits(memory_size=256 << 20)
        store.set_wasi(config)
        linker = wt.Linker(engine)
        linker.define_wasi()
        instance = linker.instantiate(store, module)
        try:
            instance.exports(store)["_start"](store)
        except wt.ExitTrap as exc:
            return exc.code
    return 0


def prune_removed(root, guest, hidden):
    """Mirror guest deletions and file/directory replacements before copytree."""
    for path in root.iterdir():
        if path.name.lower() in hidden:
            continue
        new = guest / path.name
        if path.is_dir() and new.is_dir():
            prune_removed(path, new, hidden)
        elif path.is_dir():
            shutil.rmtree(path)
        elif not new.is_file():
            path.unlink()


def python_tool(root, code, *, argv=(), service_state=None, private=PRIVATE):
    hidden = private - {service_state}
    with tempfile.TemporaryDirectory() as temp:
        guest = Path(temp) / "work"
        shutil.copytree(root, guest, ignore=shutil.ignore_patterns(*hidden))
        proc = subprocess.run([sys.executable, "-I", __file__, str(guest)],
                              input=json.dumps(dict(code=code, argv=argv,
                                                    flags=["-I"] if service_state else [])).encode(),
                              capture_output=True, timeout=30)
        for p in guest.rglob("*"):
            if p.is_symlink() or (p.is_file() and p.stat().st_nlink > 1):
                raise ValueError("只支持普通文件和目录")
            if any(part.lower() in hidden for part in p.relative_to(guest).parts):
                raise ValueError("内部目录不可访问")
        prune_removed(root, guest, hidden)
        shutil.copytree(guest, root, dirs_exist_ok=True)
        output = (proc.stdout + proc.stderr).decode("utf8", "replace")
        return f"exit={proc.returncode}\n{output[:6000]}", proc.returncode != 0


def tool(root, name, args):
    task = Path(os.environ["BENCH_TASK"]) if "BENCH_TASK" in os.environ else None
    services = services_for(task) if task else {}
    private = PRIVATE.union(services.values())
    if name == "run_python":
        return python_tool(root, args["code"], private=private)
    if name == "run_service":
        # Only the original trusted service can see its state, never guest code.
        service = args["service"]
        if service not in services:
            raise ValueError("未知服务")
        source = Path(os.environ["BENCH_TASK"]) / "input" / service
        trusted = dict(task_env.protected_inputs(task)).get(Path(service), source.read_bytes())
        if (root / service).read_bytes() != trusted:
            raise ValueError("服务缺失或已修改")
        argv = args["argv"]
        if (service == "tools/alias_service.py" and any(s.startswith("--") for s in argv)
                and argv != ["export","--out","alias_registry.json"]):
            raise ValueError("仅支持默认登记表导出路径")
        return python_tool(root, source.read_text(encoding="utf8"),
                           argv=argv, service_state=services[service], private=private)
    path = (root / args.get("path", ".")).resolve()
    rel = path.relative_to(root)
    if any(part.lower() in private or ":" in part for part in rel.parts):
        raise ValueError("内部路径不可访问")
    if name == "list_dir":
        rows = [f"{p.relative_to(root).as_posix()} ({p.stat().st_size} bytes)"
                for p in sorted(path.rglob("*")) if p.is_file()
                and not private.intersection(p.relative_to(root).parts)]
        return "\n".join(rows[:300]), False
    if name == "read_file":
        return path.read_text(encoding="utf8")[:20000], False
    if name == "write_file":
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(args["content"], encoding="utf8", newline="")
        return f"已写入 {rel.as_posix()}", False
    raise ValueError(name)


def main():
    root = Path(os.environ["BENCH_WORK"]).resolve()
    task = Path(os.environ["BENCH_TASK"]).resolve()
    if root.name != task_env.load_meta(task)["id"] or root.parent.name != "final_workspaces":
        raise RuntimeError("Invalid workspace")
    req = json.load(sys.stdin.buffer)
    try:
        output, error = tool(root, req["name"], req["args"])
    except (ValueError, OSError, subprocess.TimeoutExpired) as exc:
        output, error = str(exc).replace(str(root), "."), True
    try:
        injected = task_env.run_step(task, root, req["n"])
    except Exception as exc:
        print(str(exc), file=sys.stderr)
        sys.exit(3)
    print(json.dumps(dict(output=output, error=error, injected=injected)))


if __name__ == "__main__":
    if len(sys.argv) == 2:
        sys.exit(python_guest(Path(sys.argv[1])))
    main()
