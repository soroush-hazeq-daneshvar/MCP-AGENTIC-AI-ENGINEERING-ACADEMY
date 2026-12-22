# Chapter 04-12 — Observability and Operations

```yaml
chapter_code: "04-12"
title: "Observability and Operations"
season: "Season 04 — Advanced MCP, Security and Production"
estimated_time: "5 hours"
prerequisites:
  - "Season 04 chapters 04-01..04-11 (everything this chapter observes: the auth edge, the controls, the audit trail, the pipeline)"
  - "Season 01 lesson 01-04 (the stderr rule's origin); Season 04 lesson 04-08 (the audit trail this chapter's telemetry must agree with)"
  - "Your Prometheus/Grafana experience — leveraged hard"
sdk_versions:
  python_mcp: "2.4.0 (PyPI; Python 3.12; OpenTelemetry via opentelemetry-api)"
spec_revision: "2026-07-28 (trace context per SEP-414; the reserved _meta keys)"
exercise_file: "exercises/exercise-04-12.md"
quiz_file: "assessments/season-04/quizzes/quiz-04-12.md"
doc_verification_date: "2026-12-22 (local corpus: py-run-otel.md — the SDK's OTel docs, verified verbatim; the security best-practices tutorial's monitoring guidance)"
```

## 1. Chapter Introduction

The season built a secure service, packaged it, and pipelined it. This chapter makes it *operable*: observable when it is healthy, diagnosable when it is not, and — the part unique to this fleet — *self-checking* when its own security controls drift. Observability for an MCP service is your domain (logs, metrics, traces, alerts, runbooks — the three-signal discipline you have run for years) applied to a specific shape: a protocol whose requests have identities and scopes, whose failures have three layers (transport, protocol, tool), and whose audit trail (04-08) is a *second* record of the same events that the telemetry must agree with.

The Python SDK gives more for free than any component you have operated: every inbound message is already a span, every tool call already speaks the GenAI semantic conventions, and traces already cross the client→server wire — on by default, at almost no cost, waiting only for an exporter. The chapter's job is to finish the picture: the logs (JSON, stderr, request-scoped), the metrics (the four counters + the latency histogram that answer an MCP fleet's real questions), the security-monitoring layer (the signals that are findings, not noise), and the runbook loop that turns alerts into diagnoses and postmortems into monitors. It closes with the discipline that binds the season: **the trail and the telemetry must agree — a divergence is itself an incident.**

## 2. Learning Objectives

After completing this chapter you can:

