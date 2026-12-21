# Season 03 — Exercise 03-07: The Rust SDK — rmcp

**Lesson:** `seasons/season-03/lessons/03-07-rust-sdk-rmcp.md`
**Est. total time:** 4–6 hours
**Stack:** Rust (stable), rmcp 3.16.0 (`cargo add rmcp --features server`), tokio, serde, schemars; axum only for Exercise 3; MCP Inspector via `npx @modelcontextprotocol/inspector`. No paid APIs.

Record the pinned versions in your `Cargo.toml` comments and your README, per
the Season 03 lab rules.

---

## Exercise 1: Tools-only server with the error split (45–60 min)

Build the "deploy board" tools-only server from §9.1 of the lesson and prove
the two failure modes on the wire.

**Statement.** Implement `DeployBoard` with `#[tool_router(server_handler)]`
and two `#[tool]` methods (`list_deploys`, `promote`) whose parameter structs
derive `serde::Deserialize` + `schemars::JsonSchema`. Then write a Rust client
(feature `client` + `transport-worker` or a spawned stdio child via
`transport-child-process`) that calls each error path and records what it
sees.

**Starter sketch:**

```rust
#[derive(Debug, serde::Deserialize, schemars::JsonSchema)]
struct ListDeploysParams {
    /// Environment to inspect, e.g. "staging" or "prod".
    environment: String,
    /// Maximum number of entries to return.
    #[serde(default)]
    limit: Option<u32>,
}
```

**Acceptance criteria:**

1. `tools/list` (via `client.list_all_tools()`) shows both tools with an
   `inputSchema` of dialect JSON Schema 2020-12, whose properties are exactly
   the struct fields — `environment`, `limit` — with the doc comments as their
   `description`s. Assert on the serialized schema in a test.
2. Calling `list_deploys` with `environment: ""` surfaces a JSON-RPC error
   with code `-32602` (protocol error; the client does NOT see your message
   text rendered as content).
3. Calling `list_deploys` with a valid but empty environment returns a result
   with `isError: true` whose content contains your "no deployments found"
   text (tool-level error).
4. `promote` with a bad build id returns a tool-level error the caller can
   read; with a good id it returns success and a subsequent `list_deploys`
   sees the row.
5. A `#[cfg(test)]` unit test proves the schema rule: rename the struct
   (`ListDeploysParams` → anything) and show the wire schema is unchanged,
   because only field names/types/docs are used.

**Hints.** The error split is `Ok(CallToolResult::error(...))` vs
`Err(McpError::invalid_params(...))` — the return type forces the choice.
`use rmcp::ErrorData as McpError;`. For the client, the README's pattern is
`().serve(TokioChildProcess::new(Command::new(...))?)` with the
`transport-child-process` feature, spawning your own server binary.

---

## Exercise 2: Resources, templates, and capability gating (45–60 min)

**Statement.** Extend the server with the `OpsRegistry` resource surface from
§9.2: one fixed resource (`file:///etc/mcp/limits.json`), one binary resource
served as a base64 blob with a MIME type, and one template
(`host://{hostname}/status`). Serve resources *and* tools from the same
server, which means the two-block form: `#[tool_router]` impl + a hand-written
`#[tool_handler] impl ServerHandler for ...` that also implements the resource
methods.

**Acceptance criteria:**

1. `get_info()` enables both tools and resources capabilities; a connecting
   client reads exactly those (and nothing else) from the server info.
2. `resources/list` returns the two fixed resources; `resources/templates/list`
   returns the template with its `uriTemplate` and name.
3. `resources/read` on `host://web-1/status` returns text content whose URI is
   the concrete expanded URI; on an unknown URI it returns the protocol error
   `resource_not_found` with the requested URI in `data`.
4. The binary resource comes back with base64 data and the right MIME type
   (`ResourceContents::blob(...).with_mime_type(...)`).
