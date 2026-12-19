# Season 02 Remediation Bank

**Scope:** This bank covers chapters 02-01 through 02-06 (protocol engineering, architecture, messages, lifecycle, tools, resources). Remediation sections for later chapters (02-07 onward) are maintained alongside those chapters' assessments.

**Purpose:** If you scored below 80 on a chapter quiz, this file helps you identify what went wrong, re-study the specific lesson section, complete a targeted re-practice exercise, and retake the quiz after at least 24 hours. This is not a punishment — it is the standard engineering loop: identify the gap, close it, verify it is closed.

**How to use this file:**

1. Find the chapter you failed below.
2. Read the misconception patterns. Each has a one-line diagnostic question — try to answer it from memory.
3. If you cannot answer a diagnostic question confidently, you have found your gap.
4. Re-read the exact lesson section listed for that gap.
5. Complete the re-practice exercise. Do not skip it — reading alone does not close conceptual gaps.
6. Wait **at least 24 hours** from completing the exercise, then retake the quiz.
7. If you fail again, repeat the cycle for the same gap at greater depth, and consider writing a short explanation of the concept in your own words before retaking.

**A note on revisions:** every gap pattern below names the protocol revision it concerns. Before re-reading, remind yourself which revision you are studying: `2026-07-28` (per-request, stateless — the primary target of this season) or `2025-11-25` (initialize-based — the legacy interop path). Most Season 02 failures come from mixing the two.

---

## Chapter 02-01 — Protocol Engineering and MCP Design Philosophy

**If you scored below 80 on quiz 02-01, you likely have one of these gaps:**

**Gap 1.1 — "MCP still has an initialize handshake."**
- *Diagnostic:* In revision 2026-07-28, what must a client do before its first `tools/call`?
- If you said "initialize first," you have this gap. The answer: nothing protocol-level — the first request may be the `tools/call` itself, as long as its `params._meta` carries the required `io.modelcontextprotocol/protocolVersion` and `io.modelcontextprotocol/clientCapabilities`.
- **Re-read:** `seasons/season-02/lessons/02-01-protocol-engineering-and-mcp-design-philosophy.md` §The Per-Request Model (2026-07-28); spec `basic__versioning.mdx` §Protocol Version Negotiation.
- **Re-practice:** Write (on paper or in code) a client that makes an inline `tools/list` call with a valid `_meta` and **no initialize**. Then write the same client's first three messages for the legacy 2025-11-25 model and label which parts no longer exist.

**Gap 1.2 — "The N×M problem is about performance."**
- *Diagnostic:* With 11 AI applications and 6 tool providers, how many bespoke integrations exist without a protocol? How many protocol implementations with one?
- If you answered anything other than 66 and 17 without hesitation, you have this gap. The problem is *integration cost structure* (multiplicative → additive), not runtime speed.
- **Re-read:** §The N×M Interoperability Problem.
- **Re-practice:** For a system with 15 clients and 9 servers, compute both numbers. Then write one sentence explaining why the protocol solution scales linearly while the pairwise solution scales multiplicatively, and one sentence naming a cost the protocol does not remove.

**Gap 1.3 — "MCP = JSON-RPC, so whatever JSON-RPC says goes."**
- *Diagnostic:* Does MCP support JSON-RPC batching? Which revision answers that question?
- If you said "yes, JSON-RPC 2.0 defines it" without naming a revision, you have this gap. MCP removed batching in `2025-06-18`; MCP also constrains `params` to named objects and forbids `null` request ids.
- **Re-read:** §Base Protocol — What MCP Changed; §Revision Timeline.
- **Re-practice:** Make a three-column table — "JSON-RPC 2.0 base," "MCP 2024-11-05," "MCP 2026-07-28" — and fill in five rows: batching, positional params, null ids, `_meta` on requests, initialize handshake. Cite the revision that changed each cell.

**Gap 1.4 — "SHOULD is just a polite MUST."**
- *Diagnostic:* Per RFC 2119, what is the difference between MUST, SHOULD, and MAY?
- If you could not state that SHOULD permits documented, carefully-weighed deviation while MUST is absolute and MAY is truly optional, you have this gap.
- **Re-read:** §RFC 2119 Keyword Semantics.
- **Re-practice:** Find three normative statements in the MCP spec (e.g., "Servers MUST implement server/discover", "Clients SHOULD include clientInfo", "Servers MAY return multiple resource contents"). For each, write what an implementation may legitimately do — and what it must never do.

