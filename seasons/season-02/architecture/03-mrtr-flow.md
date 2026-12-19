# Architecture 03 — Multi Round-Trip Requests (MRTR)

> Season 02 architecture reference · Introduced in revision **`2026-07-28`** (SEP-2322) · Companion lesson: 02-09
> MRTR is the mechanism behind every "server asks the client for something" flow: elicitation, sampling, roots. It replaced server-initiated requests outright.

---

## 1. The problem

A server processing `tools/call` often needs something only the client side can provide: a confirmation from the user (elicitation), an LLM completion (sampling), or the client's workspace roots. The request cannot complete without it.

**The legacy answer (≤ `2025-11-25`):** the server sends its *own* JSON-RPC request (`elicitation/create`, `sampling/createMessage`, `roots/list`) to the client, over the same connection, and waits for the response. This inverts the protocol's direction mid-flight.

**Why it had to go.** Server-initiated requests require the *same* server instance (or a shared storage layer across instances) to still be holding the in-flight request when the client's answer arrives. That breaks stateless horizontal scaling and forces stateful load balancing — exactly the operational cost the `2026-07-28` lifecycle revision eliminated. The MRTR pattern, per the specification, "provides a standardized way to handle these server-requests without requiring a shared storage layer across server instances or requiring stateful load balancing."

The specification is blunt about the break (Specification — *Multi Round-Trip Requests*, revision `2026-07-28`):

> "Servers **MUST** send server-to-client requests (such as `roots/list`, `sampling/createMessage`, or `elicitation/create`) using the MRTR pattern. The previous pattern of server-initiated requests is no longer supported. This is a breaking change."

---

## 2. The pattern in four steps

1. The client sends an initial request with the parameters needed to perform the operation.
2. The server determines that additional information is required and responds requesting more information.
3. The client gathers the requested information from the user or other sources, then **retries the original request**, including the additional information.
4. The server determines it has enough to complete the operation and responds with the final result.

The retry is a **completely independent request**: the server processing it needs no information beyond what is directly present in the retry. Any server-side context the first attempt accumulated is encoded in the opaque `requestState` string, which the client echoes back.

```text
Client                                        Server
  │  tools/call (id: 1, params)                 │
  │ ──────────────────────────────────────────► │
  │                                            │  needs more info…
  │  ◄──── InputRequiredResult (id: 1) ──────── │
  │       resultType: "input_required"          │
  │       inputRequests: { … }                  │
  │       requestState: "…"                     │
  │                                            │
  │  [ initial request TERMINATED ]             │
  │                                            │
  │  gather input (user / LLM / config)         │
  │                                            │
  │  tools/call (id: 2, params,                │
  │              inputResponses, requestState)  │
  │ ──────────────────────────────────────────► │
  │                                            │  reconstitute state,
  │                                            │  complete execution
  │  ◄──── CallToolResult (id: 2) ───────────── │
```

```mermaid
sequenceDiagram
    participant C as Client
    participant S as Server
    C->>S: tools/call (id: 1, request params)
    note over S: needs more info to process
    S-->>C: InputRequiredResult (id: 1, inputRequests, requestState)
    note over C,S: initial request terminated
    note over C: gather input, retry original request
    C->>S: tools/call (id: 2, params + inputResponses + requestState)
    note over S: reconstitute state, complete execution
    S-->>C: Result (id: 2, CallToolResult)
```

---

## 3. Core types

### 3.1 `InputRequiredResult`

A result with `resultType: "input_required"`. Two optional fields, with a hard rule — **at least one of `inputRequests` or `requestState` MUST be present** in every `InputRequiredResult`:

- **`inputRequests`** — a map of server→client requests. Keys are server-assigned string identifiers, unique within the scope of the request; values are request objects: an `ElicitRequest`, a `CreateMessageRequest`, or a `ListRootsRequest`.
- **`requestState`** — an opaque string meaningful only to the server. Clients **MUST NOT** inspect, parse, modify, or make assumptions about its contents. Servers may encode it any way they like (base64 JSON, encrypted JWT, serialized binary).