5. A client test does list → template-expand → read, i.e.
   `list_all_resource_templates()` then
   `read_resource(ReadResourceRequestParams::new("host://web-1/status"))`.

**Hints.** Resources are trait methods on `ServerHandler`, not macros — the
macros handle tools/prompts. `list_resource_templates` is optional; when you
implement it, enable the resources capability in `get_info()`. The README's
`read_resource` match arms (fixed URI, template-expanded URI, fallback error)
are the pattern to follow.

---

## Exercise 3: Stateless Streamable HTTP + both lifecycle modes (60–90 min)

**Statement.** Serve the Exercise 1+2 server over Streamable HTTP as an axum
route (§9.3), then connect with a client in all three lifecycle modes and
document the difference.

**Requirements:**

- `StreamableHttpService::new(|| Ok(Handler::new()), LocalSessionManager::default().into(), config)`
  mounted with `route_service("/mcp", service)` — only that exact path.
- `config = StreamableHttpServerConfig::default().with_legacy_session_mode(false).with_json_response(true)`.
- The handler factory creates a fresh handler per request; any shared state
  (your deploy history) must live in a `Clone` handle (e.g.
  `Arc<Mutex<...>>`) captured by the closure — prove it survives across two
  requests served by "different" handler instances.

**Acceptance criteria:**

1. A client using `serve_with_lifecycle(..., ClientLifecycleMode::Discover {
   preferred_versions: vec![ProtocolVersion::V_2026_07_28] })` connects with
   zero `initialize` traffic and no `notifications/initialized`; capture the
   transcript (stderr logging) and show the `server/discover` request and the
   `_meta` envelope on subsequent requests.
2. The same server accepts a legacy client (`serve()` /
   `ClientLifecycleMode::Initialize`) — with
   `with_legacy_session_mode(false)` it is served statelessly too.
3. `ClientLifecycleMode::Auto` falls back within the documented 10-second
   window when pointed at a deliberately legacy-only server (e.g. your Season
   02 Raw MCP server over stdio, or a stub that answers `server/discover`
   with an error).
4. No `Mcp-Session-Id` appears on any response for a `2026-07-28` client;
   assert by inspecting the HTTP exchange (a small reqwest-based probe or
   the Inspector's traffic view).
5. A simple tool call gets a single `application/json` response body (not an
   SSE stream) thanks to `with_json_response(true)`.

**Hints.** The client transport is
`StreamableHttpClientTransport::from_uri("http://localhost:8000/mcp")` and
"allows stateless operation by default". The README states Discover startup
"does not send `notifications/initialized`; discovery completes startup, and
each subsequent request carries its protocol version, client information, and
capabilities in `_meta`" — that is what your transcript must show.

---

## Exercise 4: DEBUG — the server that hangs, leaks, and misfiles errors (45–60 min)

**Debugging exercise.** The following server has four distinct bugs, each
violating a documented rmcp rule from the lesson. Reproduce each, explain it
in terms of the README rule it breaks, and fix it.

```rust
use rmcp::{
    handler::server::wrapper::Parameters, schemars, tool, tool_router,
    ServiceExt, transport::stdio,
};
use rmcp::model::{CallToolResult, ContentBlock};
use rmcp::ErrorData as McpError;

#[derive(Debug, serde::Deserialize, schemars::JsonSchema)]
struct RefundParams {
    order_id: String,
    #[serde(default)]
    reason: Option<String>,
}

#[derive(Clone, Default)]
struct Billing {
    state: std::sync::Arc<tokio::sync::Mutex<Vec<String>>>,
}

#[tool_router(server_handler)]
impl Billing {
    #[tool(description = "Refund an order")]
    async fn refund(
        &self,
        Parameters(args): Parameters<RefundParams>,
    ) -> Result<CallToolResult, McpError> {
        // Bug 1: an unknown order id is treated as a protocol error.
        if !args.order_id.starts_with("ord-") {
            return Err(McpError::invalid_params("unknown order", None));
        }
        // Bug 2: the sealed MRTR state is opened without verification.
        let sealed = self.state.lock().await.last().cloned();
        if let Some(s) = sealed {
            let _opened: serde_json::Value =
                serde_json::from_str(&base64_decode(s)).unwrap_or_default();
        }
        // Bug 3: success is reported for a failure.
        if args.order_id == "ord-000" {
            return Ok(CallToolResult::success(vec![ContentBlock::text(
                "refund failed: order not found",
            )]));
        }
        self.state.lock().await.push(args.order_id.clone());
        Ok(CallToolResult::success(vec![ContentBlock::text("refunded")]))
    }
}

#[tokio::main]
async fn main() -> anyhow::Result<()> {
    // Bug 4: unbounded startup wait on an untrusted-facing transport.
    let service = Billing::default().serve(stdio()).await?;
    service.waiting().await?;
    Ok(())
}
```

**Acceptance criteria (per bug):**

1. **Bug 1** — demonstrate that the model never sees "unknown order" (the
   client renders the protocol error opaquely); fix it to a tool-level
   `CallToolResult::error` and show the message now reaches the caller's
   content.
2. **Bug 2** — state the README's rule about `requestState` ("untrusted";
   servers that store meaningful data in it MUST verify integrity first) and
   replace the raw decode with a `RequestStateCodec` (`request-state` feature)
   `open_json` that fails closed on tampering.
