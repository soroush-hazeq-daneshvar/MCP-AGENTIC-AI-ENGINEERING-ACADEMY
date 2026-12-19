# Chapter 01-04: HTTP and Transport Fundamentals

```
Chapter:      01-04
Title:        HTTP and Transport Fundamentals
Est. time:    4–6 hours
Prerequisites: 01-01 (boundaries, STDIO), 01-03 (JSON-RPC framing)
Lesson file:  seasons/season-01/lessons/01-04-http-and-transport-fundamentals.md
Exercises:    seasons/season-01/exercises/exercise-01-04.md
Lab:          labs/season-01/lab-01-04-http-and-transport-fundamentals.ipynb
Quiz:         assessments/season-01/quizzes/quiz-01-04.md
```

## 1. Chapter Introduction

MCP speaks two transports: **STDIO** for local subprocess servers (01-01) and **Streamable HTTP** for remote ones. "Streamable HTTP" is not a marketing word — it is a precise combination of the HTTP mechanics this chapter teaches: a single POST endpoint that answers either with a plain JSON body *or* by upgrading the response to a **Server-Sent Events** stream. If you know HTTP/1.1 semantics, SSE framing, timeouts, and connection reuse at the mechanical level, Season 02's transport chapters become configuration; if you don't, they become folklore.

You already operate HTTP daily (Prometheus scrapes, webhooks, APIs). This chapter goes one level below operations: what a request *is* on the wire, what chunked transfer and keep-alive actually do, how SSE frames are delimited, and why every client call needs a timeout. We build a raw asyncio HTTP+SSE server in ~40 lines — not to replace your stack, but so no part of "the server streams events" is ever magic again.

## 2. Learning Objectives

After completing this chapter you can:

1. Explain TCP sockets, ports, and localhost; read an HTTP/1.1 request at the byte level.
2. Use HTTP semantics precisely: methods, status classes, headers, `Content-Type`, chunked transfer, keep-alive.
3. Make HTTP calls with `httpx` (timeouts, connection pooling, streaming).
4. Implement and consume **SSE** (text/event-stream): frame format, event boundaries, reconnect behavior.
5. Compare SSE vs WebSocket vs long-polling, and choose correctly.
6. Explain MCP's Streamable HTTP shape (POST + JSON body or POST + SSE stream) as a direct composition of these mechanics.
7. Apply the transport security floor: TLS, SSRF awareness, localhost-is-not-a-lock, size limits.

## 3. Prerequisites

- 01-01 (STDIO transport, framing), 01-03 (JSON-RPC messages — what the bodies carry).
- Comfortable with `curl`; Python `asyncio` basics from 01-05/01-06 are used in the lab.

## 4. Theory: Detailed Explanation

### 4.1 Under HTTP: TCP, sockets, ports

HTTP/1.1 rides on TCP: a reliable, ordered, byte-stream connection identified by a 4-tuple (source IP:port, destination IP:port). A *socket* is one endpoint of that connection. "Listening on port 8000" means the kernel accepts connections whose destination port is 8000 and hands the server one socket per client. `localhost`/`127.0.0.1` traffic never touches a physical interface — the kernel short-circuits it (fast, but still a real protocol stack: still connection setup, still buffering).

One consequence you will use constantly: **many connections can be open to one port simultaneously** — each is a separate socket with independent state. That is the substrate under keep-alive, connection pools, and every "concurrent requests over one session" design in this academy.

### 4.2 HTTP/1.1 on the wire

A request is startlingly simple text:

```text
POST /mcp HTTP/1.1\r\n
Host: localhost:8000\r\n
Content-Type: application/json\r\n
Content-Length: 58\r\n
\r\n
{"jsonrpc":"2.0","method":"ping","id":1}
```

Line 1: method, path, version. Headers: `key: value` pairs, terminated by a blank line (`\r\n\r\n`). Body: `Content-Length` bytes (or chunked — 4.3). The response mirrors the shape with a status line (`HTTP/1.1 200 OK`).

