# Exercise 02-03 — MCP Messages: JSON-RPC 2.0 as Constrained by MCP

- **Lesson:** [seasons/season-02/lessons/02-03-mcp-messages.md](../lessons/02-03-mcp-messages.md)
- **Estimated time:** 3–5 hours
- **Environment:** Python 3.12, `pydantic` v2, `pytest`. No MCP SDKs.
- **Setup:** work in `exercises/work/02-03/`; copy the lesson's `mcp_messages.py` and `mcp_codec.py` into it. Every exercise builds on those modules.

---

## Exercise 1 (basic) — Port your Season 01 test suite

**Statement.** You have a working JSON-RPC dispatcher test suite from Season 01 (`seasons/season-01/lessons/01-03-json-rpc-2-0.md`). Port it onto the MCP message layer and classify every test: unchanged, adapted, or deleted — with reasons grounded in the `2026-07-28` rules.

**Requirements.**

1. For each Season 01 test, record a table row: `test name | verdict (keep/adapt/delete) | rule that decides it`.
2. Expected verdicts, at minimum:
   - parse-error (`-32700`) tests → **keep** (unchanged rule);
   - null-ID request tests → **adapt**: from "legal JSON-RPC" to "MCP rejects: ID MUST NOT be null";
   - batch tests → **delete/adapt**: batching removed in `2025-06-18`;
   - notification-with-id tests → **adapt**: notifications **MUST NOT** include an ID;
   - error-`data` round-trip tests → **keep**;
   - positional-params tests → **adapt**: MCP uses named params only.
3. Write the adapted tests against `mcp_codec.parse_message` and make them pass.

**Acceptance criteria.**

- The table has ≥ 8 rows and every `adapt`/`delete` row names a spec rule with its revision.
- All ported tests pass; the deleted tests are listed, not silently dropped.

**Hints.**

- The lesson's §4.1–§4.4 are the rule index — cite section numbers in your table.
- If a Season 01 test asserted that `id: null` *round-trips*, the MCP port asserts the opposite: `WireError` with the null-ID rule in the message.

---

## Exercise 2 (intermediate) — Wire fuzzing

**Statement.** Build a property-style fuzzer for the codec: mutated JSON must never escape `parse_message` with anything other than `WireError` (or a valid message). This is the parse-before-dispatch firewall from the lesson's §12, verified empirically.

**Requirements.**

1. `mutate(raw: str, rng: random.Random) -> str` applies one random mutation: byte flip, truncation, key deletion, type swap (`"id"` → `[]`), nesting (wrap in an array), duplication.
2. `test_fuzz_never_leaks()` runs ≥ 500 seeded mutations over three seed messages (a valid request, a valid result, a valid notification) and asserts: either `WireError` is raised, or the returned model validates via `model_dump(by_alias=True)` round-trip.
3. Any `ValidationError`, `KeyError`, `TypeError`, or `RecursionError` that escapes is a bug in the codec — fix the codec, not the test.

**Starter code.**

```python
# fuzz_codec.py
import json
import random
import string

SEEDS = [
    json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/list",
                "params": {"_meta": {
                    "io.modelcontextprotocol/protocolVersion": "2026-07-28",
                    "io.modelcontextprotocol/clientCapabilities": {}}}}),
    json.dumps({"jsonrpc": "2.0", "id": 2, "result": {"resultType": "complete"}}),
    json.dumps({"jsonrpc": "2.0", "method": "notifications/cancelled",
                "params": {"requestId": 2}}),
]


def mutate(raw: str, rng: random.Random) -> str:
    # TODO: implement the six mutation families; return the mutated string.
    ...
```

**Acceptance criteria.**

- 500 iterations × 3 seeds pass deterministically (seed the `Random` with a fixed value for reproducibility).
- The suite runs in < 5 s on an 8 GB laptop.
- A `--seed N` CLI replays a single failing mutation as a standalone string for debugging.

**Hints.**

- Guard recursion depth: pydantic handles deep nesting, but a 10k-deep JSON array can still hurt; cap mutation-inserted depth.
- If you find a real codec bug, add it as a *regression test* with the exact mutated string inlined — that is the fuzzing dividend.

---

