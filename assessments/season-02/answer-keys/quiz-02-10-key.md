# Answer Key — Quiz 02-10

**Chapter:** 02-10 Progress, Cancellation, Pagination, and Tasks · **Total:** 100 points · **Pass:** ≥ 80
**Lesson:** `seasons/season-02/lessons/02-10-progress-cancellation-pagination-tasks.md`

---

## Section A — Multiple Choice (5 points each)

### Q1 — Correct: A

**Why:** The client includes a `progressToken` in the request's `params._meta`; tokens MUST be a string or integer, are chosen by the client, and MUST be unique across all active requests. The server MAY then send `notifications/progress` with the original token, the current `progress` value, an optional `total`, and an optional `message` — emission and frequency are entirely at the server's discretion, and it MAY omit the total when unknown. **Traps:** B invents a subscribe method; C converts MAY into MUST and invents a fixed interval; D contradicts the rule that `progress` MUST increase with each notification, even if the total is unknown.
**Lesson:** `seasons/season-02/lessons/02-10-progress-cancellation-pagination-tasks.md` §Progress (Progress Flow, Behavior Requirements).

### Q2 — Correct: B

**Why:** On Streamable HTTP, each request has its own response stream, so closing the SSE response stream is an unambiguous cancellation signal: the server MUST treat the client disconnect as cancellation of that request, and no `notifications/cancelled` message is required or expected. (`notifications/cancelled` is the stdio mechanism, where there is no per-request stream to close.) **Traps:** A applies the stdio rule to HTTP — the core protocol defines no client-to-server notifications over Streamable HTTP; C invents a DELETE-with-id (DELETE at the MCP endpoint is legacy traffic that a modern server SHOULD answer with 405); D is wrong — cancellation exists on both transports.
**Lesson:** `seasons/season-02/lessons/02-10-progress-cancellation-pagination-tasks.md` §Cancellation (Transport-Specific Cancellation).

### Q3 — Correct: C

**Why:** Cancellation notifications are "fire and forget," and invalid ones — unknown request IDs, already-completed requests, malformed notifications — SHOULD be ignored, precisely because network latency means a cancellation can arrive after processing completed and a response was already sent. The client SHOULD ignore any response to the cancelled request that arrives afterward. **Traps:** A turns a notification into an error-exchange; B re-executes work to cancel it; D invents an acknowledgment response the spec never defines (and for a genuinely cancelled request the server SHOULD NOT send a response at all).
**Lesson:** `seasons/season-02/lessons/02-10-progress-cancellation-pagination-tasks.md` §Cancellation (Behavior Requirements, Timing Considerations, Error Handling).

### Q4 — Correct: B

**Why:** The `2026-07-28` cancellation page restricts server-sent cancellation to exactly one purpose: a server MUST send `notifications/cancelled` referencing a `subscriptions/listen` request ID when it tears down that subscription stream, and servers MUST NOT send it for any other purpose. **Traps:** A and C generalize it into a server-side abort mechanism; D is tempting because the notification is overwhelmingly client-sent — but the subscription-teardown case is a genuine server-side use.
**Lesson:** `seasons/season-02/lessons/02-10-progress-cancellation-pagination-tasks.md` §Cancellation (server-sent cancellation rules); §Subscriptions (cancellation).

### Q5 — Correct: B

**Why:** SEP-2663 moved tasks out of the core protocol into the official extension `io.modelcontextprotocol/tasks`: the blocking `tasks/result` method is replaced with polling via `tasks/get` plus a new `tasks/update` for client-to-server input; `tasks/list` is removed; and servers may return task handles **unsolicited** — without per-request opt-in (no `task` field needed in the request). The extension is advertised through the `extensions` capability map (e.g., `"io.modelcontextprotocol/tasks": {}`). **Traps:** A describes the `2025-11-25` core feature; C confuses the tasks redesign with the SEP-2577 deprecations (Roots/Sampling/Logging — tasks were never deprecated); D invents a `_meta` negotiation field.
**Lesson:** `seasons/season-02/lessons/02-10-progress-cancellation-pagination-tasks.md` §Tasks (The `2026-07-28` Extension, SEP-2663).

### Q6 — Correct: C

