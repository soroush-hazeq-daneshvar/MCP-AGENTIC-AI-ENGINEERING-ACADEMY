# Answer Key — Quiz 02-12

**Chapter:** 02-12 Versioning, Errors, Interoperability, and the SEP Process · **Total:** 100 points · **Pass:** ≥ 80
**Lesson:** `seasons/season-02/lessons/02-12-versioning-errors-interoperability-sep-process.md`

---

## Section A — Multiple Choice (5 points each)

### Q1 — Correct: B

**Why:** When the server does not implement the requested protocol version — unknown, or a known version it has chosen not to support — it MUST respond with an `UnsupportedProtocolVersionError`, code `-32022`, whose `data` lists the versions it does support (e.g., `"supported": ["2026-07-28", "2025-11-25"]`, plus `"requested"`). The client SHOULD then select a mutually supported version from the list and retry, or surface an error if none exists. **Traps:** A is the unknown-*method* case (404 + `-32601`); C reuses the old resource-not-found code, which itself was changed to `-32602` by SEP-2164; D would silently misinterpret the request.
**Lesson:** `seasons/season-02/lessons/02-12-versioning-errors-interoperability-sep-process.md` §Protocol Version Negotiation.

### Q2 — Correct: C

**Why:** The `MCP-Protocol-Version` header value MUST match the `io.modelcontextprotocol/protocolVersion` field in the request body's `_meta`; if the values do not match, the server MUST reject the request with `400 Bad Request` and a `HeaderMismatch` JSON-RPC error, code `-32020`. The header exists so intermediaries can route/inspect without parsing the body, so header and body must never disagree. **Traps:** A and B each pick a "winner" the spec does not define — mismatch is always rejected; D invents a redirect dance.
**Lesson:** `seasons/season-02/lessons/02-12-versioning-errors-interoperability-sep-process.md` §Streamable HTTP Request Metadata (header–body validation).

### Q3 — Correct: A

**Why:** Servers MUST implement `server/discover`, which advertises their supported protocol versions, capabilities, and identity. Clients MAY call it before any other request for up-front version selection — or use it as a backward-compatibility probe on stdio — but they are not required to: a client may invoke any RPC inline and handle `UnsupportedProtocolVersionError` if its preferred version is unsupported. **Traps:** B inverts the MUST/MAY split; C invents a rivalry with `tools/list` (discover reports server-level capabilities, tools/list lists tools); D is wrong — discover is transport-independent.
**Lesson:** `seasons/season-02/lessons/02-12-versioning-errors-interoperability-sep-process.md` §Protocol Version Negotiation (server/discover).

### Q4 — Correct: B

**Why:** `extensions` is a map of extension identifiers to per-extension settings objects; identifiers MUST follow the `_meta` key naming rules with a mandatory prefix — e.g., `io.modelcontextprotocol/tasks`, `io.modelcontextprotocol/ui` — and an empty settings object (`{}`) means support with no additional settings. If one party supports an extension the other does not, the supporting party MUST either revert to core protocol behavior or reject the request with an appropriate error; extensions SHOULD document their fallback. **Traps:** A drops the mandatory prefix; C invents an RPC; D turns an optional extension into a client obligation the spec never states.
**Lesson:** `seasons/season-02/lessons/02-12-versioning-errors-interoperability-sep-process.md` §Extension Negotiation.

### Q5 — Correct: C

**Why:** The `2026-07-28` error-code allocation policy partitions the JSON-RPC server-error range: `-32000` to `-32019` remains implementation-defined (existing SDK usage is grandfathered), and `-32020` to `-32099` is reserved for the MCP specification — which is where `HeaderMismatch` (`-32020`), `MissingRequiredClientCapability` (`-32021`), and `UnsupportedProtocolVersion` (`-32022`) live. **Traps:** A is the implementation-defined slice; B invents an unallocated range; D contradicts the reservation.
**Lesson:** `seasons/season-02/lessons/02-12-versioning-errors-interoperability-sep-process.md` §Error Codes (allocation policy).

### Q6 — Correct: D

**Why:** A dual-era server selects behavior from how the client opens: a request carrying modern per-request `_meta` is served statelessly according to the modern revision; an `initialize` request selects legacy semantics, scoped to the stdio process (stdio) or the session (HTTP) as specified by the negotiated legacy version — and it MAY serve both eras concurrently on the same endpoint or process. **Traps:** A invents name sniffing; B invents a forced downgrade-then-upgrade flow; C is nonsense — era is a property of the server and of how each client opens, not a per-request alternation.
**Lesson:** `seasons/season-02/lessons/02-12-versioning-errors-interoperability-sep-process.md` §Backward Compatibility (dual-era server behavior, compatibility matrix).

---

## Section B — Short Answer (15 points each)

### Q7 — Reference answer

