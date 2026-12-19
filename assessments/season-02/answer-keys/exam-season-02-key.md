# Answer Key — Season 02 Final Examination

**Season:** 02 — MCP Architecture and Official Specifications (Chapters 02-01 … 02-12) · **Total:** 100 points · **Pass:** ≥ 80

---

## Section A — Conceptual Knowledge (20 points × 1 pt)

| # | Correct | Why (one key fact) | Trap targeted |
|---|---|---|---|
| A1 | A | The spec overview: N×M integrations collapse to N+M when a shared protocol exists — each app writes client code once, each source writes server code once. | "N×M with better tooling" misses the structural change. |
| A2 | C | SEP-2596: a Deprecated feature stays in the specification for ≥ 12 months, then becomes *eligible* for removal (removal is a core-maintainer release decision, not automatic). | "Three months" or "removed immediately" — common versioning misconceptions. |
| A3 | D | Architecture: the host creates and manages multiple clients; each client is 1:1 with one server; the host enforces security policies and consent (architecture page). | "Client communicates with multiple servers" — the 1:1 rule is explicit. |
| A4 | C | JSON-RPC batching was removed in `2025-06-18` (changelog: "batching REMOVED"). Named params, non-null ids, and `data` in errors all remain. | Confusing removal for deprecation; thinking `data` is forbidden. |
| A5 | A | `protocolVersion` (MUST) and `clientCapabilities` (MUST, and if missing the server returns `-32021`); `clientInfo` is SHOULD; `serverInfo` is on results; `logLevel` is optional. | Conflating SHOULD with MUST. |
| A6 | B | Changelog item 2: `initialize`/`notifications/initialized` removed; `server/discover` added (servers MUST implement, clients MAY call); every request is self-describing. | "`ping`" (removed, not replaced) or "`OPTIONS`" (not an MCP concept). |
| A7 | C | If the client lacks a capability the server's `inputRequests` requires, the server MUST NOT send it (MRTR server req #6); it should respond with `-32021` or otherwise avoid it. | "Send it anyway" (direct violation of the MUST NOT). |
| A8 | B | Tools are model-controlled: the LLM discovers and decides when to call them. Prompts are user-controlled. | Reversing the who-decides distinction. |
| A9 | D | Tool execution errors go in `isError: true` on a `CallToolResult`, not as JSON-RPC errors — so the model sees the error as part of the tool-calling loop (spec: "reported as tool execution errors, with `isError` set to true"). | Using `-32000` (implementation-defined error) or closing the connection. |
| A10 | C | Notifications on listen streams carry `io.modelcontextprotocol/subscriptionId` in `_meta`, whose value is the JSON-RPC id of the `subscriptions/listen` request. | Confusing with logLevel or taskId. |
| A11 | B | Prompts are user-controlled (user selects when to invoke); tools are model-controlled (model discovers and calls). | Reversing the distinction. |
| A12 | A | Spec error handling: missing required prompt arguments → `-32602` (Invalid params). | `InputRequiredResult` (MRTR is for additional client input, not for fixing missing required params). |
| A13 | B | SEP-2575 removal list: `ping`, `logging/setLevel`, `notifications/roots/list_changed`. | `completion/complete` and `server/discover` still exist. |
| A14 | D | `cacheScope: "public"` = the response has no user-specific data; any client, gateway, or proxy MAY store and serve it to any user. | `private` (restricts sharing to the same auth context) vs. `public` semantics. |
| A15 | D | SEP-2577 deprecated Roots, Sampling, and Logging. Elicitation remains active (and is the primary MRTR input mechanism). | Assuming all client features were deprecated. |
| A16 | B | `2026-07-28` advertises extensions via the `extensions` capability map (e.g., `"extensions": {"io.modelcontextprotocol/tasks": {}}`). | The old `capabilities.tasks` path (pre-SEP-2663). |
| A17 | C | stdio has no per-request stream to close; cancellation MUST use `notifications/cancelled` referencing the request id. On Streamable HTTP, closing the SSE stream is the signal. | Mixing transport mechanisms. |
| A18 | B | SEP-2575 explicitly removed SSE resumability; clients reconnect with **new** request ids. | "Added" or "kept for subscriptions" — the removal is unconditional. |
| A19 | A | Every POST MUST include `MCP-Protocol-Version` (mirroring `_meta` version). `Mcp-Session-Id` is removed; `Last-Event-ID` is removed/ignored. | `Mcp-Session-Id` — the most tempting but now non-existent header. |
| A20 | A | `-32022` = `UnsupportedProtocolVersionError`, triggered by an unsupported version in `_meta`/header; `data` contains `supported` and `requested` versions. | `-32020` (HeaderMismatch) and `-32021` (MissingRequiredClientCapability) — the close neighbors. |

