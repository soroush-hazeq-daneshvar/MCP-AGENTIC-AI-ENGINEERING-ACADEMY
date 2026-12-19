# Season 02 — Final Examination

| | |
|---|---|
| **Season** | 02 — MCP Architecture and Official Specifications (Chapters 02-01 … 02-12) |
| **Time** | 150 minutes, closed book (Sections A, B, C, E) |
| **Take-home** | Section D is completed with the lab environment (see below) |
| **Total points** | 100 |
| **Pass mark** | ≥ 80 — progression to Season 03 is gated on this exam |
| **Materials** | Sections A, B, C, E: no notes, no code execution, no browser. Section D: lab environment allowed. |

---

## Student instructions

- **Sections A, B, C, E** are completed in one 150-minute sitting, closed book.
- **Section D (30 pts)** is a take-home practical brief: implement it with the season's lab environment and submit it together with your written answers. It is graded on correctness, validation, and error paths, per the criteria in the brief.
- Point values are shown per section and per question. Budget your time roughly: A ≈ 20 min, B ≈ 35 min, C ≈ 35 min, E ≈ 15 min (D is take-home).
- This file contains **only questions**. The answer key lives in `assessments/season-02/answer-keys/exam-season-02-key.md` and is instructor material.

---

## Section A — Conceptual Knowledge (20 points)

*20 multiple-choice questions × 1 point. Exactly one option is correct. No penalty for wrong answers. Questions span all twelve chapters of the season; the chapter each question draws from is noted in its heading.*

### 02-01 — Protocol Engineering and MCP Design Philosophy

**A1.** (1 pt) MCP collapses the N×M integration problem (M LLM applications × N data sources) to what relationship?

- A) N+M, by standardizing the wire protocol so each application implements the client side once and each data source implements the server side once.
- B) N×M with better tooling, reducing the effort proportionally.
- C) N/M, by batching the data sources.
- D) 2N, by removing the M applications from the equation.

**A2.** (1 pt) In the SEP lifecycle (SEP-2596), what is the minimum time a Deprecated feature remains in the specification?

- A) Until the next minor revision (variable schedule).
- B) Three months from the deprecation SEP reaching Final status.
- C) Twelve months from the revision that deprecated it, after which it becomes eligible for removal.
- D) Deprecated features are removed immediately in the same revision.

### 02-02 — Core Architecture: Hosts, Clients, Servers

**A3.** (1 pt) In the MCP architecture, which statement about the host/client/server relationship is correct?

- A) Each client may communicate with multiple servers simultaneously; the host is just a process label.
- B) The server creates clients as needed and enforces consent on their behalf.
- C) One host connects to exactly one server through exactly one client.
- D) The host creates and manages multiple clients, each of which communicates with exactly one server (a 1:1 client–server pair); the host enforces security policies and consent requirements.

### 02-03 — MCP Messages

**A4.** (1 pt) Which JSON-RPC feature is **prohibited** by MCP?

- A) Named parameters in request objects.
- B) Non-null request IDs on requests.
- C) Batching — sending multiple request objects in a JSON-RPC array. It was removed in `2025-06-18`.
- D) Error objects containing a `data` key.

**A5.** (1 pt) On every request in `2026-07-28`, which `_meta` fields are **required** (MUST level) for the server to accept the request?

- A) `io.modelcontextprotocol/protocolVersion` and `io.modelcontextprotocol/clientCapabilities`
- B) `io.modelcontextprotocol/clientInfo`
- C) `io.modelcontextprotocol/serverInfo`
- D) `io.modelcontextprotocol/logLevel`

### 02-04 — Connection Lifecycle and Negotiation

**A6.** (1 pt) What replaced the `initialize` handshake in `2026-07-28`?

- A) `ping` — clients send a ping first to check liveness.
- B) `server/discover` — servers MUST implement it, clients MAY call it to learn supported versions, and every request independently carries its protocol version and capabilities in `_meta`.
- C) An HTTP `OPTIONS` preflight on every request.
- D) A new `handshake/v1` RPC that negotiates version in one round trip.

**A7.** (1 pt) A `2026-07-28` server receives a request whose `_meta.io.modelcontextprotocol/clientCapabilities` does not declare `elicitation`, but the server's tool needs an elicitation to proceed. What MUST the server do?

- A) Include an `elicitation/create` request in `inputRequests` anyway — the client may support it even if undeclared.
- B) Fall back to a standalone server-to-client `elicitation/create` request outside MRTR.
- C) Respond with a `MissingRequiredClientCapability` error (`-32021`) whose `data.requiredCapabilities` lists the missing capability (or otherwise avoid requesting unsupported input).
- D) Silently skip the elicitation and return a fabricated result.

