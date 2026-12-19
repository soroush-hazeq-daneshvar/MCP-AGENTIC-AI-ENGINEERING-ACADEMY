# Answer Key — Season 01 Practical Assessment

> Instructor material. Cross-referenced to `assessments/season-01/practical-season-01.md`.
> Contains: reference implementation outline for **Option A (`count_lines_matching`)**, test outlines, and the detailed grading checklist (100 pts).
> Lesson pointers use `seasons/season-01/lessons/lesson-01-0N.md`; section numbers refer to that chapter's sections (topic in parentheses).

---

## 1. Reference implementation outline — Option A: `count_lines_matching`

*(Code-level outline; learner solutions may differ in structure but must satisfy every property in §3's grading checklist.)*

### 1.1 Args model and tool spec

```python
import json
import re
from pathlib import Path
from pydantic import BaseModel, Field, ValidationError

DATA_DIR = (Path(__file__).resolve().parent.parent / "data").resolve()

class CountLinesMatchingArgs(BaseModel):
    pattern: str = Field(
        ..., description="Regular expression matched against each line (Python re syntax)."
    )
    path: str = Field(
        ..., description="Log file path, relative to the data directory."
    )

TOOL_SPEC = {
    "type": "function",
    "function": {
        "name": "count_lines_matching",
        "description": (
            "Counts lines in a log file under the data directory that match a regular "
            'expression. Read-only. Returns JSON {"path": str, "count": int}. '
            "Use for questions like 'how many ERROR lines does app.log have?'."
        ),
        "parameters": CountLinesMatchingArgs.model_json_schema(),
    },
}
```

Key properties:

- Exact Ollama tools shape: `{"type": "function", "function": {name, description, parameters}}` — `parameters` is the pydantic model's JSON Schema, so schema and validation can never drift apart.
- The `description` documents behavior, return shape, read-only-ness, and a usage example — the model's *only* documentation.
- Both fields are required (Option A has no optional args by design); no extra fields are accepted (pydantic ignores unknown keys by default — acceptable; `extra="forbid"` is a defensible stricter choice).

### 1.2 Path guard (handler safety)

```python
def _resolve_under_data_dir(path: str) -> Path:
    candidate = (DATA_DIR / path).resolve()
    if not candidate.is_relative_to(DATA_DIR):
        raise PermissionError("path escapes the data directory")
    return candidate
```

- Resolve against `DATA_DIR`, then require the resolved result to remain *inside* it. This single check rejects `../` traversal, absolute paths, and symlink escapes that resolve outside the directory.
- The guard runs **after** argument validation and **before** any file is opened.

### 1.3 Handler (validate → guard → read → JSON result)

```python
def count_lines_matching(raw_args: dict) -> str:
    # 1. Validate model-produced arguments BEFORE touching the filesystem.
    try:
        args = CountLinesMatchingArgs.model_validate(raw_args)
    except ValidationError as exc:
        return f"error: invalid arguments ({exc.error_count()} issue): {exc.errors()[0]['msg']}"

    # 2. Path restriction.
    try:
        target = _resolve_under_data_dir(args.path)
    except PermissionError:
        return "error: path must stay inside the data directory"

    # 3. Compile the regex before reading (cheap failure first).
    try:
        regex = re.compile(args.pattern)
    except re.error as exc:
        return f"error: invalid regex: {exc}"

    # 4. Read-only execution.
    try:
        with target.open("r", encoding="utf-8", errors="replace") as fh:
            count = sum(1 for line in fh if regex.search(line))
    except FileNotFoundError:
        return f"error: file not found: {args.path}"

    return json.dumps({"path": args.path, "count": count})
```

- Every failure returns a **string** — the agent loop wraps it in `{"role": "tool", "content": <string>, "tool_name": "count_lines_matching"}` and the model gets a chance to recover. The handler never raises to the loop.
- Ordering is deliberate: validation → path guard → regex compile → read. Cheapest, most-likely failures first; nothing executes before validation passes.
- Read-only: the only filesystem operation is `open(..., "r")`; `errors="replace"` prevents a stray non-UTF-8 byte from crashing a scan.

### 1.4 Registry and loop integration

```python
REGISTRY["count_lines_matching"] = (TOOL_SPEC, count_lines_matching)
```

The agent loop builds `tools=[spec for spec, _ in REGISTRY.values()]` on each request, so the new tool automatically appears in the `tools` array. The executor path is unchanged: `tool_calls` → validate/execute via registry → tool-result message → next request, until a response has no `tool_calls` or the iteration cap fires.

### 1.5 Options B and C — what changes

- **B (`get_top_errors`):** `Args(path: str, k: int = Field(5, ge=1, le=20))`; the handler groups lines containing `ERROR` by the text after the severity tag, sorts by count descending, and returns `{"top": [{"message", "count"}, …]}` capped at `k`. Validation must reject `k` out of range (`ge`/`le` constraints land in the same `-`as-tool-result path). Same path guard and read-only rules.
- **C (`list_hosts`):** `Args()` with an empty schema (`{"type": "object", "properties": {}}`); the handler scans all `*.log` files under `DATA_DIR`, extracts `host=(\S+)` tokens, returns sorted distinct hostnames; an unreadable file is skipped (log/continue), not fatal. No path guard needed (no path argument), but the scan itself must stay inside `DATA_DIR`.

---

## 2. Test outlines (FakeOllamaClient, fully offline)

Fixture: `data/app.log` with a known line mix, e.g. 6 lines of which 2 contain `ERROR` (one `ERROR disk full on host=web-01`, one `ERROR timeout calling billing on host=web-02`).

1. **Happy path, scripted end-to-end (the core test).**
   - `FakeOllamaClient` scripted with two responses: (i) an assistant message with `tool_calls = [{"function": {"name": "count_lines_matching", "arguments": {"pattern": "ERROR", "path": "app.log"}}}]`; (ii) a final assistant message with no tool calls, carrying a structured JSON answer (e.g., produced under a `format` JSON Schema `{"count": {"type": "integer"}}`).
   - Assertions: request #1's `tools` array contains the `count_lines_matching` spec (exact shape); the executor sent back a `{"role": "tool", "content": …, "tool_name": "count_lines_matching"}` message whose content parses to `{"path": "app.log", "count": 2}`; the loop terminated after exactly two model calls; the final answer validated against a pydantic model.
2. **Validation failure → feedback, no execution.**
   - Scripted tool call with `{"pattern": 123, "path": "app.log"}` (wrong type).
   - Assertions: the handler returned an `error: invalid arguments…` string; **no file was opened** (monkeypatch/spy on `Path.open` or the read helper proves the body never ran); the error went back as a tool result; the loop continued to the next scripted response instead of crashing.
3. **Path-traversal rejection.**
   - Scripted tool call with `{"pattern": "x", "path": "../secrets.txt"}`.
   - Assertions: handler returns the path-guard error; nothing outside `DATA_DIR` was opened; the loop continues. (Also worth one case with an absolute path.)
4. **Iteration cap still enforced.**
   - `FakeOllamaClient` scripted to return a tool call *forever*.
   - Assertions: the loop stops at `MAX_ITERATIONS` with a clear "iteration cap reached" outcome — the test finishes (no hang), and no unbounded request count occurred.
5. *(Optional, auto-skipped live smoke test when Ollama is absent — never required to pass.)*

All tests run with `pytest` offline; the fake client records every request it received so assertions can inspect the exact `tools` array and message list.

---

## 3. Grading checklist (100 pts)

### Tool definition — 20 pts

| Criterion | Pts |
|---|---|
| Args model: correct fields/types, `Field` descriptions on every field (defaults where the option allows) | 5 |
| Tool spec in the exact Ollama shape (`type`/`function`/`name`/`description`/`parameters`), schema generated from the model (`model_json_schema()`), not hand-written | 7 |
| `description` states what the tool does, its return shape, and that it is read-only; genuinely useful to a model that cannot read code | 5 |
| Registered so the spec appears in the request's `tools` array (loop integration) | 3 |

### Validation — 20 pts

| Criterion | Pts |
|---|---|
| Validate-first ordering: pydantic validation runs before any filesystem or execution work | 8 |
| Validation failures returned as tool-result strings (loop continues; model can correct itself) — never an uncaught exception into the loop | 7 |
| A test proves the handler body does not execute on invalid args (spy/monkeypatch) | 5 |

### Handler safety — 20 pts

| Criterion | Pts |
|---|---|
| Strictly read-only (no write/create/delete/move anywhere in the handler path) | 6 |
| Path restriction: resolution anchored under the data directory; traversal (`..`), absolute paths, and escape attempts rejected with a clear error | 8 |
| Graceful, informative error returns for the option's edge cases (missing file, invalid regex / no ERROR lines / unreadable file) — every failure is a string fed back to the model | 6 |

### Tests — 25 pts

| Criterion | Pts |
|---|---|
| Happy path: scripted tool call + tool-result message (exact shape) + final structured answer + loop termination, all against a fixture file | 8 |
| Validation-failure feedback test (handler not executed) | 5 |
| Path-traversal rejection test | 5 |
| Iteration-cap test (fake model never stops; loop terminates at the cap) | 4 |
| Entire suite passes offline (no network, no live Ollama required; live tests auto-skip) | 3 |

### Documentation / README — 15 pts

| Criterion | Pts |
|---|---|
| README section explains the tool's purpose, arguments, and return shape | 5 |
| Example session transcript: user question → tool call → tool result → final answer | 7 |
| Notes the constraints: read-only, data-directory-only, validation-before-execution | 3 |

**Total: 100. Pass ≥ 80.**

Common failure patterns to watch for when grading: hand-written JSON Schema that drifts from the pydantic model; executing the handler before validation (or catching `ValidationError` *after* opening the file); a path guard that checks the raw string for `".."` instead of resolving and comparing (defeated by encoded or nested traversal); raising exceptions out of the handler (kills the loop — the exact anti-pattern of the season); tests that require a live Ollama; a `description` like "counts lines" (too thin for the model to call the tool correctly).

**Pointers:** `seasons/season-01/lessons/01-14-function-calling-structured-outputs-tool-use.md` §1–§7 (tools array shape, executor responsibility, tool vs protocol errors, loop and caps, read-only defaults), `seasons/season-01/lessons/01-02-json-and-json-schema.md` §3 (JSON Schema as a validation contract), `seasons/season-01/lessons/01-13-llm-inference-engineering.md` §5 (structured output via `format=<schema>`), and the season project's existing `get_log_tail` tool as the reference pattern.
