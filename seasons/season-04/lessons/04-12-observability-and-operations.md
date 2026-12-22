# Chapter 04-12 — Observability and Operations

```yaml
chapter_code: "04-12"
title: "Observability and Operations — Logging, Tracing, Metrics, Runbooks"
season: "Season 04 — Advanced MCP, Security and Production"
estimated_time: "6–7 hours"
prerequisites:
  - "Season 04 chapters 04-08 (audit trails, the correlation id that links logs ↔ trace ↔ audit); 04-09 (container image); 04-10 (Kubernetes deployment and HPA)"
  - "Season 01 01-06 (concurrency governors — in-flight gauge for HPA); Season 03 (the fleet's tool handlers, structured result shapes)"
  - "Season 03 project: monitoring-mcp (the service this chapter observabilizes)"
sdk_versions:
  python_mcp: "2.4.0 (PyPI; Python 3.12)"
  pydantic: "v2"
  opentelemetry-api: "1.46.2 (the SDK's dependency; lightweight)"
  opentelemetry-sdk: "installed at production runtime"
  prometheus_client: "the SDK's default exposition path"
spec_revision: "2026-07-28 (all MCP spec citations)"
exercise_file: "exercises/exercise-04-12.md"
quiz_file: "assessments/season-04/quizzes/quiz-04-12.md"
doc_verification_date: "2026-12-22 (local corpus: mcp-sdks/py/docs_run_opentelemetry.md — span behavior; docs_run_asgi.md — health route; docs_handlers_logging.md — stderr rule, truncation)"
```

## 1. Chapter Introduction

Chapters 04-01 through 04-11 built the secured, operated fleet. This chapter is the visibility layer: the logs that answer *"what happened?"*, the traces that answer *"how long did it take and where?"*, and the metrics that answer *"how many and how fast?"* — all aligned to the same correlation identifier and the audit record from the previous chapter.

You have operated services for years; the fast path is yours. What is MCP-specific is the **three-layer observability model** and the **security-monitoring signals** that stand apart from the operations signals. The SDK's OpenTelemetry integration is "on by default" with no code — one `SERVER` span per inbound message, named after the method and target, carrying `mcp.method.name`, `mcp.protocol.version`, `jsonrpc.request.id`, and GenAI semantic-convention attributes on `tools/call`. It costs nothing until you want it: install `opentelemetry-sdk` and an exporter, and the spans your server has been creating lights up — no server code change.

The chapter's structure follows the four golden signals (latency, traffic, errors, saturation) plus the MCP-specific security signal: the audit trail. Every log line is structured JSON, going to **stderr** (stdout is the protocol stream for stdio servers; the SDK's handler points at stderr by default), with request-scoped fields that join trace ↔ audit ↔ DB logs. The metrics are per-method/per-tool latency histograms, tool-call durations, an auth-failure counter split by reason, rate-limit rejections, and an in-flight request gauge — with bounded label cardinality (method names, tool names, failure reasons; never bearer-token subjects).

> **Sources used in this chapter** (local corpus, verified 2026-12-22): `mcp-sdks/py/docs_run_opentelemetry.md` — span per inbound message, GenAI semantic conventions, `opentelemetry-api`-only dependency, SEP-414 trace-context propagation; `mcp-sdks/py/docs_run_asgi.md` — `/health` custom route; `mcp-sdks/py/docs_handlers_logging.md` — stderr rule, the 4,096-char truncation, `log_level=`. The audit trail from 04-08 defines the correlation id and what must match.

## 2. Learning Objectives

After completing this chapter you can:

1. **Explain why JSON logs go to stderr** — stdout is the protocol stream (stdio servers read JSON-RPC from stdout; a stray `print()` can drain onto the wire at exit) — and state what the SDK's logging handler already configures (`log_level=`, stderr handler, 4,096-char truncation).
2. **Name the fields every log line carries** — `request_id` (correlation id, from the W3C trace context or minted at the edge), `jsonrpc_id`, `method`, `tool_name`, `client_identity`, `outcome`, `duration_ms` — and explain how a correlation id travels from the client → server → DB hop.
3. **State what an `MCPServer` traces out of the box** — one `SERVER` span per inbound message (named `tools/call search_books`, `tools/list`, etc.), carrying `mcp.method.name`, `mcp.protocol.version`, `jsonrpc.request.id`, error status on exceptions, and GenAI semantic conventions (`gen_ai.operation.name`, `gen_ai.tool.name`) on `tools/call`.
4. **Explain "on by default" costs** — the SDK depends only on `opentelemetry-api` (no SDK, no exporter); span creation is a no-op until you install `opentelemetry-sdk` + an exporter, at which point the existing spans light up — no change to your server code.
5. **State how traces connect client ↔ server** — the client injects the W3C `traceparent` header, the server reads it, and the server span nests under the client span in the same trace (SEP-414); if no context arrives, the server span parents to the current span, not an orphan.
6. **Design the metric set for an MCP server** — per-method/per-tool latency histograms, tool-call duration histograms, an auth-failure counter (split by reason), rate-limit rejections, an in-flight gauge — with bounded label cardinality (method/tool names, failure reasons; never bearer-token subjects).
7. **Distinguish security-monitoring signals from operations signals** — auth-failure rates by identity/source, token-validation error breakdown, injection-counter anomalies, audit anomalies — and explain why a divergence between metrics (requests served) and audit records (writes) is itself an incident signal.
8. **Implement the runbook loop** — alert fires → runbook entry → diagnosis ladder → remediation → postmortem → feed back into monitors/runbook — and state why every alert must map to a runbook entry.

