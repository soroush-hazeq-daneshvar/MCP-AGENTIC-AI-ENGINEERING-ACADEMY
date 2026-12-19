# Answer Key — Quiz 02-11

**Chapter:** 02-11 Transports — stdio and Streamable HTTP · **Total:** 100 points · **Pass:** ≥ 80
**Lesson:** `seasons/season-02/lessons/02-11-transports-stdio-and-streamable-http.md`

---

## Section A — Multiple Choice (5 points each)

### Q1 — Correct: A

**Why:** stdio framing: the server reads JSON-RPC messages from `stdin` and writes them to `stdout`; each message is a single request, notification, or response; messages are delimited by newlines and MUST NOT contain embedded newlines; and the server MUST NOT write anything to `stdout` that is not a valid MCP message (the client likewise MUST NOT write non-MCP messages to the server's `stdin`). **Traps:** B invents binary framing and frees `stdout` for diagnostics (that is what `stderr` is for); C allows embedded newlines with a blank-line separator that the spec never defines; D inverts the direction — the server MUST NOT write JSON-RPC requests to `stdout`; server-to-client interaction happens via `InputRequiredResult` (MRTR).
**Lesson:** `seasons/season-02/lessons/02-11-transports-stdio-and-streamable-http.md` §stdio (Message Framing, Sending/Receiving Messages).

### Q2 — Correct: B

**Why:** The server MAY write UTF-8 strings to `stderr` for any logging purpose — informational, debug, or error messages — and the client MAY capture, forward, or ignore that output, but SHOULD NOT assume `stderr` output indicates error conditions. This is also the documented migration path for the deprecated Logging feature on stdio. **Traps:** A bans a channel the spec explicitly permits; C invents a fatal-error obligation; D invents an ownership rule — `stderr` belongs to the server process.
**Lesson:** `seasons/season-02/lessons/02-11-transports-stdio-and-streamable-http.md` §stdio (Message Framing, stderr).

### Q3 — Correct: C

**Why:** The client SHOULD initiate shutdown by: (1) closing the input stream to the child process, (2) waiting for the server to exit, (3) if it does not exit within a reasonable time, forcibly terminating via the OS-appropriate mechanism — on POSIX escalating from `SIGTERM` to `SIGKILL`. Servers SHOULD exit promptly when `stdin` closes or reads return EOF; the server MAY also initiate shutdown by closing its output stream and exiting. **Traps:** A invents a `shutdown` RPC (there is none — MCP defines no such method, and there is no session to tear down); B skips the graceful phase and jumps to `SIGKILL`; D closes the read side first, which does nothing to signal the server.
**Lesson:** `seasons/season-02/lessons/02-11-transports-stdio-and-streamable-http.md` §stdio (Shutdown).

### Q4 — Correct: A

**Why:** Every client message MUST be its own HTTP POST to the single MCP endpoint, with an `Accept` header listing both `application/json` and `text/event-stream`, plus the request-metadata headers; the body MUST be a single JSON-RPC request or notification (never responses), and for a request the server MUST return either a single JSON object or an SSE stream scoped to that request — the client MUST support both. **Traps:** B — JSON-RPC batching was removed from MCP back in `2025-06-18`; C — the GET stream endpoint was removed in `2026-07-28` (a modern server SHOULD answer GET with 405); D — clients MUST NOT send JSON-RPC responses, and servers no longer initiate requests at all (MRTR embeds them in results).
**Lesson:** `seasons/season-02/lessons/02-11-transports-stdio-and-streamable-http.md` §Streamable HTTP (Sending Messages).

### Q5 — Correct: D

**Why:** SEP-2575 removed SSE stream resumability and message redelivery (the `Last-Event-ID` header and SSE event IDs) from Streamable HTTP: a broken response stream loses the in-flight request, and clients MUST re-issue it as a new request with a **new** request id — there is no redelivery. A modern-only server SHOULD ignore a `Last-Event-ID` header if one arrives. **Traps:** A describes the pre-`2026-07-28` behavior — the single most common misconception; B invents server-side retry; C misapplies the stdio cancellation mechanism to HTTP, where closing the stream *is* the cancellation signal (the cancelled request is not resumed; it must be re-issued).
**Lesson:** `seasons/season-02/lessons/02-11-transports-stdio-and-streamable-http.md` §Streamable HTTP (Receiving Messages, resumability note; Backward Compatibility).

### Q6 — Correct: C

**Why:** Servers MUST validate the `Origin` header on all incoming connections to prevent DNS-rebinding attacks; if the header is present and invalid, they MUST respond with HTTP 403 Forbidden (the body MAY be a JSON-RPC error response with no id). Binding to localhost and implementing authentication are both **SHOULD**-level recommendations for local/remote hardening respectively. **Traps:** A and B are real recommendations but SHOULD, not MUST; D invents mTLS, which the transport spec never requires.
**Lesson:** `seasons/season-02/lessons/02-11-transports-stdio-and-streamable-http.md` §Streamable HTTP (Security & Endpoint).

---

## Section B — Short Answer (15 points each)

### Q7 — Reference answer

Four mechanisms from `2025-03-26`…`2025-11-25` are gone in `2026-07-28`: (1) **protocol-level sessions** — servers could assign a session via the `Mcp-Session-Id` header (terminated with HTTP DELETE); (2) the **GET stream endpoint** — clients could open a standalone SSE stream with HTTP GET to receive server-initiated messages; (3) **server-initiated JSON-RPC requests on SSE streams** — servers could send requests like `sampling/createMessage` or `elicitation/create` on those streams; (4) **stream resumability** — streams were resumable via `Last-Event-ID` redelivery. Modern replacements: the protocol is stateless (list endpoints no longer vary per-connection; cross-call state uses explicit, server-minted handles passed as ordinary tool arguments), server-to-client interactions are embedded in results as `inputRequests` per MRTR (SEP-2322), and long-lived change notifications are delivered on the response stream of a `subscriptions/listen` request. For legacy traffic, a server that supports only this revision SHOULD respond to HTTP GET or DELETE at the MCP endpoint with `405 Method Not Allowed`, ignore an `Mcp-Session-Id` header (minting or echoing no session ids), and ignore a `Last-Event-ID` header since streams are not resumable.

**Grading guide:** 4 pts for sessions/`Mcp-Session-Id` (incl. DELETE termination), 2 pts for the GET stream, 3 pts for server-initiated requests on SSE (replaced by MRTR), 2 pts for resumability removal, 4 pts for the modern-only server's 405 / ignore-session-id / ignore-Last-Event-ID posture.
**Common traps:** "Mcp-Session-Id still exists but is optional"; forgetting that GET is now 405; claiming resumability survives.
**Lesson:** `seasons/season-02/lessons/02-11-transports-stdio-and-streamable-http.md` §Streamable HTTP (Backward Compatibility, Earlier Streamable HTTP Revisions).

### Q8 — Reference answer

Required headers: every POST to the MCP endpoint MUST include `MCP-Protocol-Version` (e.g., `MCP-Protocol-Version: 2026-07-28`), mirroring `io.modelcontextprotocol/protocolVersion` from the body's `_meta`; and the standard request headers are REQUIRED for compliance: `Mcp-Method` mirrors the JSON-RPC `method` on all requests, and `Mcp-Name` mirrors `params.name` or `params.uri` on `tools/call`, `resources/read`, and `prompts/get` requests (encoded with the Base64 sentinel format `=?base64?...?=` when not safely representable as plain ASCII). Header names are case-insensitive; values are case-sensitive. Mismatch rule: the `MCP-Protocol-Version` header value MUST match the `_meta` version — if the values do not match, the server MUST reject the request with `400 Bad Request` and a `HeaderMismatch` JSON-RPC error (code `-32020`); more generally, servers that process the body MUST reject header/body mismatches (missing, malformed, or non-matching `Mcp-Method`/`Mcp-Name` too) with 400 + `-32020`. Unknown method: if the server does not implement the requested RPC method, it responds with `404 Not Found` and a `-32601` (Method not found) JSON-RPC error — the JSON-RPC body distinguishes this from a legacy HTTP+SSE server's 404. Unknown/unsupported version: if the server does not implement the requested protocol version, it MUST respond with `400 Bad Request` and an `UnsupportedProtocolVersionError` (`-32022`) listing its supported versions.

**Grading guide:** 4 pts for the three headers and what each mirrors, 3 pts for the mismatch rule (400 + `-32020` HeaderMismatch), 3 pts for the unsupported-version path (400 + `-32022` with supported list; optionally the 404/`-32601` method case), 2 pts for the Base64 sentinel encoding detail.
**Common traps:** confusing `-32020` with `-32022`; forgetting `Mcp-Name` is required only for name/uri-carrying requests; inventing a 200-with-error body.
**Lesson:** `seasons/season-02/lessons/02-11-transports-stdio-and-streamable-http.md` §Streamable HTTP (Request Metadata: Protocol Version Header, Standard Request Headers, Server Validation).

### Q9 — Reference answer

Local developer tool → **stdio**: the client launches the server as a subprocess and owns the entire lifecycle (start, shutdown by closing `stdin` then escalating, restart on unexpected exit — in-flight requests are simply lost because the protocol is stateless, and active `subscriptions/listen` streams must be re-established). Messages are newline-delimited JSON-RPC over the subprocess's standard streams — no network, no HTTP headers, no auth surface; logging goes to `stderr` (the recommended post-deprecation channel); cancellation MUST use `notifications/cancelled` because there is no per-request stream to close. Multi-tenant service → **Streamable HTTP**: the server is an independent process handling many client connections behind a load balancer; each request is its own POST to a single MCP endpoint, answered by a JSON object or a request-scoped SSE stream, so any backend can serve any request — the stateless `2026-07-28` design (no sessions, no resumability; clients re-issue lost requests with new ids) is precisely what makes load-balanced routing and rolling deploys safe. The security surface is real and MUST/SHOULD-addressed: Origin validation to defeat DNS rebinding (MUST, 403 on invalid), localhost binding for local servers (SHOULD), authentication (SHOULD), and header/body validation. Cancellation differs: on HTTP, closing the SSE response stream is the cancellation signal (no `notifications/cancelled` expected); on stdio, the client MUST send `notifications/cancelled` referencing the request id.

**Grading guide:** 4 pts for the stdio case (subprocess lifecycle, newline framing, stderr, restart semantics), 4 pts for the HTTP case (single endpoint, per-request POST, SSE-or-JSON, statelessness → load-balancer fit), 4 pts for the security surface (Origin MUST/DNS rebinding, auth SHOULD, header validation), 3 pts for the cancellation difference.
**Common traps:** proposing stdio for the multi-tenant case (no multiplexing, no auth); proposing HTTP for the CLI wrapper (needless server infrastructure); mixing up the cancellation mechanisms.
**Lesson:** `seasons/season-02/lessons/02-11-transports-stdio-and-streamable-http.md` §stdio (whole page); §Streamable HTTP (Security & Endpoint, Sending Messages, Cancellation).

---

## Section C — Code Comprehension (25 points)

### Q10 — Reference answer

**(a)** The rule: messages are delimited by newlines and MUST NOT contain embedded newlines. `json.dumps(message, indent=2)` pretty-prints the JSON with a newline after every structural element, so a single message spans many lines — the server's line-based reader would see every indented line as a separate (invalid) message. The exact fix: serialize compactly — `line = json.dumps(message)` (no `indent`) — or `json.dumps(message, separators=(",", ":"))`; any serializer setting that guarantees no embedded `\n` is conformant.

**(b)** The spec: the server MAY write UTF-8 strings to `stderr` for any logging purpose, and the client MAY capture, forward, or ignore that output — the client SHOULD NOT assume `stderr` output indicates error conditions. Raising `TransportError` on the first `stderr` line turns ordinary server logging into a client crash. The fix: log or forward the line (or drop it) and continue the loop — e.g., `self.on_log(line)` instead of `raise`.

**(c)** The rule: on stdio, the client sends requests and notifications to the server's `stdin` and MUST NOT write JSON-RPC *responses* — `forward_response` does exactly that (and the same prohibition holds on Streamable HTTP: clients never POST responses). The misconception it encodes is the old server-initiated-request model: the author expects the server to send the client a JSON-RPC *request* that the client must *answer*. In `2026-07-28`, the server MUST NOT write JSON-RPC requests to `stdout`; server-to-client interactions arrive as `InputRequiredResult` results (MRTR), and the client answers by **retrying the original request** with `inputResponses` — not by writing a response object.

**(d)** Yes, conformant. The spec's client-initiated shutdown is: (1) close the input stream to the child — `self.proc.stdin.close()`; (2) wait for the server to exit — `await self.proc.wait()` bounded by a timeout; (3) if it does not exit within a reasonable time, forcibly terminate via the OS-appropriate mechanism, escalating on POSIX from `SIGTERM` to `SIGKILL`. The snippet closes stdin, waits with a 5-second cap, then `terminate()` (SIGTERM on POSIX). The refinement: after `SIGTERM` the process may still not exit, so a stricter implementation escalates to `kill()` (SIGKILL) with a second bounded wait — the spec's escalation path is SIGTERM → SIGKILL, not SIGTERM alone. (Also acceptable: reading stdout to EOF before/while closing stdin so late responses are drained.)

**Grading guide:** (a) 8 pts — must name the no-embedded-newlines rule, explain what `indent=2` produces, and give the compact-serialization fix; (b) 6 pts — must cite MAY-write/SHOULD-NOT-assume-error and give the non-raising fix; (c) 6 pts — must cite MUST-NOT-send-responses (stdio) and identify the server-initiated-request misconception with the MRTR retry as the correct model; (d) 5 pts — must map the three steps to the code and add the SIGKILL escalation (or stdout drain).
**Common traps:** (a) blaming the trailing `b"\n"` (which is required) rather than the indentation; (b) "fixing" by closing stderr; (c) calling it fine because HTTP allows responses; (d) missing the second escalation stage.
**Lesson:** `seasons/season-02/lessons/02-11-transports-stdio-and-streamable-http.md` §stdio (Message Framing, stderr, Sending Messages, Receiving Messages, Shutdown).
