# Architecture 05 — The Observability Model

> Season 04 architecture reference · SDK: Python `mcp` **2.4.0** (OpenTelemetry documentation verified 2026-12-21) · Signals: logs, metrics, traces (OpenTelemetry, Prometheus, Grafana)
> Companion lesson: 04-12. The season project ships this model: OTel spans, a Prometheus metrics endpoint, dashboards, alert definitions, and the runbook.

---

## 1. The three signals, mapped to MCP concerns

The classic three signals line up with the protocol's own seams almost one-to-one — which is the first thing an SRE should notice about operating MCP:

| Signal | The MCP concern it answers | Concrete instruments |
|---|---|---|
| **Structured logs** | *what happened, to whom, and what did we refuse?* | JSON logs with request correlation: auth events (401/403 with reason), scope denials with the missing scopes, tool calls with arguments (redacted), rate-limit trips, handle mint/consume/expire, audit events |
| **Metrics** | *how fast, how much, how many failing?* | per-method latency (`tools/call`, `tools/list`, `resources/read`), per-tool durations, request rate, error rate, auth-failure rate, rate-limit trips, active subscriptions, handle counts |
| **Traces** | *where did the time go, across which components?* | one span per inbound message (SDK-automatic), nested under the client's span, with tool and DB work inside |

One deprecation makes the mapping cleaner: protocol-level logging (`notifications/message`, the `logLevel` capability) is **deprecated as of `2026-07-28`** (SEP-2577), and the registry's own migration guidance is to log to stderr for stdio transports and use OpenTelemetry for observability. The season does exactly that: stdlib logging to stderr with request-ID correlation, OTel for the signal pipeline.

**What must never appear in any signal:** access tokens, refresh tokens, secrets, or raw credentials — the credential-exposure threat (T14) has observability as one of its main leak paths. Log the token's *identity* (client ID, subject, scopes), never the token.

---

## 2. The trace model — what the SDK already gives you

The Python SDK emits OpenTelemetry spans **out of the box** — no imports, no configuration: every `MCPServer` (and the low-level `Server`) creates one `SERVER` span per inbound message, named after the method and its target (`tools/call search_books`; a bare `tools/list` is just `tools/list`).

Span attributes, exactly as documented:

- `mcp.method.name` and `mcp.protocol.version` on every span;
- `jsonrpc.request.id` on requests (notifications have none);
- a handler that raises sets the span status to error — and so does a tool result with `is_error=True`;
- `tools/call` spans carry the GenAI semantic conventions: `gen_ai.operation.name = "execute_tool"` and `gen_ai.tool.name` (a `prompts/get` span gets `gen_ai.prompt.name`) — which is why tracing UIs group MCP tool calls like any other agent's.

The economics are the reason this is the default: the SDK depends only on `opentelemetry-api`, and with no SDK + exporter installed, creating a span is a no-op. The day you want to see them: `uv add opentelemetry-sdk opentelemetry-exporter-otlp`, configure an exporter, and the spans light up with zero server-code changes. When client and server both run the SDK, the client injects the W3C trace context into the request and the server reads it back out (SEP-414) — the server span nests under the client span in one connected trace, automatically. A failed tool call shows up at both ends: client and server spans both get error status with `error.type = "tool_error"`.

The full span tree for one request, end to end:

```text
 [client] tools/call query_metrics (CLIENT span)
    └── [server] tools/call query_metrics (SERVER span · mcp.method.name, gen_ai.tool.name)
          ├── [tool] verify token / scopes            (auth middleware work)
          ├── [tool] query_metrics handler            (your span, optional)
          │      └── [db] SELECT ... FROM metrics     (DB instrumentation)
          ├── [tool] rate-limit check                 (middleware)
          └── [tool] audit write                       (append-only store)
```

