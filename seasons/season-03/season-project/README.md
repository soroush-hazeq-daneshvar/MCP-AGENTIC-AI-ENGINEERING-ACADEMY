# Season 03 — The Fleet Project

Four MCP servers and one client, built on the **official SDKs** — the
Season 03 answer to Season 02's from-scratch `raw-mcp`. In Season 02 you
wrote the wire protocol by hand: JSON-RPC envelopes, a dispatcher,
hand-built JSON Schema, a pending-request table. Here, every one of those
hand-written handlers becomes a decorator or a constructor argument, and
the fleet gets real: **multiple servers, one client, namespacing,
routing, per-server policies.**

| Server | SDK | Language | What it owns |
|---|---|---|---|
| **linux-ops-mcp** | `mcp` 2.4.0 | Python | The ops box: logs, service registry, host metrics |
| **monitoring-mcp** | `mcp` 2.4.0 | Python | The monitoring DB: parameterized SQL, SLOs, scan handles |
| **k8s-status-mcp** | `@modelcontextprotocol/server` 2.6.0 | TypeScript | Cluster status (built in parallel — see [`k8s-status-mcp/`](./k8s-status-mcp/)) |
| **logsearch-mcp** | `rmcp` 3.16.0 | Rust | High-speed log search (built in parallel — see [`logsearch-mcp/`](./logsearch-mcp/)) |
| **fleet-client** | `mcp` 2.4.0 | Python | One client for the whole fleet: registry, router, policies |

The TypeScript and Rust servers are being built in parallel as siblings
of this directory; when their folders land, the fleet client's
`ServerSpec` list is the only thing that grows. The two Python servers
and the client below are **complete, tested, and runnable today**.

**Everything runs offline.** Tests use in-process `Client(server)`
connections (no subprocess, no port — the SDK's own testing pattern);
sample data is deterministic; sqlite needs no services; no paid APIs.

---

## Architecture

```
                       ┌────────────────────────┐
                       │       fleet-client      │   one FleetClient,
                       │  namespaced registry    │   N per-server Clients
                       │  rule-based router      │
                       │  per-server timeouts    │
                       └───┬──────────┬─────┬───┘
                           │          │     │
        in-process (tests  │          │     │  streamable HTTP (real runs)
        & demo) ───────────┤          │     ├──────────────┐
                           │          │     │              │
                  ┌────────▼───┐ ┌────▼─────▼──┐  ┌────────▼───────┐
                  │ linux-ops- │ │ monitoring- │  │ k8s-status-mcp │ (TS, parallel)
                  │    mcp     │ │    mcp      │  │ logsearch-mcp  │ (Rust, parallel)
                  └─────┬──────┘ └──────┬──────┘  └────────────────┘
                        │               │
                 sample_data/      sample_data/metrics.db
                 app.log           sqlite (lab) → PostgreSQL (prod path)
                 services.json     service_hosts, slo_targets
                 metrics.db         server-minted scan handles
```

Both Python servers expose a tool named `list_hosts` — on purpose. The
fleet client's registry namespaces them (`linux-ops.list_hosts` vs
`monitoring.list_hosts`), and its `collisions()` report names every bare
tool name a caller must namespace. Two servers, zero ambiguity.

---

## The Python half in detail

### linux-ops-mcp — the ops box

Evolution of Season 02's `parse_log_file` / `service_status` /
`host_metrics` / `incident_scan` tools, now as SDK-registered functions
with typed arguments, `readOnlyHint` annotations, and structured outputs:

* **Tools** — `parse_log_file` (typed args via `Annotated[..., Field]`;
  `Literal` level filter rejected at the schema), `service_status`,
  `host_metrics`, `list_hosts`, and `scan_log_for_errors` (the slow scan:
  `ctx.report_progress` per step, cancellation-aware `finally`).
* **Resources** — `logs://app` (the log file), `services://registry`
  (JSON), and the URI template `logs://{service}` — with the SDK's
  path-safety layer rejecting traversal before the handler runs.
* **Prompt** — `incident_report(service, window_minutes)`: a multi-message
  briefing that embeds live registry state read through the `Context`.
* **Errors** — the two-tier model from the spec, as SDK exceptions:
  `ToolError` for things a smarter model could fix (unknown host →
  "call list_hosts first"), `ResourceNotFoundError` for a template that
  matched but found nothing.
* **Logging** — the verified model: stdlib `logging` with
  `ctx.request_id` correlation, level set by `MCPServer(log_level=...)`.
  Protocol logging through the Context is deprecated (SEP-2577) and is
  not used.

### monitoring-mcp — the DB box

* **Lifespan-held DB connection** — sqlite opens in the lifespan, closes
  in its `finally`; every handler reaches it through
  `ctx.request_context.lifespan_context`. Over HTTP the lifespan runs
  once at startup; in-process test connections each run their own.
* **Parameterized SQL** — `query_metrics` binds every value (the executed
  SQL is echoed in the result as proof); `top_hosts` whitelists the one
  thing SQL cannot bind (ORDER BY direction); `service_slo` joins
  targets → hosts → metrics, even the `IN` list is bound.
