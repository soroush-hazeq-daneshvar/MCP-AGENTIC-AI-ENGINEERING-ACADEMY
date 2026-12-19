# Season 02 — Exercise 02-09: Client Features and MRTR

**Lesson:** `seasons/season-02/lessons/02-09-client-features-sampling-roots-elicitation.md`
**Est. total time:** 4.5–6 hours
**Stack:** Python 3.12, pydantic v2, pytest — no MCP SDK (raw JSON-RPC only)

---

## Exercise 1: `requestState` sealer and verifier (45 min)

Implement state sealing with full replay binding (MRTR spec, rev `2026-07-28`:
requestState is attacker-controlled; MUST integrity-protect and reject failures;
SHOULD bind principal, expiry, and originating-request identifier).

**Starter code:**

```python
import base64, hashlib, hmac, json, time
from typing import Any


def seal(principal: str, method: str, params: dict[str, Any], key: bytes,
         ttl_s: int = 600) -> str:
    raise NotImplementedError("your job: body+HMAC, base64url")


def verify(state: str, principal: str, method: str, params: dict[str, Any],
           key: bytes) -> dict[str, Any] | None:
    """Return the payload, or None when: bad base64/bad MAC, expired state,
    principal mismatch, method mismatch, or params-digest mismatch."""
    raise NotImplementedError("your job")
```

**Acceptance criteria (pytest):**

1. Round trip: `verify(seal(...), ...)` returns the payload.
2. Tampered state (flip one base64 char) → `None`.
3. State older than `ttl_s` → `None` (freeze time with a monkeypatched `time.time`).
4. State sealed for principal `alice@x`, verified for `bob@x` → `None`.
5. State sealed for `tools/call` with params A, verified against params B → `None`.
6. State sealed for method `tools/call`, verified for `prompts/get` → `None`.

**Hint:** the digest is over `json.dumps(params, sort_keys=True)` — canonical JSON so
key order cannot dodge the check.

---

## Exercise 2: MRTR client pipeline — demux, fulfill, retry (60 min)

Build `MrtrClient.call_tool` (MRTR spec, rev `2026-07-28`, Client Requirements) over
an in-memory transport you also write:

```python
class InMemoryTransport:
    """records requests; returns queued responses; mints fresh ids 1, 2, 3, ..."""

    async def request(self, method: str, params: dict[str, Any]) -> dict[str, Any]:
        ...
```

**Requirements:**

- A response with `resultType` absent is treated as `"complete"` (older-server rule).
- `resultType: "input_required"`: for each key in `inputRequests`, fulfill the request
  (stub `_fulfill` for this exercise: return `{"action": "accept", "content":
  {"ticket": "OPS-42"}}` for `elicitation/create`), collect into `inputResponses`
  under the **same keys**, and retry the ORIGINAL method with the original params
  plus `inputResponses` and `requestState` (only when present).