**Lesson pointers for Section A:**

| Q# | Chapter | Lesson file slug |
|---|---|---|
| A1–A2 | 02-01 | `02-01-protocol-engineering-and-mcp-design-philosophy` |
| A3 | 02-02 | `02-02-core-architecture-hosts-clients-servers` |
| A4–A5 | 02-03 | `02-03-mcp-messages` |
| A6–A7 | 02-04 | `02-04-connection-lifecycle-and-negotiation` |
| A8–A9 | 02-05 | `02-05-tools` |
| A10 | 02-06 | `02-06-resources-and-resource-templates` |
| A11–A12 | 02-07 | `02-07-prompts` |
| A13–A14 | 02-08 | `02-08-server-utilities` |
| A15 | 02-09 | `02-09-client-features-sampling-roots-elicitation` |
| A16–A17 | 02-10 | `02-10-progress-cancellation-pagination-tasks` |
| A18–A19 | 02-11 | `02-11-transports-stdio-and-streamable-http` |
| A20 | 02-12 | `02-12-versioning-errors-interoperability-sep-process` |

---

## Section B — Technical Short Answer (20 points: 8 × 2.5 pts)

### B1 — initialize removal

**Model answer:** `initialize` was removed because `2026-07-28` made the protocol stateless — every request is self-contained, and no connection-scoped session state exists. Instead, three per-request `_meta` fields carry what `initialize` used to negotiate once: `io.modelcontextprotocol/protocolVersion` (required) declares the protocol version for this request; `io.modelcontextprotocol/clientCapabilities` (required) declares the capabilities the client supports on this request; `io.modelcontextprotocol/clientInfo` (SHOULD) identifies the client. `server/discover` (servers MUST implement, clients MAY call) advertises the server's supported versions and capabilities up front, letting a client select a mutually supported version before its first operational request — but it is not a handshake prerequisite; the client may also invoke any RPC inline and handle a version mismatch via `-32022` (`UnsupportedProtocolVersionError`), whose `data` lists the versions the server supports, allowing the client to retry with a compatible version.

**Grading:** 1 pt for the statelessness rationale, 0.75 pt for the three `_meta` fields (with correct required/SHOULD levels), 0.5 pt for `server/discover` role, 0.25 pt for `-32022`.
**Lesson:** `seasons/season-02/lessons/02-04-connection-lifecycle-and-negotiation.md` §4.1, §4.2.

### B2 — isError vs. JSON-RPC error

**Model answer:** `isError: true` in a `CallToolResult` signals that the **tool execution** itself failed (invalid arguments, runtime error, business-logic rejection) — but the JSON-RPC transport succeeded; the response carries HTTP 200 and a valid `result` envelope. The model receives the error as a tool result and can reason about it, retry with corrected arguments, or explain it to the user. A **JSON-RPC error** (codes `-32602`, `-32603`, etc.) means the **request itself** is invalid at the protocol level — unknown method, malformed params, internal server crash — and the model does not receive any tool result; the host/client must handle it as an infrastructure failure. The distinction is fundamental: `isError` is a semantic error inside a successful tool call; a JSON-RPC error is a protocol-level rejection of the request.

**Grading:** 1 pt for `isError` = tool-execution semantics in a successful response, 0.75 pt for JSON-RPC error = protocol-level rejection, 0.75 pt for the model/client behavior difference (model sees `isError` as a result; JSON-RPC errors stop the caller).
**Lesson:** `seasons/season-02/lessons/02-05-tools.md` §4.5 The two error channels — the chapter's core.

### B3 — MRTR flow

**Model answer:** (1) Client sends `tools/call` (id: 1) with the tool's params. (2) Server determines it needs additional input and responds with `resultType: "input_required"` — an `InputRequiredResult` containing an `inputRequests` map (server-assigned keys → request objects like `elicitation/create`) and optionally `requestState` (opaque, server-meaningful only). (3) Client gathers the requested inputs (renders the elicitation form, calls the LLM for sampling, collects roots) and retries the **original** `tools/call` — same method, same original params — with a **new** JSON-RPC id (e.g., id: 2; the spec says the id MUST be different because initial request and retry are independent requests). The retry params add `inputResponses` (keyed identically to `inputRequests`) and the exact `requestState` value. (4) Server reconstitutes state from `requestState`, processes the inputs, and returns the final `CallToolResult` (`resultType: "complete"`). The retry request does not reference the first attempt in any way beyond echoing `requestState`; it stands alone.