* **Progress + cancellation** — `deep_scan` streams ordered progress and
  unwinds through `finally` when the client gives up.
* **Server-minted scan handles** — the stateless-era replacement for
  Season 02's session-bound tasks: `start_deep_scan` mints an opaque
  handle, `scan_status` polls it, `scan_report` consumes it (one-shot).
* **Production path** — sqlite is the lab default; PostgreSQL via
  container is documented below, and only `db.connect()` changes.

### fleet-client — one client, the whole fleet

* **Per-server `Client`** — the SDK client is era-neutral by default
  (probes `server/discover`, falls back to the legacy handshake), so the
  fleet is era-safe by construction; `protocol_versions` records what
  each connection negotiated.
* **Namespaced registry** — one `tools/list` per server at connect, held
  under `server.tool` keys; bare names resolve only when unambiguous.
* **Rule-based router** — deterministic keyword rules (no LLM, no
  network) pick server + tool + arguments for a query, and every
  decision carries its matched keywords and a reason.
* **Per-server timeout policy** — `read_timeout_seconds` per spec
  (overridable per call); a timeout raises `RequestTimeoutError` and the
  fleet stays usable.
* **Discovery caching** — the registry is one list per server; beneath
  it the SDK's response cache honors server `ttlMs` hints (tests inject a
  fake clock so TTL expiry needs no sleeping).
* **Two transports, one API** — in-process for tests and the demo
  (`ServerSpec(name, server=...)`), streamable HTTP for real runs
  (`ServerSpec(name, url="http://.../mcp")`).

---

## Run and test (fully offline)

Each package is self-contained; the client installs the two servers
editable alongside itself.

```bash
# linux-ops-mcp
cd linux-ops-mcp
make install && make data && make test    # 22 tests

# monitoring-mcp
cd ../monitoring-mcp
make install && make data && make test    # 17 tests

# fleet-client (installs both servers into its venv)
cd ../fleet-client
make install && make test                 # 28 tests
make demo                                 # scripted multi-server transcript
```

`make demo` runs the whole story in-process: connect → registry →
namespaced calls → routed queries across both servers → live progress →
the scan-handle round trip. Exit 0, deterministic output.

### Real runs over streamable HTTP

```bash
cd linux-ops-mcp   && make run-http   # 127.0.0.1:8100/mcp
cd monitoring-mcp  && make run-http   # 127.0.0.1:8200/mcp
cd fleet-client    && make demo-http  # or:
fleet-client demo --http linux-ops=http://127.0.0.1:8100/mcp \
                  --http monitoring=http://127.0.0.1:8200/mcp
```

Over HTTP the same transcript runs against real servers — and the
monitoring lifespan (and its scan-handle registry) is shared by every
connection for the life of the process, which is exactly what the
stateless handle pattern is for.

### From sqlite to PostgreSQL (production path)

The lab DB is one sqlite file. The production path is PostgreSQL behind
a container:

```bash
docker run -d --name metrics-db -p 5432:5432 \
  -e POSTGRES_PASSWORD=metrics -e POSTGRES_DB=metrics postgres:16
```

Only `monitoring_mcp/db.py` changes: swap `sqlite3.connect` for a pool
(`psycopg_pool.AsyncConnectionPool`), keep the same plain SQL, and move
the scan registry from the lifespan dict to a table keyed by handle so
any replica can serve `scan_status`/`scan_report`. The tools, schemas,
and tests do not change — that isolation is the point of keeping SQL in
`db.py` and state in the lifespan.

---

## MCP Inspector smoke checklist

The Inspector is the official click-through client (`mcp dev`; needs
`npx` on PATH). For each Python server:

```bash
cd linux-ops-mcp   && make inspect    # = mcp dev src/linux_ops_mcp/server.py --with-editable .
cd monitoring-mcp  && make inspect
```

Walk this list and check every box:

**linux-ops-mcp**
- [ ] Tools tab lists 5 tools; `parse_log_file` shows a form with a
      required `path`, an optional `level` dropdown (INFO/WARN/ERROR),
      and a `tail` spinner (1–500, default 50) — all built from the type
      hints.
- [ ] Call `parse_log_file` with `path=app.log`, `level=ERROR` → 24
      entries; the result shows text content *and* structured JSON.