**Why:** The task status lifecycle: tasks MUST begin in `working`; from `working` a task MAY move to `input_required`, `completed`, `failed`, or `cancelled`; from `input_required` it MAY move to `working`, `completed`, `failed`, or `cancelled`; and tasks in a terminal state (`completed`, `failed`, `cancelled`) MUST NOT transition to any other status. So `completed` → `working` is invalid; the other three options are all legal transitions. **Traps:** learners who never internalized that terminal means terminal are drawn to C precisely because "resume a completed task" sounds plausible; each of A, B, D is a legal edge in the state diagram.
**Lesson:** `seasons/season-02/lessons/02-10-progress-cancellation-pagination-tasks.md` §Tasks (Task Status Lifecycle, state diagram).

---

## Section B — Short Answer (15 points each)

### Q7 — Reference answer

Client side: to receive progress updates, the client includes a `progressToken` in the request's `params._meta` — a string or integer, chosen by any means, but MUST be unique across all active requests. Server side: it MAY send `notifications/progress` carrying the original `progressToken`, the current `progress` value, an optional `total`, and an optional `message` (which SHOULD be relevant human-readable information); `progress` and `total` MAY be floating point. The `progress` value MUST increase with each notification, even if the total is unknown. Two behavior requirements: progress notifications MUST only reference tokens that were provided in an active request and are associated with an in-progress operation; and a server receiving a request with a token MAY choose not to send any notifications at all, MAY send them at whatever frequency it deems appropriate, and MAY omit the total if unknown. After the operation completes, progress notifications MUST stop. Timeouts: implementations SHOULD establish timeouts on all sent requests; when a progress notification for a request arrives, an implementation MAY reset the timeout clock (progress implies work is actually happening) — but it SHOULD always enforce a maximum timeout regardless of progress notifications, to bound the impact of a misbehaving peer.

**Grading guide:** 4 pts for the client side (field, location, type, uniqueness), 4 pts for the server side (fields, optionality, discretion), 3 pts for the MUST-increase rule and the token-reference requirements, 4 pts for post-completion MUST-stop plus the MAY-reset/SHOULD-maximum timeout interplay.
**Common traps:** "the server must send progress"; equal `progress` values across notifications; unbounded timeout extension.
**Lesson:** `seasons/season-02/lessons/02-10-progress-cancellation-pagination-tasks.md` §Progress (Progress Flow, Behavior Requirements, Implementation Notes).

### Q8 — Reference answer

`2025-11-25` core: the requestor augments a request by adding a `task` field to the request params (optionally with a `ttl` in milliseconds); the receiver responds immediately with a `CreateTaskResult` containing task data (`taskId`, `status: "working"`, timestamps, `ttl`, optional `pollInterval`) but **not** the operation result. The requestor polls status with `tasks/get`, and retrieves the final result with the blocking `tasks/result` (which blocks until a terminal status, and returns exactly what the underlying request would have returned, including JSON-RPC errors); status notifications (`notifications/tasks/status`) were optional and requestors MUST NOT rely on them; `tasks/list` and `tasks/cancel` also existed. `2026-07-28` extension (SEP-2663): tasks live in the official extension `io.modelcontextprotocol/tasks`; the blocking `tasks/result` method was **replaced** with polling via `tasks/get` (final result data now arrives through polling) plus a new **`tasks/update`** method for client-to-server input (replacing the old `input_required`-status exchange via `tasks/result` streams); **`tasks/list` was removed**; and servers may return task handles **unsolicited** — a task handle can come back without the client opting in per request with a `task` field. Advertisement moved from the core `tasks` capability (declared during the removed initialization handshake) to the `extensions` capability map — e.g., `"extensions": { "io.modelcontextprotocol/tasks": {} }` in the server's capabilities.

**Grading guide:** 4 pts for the `2025-11-25` shape (task field, CreateTaskResult, `tasks/get` + blocking `tasks/result`), 4 pts for the `2026-07-28` replacements (`tasks/get` polling, `tasks/update`, no `tasks/result`), 3 pts for `tasks/list` removal and unsolicited handles, 4 pts for `extensions` capability-map advertisement.
**Common traps:** claiming tasks were deprecated (they were redesigned, not deprecated); forgetting `tasks/update`; advertising tasks via the legacy `capabilities.tasks` map.
**Lesson:** `seasons/season-02/lessons/02-10-progress-cancellation-pagination-tasks.md` §Tasks (Creating Tasks, Getting Tasks, Retrieving Task Results; The `2026-07-28` Extension).

