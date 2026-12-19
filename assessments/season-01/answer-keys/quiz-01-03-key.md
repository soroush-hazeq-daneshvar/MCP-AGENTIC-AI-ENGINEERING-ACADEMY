# Answer Key — Quiz 01-03

**Chapter:** 01-03 JSON-RPC 2.0 · **Total:** 100 points · **Pass:** ≥ 80
**Lesson:** `seasons/season-01/lessons/01-03-json-rpc-2-0.md`

---

## Section A — Multiple Choice (5 points each)

### Q1 — Correct: B

**Why:** A Request object must contain `jsonrpc` (exactly `"2.0"`), `method`, and `id`; `params` is optional and, if present, must be a structured value (object or array). **Trap:** D describes a *notification* with `params` — but a notification has no `id` at all, so "id optional" is wrong for requests; A overstates the spec by making `params` mandatory; C drops the version member, which the spec requires for a valid Request.
**Lesson:** `seasons/season-01/lessons/01-03-json-rpc-2-0.md` §5 Fundamental Concepts (Request object structure).

### Q2 — Correct: D

**Why:** Notifications are fire-and-forget by definition: the client has no `id` to match a reply to and is not listening for one. The spec is explicit that no response — success or error — is ever sent for a notification, even when processing fails. **Trap:** A is the single most common wrong answer — it invents an `id: null` error reply. The `id: null` convention in the spec applies to *responses to malformed requests* where the `id` could not be determined, never to notifications. B and C invent mechanisms the spec does not have.
**Lesson:** §5 Fundamental Concepts (notifications: responding is forbidden).

### Q3 — Correct: C

**Why:** The `id` member, if included, must be a String, Number, or NULL — the client's choice, echoed verbatim by the server. Strings are the recommended practice (see Q8). **Trap:** arrays, objects, and booleans are not permitted `id` types; `true` is a valid *value* in JSON but not a valid `id`. Note the spec also says `id` SHOULD NOT be null — a null id cannot be correlated.
**Lesson:** §5 Fundamental Concepts (`id` semantics and correlation).

### Q4 — Correct: A

**Why:** The error object requires `code` (a number) and `message` (a string); `data` is an optional member for arbitrary detail (a stack trace, validation details, hints). **Trap:** B makes `data` mandatory; C invents a `stack` member; D omits `code`, which is the only machine-readable part of the error. Note the error object lives inside the Response object's `error` member — a Response has either `result` or `error`, never both.
**Lesson:** §5 Fundamental Concepts (error object fields).

### Q5 — Correct: C

**Why:** Bytes that fail to parse as JSON are a parse failure, and `-32700` (Parse error) is the reserved code for exactly that layer — the transport delivered something that is not even a JSON document. **Trap:** `-32600` (Invalid Request) applies when the JSON *parses* but the object is not a valid Request/Notification (e.g., missing `method` or wrong `jsonrpc` value); `-32602` is for structurally valid requests whose parameters are wrong for the method; `-32603` is for server-side failures during execution. Choosing among these is about *which layer failed*, which is why the codes exist.
**Lesson:** §5 Fundamental Concepts (the five reserved error codes).

### Q6 — Correct: B

**Why:** Batching is defined in the JSON-RPC 2.0 base specification — but a protocol built on JSON-RPC may remove base-spec features, and MCP did exactly that in its 2025-06-18 revision (batching removed). A server conforming to that revision is free to reject or ignore a batch. The professional habit this teaches: **always check the specific protocol revision you are implementing or calling**; "the base spec allows it" is never sufficient evidence. **Trap:** A is the classic version-checking failure — reasoning only from the base spec; D is factually wrong about JSON-RPC 2.0.
**Lesson:** §6 Protocol Evolution and Version-Checking (batching and its removal in MCP 2025-06-18).

---

## Section B — Short Answer (15 points each)

### Q7 — Reference answer

The five reserved codes: `-32700` Parse error — the received text is not valid JSON; `-32600` Invalid Request — the JSON is valid but the object is not a valid Request/Notification (e.g., wrong `jsonrpc` value or missing `method`); `-32601` Method not found — the method name does not exist or is not available on this server; `-32602` Invalid params — the request is structurally valid but its parameters are invalid for the method (wrong types, missing members); `-32603` Internal error — an internal server-side failure while executing a valid request. The range `-32000` to `-32099` is reserved for *implementation-defined server errors*: a server may define its own codes there (e.g., `-32000` for "resource not found") without colliding with the reserved codes, and clients can rely on anything outside that range meaning the same thing everywhere.