- [ ] Call it with `path=../app.log` → a red tool error suggesting
      `app.log` (the server's own argument check).
- [ ] Call `scan_log_for_errors` with `steps=6` → the progress bar
      advances 1/6 … 6/6; cancel mid-scan and the server log (stderr)
      shows `scan interrupted`.
- [ ] Resources tab: `logs://app` and `services://registry` (JSON);
      Templates tab: `logs://{service}`. Read `logs://payment-service`;
      read `logs://nope` → the not-found error names known services.
- [ ] Prompts tab: `Incident report` renders a two-message conversation
      with the live registry state in the first message.

**monitoring-mcp**
- [ ] `query_metrics` with `host=host-7` → 4 rows; the structured result
      echoes the parameterized SQL and the bound parameters.
- [ ] `query_metrics` with `host=host-1' OR '1'='1` → 0 rows (the
      injection payload matched nothing — it was data, not SQL).
- [ ] `top_hosts` with `metric=disk`, `order=lowest` → the 38.0 tier
      first (direction came from the whitelist).
- [ ] `service_slo` for `payment-service` → `breached: true`
      (0.014 observed vs 0.005 target).
- [ ] `start_deep_scan` → a handle; `scan_status` with it → progress;
      `scan_report` → the report; `scan_report` again → "already
      consumed".
- [ ] The server's stderr shows the lifespan opening the DB at startup
      and closing it at shutdown.

---

## Test matrix (67 tests, all offline)

| Package | Tests | Covers |
|---|---|---|
| linux-ops-mcp | 22 | tool round-trips + structured-output validation; schema shape from `tools/list`; isError paths (bad level, unknown file/host/service, traversal in a tool arg); progress order; cancellation `finally` via caplog; resources (fixed + template + not-found + SDK path safety); prompt listing/rendering/required-arg failure; server identity; lifespan fail-fast on missing data |
| monitoring-mcp | 17 | injection proof (payload bound, 0 rows, SQL echoed); limit bound not interpolated; schema-validated limit; top_hosts both directions + whitelisted SQL; SLO breach + headroom + unknown service; list_hosts shape; deep_scan progress/result/cancellation/no-op-without-callback; handle round-trip + early-consume + unknown handle + per-connection registry fact |
| fleet-client | 28 | spec validation; registry namespacing + collision reporting; bare-name ambiguity error; namespaced calls reach the right server (shape proof); era negotiation; per-server timeout policy + per-call override + fleet stays usable; discovery = one `tools/list` per server (server-side counter); registry stability; SDK response cache TTL with injected clock; router table (10 queries) + argument extraction + no-match error; route-registry validation; `ask()` end-to-end |

Every test connects with the in-process `Client(server)` pattern from
the SDK's testing docs; `filterwarnings = ["error::mcp.MCPDeprecationWarning"]`
in each pyproject makes any deprecated SDK call a test failure.

---

## Layout

```
season-project/
├── README.md                 this file
├── linux-ops-mcp/            Python SDK server (ops box)
│   ├── Makefile              install / data / test / run-stdio / run-http / inspect
│   ├── pyproject.toml        hatchling; mcp>=2.4,<3; console script; pytest config
│   ├── scripts/make_sample_data.py   deterministic data CLI (Season 01/02-compatible)
│   ├── src/linux_ops_mcp/
│   │   ├── server.py         MCPServer: 5 tools, 2 resources + template, 1 prompt
│   │   ├── schemas.py        pydantic result models (return annotations = output_schema)
│   │   ├── sample_data.py    deterministic generator (single source of truth)
│   │   └── data.py           log parsing, registry loading, argument path validation
│   └── tests/                22 in-process tests
├── monitoring-mcp/           Python SDK server (DB box)
│   ├── Makefile · pyproject.toml
│   ├── src/monitoring_mcp/
│   │   ├── server.py         MCPServer: SQL tools, deep_scan, scan handles, lifespan DB
│   │   ├── schemas.py        result models incl. ScanHandle / ScanStatus / DeepScanReport
│   │   └── db.py             sqlite schema + deterministic seed + connect (prod swap point)
│   └── tests/                17 in-process tests
├── fleet-client/             Python multi-server client
│   ├── Makefile · pyproject.toml
│   ├── src/fleet_client/
│   │   ├── client.py         FleetClient: registry, router, timeouts, caching, era safety
│   │   └── cli.py            `fleet-client demo` (in-process + --http modes), `registry`
│   └── tests/                28 tests against synthetic in-process servers
├── k8s-status-mcp/           TypeScript server (parallel build)
└── logsearch-mcp/            Rust server (parallel build)
```

## The Season 02 bridge, in one table

| Season 02 (hand-written) | Season 03 (SDK) |
|---|---|
| `tools/list` handler + schema dict | `@mcp.tool()` on a type-hinted function |
| `tools/call` dispatch row | the function itself; `ToolError` for `isError` results |
| `inputSchema` built by hand | type hints + `Annotated[..., Field(...)]` |
| `structuredContent` assembled by hand | the return annotation (validated on the way out) |
| `resources/list` + `resources/read` | `@mcp.resource("scheme://...")` |
| template matching + path checks | `{placeholder}` URIs + the SDK's path-safety layer |
| `prompts/list` + `prompts/get` | `@mcp.prompt()` returning `UserMessage`/`AssistantMessage` |
| progress notifications by hand | `await ctx.report_progress(...)` |
| cancellation flag in the handler | `finally` (async) / `anyio.from_thread.check_cancelled()` (sync) |
| startup/shutdown hooks | `lifespan=` context manager, state via `ctx.request_context.lifespan_context` |
| pending-request table + era detection | `async with Client(...)` — era-neutral by default |
| tasks extension (session-bound) | server-minted handles: one tool mints, another consumes |
