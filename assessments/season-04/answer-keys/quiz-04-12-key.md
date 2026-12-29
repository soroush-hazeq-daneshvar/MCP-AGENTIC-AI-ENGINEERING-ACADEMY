# Answer Key — Quiz 04-12

**Chapter:** 04-12 Observability and Operations · **Total:** 100 points · **Pass:** ≥ 80
**Lesson:** `seasons/season-04/lessons/04-12-observability-and-operations.md`
**Sources:** `mcp-sdks/py/docs_handlers_logging.md` (stderr rule, print() warning, `log_level=`, 4,096-char truncation), `mcp-sdks/py/docs_run_opentelemetry.md` (span per message, attributes, GenAI semconv, `opentelemetry-api`-only dependency, SEP-414 trace-context propagation, no-op without exporter), `mcp-sdks/py/docs_run_asgi.md` (custom routes never authenticated — for the metrics-endpoint caveat).

---

## Section A — Multiple Choice (5 points each)

### Q1 — Correct: A

**Why:** For a stdio server, "the host launched your server as a subprocess and is reading MCP messages from its **stdout**. Standard error is yours." The SDK's own `MCPServer` constructor runs `logging.basicConfig()` with "a handler pointed at standard error, at the level you pass as `log_level=`" — so the right destination is already configured. `print()` is off-limits: the SDK diverts stdout that is actually *flushed* to stderr while serving, but a `print()` in a block-buffered process "usually sits unflushed in `sys.stdout`'s buffer until the interpreter drains it at exit, straight onto the protocol stream." Over HTTP, stderr is still the uniform container-log destination. **Traps:** B reads the diversion as a license — it protects the wire only for flushed output, and even diverted lines arrive unlabeled among logs; C is the deprecated capability: "the 2026-07-28 revision of the spec **deprecates that capability and does not replace it**"; D — containers ship stderr natively.
**Lesson:** `seasons/season-04/lessons/04-12-observability-and-operations.md` §4.1 JSON logs to stderr: the SDK rule.

### Q2 — Correct: D

**Why:** "Every inbound message becomes a `SERVER` span named after the method and its target. So a `tools/call` for `search_books` is the span `tools/call search_books`, and a bare `tools/list` is just `tools/list`." Every span carries `mcp.method.name` and `mcp.protocol.version`; requests carry `jsonrpc.request.id`; "a handler that raises sets the span status to error. So does a tool result with `is_error=True`." And `tools/call` spans "speak OpenTelemetry's GenAI semantic conventions" — `gen_ai.operation.name` set to `"execute_tool"` and `gen_ai.tool.name` set to the called tool. All of this "is there the moment you call `MCPServer(...)`." **Traps:** A — no decorator and no install needed for creation; B — spans are per *message*, not per connection, with method+target naming; C — every message is traced, errors just get a status.
**Lesson:** `seasons/season-04/lessons/04-12-observability-and-operations.md` §4.2 What the SDK traces for free.

### Q3 — Correct: B

**Why:** "The SDK depends only on `opentelemetry-api`, the lightweight half of OpenTelemetry. With no SDK and no exporter installed, creating a span is a no-op. So the spans your server is emitting right now cost you almost nothing, and nobody is collecting them." Install `opentelemetry-sdk` + an exporter, configure it "the usual OpenTelemetry way," and "every span the SDK has been quietly creating lights up. Your server code does not change. Not one line." **Traps:** A — no buffering, nothing is stored; C — Logfire is one convenient backend, not a prerequisite; D — no spans travel over MCP.
**Lesson:** `seasons/season-04/lessons/04-12-observability-and-operations.md` §4.3 It costs nothing until you want it.

### Q4 — Correct: C

**Why:** "When the client and the server both run the SDK, that connection is automatic. The client injects the W3C trace context into the request, and the server reads it back out, so the server span nests under the client span in the same trace. This is SEP-414, and you get it without asking." And "if the inbound message carries no trace context … the server span simply parents to whatever span is already current on the server, rather than starting a brand-new orphan trace." **Traps:** A invents an MCP `_meta` convention (the propagation is W3C `traceparent`); B describes the behavior for non-SDK clients, not the SDK-to-SDK case; D puts trace ids in bearer tokens — no such mechanism.
**Lesson:** `seasons/season-04/lessons/04-12-observability-and-operations.md` §4.4 Traces that cross the wire.

