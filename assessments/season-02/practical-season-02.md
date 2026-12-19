# Season 02 — Practical Assessment

| | |
|---|---|
| **Season** | 02 — MCP Architecture and Official Specifications |
| **Project** | Season project **raw-mcp** (`seasons/season-02/season-project/raw-mcp/`) |
| **Estimated effort** | 3–4 hours |
| **Total points** | 100 |
| **Pass mark** | ≥ 80 |
| **Conditions** | Open book, lab environment required; **offline-capable** — no network access needed to pass |

---

## Student instructions

- This is a **build** assessment, not a written one. You extend the season project with one new tool, one resource template with subscriptions, and one MRTR flow, end-to-end, and prove them with tests over the in-memory transport.
- This file contains **only the brief**. The reference solution and the full grading checklist live in `assessments/season-02/answer-keys/practical-season-02-key.md` — instructor material. Do not open it before submitting.
- Submit: your diff (new/changed files), the test output showing all tests passing, and an updated README section for your additions.
- **No MCP SDKs.** All code works directly against the raw protocol shapes in `src/raw_mcp/protocol.py`. The existing server already defines pydantic v2 models for tools, results, resources, subscriptions, MRTR, and notifications — extend them, do not replace them.

---

## 1. Context

The season project **raw-mcp** is a dual-era MCP server (modern `2026-07-28` + legacy `initialize` fallback) with an in-memory transport for fast offline testing. As shipped, it has:

- 6 tools with pydantic-validated arguments, `outputSchema`, `structuredContent`, `isError` error paths, and progress tokens.
- An MRTR demo tool (`confirm_incident`) that returns an `InputRequiredResult` with an elicitation form and verifies `requestState` on retry.
- A resource template `ops://metrics/{host}` backed by the sample data, plus `subscriptions/listen` with `notifications/resources/updated` delivery.
- Server-side log level handling per spec (`io.modelcontextprotocol/logLevel` in `_meta`).
- A dual-era client with pending-table correlation and MRTR callback support.

Your task: add **three new capabilities** following the existing patterns.

---

## 2. Required additions

### Part 1 — New Tool with `outputSchema` + `structuredContent` + `isError` path (40 points: definition 20 + validation 20)

Add a tool **`concat_strings`**:

- **Args:** `a: str` (required), `b: str` (required).
- **Description:** "Joins two text strings and returns the concatenated result."
- **`inputSchema`** with both fields required.
- **`outputSchema`:** `{"type": "object", "properties": {"result": {"type": "string"}}}`.
- **Successful result:** A `CallToolResult` with `isError: false`, a human-friendly `content` text, and `structuredContent: {"result": <a + b>}` that conforms to the `outputSchema`.
- **Error path (both cases):** Returns `isError: true` with a descriptive `content` text — no `structuredContent` on errors — when either argument is missing or is not a string.

The tool must appear in `tools/list` with its schemas.

### Part 2 — Resource Template with Subscription (20 points)

Add a resource template **`config://{section}`**:

- **Template URI:** `config://{section}` — follows RFC 6570 level-1 template syntax.
- **Underlying data:** a hardcoded dict `{"log_level": "info", "port": "8080"}` (in-memory, no file I/O) — `{section}` is the dict key.
- **`resources/templates/list`** includes the template with a `name` and `description`.
- **`resources/read`** returns `text/plain` content for known sections, and returns a `-32602` JSON-RPC error for unknown sections.
- **Subscription:** The server's `resources` capability already declares `subscribe: true`. When a client sends `subscriptions/listen` with the template's concrete URIs (e.g., `config://port`) in `resourceSubscriptions`, the server acknowledges and then delivers a `notifications/resources/updated` for that URI on the listen stream.

### Part 3 — MRTR Flow: `restart_service` Elicitation-Style Confirmation (25 points)

Add a tool **`restart_service`** — a **read-only simulation** (no real process restart):

- **Args:** `service_name: str` (required), `reason: str` (optional).
- **First call (no `inputResponses` in params):** The tool returns an `InputRequiredResult`:
  - `resultType: "input_required"`
  - `inputRequests` containing an `elicitation/create` (form mode) with a `message` asking the user to confirm, and a `requestedSchema` for a single boolean field `"confirmed"` (type `"boolean"`, required).
  - `requestState`: a server-minted opaque blob that integrity-protects the tool's original arguments. Use HMAC-SHA256 with a per-server secret key; encode the payload + HMAC as base64 in `requestState`. The payload MUST include the service name.