**Grading guide:** 2 pts per correct code+meaning (10), 5 pts for the server range purpose. Accept close paraphrases; require the layer distinction (parse vs. request-shape vs. method vs. params vs. internal) to be right.
**Common traps:** swapping -32600/-32601; describing -32000..-32099 as "client errors" or as another reserved fixed-meaning code.
**Lesson:** §5 Fundamental Concepts (the five reserved error codes and the server range).

### Q8 — Reference answer

The client assigns a unique `id` to each request and records it in a pending-requests table; each Response echoes the `id` of the request it answers, so the client looks the response up by `id`, delivers the result to the waiting caller, and removes the entry. This works even when responses arrive out of order, because correlation is by value, not by position or timing. If the same `id` is used for two in-flight requests, the first response to arrive matches *both* entries ambiguously: the client will resolve one request with the other's result (or fail to know which), and the pending table cannot be cleaned up correctly — the second response then looks up an already-removed entry. Ids must therefore be unique among all outstanding requests; using a counter or UUID-style strings is the standard practice.

**Grading guide:** 8 pts for the pending-table / echoed-id mechanism (must mention out-of-order safety), 7 pts for the duplicate-id consequence (mis-delivery or unresolvable ambiguity — not merely "it's bad practice").
**Common traps:** "responses always come back in request order" (never guaranteed); "the id is for the server's use" (it is echoed for the client's use).
**Lesson:** §5 Fundamental Concepts (`id` semantics and correlation).

### Q9 — Reference answer

A newline is a safe delimiter because JSON serialization escapes control characters inside strings: any newline in a string value is emitted as the two characters `\n`, and the JSON grammar has no other place a raw newline can occur except insignificant whitespace *between* tokens — which a writer that emits one compact document per line never produces. So a serialized JSON document is guaranteed to contain no raw newline, and the receiver can split the stream on `\n` with each line being exactly one complete document. The writer's two rules: (1) write exactly one complete, serialized JSON document per line — never a fragment, never two documents on one line; and (2) terminate each document with a newline **and flush** so the reader on the other end of the pipe actually receives the frame (pipes and stdio buffers otherwise hold the bytes indefinitely).

**Grading guide:** 8 pts for the escaping argument (raw newline cannot occur inside a serialized document), 4 pts for one writer rule, 3 pts for the other. Accept equivalent phrasings of the rules (single document per line; newline-terminate + flush).
**Common traps:** "newlines are safe because JSON is text" (not sufficient — many text formats contain raw newlines); forgetting the flush rule, which is the one that bites in real subprocess transports.
**Lesson:** §7 Framing over STDIO.

---

## Section C — Code Comprehension (25 points)

### Q10 — Reference answer

**(a)** The output is:

```json
[{"jsonrpc": "2.0", "id": 1, "result": 5}, {"jsonrpc": "2.0", "id": 3, "error": {"code": -32601, "message": "Method not found"}}]
```

Message 1 (`add`) returns `result: 5`; message 3 (`subtract`) matches no branch and falls through to the `-32601` error response.

**(b)** The second message has no `id`, so by the JSON-RPC 2.0 structure rules it is a **notification**, not a request. Line (A) returns `None` for it, and the list comprehension drops it. This is required behavior, not politeness: the spec forbids any response to a notification, because the client has no `id` to correlate a reply with and, by design, is not waiting for one — a notification is one-way fire-and-forget.

**(c)** If line (A) were deleted, the notification would fall through to the `-32601` branch and the server would emit a response for it. A compliant client that sent only a notification is not expecting any bytes back: the spurious response either sits unread in the client's buffer (desynchronizing the stream — the client later reads it as the answer to its *next* request) or is treated as an unsolicited message and discarded or logged as a protocol error. The client cannot even match it, since there is no `id` to echo. Deleting the line converts correct one-way semantics into a protocol violation.

**Grading guide:** 10 pts for (a) — exact output (both entries, correct shapes; minor formatting differences acceptable if content is exact); 7 pts for (b) — must identify the message as a notification *because it lacks `id`* and state that the spec forbids replies; 8 pts for (c) — must name a concrete client-side harm (desynchronization/mis-correlation/unmatched bytes), not just "it's against the spec."
**Common traps:** including a response for the `ping` notification (the most common error — usually with `"id": null`); giving `subtract` a `result` instead of an `error`; for (c), claiming "the client will just ignore it" without addressing the desync/ambiguity harm.
**Lesson:** §5 Fundamental Concepts (notification handling; responding is forbidden) and §5.2 (reserved error codes: -32601).
