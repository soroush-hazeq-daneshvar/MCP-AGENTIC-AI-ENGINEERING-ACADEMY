# Answer Key — Quiz 02-04

**Chapter:** 02-04 Connection Lifecycle and Negotiation · **Total:** 100 points · **Pass:** ≥ 80
**Lesson:** `seasons/season-02/lessons/02-04-connection-lifecycle-and-negotiation.md`

---

## Section A — Multiple Choice (5 points each)

### Q1 — Correct: C

**Why:** The 2026-07-28 revision removed the initialize handshake entirely. A client is free to invoke any RPC inline — including `tools/call` as its very first message — provided the request's `params._meta` carries `io.modelcontextprotocol/protocolVersion` and `io.modelcontextprotocol/clientCapabilities` (required) and optionally `clientInfo`. The server accepts or rejects each request independently. **Trap:** A describes the legacy (2025-11-25) handshake; B turns `server/discover` into a required handshake, but the spec says clients MAY call it; D — `ping` was removed in 2026-07-28 (SEP-2575). **Lesson:** `seasons/season-02/lessons/02-04-connection-lifecycle-and-negotiation.md` §The Modern (Per-Request) Model; `basic__versioning.mdx` §Protocol Version Negotiation.

### Q2 — Correct: A

**Why:** The versioning page states: "Servers **MUST** implement `server/discover`. Clients **MAY** call it before sending any other requests to learn the server's supported versions up front, but are not required to: a client is free to invoke any RPC inline and handle `UnsupportedProtocolVersionError` if its preferred version is not supported." **Trap:** B reverses the modality (servers MAY / clients MUST → wrong on both counts). C adds a client-side requirement that doesn't exist. D reintroduces handshake thinking — `server/discover` is optional and is not called "exactly once per connection." **Lesson:** `seasons/season-02/lessons/02-04-connection-lifecycle-and-negotiation.md` §server/discover; `basic__versioning.mdx` §Protocol Version Negotiation.

### Q3 — Correct: D

**Why:** Per the versioning page, if the server does not implement the requested version — whether unknown or known-but-unsupported — it **MUST** respond with `UnsupportedProtocolVersionError` (`-32022`) listing the versions it supports (in `data.supported`). The client **SHOULD** then select a mutually supported version and retry, or surface an error to the user. **Trap:** A violates the per-request version contract. B is the wrong error (`-32601` is for unknown methods). C invents connection teardown that isn't in the spec. **Lesson:** `seasons/season-02/lessons/02-04-connection-lifecycle-and-negotiation.md` §Version Mismatch Handling; `basic__versioning.mdx` §Protocol Version Negotiation.

### Q4 — Correct: A

**Why:** Extensions are advertised in the `extensions` field of capabilities — a map of extension ids (MUST use prefixed naming like `io.modelcontextprotocol/tasks`) to per-extension settings objects. Clients declare theirs in `clientCapabilities` (`_meta`, per request); servers declare theirs in their `server/discover` result. If one party supports an extension and the other doesn't, the supporting party MUST either revert to core behavior or reject with an appropriate error. **Trap:** B invents a negotiation method. C has no basis in the spec. D ignores the client's role in opting in. **Lesson:** `seasons/season-02/lessons/02-04-connection-lifecycle-and-negotiation.md` §Extension Negotiation; `basic__versioning.mdx` §Extension Negotiation.

### Q5 — Correct: C

**Why:** Per the compatibility matrix (Legacy client → Modern server): "Fails. stdio: the server rejects `initialize` with a JSON-RPC error; the exact code is implementation-defined (`initialize` is an unknown method and the request also lacks the required `_meta` fields). HTTP: the request is missing the required headers and is rejected per server validation with `400 Bad Request`. Legacy clients have no fall-forward mechanism." **Trap:** A describes a dual-era server, not a modern-only one. B invents behavior. D is exactly the fall-forward a legacy client cannot do — and the spec's mitigation is that a modern-only server SHOULD name its supported versions in whatever error it returns, because that message may be the only diagnostic the legacy client can surface. **Lesson:** `seasons/season-02/lessons/02-04-connection-lifecycle-and-negotiation.md` §Legacy Interoperability; `basic__versioning.mdx` §Backward Compatibility with Initialization-Based Versions (Compatibility Matrix).

