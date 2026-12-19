# Answer Key — Quiz 02-07

**Chapter:** 02-07 Prompts · **Total:** 100 points · **Pass:** ≥ 80
**Lesson:** `seasons/season-02/lessons/02-07-prompts.md`

---

## Section A — Multiple Choice (5 points each)

### Q1 — Correct: C

**Why:** MCP list operations use opaque cursor-based pagination, not numbered pages: the server returns the current page plus an optional `nextCursor` when more results exist, and the client continues by re-issuing the list request with that cursor in `params.cursor`. A missing `nextCursor` is the end of results, and the client must treat the cursor as an opaque token — no parsing, decoding, or modification. **Traps:** A invents a `page` parameter that does not exist; B reverses the meaning of a missing cursor; D invents a decodable base64 page index — an empty string is explicitly a valid cursor, so clients must not decode or interpret cursor contents at all.
**Lesson:** `seasons/season-02/lessons/02-07-prompts.md` §4.3 `prompts/list` — paginated discovery.

### Q2 — Correct: A

**Why:** `prompts/get` returns a result containing a `messages` array; each `PromptMessage` has a `role` of `"user"` or `"assistant"` and a `content` block, which may be text, image (base64 + MIME type), audio (base64 + MIME type), a `resource_link` (URI the client may fetch), or an embedded resource (with text or blob contents). **Traps:** B describes sampling tool-result blocks, which belong to `sampling/createMessage` messages, not prompt messages; C ignores the multimodal and resource content types; D confuses the request-side arguments with the response-side messages.
**Lesson:** `seasons/season-02/lessons/02-07-prompts.md` §4.4 `prompts/get` — materializing a template; §4.5 Content types in prompt messages.

### Q3 — Correct: D

**Why:** In `2026-07-28`, change notifications are opt-in: the server declares `prompts` with `listChanged: true`, the client opens a `subscriptions/listen` stream with `promptsListChanged: true`, the server acknowledges, and it then sends `notifications/prompts/list_changed` carrying `io.modelcontextprotocol/subscriptionId` in `_meta` on that stream. The spec says the server **SHOULD** send the notification to clients that have opened such a stream — not to everyone unconditionally. **Traps:** A drops the subscription requirement; B invents silent invalidation without any signal; C misuses the (deprecated) logging notification, which is request-scoped and must never appear on a `subscriptions/listen` stream.
**Lesson:** `seasons/season-02/lessons/02-07-prompts.md` §4.6 List-changed notifications (rev `2026-07-28` model).

### Q4 — Correct: A