### Q5 — Correct: D

**Why:** The chapter's exporter set maps to the questions operators and security actually ask: per-method/per-tool **latency histograms** (which RPC is slow — with the SDK's span names in mind, `tools/call search_logs` vs `tools/list`), tool-call durations (which *tool* is slow, independent of protocol), an **auth-failure counter** split by reason (signature invalid vs expired vs wrong audience vs insufficient scope — the breakdown drives the runbook), **rate-limit rejections** (are governors doing their job?), and an **in-flight gauge** (saturation for the HPA from 04-10). Cardinality discipline: labels are bounded enums — method names, tool names, failure reasons — never bearer-token subjects (unbounded, and PII/credential-adjacent). **Traps:** A — kubelet's node-level metrics say nothing about methods, tools, or auth; B — a single counter hides exactly the per-method per-tool detail the spans already prove useful; C — identity in labels is the cardinality/PII anti-pattern (identity belongs in logs and the audit trail, aggregated in metrics).
**Lesson:** `seasons/season-04/lessons/04-12-observability-and-operations.md` §4.5 Prometheus metrics for MCP.

### Q6 — Correct: A

**Why:** Those are signals of *adversarial* behavior or integrity loss: auth-failure spikes match credential stuffing and token replay; rising `insufficient_scope` denials on write tools match an attacker probing the privilege ladder (or a client with broken step-up); injection-counter anomalies on one tenant match targeted prompt-injection attempts; audit-chain gaps or digest mismatches are tamper evidence. B, C, and D are operations signals — real and worth alerting, but they describe the system degrading, not the system being attacked. **Traps:** any answer that treats latency/registry/restarts as security signals conflates the two monitoring modes this chapter separates.
**Lesson:** `seasons/season-04/lessons/04-12-observability-and-operations.md` §4.6 Security-monitoring signals.

---

## Section B — Short Answer (15 points each)

### Q7 — Reference answer