- **Retry (params contain `inputResponses`):** The server verifies `requestState` integrity (rejects tampered state with `isError: true`). Then checks the response:
  - If `action: "accept"` and `content.confirmed: true` → returns a final `CallToolResult` (`resultType: "complete"`, `isError: false`) describing the simulated restart (include `service_name` and `reason` in the text).
  - If `action: "decline"`, `action: "cancel"`, or `confirmed: false` → returns `isError: true` with a message that the restart was declined.
- **Padding attacks:** Use `hmac.compare_digest` for the MAC comparison.

### Part 4 — Tests and Documentation (15 points)

Tests over the in-memory transport (`InMemoryTransport`) must cover:

- **`concat_strings`** (4 pts): happy path (`isError: false`, correct concatenation, `structuredContent.result`), missing-argument error (`isError: true`), wrong-type error (`isError: true`).
- **`config://{section}`** (3 pts): `resources/templates/list` includes `config://{section}`; `resources/read` known section returns correct text; unknown section returns `-32602`; subscription establishment + `notifications/resources/updated` delivery.
- **`restart_service`** (3 pts): initial call returns `InputRequiredResult` with correct shape; accepting retry returns final result; declining retry returns `isError: true`; tampered `requestState` detected and rejected.

Also update the project README with a short section describing each addition (5 pts).

All tests must pass **offline** — no network access. Use the existing `InMemoryTransport` and `conftest.py` fixtures.

---

## 3. Constraints

- **No SDKs.** All shapes extend the pydantic v2 models and protocol helpers in `src/raw_mcp/`.
- **No new dependencies.** Allowed: pydantic v2, httpx, pytest, jsonschema, and the standard library — same as the existing project.
- **Tests offline.** No test may require a running external server; use `InMemoryTransport`.
- **Read-only.** `restart_service` is a simulation — no actual process operations. `concat_strings` and `config://{section}` do not write to disk.
- **Follow existing patterns.** Tool registration in `server.py`, pydantic args models in `schemas.py`, `_build_call_tool_result` for structured outputs, `notifier` hook for subscription delivery.

---

## 4. Deliverable checklist

- [ ] `concat_strings` tool definition: pydantic args model, `inputSchema`/`outputSchema`, `description`
- [ ] `concat_strings` handler: happy path with `structuredContent`, missing-arg error path, wrong-type error path
- [ ] `config://{section}` resource template: `resources/templates/list` + `resources/read` for known and unknown sections
- [ ] Subscription delivery: `notifications/resources/updated` on the listen stream for a subscribed `config://` URI
- [ ] `restart_service` tool definition: `inputSchema`, `description`
- [ ] `restart_service` handler: first-call `InputRequiredResult` with correct elicitation shape and HMAC-protected `requestState`
- [ ] `restart_service` retry: accept path, decline/cancel path, tampered-state rejection
- [ ] Test suite: all required cases pass offline on `InMemoryTransport`
- [ ] README update: short section for each addition

---

## 5. Grading overview (100 points)

| Area | Points |
|---|---|
| Part 1 — Tool definition (`inputSchema`, `outputSchema`, description quality, registration) | 20 |
| Part 1 — Validation (`isError` semantics, missing-arg handling, wrong-type handling, `structuredContent` on happy path only) | 20 |
| Part 2 — Resource template (`templates/list` + `resources/read` known/unknown) | 10 |
| Part 2 — Subscription lifecycle (acknowledgment + `notifications/resources/updated` delivery) | 10 |
| Part 3 — `InputRequiredResult` shape and elicitation request | 8 |
| Part 3 — `requestState` HMAC integrity (construction + verification + tamper rejection) | 10 |
| Part 3 — Retry semantics (accept, decline, cancel handling) | 7 |
| Part 4 — Tests (coverage of all required cases, offline) | 10 |
| Part 4 — Documentation (README update) | 5 |
| **Total** | **100** |

---

*End of brief. Build your extensions, run `make test`, and submit the diff + test log.*
