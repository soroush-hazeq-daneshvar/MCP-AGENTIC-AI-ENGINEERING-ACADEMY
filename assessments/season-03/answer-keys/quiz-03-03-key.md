# Answer Key — Quiz 03-03

**Chapter:** 03-03 Resources, Templates, and Subscriptions · **Total:** 100 points · **Pass:** ≥ 80
**Lesson:** `seasons/season-03/lessons/03-03-resources-templates-subscriptions.md`

---

## Section A — Multiple Choice (5 points each)

### Q1 — Correct: B

**Why:** Listing is cheap: your function is **not** called during `resources/list`, only during `resources/read`, and only for the URI that was asked for. Expose a thousand resources and you pay for the ones somebody opens — the listing carries only the name, URI, description, and MIME type. **Trap:** A is the performance trap the docs explicitly warn about; C confuses registration (which runs the decorator, not the function) with execution; D — templates are listed as patterns, and even then no function runs. **Lesson:** `seasons/season-03/lessons/03-03-resources-templates-subscriptions.md` §Resources and `@mcp.resource`; SDK docs (mcp 2.4.0) `docs_servers_resources.md` §Your first resource (tip box).

### Q2 — Correct: A

**Why:** The placeholders and the parameters have to agree. Rename the function parameter while the URI keeps `{user_id}` and the decorator refuses **at import time** — `ValueError: Mismatch between URI parameters {'user_id'} and function parameters {'user'}` — before any client gets near it. A mismatch can only ever be a bug, so the SDK makes it impossible to start the server with one. **Trap:** B/D assume the bug survives to runtime; C invents a silent fallback. **Lesson:** §URI Templates; SDK docs `docs_servers_resources.md` §Resource templates (check box).

### Q3 — Correct: C

**Why:** `bytes` becomes a `BlobResourceContents` instead of a `TextResourceContents`, with your bytes base64-encoded in its `blob` field. The rule: `str` is sent as-is as text, `bytes` becomes a base64 blob, and anything else JSON-serialisable becomes JSON text. **Trap:** A assumes decoding (bytes need not be valid UTF-8); B — resources can return any of the three shapes; D invents a byte-array JSON encoding. **Lesson:** §MIME Types and Binary Content; SDK docs `docs_servers_resources.md` §What you return.

### Q4 — Correct: D

**Why:** `mime_type` is yours to declare and defaults to `text/plain`; the SDK **never inspects what you return to guess it**, so a `dict` resource you don't label is still advertised as plain text (the SDK serialises it to JSON text for the contents, but the advertisement says plain text). If you want `application/json`, say so in the decorator. **Trap:** A is exactly the inspection the docs say does not happen; B — the field is always present in the listing; C is not a MIME type. **Lesson:** §MIME Types and Binary Content; SDK docs `docs_servers_resources.md` §What you return (final tip).

### Q5 — Correct: D

**Why:** At `2026-07-28` the standalone HTTP GET stream and `resources/subscribe` are replaced by `subscriptions/listen`: the client opens one long-lived stream naming the notification kinds it wants, and `MCPServer` serves it out of the box. You publish with `await ctx.notify_resource_updated(uri)`, which reaches every open stream that subscribed to that URI — no subscribers, no work. **Trap:** A is the pre-2026 method; B — publishing is filtered per stream, not broadcast to every connection; C is polling, which is exactly what subscriptions replace. **Lesson:** §Subscriptions: Publishing and Listening; SDK docs `docs_handlers_subscriptions.md` §Publish it from the tool.

### Q6 — Correct: B

**Why:** A URI with a `{placeholder}` makes the registration a **template**: it leaves `resources/list` and shows up in `resources/templates/list` as a pattern (`uriTemplate`) rather than an address — there is no single resource to list until someone supplies the parameter. The client fills in the placeholder and reads a concrete URI; one function answers all of them. **Trap:** A keeps the template in the wrong list and swaps the field name; C double-lists it; D — templates are very much listed, just in their own house. **Lesson:** §URI Templates; SDK docs `docs_servers_resources.md` §Resource templates.

---

## Section B — Short Answer (15 points each)

### Q7 — Reference answer

The contract: every `{placeholder}` in the URI must have a **matching parameter on the function** (`{user_id}` ↔ `user_id: str`); a `Context` parameter is injected without ever being treated as a URI parameter. A mismatch is detected **at import time** (`ValueError: Mismatch between URI parameters ... and function parameters ...`) — the safe timing, because a mismatch can only be a bug, and failing at import makes it impossible to start a broken server. Beyond simple placeholders, the syntax is RFC 6570: `{+path}` matches multi-segment values (path-like), `{?q,lang}` declares optional query parameters; the SDK also applies path-safety checks to extracted values by default (path traversal in extracted values is rejected). In the `resources/read` result, the `uri` is the **concrete** URI the client asked for (`users://42/profile`), never the template — the doc's example shows exactly that.

