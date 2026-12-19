# Answer Key — Quiz 02-06

**Chapter:** 02-06 Resources and Resource Templates · **Total:** 100 points · **Pass:** ≥ 80
**Lesson:** `seasons/season-02/lessons/02-06-resources-and-resource-templates.md`

---

## Section A — Multiple Choice (5 points each)

### Q1 — Correct: A

**Why:** Per the spec's Data Types section, text content is `{"uri", "mimeType", "text"}` and binary content is `{"uri", "mimeType", "blob"}` where `blob` is base64-encoded data. Both carry `uri`; `mimeType` is optional on both. **Trap:** B ties the type to the URI scheme — the content type depends on the *bytes*, not the scheme (a `file://` URI can be binary). C invents a size threshold. D confuses resource-level fields (`annotations`, `size` on the Resource descriptor) with contents entries. **Lesson:** `seasons/season-02/lessons/02-06-resources-and-resource-templates.md` §Reading Resources; `server__resources.mdx` §Resource Contents.

### Q2 — Correct: B

**Why:** The spec's Error Handling section: "If the requested resource does not exist, servers **MUST** return a JSON-RPC error with code `-32602` (Invalid Params)... Servers **MUST NOT** return an empty `contents` array for a non-existent resource. An empty array is ambiguous — it could mean the resource exists but has no content, or that it doesn't exist at all." **Trap:** A is the exact anti-pattern the spec calls out. C picks the wrong code (`-32603` is for internal errors, and the spec explicitly permits `data`). D misapplies MRTR — `input_required` is for requesting *additional input*, not for missing resources. **Lesson:** `seasons/season-02/lessons/02-06-resources-and-resource-templates.md` §Error Handling; `server__resources.mdx` §Error Handling.

### Q3 — Correct: C

**Why:** Resource templates use RFC 6570 URI templates. The client expands the template with concrete variable values to construct a concrete resource URI (e.g., `repos/octocat/hello/files/src/main.rs` under the server's scheme), then reads it with an ordinary `resources/read`. Templates are discovered via `resources/templates/list`. **Trap:** A — `resources/read` takes a concrete `uri`, not a template plus variables. B invents a method (`resources/templates/read` doesn't exist). D — `resources/subscribe` was replaced in 2026-07-28, and subscriptions never carried contents. **Lesson:** `seasons/season-02/lessons/02-06-resources-and-resource-templates.md` §Resource Templates; `server__resources.mdx` §Resource Templates.

### Q4 — Correct: D

**Why:** In 2026-07-28, `subscriptions/listen` is the single mechanism: the client lists the URIs it wants in the `resourceSubscriptions` filter, the server MUST send `notifications/subscriptions/acknowledged` first, and every subsequent `notifications/resources/updated` on the stream carries `io.modelcontextprotocol/subscriptionId` (the JSON-RPC id of the `subscriptions/listen` request) so the client can demultiplex. **Trap:** A — `resources/subscribe` was replaced by `subscriptions/listen` (SEP-2575); this is the classic "learned it from an older tutorial" error. C is polling, which defeats the purpose. B describes the pre-2026-07-28 broadcast model. **Lesson:** `seasons/season-02/lessons/02-06-resources-and-resource-templates.md` §Subscriptions; `server__resources.mdx` §Subscriptions, `basic__patterns__subscriptions.mdx`.

### Q5 — Correct: A

