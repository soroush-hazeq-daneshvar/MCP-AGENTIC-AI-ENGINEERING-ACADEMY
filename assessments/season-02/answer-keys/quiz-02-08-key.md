# Answer Key — Quiz 02-08

**Chapter:** 02-08 Server Utilities (Completion, Pagination, Caching, Logging) · **Total:** 100 points · **Pass:** ≥ 80
**Lesson:** `seasons/season-02/lessons/02-08-server-utilities.md`

---

## Section A — Multiple Choice (5 points each)

### Q1 — Correct: B

**Why:** In the `2026-07-28` model, log verbosity is chosen per request: the client includes `io.modelcontextprotocol/logLevel` in that request's `_meta`, and the server MAY then send `notifications/message` at or above the requested level on the response stream of that request, before the final response. `notifications/message` is request-scoped. **Traps:** A describes the removed `logging/setLevel` session-scoped call; C misuses `subscriptions/listen`, which the spec explicitly forbids as a carrier for `notifications/message`; D invents a header.
**Lesson:** `seasons/season-02/lessons/02-08-server-utilities.md` §4.1 Logging — the `2026-07-28` model, deprecated at birth.

### Q2 — Correct: C

**Why:** The spec is a MUST NOT: the server MUST NOT emit `notifications/message` for a request that does not include the `io.modelcontextprotocol/logLevel` field. Requests without the field are perfectly valid — the field is optional — they simply get no log notifications. **Traps:** A invents a default emission (the whole point of the redesign is opt-in logging); B rejects a valid request — only an *unrecognized* level value is error-worthy (and even then only SHOULD-level `-32602`); D violates the request-scoping rule.
**Lesson:** `seasons/season-02/lessons/02-08-server-utilities.md` §4.1 Logging (per-request log level, protocol messages).

### Q3 — Correct: A

**Why:** With the field present, the server MAY send `notifications/message` at or above the requested level, on the response stream of the request that set the level, before the final response — and MUST NOT deliver it on a `subscriptions/listen` stream or any stream other than the one carrying the response to the request that set the level. **Traps:** B wrongly makes the level connection-scoped (there are no protocol-level sessions in `2026-07-28`); C wrongly forces emission and miscounts; D inverts the ordering — notifications come before the final response.
**Lesson:** `seasons/season-02/lessons/02-08-server-utilities.md` §4.1 Logging (per-request log level; request-scoped delivery).

### Q4 — Correct: D

**Why:** The `2026-07-28` changelog (SEP-2575) removed `ping` and `logging/setLevel` (and `notifications/roots/list_changed`) from the core protocol; log level moved to per-request `_meta`. **Traps:** A lists two active methods; B mixes an active utility with a (deprecated but still specified) sampling method; C is the tasks change — `tasks/result` and `tasks/list` were removed from the *tasks extension* under SEP-2663, which is real but is not the SEP-2575 removal pair the question asks about. A learner who picks C has confused two removal SEPs — a genuine misconception the distractor targets.
**Lesson:** `seasons/season-02/lessons/02-08-server-utilities.md` §4.2 `ping` — removed, and the dual-mode answer.

### Q5 — Correct: B

**Why:** `cacheScope: "private"` means the response contains private data not meant to be shared between callers; cached responses MAY be reused only within the same authorization context, and caches MUST NOT be shared across authorization contexts — a different access token requires a different cache. `ttlMs: 300000` independently tells the client how long it MAY consider the result fresh. **Traps:** A describes `public` scope; C overstates — `private` restricts *sharing*, it does not forbid caching by the client itself; D inverts TTL semantics.
**Lesson:** `seasons/season-02/lessons/02-08-server-utilities.md` §4.5 Caching — `ttlMs` and `cacheScope` (cache scope field).

### Q6 — Correct: A

**Why:** `completion/complete` autocompletes argument values for prompts (referenced by `ref/prompt` with a `name`) and resource templates (referenced by `ref/resource` with a URI or URI template). The response's `completion.values` is ranked by relevance with a maximum of 100 items, plus optional `total` (total matches) and `hasMore` (whether additional results exist). **Traps:** B invents `ref/tool`; C invents cursor pagination for completions — `hasMore`/`total` is the completion result's own paging signal, not the list-operation cursor mechanism; D invents a 10-item alphabetical limit.
**Lesson:** `seasons/season-02/lessons/02-08-server-utilities.md` §4.3 Completion — argument autocompletion.

---

## Section B — Short Answer (15 points each)

### Q7 — Reference answer

Logging is **Deprecated** as of `2026-07-28` under SEP-2577 and the feature lifecycle policy: it remains fully functional during the deprecation window, but new implementations SHOULD NOT adopt it, and existing implementations SHOULD migrate. The documented migrations are: log to **stderr** for stdio transports, and use **OpenTelemetry** for structured observability. The feature stays in the specification for at least twelve months after the revision's release — earliest removal is the first revision released on or after `2027-07-28`. The per-request `_meta` log level replaced `logging/setLevel` because `2026-07-28` removed protocol-level sessions: there is no connection-scoped "current level" to set, since every request is self-contained and may arrive at a different backend behind a load balancer. Making the level a property of the request (rather than of a session) keeps logging decisions stateless and routable.

**Grading guide:** 3 pts for Deprecated status (SEP-2577, `2026-07-28`), 3 pts for SHOULD NOT adopt / SHOULD migrate, 4 pts for both migration paths (stderr + OpenTelemetry), 2 pts for the ≥ 12-month window / 2027-07-28 earliest removal, 3 pts for the statelessness rationale.
**Common traps:** "deprecated means already removed" (it is not — no feature has been removed under the policy yet); giving only one migration path; claiming `logging/setLevel` still exists.
**Lesson:** `seasons/season-02/lessons/02-08-server-utilities.md` §4.1 Logging (deprecation notice); §4.2 `ping` — removed.

