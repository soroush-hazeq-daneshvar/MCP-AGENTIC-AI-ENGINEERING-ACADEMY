# Answer Key — Quiz 01-04

**Chapter:** 01-04 HTTP and Transport · **Total:** 100 points · **Pass:** ≥ 80
**Lesson:** `seasons/season-01/lessons/01-04-http-and-transport.md`

---

## Section A — Multiple Choice (5 points each)

### Q1 — Correct: C

**Why:** `404 Not Found` is a 4xx (client error) status: the server understood the request but the resource at the requested URI does not exist (or is intentionally hidden). **Trap:** A describes a 5xx (server error) semantic; B describes `405 Method Not Allowed`; D describes `400 Bad Request`. The 4xx/5xx class distinction is the diagnostic habit: 4xx means "fix the request (or the URL)," 5xx means "fix or wait on the server."
**Lesson:** `seasons/season-01/lessons/01-04-http-and-transport.md` §2 Status Code Classes.

### Q2 — Correct: D

**Why:** A chunked body is a sequence of `chunk-size CRLF chunk-data CRLF` units, terminated by a zero-length chunk (`0 CRLF` followed by a final CRLF, optionally after trailers). The zero-size chunk is the explicit end-of-body marker, which is what lets a server stream a body of unknown length. **Trap:** A describes connection-close framing (HTTP/1.0-style, no keep-alive); B contradicts the purpose of chunking — if the size were known, `Content-Length` would be used; C confuses the blank line that ends *headers* with the end of the *body*.
**Lesson:** §3 Chunked Transfer Encoding.

### Q3 — Correct: A

**Why:** SSE responses must use `Content-Type: text/event-stream`. The media type tells the client (e.g., `EventSource`, or a custom reader) to parse the body as an event stream rather than a single document. **Trap:** B is the legacy "server push" media type used by old camera/streaming hacks; C does not exist; D is a plain text body with no event framing.
**Lesson:** §4 Server-Sent Events Mechanics.

### Q4 — Correct: B