### 02-05 — Tools

**A8.** (1 pt) In MCP, tools are designed to be:

- A) User-controlled — the user explicitly picks them from a command palette.
- B) Model-controlled — the language model discovers and decides when to call them.
- C) Removed in `2026-07-28` and replaced by prompts.
- D) Always returning unstructured text with no schema.

**A9.** (1 pt) If a tool's handler encounters an error during execution (e.g., invalid user arguments — not a protocol violation), how should the server report it?

- A) As a JSON-RPC error response with code `-32000`.
- B) As an `InputRequiredResult` asking the user to correct the arguments.
- C) By closing the transport connection to signal a fatal error.
- D) As a successful `CallToolResult` with `isError: true` set in the result.

### 02-06 — Resources and Resource Templates

**A10.** (1 pt) A `notifications/resources/updated` notification carries which identifying metadata in `_meta` to correlate it with the subscription that opted in to it?

- A) `io.modelcontextprotocol/logLevel`
- B) `io.modelcontextprotocol/clientInfo`
- C) `io.modelcontextprotocol/subscriptionId`
- D) `io.modelcontextprotocol/taskId`

### 02-07 — Prompts

**A11.** (1 pt) The operated-by-who distinction: prompts are __________ and tools are __________.

- A) model-controlled; user-controlled
- B) user-controlled; model-controlled
- C) deprecated; active
- D) embedded inline; delivered out-of-band

**A12.** (1 pt) A `prompts/get` request that omits a `required: true` argument SHOULD be answered with:

- A) `-32602` (Invalid params).
- B) An empty result with `resultType: "complete"`.
- C) An `InputRequiredResult` asking for the missing argument.
- D) `-32601` (Method not found).

### 02-08 — Server Utilities

**A13.** (1 pt) Which operation was removed by SEP-2575?

- A) `completion/complete`
- B) `ping`
- C) `prompts/list`
- D) `server/discover`

**A14.** (1 pt) A `tools/list` result arrives with `ttlMs: 600000` and `cacheScope: "public"`. Who may store and serve this cached response?

- A) Only the specific client that issued the request.
- B) Nobody — `public` means "visible," not "cacheable."
- C) Only the server may cache it.
- D) The client, and any shared gateway or caching proxy, to any user.

### 02-09 — Client Features (Sampling, Roots, Elicitation)

**A15.** (1 pt) Which feature did SEP-2577 **not** deprecate?

- A) Roots
- B) Sampling
- C) Logging
- D) Elicitation

### 02-10 — Progress, Cancellation, Pagination, Tasks

**A16.** (1 pt) In `2026-07-28`, the tasks extension `io.modelcontextprotocol/tasks` is advertised via:

- A) The `tasks` key directly in the server's capabilities.
- B) The `extensions` capability map.
- C) A `task` field in every request's `_meta`.
- D) The `Accept` header: `text/tasks`.

**A17.** (1 pt) On stdio, cancellation of an in-flight request MUST be signaled by:

- A) Closing the process's `stdout`.
- B) Sending an HTTP `DELETE` to the MCP endpoint.
- C) Sending a `notifications/cancelled` notification referencing the request ID.
- D) Sending `notifications/progress` with `progress: -1`.

### 02-11 — Transports

**A18.** (1 pt) SSE stream resumability (via `Last-Event-ID`) in Streamable HTTP was:

- A) Added in `2026-07-28` as the preferred reliability mechanism.
- B) Removed in `2026-07-28` (SEP-2575); a broken stream loses the in-flight request and clients MUST re-issue it as a new request with a new request id.
- C) Never part of any MCP transport.
- D) Kept for `subscriptions/listen` streams but removed for request streams.

**A19.** (1 pt) Every POST to the Streamable HTTP MCP endpoint MUST include which mandatory HTTP header?

- A) `MCP-Protocol-Version`
- B) `Mcp-Session-Id`
- C) `Last-Event-ID`
- D) `X-MCP-TraceId`

### 02-12 — Versioning, Errors, Interoperability

**A20.** (1 pt) Error code `-32022` means:

- A) The server does not implement the requested protocol version.
- B) A required HTTP header is missing or mismatched.
- C) The client is missing a required capability.
- D) An invalid cursor was supplied.

---

## Section B — Technical Short Answer (20 points)

*8 questions × 2.5 points each. Write 3–6 sentences per question.*

**B1.** (2.5 pts) Explain why `initialize` was removed in `2026-07-28` and what replaced it. Cover the per-request `_meta` fields that carry version and capabilities, the role of `server/discover`, and the `-32022` error.

**B2.** (2.5 pts) Distinguish `isError: true` in a `CallToolResult` from a JSON-RPC protocol error. When would a server use each, and what does each signal to the client (or model) about the state of the request?

