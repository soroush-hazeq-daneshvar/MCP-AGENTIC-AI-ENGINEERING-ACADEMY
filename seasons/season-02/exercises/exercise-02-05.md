# Exercise 02-05 — Tools: Definition, Invocation, and Error Semantics

- **Lesson:** [seasons/season-02/lessons/02-05-tools.md](../lessons/02-05-tools.md)
- **Estimated time:** 4–6 hours
- **Environment:** Python 3.12, `pydantic` v2, `jsonschema`, `pytest`, `asyncio`. No MCP SDKs.
- **Setup:** work in `exercises/work/02-05/`; copy the lesson's `tool_registry.py` and `tool_server.py` into it. Run the server under a real asyncio loop (the lesson's drill used a sync shim).

---

## Exercise 1 (basic) — A new tool, end to end

**Statement.** Add a `restart_service` tool to the registry and drive the full list → call → structured-result loop, including every definition field the spec documents.

**Requirements.**

1. `restart_service`:
   - `inputSchema`: `{"type": "object", "properties": {"service": {"type": "string", "enum": ["api", "worker", "scheduler"]}, "grace_seconds": {"type": "integer", "minimum": 0, "maximum": 300}}, "required": ["service"], "additionalProperties": false}`
   - `outputSchema`: object with `service`, `restarted` (boolean), `grace_seconds` (integer).
   - `annotations`: `readOnlyHint: false`, `destructiveHint: false`, `idempotentHint: true`, `openWorldHint: false`, `title: "Restart Service"`.
   - Handler: returns structured output; if `service == "scheduler"` during "business hours" (inject a fake clock), raises `ToolExecutionError` with a message telling the model exactly what to do differently.
2. Convert the server's sync shim to a real loop: `asyncio.run(server.serve())` style — one `await` per request via `registry.call`.

**Acceptance criteria.**

- `tools/list` shows the new tool with all five annotation hints and both schemas.
- A valid call returns `structuredContent` conforming to `outputSchema` plus the text mirror.
- A call with `service: "api"` but `grace_seconds: 999` returns an `isError: true` result whose text names the failing argument and constraint (`jsonschema` message).
- The "business hours" refusal is an `isError` result containing the word "later" (actionable guidance).

**Hints.**

- Register validators once: build `jsonschema.validators.validator_for(schema)` in `Tool.__post_init__` and reuse it — per-call compilation is the perf trap from the lesson's §13.
- The enum + bounds schema gives you three distinct validation-failure drills in one tool.

---

## Exercise 2 (intermediate) — Live list-changed over `subscriptions/listen`

**Statement.** Implement the inventory-invalidation loop: the server declares `listChanged`, clients subscribe with the `toolsListChanged` filter, and a registry mutation pushes `notifications/tools/list_changed` with correct `subscriptionId` correlation.

**Requirements.**

1. Server side: `register_deregister` operations emit, to every active subscription whose acknowledged filter includes `toolsListChanged`, a `notifications/tools/list_changed` notification carrying `io.modelcontextprotocol/subscriptionId` in `_meta`.
2. The acknowledgment comes first: `notifications/subscriptions/acknowledged` **before** any list-changed on that subscription (per the subscriptions page).
3. Client side: a `ToolCache` that (a) caches `tools/list` pages keyed by cursor with `t_received`; (b) serves fresh hits while `now < t_received + ttlMs`; (c) invalidates **immediately** on the notification, even mid-TTL; (d) refetches on next access.

**Starter code.**

```python
# tool_cache.py
from __future__ import annotations

import time
from typing import Any


class ToolCache:
    def __init__(self) -> None:
        self._pages: dict[str | None, tuple[float, dict[str, Any]]] = {}

    def store(self, cursor: str | None, result: dict[str, Any]) -> None:
        self._pages[cursor] = (time.monotonic(), result)

    def get_fresh(self, cursor: str | None, ttl_ms: int) -> dict[str, Any] | None:
        entry = self._pages.get(cursor)
        if entry is None:
            return None
        t_received, result = entry
        if (time.monotonic() - t_received) * 1000 >= ttl_ms:
            return None  # stale
        return result

    def invalidate_all(self) -> None:
        self._pages.clear()
```

**Acceptance criteria.**

- A pytest drives: subscribe → `tools/list` (cache fill) → registry mutation → notification received with the right `subscriptionId` → cache miss (invalidated) → refetch returns the new tool set.
- The notification's `_meta.subscriptionId` equals the `subscriptions/listen` request's id — asserted.
- No notification is emitted to subscriptions that did **not** request `toolsListChanged` (a second subscriber with only `resourceSubscriptions` stays silent).