**Why:** Per the spec: "When the list of available resources changes, servers that declared the `listChanged` capability **SHOULD** send a notification to clients that have opened a `subscriptions/listen` stream with `resourcesListChanged: true`" — the notification is `notifications/resources/list_changed`, tagged with the subscription id. **Trap:** B confuses list-changed (the set changed) with resource-updated (one resource's contents changed). C/D describe push/reconnect behaviors that don't exist. **Lesson:** `seasons/season-02/lessons/02-06-resources-and-resource-templates.md` §List Changed; `server__resources.mdx` §List Changed Notification.

### Q6 — Correct: B

**Why:** The resources page says servers MAY respond to `resources/read` with an `InputRequiredResult` following the MRTR mechanism; the client gathers the input and retries the *original* request with `inputResponses` and, if provided, `requestState` echoed exactly; the JSON-RPC `id` MUST be different between the initial request and the retry (they are independent requests). **Trap:** A describes the pre-2026-07-28 server-initiated-request pattern that MRTR replaced — the spec says that pattern "is no longer supported." C is the error for a capability the client didn't declare — unrelated. D repeats the forbidden empty-contents anti-pattern. **Lesson:** `seasons/season-02/lessons/02-06-resources-and-resource-templates.md` §MRTR Interaction; `server__resources.mdx` §Reading Resources, `basic__patterns__mrtr.mdx`.

---

## Section B — Short Answer (15 points each)

### Q7 — Reference answer

`TextResourceContents` is for textual resources: it carries `uri`, optional `mimeType` (e.g., `text/plain`, `text/markdown`), and a `text` field with the UTF-8 contents. `BlobResourceContents` is for binary resources (images, PDFs, databases): it carries `uri`, optional `mimeType` (e.g., `image/png`), and a `blob` field with the base64-encoded bytes. The choice depends on the nature of the bytes, not on the URI scheme or size.

A single `resources/read` response MAY contain multiple content entries — the spec's example is reading a directory resource that returns the contents of several files at once. Each entry carries its own `uri` (which may differ from the requested one when a container expands into children).

**Grading guide:** 6 pts for the two types with their payload fields, 4 pts for "nature of the bytes, not scheme/size," 5 pts for the multiple-contents case with the directory example.
**Common traps:** tying text/blob to URI schemes; claiming `mimeType` is required (it's optional); inventing a per-response limit.
**Lesson:** §Reading Resources.

### Q8 — Reference answer

Flow: (1) The client sends a `subscriptions/listen` request whose `notifications` filter lists the target URIs under `resourceSubscriptions` (it can also opt into `resourcesListChanged`, `toolsListChanged`, `promptsListChanged`). (2) The server MUST send `notifications/subscriptions/acknowledged` as the first message on the stream, carrying `io.modelcontextprotocol/subscriptionId` (equal to the `subscriptions/listen` request's JSON-RPC id) and reflecting the subset of the requested filters it agreed to honor — unsupported types are omitted, and the client SHOULD check the acknowledged subset and handle omissions gracefully. (3) Whenever a watched resource changes, the server delivers `notifications/resources/updated` on the stream with the resource `uri` and the same `subscriptionId`; the client then re-reads with `resources/read`.

If a stdio connection terminates and is re-established, the client MUST re-send `subscriptions/listen` — the server holds no subscription state across reconnections.

The old `resources/subscribe` RPC (and the HTTP GET endpoint) was replaced because 2026-07-28 consolidates all server-to-client change notifications into one transport-neutral, per-request stream that works identically on stdio and HTTP and can be demultiplexed by subscription id.

**Grading guide:** 5 pts for the listen→acknowledged→updated→re-read flow, 5 pts for the acknowledged-first MUST + subscriptionId correlation + subset check, 3 pts for the stdio re-establish rule, 2 pts for the one-sentence rationale.
**Common traps:** forgetting the acknowledgment is the FIRST message and mandatory; saying the client "may" re-subscribe after reconnect (it MUST); describing `resources/subscribe` as still current.
**Lesson:** §Subscriptions; `basic__patterns__subscriptions.mdx`.

### Q9 — Reference answer

The server SHOULD NOT use `https://` for this resource. The spec's rule: servers SHOULD use `https://` only when the client is able to fetch and load the resource directly from the web on its own — i.e., it doesn't need to read it via the MCP server. For everything else (including resources the server downloads itself and serves), servers SHOULD prefer another URI scheme or define a custom one, even if the server fetches over the internet internally.

Two other standard schemes MCP defines: `file://` (resources that behave like a filesystem — they need not map to an actual physical filesystem; servers MAY use XDG MIME types like `inode/directory` for non-regular files) and `git://` (Git version-control integration). Custom schemes MUST comply with RFC 3986.

**Grading guide:** 5 pts for the https rule (client-fetchable only), 4 pts for naming `file://` and `git://` with a sentence each, 3 pts for custom schemes + RFC 3986, 3 pts for applying the rule to the scenario (server-served web content → not https).
**Common traps:** saying "it's from the web, so https:// is natural" (that's exactly the case the spec excludes); forgetting custom schemes are allowed.
**Lesson:** §URI Design; `server__resources.mdx` §Common URI Schemes.

---

## Section C — Code Comprehension (25 points)

### Q10 — Reference answer

**(a)** `read_resource(5, "file:///notes/missing.txt")` returns:

```json
{"jsonrpc": "2.0", "id": 5,
 "result": {"resultType": "complete", "contents": []}}
```

This violates: "Servers **MUST NOT** return an empty `contents` array for a non-existent resource. An empty array is ambiguous — it could mean the resource exists but has no content, or that it doesn't exist at all." The server MUST instead return a JSON-RPC error with code `-32602` (Invalid Params), e.g.:

```json
{"jsonrpc": "2.0", "id": 5,
 "error": {"code": -32602, "message": "Resource not found",
           "data": {"uri": "file:///notes/missing.txt"}}}
```

**(b)** `read_resource(6, "file:///notes/todo.txt")`: `text` is not None, so the entry is a `TextResourceContents` — `{"uri": "file:///notes/todo.txt", "mimeType": "text/plain", "text": "buy milk\nship release"}` — the payload is in the `text` field. `read_resource(7, "file:///img/logo.png")`: `text` is None, so the entry is a `BlobResourceContents` — `{"uri": "file:///img/logo.png", "mimeType": "image/png", "blob": "iVBORw0KGgo="}` (base64 of the PNG header bytes) — the payload is in the `blob` field.

**(c)** The interop rule: "For backwards compatibility, clients **SHOULD** also accept `-32002` as a resource not found error, as earlier protocol versions used this code." In 2026-07-28 the correct code is `-32602`, but servers implementing earlier revisions return `-32002` — a client that only recognizes `-32602` would misclassify a legacy server's "not found" as an unknown failure and lose the actionable meaning. (Related: the 2026-07-28 changelog records this exact renumbering, `-32002` → `-32602`, SEP-2164.)

**Grading guide:** 9 pts for (a) — the exact returned message, the violated rule, and the correct -32602 error with `data.uri`; 8 pts for (b) — correct types, payload fields, and values (base64 of the given bytes is a nice-to-have; the field names are the point); 8 pts for (c) — the -32002 backward-compatibility rule and why it matters.
**Common traps:** (a) "fixing" the code by returning `isError` (that's a tool concept, not a resources concept) or by returning `null` contents; (b) claiming the PNG entry is TextResourceContents because "uri is a file"; (c) claiming the server should still send `-32002` (it's a legacy code — 2026-07-28 servers send `-32602`; it's the *client* that should accept both).
**Lesson:** §Error Handling; §Reading Resources; `server__resources.mdx` §Error Handling, §Resource Contents.

---
*End of answer key.*