**Why:** An SSE frame is `event: ping\n`, then `data: hello\n`, then a blank line (`\n\n` total) to dispatch the event. The format is line-based: one `field: value` per line, and the event fires on the blank line. **Trap:** A puts the whole frame on one line (SSE fields must be one per line); C uses uppercase field names (the spec's field names are lowercase; `EVENT` would be an unknown field and ignored — the event would fire with the default name `message`); D omits the blank line — the event is never dispatched, because the blank line is the trigger that fires the event to the client.
**Lesson:** §4 Server-Sent Events Mechanics (frame format).

### Q5 — Correct: B

**Why:** Server-Side Request Forgery: the attacker controls (fully or partially) a URL or hostname that the *server* resolves and fetches, aiming it at internal-only targets such as the cloud metadata endpoint (`169.254.169.254`), internal admin panels, or loopback services. The request appears to come from inside the perimeter, so it reaches targets the attacker could never reach directly. **Trap:** C is a *specific technique* sometimes used to enable SSRF, but the described scenario is SSRF itself; A and D are invented attack names.
**Lesson:** §8 SSRF First Principles.

### Q6 — Correct: D

**Why:** The Streamable HTTP shape pairs a POST (which can carry the JSON-RPC request body) with a response that may be `application/json` (simple reply) or `text/event-stream` (a stream that can deliver progress, log, or notification events before the final result). One HTTP exchange, opened by the client, progressively delivering server output. **Trap:** A is wrong because the stream is *response to a request the client initiated* — unsolicited server push without a client-initiated exchange is not what this pattern provides; B is factually wrong (it is one connection); C misstates the design (there is no client-to-server *streaming* in this shape — the request body is a single POST).
**Lesson:** §6 Streaming POST + SSE Response (MCP Streamable HTTP shape).

---

## Section B — Short Answer (15 points each)

### Q7 — Reference answer

WebSocket runs over HTTP for the handshake but is then upgraded to its own TCP-based framing protocol (a separate wire protocol, `ws://`/`wss://`), and supports **bidirectional** full-duplex messages — both sides can send at any time. SSE runs over **plain HTTP**: the response body is `text/event-stream`, and data flows **one direction only** (server → client), with the client's "upstream" channel being ordinary HTTP requests. SSE is the better choice when the requirement is one-way server push — e.g., a dashboard that subscribes to live status events, or an MCP client receiving progress notifications on a long-running tool call — because it needs no protocol upgrade, passes through proxies and load balancers that handle plain HTTP, has automatic reconnection built into the platform (`EventSource`), and is far simpler to implement, operate, and debug.

**Grading guide:** 5 pts for transport layer of each (HTTP upgrade + own framing vs. plain HTTP); 5 pts for directionality (full-duplex vs. server→client only); 5 pts for a correct SSE-preferred situation with a reason (simplicity, proxy-friendliness, auto-reconnect, one-way requirement).
**Common traps:** "SSE is just slow WebSocket" (it is a different tool with different guarantees); claiming SSE supports client→server messages (it does not — that channel is separate HTTP requests).
**Lesson:** §5 WebSocket vs SSE vs Long-Polling.

### Q8 — Reference answer

STDIO transport means the server runs as a **child process** of the client (or vice versa) and the two communicate over the process's standard file descriptors: the client writes JSON-RPC messages to the child's **stdin** and reads responses from the child's **stdout**, with each message framed as one newline-terminated JSON document (logs go to **stderr**). Two security properties vs. a network socket: (1) there is no network surface at all — nothing is listening on a port, so no remote attacker, scanner, or other machine can even reach the transport; the attack surface is limited to whatever process can spawn or already talks to the child. (2) The process boundary is a security boundary — the child runs with its own credentials and environment, and the parent can drop privileges, sandbox, or constrain it (and the OS enforces memory isolation between the two). (Also acceptable: no need for authentication machinery since the channel is private to the two processes.)

**Grading guide:** 6 pts for the concrete mechanics (child process, stdin/stdout/stderr roles, newline framing — all three required for full credit); 9 pts for two distinct security properties (no listening network surface; OS-enforced process isolation / privilege separation). Other defensible properties accepted.
**Common traps:** "STDIO means the terminal" (it is inherited pipes, not a human terminal); listing only one security property; confusing stdin/stdout directions.
**Lesson:** §7 STDIO Transport and §7.2 Security Properties of Local Transports.

### Q9 — Reference answer

The gateway (or the tool server behind it) must not resolve client-controlled URLs against internal infrastructure because the *server* performs the request: if a client supplies `http://169.254.169.254/latest/meta-data/` (cloud metadata) or `http://10.0.0.5:8080/admin`, the server — which sits inside the trusted network — will fetch it and typically return the response body to the client, exfiltrating internal data or triggering internal actions. This is SSRF: the attacker uses the server as a proxy into the internal network, bypassing the entire network perimeter. One defense: an **allowlist** enforced at the boundary — validate the URL's scheme (https only), resolve the hostname and reject private/link-local/loopback ranges (`10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`, `127.0.0.0/8`, `169.254.0.0/16`) before the request is made, and block redirects to disallowed hosts. (Also acceptable: egress proxy with destination filtering, DNS pinning, or "no internal ranges" network policy.)

**Grading guide:** 8 pts for the SSRF mechanism (server fetches attacker-chosen internal target; perimeter bypass; data exfiltration), with a concrete example; 7 pts for a real, specific defense (allowlist with scheme + IP-range checks after resolution is the expected one; egress filtering accepted).
**Common traps:** "validate that the URL is well-formed" (syntactic validation does nothing against SSRF — `http://10.0.0.5/` is well-formed); defenses that check the hostname *before* resolving it (DNS rebinding and redirects defeat them).
**Lesson:** §8 SSRF First Principles.

---

## Section C — Code Comprehension (25 points)

### Q10 — Reference answer

**(a)** The client ignores the `event:` field entirely — it only looks at `data:` lines. Any SSE frame with an **event name the client does not handle** (e.g., `event: notification\ndata: {...}\n\n`, or a comment line, or a future `event: ping` keep-alive frame) will have its `data` payload appended to `events` as if it were a message. In the shown stream this happens to work because both frames are `event: message`, but a server sending any other event type (or a `retry:` field, or a comment) would inject foreign data into the list. The bug class: **the client parses the SSE body as "all data lines are messages" instead of dispatching on the event name.**

**(b)** Without the `Content-Type` guard, the client would attempt to parse *any* 200 response as an event stream. In production a misrouted request (a proxy returning an HTML error page, a load balancer health-check response, a JSON error body with `Content-Type: application/json`) would be silently iterated as "SSE": `iter_lines` would yield HTML/JSON lines, none would start with `data:`, and the client would return an **empty list** — the request appears to succeed (no exception) but no result was ever delivered. The guard turns a silent, hard-to-diagnose failure into an immediate, explicit error naming the actual content type.

**(c)** The single 30-second value is a **total** timeout for `requests` (it applies to connection establishment *and* reading the response). For a *streaming* response this is the trap: a legitimate long-lived SSE stream that stays open (and stays quiet) for more than 30 seconds — e.g., a tool call that streams progress for two minutes — is killed mid-stream even though the server is healthy. The fix is to split the timeouts: `timeout=(connect_timeout, read_timeout)` — e.g., `timeout=(5, None)` or a short connect timeout with a *read* timeout that measures per-chunk inactivity rather than total stream duration, so an idle-but-healthy stream is distinguished from a dead one.

**Grading guide:** 9 pts for (a) — must identify the ignored `event:` field and describe a concrete frame that would corrupt the list (unnamed event type / comment / non-message event); 8 pts for (b) — must describe the silent-empty-list (or misparsed) failure mode, not just "it's good practice"; 8 pts for (c) — must identify the total-vs-read distinction and give the tuple form or an equivalent per-read timeout fix.
**Common traps:** for (a), saying "the bug is the `[DONE]` sentinel" (it is a server convention, not a client bug); for (b), only saying "wrong content type would be confusing"; for (c), proposing a *larger* total timeout (still kills long streams — it treats the symptom).
**Lesson:** §4 Server-Sent Events Mechanics (frame parsing) and §4.3 Content-Type Guards; §9 Timeouts (connect vs read vs total).
