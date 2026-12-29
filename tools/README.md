# Tools — the academy's validation utilities

These scripts are the academy's own quality harness, promoted into the
repository by the 2026-12 comprehensive audit (they previously lived in
an ephemeral authoring directory).

## `validate_notebooks.py`

Headless Jupyter-notebook executor and validator. For each notebook it
spawns a subprocess that compiles and runs every code cell in order and
reports PASS/FAIL with the failing cell's traceback.

```bash
# one or many (globs are expanded):
python tools/validate_notebooks.py "labs/season-10/*.ipynb" "labs/season-10/solutions/*.ipynb"
```

- **Isolation:** subprocess-per-notebook, so one notebook's crash never
  affects another.
- **Timeout:** 240 s per notebook (defense against runaway loops).
- **Multiprocessing safety:** the runner executes with `__name__ ==
  "__main__"` and guards its own entry point, so notebooks that use
  `ProcessPoolExecutor` (spawn) — e.g. `lab-01-05` — are safe: their
  workers re-import the runner as `__mp_main__` and do not re-execute
  the notebook.
- **Dependency note:** notebooks declare their own requirements in
  their install cells. The interpreter you run must have pydantic;
  seasons 03–04 additionally need `mcp==2.4.0`, `opentelemetry-sdk`,
  and `prometheus_client`; season 01's ML labs need `numpy`, `httpx`,
  `jsonschema`. See each labs README.

The audit's baseline run (2026-12-29) validated **194/194** notebooks
with this tool.