**B3.** (2.5 pts) Trace a complete MRTR flow: the client sends `tools/call`, the server needs user input, it responds with an `InputRequiredResult`, the client gathers the input and retries, and the server completes. In your trace, show the JSON-RPC `id` rule between the two client attempts and the role of `requestState`.

**B4.** (2.5 pts) The Streamable HTTP transport re-architecture in `2026-07-28` eliminated `Mcp-Session-Id`. Describe: what session-based mechanisms were removed, why the protocol became stateless, and what an engineer should do instead when the server genuinely needs to correlate multiple client calls (what replaces session state).

**B5.** (2.5 pts) State the per-request log level rules: where the client places the level, what the server MUST NOT do without it, where the server MAY deliver `notifications/message`, and what happens when the level value is unrecognized.

**B6.** (2.5 pts) Describe the `io.modelcontextprotocol/tasks` extension under SEP-2663: how it is advertised, how polling replaces the old blocking `tasks/result`, the new `tasks/update` method, and what was removed (`tasks/list`). Name one thing a server may now do without per-request opt-in.

**B7.** (2.5 pts) List the stdio framing rules: boundaries between messages, the `stdout`/`stderr` contract (what each carries and MUST NOT carry), and why a pretty-printed JSON body with embedded newlines violates the framing.

**B8.** (2.5 pts) Explain `-32022` semantics: what triggers it, what `data` the error MUST contain, and what the client SHOULD do next. Contrast with `-32020` and `-32602` — one sentence each.

---

## Section C — Code Comprehension (20 points)

*Two problems × 10 points each. Read carefully; answer all parts.*

### C1 — Raw Dispatcher Snippet (10 points)

The following Python handler receives a JSON-RPC `tools/call` request in a server built against `2026-07-28`. The `dispatch` function executes the tool and returns a `CallToolResult`-shaped dict.

```python
async def handle_tools_call(self, request_id, params):
    tool_name = params.get("name")
    arguments = params.get("arguments") or {}
    result = await self.dispatch(tool_name, arguments)
    return {
        "jsonrpc": "2.0",
        "id": request_id,
        "result": result
    }
```

Assume `result = {"content": [{"type": "text", "text": "done"}], "isError": False}` for a successful call. Answer both parts:

- **(a)** (5 pts) State what is **missing** from this handler that a conforming `2026-07-28` server MUST do before returning a result for a valid `tools/call`. Give the exact fix.
- **(b)** (5 pts) The tool definition this server advertised included `outputSchema` with `{"type": "object", "properties": {"status": {"type": "string"}}}`, and the tool's logic returned `structuredContent: {"status": "ok"}` in `result` (alongside `content`). What does the specification say about `structuredContent` when the tool advertised an `outputSchema`, and what validation should a conformant handler perform before returning? Write the code fragment or describe the logic precisely.

### C2 — MRTR Client Snippet (10 points)