**Fields on every line:** `timestamp`, `level`, `logger`/module, `request_id` (the correlation id minted at the edge — from the W3C `trace_id`/`span_id` when present so logs join traces for free), `jsonrpc_id` (joins the line to the JSON-RPC response), `method` or `tool` name, `client_identity` (the verified token's subject/client_id — from `get_access_token()`), `outcome` (status/error class), and `duration_ms`. **Correlation id travel:** the client (SDK-to-SDK) injects W3C trace context into the request; the server's middleware extracts it, sets the current span context, and stamps every log record with `trace_id`/`span_id` from it; when the tool calls the database, the id is forwarded as an application-level field (e.g., an `application_name` or a comment/binding the driver forwards) so the DB's own logs and slow-query log carry the same id; the audit record (04-08) also stores it, closing log ↔ trace ↔ audit ↔ DB joins on one value. **Structured JSON vs text:** alerting and incident queries become field filters instead of regex archaeology — "all `tools/call` with `outcome=error` and `duration_ms>5000` for tenant X in this trace" is one indexed query; text requires parsing brittle formats, and multiline entries break parsing. **What the SDK gives you:** `MCPServer(...)` already ran `logging.basicConfig()` with a handler pointed at **stderr** at the level from `log_level=` (default `INFO`), and the default formatter **truncates individual messages at 4,096 characters** — so oversized payloads cannot flood the log pipeline; a configuration you make *before* creating the server wins over the SDK's, and `log_level=None` disables its setup entirely.

**Grading guide:** 4 pts the field set (needs request id, identity, method/tool, outcome, duration); 4 pts correlation-id propagation (W3C context → span → log records → DB → audit); 4 pts structured-vs-text argument with a concrete query; 3 pts the SDK facts (stderr handler, `log_level`, truncation).
**Common traps:** identity as a metrics label smuggled into logging answers; forgetting the SDK's pre-configured handler; unbounded payload logging (truncation exists for a reason).
**Lesson:** `seasons/season-04/lessons/04-12-observability-and-operations.md` §4.1 JSON logs to stderr; §4.7 Request-scoped fields and correlation.

### Q8 — Reference answer

The loop: an **alert** fires → the on-call opens the **runbook entry** for that alert → follows the diagnosis ladder to a **remediation** → after the incident, the **postmortem** writes down what actually happened and what was missing → those findings feed back: new or sharpened monitors, new runbook steps, sometimes a code or config fix — so the next occurrence is faster or never happens. **The rule:** every alert maps to a runbook entry. An alert without a runbook is a sound the on-call cannot act on; it gets muted, and muting is a habit that eventually silences the real one — "alerts without runbooks get muted" is the road to ignoring genuine incidents. **A good entry contains:** the alert's meaning (what signal crossed what threshold), probable causes ranked, diagnosis commands (the exact queries: which log filter, which metric, which `kubectl`/SQL), remediation steps with expected effects and risks, escalation criteria, and last-updated date (stale runbooks are worse than none). **MCP example — "auth failure rate > 5% sustained 5 min"** → runbook ladder: (1) split by failure reason from the auth-failure counter: `invalid_signature` spike → check JWKS rotation at the AS (kid mismatch — fetch the current JWKS, check cache TTLs); `expired_token` spike → check clock sync across pods (NTP/monotonic drift) and token TTL policy; `wrong_audience` spike → check `resource_server_url`/AS audience configuration after a deploy; (2) if one identity dominates → probable credential stuffing or a stuck client retry loop: check 429/Retry-After behavior and the client's backoff; (3) if all replicas and all reasons — AS outage: check the AS health, fail-open/closed posture per 04-08; (4) escalate to security if the pattern is targeted (one tenant, one source, off-hours). Postmortem output: a new alert on audience-specific failures, a runbook step for JWKS cache TTL, and the AS's rotation notice added to the ops calendar.

**Grading guide:** 4 pts the loop with feedback edges; 4 pts the alert↔runbook rule with the muting failure mode; 4 pts the entry contents; 3 pts the concrete MCP ladder (reason-split diagnosis earns the most).
**Common traps:** alerting on raw counters instead of rates/patterns; runbooks without diagnosis queries; postmortems that change nothing.
**Lesson:** `seasons/season-04/lessons/04-12-observability-and-operations.md` §4.8 The runbook loop.

### Q9 — Reference answer

Operations monitoring asks "is the system healthy" (latency, error ratio, saturation — SLO-shaped); security monitoring asks "is the system being attacked, and is the evidence intact." **Signals:** auth-failure **rate** (not count — normalized by traffic) split by reason and by source/identity distribution; token-validation error breakdown over time (a shift from `expired` to `invalid_signature` means something changed — keys or attackers); injection counters (per tenant: traversal attempts refused, injected-content markers detected) — a rise on one tenant is targeting; audit anomalies — chain gaps, missing sequence numbers per replica (a replica that stops auditing), digest mismatches on re-verification; 429 patterns — sustained high rejection of *one* identity is probing; bursts across many identities is a misbehaving client fleet-wide. **Baselines:** without a week's baseline of normal auth-failure rate per hour and per tenant, a 5% "spike" is undetectable (or everything is a spike) — so the monitoring deployment starts with baseline collection, then thresholds expressed as deviations from band, not absolutes. **Audit ↔ metrics agreement:** both describe the same traffic — requests served (metrics) must equal audit records written (trail). Divergence in either direction is itself an incident signal: more requests than audit records says the audit path is failing (or being suppressed — the 04-08 compromised-replica scenario); audit records without matching served requests says the trail is being forged. A scheduled reconciliation job comparing counts per time bucket per replica is the cheapest tamper tripwire you can run.

**Grading guide:** 4 pts the signal set (needs auth-failure rate by reason/source, injection counters, audit anomalies, 429 patterns — 1 each); 4 pts baselines and deviation-based thresholds; 4 pts the agreement argument with both divergence directions; 3 pts the reconciliation mechanism.
**Common traps:** raw counts as thresholds; treating 429s as pure ops signals; no reconciliation of audit vs. metrics.
**Lesson:** `seasons/season-04/lessons/04-12-observability-and-operations.md` §4.6 Security-monitoring signals; §4.9 When the trail and the telemetry disagree.

### Q10 — Reference answer

**(a) The `sys.stdout` wire-corruption risk:** in the **stdio** deployment, stdout belongs to the protocol — the host reads newline-delimited JSON-RPC frames from it. A `logging.StreamHandler(sys.stdout)` turns every log record into **stray bytes on the protocol stream**: the host's parser reads `2026-12-29 12:00:00 INFO listing hosts matching 'x'` where a JSON-RPC frame must be, and the session desynchronizes or dies. The SDK's safety net — diverting *flushed* stdout to stderr while serving — is not a guarantee: **block-buffered** output (a `print()` or a handler whose buffer has not flushed) can sit unflushed until interpreter exit, at which point it lands raw on the stream *after* the SDK's serving-time diversion no longer applies. The fix is the rule, not the exception: **stderr, always, on both transports** — `logging.StreamHandler(sys.stderr)` (or `MCPServer(log_level=…)` letting the SDK point the root handler at stderr). Over Streamable HTTP stderr is simply where logs belong; in stdio it is the only safe channel.

**(b) The missing request-scoped fields and the corrected formatter:** the plain-text formatter emits timestamp/level/message with no correlation coordinates, so a log line cannot be joined to its trace span, its audit record, or its JSON-RPC pair — the trail and the telemetry cannot agree, and a divergence there is itself an incident (the season's binding discipline). The corrected design is **JSON to stderr** (one object per line) with request-scoped fields stamped by a `logging.Filter` (contextvars-based, the redaction filter's sibling from 04-06):

- `ts` (ISO-8601), `level`, `logger`, `event`/`msg`
- `jsonrpc_id` — the message's id (the specific JSON-RPC pair, matching the span's `jsonrpc.request.id`)
- `mcp_method` (e.g. `tools/call`), `tool_name`
- `request_id`/`trace_id`, `span_id` — the trace join keys
- `principal`/`tenant` where authorized (never raw tokens)
- `args_digest` — the payload's fingerprint (see (c)), never the payload