**Grading:** 0.5 pt for step 1, 0.5 pt for InputRequiredResult shape, 0.5 pt for retry as original request with new id, 0.5 pt for inputResponses keying, 0.5 pt for requestState echo.
**Lesson:** `seasons/season-02/lessons/02-09-client-features-sampling-roots-elicitation.md` §4.2 MRTR — the modern mechanism.

### B4 — Mcp-Session-Id removal

**Model answer:** `Mcp-Session-Id` in `2025-03-26`…`2025-11-25` let servers assign a session to a client: the server minted a session id and returned it in a header, the client echoed it on subsequent requests, and a session DELETE terminated it. The GET SSE stream endpoint delivered server-initiated messages scoped to that session. In `2026-07-28` both mechanisms are gone: the GET endpoint was removed (modern servers answer it with 405), `Mcp-Session-Id` headers are ignored, and the protocol is stateless — list endpoints no longer vary per-connection, and any backend can serve any request behind a load balancer. When the server genuinely needs cross-call state, it uses **explicit, server-minted handles passed as ordinary tool arguments** or resource URIs — the server returns a handle in one call's result, and the client (or model) passes it as an argument in a subsequent call. This is the "explicit state management" pattern documented in SEP-2567.

**Grading:** 0.75 pt for what sessions/Mcp-Session-Id did, 0.5 pt for what was removed (GET stream, DELETE), 0.5 pt for statelessness rationale, 0.75 pt for the explicit-handle pattern.
**Lesson:** `seasons/season-02/lessons/02-11-transports-stdio-and-streamable-http.md` §Backward Compatibility; §02-02-core-architecture-hosts-clients-servers.md §4.2.

### B5 — Per-request log level rules

**Model answer:** The client places `io.modelcontextprotocol/logLevel` in the `_meta` of the request it wants logs for, with a recognized RFC 5424 severity name (`debug` through `emergency`). The server MUST NOT emit `notifications/message` for any request that does not include this field. If the field is present, the server MAY send `notifications/message` at or above the requested level on the **response stream of that request** — before the final response, and not on any other stream (notably, not on `subscriptions/listen`). The notifications are request-scoped: the server MUST NOT deliver them on another request's stream. If the level value is unrecognized, the server SHOULD reject the request with `-32602` (Invalid params), not silently change the level.

**Grading:** 0.5 pt for field location, 0.5 pt for MUST NOT without it, 0.5 pt for request-scoped delivery channel, 0.5 pt for before-final-response timing, 0.5 pt for `-32602` on unrecognized level.
**Lesson:** `seasons/season-02/lessons/02-08-server-utilities.md` §4.1 Logging — the `2026-07-28` model.

### B6 — Tasks extension (SEP-2663)

**Model answer:** Under SEP-2663, tasks moved out of core into the official extension `io.modelcontextprotocol/tasks`, advertised through the `extensions` capability map (`"extensions": {"io.modelcontextprotocol/tasks": {}}`). The old blocking `tasks/result` (where the requestor called `tasks/result` and the server blocked until terminal status) was **replaced** by polling: the requestor polls status with `tasks/get`, and a new **`tasks/update`** method carries client-to-server input while a task is in `input_required` status. **`tasks/list`** was removed (requestors track their own task IDs). Servers may now return task handles **unsolicited** — without the client opting in per request with a `task` field in the params — which lets a server return a `CreateTaskResult` for any request that naturally needs asynchronous processing.

**Grading:** 0.5 pt for extension advertisement, 0.5 pt for tasks/get polling vs. old blocking result, 0.5 pt for tasks/update, 0.5 pt for tasks/list removal, 0.5 pt for unsolicited handles.
**Lesson:** `seasons/season-02/lessons/02-10-progress-cancellation-pagination-tasks.md` §Tasks — the `2026-07-28` Extension.

### B7 — stdio framing rules