**Gap 1.5 — "Extensions are just extra methods."**
- *Diagnostic:* What does the extension identifier `io.modelcontextprotocol/tasks` tell you, and where is it negotiated?
- If you did not say "a prefixed identifier in the `extensions` map of capabilities — client side per request, server side in `server/discover`," you have this gap.
- **Re-read:** §The Extension System; spec `basic__versioning.mdx` §Extension Negotiation.
- **Re-practice:** Write the JSON a client sends to advertise the Tasks extension (`io.modelcontextprotocol/tasks`) in `clientCapabilities`, and the JSON a server returns in `server/discover` to advertise it. Explain what happens when only one side supports it (the supporting party MUST revert to core behavior or reject).

---

## Chapter 02-02 — Core Architecture: Hosts, Clients, Servers

**If you scored below 80 on quiz 02-02, you likely have one of these gaps:**

**Gap 2.1 — "The host and the client are the same thing."**
- *Diagnostic:* Name three things only the host does, and two things only the client does.
- If you could not separate them (host: creates clients, enforces consent/security policies, handles authorization decisions, coordinates the LLM, aggregates context; client: 1:1 with one server, attaches version/capabilities to every request, routes messages, maintains server-to-server security boundaries), you have this gap.
- **Re-read:** `seasons/season-02/lessons/02-02-core-architecture-hosts-clients-servers.md` §Host, Client, and Server Roles.
- **Re-practice:** Draw the architecture diagram for a host running 3 servers (e.g., files, database, web APIs). Label: which box enforces consent, which box holds the full conversation, which boxes see only slices of context, and how many client instances exist.

**Gap 2.2 — "The connection is the session."**
- *Diagnostic:* A server caches the client's capabilities from the first request on a connection and reuses them for later requests on that connection. Which rule does this violate, and what should it do instead?
- If you did not immediately cite "servers MUST NOT rely on prior requests over the same connection to establish context; every request supplies this metadata in `_meta`," you have this gap.
- **Re-read:** §The 2026-07-28 Stateless Model; spec `basic__index.mdx` §Statelessness.
- **Re-practice:** Write the per-request checklist a stateless server runs on *every* request: read `_meta`, check protocol version, read `clientCapabilities`, refuse undeclared capabilities (`-32021`). Then explain why this makes horizontal load balancing trivial.

**Gap 2.3 — "One client can talk to several servers — it's just a connection pool."**
- *Diagnostic:* A host connects to 4 servers. How many client instances, and why exactly that many?
- If you said fewer than 4, you have this gap. Each client communicates with exactly one server — the 1:1 rule is a trust-boundary decision, not a resource decision.
- **Re-read:** §One Client per Server.
- **Re-practice:** List three concrete engineering benefits of the 1:1 rule (e.g., per-server consent, blast-radius isolation, independent lifecycle). Then describe what breaks if one client multiplexed two servers: whose capabilities apply, whose permissions gate a call, whose crash kills whom?

**Gap 2.4 — "Servers can see the conversation — that's how they get context."**
- *Diagnostic:* Which design principle forbids servers from reading the whole conversation, and who enforces it?
- If you did not cite principle #3 ("servers should not be able to read the whole conversation, nor see into other servers") with the host as enforcer, you have this gap.
- **Re-read:** §Trust Model; §Design Principles.
- **Re-practice:** Write a two-paragraph threat model: (1) what a malicious server could learn if it saw the full conversation and other servers' data; (2) how the host's context-filtering and 1:1 client structure block each attack.

**Gap 2.5 — "MCP copied LSP's handshake."**
- *Diagnostic:* What exactly did MCP take from LSP, and what did it explicitly not take?
- If you attributed any wire-format or handshake mechanism to LSP, you have this gap. MCP took the *pattern* — one standard integration surface for a whole ecosystem of applications — not LSP's messages.
- **Re-read:** §LSP Comparison.
- **Re-practice:** Write three sentences: what LSP standardized, what MCP standardized, and what both achieve by making integration cost additive instead of multiplicative.

---

## Chapter 02-03 — MCP Messages

**If you scored below 80 on quiz 02-03, you likely have one of these gaps:**

**Gap 3.1 — "params can be positional — JSON-RPC allows it."**
- *Diagnostic:* A client sends `"params": ["get_weather", {"city": "Berlin"}]` to `tools/call`. What happens?
- If you did not say "the request fails schema validation — MCP params are named objects only — and the server rejects it with `-32602` (Invalid params)," you have this gap.
- **Re-read:** `seasons/season-02/lessons/02-03-mcp-messages.md` §Named Parameters Only.
- **Re-practice:** Write the `tools/call` request for `get_weather(city="Berlin")` in both forms — positional (invalid) and named (valid). Annotate the positional one with exactly which named keys the server will fail to find.