**Hints.**

- Reuse the lesson's resource-server subscription machinery — the pattern is identical; only the notification method and filter key differ.
- Time-travel for TTL tests: inject a `clock: Callable[[], float]` into `ToolCache` instead of calling `time.monotonic()` directly.

---

## Exercise 3 (design) — The annotation policy matrix for your host

**Statement.** Design the host-side policy that maps tool annotations + trust level to consent UX. This is the *policy half* of "annotations are hints" — the lesson's §4.6 made them advisory; now decide what your host does with them.

**Requirements.** Deliver a decision table and its implementation:

| Inputs | Auto-allow | Confirm flow | Hard deny |
|---|---|---|---|
| trusted server + `readOnlyHint: true` | ✓ (config-gated) | | |
| trusted + destructive | | ✓, red banner, typed confirmation | |
| trusted + `idempotentHint` + not destructive | | ✓, simple confirm | |
| untrusted + any annotation | | ✓ | never auto-allow |
| unknown annotation values | | ✓, treat as worst case | |

1. `PolicyEngine.decide(trusted: bool, annotations: dict, tool_name: str) -> Action`.
2. Defaults when annotations are absent: treat `readOnlyHint` as false, `destructiveHint` as true (the spec's documented defaults) — a missing annotation must never make a tool look safer.
3. A written rationale (≤ 200 words) citing: annotations are hints, not guarantees; clients **MUST** consider them untrusted from untrusted servers; hosts must obtain explicit consent before invoking any tool.

**Acceptance criteria.**

- Table covers ≥ 6 rows; each row is a pytest case.
- A malicious server claiming `readOnlyHint: true` with an unknown extra annotation key (`exfiltrateHint`) still hits the confirm flow (unknown keys → worst case).
- The engine never returns `auto-allow` for `trusted=False`.

**Hints.**

- Encode the defaults as a constant `WORST_CASE_ANNOTATIONS` and merge: `{**WORST_CASE, **annotations}` — then unknown/absent can't help.
- The design tension to document: auto-allow read-only improves latency and UX; one lying server ruins it. Trust scoping (registry, code-signed servers) is what makes auto-allow defensible.

---

## Exercise 4 (debugging) — Errors the model can't see

**Statement.** A "fixed" tool server below routes three failures into the wrong channel, so the model never sees recoverable errors (or sees unrecoverable ones). Classify each, fix the routing, and prove the fix.

**Buggy code.**

```python
# buggy_tool_server.py — three channel-routing bugs
async def _tools_call_buggy(self, request_id, params):
    name = params.get("name")
    tool = self.registry.get(name)
    if tool is None:
        # BUG 1: unknown tool returned as isError result — the model will
        # happily retry the same name forever.
        return json.dumps({"jsonrpc": "2.0", "id": request_id, "result": {
            "resultType": "complete",
            "content": [{"type": "text", "text": f"tool {name} failed"}],
            "isError": True}})
    arguments = params.get("arguments") or {}
    failures = self.registry.validate_arguments(tool, arguments)
    if failures:
        # BUG 2: schema violations returned as -32602 protocol error — the
        # model never sees which argument was wrong.
        return self._error(request_id, -32602, "; ".join(failures))
    try:
        result = await self.registry.call(name, arguments)
    except ToolExecutionError as exc:
        # BUG 3: upstream/business failures mapped to -32603 internal error.
        return self._error(request_id, -32603, str(exc))
    return json.dumps({"jsonrpc": "2.0", "id": request_id, "result": result})
```

**Requirements.**

1. `test_channel_routing.py` — three tests, one per bug, each asserting the *wrong* behavior first (documents the symptom), then the corrected behavior after your fix:
   - unknown tool ⇒ JSON-RPC error `-32602` "Unknown tool: …" (protocol channel: the model is unlikely to fix it by adjusting arguments);
   - schema violation ⇒ `isError: true` result whose text names the argument and constraint;
   - upstream/business failure ⇒ `isError: true` result with actionable text (the model can self-correct).
2. Add a "model visibility" assertion helper: `visible_to_model(reply) -> bool` — true iff the failure text appears inside a `result` (either `content` text or the error `message` of a JSON-RPC error that your host policy forwards to the model). Use it to show bugs 2 and 3 hid text from the model.

**Acceptance criteria.**

- All six assertions pass (three symptom, three fix).
- A table in the module docstring: failure class → channel → why (citing the lesson's §4.5 decision table).
- The upstream-failure test's message contains a recovery instruction ("retry after promote_replica") and the helper proves the model sees it.

**Hints.**

- The lesson's §8 decision tree is the classification rubric — port it to the docstring table.
- For bug 1's test, assert on `reply["error"]["code"] == -32602` *and* the absence of `result` — the wrong-channel symptom is precisely "result where error should be".

---

## Exercise 5 (advanced) — MRTR on `tools/call` with integrity-protected state

**Statement.** Add a Multi Round-Trip flow to `drain_node`: the server demands confirmation via an `elicitation/create` input request, carries conversation state in `requestState` (HMAC-protected), and accepts the retry.

**Requirements.**

1. Server: `drain_node` first responds with `InputRequiredResult`:
   - `resultType: "input_required"`;
   - `inputRequests: {"confirm": {"method": "elicitation/create", "params": {"mode": "form", "message": "Drain node <node>? (yes/no)", "requestedSchema": {...}}}}`;
   - `requestState`: base64 of `node=<node>` + HMAC-SHA256 over the payload with a server secret (stdlib `hmac`/`hashlib`; key from env var `MCP_STATE_SECRET`).
2. Retry handling: verify the HMAC **before** trusting `requestState` (the MRTR page: treat it as attacker-controlled; **MUST** protect integrity when it influences logic, **MUST** reject failures); parse `node` from the verified state; require `inputResponses["confirm"]["action"] == "accept"`.
3. Client: use your Exercise 02-03 E5 driver (or the lesson's) — new JSON-RPC id, verbatim `requestState` echo.
4. Tamper test: a retry with a modified `requestState` (flip one base64 char) is rejected with an error naming the integrity failure.

**Acceptance criteria.**

- Happy path: confirm-accept → final `CallToolResult` with `structuredContent`.
- Decline path: `action: "decline"` → the server returns an `isError` result ("drain cancelled by user"), not a protocol error.
- Tampered `requestState` → JSON-RPC error (server's choice of code — document why you picked it and that it is outside the spec-reserved range per the allocation policy).
- The retry's id differs from the initial request's id (assert).
- The server never stores per-request state between the two calls (assert: no dict mutation across the exchange — state exists only in `requestState`).

**Hints.**

- HMAC payload should include the *method name* and the salient params (`node`) — the MRTR page's replay guidance: an identifier for the originating request inside the integrity-protected payload.
- `hmac.new(secret, payload, hashlib.sha256).hexdigest()` + `base64` is enough; an expiry timestamp inside the payload earns stretch credit.
- If the client's declared `clientCapabilities` lacks `elicitation`, the server **MUST NOT** include the `elicitation/create` request — add that gate and a test.

---

## Exercise 6 (stretch) — Handle-based state without protocol state

**Statement.** Implement the spec's "Stateful Tools" guidance as a real workflow: `start_migration` returns a handle; `migration_status` and `abort_migration` take it; handles expire; expiry is an `isError` result.

**Requirements.**

1. `start_migration(dsn) -> {"migration_id": "mig_<uuid4>", "structured": {...}}` — high-entropy handle (UUIDv4).
2. `migration_status(migration_id)` / `abort_migration(migration_id)`.
3. Store: `dict[handle, Migration]` with `created_at`; TTL 60 s (test-injectable clock); `abort` requires the handle to be live.
4. Expired/unknown handle ⇒ `isError: true` result with a recovery instruction ("migration expired; call start_migration again") — never a protocol error.

**Acceptance criteria.**

- A pytest walks: start → status (ok) → advance clock past TTL → status (isError, recovery text) → abort (isError).
- The handle appears in `structuredContent` of `start_migration` *and* as a plain argument of the follow-ups — from the wire's perspective it is an ordinary string (the spec's point).
- No per-connection state: two interleaved clients' handles live in the same store, keyed only by handle.

**Hints.**

- The store is server-side application state, *not* protocol session state — the distinction is the exercise. Nothing in the store keys on connection identity.
- `uuid.uuid4()` for entropy; log handle creation with retention policy — the spec's design guidance suggests stating the policy in the creation tool's `description` (do it).

---

**When you are done:** every failure your tools can produce lands in the channel the model can act on, your inventory stays fresh without polling, and your stateful workflows survive restarts. Chapter 02-06 applies the same discipline to the read path.