## Exercise 3 (design) — Your organization's error-code allocation

**Statement.** Design (and implement a validator for) your organization's application error-code policy on top of the MCP allocation rules. The deliverable is a policy document plus `check_code()` that CI runs against every error constant in your codebase.

**Requirements.**

1. Policy must encode, with citations:
   - `-32700..-32603` — JSON-RPC standard, allowed;
   - `-32000..-32019` — legacy sub-range: new codes **MUST NOT** be allocated; implementations **SHOULD NOT** use;
   - `-32020..-32099` — spec-reserved: **MUST NOT** emit undefined codes; `-32020`/`-32021`/`-32022` only with their specified meanings;
   - `-32002` and `-32042` — reserved from earlier versions, **MUST NOT** be emitted;
   - application codes — **SHOULD** live outside `-32768..-32000` (e.g. positive integers or ≥ `1000`).
2. `check_code(code: int, context: Literal["app", "spec"]) -> list[str]` returns policy violations as strings.
3. A registry file (`error_registry.json`) maps your app codes to names; the validator cross-checks that every code in the registry passes and that no registry code collides with a spec-defined code.

**Acceptance criteria.**

- `check_code(-32002, "app")` returns the "reserved from earlier versions" violation.
- `check_code(4001, "app")` returns `[]`.
- `check_code(-32045, "app")` returns the spec-reserved violation.
- The policy doc is ≤ 1 page and cites the spec's error-code section with revision `2026-07-28`.

**Hints.**

- The lesson's §9.1 `is_valid_outgoing_code` is 80% of the answer; the design work is the registry and CI wiring.
- Decide explicitly what "local errors" (timeouts, cancellation inside your SDK) look like on the wire — the spec says they should be un-mistakable for peer errors; document your choice (e.g. exceptions that never serialize).

---

## Exercise 4 (debugging) — Five violations in a captured session

**Statement.** A captured client↔server session transcript contains exactly five protocol violations. Your codec must find them; your job is also to explain each one's blast radius (what breaks downstream).

**Transcript (`fixtures/session.jsonl`).**

```jsonl
{"jsonrpc":"2.0","id":1,"method":"tools/list","params":{"_meta":{"io.modelcontextprotocol/protocolVersion":"2026-07-28","io.modelcontextprotocol/clientCapabilities":{}}}}
{"jsonrpc":"2.0","id":1,"result":{"resultType":"complete","tools":[]}}
{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"drain_node","arguments":{"node":"web-1"},"_meta":{"io.modelcontextprotocol/protocolVersion":"2026-07-28","io.modelcontextprotocol/clientCapabilities":{}}}}
{"jsonrpc":"2.0","id":2,"result":{"content":[{"type":"text","text":"ok"}]}}
{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"drain_node","arguments":{"node":"web-1"},"inputResponses":{"confirm":{"action":"accept"}},"requestState":"abc","_meta":{"io.modelcontextprotocol/protocolVersion":"2026-07-28","io.modelcontextprotocol/clientCapabilities":{}}}}
{"jsonrpc":"2.0","id":3,"method":"resources/read","params":{"uri":"logs://api","_meta":{"io.modelcontextprotocol/protocolVersion":"2026-07-28","io.modelcontextprotocol/clientCapabilities":{}}}}
{"jsonrpc":"2.0","id":3,"error":{"code":-32002,"message":"Resource not found"}}
{"jsonrpc":"2.0","id":4,"method":"tools/call","params":["drain_node",{"node":"web-1"}],"_meta":{"io.modelcontextprotocol/protocolVersion":"2026-07-28","io.modelcontextprotocol/clientCapabilities":{}}}
{"jsonrpc":"2.0","method":"notifications/progress","id":9,"params":{"progressToken":"t1","progress":50}}
```

**The five planted violations.**

1. Line 4: a result with **no `resultType`** — from a pre-`2026-07-28` server; the client must treat it as `"complete"` (backward-compat rule). Not a *violation* by the client — but your scanner must *flag it for review* (vintage mismatch), so implement it as a warning, not an error.
2. Line 5: the MRTR retry **reuses id `2`** — the spec: the JSON-RPC id **MUST** be different between initial request and retry. Violation.
3. Line 7: the server emits **`-32002`** — reserved from earlier versions; `2026-07-28` servers **MUST NOT** emit it (not-found is `-32602` since SEP-2164). Violation.
4. Line 8: **positional params** — MCP uses named params only. Violation.
5. Line 9: a **notification with an `id`** — notifications **MUST NOT** include an ID. Violation.