```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "result": {
    "resultType": "input_required",
    "inputRequests": {
      "github_login": {
        "method": "elicitation/create",
        "params": {
          "mode": "form",
          "message": "Please provide your GitHub username",
          "requestedSchema": {
            "type": "object",
            "properties": { "name": { "type": "string" } },
            "required": ["name"]
          }
        }
      }
    },
    "requestState": "AEAD-protected blob"
  }
}
```

### 3.2 `InputResponses`

The client's answers, sent on the **retry** of the original request. A map whose keys correspond to the `inputRequests` keys; values are the client's results for each request (an `ElicitResult`, `CreateMessageResult`, or `ListRootsResult`):

```json
{
  "name": "get_weather",
  "arguments": { "location": "New York" },
  "inputResponses": {
    "github_login": { "action": "accept", "content": { "name": "octocat" } }
  },
  "requestState": "AEAD-protected blob"
}
```

Note the retry carries the original parameters *plus* `inputResponses` *plus* the echoed `requestState`, under a **new JSON-RPC `id`**.

### 3.3 Where MRTR is allowed

Servers **MAY** return `InputRequiredResult` on exactly three client requests, and **MUST NOT** on any other:

| Client request | Supports `InputRequiredResult` |
|---|---|
| `tools/call` | Yes |
| `resources/read` | Yes |
| `prompts/get` | Yes |

(These are the `result` unions in the canonical schema: `CallToolResult | InputRequiredResult`, `ReadResourceResult | InputRequiredResult`, `GetPromptResult | InputRequiredResult`.)

---

## 4. Server requirements

Preserving the specification's normative force (Specification — *Multi Round-Trip Requests* § Server Requirements, revision `2026-07-28`):

1. Servers **MAY** respond to any supported client request with an `InputRequiredResult`.
2. `inputRequests` keys are server-assigned and **MUST** be unique within the scope of the request; values **MUST** be one of the three request types.
3. `requestState` is optional; if present it is opaque to the client.
4. **Security-critical:** if a client request contains a `requestState`, servers **MUST** treat it as **attacker-controlled input**. If it influences authorization, resource access, or business logic, servers **MUST** protect its integrity (e.g. HMAC or AEAD) and **MUST** reject state that fails verification. Integrity protection **MAY** be omitted only when tampering can cause nothing worse than request failure.
5. To prevent replay, servers **SHOULD** include inside the integrity-protected payload — and verify on receipt: the authenticated principal (reject state presented by a different principal); a short expiry/TTL; and an identifier of the originating request (method name + a digest of salient parameters). These bound the replay window but do not by themselves guarantee single-use: servers needing at-most-once consumption **MUST** enforce that invariant server-side.
6. Servers **MUST** include at least one of `inputRequests` or `requestState` in every `InputRequiredResult`.
7. Servers **MUST NOT** send an `inputRequests` entry the client has not declared support for in its capabilities — e.g. no `elicitation/create` entries unless the client declared the `elicitation` capability on the request.
8. Servers **MUST NOT** assume clients will fulfill the requests or retry at all; they **MAY** return `InputRequiredResult` on multiple attempts to re-prompt until they have what they need.

**Error handling.** Servers **SHOULD** validate that provided data is a valid `InputResponses` object and parseable; protocol errors (malformed JSON, invalid schema, internal errors) **SHOULD** return an appropriate JSON-RPC error. Unexpected extra parameters in `InputResponses` **SHOULD** be ignored. If the client failed to send all requested information and the missing piece is necessary, the server **SHOULD** respond with a *new* `InputRequiredResult` asking again — rather than an error.

---

## 5. Client requirements

