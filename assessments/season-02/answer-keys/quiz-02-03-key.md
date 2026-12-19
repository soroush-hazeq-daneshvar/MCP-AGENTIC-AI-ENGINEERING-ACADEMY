# Answer Key — Quiz 02-03

**Chapter:** 02-03 MCP Messages · **Total:** 100 points · **Pass:** ≥ 80
**Lesson:** `seasons/season-02/lessons/02-03-mcp-messages.md`

---

## Section A — Multiple Choice (5 points each)

### Q1 — Correct: B

**Why:** MCP method names follow a `domain/method` namespacing convention: `tools/call`, `tools/list`, `resources/read`, `resources/templates/list`, `prompts/get`, `server/discover`, and notifications use the `notifications/` prefix (e.g., `notifications/tools/list_changed`, `notifications/resources/updated`). **Trap:** A is a camelCase RPC-style name (wrong convention); C uses a dot instead of the slash; D is an HTTP-style method/verb, which has nothing to do with MCP's method strings. **Lesson:** `seasons/season-02/lessons/02-03-mcp-messages.md` §Method Namespacing; `schema.ts` (method literal types like "tools/call").

### Q2 — Correct: C

**Why:** In MCP, `params` (when present) is always an object with named keys. The TypeScript schema defines `params?: { [key: string]: any }` — there is no positional form. All MCP requests use named parameters (`name`, `arguments`, `cursor`, `uri`, etc.). **Trap:** B is the most common wrong answer — people assume MCP inherits JSON-RPC 2.0 wholesale, but MCP constrains `params` to the object form. A's performance argument is not the reason and is not a spec rationale. D invents an asymmetry that doesn't exist. **Lesson:** `seasons/season-02/lessons/02-03-mcp-messages.md` §Named Parameters Only; `schema.ts` (Request/RequestParams types).

### Q3 — Correct: D

