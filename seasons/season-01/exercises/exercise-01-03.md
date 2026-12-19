# Season 01 — Exercise 01-03: JSON-RPC 2.0

**Lesson:** `seasons/season-01/lessons/01-03-json-rpc-2-0.md`  
**Lab:** `labs/season-01/lab-01-03-json-rpc-2-0.ipynb`  
**Est. total time:** 2.5–3.5 hours

---

## Exercise 1: All five fates of a request (25 min)

Using the dispatcher from lesson section 9.2, write test cases that drive **all seven** outcomes:
1. Success (result returned, id echoed).
2. Parse error (-32700).
3. Invalid request (-32600) — send `{"jsonrpc": "1.0", "method": "ping", "id": 1}`.
4. Method not found (-32601).
5. Invalid params (-32602) — register a handler with a required param, then omit it.
6. Internal error (-32603) — register a handler that raises `RuntimeError`.
7. Notification (no id) — verify `None` is returned (no response at all).

**Acceptance:** seven test cases, each asserting the exact error code (or lack of response). All pass.

---

## Exercise 2: Pending-request table — client core (30 min)

Implement the client half of the correlation protocol:

```python
import asyncio
import itertools
import json
from typing import Any

class JsonRpcClient:
    _ids = itertools.count(1)

    def __init__(self):
        self.pending: dict[int, asyncio.Future] = {}
        self.received: list[dict] = []   # for testing

    async def send(self, method: str, params: dict | None = None) -> Any:
        request_id = next(self._ids)
        future: asyncio.Future = asyncio.get_running_loop().create_future()
        self.pending[request_id] = future
        frame = json.dumps({"jsonrpc": "2.0", "method": method,
                            "params": params, "id": request_id})
        await self._write(frame)                 # your transport write
        return await future

    async def receive(self, frame: str) -> None:
        """Reader-side: match response to pending request and resolve/reject."""
        # your implementation here
```

**Task:** implement `receive`: parse the response, look up the id in `pending`, resolve the future with `result` or reject it with an exception carrying the error code+message. Test it by simulating out-of-order arrival: send requests 1 and 2, then feed responses in order id=2, then id=1. Assert that each `await`ed call gets the *right* result despite the reversed arrival order.

**Acceptance:** two futures resolved correctly from out-of-order frames; a test where id=1's response carries an error, and the future raises with that error.

---

## Exercise 3: Framing over pipes — real subprocesses (30 min)

Spawn a child process (using lesson 01-01 section 9.1's pattern, extended):
1. Parent sends newline-framed JSON-RPC requests to the child's stdin.
2. Child reads, dispatches through your dispatcher from Exercise 1, and writes responses (or nothing, for notifications) to stdout.
3. Parent uses your `JsonRpcClient` from Exercise 2 for the reader side.

**Test:** concurrent requests — send three requests, read three responses (in any order). Verify correlation works. Then send a notification and verify no response arrives (use `asyncio.wait_for` with a 1-second timeout to prove absence).

**Acceptance:** subprocess conversation log showing all three requests, matched responses, and the absence of any reply for the notification.

---

## Exercise 4: Debug — the helpful notification handler (20 min)

This dispatcher has a bug: it "helpfully" acknowledges notifications with a `{"result": "ack"}` response, violating the spec. The downstream effect: a strict client rejects the unexpected response frame, logs a protocol violation, or worse, matches it against the wrong request.

```python
async def handle_raw(self, raw: str) -> JsonRpcResponse | None:
    # ... parse and validate as before ...
    if is_notification:
        # BUG: replies to notifications
        return JsonRpcResponse(jsonrpc="2.0", result="ack", id=None)
    # ... rest is fine ...
```

**Task:** (a) Run a client that sends `{"jsonrpc": "2.0", "method": "ping"}` as a notification and reads one response frame — show what happens. (b) Fix the dispatcher: notifications return `None`. (c) Add a doc-comment on the notification branch: "the sender has explicitly waived the right to a reply — answering is a protocol violation" (cite the spec section).

**Acceptance:** before/after traces; the doc-comment explaining why.

---

## Exercise 5: Design — result vs error placement (25 min)

You are designing a `host_metrics` JSON-RPC method. For each failure, decide: (a) successful result with error info, (b) -32000..-32099 server-range error, (c) -32602 invalid params, or (d) -32603 internal error. Justify each choice in one sentence.

| Failure | Your placement |
|---|---|
| Requested host does not exist | ? |
| Requested metric is not a valid metric name | ? |
| Database connection failed during the query | ? |
| Handler code has a `None` bug, raised `AttributeError` | ? |
| Host exists but has no data for the requested time range | ? |
| Requesting 10,000 metrics in one call (resource abuse) | ? |

**Acceptance:** six placements with justifications. (Reference answer: 1→result or server-range; 2→-32602; 3→server-range; 4→-32603; 5→result with empty list + metadata; 6→-32602 for exceeding a documented max, or server-range for resource violation — the point is the reasoning, not the single "right" answer. State which layer (caller's fault vs your fault) each failure belongs to.)

---

## Exercise 6 (optional): From dispatcher to an HTTP handler (15 min)

Adapt lesson section 9.3's Starlette sketch into a real runnable endpoint. Use `uvicorn` to serve `POST /jsonrpc` on port 8000. Verify with `curl`:

```bash
curl -X POST http://localhost:8000/jsonrpc \
     -H "Content-Type: application/json" \
     -d '{"jsonrpc": "2.0", "method": "ping", "id": 1}'
```

**Acceptance:** a 200 response containing `{"jsonrpc": "2.0", "result": "pong", "id": 1}`; a second call with an unknown method returns 200 with error code -32601 (transport 200 + protocol error in body — the layered status principle).
