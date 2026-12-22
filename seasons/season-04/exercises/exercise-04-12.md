# Season 04 — Exercise 04-12: Observability and Operations

**Lesson:** `seasons/season-04/lessons/04-12-observability-and-operations.md`
**Lab:** `labs/season-04/lab-04-12-observability.ipynb`
**Est. total time:** 4–6 hours
**Stack:** Python 3.12, `mcp[cli]` 2.4.0, `opentelemetry-sdk` +
`opentelemetry-exporter-otlp` (or the console/file exporter — offline
exercises use the in-memory one), `prometheus_client`, pytest. All
offline. No paid APIs, no live backend required.

---

## Exercise 1: The Q10 configuration, fixed three ways (60 min)

Take the quiz's logging configuration (stdout handler, text formatter,
raw-argument logging) and fix all three defects as a tested module:

1. **The channel**: `StreamHandler(sys.stderr)` — plus the stdio-mode
   proof: a two-process test where the child's stdout carries ONLY
   protocol frames (write a JSON-RPC frame to stdout, a log line to
   stderr; the parent reads stdout and asserts every line parses as
   JSON — the wire stays clean).
2. **The format**: the `RequestScopeFilter` from §9.1 (contextvars +
   JSON) — set a scope, log through it, assert the output line parses
   as JSON with `request_id`/`method`/`subject` present, and that a
   record with a 10,000-char message truncates at 4,096.
3. **The payload**: replace the raw-argument log with the digest
   doctrine — `logger.info("listing hosts", args_digest=digest(args))`;
   assert the raw pattern string appears nowhere in the log output.

**Acceptance:** a pytest per fix; the two-process wire test (clean
stdout under logging load) as the capstone.

---

## Exercise 2: The free spans, seen (45–60 min)

Make the SDK's default tracing *visible* with the in-memory exporter
(no network, no backend):

1. Install `opentelemetry-sdk` and wire an in-memory
   `SpanProcessor`/exporter; start a loopback MCP server (stdio child
   or in-process `Client(mcp)` — note which one you used and why).
2. Drive a sequence: `tools/list`, a successful `tools/call`, a
   `tools/call` that returns `is_error=True`, one that raises.
3. Inspect the span export: assert the span names (`tools/list`,
   `tools/call <name>`), the attributes (`mcp.method.name`,
   `jsonrpc.request.id`, `gen_ai.tool.name`), and the error-status
   behavior (the `is_error` call and the raising call both have error
   status; the successful call does not).
4. The no-op proof: uninstall nothing — construct a fresh server
   WITHOUT the SDK processor registered and time 100 tool calls; with
   the in-memory exporter vs without, the timings are within noise
   (the "costs nothing until you want it" claim, measured).

**Acceptance:** the four span assertions; the timing comparison with
its honest conclusion stated in one sentence.

---

## Exercise 3: The correlation id, end to end (60–90 min)

Build the §4.7 chain as a three-hop test:

```
client (generates correlation_id) → server (stamps logs/spans/audit)
  → "database" (a stub recording the session's correlation id)
```

1. The client injects the id (a `_meta` key or the trace context —
   your choice, documented).
2. The server: middleware sets the request scope (Exercise 1's
   filter), the audit record (04-08's shape) carries it, and the tool
   handler passes it into the DB stub (a query comment or session
   attribute).
3. Assert the join: given only the correlation id, retrieve (a) the
   log line, (b) the span (if tracing was on), (c) the audit record,
   (d) the DB stub's record — all four resolve to the same request.

**Acceptance:** the four-way retrieval test passing; one sentence on
why the correlation id is deliberately transport-independent (it
survives where traces don't — third-party clients, the audit store).

---

## Exercise 4: Debug — the unmapped alert (45 min)

```python
ALERTS = [
    ("mcp_tool_duration_p99 > 5s", "page_oncall"),      # alert A
    ("auth_failure_rate > 5% for 5m", "page_oncall"),   # alert B
    ("trailing_span_gaps > 0", None),                   # alert C
]
RUNBOOKS = {
    "auth_failure_rate > 5% for 5m": "R-07: AS health → JWKS errors → sample 401s",
}
```

**Task:** (a) Identify the two defects (alert A has no runbook entry —
it pages on a performance signal with no diagnosis path; alert C has
no handler at all — a security signal that alerts *nobody*). (b) For
each, the failure story: what happens the third time alert A fires at
3 a.m. (dismissed by hand — the team has learned the page is noise),
and what alert C's silence costs (span gaps — a replica not writing —
invisible). (c) Fix both: write the runbook entry for A (the duration
ladder: which tool? which replica? slow query or hung call?), give C
a handler and an entry (R-14 from §9.3). (d) State the rule.

**Acceptance:** both failure stories; both fixes; the rule in one
sentence (§4.8's).

---

## Exercise 5: Design — the fleet's monitoring stack (60 min)

Write `monitoring-stack.md` — one page:

| Field | Your decision |
|---|---|
| The metric set | (the five metrics; your label additions, justified) |
| The security signals | (the five signal families; each with its baseline plan) |
| Baselining | (how normal is measured; revisit cadence) |
| Alert → runbook registry | (each alert with its entry id; the two ladders sketched) |
| The reconciliation job | (cadence, the comparison, the threshold, the escalation) |
| The trace story | (exporter choice; cross-wire expectations; the error.type taxonomy in the UI) |
| The log pipeline | (JSON to stderr → shipper → store; the redaction filter in the path) |
| Dashboard mockup (text) | (the one fleet dashboard: the 6 panels you would actually look at) |

**Acceptance:** every row concrete (names, cadences, thresholds-as-
rates); the reconciliation row citing §4.9's two divergence cases.

---

## Exercise 6 (stretch): The divergence, planted and caught (45 min)

Execute §9.3's reconciliation as a test:

1. Fixture: a metrics stub serving
   `mcp_requests_total{outcome="ok"} = 1400` for the window; an audit
   stub serving 1,100 records (the gap: 300).
2. Run `reconcile(window_seconds=300)` with `ALERT_THRESHOLD=50` —
   assert the alert fired with the gap in its detail.
3. Flip the stubs (trail 1400, metric 1,100) — the reverse divergence
   also alerts (the alert must be symmetric: `abs(gap)`).
4. Make them equal — no alert. Then write the one-sentence runbook
   entry this alert maps to (R-14's first line).

**Acceptance:** three reconciliation runs (gap, reverse, equal) with
the alert behavior asserted; the runbook entry written.