3. **Bug 3** — explain why a success result carrying a failure message is the
   worst of both modes (`isError: false` means the model believes the refund
   happened); fix to `CallToolResult::error`.
4. **Bug 4** — quote the README's startup-wait warning and wrap the serve in
   `tokio::time::timeout` (or use `serve_with_ct`); show that a peer sending
   only lifecycle-less requests can no longer pin your server forever.

**Hints.** Every fix is a sentence in the lesson's §4.3, §4.7 (MRTR), §11.
The `#[tool_router(server_handler)]` and macro wiring are correct — do not
"fix" those.

---

## Exercise 5: DESIGN — when is Rust the right SDK? (30–45 min)

**Design exercise.** Write a one-page decision memo (markdown, in your repo)
for three deployment profiles. For each: choose rmcp, the Python SDK, or the
TS SDK, and defend it with at least two doc-verified facts from this lesson
plus one operational fact from Season 03-01..03-06.

1. **Profile A** — a security-sensitive stdio tool shipped to ~500 developer
   workstations behind corporate endpoints; no Python or Node guaranteed on
   the host; the tool reads local logs and exposes 4 tools.
2. **Profile B** — an internal "ops copilot" server embedded as one route in
   an existing axum-based edge gateway; the team already runs Rust in prod,
   but the tool surface changes weekly during discovery.
3. **Profile C** — a shared multi-tenant service behind a load balancer,
   serving both 2026-era clients and a population of older clients that still
   `initialize`; heavy use of MRTR (confirmations) and subscriptions.

**Acceptance criteria:**

1. Each recommendation names the SDK and at least one *specific* rmcp fact
   (e.g. stateless-by-default for `2026-07-28`; `with_legacy_session_mode`;
   the deliberate absence of the legacy HTTP+SSE transport; the
   `Clone`-handle rule for the per-request factory) or a documented fact from
   the Python/TS lessons where you recommend those instead.
2. Profile C must address: what statelessness means for the load balancer,
   what `requestState` sealing means across replicas (`new_with_keyring`
   rotation), and what "subscription state is not resumed across reconnects"
   implies for the client's re-listen loop.
3. The memo states the counter-position honestly (where your chosen SDK is
   weak) — no folklore, only properties you can cite.

**Hints.** §14 of the lesson is the skeleton: prototype in Python/TS, port to
rmcp when deployment target, latency profile, or footprint demands it. The
memo's value is in the *cited* trade-offs, not the verdicts.