### Q6 — Correct: B

**Why:** There is no shutdown RPC in MCP 2026-07-28. On stdio, the client SHOULD initiate shutdown by closing the input stream to the child process, waiting for the server to exit, and escalating to forced termination if needed. Servers SHOULD exit promptly when stdin closes or reads return EOF — that is the primary graceful-shutdown signal and the only portable one. **Trap:** A and D invent protocol messages that don't exist. C contradicts the subscriptions spec — on stdio, if the connection is terminated and re-established, the client MUST re-send `subscriptions/listen`; the server holds no subscription state across reconnections. **Lesson:** `seasons/season-02/lessons/02-04-connection-lifecycle-and-negotiation.md` §Shutdown; `basic__transports__stdio.mdx` §Shutdown.

---

## Section B — Short Answer (15 points each)

### Q7 — Reference answer

Modern flow: (1) Open the transport (spawn the stdio process or establish the HTTP connection). (2) Optionally call `server/discover` — useful for presenting the server's identity/capabilities in one round trip, or as a backward-compatibility probe. (3) Send `tools/call` (or any RPC) directly; it is valid as the very first message. Every request carries in `params._meta`: `io.modelcontextprotocol/protocolVersion` (required), `io.modelcontextprotocol/clientCapabilities` (required), and `io.modelcontextprotocol/clientInfo` (SHOULD). The server inspects each request independently and either processes it, returns `-32022` (version not supported), `-32602` (malformed params / missing required `_meta`), or `-32021` (missing required client capability).

`server/discover` returns `supportedVersions` (the protocol versions the server supports), `capabilities` (tools, resources, prompts, extensions, etc.), `_meta['io.modelcontextprotocol/serverInfo']` (name/version, SHOULD), and optional `instructions` (natural-language guidance for LLMs).

No handshake is needed because every request is self-contained: the version and capabilities travel with each request rather than being established once and remembered — which is the defining property of the 2026-07-28 stateless model.

**Grading guide:** 6 pts for the flow (transport → optional discover → inline RPC, with per-request _meta contents), 5 pts for the discover result fields, 4 pts for why no handshake works.
**Common traps:** making `server/discover` mandatory; putting capabilities in a headers-only or initialize-only place; forgetting `clientCapabilities` is required.
**Lesson:** §The Modern (Per-Request) Model; §server/discover.

### Q8 — Reference answer

The server returns `UnsupportedProtocolVersionError` — JSON-RPC error code `-32022` — whose `data` object contains `supported` (the versions the server supports, e.g., `["2026-07-28", "2025-11-25"]`) and `requested` (the version the client asked for). The client SHOULD select a mutually supported version from `supported` and retry the request; if no compatible version exists, it surfaces an error to the user.

Special duty: a server that supports only modern versions SHOULD name the protocol versions it supports in any error it returns to an `initialize` request, on any transport. This duty exists because legacy clients have no fall-forward mechanism — they cannot retry with a modern version — so the error message may be the only diagnostic a legacy client can surface to its user.