With these, alerting queries and incident forensics are filters over structure, not regex archaeology, and the log line, the span, and the audit entry meet on `jsonrpc_id`/`trace_id`.

**(c) The two problems with logging the raw `pattern`:** first, the **04-08 args-digest doctrine** — the audit trail records *what payload* without retaining it: the digest (a short fingerprint) is the join key that lets the log line, the audit record, and the tool result agree on "the same call" without the log becoming a data store for user input (retention, PII, and blast radius all shrink). Logging the raw argument makes the log a retention surface the audit design deliberately avoided. Second, **log injection through user-controlled content**: `pattern` arrives from the client; a value containing newlines, ANSI escapes, or crafted JSON-looking text corrupts the log stream's structure — with a JSON formatter, a raw f-string interpolation can break the record's parseability (a newline inside the message splits one record into two; crafted text can spoof fields in naive parsers). The corrected call logs the digest, never the payload:

```python
logger.info("tool call", extra={
    "tool": "list_hosts",
    "args_digest": args_digest({"pattern": pattern}),  # 04-08's digest
    "jsonrpc_id": current_jsonrpc_id(),
})
```

**Grading guide:** (a) 5 pts the stdout-owns-the-protocol mechanism (frames desynchronize) + 3 pts why the SDK's flushed-diversion is not a safety net (block buffering at interpreter exit) + 2 pts the stderr fix; (b) 4 pts the missing fields (jsonrpc_id/trace join keys, method/tool, principal) with the correlation-to-traces-and-audit argument + 4 pts the JSON-to-stderr formatter design (filter/contextvars, field list); (c) 4 pts the args-digest doctrine (retention/PII/blast radius) + 3 pts log injection (newline/structure corruption) + the corrected call.
**Common traps:** "the SDK redirects stdout, so it is fine" (block-buffered output escapes the net); JSON formatter without request-scoped fields (structure without correlation); logging `pattern` "because logs are private" (logs are a retention surface and an injection target); `%(message)s` with raw user input in a JSON formatter.
**Lesson:** `seasons/season-04/lessons/04-12-observability-and-operations.md` §4.1 JSON logs to stderr (the SDK rule, the stdout warning); §4.7 Request-scoped fields (the filter, the join keys); 04-08 §4.2 (the args digest).