1. State and enforce the SDK's logging rule (stdlib logging, stderr, `MCPServer(log_level=)`, the 4,096-character truncation) — and why stdout is the protocol's, not yours.
2. Describe what the SDK traces for free: `SERVER` spans named `method target`, the `mcp.*`/`jsonrpc.*` attributes, the GenAI conventions on `tools/call`, error status on exceptions and `is_error`.
3. Explain the two-half OpenTelemetry design: `opentelemetry-api` no-op spans by default, the SDK + exporter as the switch — "it costs nothing until you want it."
4. Describe cross-wire tracing per SEP-414: W3C trace context injected by the client and read by the server; orphan fallback; error propagation at both ends.
5. Design the Prometheus metric set for an MCP server (requests by method/outcome, tool-call duration histogram, auth outcomes, 429s) and its security deltas.
6. Define the security-monitoring signals: auth failure rates, token-validation error breakdown, injection counters, audit anomalies, 429 patterns — and the baselines that make them anomalous.
7. Build request-scoped structured logging with a correlation id crossing client → server → database, joining logs ↔ traces ↔ the 04-08 audit trail.
8. Run the runbook loop: every alert maps to a runbook entry; diagnosis ladders; postmortems feed back into monitors.
9. Detect trail/telemetry divergence as an incident signal (requests served with no audit records — a compromised or broken replica's fingerprint).

## 3. Prerequisites

- Chapters 04-01..04-11 (the observed system); 04-08 especially (the trail).
- Prometheus/Grafana operational experience (assumed, leveraged).

## 4. Theory: Detailed Explanation

### 4.1 JSON logs to stderr: the SDK rule

The Python SDK's logging model (04-04 carried it; here it is the operational baseline): **log from a tool the way you log from any Python function — the standard library.** `logging.getLogger(__name__)` at module top, `logger.info(...)` inside handlers; `MCPServer("Name", log_level="INFO")` configures the root handler (pointed at **stderr**, at the level you pass; `log_level=None` skips SDK setup and your configuration wins; messages truncate at 4,096 characters per record).

The stderr rule is a wire rule before it is a taste rule: in a stdio deployment, **stdout belongs to the protocol** — the host is reading newline-delimited JSON-RPC frames from it. The SDK diverts *flushed* stdout to stderr while serving (a safety net), but block-buffered `print()` output can sit unflushed until interpreter exit and land raw on the protocol stream (04-04's warning). The operational discipline is simpler than the exception: stderr, always, both transports — over Streamable HTTP it is simply where logs belong, and in stdio it is the only safe channel. The quiz's Q10 plants the inverse (`StreamHandler(sys.stdout)`): in stdio mode that handler is a wire-corruption primitive.

**JSON over text** (§4.7's preview): the formatter emits structured records — one JSON object per line — so alerting queries and incident forensics are filters, not regex archaeology. Your log shipper, your Grafana Loki, and your incident timeline all consume structure; the season project's standard is JSON-to-stderr with request-scoped fields.

### 4.2 What the SDK traces for free

From the SDK's OpenTelemetry documentation, verbatim in substance: **"Your server is already traced. You don't have to add anything."** Every server emits an OTel span for every message it handles, from the moment `MCPServer(...)` is constructed — no import, no code. The shape:

- Every inbound message becomes a **`SERVER` span named after the method and its target**: `tools/call search_books` for a tool call; bare `tools/list` for a listing.
- Every span carries `mcp.method.name` and `mcp.protocol.version`; requests additionally carry `jsonrpc.request.id` (notifications have none — the span set and the JSON-RPC id semantics from Season 02, aligned).
- **A handler that raises sets the span status to error; so does a tool result with `is_error=True`** — the two error channels of 02-05/03-02, visible in the trace UI as the same signal they are on the wire.
- `tools/call` spans speak the **GenAI semantic conventions**: `gen_ai.operation.name="execute_tool"` and `gen_ai.tool.name` — the reason a tracing UI groups your tool calls the way it groups any agent's. `prompts/get` carries `gen_ai.prompt.name`; the list methods carry no `gen_ai.*` keys (nothing to name).

Tracing is a middleware — the first on the server's list — and can be removed if a no-span server is genuinely required (the docs show the removal; treat it as an audit finding, not a tuning knob).

### 4.3 It costs nothing until you want it

The design that makes "on by default" comfortable: **the SDK depends only on `opentelemetry-api`, the lightweight half of OpenTelemetry. With no SDK and no exporter installed, creating a span is a no-op** — the spans your server is emitting right now cost almost nothing, and nobody is collecting them. The day you want to see them:

```console
uv add opentelemetry-sdk opentelemetry-exporter-otlp
```

Configure an exporter the usual OTel way, and every span the SDK has been quietly creating lights up — **the server code does not change; not one line**. Pydantic Logfire is one such backend (it does the configuration for you: install, `logfire.configure()`, and the MCP spans appear in the live view — it is built on OpenTelemetry, so everything in this chapter applies to it).

The operational meaning: observability is a *deployment* decision, not a code decision. Every environment from a laptop to the cluster runs the same server; the collector presence is what varies. (It also means the no-op default is the *performance* story — span creation without a backend is nearly free, which is why "turn it off for performance" is almost never justified.)

### 4.4 Traces that cross the wire

A trace is most useful when it follows a request from client to server in one connected picture. When **both ends run the Python SDK, the connection is automatic**: the client injects the **W3C trace context** (`traceparent`/`tracestate` — the reserved `_meta`/header keys Season 02's basic index flagged) into the request, and the server reads it back out, so **the server span nests under the client span in the same trace**. This is SEP-414, and you get it without asking.

The fallback: an inbound message with no trace context (a client that is not the SDK) parents the server span to whatever span is current on the server, rather than starting an orphan trace — third-party clients degrade to server-side visibility, not to broken traces.

**Failure visibility at both ends**: when a tool result has `is_error=True`, the client span *and* the server span get an error status with `error.type="tool_error"` — the tool-vs-protocol error distinction (02-05's doctrine) rendered as trace attributes. A fleet's failure triage starts in the trace view: red spans named by method and tool, one click from the request id that joins everything else.

### 4.5 Prometheus metrics for MCP

Logs tell you what happened; traces tell you where; **metrics tell you how much and how fast** — the fleet-level questions your dashboards already answer, now with MCP's labels. The chapter's standard set:

| Metric | Type | Labels | Answers |
|---|---|---|---|
| `mcp_requests_total` | counter | `method`, `outcome` (ok, tool_error, protocol_error, auth_error, quota_refused) | Volume and failure mix per method — the three error layers as label values (02-05's taxonomy, quantified) |
| `mcp_tool_calls_total` | counter | `tool`, `outcome` | Which tools fail, how often — per-tool health |
| `mcp_tool_duration_seconds` | histogram | `tool` | p50/p95/p99 per tool — the slow ones, by name |
| `mcp_auth_outcomes_total` | counter | `outcome` (valid, expired, bad_iss, bad_aud, bad_sig, no_scope) | The token-validation checklist's 04-03 rows, each a label |
| `mcp_requests_refused_total` | counter | `reason` (rate_limit, concurrency_cap, timeout) | The 04-08 governors, quantified |

Notes that make the set work: outcome labels carry the *layer* (an auth_error is not a tool_error — mixing them destroys the diagnosis); histograms over summaries (aggregatable percentiles across replicas — your existing Grafana discipline); the auth counter's `no_scope` split matches the 403-with-scope-challenge path (a client in a step-up loop is visible as a no_scope rate, not a mystery).

### 4.6 Security-monitoring signals

The same infrastructure, different questions: operations asks *is the service healthy*; security asks *is the service under attack, and are the controls holding*. The chapter's signal set:

- **Auth failure rate** (and its breakdown): a rate spike is credential stuffing (04-08's pre-auth layer doing its job — visible, bounded); a *breakdown shift* (bad_sig rising while expired falls) is a different attack or a broken JWKS rotation — the 04-03 checklist rows as a stacked graph.
- **Token-validation error mix drift**: the baseline mix of expired/bad_iss/bad_aud is steady-state noise; any component spiking is a signal (a new client with a wrong issuer config; an AS key rotation gone wrong — unknown-`kid` storms; a replay attempt hitting `jti`).
- **Injection counters** (04-05/04-11's battery, live): the write-gate refusal count, the provenance-policy rejections, the catalog-fingerprint alerts. Nonzero is *expected* under attack; **rising against a flat baseline is the finding** — which is why the baseline matters.
- **Audit anomalies** (04-08 operationalized): replica audit-stream gaps (a replica that stops writing — the compromised-replica fingerprint), hash-chain verification failures, sequence-number gaps. These are the trail's own integrity signals, now metrics.
- **429 patterns**: per-identity refusal rates and the Retry-After honor rate. One identity hammering is an attack or a broken client retry loop (the distinction is the jitter — a broken loop retries in lockstep; the trace view shows it instantly).

The baselines are the prerequisite: every one of these signals is a *deviation from normal*, and normal must be measured (a week of steady-state, not a guess) before the alert thresholds exist. Alerting on absolute values ("5 auth failures") false-positivizes at 3 a.m. and normalizes the noise; alerting on rates against baselines survives traffic growth.

### 4.7 Request-scoped fields and correlation

The structured-log line that makes incidents one query instead of one archaeology session. Every log line the server emits carries:

| Field | Source | Joins to |
|---|---|---|
| `request_id` | generated per request (or the trace's span id) | logs ↔ traces ↔ the 04-08 audit record's `request_id` — the correlation key all three systems share |
| `jsonrpc_id` | the message's id | the specific JSON-RPC pair (and the span's `jsonrpc.request.id`) |
| `method` / `tool` | the dispatch target | the span name; the audit `method`; the metrics' labels |
| `subject` / `client_id` | `get_access_token()` (04-03) | the audit record's identity; the per-identity metrics |
| `outcome`, `duration_ms` | the handler's result | the audit status/duration; the histogram |
| `correlation_id` | propagated (below) | the cross-hop chain |

**The correlation id's journey**: client generates it → injected with the W3C trace context (or a header/`_meta` key) → the server attaches it to every log line, every span attribute, and the audit record → the tool handler passes it to the database session (a query comment or a session variable) → the DB's own logs carry it. One incident, one id, four systems. (The SDK's free trace context already carries `traceparent`; the correlation id is the *application-level* id that survives even where traces don't — the audit trail's join key is deliberately transport-independent.)

**Why JSON beats text** — the operational argument, not the aesthetic one: your alerting queries are filters (`{subject="user-b" |= "quota_refused"}`), your incident timeline is a sort, your metrics extraction (log-to-metrics for the counters you forgot to add) is a parser — all one-line operations on structure. The quiz's Q10(b) plants the text formatter: unstructured lines cannot carry the request-scoped fields, so correlation with traces and audit is *impossible by construction* — the fields aren't there to join.

And what the SDK already did: the stderr handler, `log_level=`, the 4,096-character truncation (a bound on any single record — bounding applies to logs too, 04-05's doctrine). The request-scoped fields are yours to add — a `logging.Filter` (04-06's redaction filter's sibling, a contextvars-based injection filter) that stamps every record from the request context.

### 4.8 The runbook loop

The operational loop that turns signals into responses and responses into better signals:

```
 alert fires ──► RUNBOOK (the entry exists? no: the alert is noise —
                fix the alert or write the entry; both are defects)
      │
      ▼
 diagnosis ladder (ordered checks, each naming the next)
      │
      ▼
 remediation (the runbook's command/action — safe to run at 3 a.m.)
      │
      ▼
 postmortem ──► feed back: new monitor? threshold? runbook step?
                (the loop's product: the system that fired better next time)
```

**The rule: every alert maps to a runbook entry.** The failure mode when it does not: an alert that fires and is *dismissed by hand* every time — the team has learned to ignore that signal, and the next real incident behind it is invisible. An unmapped alert is a defect in the alerting (fix the threshold) or in the operations (write the runbook); either way it is work, not noise to absorb.

**A good runbook entry contains**: the symptom (the alert, verbatim), the diagnosis ladder (ordered checks: "auth failure rate > X → 1. check the AS's health endpoint; 2. check the JWKS fetch error count; 3. sample five 401 logs and read the error codes"), the remediation (the safe command), and the escalation (who, when). The MCP example the quiz cites: *"auth failure rate > 5% for 5 minutes"* → the ladder walks the 04-03 checklist in reverse (is it expiry storms? a bad `iss` from a new client? a signature failure from a rotation?) — each rung naming the metric or log query that distinguishes it.

### 4.9 When the trail and the telemetry disagree

The season's closing discipline, and the one that makes the whole operational layer *self-checking*: **the audit trail (04-08) and the request telemetry (this chapter) are two records of the same events, and they must agree.**

- `mcp_requests_total` (outcome=ok) minus the audit records' count for the same window ≈ 0. **Requests served with no audit records is a replica not writing** — the compromised-server fingerprint (04-08's "a replica that stops auditing is an alert" — here, as an actual alert: a reconciliation job comparing the metric and the trail).
- The reverse divergence — audit records for requests the telemetry never saw — is either a broken metrics pipeline or something writing forged records into the trail (the hash chain's verification job catches the forgery; the reconciliation catches the metrics gap).
- Per-record joins: a sampled audit record's `request_id` should resolve in the logs and (where traces exist) in a span. The reconciliation job samples; an incident investigates exhaustively.

This is the operational form of the season's thesis: controls fail, and the design assumes they can. The audit trail watches the tools; the telemetry watches the trail; the reconciliation watches both. **A divergence is not a dashboard anomaly — it is an incident signal with a named runbook entry.**

## 5. Fundamental Concepts

| Term | Definition |
|---|---|
| The stderr rule | stdout belongs to the protocol (stdio); logs go to stderr via stdlib logging — both transports |
| `MCPServer(log_level=)` | The SDK's root-handler configuration (default INFO; 4,096-char truncation; `None` = your config wins) |
| Free spans | Every inbound message → a `SERVER` span named `method target`; no code, no import |
| GenAI semantic conventions | `gen_ai.operation.name` / `gen_ai.tool.name` on tool-call spans — the tracing UI's agent grouping |
| The two halves | `opentelemetry-api` (no-op spans, ~free) vs SDK+exporter (the switch — deployment, not code) |
| SEP-414 cross-wire tracing | Client injects W3C trace context; server reads it; spans nest in one trace — automatic between SDK peers |
| `error.type="tool_error"` | `is_error=True` marks both client and server spans — the tool/protocol error distinction as trace attributes |
| The metric set | requests by method/outcome, tool duration histogram, auth outcomes (the 04-03 checklist rows), refusal reasons (the 04-08 governors) |
| Security signals | Auth-failure rates + breakdown drift, injection counters vs baselines, audit-stream gaps, 429 patterns |
| Request-scoped logging | JSON lines carrying request_id/jsonrpc_id/method/subject/outcome/duration — joining logs, traces, and the audit trail |
| Correlation id | The application-level id crossing client→server→DB — the transport-independent join key |
| The runbook loop | alert → runbook (every alert mapped) → ladder → remediation → postmortem → better monitors |
| Trail/telemetry reconciliation | The two records of the same events must agree; divergence is an incident signal |

## 6. Technical Architecture

```
THE THREE SIGNALS + THE TRAIL (one request, four records)

 client ──traceparent──► server ──correlation_id──► database
   │                      │                            │
   ▼                      ▼                            ▼
 CLIENT SPAN          SERVER SPAN                  DB LOG LINE
 (error too,          mcp.method.name            (the correlation id
  error.type=         jsonrpc.request.id          survives the hop)
  "tool_error")       gen_ai.tool.name
                      ▲
        logs (JSON): │ request_id ── joins the SPAN (jsonrpc id),
                      │ subject      the METRICS (method/outcome labels),
                      │ outcome      and the AUDIT RECORD (04-08's
                      ▼ duration     request_id + subject + method)
                 METRICS: mcp_requests_total{method, outcome}
                          mcp_auth_outcomes_total{outcome}
                          mcp_tool_duration_seconds{tool}
                      ▲
   AUDIT TRAIL:       │ records (id, subject, method, digest, status)
                      │
   RECONCILIATION JOB: metric count ≈ trail count per window
                       (divergence = a replica not writing = an incident)
```

## 7. Internal Execution Details

**How the span set maps to the wire.** A `tools/call` request arrives carrying `traceparent`; the middleware (the first on the server's list) extracts the context, opens the `tools/call <name>` span, and the dispatch runs *inside* it — which is why the handler's exception sets the span status (the span is still open when the error propagates) and why `is_error=True` results mark it too (the span closes after the result is built). The `jsonrpc.request.id` attribute is the span-level join to the log line's `jsonrpc_id` and the audit record's request correlation.

**How the contextvars log filter works.** A middleware (or the SDK's request context) sets `request_id`/`subject`/`method` in a `contextvars.ContextVar` at request start; a `logging.Filter` reads them and stamps every record emitted anywhere in that request's dynamic scope — including inside tool handlers and their callees (the same propagation `get_access_token()`'s contextvar uses). One registration, every line request-scoped.

**Why the reconciliation job samples.** Full joins of metrics-to-trail per window are O(all records); the anomaly detection only needs counts (cheap) plus a sample of per-record joins (bounded). The exhaustive join is the *investigation*, triggered by the anomaly — the same cheap-proof-first ordering as the pipeline's stages.

**The no-op span's actual cost.** `opentelemetry-api`'s `start_span` without a backend constructs a proxy object and returns — nanoseconds, no allocation pressure at request scale; the reason the docs can say "almost nothing" and this chapter can say "turning it off is almost never justified."

## 8. Diagrams

```
THE RUNBOOK LOOP (the alert that has no entry is the defect)

 ┌─────────┐   fires    ┌──────────────────────────────────────┐
 │ MONITOR │───────────►│ RUNBOOK ENTRY EXISTS?                │
 └─────────┘            │  NO  → fix the alert OR write the    │
      ▲                 │        entry (both are work)         │
      │                 │  YES → the diagnosis ladder:         │
      │                 │        1. check AS health            │
      │   postmortem    │        2. check JWKS fetch errors    │
      │   feeds back    │        3. sample five 401 logs       │
      │                 │        → remediation (3 a.m.-safe)   │
      │                 │        → escalation (who, when)      │
      └─────────────────┴──────────────────────────────────────┘

TRAIL/TELEMETRY DIVERGENCE (the closing discipline)

  mcp_requests_total{outcome="ok"}  vs  audit records, same window
  ─────────────────────────────────────────────────────────────
  metric >> trail  → a replica is NOT WRITING  → compromised/
                     broken replica (04-08's fingerprint, alerted)
  trail >> metric  → metrics pipeline broken OR forged records
                     (chain verification catches the forgery)
  equal            → the two records of the same events AGREE
```

## 9. Code Examples

### 9.1 Request-scoped JSON logging to stderr (the Q10 config, fixed)

```python
"""The operational logging setup — the chapter's standard, as code."""
from __future__ import annotations

import contextvars
import json
import logging
import sys
from typing import Any

# The request scope: set by middleware at request start (the same
# contextvars propagation get_access_token() uses)
_request_scope: contextvars.ContextVar[dict[str, Any]] = \
    contextvars.ContextVar("request_scope", default={})


def set_request_scope(**fields: Any) -> None:
    _request_scope.set(fields)


class RequestScopeFilter(logging.Filter):
    """Stamp every record with the request scope + JSON format."""

    def filter(self, record: logging.LogRecord) -> bool:
        scope = _request_scope.get()
        payload = {
            "ts": record.created,
            "level": record.levelname,
            "logger": record.name,
            "msg": record.getMessage()[:4096],        # the SDK's bound
            **scope,                                   # request_id,
        }                                              # jsonrpc_id, method,
        record.msg = json.dumps(payload, default=str) # subject, outcome…
        return True


def configure_logging() -> None:
    handler = logging.StreamHandler(sys.stderr)      # NOT stdout: stdout
    handler.addFilter(RequestScopeFilter())         # belongs to the protocol
    root = logging.getLogger()
    root.addHandler(handler)
    root.setLevel(logging.INFO)
    # Alternatively: let MCPServer(log_level="INFO") do it (the SDK
    # handler is stderr, level-configured, truncating) and add only
    # the RequestScopeFilter.


# In a middleware (or the SDK's context), per request:
#   set_request_scope(request_id=req_id, jsonrpc_id=msg_id,
#                     method="tools/call", tool="query_metrics",
#                     subject=token.subject, outcome="ok",
#                     duration_ms=elapsed)
# Every log line in the request's scope — including deep inside tools —
# now carries the join keys for traces, metrics, and the audit trail.
```

### 9.2 The metric set (Prometheus exposition)

```python
"""The four counters + the histogram — MCP's real questions, labeled."""
from prometheus_client import Counter, Histogram, start_http_server

mcp_requests = Counter(
    "mcp_requests_total", "Inbound messages by method and outcome",
    ["method", "outcome"],            # outcome: ok | tool_error |
)                                     #          protocol_error | auth_error | quota_refused

mcp_tool_calls = Counter(
    "mcp_tool_calls_total", "Tool calls by tool and outcome",
    ["tool", "outcome"],
)

mcp_tool_duration = Histogram(
    "mcp_tool_duration_seconds", "Tool execution time",
    ["tool"],
)

mcp_auth = Counter(                   # the 04-03 checklist rows as labels
    "mcp_auth_outcomes_total", "Token validation outcomes",
    ["outcome"],                      # valid | expired | bad_iss | bad_aud |
)                                     # bad_sig | no_scope

mcp_refused = Counter(                # the 04-08 governors, quantified
    "mcp_requests_refused_total", "Refusals by reason",
    ["reason"],                       # rate_limit | concurrency_cap | timeout
)

# start_http_server(9464)  # the /metrics endpoint Grafana scrapes
```

### 9.3 The reconciliation check (trail vs telemetry)

```python
"""The closing discipline: the two records of the same events must agree."""
import asyncio


async def reconcile(window_seconds: int = 300) -> dict[str, int]:
    """Compare request-metric counts to audit-record counts per window.

    Divergence is an incident signal, not a dashboard curiosity:
      metric >> trail  -> a replica not writing (the 04-08 fingerprint)
      trail >> metric  -> broken metrics OR forged records
    """
    metric_ok = await prometheus_query(
        f'sum(mcp_requests_total{{outcome="ok"}})[{window_seconds}s]')
    trail_count = await audit_store.count(window_seconds=window_seconds)
    gap = int(metric_ok - trail_count)
    if abs(gap) > ALERT_THRESHOLD:
        alert("trail_telemetry_divergence",
              detail=f"gap={gap} over {window_seconds}s — runbook R-14")
    return {"metric": int(metric_ok), "trail": trail_count, "gap": gap}

# The scheduled job (the same cadence as the hash-chain verification):
#   asyncio.create_task(run_every(300, reconcile))
# R-14 (the runbook entry this alert maps to):
#   1. Which replica? (per-replica metric vs per-replica stream)
#   2. Is the stream alive? (the forwarder's ship lag)
#   3. Is the hash chain intact? (verification job — 04-08)
#   4. Escalation: on-call security if the chain is broken.
```

## 10. Practical Engineering Scenarios

**Scenario — the 3 a.m. auth-failure alert.** `auth failure rate > 5% for 5 min` fires. The runbook ladder: AS health (green) → JWKS fetch errors (spiking — the AS rotated keys at 03:00 and the verifier's cache holds only the old `kid`) → the fix: force a JWKS re-fetch (the rotation path of 04-03, verified working). The postmortem feeds back: a new monitor on unknown-`kid` rate (the *early* signal), and the runbook gains rung 2.5 ("check the AS's key-rotation events feed"). The loop, one full turn.

**Scenario — the silent replica.** The reconciliation job's gap alert fires: replica-2's metric shows 1,400 requests; its audit stream shows 0. The runbook: the forwarder for replica-2 is dead (restart it — the stream resumes; the gap is a visible hole in the chain, documented) or the replica process was replaced with something that doesn't write (the chain verification job answers: the new records don't extend the chain — security escalation). Either way, the divergence was *detected because it was designed to be detectable* — 04-08's discipline, operational.

## 11. Common Mistakes

1. **Logging to stdout** — the stdio wire-corruption primitive (Q10's defect); stderr, always.
2. **Unstructured text logs** — the request-scoped fields aren't there to join; correlation is impossible by construction.
3. **Logging raw tool arguments** — the 04-08 digest doctrine + log injection through user-controlled content (Q10's part c).
4. **Mixing the error layers in one outcome label** — auth_error ≠ tool_error ≠ protocol_error; the taxonomy is the diagnosis.
5. **Alerting on absolute values** — false positives at low traffic, blindness at high; rates against measured baselines.
6. **Unmapped alerts** — the dismissable red that trains the team to ignore signals; every alert gets a runbook entry or gets fixed.
7. **Absolute thresholds on security counters** — nonzero injection refusals are *expected*; the baseline deviation is the finding.
8. **Turning tracing off "for performance"** — no-op spans are nearly free; the backend presence is the cost knob, and it is a deployment choice.
9. **No reconciliation** — the trail drifts silently; the compromised-replica fingerprint goes undetected.
10. **Summary metrics instead of histograms** — unaggregatable percentiles across replicas; histograms, always.

## 12. Security Implications

- **Security monitoring is a distinct question set** on the same infrastructure: the controls' behavior (auth outcomes, injection refusals, audit integrity) quantified and baselined — the season's controls, *watched*.
- **The trail/telemetry reconciliation is the self-checking property**: the system that watches the tools is itself watched — divergence is an incident with a runbook.
- **Structured logs with `subject` are audit-adjacent artifacts**: the same redaction discipline (04-06/04-08) applies — the correlation fields are metadata, never payloads.
- **The 4,096-char truncation is a bounding control** on logs (04-05's doctrine extends to every channel, including this one).

## 13. Performance Considerations

- No-op spans are nanoseconds — the default is safe at any request rate; the exporter is the cost, and it is batched/async by design.
- The contextvars log filter is one dict-merge per record — negligible against the I/O the record itself performs.
- Histograms: choose buckets for tool latency (e.g., 1ms–60s, log-ish) once — per-tool labels multiply series, not cardinality risk (tool names are bounded).
- The reconciliation job runs at a fixed cadence (5 min) with count queries and bounded sampling — O(1) against window size, not O(records).

## 14. Engineering Trade-offs

| Decision | Wins | Costs |
|---|---|---|
| SDK's default tracing (on) | Free spans; GenAI grouping; cross-wire traces | A middleware in the stack; exporter is a deployment dependency |
| JSON logs over text | One-query correlation; log-to-metrics; alert filters | Slightly larger lines; a formatter to maintain |
| Rate-based vs absolute alerts | Survives traffic growth; fewer false positives | Baselines must be measured and revisited |
| Sampled reconciliation | Cheap anomaly detection | Not exhaustive — the investigation is triggered, not continuous |
| Logfire-style managed backend | Zero-config spans in a live view | An external dependency (any OTLP backend works instead) |

## 15. Official References

All MCP citations are the `2026-07-28` revision; SDK facts verified 2026-12-22 against the local corpus (`py-run-otel.md`, the SDK's OpenTelemetry page, verbatim in substance).

- Python SDK — OpenTelemetry (free spans, attributes, GenAI conventions, the two-half design, SEP-414 cross-wire tracing, error status, turning it off): https://py.sdk.modelcontextprotocol.io/run/opentelemetry/ (repo: `modelcontextprotocol/python-sdk`, `docs/run/opentelemetry.md` — verified 2026-12-22)
- Python SDK — logging (stderr, `log_level=`, truncation): https://py.sdk.modelcontextprotocol.io/handlers/logging/ (repo: `docs/handlers/logging.md`)
- MCP security best practices (security monitoring guidance; logging suspicious URLs): https://modelcontextprotocol.io/docs/2026-07-28/tutorials/security/security_best_practices
- W3C Trace Context (`traceparent`/`tracestate`): https://www.w3.org/TR/trace-context/ · SEP-414: https://github.com/modelcontextprotocol/modelcontextprotocol/pull/414
- OpenTelemetry GenAI semantic conventions: https://opentelemetry.io/docs/specs/semconv/gen-ai/
- OpenTelemetry (the API/SDK split; exporters): https://opentelemetry.io/docs/
- Pydantic Logfire (an OTel-based backend; the zero-config example): https://logfire.pydantic.dev/
- Prometheus (counters/histograms — your domain): https://prometheus.io/docs/concepts/metric_types/
- Season 04 lesson 04-08 (the audit trail this chapter reconciles): `seasons/season-04/lessons/04-08-audit-trails-rate-limiting-resource-management.md`

## 16. Practical Exercises

Full set in `exercises/exercise-04-12.md`. Highlights:

1. **The Q10 config, fixed three ways** — stderr, JSON with request scope, the digest doctrine for logged args.
2. **The free spans, seen** — a loopback server + a file-span exporter; the span set inspected by name and attribute.
3. **The reconciliation job** — a metrics/trail divergence planted and detected.
4. **Design: the fleet's monitoring stack** — the metric set, the security signals, the baselining plan, the runbook registry.

## 17. Knowledge Review

1. **Q:** What does an `MCPServer` instrument out of the box? **A:** Every inbound message — a `SERVER` span named `method target`, with `mcp.method.name`, `mcp.protocol.version`, `jsonrpc.request.id` on requests, GenAI attributes on tool/prompt calls, and error status on exceptions and `is_error=True` results.
2. **Q:** What do free spans cost with no SDK installed? **A:** Almost nothing — the SDK depends only on `opentelemetry-api`, where span creation is a no-op; the exporter is the switch, and it is a deployment decision.
3. **Q:** How does a trace cross the client→server wire? **A:** SEP-414: the SDK client injects W3C trace context into the request; the SDK server reads it back out — the server span nests under the client span automatically; no-context requests parent to the current server span.
4. **Q:** Why must every alert map to a runbook entry? **A:** An unmapped alert is dismissed by hand — the team learns to ignore that signal, and the next real incident behind it is invisible; unmapped means fix the alert or write the entry.
5. **Q:** What does trail/telemetry divergence mean, and why is it an incident signal? **A:** The two records of the same events disagree — requests served with no audit records is a replica not writing (the compromised-server fingerprint); the reconciliation is the design that makes it detectable.

## 18. Chapter Examination

Take the closed-book quiz: `assessments/season-04/quizzes/quiz-04-12.md` (100 points, pass ≥ 80). Lab: `labs/season-04/lab-04-12-observability.ipynb`.
