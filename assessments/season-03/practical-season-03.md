# Season 03 — Practical Assessment

| | |
|---|---|
| **Season** | 03 — Professional MCP Server Engineering |
| **Project** | Season project **The Fleet** — server `linux-ops-mcp` (`seasons/season-03/season-project/linux-ops-mcp/`) |
| **Estimated effort** | 3–4 hours |
| **Total points** | 100 |
| **Pass mark** | ≥ 80 |
| **Conditions** | Open book, lab environment required; **offline-capable** — no network access needed to pass |
| **SDK** | Real SDK only: Python `mcp` 2.4.0 (already pinned in the project's `pyproject.toml`) |

---

## Student instructions

- This is a **build** assessment, not a written one. You extend the fleet's Python server with three new capabilities — a structured-output tool with a real error path, a resource template with subscriptions, and a database-backed scan → consume pair built on server-minted handles — and prove all three with the in-process test pattern.
- This file contains **only the brief**. The reference solution outline and the full grading checklist live in `assessments/season-03/answer-keys/practical-season-03-key.md` — instructor material. Do not open it before submitting.
- Submit: your diff (new/changed files), the test output showing all tests passing, and an updated README section for your additions.
- **Real SDK only.** Everything uses the pinned `mcp` 2.4.0 decorators, `Context`, resource registration, and the in-process `Client`. No raw JSON-RPC, no protocol reimplementation.
- **All tests offline.** No network, no external services, no paid APIs. The in-process `Client(mcp)` connection and local fixture data are enough for everything except one subscription test (see Part 2).

---

## 1. Context

`linux-ops-mcp` is the fleet's local-ops server (Python, stdio). As shipped it exposes the chapter-03-02 tool set — `parse_log_file`, `service_status`, `host_metrics`, `list_hosts`, and the progress-reporting `scan_log_for_errors` — with typed arguments, Pydantic result models in `src/linux_ops_mcp/schemas.py` (return annotations acting as `output_schema`), and an in-process test suite.

Your task: add **three new capabilities** following the existing patterns, each proven by tests.

---

## 2. Required additions

### Part 1 — `disk_report`: a structured-output tool with an error path (20 + 20 points)

Add a tool **`disk_report`**:

- **Args:** `path: str` (required), annotated with a `Field` description.
- **Returns:** a new `DiskReport` model in `schemas.py` (follow the existing `StrictModel` convention): `path`, `total_bytes`, `used_bytes`, `free_bytes`, `used_pct` — the return annotation is the output schema; the SDK validates what you return against it.
- **Source:** `shutil.disk_usage(path)` — real filesystem data, no fixtures needed.
- **Happy path:** a `CallToolResult` with `is_error=False`, human-readable `content`, and `structured_content` that is exactly the `DiskReport` object.
- **Error path:** a path that does not exist raises **`ToolError`** with a message naming the path — the call must come back as `is_error=True` with the message in `content` and **no** `structured_content`. Do not return an error string; do not raise `MCPError`.

### Part 2 — `service://{name}`: a resource template with subscription (20 points)

Add a resource template and a mutation that publishes updates:

- **Template:** `service://{name}` over the existing service sample data — `resources/templates/list` advertises it; reading a known service returns its status as text; reading an unknown service raises `ResourceNotFoundError` (the documented `-32602` protocol error with the URI in `data` — resources have only the protocol path).
- **Mutation:** a tool **`restart_service(name: str)`** — a **read-only simulation** (no real process operations) that sets the service's state to `running` in the sample data and then publishes the change **both ways**: `await ctx.notify_resource_updated(f"service://{name}")` and `await ctx.session.send_resource_updated(f"service://{name}")` — two lines, no version check, so both eras of client hear it.
- **Subscription proof:** a test opens `async with client.listen(resource_subscriptions=[...])` and verifies the acknowledged filter (`sub.honored`). One additional test must verify actual event delivery — over a connection that delivers notifications: either a stdio connection (`Client(StdioServerParameters(...))` launching the server as a subprocess — still offline) or an in-process `Client(mcp, mode="legacy")`. Note: the SDK documents that the modern in-process path (`Client(server)` with the default `mode="auto"`) does not deliver standalone notifications today — state in your README which connection your delivery test uses and why.

### Part 3 — `scan_journal` / `scan_next`: DB-backed tools with a server-minted handle (25 points)

Add a scan → consume pair over the project's SQLite store:

- **`scan_journal(service: str, level: str)`** — runs a **parameterized** query (placeholders, values bound — never f-strings) over the existing log/metrics data for one service, stores the matching rows server-side in a `scans` table (handle, rows or row ids, `created_at`, `expires_at`), mints an opaque unguessable handle (`secrets.token_urlsafe`), and returns a structured result: `{"handle": ..., "total": n}` plus a human summary.
- **`scan_next(handle: str, limit: int = 50)`** — takes the handle as an **ordinary tool argument**, validates it (exists, unexpired — a handle is untrusted input until checked), and returns the next page of rows plus `has_more`. Any worker could serve this call: the state lives in the database, not in a session or a worker-local dict.
- **Handle rules:** unknown or expired handle → a **tool-level** error (`ToolError`) the caller can read and correct, not a protocol error. Expired scans are pruned on access.
- **Concurrency:** the DB access must not block the event loop — an async driver with `await`, or plain `def` tools (the SDK runs them in a thread). State your choice in the README.

### Part 4 — Tests and documentation (15 points)

The in-process test suite must cover all three additions (offline, via `Client(mcp)` unless a test needs a delivering connection per Part 2):

- **`disk_report` (4 pts):** happy path (`structured_content` matches the model; `is_error=False`), nonexistent path (`is_error=True`, message in `content`, `structured_content` is `None`).
- **`service://{name}` (4 pts):** template advertised in `resources/templates/list`; known read returns the status; unknown read raises the documented protocol error; `listen()` acknowledgment with `sub.honored`; one event-delivery test on a delivering connection.
- **Scan pair (4 pts):** scan returns handle + total; `scan_next` pages correctly and sets `has_more`; unknown handle → `is_error=True` tool error; expired handle → tool error.
- **README (3 pts):** a short section per addition describing what it puts on the wire — the output schema from the return annotation, the template and its error code, the handle pattern (SEP-2567 explicit state management), and the two documented decisions you made (delivery connection, async/threaded DB access).

---

## 3. Constraints

- **Real SDK only.** `@mcp.tool()`, `@mcp.resource(...)`, `Context`, `ToolError`, `ResourceNotFoundError`, `Client(mcp)` — the documented v2 surface of `mcp` 2.4.0. No raw protocol code.
- **No new hard dependencies.** Allowed: the existing project dependencies (`mcp`, `pydantic`, `anyio`), the standard library (`sqlite3`, `shutil`, `secrets`, `pathlib`), and the dev extras (`pytest`, `mcp[cli]`). An async driver (`aiosqlite`) is permitted but not required — plain `def` tools with `sqlite3` are a documented, fully acceptable choice.
- **Tests offline.** No network. No test may require a running external server; stdio subprocess launches of the project itself are allowed (local, offline).
- **Read-only simulation.** `restart_service` never touches real processes. `disk_report` only reads filesystem statistics.
- **Follow existing patterns.** Result models in `schemas.py` (`StrictModel`, `extra="forbid"`), tools/resources in the server module, tests in `tests/` with the existing fixtures.

---

## 4. Deliverable checklist

- [ ] `DiskReport` model in `schemas.py`; `disk_report` tool with structured output and `ToolError` path
- [ ] `service://{name}` resource template: advertised, readable, `ResourceNotFoundError` on unknown names
- [ ] `restart_service` simulation publishing the update both ways (`notify_resource_updated` + `send_resource_updated`)
- [ ] Subscription tests: acknowledgment + `sub.honored`; event delivery on a delivering connection (choice documented)
- [ ] `scan_journal`: parameterized SQL, server-side storage, opaque handle in the structured result
- [ ] `scan_next`: handle as ordinary argument, validation (unknown/expired → tool error), paging with `has_more`
- [ ] DB access shape chosen and documented (async driver or plain `def` in a thread)
- [ ] Test suite: all required cases pass offline
- [ ] README: one wire-level section per addition

---

## 5. Grading overview (100 points)

| Area | Points |
|---|---|
| Part 1 — Tool definition (`DiskReport` model, return annotation as output schema, registration, description quality) | 20 |
| Part 1 — Validation (`is_error` semantics, `ToolError` with message, no `structured_content` on errors, no returned error strings) | 20 |
| Part 2 — Resource template + subscription (template advertised and readable, documented error, both publish calls, acknowledgment + delivery tests) | 20 |
| Part 3 — Handle pattern (parameterized SQL, server-side state, opaque handle, validation, paging, no event-loop blocking) | 25 |
| Part 4 — Tests + documentation (coverage, offline, README wire-level sections) | 15 |
| **Total** | **100** |

---

*End of brief. Build your extensions, run the test suite, and submit the diff + test log.*