The following client retry logic handles an `InputRequiredResult` for a `tools/call` request (`original_request` is the full JSON-RPC request object the client sent earlier, and `response` is the server's `InputRequiredResult`).

```python
async def retry_on_input_required(self, original_request, response):
    required = response["result"]
    input_requests = required.get("inputRequests", {})
    request_state = required.get("requestState")

    # Gather responses from the user
    responses = await self.gather(input_requests)

    # Build the retry request
    retry_params = {
        "inputResponses": responses,
    }
    if request_state is not None:
        retry_params["requestState"] = request_state

    retry_id = self.next_id()
    return await self.send(retry_id, original_request["method"], retry_params)
```

Assume `self.gather` correctly produces an `InputResponses` map keyed identically to `inputRequests` with valid results, and `self.send` sends a raw JSON-RPC request with the given id, method, and params. Answer both parts:

- **(a)** (6 pts) This retry will be rejected or misinterpreted by a conforming server. Identify the bug, cite the spec rule it violates (quote or paraphrase the operative sentence), and give the exact fix.
- **(b)** (4 pts) A reviewer says the client should reuse the original request's JSON-RPC `id` (instead of `self.next_id()`) so the server can correlate the retry with the first attempt. Is the reviewer right? Cite the rule. Then name one required element, easy to forget on the retry, that must be present on **every** request the client sends.

---

## Section D — Practical: Extend the Raw Server (30 points)

*Take-home. Complete with the lab environment (`seasons/season-02/exercises/`). Submit the diff and a test log showing all tests passing.*

### Brief

Your season project `raw-mcp` contains a raw JSON-RPC dispatcher over an in-memory transport (or stdio, depending on your build). Extend it with three features. **No MCP SDKs** — you are working directly against `schema.ts` and the spec.

#### D1 — New Tool with `outputSchema`, `structuredContent`, and Error Path (10 points)

Define a new tool `concat_strings`:

- `name: "concat_strings"`, `description` explaining it joins two strings.
- `inputSchema` with `a: string` (required) and `b: string` (required).
- `outputSchema: {"type": "object", "properties": {"result": {"type": "string"}}}`.
- The tool handler concatenates `a + b`. If either argument is missing or not a string, the handler returns a `CallToolResult` with `isError: true` and an informative `content` text. If successful, it returns `content` + `structuredContent: {"result": <concatenated>}` that satisfies the `outputSchema`.
- The server's `tools/list` response includes this tool with its schemas.

#### D2 — Resource Template with Subscription (10 points)

Add a resource template `config://{section}`:

- Returns `text/plain` content: the value of the config section (a hardcoded dict: `{"log_level": "info", "port": "8080"}`) or an error if the section is unknown.
- The server's `resources/templates/list` and `resources/read` support this template.
- The server supports resource subscriptions: declare `resources` capability with `subscribe: true`.
- When the client sends `subscriptions/listen` with the template's concrete URIs in `resourceSubscriptions`, the server acknowledges and delivers a `notifications/resources/updated` for that URI **on the listen stream** after the subscription is established (you may trigger it with a callable hook — call it once manually in your test).

#### D3 — MRTR Flow with Elicitation-Style Confirmation (10 points)

Add a tool `restart_service` (read-only **simulation** — no real process restart):

- Takes `service_name: string` (required), `reason: string` (optional).
- Before processing, it returns an `InputRequiredResult` with `resultType: "input_required"` carrying an `elicitation/create` (form mode) input request with a boolean `"confirmed"` field — effectively requesting user confirmation.
- When the client retries the **original** `tools/call` with `inputResponses` containing the confirmation (and any `requestState` the server provided), the server processes and returns a final `CallToolResult` (with `resultType: "complete"`) describing the restart simulation.
- If the user declined (`action: "decline"` or `"cancel"`), the tool returns `isError: true` with an appropriate message.
- The server integrity-protects its `requestState` with HMAC and verifies it on retry (refuse tampered state).

#### D4 — Tests (no deduction; required for grading)

Tests over the in-memory transport must cover:

- `concat_strings`: happy path (structuredContent validates against outputSchema), missing-argument error path (`isError: true`).
- Resource template: `resources/read` for known/unknown sections; `resources/templates/list` includes the template; subscription establishment and `notifications/resources/updated` delivery.
- `restart_service`: initial `InputRequiredResult` shape, retry with accept and decline actions, requestState tamper detection.
- Run entirely offline (no network).

### Grading Criteria — Section D

| Area | Points |
|---|---|
| D1 — Tool definition, outputSchema, structuredContent, isError path | 10 |
| D2 — Resource template, resources/read, subscription lifecycle | 10 |
| D3 — MRTR flow: InputRequiredResult shape, retry semantics, requestState HMAC, action handling | 10 |

---

## Section E — Architecture & Design (10 points)

*One design question. Write 1–2 pages (500–800 words).*

You are the platform architect at a company that has been running an MCP `2025-11-25` server fleet (with the `initialize` handshake, `Mcp-Session-Id` sessions, server-initiated `sampling/createMessage` requests on SSE streams) serving several internal client applications. A new team is building a modern-only client (no `initialize`, per-request `_meta`, MRTR) using the latest tooling, and they need to integrate with your fleet. Your management will not greenlight a full server rewrite this quarter.

Design the **dual-era interop path** for your server. Address:

1. **Server behavior:** How does your server detect whether each incoming client is modern or legacy without breaking either? Describe the code path selection (Streamable HTTP case, since your fleet is HTTP-based) — what do you inspect, and what do you do on each outcome?

2. **Legacy path:** The legacy path still sends `sampling/createMessage` as a standalone server-initiated request on an SSE stream to the client. What MUST your server NOT do when serving a modern client, and why is that operation incompatible with the modern architecture?

3. **Modern path:** The modern client expects `_meta` on every request and will call your services with MRTR-retry semantics. Your tool handlers currently call the legacy `sampling/createMessage` path internally. How do you adapt them to MRTR? What do you return from the tool handler instead of making a standalone request, and what data structure does the client send back on retry?

4. **Justification:** Argue (2–4 paragraphs) the engineering and business trade-offs: why dual-era rather than a hard cutover, the risks of serving both eras from the same endpoint (or process), and when you would deprecate the legacy path. Reference the compatibility matrix and the deprecation policy timeline.

---

*End of exam. Your answers to Sections A, B, C, E go in one document. Section D is submitted separately with the lab code.*
