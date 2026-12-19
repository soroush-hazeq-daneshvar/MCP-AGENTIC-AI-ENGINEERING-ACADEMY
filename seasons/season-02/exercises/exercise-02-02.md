# Exercise 02-02 — Core Architecture: Hosts, Clients, Servers

- **Lesson:** [seasons/season-02/lessons/02-02-core-architecture-hosts-clients-servers.md](../lessons/02-02-core-architecture-hosts-clients-servers.md)
- **Estimated time:** 3–4 hours
- **Environment:** Python 3.12, `pydantic` v2, `pytest`, `asyncio`. No MCP SDKs.
- **Setup:** work in `exercises/work/02-02/`; import the lesson's modules (`roles.py`, `request_meta.py`, `capability_gate.py`, `consent_gate.py`) by copying them into your work directory.

---

## Exercise 1 (basic) — Enforce the 1:1 rule forever

**Statement.** The lesson's `Host`/`ClientBinding` model creates one client per server, but nothing stops a caller from binding the *same* client binding to a second server after the fact, or from constructing two bindings that share a client identity. Tighten the model so the 1:1 rule is enforced by construction and by validation.

**Requirements.**

1. `ClientBinding` is already frozen; add a `Host.bindings_for_client(client_name: str)` lookup.
2. Add `Host.add_server` validation: if `client_name` already has a binding to a *different* server, raise `ValueError` explaining the 1:1 rule ("a client communicates with exactly one server" — spec: *Architecture*, § Clients, `2026-07-28`).
3. Allow the *same* server to be re-bound (idempotent re-add) — a reconnect is not a topology change.

**Acceptance criteria.**

- `pytest` proves: binding `ops-host → files` then `ops-host → postgres` raises; binding `ops-host → files` twice succeeds and yields one binding.
- The error message cites the rule, not just "duplicate".

**Hints.**

- `frozen=True` models are hashable by default — a `dict[str, ServerConfig]` keyed by client name is the natural index.
- Keep `Host` mutable (bindings list) but make each binding immutable — the seam is where the invariants live.

---

## Exercise 2 (intermediate) — Host-side tool aggregator

**Statement.** Implement the host's context-aggregation duty: merge `tools/list` results from N clients into one model-facing tool list, with per-server prefixing for disambiguation. This is the piece that makes one host drive many servers.

**Requirements.**