**Model answer:** Boundaries: each message is a single JSON-RPC request, notification, or response, delimited by a **newline**, and MUST NOT contain embedded newlines. `stdout` carries valid MCP messages only — the server MUST NOT write anything else to `stdout`; the client MUST NOT write anything to the server's `stdin` that is not a valid MCP message. `stderr` is the server's logging channel: the server MAY write UTF-8 strings to `stderr` for any logging purpose (informational, debug, error), and the client MAY capture, forward, or ignore that output — but SHOULD NOT assume `stderr` output indicates error conditions. A pretty-printed JSON body (`json.dumps(obj, indent=2)`) inserts newlines after opening/closing braces and between keys, splitting a single logical message across multiple lines — the line-based reader sees each line as a separate (and invalid) JSON document.

**Grading:** 0.75 pt for newline-delimited/no-embedded-newlines, 0.75 pt for stdout/stdin contract, 0.5 pt for stderr contract, 0.5 pt for the pretty-print violation explanation.
**Lesson:** `seasons/season-02/lessons/02-11-transports-stdio-and-streamable-http.md` §stdio Message Framing.

### B8 — -32022 semantics

**Model answer:** `-32022` (`UnsupportedProtocolVersionError`) triggers when the server does not implement the protocol version a request declares — whether the version is unknown or a known version the server chose not to support. Its `data` MUST contain `"supported"` (an array of version strings the server does support) and typically `"requested"` (the rejected version). The client SHOULD select a mutually supported version from `supported` and retry the request, or surface an error if none exists. Contrast: `-32020` (`HeaderMismatch`) fires when Streamable HTTP headers disagree with the body (e.g., `MCP-Protocol-Version` header vs. `_meta`); `-32602` (Invalid params) fires for bad arguments — unknown names, invalid cursors, unrecognized log levels — parameter problems, not version or header problems.

**Grading:** 0.75 pt for trigger + data.supported, 0.5 pt for client SHOULD-retry, 0.5 pt for `-32020` contrast, 0.5 pt for `-32602` contrast.
**Lesson:** `seasons/season-02/lessons/02-12-versioning-errors-interoperability-sep-process.md` §Protocol Version Negotiation; §Error Codes.

---

## Section C — Code Comprehension (20 points: 2 × 10 pts)

### C1 — Raw Dispatcher Snippet

**(a) Missing element: `resultType` (5 pts)**

The handler returns `{"jsonrpc": "2.0", "id": request_id, "result": result}`, but the `2026-07-28` schema requires every result to carry a `resultType` field — either `"complete"` for ordinary results or `"input_required"` for MRTR interim results. For this successful call, the result MUST include `"resultType": "complete"`. (Results from legacy servers that omit the field are treated as `"complete"` by clients, but a `2026-07-28` server MUST include it.)

**Exact fix:** `result["resultType"] = "complete"` before returning, or embed it at construction: `return {"jsonrpc": "2.0", "id": request_id, "result": {"resultType": "complete", **result}}`.

**Grading:** 3 pts for identifying the missing `resultType`, 2 pts for the correct fix.

**(b) `outputSchema` validation (5 pts)**

When the server advertises `outputSchema` on a tool, the `structuredContent` in the `CallToolResult` **SHOULD conform** to that schema — the schema is the tool's contract for its structured output (schema.ts: "If the tool defined an outputSchema, this SHOULD conform to that schema"). A conformant handler therefore validates the structured output against the advertised schema before returning it — on success it ships the validated object; on failure it returns `isError: true` rather than non-conforming output. (The conformance level is SHOULD: the spec does not mandate the check, but a handler that blindly forwards non-conforming `structuredContent` breaks the contract its own `tools/list` advertised.)

```python
import jsonschema

output_schema = self.tools[tool_name]["outputSchema"]
if "structuredContent" in result and output_schema:
    jsonschema.validate(result["structuredContent"], output_schema)
```

