# Answer Key — Season 02 Practical Assessment

**Project:** raw-mcp (`seasons/season-02/season-project/raw-mcp/`) · **Total:** 100 points · **Pass:** ≥ 80
**Lessons:** `seasons/season-02/lessons/02-05-tools.md`, `02-06-resources-and-resource-templates.md`, `02-09-client-features-sampling-roots-elicitation.md`

---

## Reference Solution Outline

### Part 1 — `concat_strings` (tool definition 20 + validation 20)

**Args model** (`schemas.py`):

```python
class ConcatStringsArgs(BaseModel):
    a: str = Field(..., description="First string")
    b: str = Field(..., description="Second string")

class ConcatStringsResult(BaseModel):
    result: str = Field(..., description="The concatenated string")
```

**Tool registration** (`server.py`, following the existing `ToolDefinition` pattern):

```python
ToolDefinition(
    name="concat_strings",
    description="Joins two text strings and returns the concatenated result.",
    inputSchema=ConcatStringsArgs.model_json_schema(),
    outputSchema=ConcatStringsResult.model_json_schema(),
)
```

**Handler:**

```python
async def _t_concat_strings(self, args: dict) -> CallToolResult:
    try:
        parsed = ConcatStringsArgs(**args)
    except ValidationError as exc:
        return self._error_result(f"Invalid arguments: {exc.errors()[0]['msg']}")
    joined = parsed.a + parsed.b
    return self._build_call_tool_result(
        structured={"result": joined},
        text=f"Concatenated: {joined}",
    )
```

**Message-level shapes.** Happy path — the response the client sees:

```json
{
  "jsonrpc": "2.0",
  "id": 7,
  "result": {
    "resultType": "complete",
    "content": [{"type": "text", "text": "Concatenated: helloworld"}],
    "structuredContent": {"result": "helloworld"},
    "isError": false
  }
}
```

Error path (missing or non-string argument — note: **no** `structuredContent`, and this is a *successful JSON-RPC response*, not a protocol error):

```json
{
  "jsonrpc": "2.0",
  "id": 8,
  "result": {
    "resultType": "complete",
    "content": [{"type": "text", "text": "Invalid arguments: Field required (missing 'b')"}],
    "isError": true
  }
}
```

**Key conformance points:** `resultType: "complete"` on every result; `isError: true` stays inside a normal `CallToolResult` (the JSON-RPC envelope is a success — the model must see the failure as a tool result, not a protocol error); `structuredContent` present only on success and conforming to `outputSchema`.

---

### Part 2 — `config://{section}` resource template + subscription (20)

**Template registration** (alongside the existing `ops://metrics/{host}`):

```python
ResourceTemplate(
    uriTemplate="config://{section}",
    name="Configuration section",
    description="Reads a configuration key by section name.",
    mimeType="text/plain",
)
```

**Backing store + read handler:**

```python
CONFIG_DATA = {"log_level": "info", "port": "8080"}

async def _h_read_resource(self, params):
    uri = params["uri"]
    if uri.startswith("config://"):
        section = uri.removeprefix("config://")
        if section not in CONFIG_DATA:
            return self._jsonrpc_error(-32602, f"Unknown config section: {section}")
        return ReadResourceResult(contents=[
            TextResourceContents(uri=uri, mimeType="text/plain",
                                 text=CONFIG_DATA[section])
        ])
    # ... existing ops:// handling ...
```

**`resources/templates/list`** must include the new template; **`resources/read`** for `config://port` returns `"8080"`; for `config://nonexistent` the server returns a JSON-RPC error:

```json
{
  "jsonrpc": "2.0",
  "id": 9,
  "error": {"code": -32602, "message": "Unknown config section: nonexistent"}
}
```

**Subscription flow** (message-level):

1. Client sends `subscriptions/listen` with a filter:

```json
{
  "jsonrpc": "2.0",
  "id": 20,
  "method": "subscriptions/listen",
  "params": {
    "_meta": { "io.modelcontextprotocol/protocolVersion": "2026-07-28",
               "io.modelcontextprotocol/clientCapabilities": {} },
    "notifications": { "resourceSubscriptions": ["config://port"] }
  }
}
```

2. Server acknowledges first (MUST be the first message for that subscription):