**Grading guide:** 3 pts the match rule (+ Context exemption), 3 pts import-time `ValueError` and why that timing is right, 4 pts `{+path}` and `{?q,lang}` with correct meanings, 2 pts path-safety default, 3 pts concrete-URI-in-result. **Common traps:** "mismatch fails on first read" (import time); "the result echoes the template" (it echoes the concrete URI); describing `{+path}` as optional (that's `{?...}`; `{+}` is multi-segment). **Lesson:** §URI Templates; SDK docs `docs_servers_resources.md` §Resource templates.

### Q8 — Reference answer

- `str` → sent as-is: a `TextResourceContents` with your string in `text` (the common case).
- `bytes` → a `BlobResourceContents` with the bytes base64-encoded in `blob`.
- Anything else JSON-serialisable (dict, list, Pydantic model, dataclass) → serialized to **JSON text** and delivered as text contents.

`mime_type` defaults to `text/plain` and is yours to declare; the SDK never inspects the return value to guess it, so an unlabelled `dict` is advertised as plain text. For registrations without a function, `mcp.server.mcpserver.resources` ships ready-made classes — `TextResource`, `BinaryResource`, `FileResource`, `HttpResource`, `DirectoryResource` — registered with `mcp.add_resource(...)`. `HttpResource` assumes **JSON**, so you must declare the `mime_type` (e.g., `image/png`) when it fetches a binary file.

**Grading guide:** 6 pts the three return shapes (2 each, naming the contents variant), 3 pts the mime rule (default + never inspects), 4 pts the ready-made classes (names + `add_resource`), 2 pts the `HttpResource` JSON assumption and its override. **Common traps:** "bytes are decoded as UTF-8" (base64 blob); "the SDK labels the dict as application/json" (it doesn't — you must); listing only some resource classes. **Lesson:** §MIME Types and Binary Content; SDK docs `docs_servers_resources.md` §What you return.

### Q9 — Reference answer

Server side: `await ctx.notify_resource_updated(uri)` (and siblings `notify_tools_changed()`, `notify_prompts_changed()`, `notify_resources_changed()`) reach **`subscriptions/listen` streams only** — every subscribed stream at once, and a no-op when nobody is listening. Pre-2026 clients that called `resources/subscribe` are served by `ctx.session.send_resource_updated(uri)` (and the `send_*_list_changed()` siblings). The recommended pattern calls **both**: each does nothing when there is nobody to tell, so one publish covers both eras. Client side: entering `async with client.listen(...)` sends the request and **waits for the server's acknowledgment**, so the stream is live when the block starts and every change from that moment on reaches the watcher. Events are **cues, not payloads** — an event says *what* changed, never *how*, so the handler refetches (`read_resource` / `list_tools`); `sub.honored` is the filter the server agreed to deliver. No replay: a dropped stream is gone, events published while disconnected are not queued — after a clean end or a `SubscriptionLost` drop, the client re-listens and refetches.

**Grading guide:** 4 pts the two server-side methods and which connections each reaches, 2 pts the call-both pattern with the no-op rationale, 4 pts client side (acknowledgment on entry, events-as-cues, `honored`), 3 pts the no-replay rule and re-listen/refetch, 2 pts for naming `SubscriptionLost` or the clean-end/drop distinction. **Common traps:** "notify_* reaches every connected client" (only subscribed streams, only the kinds they asked for); "events carry the new content" (never — refetch); "the server queues missed events" (no replay log). **Lesson:** §Subscriptions: Publishing and Listening; SDK docs `docs_handlers_subscriptions.md` (whole page) and `docs_client_subscriptions.md` §Watching the stream, §Streams end.

---

## Section C — Code Comprehension (25 points)

### Q10 — Reference answer

**(a)** `catalog` (URI `art://catalog`, no placeholder) appears in **`resources/list`** with `uri: "art://catalog"`. `liner_notes` and `cover_art` (URIs with `{...}` placeholders) are **templates**: they appear in **`resources/templates/list`** with `uriTemplate` values `"art://{artist}/{track}"` and `"art://cover/{track_id}"`. None of the three functions executes while building either listing: a resource function runs only during `resources/read`, and only for the URI that was asked for — listing carries only the metadata (name, URI/template, description, MIME type).

**(b)** `result.contents[0]` is a `TextResourceContents` with:
- `uri = "art://nina/so-blue"` — the **concrete** URI the client asked for, not the template;
- `mime_type = "text/plain"` — the default, since the decorator declared none;
- `text = "nina — so-blue: recorded live in one take"` — exactly what the function returned for the matched values (`artist="nina"`, `track="so-blue"`).

**(c)** `cover_art` returns `bytes`, so the client receives a **`BlobResourceContents`** with the PNG bytes base64-encoded in its `blob` field. What is wrong with the advertisement: the listing says `mimeType: "text/plain"` — the default — because the SDK never inspects what you return to guess the type. A PNG advertised as plain text misleads clients. The one-line fix is to declare it in the decorator: `@mcp.resource("art://cover/{track_id}", mime_type="image/png")`.

**Grading guide:** (a) 8 pts — catalog in `resources/list` (2), both others in `resources/templates/list` with `uriTemplate` (3), no function runs during listing with the rule (3). (b) 8 pts — concrete URI (3), `text/plain` default (2), exact text with matched parameters (3). (c) 9 pts — `BlobResourceContents` + base64 `blob` (3), the wrong `mimeType` advertisement + the never-inspects rule (3), the `mime_type="image/png"` fix (3). **Common traps:** listing templates in `resources/list`; echoing the template URI in the read result; claiming the SDK advertises `image/png` because it saw `bytes` (it never inspects); claiming the read result carries the raw bytes unencoded (base64 in `blob`). **Lesson:** `seasons/season-03/lessons/03-03-resources-templates-subscriptions.md` §Resources and `@mcp.resource`, §URI Templates, §MIME Types and Binary Content; SDK docs `docs_servers_resources.md` (whole page).

---
*End of answer key.*