### Q9 — Reference answer

Return a task handle when the operation is expensive or long-running (minutes, not milliseconds), when it wraps an external job API whose completion is asynchronous, or when the host application wants control returned early — e.g., so the model can continue with other work while the batch executes. Immediate results suit fast, cheap operations; making every call a task would force needless polling. With a task handle, the requestor polls `tasks/get` and SHOULD respect the receiver-provided `pollInterval` when determining polling frequency, continuing until a terminal status (`completed`, `failed`, or `cancelled`) or an `input_required` status; it must not rely on the optional status notifications, and once a task completes it retrieves the final result per the extension's polling model (in the legacy model, via `tasks/result`, which returns exactly what the underlying request would have returned — success result or JSON-RPC error). Security obligation: task IDs are the primary handle for task state and results, so when an authorization context is available the receiver MUST bind tasks to that context and MUST reject `tasks/get`/`tasks/update`/`tasks/cancel` requests for tasks belonging to a different authorization context (and scope `tasks/list` results accordingly — moot in `2026-07-28`, where `tasks/list` no longer exists, but the binding duty remains); without context binding, task IDs must be cryptographically secure with enough entropy to prevent guessing.

**Grading guide:** 4 pts for the return-a-handle criteria (expensive/batch/external job API/return control early), 4 pts for the polling discipline (`tasks/get`, respect `pollInterval`, terminal statuses, don't rely on notifications), 4 pts for result retrieval under the extension model, 3 pts for the authorization-context binding obligation.
**Common traps:** polling without respecting `pollInterval`; relying on `notifications/tasks/status`; skipping the auth-context binding of task IDs.
**Lesson:** `seasons/season-02/lessons/02-10-progress-cancellation-pagination-tasks.md` §Tasks (Definitions, Getting Tasks, Security Considerations).

---

## Section C — Code Comprehension (25 points)

### Q10 — Reference answer

**(a)** Message 5 calls `tasks/result`, which SEP-2663 removed. Functionally it was replaced by **polling via `tasks/get`**: the requestor keeps polling task status, and the final result of the underlying request is obtained through the polling path rather than through a separate blocking call; for client-to-server input during a task, the extension adds **`tasks/update`**. The other method removed at the same time was **`tasks/list`**.

**(b)** `pollInterval` (in milliseconds, here 5000) is the receiver's suggested interval between status checks; requestors SHOULD respect it when determining polling frequency. The client should continue polling `tasks/get` until the task reaches a terminal status — `completed`, `failed`, or `cancelled` — or until it encounters `input_required` (legacy: it then pre-emptively calls `tasks/result`; extension: it supplies input via `tasks/update`). It must not stop merely because a notification arrived, since status notifications are optional.

**(c)** A `2026-07-28` server advertises tasks support via the `extensions` capability map in its capabilities: `"extensions": { "io.modelcontextprotocol/tasks": {} }` (possibly with per-extension settings), e.g., in its `server/discover` result. The unsolicited-handle change means message 1 no longer needs the `"task": { "ttl": 60000 }` field: servers may return a task handle (in the response) without per-request opt-in, whereas in `2025-11-25` the requestor augmented the request with `task` and the receiver returned `CreateTaskResult` only in that two-phase pattern.

**Grading guide:** (a) 9 pts — name `tasks/result` (3), its replacement by `tasks/get` polling + `tasks/update` for input (4), and `tasks/list` as the co-removed method (2); (b) 8 pts — SHOULD respect `pollInterval` (4) and poll until `completed`/`failed`/`cancelled` (or `input_required`) (4); (c) 8 pts — `extensions` capability map with `io.modelcontextprotocol/tasks` (4) and the no-per-request-opt-in consequence for message 1 (4).
**Common traps:** (a) answering `tasks/cancel` (that operation is not what the sequence removed) or forgetting `tasks/update`; (b) treating `pollInterval` as MUST or inventing a client-side fixed interval; (c) advertising via the legacy `capabilities.tasks` block or claiming the client must still send the `task` field.
**Lesson:** `seasons/season-02/lessons/02-10-progress-cancellation-pagination-tasks.md` §Tasks (The `2026-07-28` Extension, Getting Tasks, Capabilities/Advertisement).
