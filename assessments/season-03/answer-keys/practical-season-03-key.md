# Answer Key — Season 03 Practical Assessment

**Project:** linux-ops-mcp (`seasons/season-03/season-project/linux-ops-mcp/`) · **Total:** 100 points · **Pass:** ≥ 80
**Lessons:** `seasons/season-03/lessons/03-05-structured-tool-outputs.md` (§4.1 The return annotation is the output schema), `03-03-resources-templates-subscriptions.md` (§4.5 Errors in resources, §4.6 Subscriptions), `03-10-concurrency-state-database-integration.md` (§4.4 Server-minted handles, §4.5 DB-backed tools, §4.7 Async DB access), `03-11-testing-debugging-inspector-conformance.md` (§4.2 In-process testing)
**SDK pin:** Python `mcp` 2.4.0 (verified 2026-12-21)

---

## Reference Solution Outline

### Part 1 — `disk_report` (tool definition 20 + validation 20)

**Model** (`schemas.py`, following `StrictModel`):

```python
class DiskReport(StrictModel):
    """Result of ``disk_report``."""

    path: str = Field(description="Path the report was taken for.")
    total_bytes: int = Field(description="Total size of the volume, bytes.")
    used_bytes: int = Field(description="Used bytes on the volume.")
    free_bytes: int = Field(description="Available bytes on the volume.")
    used_pct: float = Field(ge=0.0, le=100.0, description="Used share, percent.")
```

**Tool** (server module):

```python
import shutil
from mcp.server.mcpserver.exceptions import ToolError

@mcp.tool()
def disk_report(path: Annotated[str, Field(description="Filesystem path to report on.")]) -> DiskReport:
    """Report disk usage for one path (total, used, free, percent)."""
    if not os.path.exists(path):
        raise ToolError(f"no such path: '{path}'")
    total, used, free = shutil.disk_usage(path)
    return DiskReport(
        path=path,
        total_bytes=total,
        used_bytes=used,
        free_bytes=free,
        used_pct=(used / total * 100.0) if total else 0.0,
    )
```

**Key mechanics.** The return annotation `-> DiskReport` *is* the `output_schema` published in `tools/list`, and the SDK validates the returned object against it before the result leaves the server — so `structured_content` is the model, field for field, and `content` carries its JSON serialization for the model. Plain `def` is acceptable (the SDK runs it in a thread); `async def` with no awaits is equally fine. The error path is `ToolError`, not a returned string and not `MCPError`: the call comes back `is_error=True` with the message in `content` and `structured_content` is `None` — a failed call has no return value to structure. Wire shape of the error (still a *successful JSON-RPC response*):

```json
{
  "result": {
    "resultType": "complete",
    "content": [{"type": "text", "text": "Error executing tool disk_report: no such path: '/nope'"}],
    "isError": true
  }
}
```

### Part 2 — `service://{name}` template + subscription (20)

**Resource** (server module, over the existing service sample data):

```python
from mcp.server.mcpserver.exceptions import ResourceNotFoundError

@mcp.resource("service://{name}")
def service_status_resource(name: str) -> str:
    """Current status of one service."""
    status = SERVICES.get(name)
    if status is None:
        raise ResourceNotFoundError(f"no service named '{name}'")
    return f"{name}: {status.state} — {status.details}"
```

The decorator registers the template (`resources/templates/list` shows `service://{name}`); an unknown name raises `ResourceNotFoundError`, which the SDK turns into the documented protocol error: `-32602` with the requested URI in `data`. Resources have only the protocol path — no `is_error` half-result.

**Mutation + both publish calls:**

```python
@mcp.tool()
async def restart_service(ctx: Context, name: str) -> str:
    """Simulate restarting a service and notify subscribers (no real process ops)."""
    status = SERVICES.get(name)
    if status is None:
        raise ToolError(f"no service named '{name}'")
    status.state = "running"
    # Two lines, no version check: notify_* reaches subscriptions/listen streams
    # (2026-07-28), send_* reaches legacy sessions. Call both, tell everyone.
    await ctx.notify_resource_updated(f"service://{name}")
    await ctx.session.send_resource_updated(f"service://{name}")
    return f"restarted {name} (simulated)"
```