(Or: construct the `structuredContent` directly from validated logic so it is known-good by construction; either way, don't blindly forward unstructured data that the schema was meant to constrain.)

**Grading:** 3 pts for the SHOULD-conform rule (correct RFC 2119 level), 2 pts for the validation code/logic (name-dropping `jsonschema.validate` or "validate before sending" counts).

**Lesson:** `seasons/season-02/lessons/02-05-tools.md` §4.3 Tool definitions (outputSchema); `02-03-mcp-messages.md` §4.2 Result responses and `resultType`.

### C2 — MRTR Client Snippet

**(a) Bug: the retry drops the original request parameters (6 pts)**

The retry's `retry_params` contains only `inputResponses` (and `requestState`) — it discards the original request's `params` (`name`, `arguments`, and the `_meta` metadata). The spec's MRTR flow requires: "Client gathers the requested information from the user or other sources, then **retries the original request** including the additional requested information." The retry is a fresh invocation of the *same* request — same method, same original parameters — with `inputResponses` (and, if provided, `requestState`) added; it is not a bare container for the responses. A conforming server receiving `tools/call` with no `name`/`arguments` rejects it (invalid params) or, worse, cannot reconstitute which operation the responses belong to. The `requestState` the server minted typically encodes a digest of the originating request's salient parameters (per the server requirements: "an identifier for the originating request, e.g. the method name and a digest of its salient parameters, rejecting state presented on a request that does not match") — so a retry whose params do not match may also fail `requestState` verification.

**Exact fix:** start from the original params and add the retry fields:

```python
retry_params = dict(original_request["params"])   # keeps name, arguments, _meta
retry_params["inputResponses"] = responses
if request_state is not None:
    retry_params["requestState"] = request_state
retry_id = self.next_id()
return await self.send(retry_id, original_request["method"], retry_params)
```

**Grading:** 3 pts for identifying the dropped original params (must name `name`/`arguments` or "original request parameters"), 1.5 pts for citing the retries-the-original-request rule, 1.5 pts for the exact fix.

**(b) The id question and the forgotten `_meta` (4 pts)**

The reviewer is wrong. The MRTR client requirements state: "The JSON-RPC `id` MUST be different between the initial request and the retry, as they are independent requests." `self.next_id()` is correct; reusing the original id would violate the rule (and on Streamable HTTP the client never sends responses, so there is no other channel to "correlate" — correlation is carried by `requestState` and the echoed original params, not by the id). The easily forgotten required element: the retry is a **new request**, so it must carry the required `_meta` fields like every request — `io.modelcontextprotocol/protocolVersion` and `io.modelcontextprotocol/clientCapabilities` (required), plus `io.modelcontextprotocol/clientInfo` (SHOULD). Dropping them (easy to do when constructing a "special" retry request) gets the retry rejected before the tool handler ever runs.

**Grading:** 2 pts for "reviewer wrong" + the MUST-differ rule, 2 pts for the `_meta` fields (protocolVersion + clientCapabilities; clientInfo SHOULD).

**Lesson:** `seasons/season-02/lessons/02-09-client-features-sampling-roots-elicitation.md` §4.2 MRTR (Client Requirements); `02-04-connection-lifecycle-and-negotiation.md` §4.1.

---

## Section D — Practical (30 points)

*Reference solution outline and grading checklist.*

### D1 — New Tool `concat_strings` (10 points)

**Tool definition** (in `tools/list`):

```python
{
    "name": "concat_strings",
    "description": "Joins two strings together. Returns the concatenated result.",
    "inputSchema": {
        "type": "object",
        "properties": {
            "a": {"type": "string", "description": "First string"},
            "b": {"type": "string", "description": "Second string"}
        },
        "required": ["a", "b"]
    },
    "outputSchema": {
        "type": "object",
        "properties": {
            "result": {"type": "string"}
        }
    }
}
```

**Handler:**

```python
def concat_strings(params):
    args = params.get("arguments") or {}
    a = args.get("a")
    b = args.get("b")
    if not isinstance(a, str) or not isinstance(b, str):
        return {
            "content": [{"type": "text", "text": "Both 'a' and 'b' are required strings."}],
            "isError": True
        }
    concatenated = a + b
    return {
        "content": [{"type": "text", "text": f"Concatenated: {concatenated}"}],
        "structuredContent": {"result": concatenated},
        "isError": False
    }
```

Result shape (happy path — the handler wrapper adds `resultType: "complete"`):

```json
{
    "resultType": "complete",
    "content": [{"type": "text", "text": "Concatenated: helloworld"}],
    "structuredContent": {"result": "helloworld"},
    "isError": false
}
```

**Validation:** On successful call, verify `structuredContent.result == "helloworld"`; verify `outputSchema` validation passes; on missing/non-string arg, verify `isError: true` and informative content text.

### D2 — Resource Template + Subscription (10 points)

**Template** (in `resources/templates/list`):

```python
{
    "uriTemplate": "config://{section}",
    "name": "Config Section",
    "description": "Reads a configuration section by name.",
    "mimeType": "text/plain"
}
```

**resources/read handler:**

```python
CONFIG = {"log_level": "info", "port": "8080"}

def read_config(uri):
    # uri is like "config://log_level"
    section = uri.split("://")[1]
    if section not in CONFIG:
        return {"error": -32602, "message": f"Unknown section: {section}"}
    return {
        "contents": [{
            "uri": uri,
            "mimeType": "text/plain",
            "text": CONFIG[section]
        }]
    }
```

**subscriptions/listen:** Server declares `resources` capability with `subscribe: true`. When a client sends `subscriptions/listen` with `"resourceSubscriptions": ["config://log_level"]`, the server:

1. Acknowledges with `notifications/subscriptions/acknowledged` carrying the subscription id.
2. On the listen stream, delivers `notifications/resources/updated` with `_meta.io.modelcontextprotocol/subscriptionId` matching the acknowledge id and `params.uri: "config://log_level"`.

**Test:** Send `resources/templates/list` → verify the template appears; `resources/read` for `config://port` → verify `"8080"`; for `config://unknown` → verify `-32602`; `subscriptions/listen` → verify acknowledgment and the subsequent `notifications/resources/updated`.

### D3 — MRTR Flow with Confirmation (10 points)

**Tool definition (`restart_service`):**

```python
{
    "name": "restart_service",
    "description": "Requests confirmation before simulating a service restart. Read-only simulation — no real process action.",
    "inputSchema": {
        "type": "object",
        "properties": {
            "service_name": {"type": "string", "description": "Name of the service"},
            "reason": {"type": "string", "description": "Reason for restart"}
        },
        "required": ["service_name"]
    }
}
```

**Handler — initial call (no `inputResponses`):**

```python
import hmac, hashlib, json, base64

def restart_service(params):
    if "inputResponses" not in params:
        # First call — ask for confirmation
        state = json.dumps({"service": params["arguments"]["service_name"]})
        mac = hmac.new(SECRET_KEY, state.encode(), hashlib.sha256).hexdigest()
        request_state = base64.b64encode(
            json.dumps({"payload": state, "hmac": mac}).encode()
        ).decode()
        return {
            "resultType": "input_required",
            "inputRequests": {
                "confirm": {
                    "method": "elicitation/create",
                    "params": {
                        "mode": "form",
                        "message": f"Restart service '{params['arguments']['service_name']}'?",
                        "requestedSchema": {
                            "type": "object",
                            "properties": {
                                "confirmed": {"type": "boolean"}
                            },
                            "required": ["confirmed"]
                        }
                    }
                }
            },
            "requestState": request_state
        }

    # Retry — verify requestState, check confirmation
    request_state = params.get("requestState")
    if not request_state:
        return {"content": [{"type": "text", "text": "Missing requestState"}], "isError": True}

    # Verify HMAC
    decoded = json.loads(base64.b64decode(request_state))
    expected_mac = hmac.new(SECRET_KEY, decoded["payload"].encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(decoded["hmac"], expected_mac):
        return {"content": [{"type": "text", "text": "Tampered requestState"}], "isError": True}

    # Check response
    responses = params.get("inputResponses", {})
    confirm = responses.get("confirm", {})
    if confirm.get("action") == "accept" and confirm.get("content", {}).get("confirmed"):
        service = json.loads(decoded["payload"])["service"]
        reason = params.get("arguments", {}).get("reason", "unspecified")
        return {
            "resultType": "complete",
            "content": [{"type": "text",
                "text": f"Simulated restart of '{service}' (reason: {reason}) completed."}],
            "isError": False
        }
    else:
        return {
            "resultType": "complete",
            "content": [{"type": "text", "text": "Restart declined by user."}],
            "isError": True
        }
```

**Key shapes:**

`InputRequiredResult` (initial response):
```json
{
    "resultType": "input_required",
    "inputRequests": {
        "confirm": {
            "method": "elicitation/create",
            "params": {
                "mode": "form",
                "message": "Restart service 'payments'?",
                "requestedSchema": {
                    "type": "object",
                    "properties": {"confirmed": {"type": "boolean"}},
                    "required": ["confirmed"]
                }
            }
        }
    },
    "requestState": "<base64-encoded HMAC-protected blob>"
}
```

Retry params (client sends — same `tools/call`, new id, adds `inputResponses` + `requestState`):
```json
{
    "name": "restart_service",
    "arguments": {"service_name": "payments", "reason": "config change"},
    "inputResponses": {
        "confirm": {
            "action": "accept",
            "content": {"confirmed": true}
        }
    },
    "requestState": "<exact copy from server>"
}
```

### D4 — Tests (required, no separate point allocation)

Test cases:
1. `concat_strings` happy: `{"a": "hello", "b": "world"}` → `structuredContent.result == "helloworld"`, `isError: false`.
2. `concat_strings` error: `{"a": "hello"}` (missing b) → `isError: true`, content text mentions the missing arg.
3. `concat_strings` error: `{"a": 42, "b": "x"}` → `isError: true`.
4. Resource read: `config://port` → text `"8080"`; `config://nonexistent` → `-32602`.
5. Resource template: `resources/templates/list` includes `config://{section}`.
6. Subscription: subscribe to `config://port`, verify acknowledgment + `notifications/resources/updated`.
7. `restart_service` initial call (no `inputResponses`) → `resultType: "input_required"`, correct `inputRequests.confirm` shape, `requestState` present.
8. Retry with `action: "accept"` + `confirmed: true` → `resultType: "complete"`, `isError: false`.
9. Retry with `action: "decline"` → `isError: true`.  
10. Retry with tampered `requestState` → `isError: true`, message mentions tampering.

### Grading Checklist

| Criterion | Max | Detail |
|---|---|---|
| **D1** Tool definition | 4 | Correct `inputSchema`, `outputSchema`, `description`, can be found in `tools/list`. |
| **D1** Handler — happy path | 2 | Returns `content` + `structuredContent` + `isError: false`; concatenation correct. |
| **D1** Handler — error path | 2 | Missing/non-string args → `isError: true` + informative text. |
| **D1** Structured content validation | 2 | `structuredContent` validates against `outputSchema` (or is known-good by construction). |
| **D2** Resource template | 3 | `resources/templates/list` includes `config://{section}`; `resources/read` serves correct values; unknown sections return `-32602`. |
| **D2** Subscription capability | 2 | `resources` capability includes `subscribe: true`. |
| **D2** Subscription lifecycle | 5 | `subscriptions/listen` acknowledgment + correct `notifications/resources/updated` delivery with `subscriptionId` in `_meta`. |
| **D3** InputRequiredResult shape | 3 | Correct `resultType`, `inputRequests` structure (elicitation/create, form mode, boolean schema), `requestState`. |
| **D3** Retry semantics | 3 | Accept path returns final result; decline/cancel paths return `isError: true`. |
| **D3** requestState HMAC | 4 | Integrity protection with HMAC on construction, verification on retry, tampered state rejected. |
| **Tests** | — | Required for grading; must be offline, cover the cases listed in D4. |

---

## Section E — Architecture & Design (10 points)

### Model Answer — Dual-Era Interop Path

**1. Server behavior — era detection (Streamable HTTP)**

The server inspects the incoming request. Two signals distinguish eras:

- A request carrying modern per-request `_meta` — specifically `io.modelcontextprotocol/protocolVersion` and `io.modelcontextprotocol/clientCapabilities` — is modern. The server serves it statelessly under the modern revision: returns `resultType` on every result, uses MRTR for any client input needs, and never sends standalone server-initiated JSON-RPC requests.
- A request beginning with `initialize` (a JSON-RPC `method: "initialize"`) is legacy. The server performs the legacy `initialize` handshake (negotiating a session-scoped protocol version and capabilities), and subsequent requests in that session are served under the negotiated legacy revision — including sending standalone `sampling/createMessage` requests on SSE streams if the client declared the sampling capability.

On Streamable HTTP, a modern request arrives with `MCP-Protocol-Version`, `Mcp-Method`, etc., in the headers plus `_meta` in the body — the server validates header/body agreement, processes under the declared version, and on mismatch returns `-32022` or `-32020`. A legacy client sends `initialize` as a POST body; the server recognizes it, falls into legacy mode, and may mint an `Mcp-Session-Id` (for legacy compatibility on the legacy path only). The compatibility matrix (ch. 02-12) confirms dual-era ↔ modern and dual-era ↔ legacy both work; the server MUST NOT require `_meta` from legacy clients or reject `initialize` on the legacy code path.

**2. Legacy path — what MUST NOT be done on the modern path**

When serving a modern client, the server MUST NOT send standalone server-initiated JSON-RPC requests — specifically `sampling/createMessage`, `elicitation/create`, or `roots/list` as separate requests on the SSE stream. This was the pre-`2026-07-28` pattern, and the MRTR page states it explicitly: "The previous pattern of server-initiated requests is no longer supported. This is a breaking change." On the modern path, the server embeds these needs in `InputRequiredResult.inputRequests` — the server returns its need as a *result* of the client's request, and the client decides if and when to provide the input. The modern client's transport (SEE stream) no longer carries server-initiated requests at all (it carries only request-scoped notifications and the final response); the server's attempt to send one would be rejected or silently ignored by the client. Interoperability-wise, mixing eras on the same client connection is prohibited: once a client is classified as modern or legacy, all subsequent requests from that client follow that era's rules for the lifetime of the connection (or session, for legacy HTTP).

**3. Modern path — adapting legacy tool handlers to MRTR**

A legacy tool handler internally calls `sampling/createMessage` as a standalone server→client request. To adapt it to MRTR: instead of making the standalone request, the handler returns an `InputRequiredResult`. The return value carries:

```python
{
    "resultType": "input_required",
    "inputRequests": {
        "llm_call": {
            "method": "sampling/createMessage",
            "params": {
                "messages": [...],
                "maxTokens": 500,
                "modelPreferences": {"hints": [{"name": "claude-3-sonnet"}]}
            }
        }
    },
    "requestState": "<HMAC-protected blob encoding the original tool's parameters>"
}
```

The client — upon receiving this *interim* result — calls its own LLM (using the client's provider access, as sampling always required), obtains the `CreateMessageResult`, and retries the original `tools/call` with:

```json
{
    "name": "...",
    "arguments": {...original params...},
    "inputResponses": {
        "llm_call": {
            "role": "assistant",
            "content": {"type": "text", "text": "The capital is Paris."},
            "model": "claude-3-sonnet-20240307",
            "stopReason": "endTurn"
        }
    },
    "requestState": "<exact copy>"
}
```

The server handler, on retry, verifies `requestState`, reads the LLM response from `inputResponses["llm_call"]`, and produces the final tool result. The handler maintains no in-memory state — `requestState` carries everything, and the retry stands alone. This is the same pattern as elicitation-style confirmation, just with a `sampling/createMessage` input request instead of an `elicitation/create`.

**4. Justification**

*Why dual-era:* A hard cutover from `2025-11-25` to `2026-07-28` would break all existing legacy clients on day one — every in-house integration, every third-party IDE plugin, every CI pipeline that shells out to an MCP client. Dual-era lets existing clients continue undisturbed while new clients adopt the modern wire format at their own pace. The deprecation policy's 12-month window — Roots, Sampling, and Logging are deprecated but remain functional and in-spec until at least `2027-07-28` — gives teams a clear timeline to migrate off legacy features. Business continuity demands this overlap; the alternative is a synchronized flag-day with every consumer, which is operationally impractical in any organization with more than two teams.

*Risks of dual era:* Serving both eras from the same endpoint increases code-path complexity — every shared handler must check era-appropriate behavior (MRTR vs. standalone requests, `resultType` presence, `_meta` validation). The legacy path's session management (`Mcp-Session-Id`, SSE GET streams) carries the stateful-load-balancer risk that stateless `2026-07-28` was designed to eliminate. A session-stuck request that lands on a different backend after a rolling deploy will fail. Mitigation: session-affinity routing (e.g., cookie-based stickiness) for legacy clients; or better, run two endpoints — `/mcp/v1` for legacy, `/mcp` for modern — and let the load balancer route based on the path or the presence of `MCP-Protocol-Version` in the request header. The spec allows both patterns.

*Deprecation timeline:* Announce the legacy path's deprecation internally on the same SEP-2596 timeline — minimum 12 months before removal. Start by cutting off new features on the legacy path (no new tool behaviors added there), migrate internal consumers first, and set a hard sunset date for the `/mcp/v1` endpoint. Monitor traffic to the legacy endpoint; when it reaches near-zero from known consumers, announce a 3-month final deprecation window. Per the compatibility matrix, legacy-only clients connecting to a modern-only server are the one combination that fails irrevocably, so the sunset must be coordinated with consumer teams — no silent removal.

**Grading:** 2.5 pts for era detection mechanics (correct signals, no false classification), 2.5 pts for legacy-path restriction (MUST NOT send standalone requests; MRTR embedding), 2.5 pts for the MRTR adaptation of sampling tool handlers (correct return shapes, requestState, retry structure), 2.5 pts for the justification (dual-era business case, risks, timeline, deprecation policy alignment).

**Lesson:** `seasons/season-02/lessons/02-12-versioning-errors-interoperability-sep-process.md` §Backward Compatibility; `02-04-connection-lifecycle-and-negotiation.md` §4.6 Era detection mechanics; `02-01-protocol-engineering-and-mcp-design-philosophy.md` §4.5 The SEP process.

---

*End of answer key.*