**Why:** The set returned by `prompts/list` MUST NOT vary per-connection or as a side effect of other requests on the connection, but it MAY be empty, MAY change over time (with `list_changed`), and MAY vary by the authorization presented on the request — because credentials are per-request input, not connection state, in the stateless `2026-07-28` model. **Traps:** B forbids the explicitly-allowed authorization-based variation (e.g., returning only prompts the caller's scopes permit); C allows the explicitly-forbidden connection-scoped mutation; D invents a gating rule that does not exist.
**Lesson:** `seasons/season-02/lessons/02-07-prompts.md` §4.2 Capability declaration.

### Q5 — Correct: B

**Why:** The spec states prompts are designed to be **user-controlled** — exposed so the user can explicitly select them, typically through user-initiated UI commands such as slash commands — while tools are **model-controlled**, designed so the language model can discover and invoke them. The "user-controlled" wording refers to who decides *when* the prompt is used, not who authors its content (the server defines the content). **Traps:** A is false — prompt messages support image, audio, resource links, and embedded resources; C is false — prompts are an active feature; D is false — both are pulled via list requests, and notifications are opt-in.
**Lesson:** `seasons/season-02/lessons/02-07-prompts.md` §4.1 What a prompt is — and who controls it; §4.9 Prompts versus tools — the design decision.

### Q6 — Correct: B

**Why:** The prompts page's error handling guidance maps both failure cases to `-32602` (Invalid params): an invalid prompt name and missing required arguments. Internal errors map to `-32603`. An `InputRequiredResult` is for a server that can be satisfied by *additional client-side input* (elicitation, sampling, roots) and is a legitimate result, not an error fallback for bad parameters. **Traps:** A uses `-32002`, which was the *old* resource-not-found code (changed to `-32602` by SEP-2164); C swaps the missing-argument case to an internal error; D conflates argument validation with MRTR input gathering.
**Lesson:** `seasons/season-02/lessons/02-07-prompts.md` §4.10 Error handling.

---

## Section B — Short Answer (15 points each)

### Q7 — Reference answer

The server returns a page of prompts plus an optional `nextCursor` string when more results exist; `prompts/list` responses also carry caching hints (`ttlMs`, `cacheScope`) since they are cacheable results with `resultType: "complete"`. The client's three obligations: (1) **opacity** — treat cursors as opaque tokens, making no assumptions about their format and never parsing or modifying them; (2) **missing `nextCursor`** — treat it as the end of results (also supporting non-paginated servers); (3) **empty string** — a non-null value, even an empty string, is a valid cursor and MUST NOT be treated as the end of results; the only determination permitted is whether a non-null value was provided. Page size is server-determined, so the client must not assume a fixed page size. An invalid cursor SHOULD produce a `-32602` (Invalid params) error, and servers SHOULD handle invalid cursors gracefully.

**Grading guide:** 5 pts for the response shape (page + optional `nextCursor` + caching hints), 4 pts for opacity and missing-`nextCursor` semantics, 3 pts for the empty-string rule, 3 pts for `-32602` on invalid cursors.
**Common traps:** treating cursors as page numbers or decodable tokens; ending pagination on an empty-string cursor; assuming a fixed page size.
**Lesson:** `seasons/season-02/lessons/02-07-prompts.md` §4.3 `prompts/list` — paginated discovery (incl. implementation guidance).

### Q8 — Reference answer

A `PromptMessage` carries `role: "user"` or `"assistant"` (the speaker) and a `content` block. Legal content types: **text** (`type: "text"`, a string); **image** (`type: "image"` with base64-encoded `data` and a valid `mimeType`, e.g., `image/png`); **audio** (`type: "audio"`, base64 `data`, valid `mimeType`, e.g., `audio/wav`); **resource_link** (`type: "resource_link"` with `uri`, `name`, optional `description`/`mimeType`); and **embedded resource** (`type: "resource"` containing a resource object that MUST include a valid URI, the appropriate MIME type, and either text or base64-encoded blob data). All content types support optional annotations for audience, priority, and modification times. `resource_link` references server-managed data *without embedding it* — the client receives a URI it can fetch separately — which is preferable when the resource is large, when the client should decide when (or whether) to fetch it, or when freshness matters more than a snapshot; an embedded resource bakes the contents into the conversation, which suits small, stable reference material.

**Grading guide:** 4 pts for roles, 6 pts for the five content types, 3 pts for the base64/MIME/URI validation rules, 2 pts for a sensible resource_link vs. embedded-resource trade-off.
**Common traps:** omitting `resource_link`; claiming audio/image need no MIME type; confusing embedded resources' text/blob requirement.
**Lesson:** `seasons/season-02/lessons/02-07-prompts.md` §4.5 Content types in prompt messages.

### Q9 — Reference answer

Prompts are **user-controlled** templates: the *user* decides when one is invoked, typically through explicit UI commands such as slash commands, though implementors may expose them through any interface pattern. Tools are **model-controlled**: the LLM discovers them via `tools/list` and decides when to call them as part of its reasoning loop. In both cases the *server* authors the definition — for prompts, "user-controlled" refers to who triggers use, not who writes the content. A sensible dual-exposure scenario: a code-review server offers a `review_diff` tool (the model calls it when the user asks a question in conversation) and a `code_review` prompt (the user picks it from a slash-command menu to get a pre-structured review request). For MRTR: on `prompts/get`, the server MAY respond with an `InputRequiredResult` (`resultType: "input_required"`) whose `inputRequests` map requests additional input (e.g., an elicitation form); the client gathers the input and retries the *original* `prompts/get` request (with a new JSON-RPC id) including `inputResponses` keyed by the server's request keys, and — if the server provided one — the exact `requestState` value.

**Grading guide:** 4 pts for user-controlled vs. model-controlled (naming the trigger decider), 3 pts for the slash-command UI surface and the authorship nuance, 3 pts for a concrete dual-exposure scenario, 5 pts for the MRTR part (InputRequiredResult on `prompts/get`, retry with `inputResponses` + `requestState`, new id).
**Common traps:** "user-controlled means the user writes the prompt"; forgetting `requestState` echo or that the retry is a new request with a new id.
**Lesson:** `seasons/season-02/lessons/02-07-prompts.md` §4.1 What a prompt is — and who controls it; §4.7 `prompts/get` and MRTR; §4.9 Prompts versus tools.

---

## Section C — Code Comprehension (25 points)

### Q10 — Reference answer

**(a)** The `code_review` prompt declares `code` as a required argument, and Request 1 supplies no `arguments` at all. The spec's error handling guidance says servers SHOULD return `-32602` (Invalid params) for missing required arguments — so the server correctly rejects the call at the parameter-validation layer. It is not an `InputRequiredResult` because MRTR is for information the *client/user* must supply interactively through an `inputRequests` mechanism (elicitation, sampling, roots) during processing; a plain missing template argument is a client programming error, handled as an ordinary JSON-RPC error. (Note Request 2 fixes it by supplying `arguments: { "code": ... }` and succeeds with `resultType: "complete"`.)

**(b)** Both requests omit the `_meta` request metadata that every request MUST include in `2026-07-28`: `io.modelcontextprotocol/protocolVersion` (string, **required** — the protocol version for this request, e.g., `"2026-07-28"`), `io.modelcontextprotocol/clientCapabilities` (**required** — the capabilities relevant to this request, e.g., whether the client supports elicitation), and `io.modelcontextprotocol/clientInfo` (**optional** at the MUST level, but clients SHOULD include it on every request — client name and version). Spec examples omit these fields only for brevity; a real server must reject requests lacking the required `_meta` fields.

**(c)** Legal `role` values for prompt messages are `"user"` and `"assistant"`. A `resultType` of `"complete"` tells the client this is an ordinary, final result — not the `input_required` interim result of a multi round-trip request. Per the `2026-07-28` rules, `resultType` is required on all results, but a result from a server speaking an earlier protocol revision may omit the field; in that case the client MUST treat the absent field as `"complete"`.

**Grading guide:** (a) 10 pts — must name the required-argument rule, `-32602`, and distinguish validation failure from MRTR input-gathering; (b) 8 pts — must identify the `_meta` fields, with `protocolVersion` and `clientCapabilities` required and `clientInfo` SHOULD-level, and their per-request roles (version negotiation, capability check, client identification); (c) 7 pts — `"user"`/`"assistant"` (3 pts) plus the absent-field-treated-as-`"complete"` rule (4 pts).
**Common traps:** claiming the missing `_meta` makes Response 1's error code wrong (the two issues are independent); answering that absent `resultType` is an error or defaults to `input_required`; inventing a `"system"` role for prompt messages.
**Lesson:** `seasons/season-02/lessons/02-07-prompts.md` §4.3; §4.4; §4.10 (spec examples omit `_meta` only for brevity; error handling; result types).