**Status classes** (RFC 9110): 1xx informational, 2xx success, 3xx redirection, 4xx client's fault, 5xx server's fault. Protocol designers live in this taxonomy: JSON-RPC-over-HTTP maps *transport* success to 2xx and carries *protocol* errors in the body — an MCP server answering a method-not-found returns **HTTP 200** with a JSON-RPC error object. Conflating the two layers is the classic integration bug ("we returned 404 because the method wasn't found" — no: the transport found your endpoint fine).

**Headers worth your attention:** `Content-Type` (the body's format — `application/json` for JSON-RPC; `text/event-stream` for SSE), `Content-Length` vs `Transfer-Encoding: chunked`, `Connection: keep-alive` (4.3), `Accept` (what the client will consume — MCP clients use it to negotiate SSE).

### 4.3 Keep-alive, chunked transfer, connection pooling

**Keep-alive** (HTTP/1.1 default): after one request/response, the TCP connection stays open for the next — amortizing connection setup (a localhost TCP handshake is tens of microseconds; a WAN one is a full RTT plus TLS). **Connection pooling** is the client-side bookkeeping: keep N warm connections, reuse them, open more on demand, close idle ones. `httpx.Client`/`AsyncClient` does this for you; knowing it exists explains why the *first* request is slower and why connection storms (opening thousands of short-lived connections) devastate servers.

**Chunked transfer** (`Transfer-Encoding: chunked`): the sender does not know the total length in advance, so it sends the body as `size-in-hex\r\n data \r\n` chunks, ending with a zero-length chunk. This is how a server streams a response it is still *computing* — the mechanism under both progressive JSON responses and SSE.

### 4.4 Server-Sent Events — the streaming half of Streamable HTTP

SSE (part of the HTML living standard) is a minimal, disciplined streaming format over HTTP:

```text
HTTP/1.1 200 OK\r\n
Content-Type: text/event-stream\r\n
\r\n
event: message\r\n
data: {"jsonrpc":"2.0","result":{"free":12.4},"id":1}\r\n
\r\n
data: {"jsonrpc":"2.0","method":"notifications/progress","params":{...}}\r\n
\r\n
```

Rules that matter to a protocol engineer:

1. **Frames are separated by blank lines**; `data:` lines carry payload (multi-line data = multiple `data:` lines, joined with `\n`); optional `event:` and `id:` fields.
2. The connection stays open; the server pushes frames as they happen. The client reads incrementally — **a chunk boundary is not a frame boundary** (TCP delivers bytes; the parser must buffer and split on `\n\n` — the lab makes you implement exactly this).
3. **Reconnect is built in:** on disconnect the browser-grade client reconnects and sends `Last-Event-ID` — the server can resume from the last delivered frame id. (MCP's use of SSE does not rely on browser reconnect; the lesson is that resumability was a design consideration of the format.)
4. It is **unidirectional** (server→client) over a plain HTTP response — no upgrade, no second protocol, proxy-friendly.

**SSE vs WebSocket vs long-polling:**

| | SSE | WebSocket | Long-polling |
|---|---|---|---|
| Direction | server→client only | bidirectional | client asks, server holds |
| Transport | plain HTTP response | upgraded separate protocol | plain HTTP, repeated |
| Complexity | minimal | framing, ping/pong, upgrade handshake | trivial but chatty |
| Proxies/infra | friendly | occasionally hostile | friendly |
| Fit | server push of events | true bidirectional channels | legacy/fallback |

MCP's Streamable HTTP chose POST+optional-SSE precisely because its traffic is asymmetric: client requests go as POSTs; server pushes (progress, notifications, multiple messages per request) ride the SSE stream of that POST's response. WebSocket's bidirectionality was unnecessary complexity; long-polling's chattiness was unnecessary cost.

### 4.5 The client discipline: timeouts, limits, streaming

Three non-negotiables for every HTTP client call in this academy:

1. **Timeouts, always.** `httpx` defaults are generous; set explicit connect/read/write timeouts. A hung upstream without a timeout is a resource leak that compounds (01-05 §4.8).
2. **Size limits.** Cap response bodies before parsing; a hostile or buggy endpoint returning gigabytes must not OOM you.
3. **Stream, don't buffer, when the server streams.** `client.stream()` gives you chunks as they arrive; `resp.json()` waits for the whole body. Token-by-token model output and SSE protocol frames *require* streaming consumption.

### 4.6 STDIO vs HTTP as protocol transports (the decision)

| | STDIO | Streamable HTTP |
|---|---|---|
| Boundary | subprocess on one host | any network distance |
| Framing | newline-delimited JSON (you own it) | HTTP body / SSE frames (the stack owns it) |
| Lifecycle | client owns process (spawn/kill) | server owns itself (deployment, scaling) |
| Security | process credentials, OS isolation | TLS, authn/authz (Season 04) |
| Latency | µs | network-bound |
| Fit | local tools, IDEs, single-user | shared services, remote agents, multi-tenant |

Same protocol (JSON-RPC), same methods, different transport — the layering from 01-03 paying off: your dispatcher is transport-agnostic; each transport contributes framing, delivery, and lifecycle.

## 5. Fundamental Concepts

| Term | Definition |
|---|---|
| Socket / port | TCP endpoint / destination number the kernel matches connections against |
| Request line / status line | `METHOD path HTTP/1.1` / `HTTP/1.1 code reason` |
| Content-Type | Body format declaration (`application/json`, `text/event-stream`) |
| Chunked transfer | Length-unknown bodies sent as sized chunks — the streaming primitive |
| Keep-alive / pooling | Reusing TCP connections across requests / client-side warm-connection management |
| SSE | `text/event-stream`: blank-line-separated `data:` frames over one open response |
| Frame vs chunk | Protocol message boundary vs TCP delivery boundary — not the same thing |
| Streamable HTTP | MCP transport: POST + JSON body response, or POST + SSE stream response |
| Timeout / size cap | Client-side deadline / response-body bound — mandatory on every call |

## 6. Technical Architecture

MCP's two transports, drawn with this chapter's mechanics:

```
STDIO TRANSPORT (local)                     STREAMABLE HTTP TRANSPORT (remote)
 ┌────────┐  newline-JSON frames           ┌────────┐   POST /mcp  (JSON body)
 │ client  │◄───── pipe (µs) ─────►┌─────┐  │ client │◄──── HTTP(S) ────►┌──────┐
 └────────┘                        │server│  └────────┘   response:       │server│
      owns process lifecycle       └─────┘               ├─ 200 + JSON body (single)
      stderr = logs (never frames)                        └─ 200 + text/event-stream
                                                          SSE frames: responses,
                                                          notifications, progress
                                                          (multiple messages/POST)
```

## 7. Internal Execution Details

**What `httpx` does per request (pooled):** take a warm connection (or dial+TLS), write the request bytes, await the response head, then either read the body fully (`json()`) or hand you chunks (`stream()`). Timeouts are enforced per-phase (connect/read/write/pool) — a *pool timeout* fires when all pooled connections are busy and the pool cap is reached: your first encounter with client-side backpressure.

**What the SSE parser must do:** read bytes → append to buffer → scan for `\n\n` (frame boundary) → emit complete frames → keep the remainder. Identical logic to the STDIO newline framer from 01-01/01-03 — one parser pattern, two transports; the lab and the TS lab both make you implement it once, properly.

**Why the raw asyncio server in the lab:** `asyncio.start_server` gives you sockets and bytes — you write the status line, headers, and SSE frames by hand. After that, "the framework does it for me" is a statement about convenience, not about magic.

## 8. Diagrams

```
ONE POST, TWO RESPONSE MODES (MCP Streamable HTTP, Season 02 preview)
 client                                   server
   │ POST /mcp  {jsonrpc request}  ─────►│
   │                                     │ (simple request)
   │◄── 200 OK, application/json ────────│  body = the one response
   │
   │ POST /mcp  {jsonrpc request}  ─────►│
   │◄── 200 OK, text/event-stream ───────│  frame: progress notification
   │◄── data: {...} (frame) ─────────────│  frame: another notification
   │◄── data: {...} (frame) ─────────────│  frame: the final response
   │◄── [stream closes] ─────────────────│

CHUNK ≠ FRAME
wire:   [chunk1: "data: {\"jsonrpc\":...\"id\":1}\n\ndata: {\"js"]  [chunk2: "onrpc\":...}\n\n"]
parser: buffer += chunk; while "\n\n" in buffer: emit frame; keep tail
```

## 9. Code Examples

### 9.1 A raw asyncio HTTP + SSE server (~40 lines, no frameworks)

```python
"""Minimal HTTP/SSE server on raw asyncio — mechanics, not magic.

Endpoints: GET /health (JSON), GET /events (SSE, 3 frames), GET /slow (3s sleep).
"""
from __future__ import annotations

import asyncio
import json


async def handle_client(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
    request_line = await reader.readline()          # b"GET /health HTTP/1.1\r\n"
    parts = request_line.decode().split()
    if len(parts) < 2:
        writer.close(); return
    method, path = parts[0], parts[1]
    while (header := await reader.readline()) not in (b"\r\n", b"\n", b""):
        pass                                       # drain headers until blank line

    if path == "/health":
        body = json.dumps({"status": "ok"}).encode()
        writer.write(b"HTTP/1.1 200 OK\r\nContent-Type: application/json\r\n"
                     + f"Content-Length: {len(body)}\r\n".encode()
                     + b"Connection: close\r\n\r\n" + body)
    elif path == "/events":
        writer.write(b"HTTP/1.1 200 OK\r\nContent-Type: text/event-stream\r\n"
                     b"Connection: close\r\n\r\n")
        for i in range(3):
            frame = f"event: message\ndata: {{\"tick\": {i}}}\n\n".encode()
            writer.write(frame)
            await writer.drain()                   # push each frame as it happens
            await asyncio.sleep(0.05)
    elif path == "/slow":
        await asyncio.sleep(3.0)
        writer.write(b"HTTP/1.1 200 OK\r\nContent-Length: 2\r\n\r\nok")
    else:
        writer.write(b"HTTP/1.1 404 Not Found\r\nContent-Length: 0\r\n\r\n")

    await writer.drain()
    writer.close()


async def main() -> None:
    server = await asyncio.start_server(handle_client, "127.0.0.1", 0)  # ephemeral port
    port = server.sockets[0].getsockname()[1]
    print(f"listening on http://127.0.0.1:{port}")
    async with server:
        await server.serve_forever()


if __name__ == "__main__":
    asyncio.run(main())
```

### 9.2 Consuming it with httpx: JSON, SSE streaming, timeout

```python
"""The client discipline: timeouts, streaming, frame parsing."""
from __future__ import annotations

import asyncio
import json

import httpx


async def main(base_url: str) -> None:
    async with httpx.AsyncClient(timeout=httpx.Timeout(5.0, connect=2.0)) as client:
        # 1. Plain JSON
        resp = await client.get(f"{base_url}/health")
        resp.raise_for_status()
        print("health:", resp.json())

        # 2. SSE streaming — parse frames yourself (chunk ≠ frame!)
        frames: list[dict] = []
        buffer = ""
        async with client.stream("GET", f"{base_url}/events") as stream:
            async for chunk in stream.aiter_text():        # chunks: arbitrary bytes
                buffer += chunk
                while "\n\n" in buffer:                    # frame boundary
                    raw_frame, buffer = buffer.split("\n\n", 1)
                    data_lines = [ln[5:] for ln in raw_frame.splitlines()
                                  if ln.startswith("data:")]
                    if data_lines:
                        frames.append(json.loads("\n".join(data_lines)))
        print("sse frames:", frames)                       # [{'tick': 0}, {'tick': 1}, {'tick': 2}]

        # 3. Timeout proof — /slow sleeps 3s; we allow 0.5s
        try:
            await client.get(f"{base_url}/slow", timeout=0.5)
        except httpx.TimeoutException as exc:
            print("timeout as designed:", type(exc).__name__)


if __name__ == "__main__":
    asyncio.run(main("http://127.0.0.1:8000"))
```

### 9.3 The transport-agnostic payoff (01-03's dispatcher over HTTP)

```python
"""The same dispatcher from 01-03, served over HTTP — the Season 03 server shape."""
from __future__ import annotations

import httpx
import uvicorn                                    # used only in Season 03+ labs
from starlette.applications import Starlette      # shown as the production shape;
from starlette.requests import Request            # the raw server above is the
from starlette.responses import JSONResponse      # mechanics lesson


async def rpc_endpoint(request: Request) -> JSONResponse:
    dispatcher = request.app.state.dispatcher      # from 01-03
    response = await dispatcher.handle_raw((await request.body()).decode())
    if response is None:                           # notification over HTTP:
        return JSONResponse(None, status_code=202)  # acknowledge, no body
    return JSONResponse(json.loads(response.model_dump_json(exclude_none=True)))
```

The dispatcher neither knows nor cares that it now serves HTTP — framing and transport are the server's job; message semantics are the dispatcher's.

## 10. Practical Engineering Scenarios

**Scenario — progress for a 30-second tool call.** A remote MCP tool runs 30 s. Without streaming, the client stares at a pending POST for 30 s (timeout risk, no feedback). With SSE, the server upgrades the response and emits progress notification frames every second, then the final response frame — the client shows progress and never trips its own timeout. This is *the* reason Streamable HTTP exists, and you will implement it in Season 03.

**Scenario — the proxy that eats SSE.** A corporate proxy buffers `text/event-stream` responses (legacy behavior for non-streaming content types), so "streaming" arrives all at once at the end. Diagnosis: frames arrive in one burst; fix: `X-Accel-Buffering: no`-style headers or proxy config. Lesson: streaming is a contract the *whole path* must honor — one reason MCP also defines the plain-JSON response mode.

## 11. Common Mistakes

1. **No timeouts** — every call gets explicit ones; the "it worked in dev" hang is a timeout you didn't set.
2. **Parsing chunks as frames** — TCP gives you arbitrary byte runs; buffer and split on the frame boundary (the parser in 9.2).
3. **Conflating HTTP status with protocol status** — JSON-RPC errors ride HTTP 200; 4xx/5xx mean the *transport* failed (auth, size, crash).
4. **Ignoring `Content-Type`** — treating an SSE response as JSON (or vice versa) breaks at the parser, far from the cause.
5. **Unbounded response bodies** — cap sizes before reading; hostile endpoints exist.
6. **Connection storms** — a new connection per request (no pooling) collapses under load; reuse clients (`AsyncClient` as a context/lifespan object, not per-call).
7. **Assuming localhost is safe** — any local process (and on some configs, other users) can reach your port; Season 04 puts auth on local services too.

## 12. Security Implications

- **TLS everywhere off-loopback.** Plain HTTP leaks bodies (prompts, tool results, credentials) to every hop; Season 04 makes TLS + OAuth 2.1 the remote-MCP standard.
- **SSRF — the first meeting.** If your server fetches a URL that came from user/model input, it can be pointed at internal services (`http://169.254.169.254/…`, internal admin panels). Rules: allowlist schemes/hosts, deny link-local/private ranges by default, never follow redirects blindly. Season 04 treats this as a named threat with a full defense.
- **Header injection** — never place untrusted input into response headers unvalidated (newlines in headers = header smuggling).
- **Request size limits** — cap body sizes at the server (memory DoS) exactly as you cap them at the client.
- **Local services still need authz** — "only I can reach it" is a network assumption, not a security control; least privilege applies to loopback listeners too.

## 13. Performance Considerations

- Connection reuse is the first-order win: measure first-request vs pooled-request latency once and never forget it.
- Streaming changes memory shape: constant buffer vs whole-body accumulation — for multi-MB model outputs this is the difference between flat and spiking RSS.
- SSE frames are cheap but not free: batch micro-events (progress every N items, not every item) — a pattern MCP's progress notifications recommend.
- Timeouts are *tuned per purpose*: connect (tight), read (loose for long streams — or replaced by idle-timeout logic on streams), write (tight). One global timeout fits nothing.

## 14. Engineering Trade-offs

| Decision | Wins | Costs |
|---|---|---|
| SSE vs WebSocket | Simple, proxy-friendly, HTTP-native | One-directional; client sends separate POSTs |
| Plain JSON response vs SSE upgrade | Simple, cacheable, one message | No progress/push; long calls look hung |
| STDIO vs HTTP transport | µs + process isolation vs reach + scale | Local-only vs network security surface |
| Long-polling (legacy) | Works everywhere | Chattiness; latency; server load |
| Client pooling | Latency amortized | Pool cap tuning; pool-timeout failures |

## 15. Official References

- RFC 9110 — HTTP Semantics: https://www.rfc-editor.org/rfc/rfc9110 — stable; verified 2026-12-19.
- RFC 9112 — HTTP/1.1 (message syntax, chunked, keep-alive): https://www.rfc-editor.org/rfc/rfc9112 — stable; verified 2026-12-19.
- SSE — HTML Living Standard, Server-sent events section: https://html.spec.whatwg.org/multipage/server-sent-events.html — stable living standard; verified 2026-12-19.
- MDN: Using server-sent events (frame format, reconnect, `Last-Event-ID`): https://developer.mozilla.org/en-US/docs/Web/API/Server-sent_events/Using_server-sent_events — stable; verified 2026-12-19.
- httpx documentation (timeouts, pooling, streaming): https://www.python-httpx.org/ — stable; verified 2026-12-19.
- MCP specification — transports (context for Streamable HTTP; full treatment Season 02): https://modelcontextprotocol.io/specification/2026-07-28 — verified 2026-12-19 via the official GitHub mirror.

## 16. Practical Exercises

Full set in `seasons/season-01/exercises/exercise-01-04.md`:

1. **Raw server + client** — extend the lab server with a `/metrics` endpoint; consume it.
2. **Frame parser under adversarial chunks** — feed the SSE parser 1-byte chunks; verify frames.
3. **Timeout matrix** — measure connect/read/pool timeouts against `/slow`.
4. **Debugging** — a client that hangs forever on a stalled server; add the missing discipline.
5. **Design** — choose transports (STDIO vs HTTP, JSON vs SSE) for five service scenarios.

## 17. Knowledge Review

1. **Q:** Why can an MCP method-not-found arrive with HTTP 200? **A:** The transport succeeded (endpoint reached, response delivered); the *protocol* error rides the JSON-RPC body — the two layers have separate status systems.
2. **Q:** What delimits an SSE frame, and why isn't a TCP chunk a frame? **A:** A blank line (`\n\n`) delimits frames; TCP chunks are arbitrary byte runs — the parser must buffer and split on frame boundaries.
3. **Q:** What does keep-alive buy, and what does pooling add? **A:** Reusing one TCP connection across requests (amortizing setup); pooling manages a set of warm connections for concurrent use.
4. **Q:** Why did MCP's HTTP transport choose POST+SSE over WebSocket? **A:** Traffic is asymmetric (client POSTs; server pushes responses/notifications/progress); SSE is plain HTTP — simpler, proxy-friendly — and bidirectionality was unneeded complexity.
5. **Q:** Your server fetches a URL from user input — name the threat and one control. **A:** SSRF; allowlist destinations and deny private/link-local ranges by default (full defense in Season 04).

## 18. Chapter Examination

Take the closed-book quiz: `assessments/season-01/quizzes/quiz-01-04.md` (100 points, pass ≥ 80). Lab: `labs/season-01/lab-01-04-http-and-transport-fundamentals.ipynb`.