`-32022` (`UnsupportedProtocolVersionError`) fires when the server does not implement the protocol version a request declares in `_meta.io.modelcontextprotocol/protocolVersion` — whether the version is unknown or a known version the server chose not to support. Its `data` MUST list the versions the server does support (e.g., `"supported": [...]`, with `"requested"` echoed); on Streamable HTTP this arrives as `400 Bad Request`. The client SHOULD pick a mutually supported version from `supported` and retry the request, or surface an error to the user if none exists. The design fits the stateless model because every request is self-contained: there is no handshake state to establish or maintain, any backend behind a load balancer can answer any request, and a version mismatch fails predictably on exactly the request that caused it — instead of poisoning a session. `-32020` (`HeaderMismatch`): the server rejects (400) a Streamable HTTP request whose mirrored headers (`MCP-Protocol-Version`, `Mcp-Method`, `Mcp-Name`) are missing, malformed, or disagree with the body. `-32602` (Invalid params): ordinary parameter validation — bad arguments, unknown names, invalid cursors or log levels — a protocol-level "your inputs don't parse," not a version or header problem.

**Grading guide:** 4 pts for trigger + `data.supported` + client SHOULD-retry, 3 pts for the statelessness rationale, 2 pts for `-32020` (header/body mismatch, 400), 2 pts for `-32602` (invalid params), 2 pts for overall clarity of the three-way contrast.
**Common traps:** conflating `-32022` with `-32020`; claiming the client MUST retry (SHOULD); describing `-32602` as "resource not found" (that was `-32002`, changed by SEP-2164).
**Lesson:** `seasons/season-02/lessons/02-12-versioning-errors-interoperability-sep-process.md` §Protocol Version Negotiation; §Error Codes; §Streamable HTTP Server Validation.

### Q8 — Reference answer