```mermaid
flowchart TB
    CS["CLIENT span<br/>tools/call query_metrics"] --> SS["SERVER span<br/>mcp.method.name · gen_ai.operation.name=execute_tool<br/>gen_ai.tool.name=query_metrics"]
    SS --> AUTH["auth: token verify + scope check"]
    SS --> TOOL["tool handler span"]
    TOOL --> DB["DB span: SELECT ..."]
    SS --> RL["rate-limit check"]
    SS --> AUD["audit write"]
    SS -.->|"is_error=True → error status<br/>error.type=tool_error"| CS
```

The security reading of that tree: **the audit write is inside the request's trace**, so every audited action is correlated with its latency profile, its arguments (redacted), and its caller — and a scope denial or a 401 is a span with error status, not a silent drop.

---

## 3. The metric model

Prometheus is the assumed backend (the learner's existing stack). The export surface is a `/metrics` endpoint on the same app — a `@mcp.custom_route()`, which is never authenticated; that is acceptable for scrape endpoints inside a NetworkPolicy-protected namespace, and the lesson says so explicitly.

| Metric | Type | Labels | What it answers |
|---|---|---|---|
| `mcp_requests_total` | counter | method, status (200/400/401/403) | traffic and the auth-failure rate (T02/T18 made visible) |
| `mcp_tool_calls_total` | counter | tool, outcome (ok / tool_error / denied / rate_limited) | per-tool health; denials and trips as first-class outcomes |
| `mcp_tool_duration_seconds` | histogram | tool | per-tool latency (the RED method per tool) |
| `mcp_auth_failures_total` | counter | reason (invalid_token / insufficient_scope / expired) | the security signal to alert on |
| `mcp_rate_limit_trips_total` | counter | principal_class, tool | abuse or a broken client — either way, act |
| `mcp_scan_handles` | gauge | state (minted / active / consumed / expired) | the handle lifecycle (T19/T20 made visible) |
| `mcp_active_subscriptions` | gauge | — | long-lived streams per replica (capacity planning for the bus) |
| `mcp_request_state_rejects_total` | counter | reason (unknown_key / audience / expired) | the multi-replica sealing misconfiguration detector (04-10) |

Two of these exist specifically because of Season 03's deployment seams: `mcp_request_state_rejects_total{reason="unknown_key"}` is the metric that tells you a replica got a different sealing key than its siblings, and `mcp_active_subscriptions` tells you when the bus is doing real work.

---

## 4. Security-monitoring signals

The observability model doubles as the intrusion-detection layer — the catalog's controls report their own firings:

| Signal | Detection of | Alert posture |
|---|---|---|
| auth-failure rate (401s / total) | token forgery, expired-token storms, credential-stuffing-shaped probing | rate-of-change alert, not absolute threshold |
| `insufficient_scope` 403s by principal | scope-bypass probing (T18) — a principal repeatedly poking write tools with read tokens | per-principal counter with a short window |
| injection-detected counter | the L5 markers/validators firing (T07/T08) | any sustained non-zero rate is page-worthy; single hits are audit events |
| rate-limit trips by principal | exhaustion attempts (T20) or a runaway client | sustained trips = investigate; the limit itself is the mitigation |
| handle-rejection counter | forged-handle attempts (T19) | non-zero after steady state = investigate |
| audit-trail anomalies | writes at odd hours, denials followed by retries with different scopes, the same tool called with unusual argument shapes | dashboard panel + periodic review; the runbook's triage entry |
| `requestState` rejects with `unknown_key` | not an attack — a deployment bug (04-10) | page immediately; approval gates break silently otherwise |

The honest framing from [`01-threat-model-catalog.md`](01-threat-model-catalog.md) §6: the residual risk after the defense stack is exactly the set of things these signals are your only chance of catching. Observability is the last layer of defense in depth, because it is the only one that works *after* a control has failed.

---

## 5. Dashboard and alert design

**Dashboards** (Grafana; the learner's existing stack — the project ships the JSON):

- **Service panel** — request rate, error rate, duration (RED) per method and per tool; the standard SRE view with MCP's method names as the series.
- **Security panel** — auth failures by reason, 403s by principal, injection-detected, rate-limit trips, handle rejections: the four controls that should all read zero in steady state, side by side.
- **Capacity panel** — active subscriptions per replica, scan-handle counts, worker saturation; where the bus and the sealing keys show their seams.

**Alerts** — design notes, not a canned list:

1. **Alert on symptoms, not causes.** Auth-failure *rate* (a forged-token storm) is a symptom; a single 401 is not. `insufficient_scope` on its own is a step-up flow working as designed — alert on *sustained* per-principal patterns.
2. **Page on the deployment seams.** `request_state_rejects{reason="unknown_key"} > 0` after a rollout pages immediately: the approval gate is broken and nobody's tickets are passing.
3. **Security alerts are rate-of-change alerts.** A monitoring server that sees 401s every day (expired tokens, retry storms) needs a baseline-aware threshold; a flat "401 count > N" alert trains the on-call to ignore it.
4. **Every alert links to a runbook entry.** An alert without a runbook is a notification, not an alert — which is §6.

---

## 6. The runbook loop

The season closes the loop the way operations actually works:

```text
        ┌──────────────────────────────────────────────────────────┐
        │                                                          │
        ▼                                                          │
   1 DETECT ──▶ 2 TRIAGE ──▶ 3 DIAGNOSE ──▶ 4 MITIGATE ──▶ 5 LEARN
   alert fires    dashboard:     trace + logs:   runbook action    postmortem:
   (page)         which signal,  which span,      (rollback,        feed back into
                  which tool,    which principal,  rate-limit,       the threat
                  blast radius   which arguments  revoke, scale)     catalog +
                                                                  new alert/rule
```

```mermaid
flowchart LR
    A["1 DETECT<br/>alert fires"] --> B["2 TRIAGE<br/>dashboard: signal, tool, blast radius"]
    B --> C["3 DIAGNOSE<br/>trace + logs: span, principal, redacted arguments"]
    C --> D["4 MITIGATE<br/>runbook action: rollback · rate-limit · revoke · scale"]
    D --> E["5 LEARN<br/>postmortem → threat catalog + new alert"]
    E -.->|"the loop closes"| A
```

Each runbook entry (the season project ships one per alert) carries: the signal it answers, the likely causes ranked, the diagnostic queries (PromQL + trace filters), the mitigation steps with their blast radius, and the escalation path. The loop's step 5 is what makes the threat catalog a living document: an incident that was T-shaped but not catalogued gets an ID; a control that fired without an alert gets an alert.

---

## 7. Summary — the model in one table

| Concern | Signal | Instrument | Alert |
|---|---|---|---|
| Per-method latency | metrics | `mcp_tool_duration_seconds` histogram | SLO burn |
| Tool durations | metrics + traces | histogram per tool; span per call | slow-tool paging |
| Auth failures | metrics + logs | `mcp_auth_failures_total` by reason; JSON log with reason | rate-of-change |
| Scope denials | metrics + logs | 403 counter by principal; audit entry | sustained per-principal |
| Rate-limit trips | metrics + logs | counter by principal/tool | sustained trips |
| Scan-handle lifecycle | metrics + logs | gauge by state; mint/consume/expire log lines | rejections non-zero |
| Injection detections | metrics + logs | detector counter; audit entry with the redacted payload | any sustained rate |
| Approval-gate health | metrics | `request_state_rejects_total` by reason | page on `unknown_key` |
| End-to-end latency | traces | client→server→tool→DB span tree | — (diagnosis input) |

---

*SDK claims above are from the Python SDK's OpenTelemetry documentation (spans on by default, span attributes, GenAI conventions, W3C trace-context propagation, `opentelemetry-sdk` + exporter activation, error status on `is_error=True`) and its deploy documentation (`requestState` rejection reasons, subscription seams), verified 2026-12-21 against the repository snapshot. The protocol-logging deprecation is from the `2026-07-28` deprecated-features registry (SEP-2577). Platform references (Prometheus, OpenTelemetry, Grafana) are pinned at documentation-root level in [`../references/official-sources.md`](../references/official-sources.md).*
