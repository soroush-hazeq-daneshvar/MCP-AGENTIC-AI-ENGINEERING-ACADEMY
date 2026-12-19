# Answer Key — Quiz 02-09

**Chapter:** 02-09 Client Features — Sampling, Roots, Elicitation · **Total:** 100 points · **Pass:** ≥ 80
**Lesson:** `seasons/season-02/lessons/02-09-client-features-sampling-roots-elicitation.md`

---

## Section A — Multiple Choice (5 points each)

### Q1 — Correct: B

**Why:** SEP-2577 deprecated Roots, Sampling, and Logging in `2026-07-28`: the features remain fully functional during the deprecation window, new implementations SHOULD NOT adopt them, existing implementations SHOULD migrate, and under the feature lifecycle policy they stay in the specification for at least twelve months (earliest removal: a revision released on or after `2027-07-28`). Nothing has been removed under the policy yet. **Traps:** A confuses Deprecated with Removed; C confuses the Deprecated state with the pre-adoption Experimental state of some extensions (e.g., tasks was experimental in `2025-11-25`); D ignores the deprecation entirely.
**Lesson:** `seasons/season-02/lessons/02-09-client-features-sampling-roots-elicitation.md` §4.1 The big picture: what changed and why (SEP-2577 deprecations).

### Q2 — Correct: C

**Why:** The deprecation registry's migration path for Roots is to pass directories or files via **tool parameters, resource URIs, or server configuration** — i.e., make the workspace context explicit data instead of an implicit client capability. **Traps:** A and B are unrelated mechanisms; D is wrong — the registry documents a migration path for every deprecated feature precisely so removal can happen later.
**Lesson:** `seasons/season-02/lessons/02-09-client-features-sampling-roots-elicitation.md` §4.4 Roots — filesystem context (deprecated, migration paths).

### Q3 — Correct: D

**Why:** Servers MUST NOT use form mode elicitation to request sensitive information — passwords, API keys, access tokens, payment credentials — and MUST use URL mode for interactions involving such secrets, so the value never passes through the MCP client (or the LLM context). General contact/profile information is not categorically prohibited from form mode; credentials are. **Traps:** A invents a `password` format and violates the form-mode prohibition; B would leak the key into model context and is a security anti-pattern; C misuses the logging notification for data collection.
**Lesson:** `seasons/season-02/lessons/02-09-client-features-sampling-roots-elicitation.md` §4.5 Elicitation — asking the user (URL mode for sensitive data).

### Q4 — Correct: B