**Why:** Per the 2026-07-28 spec, `io.modelcontextprotocol/protocolVersion` (string) and `io.modelcontextprotocol/clientCapabilities` (object) are REQUIRED on every request. `io.modelcontextprotocol/clientInfo` is optional — the spec says clients **SHOULD** include it unless specifically configured not to. **Trap:** A includes `clientInfo` as required (it's SHOULD, not MUST); C drops `protocolVersion` which is required; B is wrong — the schema makes `_meta` required on request params in 2026-07-28. **Lesson:** `seasons/season-02/lessons/02-03-mcp-messages.md` §_meta on Requests; `basic__index.mdx` §_meta (Per-request protocol fields table).

### Q4 — Correct: B

**Why:** The spec says: "For backward compatibility with servers implementing earlier protocol versions, which do not include `resultType`, clients **MUST** treat an absent `resultType` as `"complete"`." **Trap:** A ignores the explicit backward-compatibility rule. C is wrong — `"input_required"` requires an explicit `resultType` field. D makes no sense: the server's version is fixed; retrying with a newer version won't add `resultType` to old-server results and the client has no mechanism to force an upgrade. **Lesson:** `seasons/season-02/lessons/02-03-mcp-messages.md` §ResultType; `basic__index.mdx` §Responses (ResultType).

### Q5 — Correct: C

**Why:** Batching was removed from MCP in the `2025-06-18` revision. A JSON array of request objects is not a valid MCP message in any revision since then. Each request must be sent individually, correlated by its own `id`. **Trap:** A describes pre-2025-06-18 behavior. B invents a transport-specific exception that does not exist. D adds a nonsense condition (ids must be unique per in-flight request, not shared). **Lesson:** `seasons/season-02/lessons/02-03-mcp-messages.md` §Batching Removed; `changelog.mdx` (2025-06-18: batching REMOVED).

### Q6 — Correct: D

**Why:** The 2026-07-28 allocation policy says new error codes for purposes not defined by the specification **SHOULD** be allocated outside the JSON-RPC reserved range (`-32768` to `-32000`); the remainder of the integer space is available for application-defined errors. **Trap:** A — the `-32000` to `-32019` sub-range is *legacy*: new codes MUST NOT be allocated there, and new implementations SHOULD NOT use codes from it at all. B — the `-32020` to `-32099` sub-range is reserved exclusively for the MCP specification; implementations MUST NOT emit codes from it that the spec doesn't define. C is a half-truth: JSON-RPC 2.0 reserves `-32000` to `-32099` for "implementation-defined server errors," but MCP's 2026-07-28 policy partitions that range and pushes new application codes outside it. **Lesson:** `seasons/season-02/lessons/02-03-mcp-messages.md` §Error Code Allocation Policy; `basic__index.mdx` §Error Codes.

---

## Section B — Short Answer (15 points each)

### Q7 — Reference answer

**Method namespacing** groups related operations under a domain prefix (`tools/`, `resources/`, `prompts/`, `server/`, `notifications/`), so the method name itself tells you which feature family an operation belongs to and where its schema is defined. It also keeps notification method names distinct from request method names (`notifications/cancelled` vs. a hypothetical `cancelled` request). This makes dispatch, validation, and extension-growth straightforward — new methods extend a domain without colliding with unrelated ones.

**Named parameters** mean each method's parameters are a JSON object with fixed, documented keys (`name`, `arguments`, `uri`, `cursor`). This is self-describing on the wire, evolvable (adding an optional key is backward compatible), and less fragile than positional coupling.

If a client sends positional (array) `params` — e.g., `"params": ["get_weather", {"location": "NYC"}]` — the server will not find the named keys it expects (`params.name`, `params.arguments` are absent). The request fails schema validation against the `CallToolRequest` schema and the server rejects it as a protocol error with `-32602` (Invalid params): a malformed request that doesn't satisfy the method's parameter schema.

**Grading guide:** 6 pts for the namespacing rationale, 5 pts for named-params rationale, 4 pts for the positional-params consequence (-32602 with the mechanism).
**Common traps:** claiming MCP supports both param forms; blaming the serialization layer rather than schema validation for the rejection; describing namespacing as "just style" without the extension/collision argument.
**Lesson:** §Method Namespacing; §Named Parameters Only.

### Q8 — Reference answer

`_meta` is a dedicated field for protocol-level metadata attached to params (requests/notifications) and results, letting clients and servers carry information that is orthogonal to a method's business parameters.

**Key naming rules:** valid keys are an optional prefix plus a name. The prefix, if present, is dot-separated labels followed by a slash (e.g., `io.modelcontextprotocol/`); implementations SHOULD use reverse-DNS notation. Any prefix whose second label is `modelcontextprotocol` or `mcp` is reserved for MCP use (e.g., `io.modelcontextprotocol/`, `dev.mcp/`); third-party code must not use those. `traceparent`/`tracestate`/`baggage` are reserved as an exception for OpenTelemetry trace context.

**Per-request fields (2026-07-28):** every request's `_meta` MUST include `io.modelcontextprotocol/protocolVersion` (string) and `io.modelcontextprotocol/clientCapabilities` (object). `io.modelcontextprotocol/clientInfo` is optional — clients SHOULD include it on every request unless configured otherwise. Servers SHOULD include `io.modelcontextprotocol/serverInfo` in every result's `_meta`.

**Missing required field:** the request is malformed; the server MUST reject it with JSON-RPC error code `-32602` (Invalid params). Over HTTP, the response status MUST be `400 Bad Request`.

**Grading guide:** 4 pts for what `_meta` is for, 5 pts for naming rules incl. reserved prefixes, 4 pts for the required/optional per-request fields, 2 pts for -32602 (+400 on HTTP).
**Common traps:** claiming `clientInfo` is required (it's SHOULD); saying reserved prefixes are only `io.modelcontextprotocol/` (any prefix whose second label is `modelcontextprotocol` or `mcp` is reserved); forgetting the HTTP 400 mapping.
**Lesson:** §_meta on Requests; `basic__index.mdx` §_meta.

### Q9 — Reference answer

**(a) Standard JSON-RPC codes used by MCP:**
- `-32700` — Parse error: the incoming bytes are not valid JSON.
- `-32600` — Invalid request: the JSON is valid but not a valid JSON-RPC message (e.g., wrong structure).
- `-32601` — Method not found: the method name is not known to the receiver.
- `-32602` — Invalid params: the params are missing required fields or malformed (also MCP's code for missing required `_meta` fields).
- `-32603` — Internal error: server-side internal failures.

**(b) MCP partition of `-32000` to `-32099`:**
- `-32000` to `-32019` — **legacy**: allocated by implementations before the policy existed; new codes MUST NOT be allocated there; receivers MUST NOT assume any specific meaning (except `-32002`, see below).
- `-32020` to `-32099` — **reserved for the MCP specification**: defined exclusively by the spec. Spec-defined codes include `-32020` (HeaderMismatch), `-32021` (MissingRequiredClientCapability), and `-32022` (UnsupportedProtocolVersion).
- Legacy code still accepted: `-32002` was "resource not found" in 2025-11-25 and earlier; in 2026-07-28 resource-not-found is `-32602`, and clients SHOULD still accept `-32002` from older servers.

**Grading guide:** 6 pts for the five -327xx/-326xx codes with triggers (1+ pts each), 9 pts for the partition (sub-ranges + at least two spec codes + one legacy code clients still accept).
**Common traps:** confusing -32600 and -32601; claiming -32002 is still the resource-not-found code (it's -32602 now, -32002 is a compatibility accept); claiming new implementations may allocate codes in -32000..-32019 (they MUST NOT).
**Lesson:** §Error Taxonomy; §Error Code Allocation Policy; `basic__index.mdx` §Error Codes.

---

## Section C — Code Comprehension (25 points)

### Q10 — Reference answer

**(a)** The exact output:

```
notification: notifications/cancelled - no reply
result response: complete - id 7
result response: input_required - id 8
error response: -32022 - id 9
```

Trace: message 1 has no `id` → notification branch. Message 2 has `id` but no `method` and no `error` → result branch; `result` has no `resultType`, so `.get("resultType", "complete")` yields `"complete"`. Message 3 → result branch with `resultType` of `"input_required"`. Message 4 has `error` → error branch with code `-32022`.

**(b)** The rule is: "For backward compatibility with servers implementing earlier protocol versions, which do not include `resultType`, clients **MUST** treat an absent `resultType` as `"complete`." Servers implementing 2026-07-28 MUST include `resultType`, but earlier servers don't — a client that raised an error on a missing `resultType` would break against every pre-2026-07-28 server, violating the compatibility rule. The `.get(..., "complete")` default implements exactly that rule.

**(c)** Per the 2026-07-28 specification, a JSON array of request objects is not a valid MCP message — batching was removed in the 2025-06-18 revision. The dispatcher should treat the array as an invalid/malformed message, not iterate it. The developer must fix the sender to frame each request as its own message. (At the dispatcher level: reject/log the message; the wire contract is one message per frame.)

**Grading guide:** 10 pts for (a) — all four lines exactly right (partial credit: 2.5 pts per correct line); 8 pts for (b) — names the MUST rule and the pre-2026-07-28-server consequence; 7 pts for (c) — invalid message / batching removed in 2025-06-18, and correct handling (reject, don't iterate).
**Common traps:** (a) printing "result response: None" (forgetting the default) or misordering the branches; (b) describing the default as merely "defensive coding" without citing the backward-compatibility rule; (c) answering "process each element" — that would silently re-implement removed batching.
**Lesson:** §ResultType; §Batching Removed; §Message Classification (request vs. notification vs. response); `basic__index.mdx` §Responses (ResultType), `changelog.mdx` (2025-06-18).

---
*End of answer key.*
