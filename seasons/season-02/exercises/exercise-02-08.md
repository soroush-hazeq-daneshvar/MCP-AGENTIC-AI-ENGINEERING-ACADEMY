# Season 02 — Exercise 02-08: Server Utilities on the Raw Protocol

**Lesson:** `seasons/season-02/lessons/02-08-server-utilities.md`
**Est. total time:** 3.5–5 hours
**Stack:** Python 3.12, pydantic v2, pytest — no MCP SDK (raw JSON-RPC only)

---

## Exercise 1: Per-request logging gate and filter (45 min)

Implement the `2026-07-28` logging model exactly (Logging spec, rev `2026-07-28` —
**deprecated feature, SEP-2577; you implement it for interop, and add the migration
sink beside it**).

**Starter code:**

```python
from __future__ import annotations

from typing import Any

LOG_LEVELS: dict[str, int] = {
    "debug": 0, "info": 1, "notice": 2, "warning": 3,
    "error": 4, "critical": 5, "alert": 6, "emergency": 7,
}


class JsonRpcError(Exception):
    def __init__(self, code: int, message: str, data: Any = None) -> None:
        self.code, self.message, self.data = code, message, data


def extract_log_level(meta: dict[str, Any]) -> int:
    """Raise -32602 on an unrecognized level; return len(LOG_LEVELS) when absent
    (meaning: MUST NOT emit anything)."""
    raise NotImplementedError("your job")


class RequestLogFilter:
    def __init__(self, level: int, sink: list[dict[str, Any]], budget: int = 10) -> None:
        self._level, self._sink, self._budget = level, sink, budget

    def emit(self, level: str, logger: str, data: Any) -> None:
        """Enqueue a notifications/message frame if it passes threshold AND budget."""
        raise NotImplementedError("your job")
```

**Requirements:**

- A request **without** `io.modelcontextprotocol/logLevel` in `_meta` produces zero
  notifications — the filter's threshold must block even `emergency`.
- `logLevel: "warning"` lets through `warning`…`emergency`, blocks `debug`/`info`/`notice`.
- Unrecognized level (e.g. `"verbose"`) → `-32602` with the bad value in `data`.
- The budget (token bucket) drops messages silently once exhausted — the spec's
  SHOULD on rate limiting; write a test that 15 `emit()` calls with budget 10 yield
  exactly 10 frames.
- Frames carry `jsonrpc`, `method: "notifications/message"`, and
  `params: {level, logger, data}`.

**Acceptance criteria:** pytest covering the no-field case, threshold boundaries
(`"notice"` blocked at warning; `"warning"` allowed), invalid level, and budget
exhaustion. Plus a `stderr_log()` function used by the same handler — the migration
path (stderr, not the wire) — with one test asserting it writes to stderr without
touching the sink.

---

## Exercise 2: `CacheableResult` decorator with policies (40 min)

Implement the decorator from the lesson (Caching spec, rev `2026-07-28`).

**Requirements:**

- Stamp `ttlMs` (MUST be `>= 0`) and `cacheScope` (`"public"`/`"private"`) on results
  with `resultType: "complete"` for the six cacheable operations
  (`server/discover`, `tools/list`, `prompts/list`, `resources/list`,
  `resources/templates/list`, `resources/read`).
- **Skip** stamping when the params carry `inputResponses` or `requestState`
  (MRTR retries — results MUST NOT be cached by clients).
- **Skip** when `resultType != "complete"` (input_required results are not cacheable).
- For paginated list requests, the same `cacheScope` MUST apply to every page: compute
  the policy once per request.

**Starter code:**

```python
def cacheable(policy: CachePolicy) -> ...:
    ...
# policies: list_policy -> (300_000, "public"); read_policy -> (30_000, "private")
```

**Acceptance criteria:**

- A `tools/list` handler wrapped with `list_policy` returns `ttlMs=300000`,
  `cacheScope="public"`.
- The same handler called with `params={"inputResponses": {...}}` returns a result
  with **no** `ttlMs`/`cacheScope` keys.
- A simulated page-2 call (with `cursor`) yields the identical `cacheScope` as page 1.
- A policy returning a negative TTL gets clamped to `0` (servers MUST provide
  `ttlMs >= 0`).

---

## Exercise 3: Dual-era server — legacy `ping` and `logging/setLevel` (45 min)

Build the era-splitting dispatcher (Versioning spec, rev `2026-07-28`; removals per
SEP-2575).

**Requirements:**

- Modern path (request carries valid `_meta` with
  `io.modelcontextprotocol/protocolVersion` + `clientCapabilities`): `ping` is an
  unknown method → `-32601`; `logging/setLevel` likewise.
- An `initialize` request flips the connection into legacy mode: thereafter `ping`
  returns an empty result, and `logging/setLevel` stores a connection-wide level and
  returns an empty result (legacy behavior per the negotiated legacy revision).