**Why:** In the stateless `2026-07-28` model there is no `initialize` handshake and no session-scoped capabilities: a client that supports elicitation/roots/sampling declares them in `_meta.io.modelcontextprotocol/clientCapabilities` on **each request**. (Servers symmetrically advertise their capabilities in `server/discover` results and each result's `_meta`.) **Traps:** A describes the legacy `2025-11-25` handshake; C reverses the direction — `server/discover` reports *server* capabilities; D invents a header mechanism.
**Lesson:** `seasons/season-02/lessons/02-09-client-features-sampling-roots-elicitation.md` §4.5 Elicitation; §4.4 Roots; §4.3 Sampling (per-request capability declaration).

### Q5 — Correct: A

**Why:** MRTR's supported-request table is exhaustive: `prompts/get`, `resources/read`, and `tools/call` may receive an `InputRequiredResult` (with `resultType: "input_required"` and an `inputRequests` map), and servers MUST NOT send it on any other client request. The client fulfills the input requests, then retries the original request with `inputResponses` in the params (plus the exact `requestState` if the server provided one), using a **new** JSON-RPC id — the two attempts are independent requests. **Traps:** B describes the removed pre-`2026-07-28` pattern ("The previous pattern of server-initiated requests is no longer supported. This is a breaking change."); C over-generalizes the supported set; D contradicts the explicit rule that the id MUST differ.
**Lesson:** `seasons/season-02/lessons/02-09-client-features-sampling-roots-elicitation.md` §4.2 MRTR — the modern mechanism (SEP-2322).

### Q6 — Correct: C

**Why:** The MRTR server requirements are explicit: servers MUST NOT send an `inputRequests` entry that the client has not declared support for — with no `elicitation` capability declared, the server MUST NOT include any `elicitation/create` request in `inputRequests`. It may instead use a mechanism the client did declare (e.g., a `sampling` request here, if appropriate) or fail/adjust behavior. **Traps:** A assumes silent ignoring, which contradicts the MUST NOT; B invents a coupling with log level; D reaches for the removed standalone server-initiated request pattern.
**Lesson:** `seasons/season-02/lessons/02-09-client-features-sampling-roots-elicitation.md` §4.2 MRTR (server requirements, rule 6).

---

## Section B — Short Answer (15 points each)

### Q7 — Reference answer

The spec's rationale: MRTR "provides a standardized way to handle these server-requests **without requiring a shared storage layer across server instances** or **requiring stateful load balancing**." A standalone server→client request forces the *server* to hold per-request state while waiting for a client reply, which breaks the stateless `2026-07-28` request model (any backend must be able to serve any request). Flow: (1) the client sends an initial request (e.g., `tools/call`); (2) the server responds with an `InputRequiredResult` — `resultType: "input_required"`, an `inputRequests` map of server-assigned keys to request objects (`elicitation/create`, `sampling/createMessage`, or `roots/list`), and optionally `requestState`; (3) the client gathers the requested input and retries the original request with `inputResponses` (keyed identically) and, when provided, the exact `requestState`. `requestState` is an opaque string meaningful only to the server; the server encodes whatever context it needs into it (e.g., base64 JSON, encrypted JWT), so the retry is self-contained and the server keeps no state — but since it round-trips through the potentially malicious client, the server MUST treat it as attacker-controlled input and integrity-protect it (HMAC/AEAD) when it influences authorization, resource access, or business logic. Client obligations: MUST echo the exact value back on retry, MUST NOT inspect, parse, modify, or make assumptions about its contents, and MUST NOT include a `requestState` when the server didn't send one. The JSON-RPC `id` MUST be different between initial request and retry — they are independent requests.

**Grading guide:** 4 pts for the two infrastructure costs (shared storage / stateful load balancing), 4 pts for the correct flow (initial request → InputRequiredResult → retry with inputResponses + requestState), 4 pts for requestState opacity + echo + attacker-controlled/integrity requirements, 3 pts for the different-id rule.
**Common traps:** reusing the id; describing the client "responding" to the InputRequiredResult; letting the client interpret requestState.
**Lesson:** `seasons/season-02/lessons/02-09-client-features-sampling-roots-elicitation.md` §4.2 MRTR (server and client requirements).

### Q8 — Reference answer

Elicitation has two modes. **Form mode** collects structured data in-band through the client: the request carries `mode: "form"` (or omits `mode`, which clients MUST treat as form mode) plus a `message` and a `requestedSchema` (a JSON Schema). The schema is deliberately restricted: flat objects whose properties are strings, numbers/integers, booleans, or enums; the only arrays allowed are multi-select enums; complex nested structures and other advanced JSON Schema features are intentionally unsupported to keep client form generation simple. **URL mode** directs the user to an external URL for out-of-band interactions that MUST NOT pass through the client — required for sensitive data (passwords, API keys, tokens, payment credentials) and typically used for auth or payment flows; the request specifies `mode: "url"`, a `message`, and a `url` (which MUST be valid), and clients must show the full URL and obtain consent before opening it. The three response actions: **accept** (user explicitly approved and submitted — for form mode `content` holds the schema-conforming data; for URL mode `content` is omitted and accept means only "the user consented to navigate"), **decline** (explicit refusal; `content` typically omitted), **cancel** (dismissed without an explicit choice — closed dialog, Escape, failed load). The key semantic difference: in form mode, accept means the data was provided and validated against the schema; in URL mode, accept does NOT mean the out-of-band interaction completed — the client is not informed of its outcome, and the server determines completion (from `requestState` or its own state) when the client retries the original request, either finishing or issuing another `InputRequiredResult`.

**Grading guide:** 4 pts for the two modes and the sensitive-data rule, 3 pts for the requestedSchema restrictions, 3 pts for the three actions, 5 pts for the accept-semantics difference (URL-mode accept = consent only, completion determined server-side on retry).
**Common traps:** claiming URL-mode accept means the interaction completed; allowing nested objects or arbitrary arrays in form schemas; forgetting that a missing `mode` defaults to form.
**Lesson:** `seasons/season-02/lessons/02-09-client-features-sampling-roots-elicitation.md` §4.5 Elicitation — asking the user (form mode, URL mode, response actions).

### Q9 — Reference answer

A legacy `sampling/createMessage` request (delivered today inside `InputRequiredResult.inputRequests`) carries `messages` (user/assistant turns), optional `systemPrompt`, and required `maxTokens`, plus parameters like `temperature`, `stopSequences`, and `metadata`. `modelPreferences` exists because the server cannot request a specific model by name — the client may use a different provider with different offerings. So MCP combines three normalized capability priorities — `costPriority` (higher prefers cheaper models), `speedPriority` (higher prefers faster), `intelligencePriority` (higher prefers more capable), each 0–1 — with optional `hints`: model-name substrings evaluated in preference order that a client MAY map to equivalent models across providers; hints are advisory and the client makes the final selection. Parameter handling: the client MUST respect `maxTokens`; it MAY modify or ignore `temperature`, `stopSequences`, `metadata`, and `systemPrompt` without telling the server (e.g., the chosen model may not support them). Sampling also specifies a human-in-the-loop expectation: there SHOULD always be a human able to review and deny sampling requests. Migration path (SEP-2577): integrate directly with LLM provider APIs instead of sampling — the server holds its own provider access rather than borrowing the client's.

**Grading guide:** 4 pts for the modelPreferences design (why not model names; priorities + advisory hints, client MAY map to equivalents), 4 pts for MUST `maxTokens` vs. MAY-ignore parameters (temperature/stopSequences/metadata/systemPrompt), 3 pts for the human-in-the-loop SHOULD, 4 pts for the direct-provider-API migration.
**Common traps:** claiming hints bind the client; claiming the client must respect `temperature`; "the migration is MRTR" (MRTR is the *transport* of the request; the migration eliminates the client-side LLM call entirely).
**Lesson:** `seasons/season-02/lessons/02-09-client-features-sampling-roots-elicitation.md` §4.3 Sampling — LLM access through the client (deprecated).

---

## Section C — Code Comprehension (25 points)

### Q10 — Reference answer

**(a)** On receiving Message 1, the client MUST construct the requested inputs before retrying: render the `confirm` elicitation form (a boolean `approved` field), present it to the user, and collect the response. It then retries the **original** request — same method `tools/call`, same original params (`name`, `arguments`) — with `inputResponses` added. The `inputResponses` map MUST be keyed by the same keys the server used in its `inputRequests` map: here the key is `"confirm"`, and the value is the client's result for that request — an elicitation result `{"action": "accept", "content": {...}}` matching the requested schema. The client must also echo the server's `requestState` (see (b)).

**(b)** The bug is in Message 2's `requestState`: the server sent `"v1.eyJzZXJ2aWNlIjoicGF5bWVudHMifQ=="` but the client sends `"v1.eyJzZXJ2aWNlIjoicGF5bWVudHfQ=="` — the strings differ (the trailing bytes were altered: `...cGF5bWVudHMifQ==` vs. `...cGF5bWVudHfQ==`). The MRTR client requirements state: if an `InputRequiredResult` contains the `requestState` field, the client **MUST echo back the exact value** of that field when retrying, and **MUST NOT** inspect, parse, modify, or make assumptions about its contents. The client has evidently decoded/modified the blob (a typical bug: re-encoding or truncating it). The exact fix: copy the opaque string verbatim — `requestState` in Message 2 must equal the `requestState` from Message 1, byte for byte. (Consequences of the bug: the server, treating `requestState` as attacker-controlled, fails verification of the integrity-protected state and SHOULD reject the retry.)

**(c)** The reviewer is wrong. The MRTR client requirements state the JSON-RPC `id` MUST be different between the initial request and the retry, "as they are independent requests." Using `id: 42` after `id: 41` is exactly what the spec requires; reusing `41` would be a violation.

**Grading guide:** (a) 9 pts — render/collect the form, retry the original request with original params, and key `inputResponses` by the server's key `"confirm"` (4 pts for the flow, 3 pts for the keying rule, 2 pts for keeping the original params); (b) 10 pts — must pinpoint the altered `requestState` value, cite MUST echo exact value / MUST NOT modify, and give the verbatim-copy fix (6 pts for identification, 4 pts for the rule + fix); (c) 6 pts — reviewer wrong; ids MUST differ because initial request and retry are independent requests.
**Common traps:** (b) blaming the id or the inputResponses structure instead of diffing the two `requestState` strings; (c) "correcting" the id to 41 — the most common real-world MRTR client bug, inverted.
**Lesson:** `seasons/season-02/lessons/02-09-client-features-sampling-roots-elicitation.md` §4.2 MRTR (client requirements, rules 1–4); §4.5 Elicitation (form mode example).