**Grading guide:** 5 pts for -32022 and its `data` contents, 5 pts for the client's correct retry-or-surface behavior, 5 pts for the modern-only-server/initialize duty and its rationale.
**Common traps:** omitting `data.supported` from the answer; saying the client MUST retry (it's SHOULD); missing the initialize-diagnostic duty entirely.
**Lesson:** §Version Mismatch Handling; §Legacy Interoperability; `basic__versioning.mdx` §Protocol Version Negotiation, §Backward Compatibility.

### Q9 — Reference answer

**Era detection on stdio:** the dual-era client SHOULD send `server/discover` first as a probe. A `DiscoverResult` (or an `UnsupportedProtocolVersionError`) identifies a modern/dual-era server — the client retries with a mutually supported version and stays modern. Any other error — or a timeout — identifies a legacy server, and the client falls back to the `initialize` handshake (2025-11-25 semantics).

**Era detection on HTTP:** the client attempts a modern request and, if it gets a `400 Bad Request`, inspects the body before falling back: a recognized modern JSON-RPC error (such as `UnsupportedProtocolVersionError`) identifies a modern server (retry with a supported version); a 4xx without a recognized modern error body identifies a legacy server (fall back to `initialize`, possibly further to the deprecated HTTP+SSE transport).

**Dual-era server:** an implementation supporting both modern (per-request `_meta`) and legacy (`initialize` handshake) clients. It selects behavior from how the client opens: a request carrying modern per-request `_meta` is served statelessly; an `initialize` request selects legacy semantics scoped to the stdio process or HTTP session.

**Caching:** era determination is a property of the server, not of an individual request, so the spec says clients SHOULD cache the result for the lifetime of the server process (stdio) or origin (HTTP), MAY persist it across restarts of the same server configuration, and re-probe if the cached assumption later fails.

**Grading guide:** 5 pts for stdio probe + fallback rules, 5 pts for HTTP 400-body inspection, 5 pts for dual-era server behavior selection + caching rationale.
**Common traps:** probing with `initialize` instead of `server/discover`; claiming era is per-request (it's per-server); forgetting that a *recognized modern error* means "stay modern," while anything else means "fall back."
**Lesson:** §Dual-Era Interoperability; §Legacy Interoperability; `basic__versioning.mdx` §Backward Compatibility with Initialization-Based Versions.

---

## Section C — Code Comprehension (25 points)

### Q10 — Reference answer

**(a)** Per the compatibility matrix (Modern client → Legacy server: "Fails"), the first `send()` can have three outcomes:
1. The server rejects the request with an implementation-defined error → the client's generic branch raises `RuntimeError("server error: ...")` — a misleading failure that discards the actual fix (retry as legacy).
2. The server stays silent → `sock.readline()` blocks indefinitely and the client hangs.
3. The server processes the era-ambiguous method under legacy semantics → the client may get a response it misinterprets as a modern result (e.g., a legacy-shaped result without `resultType`, or legacy semantics for the method).

None of these is the clean `-32022` path the comment promises; all three leave the client in a wrong state (misleading error, hang, or misinterpretation).

**(b)** `-32022` (`UnsupportedProtocolVersionError`) is a modern, specification-defined error code, part of the `-32020`..`-32099` spec-reserved range introduced by the 2026-07-28 revision. A legacy-only server implements the 2025-11-25 (or earlier) protocol and has never heard of that code — when it can't parse or route the modern request, it responds with whatever its own implementation defines (or nothing at all). The code's assumption therefore only holds against modern or dual-era servers.

**(c)** Per the spec, on stdio a dual-era client SHOULD send `server/discover` first and fall back on any error that is not a recognized modern error. Minimal change:

```python
def connect(sock):
    reply = send(sock, 1, "server/discover", {}, CLIENT_VERSIONS[0])
    if "error" in reply and reply["error"]["code"] == -32022:
        shared = [v for v in CLIENT_VERSIONS
                  if v in reply["error"]["data"]["supported"]]
        if not shared:
            raise RuntimeError("no mutually supported version")
        return send(sock, 2, "tools/list", {}, shared[0])
    if "error" in reply:
        return legacy_handshake(sock)      # fall back to initialize (2025-11-25)
    return send(sock, 2, "tools/list", {}, CLIENT_VERSIONS[0])
```

A `DiscoverResult` (or `-32022`) means modern/dual-era — stay modern. Anything else (non-modern error, or timeout) means legacy — run the `initialize` handshake and speak 2025-11-25.

**Grading guide:** 9 pts for (a) — at least two of the three outcomes with their effect on this code; 6 pts for (b) — -32022 is a modern spec code, legacy servers predate it; 10 pts for (c) — probe with `server/discover` first, treat recognized modern errors as "stay modern," everything else as "fall back to initialize."
**Common traps:** (a) only considering the "error response" case and missing silence/hang and era-ambiguous processing; (b) blaming the version string instead of the error-code vintage; (c) probing with `initialize` (that tests the wrong era), or falling back on `-32022` (that's the one error that means *don't* fall back).
**Lesson:** §Dual-Era Interoperability; §Legacy Interoperability; `basic__versioning.mdx` §Backward Compatibility with Initialization-Based Versions (Compatibility Matrix, stdio probe).

---
*End of answer key.*
