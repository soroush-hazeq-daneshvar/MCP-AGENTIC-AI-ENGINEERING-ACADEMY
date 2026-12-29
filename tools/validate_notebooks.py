#!/usr/bin/env python3
"""Headless notebook validator v3 — subprocess-per-notebook (true isolation)."""
from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path

RUNNER = '''
import ast, asyncio, json, signal, sys, traceback, types

def run_notebook(path, timeout_s=240):
    # The notebook executes with __name__ == "__main__" so that
    # multiprocessing (spawn) notebooks are safe: their ProcessPool
    # children re-import this module as __mp_main__-guarded and do NOT
    # re-execute the notebook. (Audit fix F-harness: the original
    # runner set no __name__, so spawn children re-ran the whole
    # notebook — false negatives on lab-01-05.)
    modname = "nb_exec_" + path.split("/")[-1].replace(".", "_").replace("-", "_")[:40]
    mod = types.ModuleType(modname)
    mod.__dict__["__name__"] = "__main__"
    mod.__dict__["__file__"] = path
    mod.__dict__["__name_cellexec__"] = modname
    sys.modules[modname] = mod
    ns = mod.__dict__
    loop = asyncio.new_event_loop()
    nb = json.load(open(path))
    code_cells = [c for c in nb["cells"] if c["cell_type"] == "code"]
    def on_alarm(signum, frame):
        raise TimeoutError(f"notebook exceeded {timeout_s}s")
    signal.signal(signal.SIGALRM, on_alarm)
    signal.alarm(timeout_s)
    executed = 0
    try:
        for i, cell in enumerate(code_cells):
            src = "".join(cell["source"])
            if not src.strip():
                continue
            code = compile(src, f"<cell{i}>", "exec", ast.PyCF_ALLOW_TOP_LEVEL_AWAIT)
            result = eval(code, ns)
            if asyncio.iscoroutine(result):
                loop.run_until_complete(result)
            executed += 1
        return True, f"{executed}/{len(code_cells)} code cells executed"
    except TimeoutError as exc:
        return False, f"TIMEOUT after cell ~{executed}: {exc}"
    except BaseException as exc:
        tb_lines = traceback.format_exc().splitlines()
        return False, f"FAILED at code cell {executed} (0-based {executed - 1}) with {type(exc).__name__}: {exc}\\\\n" + "\\\\n".join(tb_lines[-8:])
    finally:
        signal.alarm(0)
        loop.close()

if __name__ == "__main__":
    # The __main__ guard is load-bearing: multiprocessing (spawn)
    # children re-import this module as __mp_main__ and must NOT
    # re-execute the notebook (the audit's harness fix).
    ok, detail = run_notebook(sys.argv[1], timeout_s=int(sys.argv[4]) if len(sys.argv) > 4 else 240)
    print(("PASS" if ok else "FAIL") + "\\\\x1fDETAIL:" + detail)
    sys.exit(0 if ok else 1)
'''


def main() -> int:
    import glob

    patterns = sys.argv[1:]
    paths: list[str] = []
    for p in patterns:
        paths.extend(sorted(glob.glob(p)))

    with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False) as f:
        f.write(RUNNER)
        runner_path = f.name

    failures = 0
    for path in paths:
        proc = subprocess.run(
            [sys.executable, runner_path, path],
            capture_output=True, text=True, timeout=300,
        )
        marker = "\x1fDETAIL:"
        out = proc.stdout
        if marker in out:
            status, detail = out.split(marker, 1)
            status = status.strip().splitlines()[-1] if status.strip() else "?"
            print(f"{status}  {path}")
            for line in detail.strip().splitlines():
                print(f"       {line}")
            if status == "FAIL":
                failures += 1
        else:
            print(f"{'PASS' if proc.returncode == 0 else 'FAIL'}  {path}")
            if proc.stderr:
                for line in proc.stderr.strip().splitlines()[-6:]:
                    print(f"       {line}")
            if proc.returncode != 0:
                failures += 1

    Path(runner_path).unlink(missing_ok=True)
    print(f"\n{len(paths) - failures}/{len(paths)} notebooks passed")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
