# Season 02 — Exercise 02-12: Interoperability Test Harness

**Lesson:** `seasons/season-02/lessons/02-12-versioning-errors-interoperability-sep-process.md`
**Est. total time:** 4–5 hours
**Stack:** Python 3.12, pydantic v2, jsonschema, pytest — no MCP SDK (raw protocol only)

---

## Exercise 1: The assertion library (45 min)

Build the spec-rule assertion library — every function's docstring cites its rule
(base spec + Versioning, rev `2026-07-28`).

**Functions to implement:**

- `assert_meta_gate(server)` — a request without `_meta` (or missing
  `protocolVersion` / `clientCapabilities`) → `-32602`.
- `assert_version_negotiation(server)` — version `"1999-01-01"` → `-32022` with a
  non-empty `data.supported`.
- `assert_capability_gating(server)` — a tool that requires `elicitation`, called
  without it declared → `-32021` with `data.requiredCapabilities` naming it.
- `assert_result_type(server)` — a successful result carries `resultType`; absent
  (simulated older server) is read as `"complete"`.
- `assert_input_required_scope(server)` — an `input_required` result appears only
  for `tools/call` / `resources/read` / `prompts/get`; for any other method the
  server either completes or errors, never `input_required`.
- `assert_no_reserved_codes(emitted)` — no `-32002`, no `-32042`, no undefined
  `-3202x` codes in a recorded emission set.

**Acceptance criteria:** each function passes against a correct server (build a
minimal fake with a dispatch method, or reuse your season server) and *fails*
against a deliberately broken fake (one mutation per rule: drop the meta gate,
return `-32001`, emit `-32002`, return `input_required` from `tools/list`, etc.).
Docstrings contain the quoted spec fragment they enforce.

---

## Exercise 2: The version matrix (40 min)

Implement the parametrized matrix against your Season 02 raw server:

```python
REQUEST_KINDS = ["server/discover", "tools/list", "prompts/list",
                 "tools/call", "prompts/get"]

@pytest.mark.parametrize("version", ["2026-07-28", "2025-11-25"])
@pytest.mark.parametrize("kind", REQUEST_KINDS)
async def test_version_matrix(server, version, kind): ...
```

**Requirements:**

- Success → result with `resultType: "complete"` (or legitimately MRTR-shaped for
  the input-requiring kinds, if your server has one).
- Error → only documented codes (`-32601`, `-32602`, `-32022`); anything else in
  the `-3202x` range is a failure (undefined code emission).
- One explicit unsupported-version test asserting the `supported` list contains
  `2026-07-28`.
- One negative-`_meta` probe per request kind (not just one global): every kind
  must independently enforce the `_meta` gate.

**Acceptance criteria:** the full matrix runs green against your server; flipping
your server's `_meta` gate off (comment out one line) turns at least five tests
red (one per kind).

---

## Exercise 3: Era-probe harness (50 min)

Implement the client-side era decision tree as code + tests (Versioning, rev
`2026-07-28`, Backward Compatibility + the stdio/HTTP binding pages).

**Requirements:**

- `probe_era_stdio(send)`: `server/discover` with modern `_meta` → `DiscoverResult`
  = "modern"; `-32022` (or other recognized modern errors `-32020`/`-32021`) =
  "modern-wrong-version" (retry modern, never fall back); any other error or
  timeout = "legacy".
- `probe_era_http(post)`: modern POST; on `400`, parse the body — recognized
  modern JSON-RPC error → modern (correct or re-version); empty/unrecognized →
  "legacy" (fall back to `initialize`); `400`/`404`/`405` with no modern error
  body → try GET; SSE + `endpoint` event → "http-sse" (deprecated 2024-11-05
  transport).
- Cache the era per server identity (process id / origin), as the spec SHOULDs;
  re-probe only when a cached assumption fails.

**Fake servers to build (in-memory):**

1. Modern-only: answers `server/discover`; rejects `initialize` with `-32601`
   *and* the error message names `"2026-07-28"` (the SHOULD for legacy clients).
2. Legacy-only: silent or erroring on `discover`; answers `initialize`.
3. Dual-era: answers both lanes; `ping` works after `initialize`.
4. HTTP+SSE: POST fails `405` with an empty body; GET returns
   `event: endpoint\ndata: /rpc\n\n`.

**Acceptance criteria:** all four fakes classified correctly; a test that the
modern-wrong-version path retries with `data.supported` rather than falling back
to `initialize`; a test that the era is cached (second probe makes zero network
calls — spy on `send`).

---

## Exercise 4 (Debugging): The failing server (55 min)

This server fails **six** harness checks. Run your Exercise 1/2 harness against
it, identify the failing rules, and fix the server (not the harness).