**Gap 3.2 — "A missing resultType is an error."**
- *Diagnostic:* A result arrives from an earlier-protocol server with no `resultType`. What MUST the client do?
- If you said anything other than "treat the absent field as `"complete"`," you have this gap. This is a MUST-level backward-compatibility rule.
- **Re-read:** §ResultType; spec `basic__index.mdx` §Responses (ResultType).
- **Re-practice:** Write a 10-line result handler that: defaults missing `resultType` to `"complete"`, dispatches `"complete"` and `"input_required"`, and treats any unrecognized value as invalid (also a MUST).

**Gap 3.3 — "Batching is still a thing."**
- *Diagnostic:* Which revision removed batching, and what does a client do if it has many requests to send?
- If you could not name `2025-06-18` and "send each request as an individual message, correlated by id," you have this gap.
- **Re-read:** §Batching Removed.
- **Re-practice:** Write the wire frames (one JSON document per message) for two `tools/call` requests sent back-to-back over stdio. Explain how the client correlates the two responses without batching.

**Gap 3.4 — "All server errors live in -32xxx."**
- *Diagnostic:* Where do `-32020`..`-32099` come from, where do `-32000`..`-32019` come from, and where SHOULD a new application-defined error code go?
- If you did not say "spec-reserved range / legacy implementation range / outside the JSON-RPC reserved range entirely," you have this gap.
- **Re-read:** §Error Taxonomy; §Error Code Allocation Policy.
- **Re-practice:** Build a table with one row per code: `-32700`, `-32600`, `-32601`, `-32602`, `-32603`, `-32020`, `-32021`, `-32022`, `-32002` (legacy). Columns: code, meaning, who may emit it today.

**Gap 3.5 — "Notifications deserve a reply, even an ack."**
- *Diagnostic:* What does an MCP implementation send in reply to a notification?
- If you said anything other than "nothing — the receiver MUST NOT send a response, and notifications MUST NOT include an id," you have this gap.
- **Re-read:** §Message Classification (notifications); spec `basic__index.mdx` §Notifications.
- **Re-practice:* Classify these five wire messages as request / notification / result / error: (1) has `method`, no `id`; (2) has `method` and `id`; (3) has `id` and `result`; (4) has `id` and `error`; (5) has `method`, `id`, and `error`. For each, state whether any reply is owed.

---

## Chapter 02-04 — Connection Lifecycle and Negotiation

**If you scored below 80 on quiz 02-04, you likely have one of these gaps:**

**Gap 4.1 — "You must call server/discover before anything else."**
- *Diagnostic:* Who MUST implement `server/discover`, and who MAY call it?
- If you reversed either side (servers MUST implement; clients MAY call — optional, useful for up-front discovery or as a stdio probe), you have this gap.
- **Re-read:** `seasons/season-02/lessons/02-04-connection-lifecycle-and-negotiation.md` §server/discover; spec `basic__versioning.mdx` §Protocol Version Negotiation.
- **Re-practice:** Write two first-contact sequences for a modern client: (a) discover-first, (b) inline `tools/call`-first with `-32022` handling. Note what is identical in both (per-request `_meta`).

**Gap 4.2 — "A version mismatch is a generic error."**
- *Diagnostic:* A client requests `2025-06-18`; the server supports `2026-07-28` and `2025-11-25`. What exact error, with what `data`, and what does the client do next?
- If you did not say "`-32022` UnsupportedProtocolVersionError with `data.supported`, then the client SHOULD retry with a mutually supported version or surface an error," you have this gap.
- **Re-read:** §Version Mismatch Handling.
- **Re-practice:** Write the full JSON error response for that scenario, then the client's retry request with the corrected `_meta`. Include `requested` in the error `data`.

**Gap 4.3 — "Legacy servers will tell you they're legacy."**
- *Diagnostic:* On stdio, how does a dual-era client distinguish a legacy server from a modern one, and which error means "stay modern" rather than "fall back"?
- If you did not say "probe with `server/discover`; a DiscoverResult or `-32022` means modern/dual-era — anything else (non-modern error or timeout) means fall back to initialize," you have this gap.
- **Re-read:** §Dual-Era Interoperability; spec `basic__versioning.mdx` §Backward Compatibility with Initialization-Based Versions.
- **Re-practice:* Write the decision tree for a dual-era client's first contact on stdio, covering all four outcomes: DiscoverResult, `-32022`, other error, timeout. Then write the two-sentence version for HTTP (attempt modern request; inspect the 400 body before falling back).