### Q8 — Reference answer

MCP pagination is **opaque cursor-based, not numbered pages**: the server returns a page of results plus an optional `nextCursor` when more exist; the client continues by re-issuing the request with `params.cursor` set to that value. **Page size is determined by the server**, and clients MUST NOT assume a fixed page size. The three client MUSTs: (1) treat cursors as opaque tokens — don't assume a format, don't parse or modify them; (2) don't make any determination based on cursor value other than whether a non-null value was provided; (3) consequently, an empty string is a valid cursor and MUST NOT be treated as the end of results. A missing `nextCursor` means the end of results (clients should also support non-paginated servers). The four core operations supporting pagination: `resources/list`, `resources/templates/list`, `prompts/list`, `tools/list`. Invalid cursors SHOULD result in a `-32602` (Invalid params) error, and servers should handle them gracefully.

**Grading guide:** 3 pts for the cursor model, 2 pts for server-determined page size, 5 pts for the three cursor MUSTs including the empty-string rule, 2 pts for missing-`nextCursor` = end, 2 pts for the four operations, 1 pt for `-32602`.
**Common traps:** numbered-page thinking; treating `""` as "no more results"; forgetting `resources/templates/list`.
**Lesson:** `seasons/season-02/lessons/02-08-server-utilities.md` §4.4 Pagination — the general list pattern.

### Q9 — Reference answer

Six operations MUST include caching hints on `resultType: "complete"` results: `server/discover`, `tools/list`, `prompts/list`, `resources/list`, `resources/templates/list`, and `resources/read`. `ttlMs` (milliseconds) is a freshness hint analogous to HTTP `Cache-Control: max-age`: the client MAY consider the result fresh for that long after receipt; `ttlMs: 0` means the response SHOULD be considered immediately stale (the client MAY re-fetch every time); an absent `ttlMs` SHOULD be assumed to be `0` (older servers only); a negative value SHOULD be ignored and treated as `0` — servers MUST provide `ttlMs >= 0`. MRTR retry results MUST NOT be cached because they depend on inputs (`inputResponses`, `requestState`) that are not part of the cache key — a cache keyed only on method + parameters could serve one user's elicitation answers to another. Interim `input_required` results likewise carry no caching hints. When `notifications/tools/list_changed` arrives while a cached `tools/list` response is still fresh, the notification **invalidates** the cache: the cached response is considered immediately stale, and the client SHOULD re-fetch. TTL and notifications are complementary — TTL avoids refetches between notifications, and the notification acts as an immediate invalidation signal.

**Grading guide:** 4 pts for the six operations, 5 pts for the `ttlMs` semantics (0 / absent / negative; ≥ 0 for servers), 3 pts for the MRTR non-cacheability rationale, 3 pts for notification-while-fresh = invalidate.
**Common traps:** listing only list operations (forgetting `resources/read` and `server/discover`); treating TTL as a guaranteed data-stability window or as a mandatory polling interval; caching the final result of an MRTR retry.
**Lesson:** `seasons/season-02/lessons/02-08-server-utilities.md` §4.5 Caching — `ttlMs` and `cacheScope`.

---

## Section C — Code Comprehension (25 points)

### Q10 — Reference answer

**(a)** The specification states the server MUST NOT emit `notifications/message` for a request that does not include `io.modelcontextprotocol/logLevel`. Line **A** is the violation: `meta.get(..., "info")` silently defaults the level to `"info"`, so the request without the field passes the filter and its `info`-level entries are emitted at line D. The exact fix: `level = meta.get("io.modelcontextprotocol/logLevel")` (no default), then skip emission entirely when `level is None` — e.g., gate line D's loop (and the comparison) on `level is not None`.

**(b)** An unrecognized level value SHOULD cause the server to reject the request with a standard JSON-RPC error: `-32602` (Invalid params). Line **B** is the violation: it coerces the invalid value `"verbose"` to `"warning"` and continues processing. The exact fix: replace lines A/B with strict lookup and an error return — `if level is not None and level not in LOG_LEVELS: return self.error(request["id"], -32602, "Invalid log level")`. (Rejecting invalid levels is a SHOULD, so the fix is required of a conformant server, not merely recommended.)

**(c)** With a requested level of `"warning"`, line D emits the `warning` and `error` entries and suppresses the `debug` entry. The filtering logic itself is conformant: the spec says the server MAY send `notifications/message` **at or above the requested level**, and in the RFC 5424-style severity table `debug` is the lowest and `emergency` the highest, so comparing indexes in the array `LOG_LEVELS` (ordered ascending severity) implements "at or above" correctly. Note the emission ordering is also correct: notifications are written before the final response.

**Grading guide:** (a) 10 pts — must cite the MUST NOT rule, identify line A's silent default as the cause, and give the no-default + skip fix; (b) 8 pts — must cite `-32602` SHOULD-rejection, identify line B's coercion, and give the reject fix; (c) 7 pts — must name the emitted set (`warning`, `error`), the "at or above the requested level" rule, and confirm the ascending-severity index comparison is correct (4 pts for the rule + set, 3 pts for the conformance justification).
**Common traps:** (a) blaming line C or D instead of the default at line A; (b) "fixing" by clamping the level rather than rejecting; (c) claiming lower indexes mean higher severity (RFC 5424 numeric codes go the other way — the spec's table is ordered `debug` → `emergency` by increasing severity, which the array mirrors).
**Lesson:** `seasons/season-02/lessons/02-08-server-utilities.md` §4.1 Logging (per-request log level, error handling, log levels table).