1. On receiving an `InputRequiredResult` **with** `inputRequests`, the client **MUST** construct the requested inputs before retrying the original request. Without `inputRequests`, the client **MAY** retry immediately (a `requestState`-only result is legal — e.g. load-shedding).
2. If the result contains `requestState`, the client **MUST** echo the exact value back on the retry, and **MUST NOT** inspect, parse, or modify it. If there is no `requestState`, the client **MUST NOT** invent one.
3. The JSON-RPC `id` **MUST** be different between the initial request and the retry — they are independent requests.
4. `inputRequests` and `requestState` affect **only** the retry of the original request; they **MUST NOT** be used for any other request the client may be sending in parallel.

The client-side elicitation flow (form mode) in practice: present the `requestedSchema` as a form, validate against the schema, return `{ "action": "accept" | "decline" | "cancel", "content": { … } }` in `inputResponses`. URL mode returns `action` only — the out-of-band interaction's outcome is learned by the server when the client retries (the server decides from the echoed `requestState` whether to finish or ask again).

---

## 6. Legacy server-initiated requests vs MRTR

| Dimension | Legacy (≤ `2025-11-25`) | MRTR (`2026-07-28`) |
|---|---|---|
| Direction | server sends its own JSON-RPC request to the client, mid-flight | server replies with a result (`InputRequiredResult`) to the client's request |
| Server state | in-flight request must survive until the client answers; shared storage or sticky routing required | none beyond the request — state travels in the opaque `requestState` |
| Load balancing | must be stateful/sticky | fully stateless; any instance can serve the retry |
| Transport support | needed bidirectional request support (e.g. server requests on SSE streams) | works on any binding; stdio servers **MUST NOT** write requests to `stdout` at all |
| Correlation | JSON-RPC `id` of the server-initiated request | server-assigned keys in `inputRequests`, echoed in `inputResponses` |
| Failure semantics | a lost/declined server request leaves the original request hanging | the original request is *terminated* by the `InputRequiredResult`; a client that never retries simply abandons the operation |
| Capability gating | capabilities negotiated once at `initialize` | per-request `clientCapabilities`; servers **MUST NOT** request undeclared capabilities |
| Retry identity | n/a (same request continues) | new JSON-RPC `id`; `inputResponses`/`requestState` scoped to that retry only |

The one-line summary: **the server no longer calls the client; it asks the client to call it again, better informed.**

---

## 7. Security considerations

Because `requestState` passes through the client, a malicious or compromised client can attempt to modify it to alter server behavior, bypass authorization checks, or corrupt server logic. The specification's mitigations are the server requirements in §4: treat it as attacker-controlled, integrity-protect anything that influences authorization or business logic, bind it to the principal, expire it, and bind it to the originating request. In the season project, the reference implementation uses an HMAC-protected, base64-encoded payload containing `{principal, method, params-digest, expiry}` — the minimum honest version of the spec's SHOULDs.

---

## 8. Sources

All claims above are traceable to (revision `2026-07-28`, verified 2026-12-19):

- Specification — *Multi Round-Trip Requests* (`/specification/2026-07-28/basic/patterns/mrtr`) — the pattern, core types, server/client requirements, error handling, security
- Specification — *Tools* (`/specification/2026-07-28/server/tools`) — `InputRequiredResult` on `tools/call`, retry example
- Specification — *Resources* / *Prompts* — `InputRequiredResult` on `resources/read` / `prompts/get`
- Specification — *Elicitation* (`/specification/2026-07-28/client/elicitation`) — form/URL modes, response actions
- Specification — *Key Changes* (`/specification/2026-07-28/changelog`) — SEP-2322 introduction, breaking-change note
- Canonical schema: `schema/2026-07-28/schema.ts` (`InputRequiredResult`, `InputRequests`, `InputResponses`, request/result unions at `tools/call`, `resources/read`, `prompts/get`)

Full register: [`../references/official-sources.md`](../references/official-sources.md).
