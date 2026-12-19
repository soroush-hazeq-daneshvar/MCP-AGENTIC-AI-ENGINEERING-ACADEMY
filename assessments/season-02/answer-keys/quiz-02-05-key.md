# Answer Key — Quiz 02-05

**Chapter:** 02-05 Tools · **Total:** 100 points · **Pass:** ≥ 80
**Lesson:** `seasons/season-02/lessons/02-05-tools.md`

---

## Section A — Multiple Choice (5 points each)

### Q1 — Correct: D

**Why:** The `Tool` interface requires only `name` (unique identifier) and `inputSchema` (a JSON Schema object, MUST be valid and not null, `type: "object"` at the root). `title`, `description`, `outputSchema`, `annotations`, and `icons` are all optional. **Trap:** A makes `description` required (it's optional — useful for LLM understanding, but not mandatory). C and B add optional fields to the required set. **Lesson:** `seasons/season-02/lessons/02-05-tools.md` §Tool Definition Fields; `server__tools.mdx` §Data Types → Tool.

### Q2 — Correct: A

**Why:** The pagination spec says clients SHOULD treat a missing `nextCursor` as the end of results, and clients MUST treat cursors as opaque tokens — no parsing, no assumptions about format, no determinations based on the value other than whether a non-null value was provided (an empty string is a valid cursor). **Trap:** B violates the opacity rule. C invents a sorting requirement and gets the empty-string rule exactly backwards. D contradicts the pagination model. **Lesson:** `seasons/season-02/lessons/02-05-tools.md` §Listing Tools and Pagination; `server__utilities__pagination.mdx` §Implementation Guidelines.

### Q3 — Correct: B

**Why:** The schema itself states: "all properties in `ToolAnnotations` are **hints**. They are not guaranteed to provide a faithful description of tool behavior... Clients should never make tool use decisions based on `ToolAnnotations` received from untrusted servers," and the spec's trust & safety section requires clients to consider tool annotations untrusted unless they come from trusted servers. **Trap:** A is the exact misconception the spec warns about — annotations are self-reported claims by the server author, not verified guarantees. C invents a validation mechanism. D is wrong: `annotations` is optional, and omitting it just means the client falls back to defaults. **Lesson:** `seasons/season-02/lessons/02-05-tools.md` §Annotations Are Hints; `schema.ts` (ToolAnnotations doc comment), `server__tools.mdx` §Data Types → Tool.

### Q4 — Correct: C

**Why:** Tool execution errors — API failures, input validation errors, business logic errors — are reported in tool *results* with `isError: true` and actionable content. The spec explicitly says clients SHOULD provide tool execution errors to language models to enable self-correction. The failure is inside the tool's execution, not a malformed request: the JSON-RPC layer succeeded. **Trap:** A/B turn an execution failure into a protocol error; the spec classifies protocol errors as issues "models are less likely to be able to fix," which is precisely wrong for a retryable upstream failure. D is not an error-reporting mechanism at all. **Lesson:** `seasons/season-02/lessons/02-05-tools.md` §Error Handling — Two Mechanisms; `server__tools.mdx` §Error Handling.

### Q5 — Correct: A

**Why:** In 2026-07-28, list-changed notifications are delivered on the `subscriptions/listen` stream the client explicitly opened with `toolsListChanged: true`, and the notification is tagged with `io.modelcontextprotocol/subscriptionId`. The server SHOULD send it when the list changes. **Trap:** B describes the pre-2026-07-28 world of broadcast notifications; in 2026-07-28 the client must opt in. C/D invent push mechanisms and messages that don't exist (`notifications/initialized` was part of the removed legacy handshake). **Lesson:** `seasons/season-02/lessons/02-05-tools.md` §List Changed; `server__tools.mdx` §List Changed Notification.

### Q6 — Correct: D

**Why:** SEP-2106 loosened the constraints: `structuredContent` can be any JSON value — object, array, string, number, boolean, or null — that conforms to the tool's `outputSchema` if one is defined, and `inputSchema`/`outputSchema` may use any JSON Schema 2020-12 keywords (the spec even shows an array-output example, `list_users`). **Trap:** A restates the old, tighter constraint. C is wrong — `outputSchema` is exactly what validates `structuredContent`. B is wrong — a tool returning structured content SHOULD also return the serialized JSON in a TextContent block for backwards compatibility; `content` is not forbidden. **Lesson:** `seasons/season-02/lessons/02-05-tools.md` §Structured Content and SEP-2106; `changelog.mdx` (2026-07-28 minor changes, SEP-2106), `server__tools.mdx` §Structured Content / §Output Schema.

---

## Section B — Short Answer (15 points each)

### Q7 — Reference answer

- `name` (required): unique identifier for the tool, scoped to one server; SHOULD be 1–128 chars, case-sensitive, using only letters, digits, `_`, `-`, `.`.
- `title` (optional): human-readable display name; display precedence is `title`, then `annotations.title`, then `name`.
- `description` (optional): human-readable description of functionality — effectively a hint the client can use to improve the LLM's understanding of the tool.
- `inputSchema` (required): JSON Schema defining expected parameters; tool arguments are always JSON objects, so `type: "object"` is required at the root; defaults to 2020-12 when no `$schema` is present; MUST be a valid JSON Schema object, not null.
- `outputSchema` (optional): JSON Schema defining the expected structure of `structuredContent`; if provided, servers MUST return structured results conforming to it, and clients SHOULD validate against it.
- `annotations` (optional): untrusted hints about tool behavior (`title`, `readOnlyHint`, `destructiveHint`, `idempotentHint`, `openWorldHint`).

For a no-parameter tool, the recommended `inputSchema` is `{"type": "object", "additionalProperties": false}` — it explicitly accepts only the empty object, so the schema rejects any spurious arguments a model might invent. (`{"type": "object"}` is also valid but accepts any object, including ones with properties.)

**Grading guide:** 8 pts for field purposes + required/optional flags (roughly 1 pt per field), 4 pts for the no-param schema, 3 pts for the why (rejects non-empty input).
**Common traps:** making `description` or `title` required; recommending `{}` or `null` as the no-param schema (null is explicitly invalid; `{}` lacks `type`).
**Lesson:** §Tool Definition Fields.

### Q8 — Reference answer

**Protocol errors** indicate problems with the request structure itself — unknown tool, malformed request (fails the `CallToolRequest` schema), server errors. They are returned as standard JSON-RPC error objects (e.g., `-32602` for an unknown tool). Models are less likely to be able to fix these.

**Tool execution errors** contain actionable feedback for self-correction — API failures, input validation errors (bad date format, out-of-range value), business logic errors. They are reported inside a *successful* JSON-RPC result with `isError: true` and content describing what went wrong.

Example protocol error: `tools/call` for a tool name not in `tools/list` → JSON-RPC error `-32602 "Unknown tool: ..."`. Example execution error: a `get_weather` tool called with an unsupported city → result with `isError: true` and text explaining which cities are supported.

Clients SHOULD provide tool execution errors to the LLM so it can adjust arguments and retry; clients MAY provide protocol errors to the LLM, but recovery is less likely.

The distinction matters in a model-driven loop: the LLM can read an execution error's content and try different arguments ("Oslo not supported, try Tokyo"), whereas a protocol error means the *conversation with the tool is malformed* — retrying the same shape will fail the same way, so the fix belongs to the client or developer, not the model.

**Grading guide:** 5 pts per mechanism definition + example, 3 pts for the SHOULD rule, 2 pts for the loop rationale.
**Common traps:** putting both under "errors" without distinguishing JSON-RPC error vs. `isError` result; claiming clients MUST pass protocol errors to the LLM (spec says MAY); missing the "model can self-correct" rationale.
**Lesson:** §Error Handling — Two Mechanisms.

### Q9 — Reference answer

The reasoning is wrong because `readOnlyHint` is a *hint*, not a guarantee. The schema states all `ToolAnnotations` properties are hints that "are not guaranteed to provide a faithful description of tool behavior," and the spec's trust & safety material says clients MUST consider tool annotations untrusted unless they come from trusted servers — so a hostile or buggy server can declare `readOnlyHint: true` on a destructive tool and the client would have no protocol-level protection. The spec also says there SHOULD always be a human in the loop with the ability to deny tool invocations. Basing a *skip-confirmation* policy on an unverified server claim inverts the trust model: it lets the server author decide your consent policy.

Defaults when omitted: `readOnlyHint: false`, `destructiveHint: true`, `idempotentHint: false`, `openWorldHint: true`. (Note `destructiveHint`, `idempotentHint` are meaningful only when `readOnlyHint == false`.)

**Grading guide:** 6 pts for why the reasoning is wrong (hints ≠ guarantees + untrusted-server rule), 4 pts for the human-in-the-loop / consent consequence, 5 pts for all four defaults.
**Common traps:** giving the right conclusion but inventing defaults; forgetting that "untrusted" is about the *server*, not the network.
**Lesson:** §Annotations Are Hints; `schema.ts` (ToolAnnotations), `server__tools.mdx` §User Interaction Model.

---

## Section C — Code Comprehension (25 points)

### Q10 — Reference answer

**(a)** Exact responses:

1. `call_tool(1, "get_weather", {"city": "Tokyo"})` — `"tokyo"` is in `CITIES`, so:
```json
{"jsonrpc": "2.0", "id": 1,
 "result": {"content": [{"type": "text", "text": "Weather in Tokyo: 17C rain"}],
            "isError": false}}
```
2. `call_tool(2, "get_weather", {"city": "Oslo"})` — `"oslo"` not in `CITIES`:
```json
{"jsonrpc": "2.0", "id": 2,
 "result": {"content": [{"type": "text", "text": "Unknown city 'Oslo'. Supported: berlin, nairobi, tokyo."}],
            "isError": true}}
```
3. `call_tool(3, "delete_file", {"path": "/etc/hosts"})` — unknown tool:
```json
{"jsonrpc": "2.0", "id": 3,
 "error": {"code": -32602, "message": "Unknown tool: delete_file"}}
```

**(b)** Call 2 is a **tool execution error** — an input validation failure reported inside a successful JSON-RPC result with `isError: true`. Call 3 is a **protocol error** — an unknown tool returned as a standard JSON-RPC error (`-32602`). The client SHOULD pass call 2's content to the LLM so it can self-correct (the message even lists the supported cities); protocol errors are less likely to be fixable by the model, and clients MAY pass them along.

**(c)** The `tool_result` helper omits `resultType`. Revision 2026-07-28 requires every result to include `resultType` (`"complete"` for ordinary results). Fix:

```python
"result": {"resultType": "complete",
           "content": [{"type": "text", "text": text}],
           "isError": is_error}
```

(Clients must treat an absent `resultType` as `"complete"` only for *earlier-protocol* servers; a 2026-07-28 server MUST emit the field.)

**Grading guide:** 10 pts for (a) — 3–4 pts per response (shapes and values must match; the exact wording of the message matters less than structure: result-with-isError for 1 and 2, error-with--32602 for 3); 8 pts for (b) — correct classification of both + the SHOULD rule; 7 pts for (c) — `resultType`, the requirement, and the fix.
**Common traps:** (a) forgetting `isError: false` on the success result (the helper always emits the key — trace the code); classifying call 2 as a protocol error because "the city is invalid" (validation failures are execution errors per the spec's own example); (c) fixing `content` or `isError` instead of spotting the missing `resultType`.
**Lesson:** §Error Handling — Two Mechanisms; §Tool Results; `server__tools.mdx` §Error Handling, `basic__index.mdx` §Responses (ResultType).

---
*End of answer key.*