**Subscription tests.** In-process acknowledgment: entering `client.listen(...)` sends `subscriptions/listen` and waits for the acknowledgment, so `sub.honored` reflects the server's echo of the requested filter — this works on the in-process `Client(mcp)` because it is a request/response, not a standalone notification. Event **delivery** needs a connection that delivers notifications, because the SDK documents that "the modern in-process path (`Client(server)` with the default `mode="auto"`) does not deliver standalone notifications today." Two acceptable shapes:

```python
# Option A: stdio subprocess (offline — no network, the child is the project itself)
params = StdioServerParameters(command="linux-ops-mcp")   # or uv run ...
async with Client(params) as client:
    async with client.listen(resource_subscriptions=["service://payment-service"]) as sub:
        await client.call_tool("restart_service", {"name": "payment-service"})
        async for event in sub:
            assert event.uri == "service://payment-service"
            break

# Option B: in-process, pinned to the era whose session carries a stream
async with Client(mcp, mode="legacy") as client:
    ...  # ctx.session.send_resource_updated() reaches this connection
```

Either is full credit; the README must state the choice and cite the in-process auto-mode caveat.

### Part 3 — `scan_journal` / `scan_next` with a server-minted handle (25)

**Handle pattern (SEP-2567 explicit state management).** No session exists to hang state on in a stateless deployment, so the scan's rows live server-side (the SQLite store) and the *only* thing that crosses the wire is an opaque handle the server minted and the client passes back as an ordinary argument.

**Storage** (SQLite, `scans` table; created in the lifespan alongside the existing store):

```sql
CREATE TABLE IF NOT EXISTS scans (
    handle     TEXT PRIMARY KEY,
    service    TEXT NOT NULL,
    level      TEXT NOT NULL,
    created_at REAL NOT NULL,
    expires_at REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS scan_rows (
    handle TEXT NOT NULL REFERENCES scans(handle) ON DELETE CASCADE,
    seq    INTEGER NOT NULL,
    line   TEXT NOT NULL,
    PRIMARY KEY (handle, seq)
);
```

**Scan (parameterized SQL — placeholders, never f-strings):**

```python
@mcp.tool()
def scan_journal(service: str, level: str = "ERROR") -> LogScanHandleResult:
    """Scan the journal store for one service; returns a handle to page through matches."""
    handle = secrets.token_urlsafe(24)                     # opaque, unguessable
    now, ttl = time.time(), 600.0
    _db.execute(
        "INSERT INTO scans (handle, service, level, created_at, expires_at) VALUES (?, ?, ?, ?, ?)",
        (handle, service, level, now, now + ttl),
    )
    _db.execute(
        "INSERT INTO scan_rows (handle, seq, line) "
        "SELECT ?, rowid, line FROM journal WHERE service = ? AND level = ?",
        (handle, service, level),
    )
    total = _db.execute(
        "SELECT COUNT(*) FROM scan_rows WHERE handle = ?", (handle,)
    ).fetchone()[0]
    return LogScanHandleResult(handle=handle, total=total)
```

**Consume (handle as an ordinary argument, validated before use):**

```python
@mcp.tool()
def scan_next(handle: str, limit: Annotated[int, Field(ge=1, le=200)] = 50) -> LogScanPageResult:
    """Return the next page of a previously created scan."""
    row = _db.execute(
        "SELECT expires_at FROM scans WHERE handle = ?", (handle,)
    ).fetchone()
    if row is None:
        raise ToolError(f"unknown scan handle: '{handle}'")       # tool-level, correctable
    if row[0] < time.time():
        _db.execute("DELETE FROM scans WHERE handle = ?", (handle,))
        raise ToolError(f"scan handle expired: '{handle}'")
    rows = _db.execute(
        "SELECT seq, line FROM scan_rows WHERE handle = ? AND seq > ? ORDER BY seq LIMIT ?",
        (handle, _last_seq(handle), limit),
    ).fetchall()
    ...
    return LogScanPageResult(rows=[...], has_more=..., next_offset=...)
```