**Gap 4.4 — "Extensions negotiate like methods — just call them."**
- *Diagnostic:* Where does a client declare the `io.modelcontextprotocol/tasks` extension, and where does the server declare it?
- If you did not say "client: `extensions` map inside `clientCapabilities` in `_meta`, per request; server: `extensions` map in the `server/discover` result," you have this gap.
- **Re-read:** §Extension Negotiation.
- **Re-practice:* Write both JSON snippets (client `_meta` and server discover result) for the Tasks extension with an empty settings object. Then state the rule when only one side supports an extension (MUST revert to core behavior or reject).

**Gap 4.5 — "Shutdown is a protocol message."**
- *Diagnostic:* How does a client shut down a stdio server in 2026-07-28, and what is the server's primary graceful-shutdown signal?
- If you invented a `shutdown` request or goodbye notification, you have this gap. The client SHOULD close the server's input stream and wait; the server SHOULD exit promptly when stdin closes or reads EOF — the only portable signal.
- **Re-read:** §Shutdown; spec `basic__transports__stdio.mdx` §Shutdown.
- **Re-practice:* Write the shutdown sequence (close stdin → wait → escalate to SIGTERM/SIGKILL) and explain why the stateless protocol makes restart safe: in-flight requests are simply lost and can be retried against a fresh process, and subscriptions MUST be re-established.

---

## Chapter 02-05 — Tools

**If you scored below 80 on quiz 02-05, you likely have one of these gaps:**

**Gap 5.1 — "readOnlyHint: true means the tool is safe."**
- *Diagnostic:* Can a client skip user confirmation for a tool that declares `readOnlyHint: true`? Why not?
- If you said yes, you have this gap — the most consequential one in this chapter. All annotations are hints, not guarantees; clients MUST consider them untrusted unless from a trusted server, and there SHOULD always be a human able to deny invocations.
- **Re-read:** `seasons/season-02/lessons/02-05-tools.md` §Annotations Are Hints.
- **Re-practice:* Write the four annotation hints with their defaults (`readOnlyHint: false`, `destructiveHint: true`, `idempotentHint: false`, `openWorldHint: true`). For each, write one sentence on what a host could *legitimately* use it for (e.g., UI labeling, pre-confirmation emphasis) without treating it as a guarantee.

**Gap 5.2 — "Tool failures are JSON-RPC errors."**
- *Diagnostic:* An upstream API returns 503 inside a tool call. Protocol error or `isError: true` result? Which SHOULD the client feed to the LLM?
- If you said "JSON-RPC error," you have this gap. Execution failures (API failures, validation errors, business logic) are reported inside a successful result with `isError: true`; clients SHOULD pass them to the model for self-correction.
- **Re-read:** §Error Handling — Two Mechanisms.
- **Re-practice:* Classify these five as protocol error or execution error: unknown tool name; arguments that fail `inputSchema`; upstream API 500; `CallToolRequest` schema violation; "departure date must be in the future." Write the response JSON for two of them, one of each kind.

**Gap 5.3 — "structuredContent must be an object."**
- *Diagnostic:* Per SEP-2106, what JSON values can `structuredContent` hold, and what validates it?
- If you said "objects only," you have this gap. Any JSON value — object, array, string, number, boolean, null — conforming to the tool's `outputSchema` (which may use any 2020-12 keywords).
- **Re-read:** §Structured Content and SEP-2106.
- **Re-practice:* Design a `list_users` tool whose `outputSchema` is an array of user objects. Write its `tools/list` entry and a valid `tools/call` result including both `structuredContent` and the backwards-compatible TextContent mirror.

**Gap 5.4 — "list-changed notifications are broadcast."**
- *Diagnostic:* In 2026-07-28, how does a client learn that the tool list changed?
- If you said "the server notifies all connected clients," you have this gap. The client must open a `subscriptions/listen` stream with `toolsListChanged: true`; the server then sends `notifications/tools/list_changed` on that stream, tagged with the subscription id.
- **Re-read:** §List Changed.
- **Re-practice:* Write the `subscriptions/listen` request for `toolsListChanged`, the acknowledgment, and the subsequent list-changed notification — each with the correct `_meta`.

**Gap 5.5 — "Pagination cursors can be decoded to track progress."**
- *Diagnostic:* What are the three client-side pagination rules for cursors?
- If you could not list them (treat as opaque; make no assumptions about format; make no determination based on value other than non-null presence — an empty string is a valid cursor), you have this gap.
- **Re-read:** §Listing Tools and Pagination.
- **Re-practice:* Write a `list_all_tools` loop: request without cursor, then pass `nextCursor` until absent. Add a comment on each line citing which pagination rule it honors.