```json
{
  "jsonrpc": "2.0",
  "method": "notifications/subscriptions/acknowledged",
  "params": {
    "_meta": { "io.modelcontextprotocol/subscriptionId": 20 },
    "notifications": { "resourceSubscriptions": ["config://port"] }
  }
}
```

3. When the watched resource changes (triggered by the test hook), the server delivers:

```json
{
  "jsonrpc": "2.0",
  "method": "notifications/resources/updated",
  "params": {
    "_meta": { "io.modelcontextprotocol/subscriptionId": 20 },
    "uri": "config://port"
  }
}
```

**Key conformance points:** the acknowledgment MUST precede any notification for that subscription; every notification carries `io.modelcontextprotocol/subscriptionId` in `_meta` (the value is the JSON-RPC id of the `subscriptions/listen` request); unknown section → `-32602` (Invalid params), not `-32002` (changed by SEP-2164).

---

### Part 3 — `restart_service` MRTR flow (25)

**Args model:**

```python
class RestartServiceArgs(BaseModel):
    service_name: str = Field(..., description="Name of the service to restart")
    reason: str | None = Field(None, description="Reason for the restart")
```

**requestState construction** (HMAC-SHA256, base64 envelope):

```python
import base64, hashlib, hmac, json

def _make_request_state(self, service_name: str) -> str:
    payload = json.dumps({"service": service_name}).encode()
    mac = hmac.new(self._state_secret, payload, hashlib.sha256).digest()
    blob = json.dumps({
        "payload": base64.b64encode(payload).decode(),
        "mac": base64.b64encode(mac).decode(),
    }).encode()
    return base64.b64encode(blob).decode()

def _verify_request_state(self, state: str) -> str | None:
    try:
        blob = json.loads(base64.b64decode(state))
        payload = base64.b64decode(blob["payload"])
        expected = hmac.new(self._state_secret, payload, hashlib.sha256).digest()
        if not hmac.compare_digest(base64.b64encode(expected).decode(), blob["mac"]):
            return None
        return json.loads(payload)["service"]
    except Exception:
        return None
```

**Handler — first call (no `inputResponses`):**

```python
async def _t_restart_service(self, args: dict, params: dict) -> CallToolResult | InputRequiredResult:
    parsed = RestartServiceArgs(**args)          # ValidationError → isError path
    if "inputResponses" not in params:
        return InputRequiredResult(
            resultType="input_required",
            inputRequests={
                "confirm": {
                    "method": "elicitation/create",
                    "params": {
                        "mode": "form",
                        "message": f"Confirm simulated restart of '{parsed.service_name}'?",
                        "requestedSchema": {
                            "type": "object",
                            "properties": {"confirmed": {"type": "boolean"}},
                            "required": ["confirmed"],
                        },
                    },
                }
            },
            requestState=self._make_request_state(parsed.service_name),
        )
    # ... retry path below ...
```

**Message-level `InputRequiredResult` (what the client sees):**

```json
{
  "jsonrpc": "2.0",
  "id": 11,
  "result": {
    "resultType": "input_required",
    "inputRequests": {
      "confirm": {
        "method": "elicitation/create",
        "params": {
          "mode": "form",
          "message": "Confirm simulated restart of 'payments'?",
          "requestedSchema": {
            "type": "object",
            "properties": {"confirmed": {"type": "boolean"}},
            "required": ["confirmed"]
          }
        }
      }
    },
    "requestState": "ZXlKelpXNWtiR2N..."
  }
}
```

**Retry path (params contain `inputResponses`):**

```python
    state = params.get("requestState")
    if state is None or (service := self._verify_request_state(state)) is None:
        return self._error_result("Invalid or tampered requestState; refusing to proceed.")
    resp = params["inputResponses"].get("confirm", {})
    if resp.get("action") == "accept" and resp.get("content", {}).get("confirmed") is True:
        reason = parsed.reason or "unspecified"
        return self._build_call_tool_result(
            structured={"service": service, "status": "restarted", "reason": reason},
            text=f"Simulated restart of '{service}' completed (reason: {reason}). "
                 "No real process was affected.",
        )
    return self._error_result(
        f"Restart of '{service}' declined by user "
        f"(action: {resp.get('action', 'missing')}).")
```