- The retry uses a **new JSON-RPC id** (the transport's counter proves it).
- `requestState` is stored and echoed verbatim — a test asserts the bytes are
  identical and that the client never parsed it (spy on `json.loads` if needed).
- A result *without* `requestState` must NOT produce one on the retry: assert the
  retry params have no `requestState` key.

**Acceptance criteria:**

- Two-request sequence recorded: id 1 (original), id 2 (retry with `inputResponses`
  + `requestState`), then a `complete` result returned to the caller.
- A loop safety valve: after 5 consecutive `input_required` results the client
  raises `MrtrLoopError` (servers MAY re-prompt repeatedly; clients must not hang
  forever).

---

## Exercise 3: URL-mode elicitation with consent and defenses (40 min)

Implement `MrtrClient._elicit` for `mode: "url"` (Elicitation spec, rev `2026-07-28`).

**Requirements:**

- MUST NOT auto-fetch the URL or any of its metadata (assert with an httpx mock that
  zero requests were made before consent).
- MUST show the full URL to the (stubbed) user and obtain explicit consent.
- MUST NOT open the URL without consent; a declined user returns
  `{"action": "decline"}` with no navigation.
- Consent given → return `{"action": "accept"}` — no `content` field (out-of-band
  data never transits the client).
- Defensive checks (client-side SHOULD/SHOULD NOT rules): warn when the URL's
  registered domain differs from the server's advertised host; warn on Punycode
  (`xn--` labels); reject non-HTTPS in non-development mode.

**Acceptance criteria:** tests for no-prefetch, decline path, accept path, Punycode
warning, and http-rejection. Each test cites the spec sentence it enforces in a
comment.

---

## Exercise 4 (Debugging): The retry that corrupts state (45 min)

A junior engineer wrote this MRTR client. It has **five** spec violations. Write one
failing test per violation, then fix them.

```python
async def call_tool(self, name: str, arguments: dict[str, Any]) -> dict[str, Any]:
    params = {"name": name, "arguments": arguments}
    response = await self._transport.request("tools/call", params, id=1)  # fixed id
    result = response["result"]
    if result.get("resultType") == "input_required":
        responses = {}
        for key, req in result.get("inputRequests", {}).items():
            responses[key] = await self._fulfill(req["method"], req["params"])
        params["inputResponses"] = responses
        if "requestState" in result:
            params["requestState"] = result["requestState"].upper()  # normalize
        response = await self._transport.request("tools/call", params, id=1)  # reuse
        result = response["result"]
    if result.get("resultType") == "input_required":           # bug zone
        raise RuntimeError("server is misbehaving")             # bug zone
    return result
```

**Violations to find:**

1. **Fixed/reused JSON-RPC id** — initial request and retry MUST have different ids.
2. **Mutated `requestState`** (`.upper()`) — MUST echo exactly; MUST NOT modify.
3. **`input_required` treated as an error** — the client should retry-with-input
   again (the server MAY re-prompt for missing information), not crash.
4. **Params dict mutation across retries** — `params` accumulates keys from the
   previous attempt (e.g. an old `requestState` when the new result omits it);
   build a clean retry param set: if a new result has no `requestState`, the retry
   MUST NOT carry one.
5. **No loop bound** — a malicious/broken server can ping-pong forever; add the
   max-round-trips valve from Exercise 2.

**Acceptance criteria:** five red tests → five green tests; each fix annotated with
the MRTR spec sentence (rev `2026-07-28`, Client Requirements) it implements.

---

## Exercise 5 (Design): elicitation vs tool parameters vs URL mode (35 min)

For each flow, choose **form-mode elicitation**, **URL-mode elicitation**, or
**make it a tool parameter** (or config), and justify in ≤3 sentences citing the
spec (Elicitation, rev `2026-07-28` — the sensitive-data MUST, the human-decision
pattern; Roots deprecation — paths via tool params/config):

1. A `delete_database` tool that needs the operator to type the database name as
   final confirmation.
2. A GitHub-integration server that needs the user's PAT to call the API.
3. A `restart_service` tool where the on-call runbook requires picking a reason code
   from a fixed list at execution time.
4. A code-analysis server that needs to know which repo directory to scan.
5. A billing server that needs the user to complete a 3-D Secure payment step.

**Acceptance criteria:** a verdict table with rationales; #2 and #5 must be URL mode
(credentials/payment — MUST NOT pass through the client); #4 must reference the
Roots deprecation migration (tool parameters, resource URIs, or server
configuration); #1 and #3 differ only in your automation argument (scriptability →
parameter; in-the-moment human choice → elicitation) — state which you picked and
why.

---

## Exercise 6 (Advanced): legacy elicitation listener + dual-mode story (55 min)

Old servers (pre-`2026-07-28`) send `elicitation/create` as a standalone
server-initiated JSON-RPC request. Build the interop lane.

**Requirements:**

- `LegacyElicitationListener.on_server_request(message)`: accepts
  `elicitation/create` (any id the server chose — string or number), renders the
  form via the same `_elicit` code used by the MRTR pipeline (shared
  implementation — only the carrier differs), and returns a JSON-RPC result with
  the **same id**.
- Requests missing `mode` are treated as form mode (spec: clients MUST).
- Unsupported server-initiated methods → JSON-RPC error `-32601` with the same id.
- A short `ERA.md` or module docstring documenting your dual-mode decision table:
  modern server (MRTR) vs legacy server (standalone requests) — and how you detect
  the era (reference: Versioning rev `2026-07-28` Backward Compatibility; full
  treatment in chapter 02-12).

**Acceptance criteria:**

- A scripted exchange: server sends
  `{"jsonrpc": "2.0", "id": "srv-9", "method": "elicitation/create", "params":
  {...}}`; the listener replies `{"jsonrpc": "2.0", "id": "srv-9", "result":
  {"action": "accept", "content": {...}}}`.
- Number ids echoed as numbers (no `"srv-9"`-style stringification).
- `-32601` path for `sampling/createMessage` (your client chose not to support the
  deprecated feature — say so in a comment citing SEP-2577).
- One integration test running BOTH lanes against two fake servers: a modern
  MRTR server and a legacy server, same `_elicit` code underneath.