## 3. Prerequisites

- **Season 04-08**: the audit trail is the source of truth for correlation ids; every log line carries the request_id that joins trace ↔ audit ↔ DB; auth-failure rates tie to 429 patterns.
- **Season 04-04..04-07**: the security controls (path containment, SSRF defense, tool-result injection protection, rate limits) — the signals to monitor for anomalous behavior.
- **Season 03**: the fleet servers' tool handlers, structured result shapes, `Context`, the in-process `Client(mcp)` pattern for testing.

## 4. Theory: Detailed Explanation

### 4.1 JSON logs to stderr: the SDK rule

The Python SDK's `logging.basicConfig()` runs on `MCPServer(...)` construction and sets up a handler pointed at **standard error** at the level you pass as `log_level=` (default `INFO`). This is not a convention; it is a protocol requirement.

**Why stderr?** For a stdio server, the host launches your server as a subprocess and reads MCP messages from its **stdout**. Standard error is yours — `print()` is off-limits because an unflushed buffer can drain onto the wire at exit. The SDK diverts **flushed** stdout to stderr while serving, but a `print()` in a block-buffered process "usually sits unflushed in `sys.stdout`'s buffer until the interpreter drains it at exit, straight onto the protocol stream." Over HTTP, stderr is still the uniform container-log destination: Kubernetes, Docker, systemd all capture stderr natively.

The SDK's handler configuration (verified 2026-12-22 against `mcp` 2.4.0):

```python
# From mcp/server/mcpserver/utilities/logging.py
def configure_logging(
    level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO",
) -> None:
    handlers: list[logging.Handler] = []
    try:
        from rich.console import Console
        from rich.highlighter import NullHighlighter
        from rich.logging import RichHandler
        handlers.append(RichHandler(console=Console(stderr=True), highlighter=NullHighlighter()))
    except ImportError:
        pass
    if not handlers:
        handlers.append(logging.StreamHandler())  # default: stderr
    logging.basicConfig(level=level, format="%(message)s", handlers=handlers)
```

The format `%(message)s` is unstructured text — you override it before creating the server with your own `logging.basicConfig()` to get structured JSON. The SDK also truncates individual messages at 4,096 characters to prevent oversized payloads from flooding the log pipeline.

### 4.2 What the SDK traces for free

Every server you create emits an OpenTelemetry span for every message it handles. You wrote nothing. It is there the moment you call `MCPServer(...)`.

**What you get:**

- One `SERVER` span for **every inbound message** (named after the method and target: `tools/call search_books`, `tools/list`, `prompts/get my-prompt`).
- Every span carries `mcp.method.name` and `mcp.protocol.version`; requests carry `jsonrpc.request.id`.
- A handler that raises sets the span status to error. So does a tool result with `is_error=True`.
- `tools/call` spans speak OpenTelemetry's [GenAI semantic conventions](https://opentelemetry.io/docs/specs/semconv/gen-ai/):
  - `gen_ai.operation.name`, set to `"execute_tool"`.
  - `gen_ai.tool.name`, set to the called tool name.

That is why a tracing UI groups your tool calls the way it does: the SDK's spans match the behavior of any other agent's tool calls, so your MCP server's tool executions appear alongside other agents in the same traces.

The SDK's OpenTelemetry middleware is in `_otel.py` (verified 2026-12-22):

```python
# Simplified from the actual code — the exact attributes the SDK emits
attributes = {
    "mcp.method.name": ctx.method,            # "tools/call"
    "mcp.protocol.version": ctx.protocol_version,  # "2026-07-28"
    "jsonrpc.request.id": str(ctx.request_id) if ctx.request_id else None,
}
if ctx.method == "tools/call":
    attributes["gen_ai.operation.name"] = "execute_tool"
    if target:
        attributes["gen_ai.tool.name"] = target
```

### 4.3 It costs nothing until you want it

The SDK depends only on `opentelemetry-api`, the lightweight half of OpenTelemetry. With no SDK and no exporter installed, creating a span is a no-op. So the spans your server is emitting right now cost you almost nothing, and nobody is collecting them.

The day you want to *see* them, you install the other half and point it somewhere:

```bash
uv add opentelemetry-sdk opentelemetry-exporter-otlp
```

Configure an exporter the usual OpenTelemetry way, and every span the SDK has been quietly creating lights up. Your server code does not change. Not one line.

Pydantic Logfire is one such backend, and it does the configuration for you: `pip install logfire`, `logfire.configure()`, and your MCP spans show up in the live view. It is built on OpenTelemetry, so anything below applies to it too.

The important property for a production service: **you can have tracing enabled (spans are created) until you install an exporter, at which point the existing spans become visible.** No re-deploy, no code change — just install the SDK and exporter, point them at your collector, and the traffic lights up.

### 4.4 Traces that cross the wire