Server side: a dual-era server implements both behaviors — modern requests (per-request `_meta`) are served statelessly under the modern revision; an `initialize` request selects legacy semantics scoped to the stdio process or HTTP session per the negotiated legacy version; both eras MAY be served concurrently. A server supporting only modern versions SHOULD name the protocol versions it supports in any error it returns to an `initialize` request — legacy clients have no fall-forward mechanism, so that message may be the only diagnostic their users ever see. Client side, stdio: the dual-era client probes with `server/discover`, setting its preferred modern version in `_meta`; three outcomes — (1) a `DiscoverResult` means modern: select a mutually supported version from `supportedVersions` and continue; (2) a recognized modern error such as `UnsupportedProtocolVersionError` means modern but wrong version: retry with one of the advertised versions and do NOT fall back to `initialize`; (3) any other error, or no response within a reasonable timeout, means legacy: fall back to the `initialize` handshake. The fallback MUST NOT be keyed to one specific error code, because legacy servers answer unknown pre-`initialize` requests with implementation-defined errors (commonly `-32601` or `-32602`) or silence. Client side, HTTP: attempt a modern request first; on `400 Bad Request`, inspect the body before falling back — a recognized modern JSON-RPC error (unsupported version, missing capability, header validation) means a modern server: correct the request or retry with an advertised version; an empty or unrecognized body means legacy: fall back to `initialize`. Era determination is a property of the server and SHOULD be cached for the process (stdio) or origin (HTTP). The combination that cannot interoperate: **legacy client → modern-only server** — the legacy client sends `initialize`, which the modern server rejects (unknown method, and the request lacks required `_meta` fields; on HTTP it also lacks required headers and is rejected with 400), and legacy clients have no fall-forward mechanism. (Symmetrically, modern-only client → legacy server also fails, but the question's dual-era client handles that by falling back; the legacy client has no such escape.)

**Grading guide:** 4 pts for the dual-era server behavior + the SHOULD-name-versions-in-errors rule, 4 pts for the stdio probe with its three outcomes and the no-single-error-code warning, 3 pts for the HTTP 400-body-inspection rule, 4 pts for the legacy-client → modern-server failure and why (no fall-forward).
**Common traps:** keying the fallback to `-32601`; falling back to `initialize` after a recognized modern error; forgetting era caching.
**Lesson:** `seasons/season-02/lessons/02-12-versioning-errors-interoperability-sep-process.md` §Backward Compatibility (era model, probe mechanics, compatibility matrix).

### Q9 — Reference answer

SDK landscape: the official SDK families are the Python SDK (`mcp`, version 2 line), the TypeScript SDK (split into separate client and server packages, e.g., `@modelcontextprotocol/client` and `@modelcontextprotocol/server`), and the Rust-based `rmcp`. Season 02 deliberately avoids all of them: this season is raw-protocol-only — you build dispatchers, transports, and MRTR flows by hand against `schema.ts` — because an infra engineer must be able to debug any vendor's server with `curl` and `jq`, and SDK abstractions hide exactly the wire details (version negotiation, `_meta`, error codes) that break in production. SDK APIs are Season 03 subjects. SEP-2596 lifecycle: features move through experimental → stable → deprecated → removed; a Deprecated feature remains in the specification for a minimum twelve-month deprecation window before it is eligible for removal (actual removal is a core-maintainer decision at release time). The deprecation registry is the spec page listing every feature currently in the Deprecated state with its deprecation SEP, the revision that deprecated it, its migration path, and its earliest removal; current entries include Roots, Sampling, and Logging (all SEP-2577, `2026-07-28`, earliest removal on or after `2027-07-28`), Dynamic Client Registration (PR #2858), the `includeContext: "thisServer"/"allServers"` values (deprecated `2025-11-25`), and the HTTP+SSE transport (deprecated since `2025-03-26`, migrate to Streamable HTTP). Conformance thinking: read MUST/SHOULD/MAY with RFC 2119/BCP 14 discipline — a MUST violation is a bug, a SHOULD deviation needs justification; treat `schema.ts` as the source of truth (when prose and schema disagree, the schema wins); and test implementations against the schema's shapes rather than memory — e.g., assert `resultType` presence, error-code values, and the exact `_meta` keys.

**Grading guide:** 3 pts for the three SDK families + the raw-protocol rationale, 3 pts for the SEP-2596 states + ≥12-month window, 3 pts for the registry's role + three correct entries, 3 pts for conformance thinking (RFC 2119 discipline, schema.ts primacy, schema-driven testing), 3 pts for coherent overall structure.
**Common traps:** "deprecated features are removed" (none have been); quoting SDK APIs from memory (Season 03 material, and the task forbids detail); inventing registry entries.
**Lesson:** `seasons/season-02/lessons/02-12-versioning-errors-interoperability-sep-process.md` §SDK Landscape (Season 03 preview); §SEP-2596 Feature Lifecycle; §Deprecation Registry; §Conformance Thinking.

---

## Section C — Code Comprehension (25 points)

### Q10 — Reference answer

**(a)** The server does not implement `2027-01-15`, so at line B the first `post` returns **HTTP 400 Bad Request** with a JSON-RPC error of code **`-32022`** (`UnsupportedProtocolVersionError`). Its `data` MUST contain the server's supported versions — here `"supported": ["2026-07-28", "2025-11-25"]` (and typically `"requested": "2027-01-15"`). The client's error-code check at line B's result is therefore the right branch.

**(b)** The retry at line E fixes the body's `_meta` version but not the **`MCP-Protocol-Version` header**: `self.headers` was fixed at construction to `"2027-01-15"` and `self.post` attaches it unchanged, so the retry carries header `2027-01-15` vs. body `_meta` version `2026-07-28` — a mismatch. The rule: the `MCP-Protocol-Version` header value MUST match the `io.modelcontextprotocol/protocolVersion` field in the request body's `_meta`; on mismatch the server MUST reject with **`400 Bad Request`** and a **`HeaderMismatch` JSON-RPC error, code `-32020`**. The precise fix: make the header per-request and keep it in lockstep with the chosen version — e.g., have `self.post` derive the header from `params["_meta"]["io.modelcontextprotocol/protocolVersion"]`, or at line D/E update `self.headers["MCP-Protocol-Version"] = chosen` before retrying. (Bonus observation: line D picks the first mutually supported version, which is sound; the bug is purely the stale header.)

**(c)** Both requests omit `io.modelcontextprotocol/clientInfo` — the client's name and version. Clients SHOULD include it on every request (it is optional at the MUST level but SHOULD-level, and it identifies the implementation for diagnostics and logging). Symmetrically, servers SHOULD include `io.modelcontextprotocol/serverInfo` (server name and version) in every result's `_meta`, unless specifically configured not to.

**Grading guide:** (a) 9 pts — 400 status (3), `-32022` (3), `data.supported` contents (3); (b) 10 pts — must identify the stale `MCP-Protocol-Version` header (4), cite the MUST-match rule with 400 + `-32020` (4), and give the per-request header fix (2); (c) 6 pts — `clientInfo` SHOULD-include (4), `serverInfo` symmetric SHOULD (2).
**Common traps:** (a) answering 404/`-32601` (that is the unknown-method case); (b) blaming the version choice at line D rather than the header, or citing `-32022` for a header mismatch; (c) claiming `clientInfo` is required (it is SHOULD-level; `protocolVersion` and `clientCapabilities` are the required ones — both present here).
**Lesson:** `seasons/season-02/lessons/02-12-versioning-errors-interoperability-sep-process.md` §Protocol Version Negotiation; §Streamable HTTP Request Metadata (Protocol Version Header, Server Validation); §Per-Request Protocol Fields (`clientInfo`/`serverInfo`).
