# Season 01 — Practical Assessment

| | |
|---|---|
| **Season** | 01 — Software, AI and LLM Foundations |
| **Project** | Season project **ops-assistant** (`seasons/season-01/season-project/`) |
| **Estimated effort** | 3–4 hours |
| **Total points** | 100 |
| **Pass mark** | ≥ 80 |
| **Conditions** | Open book, lab environment required; **offline-capable** — no network access needed to pass |

---

## Student instructions

- This is a **build** assessment, not a written one. You extend the season project with one new tool, end-to-end, and prove it with tests.
- This file contains **only the brief**. The reference solution and the full grading checklist live in `assessments/season-01/answer-keys/practical-season-01-key.md` — instructor material. Do not open it before submitting.
- Submit: your diff (new/changed files), the test output showing all tests passing, and the updated README section.

---

## 1. Context

The season project **ops-assistant** is a local agent that answers operational questions about the log files in its `data/` directory. It already has:

- an **agent loop** that talks to Ollama's `/api/chat` with a registered `tools` array, executes tool calls, feeds results back, and stops when the model returns no `tool_calls` (with a **max-iteration cap**);
- a **tool registry** mapping tool names to (spec, handler) pairs;
- an **`OllamaClient`** (real HTTP) and a **`FakeOllamaClient`** (scripted responses for offline tests);
- one existing read-only tool (`get_log_tail`) that demonstrates the full path: pydantic `Args` model → JSON Schema → registry → handler → tests.

Your task: add **one new read-only tool of your choice** from the list in §2, following the same end-to-end path.

*(Module and class names may differ slightly in your checkout; adapt to the actual structure. The required path is what matters, not the names.)*

---

## 2. Choose one tool to implement

Pick **exactly one** of the following. All three are read-only and operate on files under the project's `data/` directory.

### Option A — `count_lines_matching`

- **Args:** `pattern: str` (a regular expression), `path: str` (a file path relative to the data directory).
- **Behavior:** read the file, count lines where the regex matches, return JSON `{"path": <str>, "count": <int>}`.
- **Edge cases:** invalid regex; path outside the data directory; missing file.

### Option B — `get_top_errors`

- **Args:** `path: str` (relative to the data directory), `k: int = 5` (how many to return, 1–20).
- **Behavior:** read the file, collect lines containing the substring `ERROR`, group by the message text after the severity tag, return JSON `{"top": [{"message": <str>, "count": <int>}, …]}` — at most `k` entries, sorted by count descending.
- **Edge cases:** no ERROR lines; `k` out of range; path outside the data directory; missing file.

### Option C — `list_hosts`

- **Args:** none (empty parameters object).
- **Behavior:** scan all `*.log` files in the data directory for tokens like `host=web-01`, and return JSON `{"hosts": [<str>, …]}` — distinct hostnames, sorted.
- **Edge cases:** no matches; unreadable file (skip it, do not fail the whole scan).

---

## 3. Required implementation path (all six steps)

1. **Args model.** A pydantic v2 model for the tool's arguments, with `Field(...)` descriptions for every field. Defaults where the spec allows them.
2. **Tool spec.** The exact Ollama tools-array shape: `{"type": "function", "function": {"name", "description", "parameters"}}`, where `parameters` is the Args model's JSON Schema (`model_json_schema()`). The `description` must tell the model what the tool returns and that it is read-only — remember: it is the model's only documentation.
3. **Registry.** Register the tool (spec + handler) so the agent loop includes it in the `tools` array of the next request.
4. **Handler.** Signature `handler(raw_args: dict) -> str`. It must: validate `raw_args` with the Args model **before** touching the filesystem; if file-based, resolve the path **under the data directory only** (reject `..` traversal and absolute paths); perform only read-only operations; return a JSON string on success and a short human-readable error string on failure (the error is fed back to the model as a tool result — never raise to the loop).
5. **Tests with `FakeOllamaClient`.** Using the fake client (no network), script a full session: (i) first model response returns a `tool_calls` entry for your tool; (ii) the executor validates and runs the handler against a fixture file in `data/`; (iii) the tool result is sent back; (iv) the final model response returns a structured answer, and the loop terminates. Also test at minimum: an invalid-arguments call (validation error is fed back, handler does **not** execute), a path-traversal attempt (rejected), and that the **max-iteration cap** still holds when the fake model never stops calling tools.
6. **README update.** A short section in the project README: what the tool does, its arguments, one example session transcript (tool call → result → final answer).

---

## 4. Constraints

- **No new dependencies.** Allowed: pydantic v2, httpx, jsonschema, pytest, numpy, and the standard library — nothing else.
- **Tests must pass offline.** No test may require a running Ollama server; use `FakeOllamaClient` with scripted responses. (A live smoke test is welcome but must be skipped automatically when the server is absent.)
- **Read-only.** No handler may write, delete, or modify anything. File access is restricted to the data directory.
- **Iteration cap respected.** Your changes must not weaken the agent loop's max-iteration cap, and a test must demonstrate it.
- **Validation before execution.** Model-produced arguments are untrusted input; nothing executes before pydantic validation passes.

---

## 5. Deliverable checklist

- [ ] Args pydantic model with field descriptions (and defaults where specified)
- [ ] Tool spec in the exact Ollama `tools` shape, with a genuinely useful `description`
- [ ] Registry entry; tool appears in the request's `tools` array
- [ ] Handler: validate-first, path guard, read-only, JSON-string results, error-as-tool-result
- [ ] Offline test suite: happy path (scripted tool call + final structured answer), validation failure, traversal rejection, iteration cap
- [ ] Test run output: all tests pass offline
- [ ] README section with example session

---

## 6. Grading overview (100 points)

| Area | Points |
|---|---|
| Tool definition (Args model + spec shape + description quality) | 20 |
| Validation (pydantic-first, validation-feedback path, no execution on bad args) | 20 |
| Handler safety (read-only, path restriction, graceful error returns) | 20 |
| Tests (offline, scripted FakeOllamaClient, coverage of the four required scenarios) | 25 |
| Documentation (README section, example session) | 15 |
| **Total** | **100** — pass ≥ 80 |

Detailed grading criteria are in the answer key (`assessments/season-01/answer-keys/practical-season-01-key.md`), together with a reference implementation outline for Option A.

---

*End of brief. Build carefully: the reference solution in the key is one good answer, not the only one.*