- After `initialize`, a modern-style request (with `_meta`) is served per modern
  semantics — era is a property of the server/client relationship, not per-request
  mixing (a dual-era server MAY serve both eras concurrently).

**Acceptance criteria (pytest, in order):**

1. `ping` before `initialize` → `-32601`.
2. `initialize` → legacy result with `protocolVersion` from your supported legacy set
   and a `capabilities` map that includes `logging: {}`.
3. `ping` after `initialize` → result `{}` (empty).
4. `logging/setLevel {"level": "debug"}` after `initialize` → result `{}`, and the
   stored level is observable via a `get_internal_state()` test helper.
5. A short comment in your code citing the changelog (rev `2026-07-28`, major
   change 5) for why `ping`/`logging/setLevel` are gone from the modern registry.

---

## Exercise 4 (Debugging): The shared-cache leak (40 min)

A gateway caches MCP responses. The bug report: *"Tenant B saw tenant A's resource
content."* The gateway code:

```python
class GatewayCache:
    def __init__(self) -> None:
        self._store: dict[tuple[str, str], dict] = {}  # (method, uri) -> result

    def serve(self, method: str, uri: str, token: str, fetch) -> dict:
        key = (method, uri)
        if key in self._store:
            cached, expires_at = self._store[key]
            if time.monotonic() < expires_at:
                return cached
        result = fetch()
        scope = result.get("cacheScope", "private")
        ttl = result.get("ttlMs", 0) / 1000
        self._store[key] = (result, time.monotonic() + ttl)
        return result
```

**Tasks:**

1. Write the failing test: server returns `cacheScope: "private"` for
   `resources/read` of `config://tenant-a`; tenant B (different token) must not
   receive tenant A's cached entry.
2. Fix the cache: the key must include the authorization context when (and only
   when) `cacheScope` is `"private"`; `"public"` entries remain shared.
3. Handle the second latent bug: results fetched via MRTR retry (params carrying
   `inputResponses`/`requestState`) **must never enter the cache** — add the guard.

**Acceptance criteria:** three tests (private isolation, public sharing, MRTR
bypass); each fix annotated with the spec sentence it implements (Caching, rev
`2026-07-28`: "Caches MUST NOT be shared across authorization contexts"; "Results
produced by retrying a request through the [MRTR] mechanism … MUST NOT be cached").

**Hint:** the cache key is (method, params-that-affect-the-result, auth-context-if-
private). The `token` parameter is already passed in — the code just never uses it.

---

## Exercise 5 (Design): TTL and scope policy for five operations (30 min)

Choose `ttlMs` and `cacheScope` for each operation of an infra MCP server, and
justify each in ≤3 sentences using the Caching spec (rev `2026-07-28`) — TTL is a
freshness hint (not a guarantee, not a polling interval), scope reflects content
visibility:

1. `tools/list` — 12 static tools; the fleet redeploys the server weekly.
2. `prompts/list` — 40 prompts; a per-authorization subset is visible to
   read-only tokens.
3. `resources/read` of `metrics://host/{host}/cpu` — live CPU, changes every 10 s.
4. `resources/read` of `config://service/{name}` — config files, changed by humans
   a few times a day, with `notifications/resources/updated` emitted on change and
   clients holding listen streams.
5. `server/discover` — versions/capabilities change only on server upgrades.

**Acceptance criteria:** a table (`ttlMs`, `scope`, one-line rationale each);
explicitly state for #4 why you can pick a longer TTL *because* notifications
invalidate (complementary mechanisms), and for #3 why `ttlMs: 0` (or a very small
value) with `cacheScope: "private"` is the honest choice.

---

## Exercise 6 (Advanced): Path completion with context narrowing (50 min)

Implement `completion/complete` for a resource template
(`file:///runbooks/{team}/{doc}`) with `context.arguments` narrowing
(Completion spec, rev `2026-07-28`).

**Requirements:**

- `ref: {"type": "ref/resource", "uri": "file:///runbooks/{team}/{doc}"}`.
- Completing `team` (argument name `"team"`) lists directories under an allowlisted
  root; completing `doc` requires `context.arguments.team` to be resolved and lists
  files in that team's directory.
- Path traversal guard: `../` sequences or absolute paths in `value` →
  `values: []` (never an error, never an escape beyond the root).
- Cap at 100 values with correct `total`/`hasMore`.
- Rate limit: >20 completion requests per minute from the same caller → `-32603`
  with a rate-limit message (implementation choice; the spec's MUST is "implement
  appropriate rate limiting").

**Acceptance criteria:** tests for (a) team completion from empty prefix, (b) doc
completion narrowed by resolved team, (c) doc completion **without** context →
`-32602` ("team must be resolved first"), (d) traversal attempt returns empty, (e)
rate limit trips. Map each field you emit to `CompleteResult` in schema.ts.