**Requirements.**

1. `scan_session(lines: list[str]) -> list[Finding]` where `Finding` has `line_no`, `severity` (`"violation" | "warning"`), `rule`, `explanation`.
2. Exactly five findings: four violations + one warning (the missing `resultType`).
3. A `blast_radius` field on each finding: one sentence on what breaks downstream (e.g. "ID reuse corrupts pending-response maps that key by id").

**Acceptance criteria.**

- `pytest` asserts the exact finding set (line numbers + rules).
- The `-32002` finding's explanation names the renumbering SEP (SEP-2164) and the modern code (`-32602`).
- The scanner streams the file line-by-line (no `readlines()` of unbounded captures).

**Hints.**

- Reuse `parse_message` per line; but the *cross-line* rules (ID reuse) need a small state machine — pending IDs, seen IDs.
- Line 4's warning exists because the client must accept it — the scanner distinguishes "peer is old" from "peer is wrong". That distinction is the debugging lesson.

---

## Exercise 5 (advanced) — MRTR-aware client retry driver

**Statement.** Implement the client half of Multi Round-Trip Requests: consume an `InputRequiredResult`, gather responses, and retry the original request correctly — new ID, verbatim `requestState`, `inputResponses` keyed to `inputRequests`.

**Requirements.**

1. `async def call_with_retries(client, method, params, on_input_required, max_rounds=3) -> dict`:
   - sends the request; on `resultType == "input_required"`, extracts `inputRequests` (map of id → `{method, params}`) and `requestState`;
   - invokes `await on_input_required(input_requests)` — your test harness supplies canned answers;
   - retries the **original method and params** plus `inputResponses` and `requestState`, with a **new request ID**;
   - stops on `resultType == "complete"` or `error`, or after `max_rounds` (raise `MRTRExhausted`).
2. Enforce the client rules from the spec: echo `requestState` **exactly** (never inspect/modify); **MUST NOT** include `requestState` if the result had none; `inputResponses` keys must match the `inputRequests` keys.
3. Handle the "no `inputRequests`" case: the client **MAY** retry immediately (the spec allows an `InputRequiredResult` with only `requestState`).

**Starter code.**

```python
# mrtr_client.py
from __future__ import annotations

from typing import Any, Awaitable, Callable

InputGatherer = Callable[[dict[str, Any]], Awaitable[dict[str, Any]]]


class MRTRExhausted(RuntimeError):
    pass


async def call_with_retries(
    client: Any,                       # has .request(method, params) -> dict
    method: str,
    params: dict[str, Any],
    on_input_required: InputGatherer,
    max_rounds: int = 3,
) -> dict[str, Any]:
    ...
```

**Acceptance criteria.**

- A fake server that demands elicitation once, then completes: driver returns the final result; the retry request contains `inputResponses` with the server's key and the exact `requestState` string.
- A pytest proves the retry's JSON-RPC id differs from the initial request's id.
- A fake server that never completes raises `MRTRExhausted` after `max_rounds`.
- A fake server that returns `input_required` with **no** `requestState` yields a retry with **no** `requestState` field (assert its absence).
- A fake server whose `inputRequests` include a method the client's declared capabilities do not support is rejected by the driver (`CapabilityMismatch`) — servers **MUST NOT** send requests the client has not declared support for; a defensive client checks anyway.

**Hints.**

- The retry is a *new* request: rebuild params from the original (keep a pristine copy — don't mutate your own input), merge `inputResponses`/`requestState` on top.
- Key discipline: `inputRequests` keys are server-assigned strings; your gatherer returns a map with the same keys — validate with `set(...) == set(...)` before sending.

---

**When you are done:** your codec rejects everything the spec rejects, accepts everything the spec accepts (including old servers), and the MRTR driver can hold a conversation. Chapters 02-04..02-06 will lean on exactly these pieces.