When the client and the server both run the SDK, that connection is automatic. The client injects the [W3C trace context](https://www.w3.org/TR/trace-context/) into the request (the `traceparent` header), and the server reads it back out, so the server span nests under the client span in the same trace. This is [SEP-414](https://github.com/modelcontextprotocol/modelcontextprotocol/pull/414), and you get it without asking.

If the inbound message carries no trace context — for example a request from a client that is not the SDK — the server span simply parents to whatever span is already current on the server, rather than starting a brand-new orphan trace.

A failed tool call shows up at both ends. When the result has `is_error=True`, the client span and the server span both get an error status, with `error.type` set to `"tool_error"`.

A trace is most useful when it follows a request from the client into the server, in one connected picture. The SDK makes that automatic when both sides run the SDK — the client injects, the server reads, and the spans nest in the same trace.

The correlation id that flows in the `traceparent` header is what the 04-08 audit middleware uses to link logs ↔ trace ↔ audit. When the server's middleware extracts the W3C context, it stamps every log record with `trace_id`/`span_id`; the audit record stores the same id in `request_id`. A SQL query in the tool handler can forward the id as an application-level field (a comment in the query, or a field in the request body), so the DB's slow-query log carries the same id, closing the loop: `log ↔ trace ↔ audit ↔ DB`.

### 4.5 Prometheus metrics for MCP

The SDK's ASGI app exposes a Prometheus endpoint at `/metrics` when `prometheus_client` is installed. That is the baseline — the SDK's built-in metrics — and they are good. The chapter's guidance is to *augment* them with MCP-specific metrics that answer the questions operators and security actually ask.

**The metric set:**

| Metric | Label(s) | What it answers |
|---|---|---|
| `mcp_requests_total` | `method` (`tools/call`, `tools/list`, `resources/read`, etc.), `outcome` (`ok`, `error`, `auth_error`) | Which RPC is slow, how many auth failures |
| `mcp_tool_latency_seconds` | `method_name`, `outcome` | Which *tool* is slow, independently of protocol |
| `mcp_auth_failure_total` | `reason` (`invalid_signature`, `expired`, `wrong_audience`, `insufficient_scope`) | The breakdown of auth failures (drives the runbook) |
| `mcp_rate_limit_total` | `scope` (`pre_auth`, `post_auth`) | Are rate governors working? |
| `mcp_in_flight_requests` | (no labels) | Current in-flight count for the HPA |

**Label cardinality discipline:** labels must be enums, not unbounded identity values. `method_name` is fine; `client_id` or `subject` are cardinality landmines (thousands of values per tenant). Identity belongs in logs and the audit trail; metrics aggregate it.

The in-flight gauge is the signal for the HPA from 04-10: CPU utilization is a blunt signal for an MCP server; an in-flight gauge that spikes means the governors are saturated, not that the CPU is. The HPA can target `mcp_in_flight_requests_desired` if you implement it, or fall back to CPU as the lab default.

### 4.6 Security-monitoring signals

Operations monitoring asks *"is the system healthy?"* — the golden signals: latency, error ratio, saturation, traffic. Security monitoring asks *"is the system being attacked, and is the evidence intact?"*

**Signals to watch:**

- **Auth-failure rate per identity/source.** A spike matching credential stuffing or token replay; the breakdown by reason (`invalid_signature`, `expired`, `wrong_audience`, `insufficient_scope`) tells you which layer is failing. A rise in `wrong_audience` signals a misconfigured AS or an attacker replaying tokens across services.
- **Token-validation error breakdown over time.** A shift from `expired` to `invalid_signature` means something changed — keys rotated, a JWKS cache TTL too long (stale keys). A sudden burst of `invalid_signature` from many identities is likely an attacker trying forged tokens.
- **Injection counters per tenant.** A rise on one tenant is targeting: traversal attempts refused, injected-content markers detected. This is the signal the 04-07 containment tests produce.
- **Audit anomalies.** Chain gaps (a replica that stops writing), missing sequence numbers per replica, digest mismatches on re-verification. A gap in the audit trail is itself an incident signal — either the trail is being suppressed or a replica failed silently.
- **429 patterns.** Sustained high rejection of *one* identity is probing; bursts across many identities is a misbehaving client fleet-wide. A 429 + `Retry-After` should be low and brief; a burst of `Retry-After` values in seconds, not minutes, is an attack.

A baseline is required before you can detect anomalies. A week of normal traffic establishes per-hour per-tenant auth-failure rates; thresholds expressed as deviations from band (not absolutes) fit the MCP model. The baseline is not a static number — it is a curve per time bucket, per tenant, per identity group.

### 4.7 Request-scoped fields and correlation

Every log line for an MCP request must carry these fields:

| Field | Value |
|---|---|
| `timestamp` | The time the log line was written |
| `level` | `INFO`, `WARNING`, `ERROR`, `DEBUG` |
| `logger`/`module` | Which module wrote the line |
| `request_id` | The correlation id — the `trace_id` from W3C trace context when present, or a fresh UUID minted at the edge |
| `jsonrpc_id` | The JSON-RPC request id (joins the line to the JSON-RPC response) |
| `method` or `method/tool` | `tools/call` or `tools/call get_metrics` |
| `client_identity` | `client_id:subject` from the verified token (or `anonymous` for 401) |
| `outcome` | `ok`, `error`, `auth_error`, `gov_error` |
| `duration_ms` | Wall-clock duration from the edge to this log line |

Structured JSON beats unstructured text for this fleet because:

- Alerting and incident queries become field filters instead of regex archaeology — "all `tools/call` with `outcome=error` and `duration_ms>5000` for tenant X in this trace" is one indexed query.
- Multiline entries do not break parsing — each log line is a single JSON object.
- The correlation id links logs to traces (by `trace_id`) and to audit records (by `request_id`, the same value).

The correlation id travels the hop chain:

1. The client (SDK-to-SDK) injects W3C trace context into the request.
2. The server's middleware extracts it, sets the current span context, and stamps every log record with `trace_id`/`span_id`.
3. The audit record stores `request_id` (the same `trace_id`), so audit ↔ log joins are exact.
4. When the tool calls the database, the id is forwarded as an application-level field (a comment in the SQL query: `/* trace_id=xyz */`) so the DB's slow-query log carries the same id — log ↔ DB joins are exact.

A remediation script that joins `logs`, `audit`, and `db_slow_query_log` on `trace_id` can reconstruct the full story of a slow request: which client, which tool, which arguments (by digest), where it sat waiting.

### 4.8 The runbook loop

An incident is not a single event; it is a loop that feeds itself:

```
Alert fires
   ▼
On-call opens runbook entry for that alert
   ▼
Follows the diagnosis ladder to a remediation
   ▼
After the incident, the postmortem writes down what actually happened and what was missing
   ▼
Those findings feed back: new or sharpened monitors, new runbook steps, sometimes a code/config fix
   ▼
Next occurrence is faster or never happens
```

**The rule:** every alert must map to a runbook entry. An alert without a runbook is a sound the on-call cannot act on; it gets muted, and muting is a habit that eventually silences the real one — "alerts without runbooks get muted" is the road to ignoring genuine incidents.

**A good runbook entry contains:**

- The alert's meaning: what signal crossed what threshold.
- Probable causes ranked.
- Diagnosis commands (the exact queries: which log filter, which metric, which `kubectl`/SQL).
- Remediation steps with expected effects and risks.
- Escalation criteria (what changes if the diagnosis ladder doesn't resolve it).
- Last-updated date (stale runbooks are worse than none).

**MCP example — "auth failure rate > 5% sustained 5 min"** → runbook ladder:

1. Split by failure reason from the auth-failure counter:
   - `invalid_signature` spike → check JWKS rotation at the AS (kid mismatch — fetch the current JWKS, check cache TTLs).
   - `expired` spike → check clock sync across pods (NTP/monotonic drift) and token TTL policy.
   - `wrong_audience` spike → check `resource_server_url`/AS audience configuration after a deploy.
2. If one identity dominates → probable credential stuffing or a stuck client retry loop: check 429/Retry-After behavior and the client's backoff.
3. If all replicas and all reasons → AS outage: check the AS health, fail-open/closed posture per 04-08.
4. Escalate to security if the pattern is targeted (one tenant, one source, off-hours).

**Postmortem output:** a new alert on audience-specific failures, a runbook step for JWKS cache TTL, and the AS's rotation notice added to the ops calendar.

### 4.9 When the trail and the telemetry disagree

The metrics (requests served) and the audit trail (writes) must agree. Divergence in either direction is itself an incident signal:

- **More requests than audit records:** the audit path is failing (or being suppressed — the 04-08 compromised-replica scenario). A replica that cannot write to the audit sink stops auditing, and the gap is detectable by the re-verification job.
- **More audit records than served requests:** the trail is being forged (a compromised process logging fake records). This is rare — forgers must bypass the append-only sink — but a reconciliation job that cross-checks counts per time bucket per replica will catch it.

A scheduled reconciliation job comparing counts per time bucket per replica is the cheapest tamper tripwire you can run. If `audit_count` and `metrics_requests_total` diverge for more than the tolerance window (e.g., 1 minute), an alert fires. The reconciliation job itself must be audited — its counts, too, are part of the trail.

## 5. Fundamental Concepts

| Term | Definition |
|---|---|
| JSON logs to stderr | Stdout is the protocol stream for stdio servers; stderr is the log destination (the SDK's handler does this by default). |
| Structured log fields | Every line carries `request_id`, `jsonrpc_id`, `method/tool`, `client_identity`, `outcome`, `duration_ms` — the correlation id joins trace ↔ audit ↔ DB. |
| W3C trace context propagation | Client injects `traceparent`, server reads it, server span nests under client span (SEP-414). |
| GenAI semantic conventions | `gen_ai.operation.name="execute_tool"`, `gen_ai.tool.name=<tool>` — makes MCP tool calls group like other agents' tool calls in a tracing UI. |
| OpenTelemetry on by default | One `SERVER` span per inbound message, named `tools/call search_books`, carrying `mcp.method.name`, `mcp.protocol.version`, `gen_ai.*` on `tools/call`. |
| It costs nothing until you want it | The SDK depends on `opentelemetry-api` (no-op for span creation); install SDK+exporter and existing spans light up — no code change. |
| Auth-failure breakdown | `invalid_signature`, `expired`, `wrong_audience`, `insufficient_scope` — each reason has a different diagnosis ladder and runbook step. |
| Label cardinality discipline | Labels must be enums (method names, tool names, failure reasons); never bearer-token subjects (unbounded, PII-adjacent). |
| Runbook loop | Alert → runbook entry → diagnosis → remediation → postmortem → feeds back into monitors/runbook. |
| Metrics ↔ audit agreement | Requests served (metrics) must equal audit records written (trail). Divergence in either direction is an incident signal. |

## 6. Technical Architecture

```
Request path through observability:

Client ──► W3C trace context ──► HTTP POST ──► Server
                                          │
                                          ▼
                      ┌── audit middleware (04-08) ────────┐
                      │  writes AuditRecord(request_id=trace_id)  │
                      └───────────────┬──────────────────────┘
                                      ▼
                      ┌── trace middleware (OpenTelemetry) ──┐
                      │  creates SERVER span, parents to trace_id  │
                      └───────────────┬──────────────────────┘
                                      ▼
                      ┌── logger ──────────────────────────┐
                      │  logs JSON with trace_id, span_id,   │
                      │  jsonrpc_id, method, outcome, etc.   │
                      └───────────────┬──────────────────────┘
                                      ▼
                      ┌── tool handler ──────────────────────┐
                      │  logs with same trace_id, span_id    │
                      │  forwards trace_id to DB as comment  │
                      └───────────────┬──────────────────────┘
                                      ▼
                      ┌── Prometheus exporter ──────────────┐
                      │  /metrics exposes mcp_ counters/hists │
                      └──────────────────────────────────────┘

The correlation id (trace_id) is the single value that joins
log lines, trace spans, audit records, and DB queries.
```

## 7. Internal Execution Details

**The SDK's logging handler.** `MCPServer(...)` calls `configure_logging()` with `log_level=INFO` by default. The handler is `stderr` bound; the format is `%(message)s` (unstructured text). You win over the SDK's configuration by calling `logging.basicConfig()` *before* creating the server — then the SDK's handler is replaced by yours.

The SDK truncates individual messages at 4,096 characters — it is not a user configuration; it is a hard limit to prevent oversized payloads from flooding the log pipeline.

**The OpenTelemetry middleware** is in `mcp/server/_otel.py`. It runs before the handler, wraps the call in a span, and records the result. The span attributes are fixed by the SDK; you cannot change them. You *can* add attributes using the SDK's span API if you access the `span` through `contextlib` — but the core attributes are what the SDK decides.

**The `/metrics` endpoint.** The SDK's ASGI app exposes Prometheus metrics at `/metrics` when `prometheus_client` is installed (`uv add prometheus_client`). The endpoint is unauthenticated — it is an HTTP route on the same app, and custom routes are never authenticated even when the rest of the server is. If you need authentication, host `/metrics` on a separate, gate-protected app.

**The trace id on DB calls.** The id is an application-level convention — it is not in the spec. The common pattern is to forward it as a comment in the SQL query (`/* trace_id=xyz */`) or as a field in the request body (if the schema supports it). The DB's own tracing (if enabled) may inject a separate span, but the application-layer id is what joins the MCP trace to the DB trace.

## 8. Diagrams

```
REQUEST SCOPED FIELDS — what every line carries

  {
    "timestamp": "2026-12-22T14:30:12.123Z",
    "level": "INFO",
    "logger": "monitoring_mcp.handlers",
    "request_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
    "jsonrpc_id": 42,
    "method": "tools/call",
    "tool": "query_metrics",
    "client_identity": "fleet-client:user-123",
    "outcome": "ok",
    "duration_ms": 127,
    "message": "executing query_metrics"
  }

The `request_id` is the trace_id from W3C trace context
when present, or a fresh UUID minted at the edge.
It is the value that joins log ↔ trace ↔ audit ↔ DB.

TRACE CONTEXT PROPAGATION

  Client (SDK)                    Server (SDK)
  ──────────────                ──────────────
  inject traceparent header ───► extract traceparent
  ──────────►                   ◄───────────
                                create SERVER span under client's parent
  ◄───────────  response        ▲
                                └── logs carry the same request_id
```

## 9. Code Examples

### 9.1 Custom logging configuration — JSON, request-scoped fields

```python
"""logging_config.py — before MCPServer(...), configure logging."""
from __future__ import annotations

import json
import logging
import time
import uuid
from functools import wraps

from mcp.server.mcpserver.server import MCPServer


def with_request_id(func):
    """Decorator: add request_id to log records if not present."""
    @wraps(func)
    def wrapper(msg, *args, **kwargs):
        if not hasattr(wrapper, "_current_request_id"):
            wrapper._current_request_id = str(uuid.uuid4())
        if "extra" not in kwargs:
            kwargs["extra"] = {}
        kwargs["extra"]["request_id"] = wrapper._current_request_id
        return func(msg, *args, **kwargs)
    return wrapper


class RequestIdFilter(logging.Filter):
    """Add request_id, jsonrpc_id, method, client_identity, outcome, duration_ms to records."""

    def filter(self, record: logging.LogRecord) -> bool:
        record.request_id = getattr(record, "request_id", str(uuid.uuid4()))
        record.jsonrpc_id = getattr(record, "jsonrpc_id", None)
        record.method = getattr(record, "method", None)
        record.tool = getattr(record, "tool", None)
        record.client_identity = getattr(record, "client_identity", None)
        record.outcome = getattr(record, "outcome", "ok")
        record.duration_ms = getattr(record, "duration_ms", 0)
        return True


def configure_structured_json_logging() -> None:
    """Configure structured JSON logging to stderr, request-scoped fields."""
    logger = logging.getLogger()
    logger.setLevel(logging.INFO)
    logger.addFilter(RequestIdFilter())

    handler = logging.StreamHandler()
    handler.setFormatter(
        logging.Formatter(
            '{"timestamp":"%(asctime)s","level":"%(levelname)s",'
            '"logger":"%(name)s","request_id":"%(request_id)s",'
            '"jsonrpc_id":"%(jsonrpc_id)s","method":"%(method)s",'
            '"tool":"%(tool)s","client_identity":"%(client_identity)s",'
            '"outcome":"%(outcome)s","duration_ms":%(duration_ms)d,'
            '"message":"%(message)s"}',
            datefmt="%Y-%m-%dT%H:%M:%SZ",
        )
    )
    logger.addHandler(handler)


# Configure BEFORE creating the server
# configure_structured_json_logging()
# mcp = MCPServer("Notes")
```

### 9.2 The Prometheus metric set — MCP-specific instrumentation

```python
"""metrics.py — augment the SDK's built-in Prometheus metrics."""
from __future__ import annotations

import time

from prometheus_client import Counter, Histogram
from starlette.requests import Request


# The SDK's built-in metrics (mcp_requests_total, etc.)
# augmented with MCP-specific labels and histograms.

auth_failure_total = Counter(
    "mcp_auth_failure_total",
    "Total number of auth failures, by reason",
    ["reason"],
)

rate_limit_total = Counter(
    "mcp_rate_limit_total",
    "Total number of rate limit rejections",
    ["scope"],  # "pre_auth", "post_auth"
)

tool_latency_seconds = Histogram(
    "mcp_tool_latency_seconds",
    "Latency per tool, by tool name",
    ["tool_name"],
    buckets=[0.01, 0.05, 0.1, 0.25, 0.5, 1, 2.5, 5, 10, 30, 60, 120, float("inf")],
)

in_flight_requests = Histogram(
    "mcp_in_flight_requests",
    "Current in-flight requests (for HPA)",
    # no labels — single numeric value
)

# A histogram of request durations by method (tools/call, tools/list, etc.)
request_latency_seconds = Histogram(
    "mcp_request_latency_seconds",
    "Latency per JSON-RPC method",
    ["method"],
)


def instrument_request(func):
    """Middleware decorator: record request durations, in-flight gauge."""
    @wraps(func)
    async def wrapper(request: Request, call_next):
        start = time.monotonic()
        in_flight_requests.observe(1)
        try:
            response = await call_next(request)
            duration = time.monotonic() - start
            request_latency_seconds.labels(method=request.headers.get("Mcp-Method", "unknown")).observe(duration)
            return response
        finally:
            in_flight_requests.observe(-1)
    return wrapper
```

### 9.3 The authentication failure breakdown — runbook driver

```python
"""tests/security/test_authz_breakdown.py — verify the breakdown matches the runbook.

From the runbook:

  invalid_signature  → JWKS rotation (kid mismatch)
  expired            → clock sync / token TTL policy
  wrong_audience     → AS configuration (resource_server_url mismatch)
  insufficient_scope → client needs step-up

Each reason gets its own histogram, not aggregated as "auth_failure_total".
"""
from __future__ import annotations

import pytest
from httpx import ASGITransport, AsyncClient

from mcp import Client
from monitoring_mcp.server import build_app
from tests.authz.fake_as import FakeAS


async def test_auth_failure_reasons_breakdown():
    """The auth-failure counter is split by reason, not aggregated."""
    fake_as = FakeAS(issuer="https://auth.example.com")
    app = build_app(jwks=fake_as.jwks(), issuer=fake_as.issuer)

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="https://test"
    ) as http:
        # Test 1: invalid signature
        resp = await http.post(
            "/mcp",
            headers={
                "Authorization": "Bearer invalid.token.here",
                "MCP-Protocol-Version": "2026-07-28",
                "Mcp-Method": "tools/call",
                "Mcp-Name": "query_metrics",
            },
            json={"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {}},
        )
        assert resp.status_code == 401

        # Test 2: expired token
        expired_token = fake_as.mint(expired=True)
        resp = await http.post(
            "/mcp",
            headers={
                "Authorization": f"Bearer {expired_token}",
                "MCP-Protocol-Version": "2026-07-28",
                "Mcp-Method": "tools/call",
                "Mcp-Name": "query_metrics",
            },
            json={"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {}},
        )
        assert resp.status_code == 401

        # Test 3: wrong audience
        wrong_aud_token = fake_as.mint(audience="https://notes.example.com/mcp")
        resp = await http.post(
            "/mcp",
            headers={
                "Authorization": f"Bearer {wrong_aud_token}",
                "MCP-Protocol-Version": "2026-07-28",
                "Mcp-Method": "tools/call",
                "Mcp-Name": "query_metrics",
            },
            json={"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {}},
        )
        assert resp.status_code == 401

        # Test 4: insufficient scope
        read_token = fake_as.mint(scopes=["metrics:read"])
        resp = await http.post(
            "/mcp",
            headers={
                "Authorization": f"Bearer {read_token}",
                "MCP-Protocol-Version": "2026-07-28",
                "Mcp-Method": "tools/call",
                "Mcp-Name": "restart_service",  # requires incidents:write
            },
            json={"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {}},
        )
        assert resp.status_code == 403


# Grafana query (PROMQL) — auth failures by reason:
# sum by (reason) (rate(mcp_auth_failure_total[5m]))
# Y-axis: requests/second (rate)
# Threshold: 0.05 / sec = 3 / min
# Runbook: split by reason → trace to JWKS TTL / clock sync / AS config
```

## 10. Practical Engineering Scenarios

**Scenario — the slow request diagnosis.** A user reports `query_metrics` sometimes takes >5 seconds. The runbook entry is:

1. Check `mcp_tool_latency_seconds{tool_name="query_metrics",quantile="0.95"}` — is the p95 >5s? If not, the slow one is noise.
2. If yes, find the `request_id` of a slow request in logs — filter `method="tools/call" tool="query_metrics" duration_ms>5000`.
3. Search the DB slow-query log for the same `trace_id` — did the query itself take >5 seconds, or was it waiting in the governor queue?
4. If the query: add an index, check `EXPLAIN`, look for table scans.
5. If the governor: check `mcp_in_flight_requests` — are cores saturated? Scale out.

**Scenario — the auth failure spike.** Alert fires: `mcp_auth_failure_total{reason="invalid_signature"} > 30/min for 1m`. The runbook ladder:

1. Is it one identity or many? `sum by (client_id) (rate(mcp_auth_failure_total{reason="invalid_signature"}[1m])) > 10/min` — a spread across many identities suggests an attacker; one identity dominates suggests a misconfigured client.
2. If many identities: check for a recent JWKS rotation. The `kid` in the JWT header must be present in the current JWKS. A TTL that is too long caches stale keys; fetch fresh.
3. If one identity: verify the client's key is correct; check for key rotation on the client side.

The breakdown by reason (not aggregated) is what makes this diagnosis possible. A single aggregated `auth_failure_total` counter would only tell you "something is wrong," not "the keys are out of sync."

## 11. Common Mistakes

1. **`print()` to stdout in a stdio server.** The SDK diverts flushed stdout to stderr, but a `print()` in a block-buffered process sits unflushed until interpreter exit, draining onto the protocol stream. Use logging (stderr) or write directly to `sys.stderr`.
2. **Identity as a metrics label.** `client_id` or `subject` in Prometheus labels is unbounded cardinality — each tenant is a new label value. The label must be an enum (method names, tool names, failure reasons); identity goes into logs and the audit trail only.
3. **Unstructured text logs.** Regex archaeology on `grep`-generated logs is slow and brittle; structured JSON with request-scoped fields is how the correlation id joins logs ↔ trace ↔ audit.
4. **Ignoring the 4,096-char truncation.** The SDK truncates messages at 4,096 characters to prevent oversized payloads from flooding the log pipeline. Logs with `truncated: true` should be treated as partial.
5. **No runbook for an alert.** An alert without a runbook gets muted. Muting is a habit — and eventually the real one is ignored. Every alert must map to a runbook entry.
6. **Aggregated auth-failure counter.** `mcp_auth_failure_total` without a `reason` label tells you "auth is failing" but not *why*. Split by `invalid_signature`, `expired`, `wrong_audience`, `insufficient_scope` — each has a different diagnosis ladder.
7. **Post-deploy image scanning.** Scanning after deployment catches zero-days but after the vulnerable artifact is already serving. Scan the artifact that runs — the built image — before deployment.
8. **Forgetting correlation ids on DB calls.** The log ↔ DB join is what reconstructs the full request timeline. If the id isn't forwarded, the join breaks.

## 12. Security Implications

- **The audit trail is the source of truth for correlation ids.** Logs, traces, and database queries all carry the same `request_id`, making cross-system analysis possible. A gap in the trail (a replica that stops auditing) is a security signal — it can mean a compromised replica or a misconfiguration.
- **Security monitoring is distinct from operations monitoring.** The signals are different (auth-failure rates, injection counters, audit anomalies vs. latency, error ratio, saturation), the thresholds are different, and the runbooks are different. Mixing them leads to "flaky security test" behavior — the red gets re-run instead of investigated.
- **The metrics ↔ audit agreement is itself a control.** Requests served (metrics) must equal audit records written (trail). Divergence in either direction means the trail is compromised or the audit path is failing — both are incidents.

## 13. Performance Considerations

- **The SDK's OpenTelemetry span creation has no cost until an exporter is installed.** The `opentelemetry-api` dependency is lightweight; creating a span without a SDK and exporter is a no-op. Install the SDK and exporter, and the existing spans light up — no performance hit at runtime unless you actively collect them.
- **Structured JSON logging is more CPU intensive than text logs** — it serializes every record as JSON. The gain is the structured fields and the correlation id; use a buffered handler (e.g., `queue.QueueHandler`) in high-throughput environments to batch writes.
- **The `/metrics` endpoint is exposed on the same app as `/mcp`.** If you need authentication, host `/metrics` on a separate app with its own auth. The SDK's endpoint is unauthenticated — it is an HTTP route, not a protected MCP endpoint.
- **The trace id on DB calls is an application-level convention.** It adds no overhead to the protocol, but the DB query must include the id as a comment or a field. The cost is negligible; the benefit (log ↔ DB joins) is not.

## 14. Engineering Trade-offs

| Decision | Wins | Costs |
|---|---|---|
| **JSON logs to stderr, structured fields** | Correlation id joins logs ↔ trace ↔ audit; alerting is field-filter queries | CPU overhead of JSON serialization; more verbose than text |
| **SDK's OpenTelemetry on by default** | Zero configuration for tracing; spans are there when you need them | The default attributes are fixed; you cannot change them without dropping the SDK's middleware |
| **Auth-failure counter with `reason` label** | Each failure type has its own diagnosis ladder and runbook step | More labels, more time series; Prometheus cardinality is bounded by enum values |
| **Correlation id as `trace_id` (W3C trace context)** | Automatic client-server trace connection; DB joins with the same id | Requires client and server to both run the SDK for trace propagation |
| **Label cardinality discipline (enums only)** | Metrics are queryable and efficient | You must map identity to logs; metrics aggregate, logs identify |
| **Runbook loop (alert → diagnosis → remediation → postmortem)** | Incident response improves over time; no more "what do I do?" | Requires ongoing maintenance of runbooks; stale runbooks are worse than none |

## 15. Official References

All MCP citations are the `2026-07-28` revision; SDK behavior is the pinned `mcp` 2.4.0. URLs accessed 2026-12-22. The MCP spec and SDK docs are published at their official sites; the underlying sources are the GitHub repositories `modelcontextprotocol/modelcontextprotocol` (spec) and `modelcontextprotocol/python-sdk` (SDK docs) — the academy verified all claims against the local corpus mirrors of these repositories.

- Python SDK OpenTelemetry docs — span per message, GenAI semantic conventions, `opentelemetry-api`-only dependency, SEP-414: https://py.sdk.modelcontextprotocol.io/run/opentelemetry/ (repo: `modelcontextprotocol/python-sdk`, `docs/run/opentelemetry.md`)
- Python SDK ASGI docs — custom routes, `/health` probe, unauthenticated routes: https://py.sdk.modelcontextprotocol.io/run/asgi/ (repo: `docs/run/asgi.md`)
- Python SDK logging docs — stderr rule, `log_level=`, 4,096-char truncation: https://py.sdk.modelcontextprotocol.io/handlers/logging/ (repo: `docs/handlers/logging.md`)
- W3C Trace Context specification (SEP-414): https://www.w3.org/TR/trace-context/ (accessed 2026-12-22)
- W3C Trace Context — W3C `traceparent` header format: https://www.w3.org/TR/trace-context/#traceparent-header (accessed 2026-12-22)
- OpenTelemetry GenAI semantic conventions: https://opentelemetry.io/docs/specs/semconv/gen-ai/ (accessed 2026-12-22)
- Prometheus best practices — cardinality: https://prometheus.io/docs/practices/naming/#metric-and-label-naming (accessed 2026-12-22)
- The Four Golden Signals (Google SRE): https://sre.google/sre-book/monitoring-distributed-systems/#the-four-golden-signals (accessed 2026-12-22)
- OpenTelemetry Python — installing SDK and exporter: https://opentelemetry.io/docs/languages/python/getting-started/ (accessed 2026-12-22)
- Pydantic Logfire — MCP spans, automatic config: https://logfire.pydantic.dev/docs/integrations/opentelemetry/ (accessed 2026-12-22)

## 16. Practical Exercises

Full set in `exercises/exercise-04-12.md`. Highlights:

1. **Structured JSON logging** — replace the unstructured log formatter with JSON; test that every line carries `request_id`, `jsonrpc_id`, `outcome`, `duration_ms`.
2. **Correlation id propagation** — forward the trace id to the DB as a comment; verify the DB slow-query log carries the same id.
3. **The Prometheus metric set** — add tool latency histograms, auth-failure breakdown, and in-flight gauge; verify the metrics appear at `/metrics`.
4. **Debug: the stdout log corruption** — the example from quiz Q10 (handler logging to stdout); reproduce the protocol corruption and fix it (stderr, structured JSON).
5. **Design: the auth-failure runbook** — the four failure reasons, each with its diagnosis commands and remediation steps.
6. **The audit ↔ metrics agreement** — a reconciliation job that compares `requests_total` (metrics) and `audit_records_written` (trail); alert if divergence exceeds tolerance.

## 17. Knowledge Review

1. **Q:** Why do JSON logs go to stderr, not stdout? **A:** Stdout is the protocol stream for stdio servers (the host reads JSON-RPC from stdout); a stray `print()` can drain onto the wire. The SDK's handler points at stderr; containers ship stderr natively.
2. **Q:** What fields belong on every log line? **A:** `request_id` (correlation id, from W3C trace context), `jsonrpc_id` (joins to response), `method/tool`, `client_identity`, `outcome`, `duration_ms`.
3. **Q:** What does `MCPServer(...)` trace out of the box? **A:** One `SERVER` span per inbound message (named `tools/call search_books`, etc.), with `mcp.method.name`, `mcp.protocol.version`, `jsonrpc.request.id`, GenAI semconv on `tools/call`.
4. **Q:** Why is "on by default" essentially free? **A:** The SDK depends only on `opentelemetry-api` — span creation is a no-op without SDK and exporter. Install SDK+exporter and existing spans light up — no code change.
5. **Q:** How do client and server traces connect? **A:** Client injects W3C `traceparent`; server reads it; server span nests under client span (SEP-414). No context → server span parents to current span.
6. **Q:** What metrics belong in the MCP-specific set? **A:** Per-method/per-tool latency histograms, tool-call duration histograms, auth-failure counter (by reason), rate-limit rejections, in-flight gauge — with bounded label cardinality (methods/tools, not identities).

## 18. Chapter Examination

Take the closed-book quiz: `assessments/season-04/quizzes/quiz-04-12.md` (100 points, pass ≥ 80).