**Design points to verify while grading:** both queries use bound parameters for every value; the handle is random (`secrets`), never a guessable sequence; validation precedes any data return, and failures are `ToolError` results the caller can read; `scan_next` is stateless with respect to workers — the paging state (last seq) either rides in the page result and comes back as an argument, or is recomputed per call; the tools are plain `def` (thread) or use an async driver — either documented. An HMAC over the handle is *not* required here because the handle is a lookup key into server-side state, not a state carrier (contrast `requestState`, where the payload itself crosses the wire and must be sealed).

### Part 4 — Test outlines (15)

Standard fixtures (matching the project's existing suite):

```python
@pytest.fixture
def anyio_backend():
    return "asyncio"

@pytest.fixture
async def client():
    async with Client(mcp, raise_exceptions=True) as c:
        yield c
```

- **disk_report:** call with a real temp dir → `is_error` False, `structured_content` has all five fields, `total_bytes > 0`; call with a nonexistent path → `is_error` True, the path in `content[0].text`, `structured_content` is `None`.
- **resource/subscription:** `list_resource_templates()` includes `service://{name}`; `read_resource("service://payment-service")` returns text; `read_resource("service://nope")` raises `MCPError` (the `-32602` protocol error — resources have only that path); `client.listen(...)` acknowledgment returns promptly and `sub.honored.resource_subscriptions` names the URI; one delivery test on a stdio or legacy-mode connection asserting a `ResourceUpdated` event after `restart_service`.
- **scan pair:** `scan_journal` returns a non-empty handle and a total; `scan_next` returns rows and `has_more` consistent with the total; an invented handle → `is_error` True with "unknown scan handle"; an expired handle (inject an old `expires_at`) → tool error. All offline, all in-process.

---

## Grading checklist (100 points)

| Area | Criterion | Points |
|---|---|---|
| **Part 1 — Tool (20)** | `DiskReport` model follows `StrictModel`; five fields with descriptions; return annotation used as the output schema; `@mcp.tool()` with docstring and arg description; registration (appears in `tools/list`) | 20 |
| **Part 1 — Validation (20)** | Happy path: `is_error=False`, `structured_content` = the model, `content` present (8); error path: `ToolError` (not a returned string, not `MCPError`) with the path in the message, `is_error=True`, `structured_content` `None` (10); test asserts both paths (2) | 20 |
| **Part 2 — Resource/subscription (20)** | Template registered and advertised (3); known read returns status (3); unknown read → `ResourceNotFoundError` → documented `-32602`, tested as a raised `MCPError` (4); `restart_service` is a simulation publishing **both** ways (5); `listen` acknowledgment + `sub.honored` tested (2); one delivery test on a delivering connection, choice documented (3) | 20 |
| **Part 3 — Handle (25)** | Parameterized SQL everywhere — any f-string SQL is an automatic −5 within this block (6); rows stored server-side, handle opaque/unguessable (5); handle returned in structured output, taken back as an ordinary argument (4); unknown/expired → `ToolError` tool-level errors, tested (5); paging with `has_more` correct; no event-loop blocking (async driver or plain `def`), documented (5) | 25 |
| **Part 4 — Tests + docs (15)** | All four coverage groups present and passing offline (10); README: one wire-level section per addition incl. the two documented decisions (delivery connection, DB access shape) (5) | 15 |
| **Total** | | **100** |

**Automatic deductions (apply within the owning block):** raw f-string SQL (−5, and the submission fails if the injection is exploitable); `MCPError`/JSON-RPC error for a tool-level failure (−5 per occurrence); `restart_service` performing real process operations (−10, violates the read-only constraint); a network-dependent test (−5, violates the offline constraint); hand-written JSON Schema instead of the return annotation (−4, defeats the SDK contract).

**Common traps observed in prior cohorts:** returning error strings from tools (`is_error=False` — looks like success); publishing only via `ctx.session.send_*` (modern `listen` clients never see it) or only via `ctx.notify_*` (legacy clients never see it); storing the scan result in a module-level dict (breaks the any-worker property the handle pattern exists for); `pytest.raises(MCPError)` on tool errors (tools return results; only protocol errors raise).