---

## Chapter 02-06 — Resources and Resource Templates

**If you scored below 80 on quiz 02-06, you likely have one of these gaps:**

**Gap 6.1 — "Missing resource → empty contents."**
- *Diagnostic:* A server returns `{"resultType": "complete", "contents": []}` for a URI that doesn't exist. What is wrong, and what MUST it return?
- If you did not say "empty contents for a non-existent resource is forbidden — ambiguous between 'no content' and 'doesn't exist'; the server MUST return `-32602` with the URI in `data`," you have this gap.
- **Re-read:** `seasons/season-02/lessons/02-06-resources-and-resource-templates.md` §Error Handling.
- **Re-practice:* Write both the forbidden response and the correct `-32602` error for `file:///notes/missing.txt`. Then write the client-side rule that also accepts legacy `-32002` and explain which server era produces it.

**Gap 6.2 — "resources/subscribe is how subscriptions work."**
- *Diagnostic:* In 2026-07-28, how does a client get `notifications/resources/updated` for one resource?
- If you said `resources/subscribe`, you have this gap — it was replaced by `subscriptions/listen` with the `resourceSubscriptions` filter (transport-neutral, one stream, subscription-id correlation).
- **Re-read:** §Subscriptions; spec `basic__patterns__subscriptions.mdx`.
- **Re-practice:* Write the full flow for watching `file:///project/config.json`: the `subscriptions/listen` request, the acknowledgment (which MUST be the first message), one updated notification, and the client's re-read. Add the stdio rule: after a reconnect, the client MUST re-send `subscriptions/listen`.

**Gap 6.3 — "Templates are read directly."**
- *Diagnostic:* Given `uriTemplate: "repos/{owner}/{repo}/files/{path}"`, what are the client's two steps to read a specific file?
- If you did not say "expand the RFC 6570 template into a concrete URI, then `resources/read` that URI," you have this gap. Templates are discovered via `resources/templates/list` (paginated) and are never themselves read.
- **Re-read:** §Resource Templates.
- **Re-practice:* Expand the template for owner `octocat`, repo `hello`, path `src/main.rs`. Write the `resources/templates/list` response entry and the resulting `resources/read` request.

**Gap 6.4 — "Any web-sourced resource should use https://."**
- *Diagnostic:* A server downloads a web page, parses it, and serves the result through `resources/read`. Which scheme SHOULD it use and which SHOULD it avoid?
- If you said `https://`, you have this gap. `https://` is reserved for resources the client can fetch directly, without the server; server-mediated content SHOULD use another or a custom scheme.
- **Re-read:** §URI Design.
- **Re-practice:* Classify these five resources as `https://` / `file://` / `git://` / custom: a public URL the client should fetch itself; a local file; a repo blob; a server-side database view; a server-downloaded-and-transformed web page. Justify each in one sentence.

**Gap 6.5 — "MRTR is only for tools."**
- *Diagnostic:* Which three client requests may receive an `InputRequiredResult`, and what does the client do on retry?
- If you forgot `resources/read` (the three are `prompts/get`, `resources/read`, `tools/call`), or if you said the retry reuses the same JSON-RPC id, you have this gap. The client retries the original request with `inputResponses` and `requestState` echoed exactly, under a NEW id.
- **Re-read:** §MRTR Interaction; spec `basic__patterns__mrtr.mdx`.
- **Re-practice:* Write the two-message exchange for a `resources/read` that needs the user to pick a branch: the `InputRequiredResult` (with `resultType`, `inputRequests`, `requestState`) and the retry request (original params + `inputResponses` + `requestState`, new id).

---

## Retest Rule (applies to all chapters)

After completing the re-read and re-practice for your identified gap(s):

1. **Wait at least 24 hours** from the time you finished the exercise.
2. Retake the full quiz (all sections, not just the ones you failed).
3. A retake score of ≥ 80 closes the gap. Below 80: repeat the remediation cycle for the same chapter at greater depth — re-read the full lesson, not just the gap section, and write a one-page summary of the chapter in your own words before the next retake.
4. After **three failed attempts** on the same quiz, pause and seek structured review (a mentor, a peer, or a fresh walkthrough of the lesson) before attempting again. Three failures on the same material is a signal that the study method, not the effort, needs adjustment.

---

*End of Season 02 Remediation Bank. Version 1.0 — 2026-12-19.*