1. `aggregate_tools(listings: dict[str, list[dict]]) -> list[dict]` where the dict maps *server identifier* (your own stable id, **not** `serverInfo.name` — the spec warns it is not unique and **SHOULD NOT** be used for disambiguation) to that server's tool list.
2. Prefix each tool name as `"{server_id}__{tool_name}"` and rewrite `inputSchema` untouched.
3. Deduplicate: if two servers expose the *same* prefixed name (impossible unless a server's own names collide internally), raise — the spec says tool names **SHOULD** be unique within a server.
4. Preserve deterministic overall ordering: iterate servers in sorted-key order; within a server keep the server's order (servers **SHOULD** return deterministic order themselves).

**Starter code.**

```python
# aggregator.py
from typing import Any


def aggregate_tools(listings: dict[str, list[dict[str, Any]]]) -> list[dict[str, Any]]:
    merged: list[dict[str, Any]] = []
    seen: set[str] = set()
    for server_id in sorted(listings):
        for tool in listings[server_id]:
            prefixed = f"{server_id}__{tool['name']}"
            if prefixed in seen:
                raise ValueError(f"tool name collision after prefixing: {prefixed}")
            seen.add(prefixed)
            merged.append({**tool, "name": prefixed, "_server": server_id})
    return merged
```

**Acceptance criteria.**

- Two servers each exposing `search` produce `files__search` and `db__search` — no collision, both present.
- A pytest injects two servers with colliding internal names *after* prefixing (same `server_id` twice in a list you build by mistake) and asserts the raise.
- Output order is stable across repeated calls with the same input (pytest: shuffle dict insertion order, same output).
- A docstring note explains why `serverInfo.name` was not used as the key.

**Hints.**

- `sorted(listings)` gives you server order stability even when callers construct dicts in different orders.
- Keep `_server` as a private field for your host's routing table; strip it before anything enters model context.

---

## Exercise 3 (intermediate, design) — The consent policy matrix

**Statement.** Turn the lesson's `ConsentGate` into a documented policy matrix suitable for an incident-response host. The design deliverable is a decision table plus its implementation, covering annotation hints × user confirmation × audit logging.

**Requirements.**

1. Produce a matrix (markdown table in your module's docstring) with rows for the tool-annotation combinations and columns: `auto-allow?`, `confirm with user?`, `always deny?`, `audit level`.
   - `readOnlyHint: true` → candidate for auto-allow (policy-gated).
   - `readOnlyHint: false, destructiveHint: true` → confirm, audit `high`.
   - `readOnlyHint: false, destructiveHint: false, idempotentHint: true` → confirm, audit `medium`.
   - unknown/absent annotations from an **untrusted** server → confirm, audit `high` — because annotations are hints and untrusted.
2. Implement `PolicyMatrix.decide(tool_meta) -> PolicyDecision` with fields `action`, `audit_level`, `rationale`.
3. Add `trusted_server: bool` to the decision inputs — the same annotations from a trusted registry can auto-allow read-only; from an untrusted server they cannot (spec: clients **MUST** consider tool annotations untrusted unless from trusted servers).

**Acceptance criteria.**

- The matrix in the docstring has ≥ 5 rows and every row is covered by at least one pytest case.
- An untrusted server claiming `readOnlyHint: true` on a tool whose description says "deletes records" still requires confirmation — the policy treats the *hint* as advisory, and your test documents that the description was consulted only for the audit note, not for policy.
- `PolicyDecision.rationale` strings name which rule fired (e.g. `"untrusted+readonly → confirm"`).

**Hints.**

- Model the matrix as data (a list of `PolicyRule` records with a `matches()` predicate), not as an `if`-tree — the design exercise is making policy reviewable.
- The lesson's §12 (Security Implications) and the spec's Tool Safety principle are your citations for why untrusted hints cannot auto-allow.

---

## Exercise 4 (debugging) — The vanishing `_meta` and the stale capability cache

**Statement.** A starter "client core" below has two planted bugs that produce exactly the symptoms a production integration showed: intermittent `-32602` rejections ("required _meta fields missing") on `tools/call` only, and a server that "randomly" returns `-32021` for a capability the client definitely declares. Find and fix both.

**Starter code.**

```python
# buggy_client.py
from __future__ import annotations

import json
from typing import Any

PV = "io.modelcontextprotocol/protocolVersion"
CI = "io.modelcontextprotocol/clientInfo"
CC = "io.modelcontextprotocol/clientCapabilities"

PREFERRED_METHODS_META = {
    "tools/list": [PV, CC],          # BUG SEED 1: incomplete per-method table
    "tools/call": [PV, CC],
}


class BuggyClient:
    def __init__(self) -> None:
        self._cached_capabilities: dict[str, Any] | None = None   # BUG SEED 2
        self._id = 0

    def build(self, method: str, params: dict[str, Any] | None = None) -> str:
        self._id += 1
        merged: dict[str, Any] = dict(params or {})
        required = PREFERRED_METHODS_META.get(method, [])
        meta: dict[str, Any] = {}
        if self._cached_capabilities is not None:
            # BUG SEED 2: capabilities cached from an earlier request are
            # reused, but the cache is only populated in discover().
            meta[CC] = self._cached_capabilities
        for key in required:
            if key == PV:
                meta[PV] = "2026-07-28"
        if self._id % 3 == 0:  # BUG SEED 1's symptom amplifier
            meta.pop(CI, None)
        merged["_meta"] = meta
        return json.dumps({"jsonrpc": "2.0", "id": self._id, "method": method,
                           "params": merged})

    def discover(self, capabilities: dict[str, Any]) -> None:
        self._cached_capabilities = capabilities
```

**Observed symptoms (reproduce first, then fix).**

- `BuggyClient().build("server/discover")` produces a request whose `_meta` has *no* `clientCapabilities` — `server/discover` is not in the table, so the required field never lands. The spec: every request needs it, and the server MUST reject with `-32602`.
- After `discover({"elicitation": {}})`, building a `tools/list` that *itself* never declares elicitation still "works" against a server that cached… except a conforming server validates per-request and returns `-32021` — because `meta[CC]` is only set when the cache exists, and the cache is `None` until `discover` runs. Clients that call `tools/list` before `discover` send no `clientCapabilities` at all.

**Requirements.**

1. Write a `test_buggy.py` that first *reproduces* both symptoms with plain assertions on the built JSON (no server needed).
2. Fix the client: `_meta` assembly must not depend on a per-method table (the required fields are the same for every request) nor on prior calls (per-request, stateless). Keep `clientInfo` on every request (**SHOULD**).
3. Your fixed client's `build()` output for *any* method always contains `PV` and `CC`; a pytest loops over five method names to prove it.

**Acceptance criteria.**

- The reproducing tests fail on the starter and pass after your fix (keep both test files; name them `test_buggy_before.py` / `test_fixed.py`).
- The fix deletes `PREFERRED_METHODS_META` and the `_cached_capabilities` short-circuit entirely — statelessness is the design, not a patch.
- A comment cites the spec rule: servers **MUST NOT** rely on prior requests to establish context, so clients must re-declare capabilities every request.

**Hints.**

- Symptom 2 is subtle: the "stale cache" is not stale data but *missing* data on early requests. Statelessness failures look like both.
- Ask: which `_meta` fields are required on *every* request, per the lesson's §4.3 table? Build exactly those, always.

---

## Exercise 5 (advanced) — Simulate the compatibility matrix

**Statement.** Reproduce the spec's client/server era compatibility matrix (from `basic__versioning.mdx`, § Backward Compatibility) as an executable pytest matrix using the lesson's `CapabilityGate`-style components — proving each cell's documented outcome in code.

**Requirements.**

1. Implement three server fakes: `ModernServer` (per-request `_meta` only), `LegacyServer` (rejects non-`initialize` requests with `-32601`), `DualEraServer` (accepts both).
2. Implement two client fakes: `ModernClient` (sends per-request `_meta`; probes with `server/discover`; retries `-32022`), `DualEraClient` (probes; falls back to `initialize` on non-modern errors/timeouts).
3. A parametrized pytest over all 6 combinations asserts the matrix outcomes:
   - modern↔modern: works; - legacy server + modern client: deterministic failure (probe yields non-modern error);
   - dual-era client + legacy server: works via `initialize`;
   - dual-era + modern: works, stays modern;
   - legacy-client rows may be skipped with `pytest.skip` — out of scope per the matrix.

**Acceptance criteria.**

- The parametrized test has one case per matrix cell you implement, each named (`test_matrix[modern-modern]`, …).
- The modern→legacy failure asserts the client surfaced an *actionable error* (not a hang, not a silent fallback).
- The dual-era client's era decision is asserted (`era == "legacy"` / `era == "modern"`) — not just "it worked".

**Hints.**

- Reuse Exercise 02-01 E5's `decide_era` if you built it — the probe outcome values are exactly what that function consumes.
- For "timeout" outcomes in-process, inject a fake channel whose `recv()` raises `asyncio.TimeoutError` — you do not need real sleeps.

---

**When you are done:** the host should be unable to violate the 1:1 rule, the aggregator should survive adversarial listings, and the consent matrix should be reviewable by a security engineer who never reads Python. That is the architectural layer earning its keep.