```python
SUPPORTED = ["2026-07-28"]

async def dispatch(self, message: dict) -> dict:
    if message.get("method") == "server/discover":
        return {"jsonrpc": "2.0", "id": message["id"], "result": {
            "supportedVersions": SUPPORTED, "capabilities": {}}}     # bug A zone
    meta = (message.get("params") or {}).get("_meta") or {}
    version = meta.get("io.modelcontextprotocol/protocolVersion")
    if version and version not in SUPPORTED:
        return self.error(message["id"], -32602,                     # bug B
                          f"Unsupported version {version}")
    if message.get("method") == "tools/call":
        return await self._tools_call(message)                        # bug C zone
    if message.get("method") == "initialize":                         # bug D
        return self.error(message["id"], -32601, "Method not found")
    if message.get("method") == "tools/list":
        return {"jsonrpc": "2.0", "id": message["id"], "result": {
            "tools": self._tools, "resultType": "complete",
            "ttlMs": -1, "cacheScope": "public"}}                     # bug E
    return self.error(message["id"], -32042, "URL elicitation")       # bug F

async def _tools_call(self, message: dict) -> dict:
    result = await self.registry.run(message)                          # bug G zone
    return {"jsonrpc": "2.0", "id": message["id"], "result": result}
```

**Bugs (map each to the harness check that catches it):**

1. **A — `DiscoverResult` missing `resultType` and cache hints** (rev `2026-07-28`:
   all results carry `resultType`; discover is a `CacheableResult` operation —
   `ttlMs`/`cacheScope` required, and `ttlMs` MUST be ≥ 0).
2. **B — Unsupported version answered with `-32602`** instead of `-32022` with
   `data.supported` (the client's retry depends on the machine-readable list).
3. **C — No `_meta` gate at all:** requests with no
   `protocolVersion`/`clientCapabilities` are processed instead of rejected with
   `-32602`.
4. **D — `initialize` answered with a bare `-32601`:** a modern-only server SHOULD
   name its supported versions in any error returned to `initialize` (legacy
   clients have no fall-forward mechanism — this is their only diagnostic). (If
   you want dual-era instead, that is a legitimate alternative fix — then answer
   `initialize` properly and let `ping` work. Either is spec-valid; document your
   choice.)
5. **E — `ttlMs: -1`** (servers MUST provide `ttlMs >= 0`; negative is invalid —
   clients would be told to ignore it, but the server must not emit it).
6. **F — emitting `-32042`** (URL-elicitation-required, `2025-11-25`-only code:
   implementations of the current version MUST NOT emit it; reserved codes stay
   reserved).
7. **G — `_tools_call` results lack `resultType`** and the method can return
   `input_required`-shaped results to *any* method through shared code — scope the
   MRTR shape to `tools/call`/`resources/read`/`prompts/get` only.

**Acceptance criteria:** before: ≥6 failing harness checks with citations; after:
full matrix green; a short write-up mapping each fix to the spec sentence.

---

## Exercise 5 (Design): your product's compatibility policy (35 min)

You run "OpsBridge", an MCP server product with a mixed client fleet. Write a
one-page policy (markdown) deciding and justifying:

1. **Supported versions** — you currently support `2025-11-25` and `2026-07-28`.
   Clients: 60% modern-only, 25% dual-era, 15% legacy-only (initialize-based).
   Given the compatibility matrix (nine rows, two "Fails" rows), what do you
   support next quarter and why?
2. **Era strategy** — modern-only, dual-era, or dual-era-with-sunset-date?
   Reference the matrix rows that drive the decision and the deprecation
   timeline (earliest removal ≥ 2027-07-28 for Roots/Sampling/Logging) for your
   sunset choice.
3. **Error-code policy** — where do OpsBridge application errors live, and which
   spec codes are you allowed to emit? (Cite the allocation policy.)
4. **Deprecation actions** — you use Sampling (in three tools) and protocol
   Logging. What is the migration plan and the deadline anchor?
5. **Conformance cadence** — harness on every commit vs. nightly vs. release
   candidate; what subset runs where, and what gates a release?

**Acceptance criteria:** every decision cites a spec artifact (matrix row, registry
entry, changelog line, or base-spec rule); the sampling/logging plan names the
migration paths from the registry (direct LLM provider APIs; stderr + OpenTelemetry)
and anchors on the earliest-removal date; the policy fits on one page.

---

## Exercise 6 (Advanced): schema-backstop + full harness report (45 min)

Add the structural backstop and produce a conformance report.

**Requirements:**

- Download (or reconstruct from the local corpus) the JSON Schema export for
  `2026-07-28`; validate every response collected by your version matrix against
  the matching definition (`DiscoverResult`, `ListToolsResult`, `ListPromptsResult`,
  `CallToolResult`, `GetPromptResult`, `InputRequiredResult`).
- Gate the validation behind a flag: on by default in CI, off in production hot
  paths.
- Generate a final report: one line per checklist item from lesson §4.5 —
  `PASS/FAIL — item — spec citation`. Include the ten checklist items even if some
  are "N/A (not implemented)".

**Acceptance criteria:**

- One deliberately-wrong result (hand-corrupt a `CallToolResult`) is caught by the
  schema backstop, not just by your assertions.
- The report file exists (`conformance-report.md`) with all ten items; every FAIL
  has a citation; every PASS has one too.
- A `conftest.py` fixture assembles `collected_results` once per run (no
  double-dispatching), and the whole suite stays under 10 seconds.