**Message-level retry (client → server; note the new id and the echoed `requestState`):**

```json
{
  "jsonrpc": "2.0",
  "id": 12,
  "method": "tools/call",
  "params": {
    "name": "restart_service",
    "arguments": {"service_name": "payments", "reason": "config change"},
    "inputResponses": {
      "confirm": {"action": "accept", "content": {"confirmed": true}}
    },
    "requestState": "ZXlKelpXNWtiR2N...",
    "_meta": { "io.modelcontextprotocol/protocolVersion": "2026-07-28",
               "io.modelcontextprotocol/clientCapabilities": {} }
  }
}
```

Final result:

```json
{
  "jsonrpc": "2.0",
  "id": 12,
  "result": {
    "resultType": "complete",
    "content": [{"type": "text",
                 "text": "Simulated restart of 'payments' completed (reason: config change). No real process was affected."}],
    "structuredContent": {"service": "payments", "status": "restarted", "reason": "config change"},
    "isError": false
  }
}
```

**Key conformance points:** the retry is a *new* request with a new JSON-RPC id carrying the original `name`/`arguments` plus `inputResponses` (keyed by the server's key `"confirm"`) and the exact `requestState`; the server treats `requestState` as attacker-controlled and verifies integrity before use (`hmac.compare_digest`, not `==`); decline/cancel/unconfirmed → `isError: true` (still a successful JSON-RPC response); the simulation performs no real process action.

---

## Test Outline (Part 4)

```python
# tests/test_practical_season02.py  (extends the existing suite)

async def test_concat_happy(pair):
    res = await pair.client.call_tool("concat_strings", {"a": "hello", "b": "world"})
    assert res.result.resultType == "complete"
    assert res.result.isError is False
    assert res.result.structuredContent == {"result": "helloworld"}

async def test_concat_missing_arg(pair):
    res = await pair.client.call_tool("concat_strings", {"a": "hello"})
    assert res.result.isError is True
    assert res.result.structuredContent is None

async def test_concat_wrong_type(pair):
    res = await pair.client.call_tool("concat_strings", {"a": 42, "b": "x"})
    assert res.result.isError is True

async def test_config_template_listed(pair):
    res = await pair.client.request("resources/templates/list", {})
    assert any(t.uriTemplate == "config://{section}" for t in res.result.resourceTemplates)

async def test_config_read_known_and_unknown(pair):
    res = await pair.client.request("resources/read", {"uri": "config://port"})
    assert res.result.contents[0].text == "8080"
    err = await pair.client.request("resources/read", {"uri": "config://nope"})
    assert err.error.code == -32602

async def test_config_subscription_notification(pair):
    sub = await pair.client.listen({"resourceSubscriptions": ["config://port"]})
    assert sub.acknowledged                       # acknowledgment first
    await pair.server.trigger_config_change("port")   # test hook
    note = await pair.client.next_notification()
    assert note.method == "notifications/resources/updated"
    assert note.params["_meta"]["io.modelcontextprotocol/subscriptionId"] == sub.id
    assert note.params["uri"] == "config://port"

async def test_restart_initial_input_required(pair):
    res = await pair.client.call_tool("restart_service",
                                      {"service_name": "payments"})
    assert res.result.resultType == "input_required"
    assert "confirm" in res.result.inputRequests
    req = res.result.inputRequests["confirm"]
    assert req["method"] == "elicitation/create"
    assert req["params"]["requestedSchema"]["properties"]["confirmed"]["type"] == "boolean"
    assert res.result.requestState

async def test_restart_accept(pair):
    first = await pair.client.call_tool("restart_service",
                                        {"service_name": "payments", "reason": "test"})
    res = await pair.client.retry_with_input(first, {"confirm": {"action": "accept",
                                                                 "content": {"confirmed": True}}})
    assert res.result.resultType == "complete"
    assert res.result.isError is False
    assert "payments" in res.result.content[0].text

async def test_restart_decline(pair):
    first = await pair.client.call_tool("restart_service", {"service_name": "payments"})
    res = await pair.client.retry_with_input(first, {"confirm": {"action": "decline"}})
    assert res.result.isError is True

async def test_restart_tampered_state(pair):
    first = await pair.client.call_tool("restart_service", {"service_name": "payments"})
    forged = base64.b64encode(b"tampered").decode()
    res = await pair.client.request("tools/call", {
        "name": "restart_service",
        "arguments": {"service_name": "payments"},
        "inputResponses": {"confirm": {"action": "accept", "content": {"confirmed": True}}},
        "requestState": forged,
    })
    assert res.result.isError is True
```

---

## Grading Checklist (100 points)

### Part 1 — `concat_strings` (40 points)

| Criterion | Max | Detail |
|---|---|---|
| Tool definition — schemas | 8 | `inputSchema` (both required, typed), `outputSchema` exactly `{"type": "object", "properties": {"result": {"type": "string"}}}` (or equivalent), pydantic models. |
| Tool definition — description & registration | 6 | Useful `description`; appears in `tools/list` output. |
| Tool definition — conformance | 6 | `resultType: "complete"` on results; `isError` field present; `structuredContent` only on success. |
| Validation — happy path | 6 | Correct concatenation; `structuredContent.result` matches; `content` text present. |
| Validation — missing argument | 6 | `isError: true`, informative message, no `structuredContent`; still a successful JSON-RPC response (not a protocol error). |
| Validation — wrong type | 8 | Non-string argument → `isError: true` (validation before any processing). |

### Part 2 — Resource template + subscription (20 points)

| Criterion | Max | Detail |
|---|---|---|
| Template registration | 5 | `config://{section}` in `resources/templates/list` with name/description/mimeType. |
| `resources/read` — known section | 4 | Correct text content (`"info"` / `"8080"`), `text/plain`. |
| `resources/read` — unknown section | 3 | `-32602` JSON-RPC error (not `-32002`). |
| Subscription — acknowledgment | 4 | `notifications/subscriptions/acknowledged` first, with correct `subscriptionId`. |
| Subscription — update delivery | 4 | `notifications/resources/updated` on the listen stream with `subscriptionId` in `_meta` and the correct `uri`. |

### Part 3 — `restart_service` MRTR (25 points)

| Criterion | Max | Detail |
|---|---|---|
| `InputRequiredResult` shape | 8 | `resultType: "input_required"`; `inputRequests.confirm` is an `elicitation/create` form with boolean `confirmed` schema; `requestState` present. |
| `requestState` integrity | 10 | HMAC-SHA256 construction with server secret; `hmac.compare_digest` verification; tampered/missing state rejected with `isError: true`; payload includes the service name. |
| Retry semantics | 7 | Accept + `confirmed: true` → final `complete` result (simulation only); decline/cancel/false → `isError: true`; retry carries original `name`/`arguments` + `inputResponses` keyed `"confirm"` + exact `requestState`. |

### Part 4 — Tests + documentation (15 points)

| Criterion | Max | Detail |
|---|---|---|
| `concat_strings` tests | 4 | Happy, missing-arg, wrong-type. |
| `config://{section}` tests | 3 | Template listed; known read; unknown read `-32602`; subscription + update notification. |
| `restart_service` tests | 3 | Initial `input_required` shape; accept; decline; tampered state. |
| Offline & in-memory | — | All tests use `InMemoryTransport`; zero network. (Required — no points if violated.) |
| README update | 5 | Short section per addition: what it does, args/shape, one example transcript. |

**Total: 100 points. Pass ≥ 80.**

---

## Common failure modes (deduct within the rows above)

- Returning a JSON-RPC error instead of `isError: true` for tool-argument failures (protocol error vs. tool execution error confusion).
- Omitting `resultType` on any result.
- `structuredContent` present on error results.
- Echoing a modified `requestState` in tests (the client must copy it verbatim).
- Comparing HMACs with `==` instead of `hmac.compare_digest`.
- Delivering `notifications/resources/updated` before the acknowledgment, or without `subscriptionId` in `_meta`.
- Using `-32002` for unknown config sections (that code was replaced by `-32602` in SEP-2164).
- Tests that require network or a running server (violates the offline constraint).

**Lesson pointers:** `seasons/season-02/lessons/02-05-tools.md` §4.3–4.5; `02-06-resources-and-resource-templates.md` §4.5–4.6; `02-09-client-features-sampling-roots-elicitation.md` §4.2, §4.5.
