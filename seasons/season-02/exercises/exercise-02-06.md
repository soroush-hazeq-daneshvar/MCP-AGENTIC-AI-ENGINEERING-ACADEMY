# Exercise 02-06 — Resources and Resource Templates

- **Lesson:** [seasons/season-02/lessons/02-06-resources-and-resource-templates.md](../lessons/02-06-resources-and-resource-templates.md)
- **Estimated time:** 4–6 hours
- **Environment:** Python 3.12, `pydantic` v2, `pytest`, `asyncio`. No MCP SDKs.
- **Setup:** work in `exercises/work/02-06/`; copy the lesson's `resource_store.py`, `resource_server.py`, and `resource_client.py` into it.

---

## Exercise 1 (basic) — Serve a real directory

**Statement.** Replace the lesson's synthetic store with a live filesystem source: serve a directory of your own log/text files as resources, with honest metadata.

**Requirements.**

1. `build_fs_store(root: Path) -> ResourceStore` scans `root` (non-recursive) for `*.log` and `*.txt` files and registers one resource per file:
   - `uri: f"file://{resolved_path}"` (use `Path.resolve()`; **MUST** sanitize against traversal — see E4);
   - `name`: the file name;
   - `mimeType`: `text/plain`;
   - `size`: actual byte size (`stat().st_size`);
   - `annotations.lastModified`: ISO 8601 from `stat().st_mtime`.
2. One binary resource: if a `*.gz` file exists, serve it as `BlobResourceContents` with `application/gzip` and base64.
3. Reads are served from disk at read time (no stale cache in the server).

**Acceptance criteria.**

- A tmpdir-based pytest creates three files (two text, one gz) and asserts `resources/list` returns all three with correct `size` and `mimeType`.
- A read of a text file returns contents equal to the file's bytes decoded.
- A read of the gz file returns a `blob` that base64-decodes to the original bytes.
- Mutating a file on disk and re-reading returns the new contents (no server-side caching).

**Hints.**

- `datetime.fromtimestamp(st.st_mtime, tz=timezone.utc).isoformat()` gives you spec-shaped `lastModified`.
- Resolve *then* check `is_relative_to(root)` — this is the traversal guard E4 formalizes.

---

## Exercise 2 (intermediate) — Template + completion provider

**Statement.** Add a `metrics://{host}/{metric}/{window}` template with server-side validation, plus a `completion/complete` provider for its arguments.

**Requirements.**

1. Template entry: `uri_template: "metrics://{host}/{metric}/{window}"`, `variables: ("host", "metric", "window")`, `description` documenting valid values (hosts from a fixed fleet list; metrics from a fixed set; windows `1h|24h|7d`).
2. Template resolution: reading a URI that matches the template shape serves synthesized contents only if all variables are in-range; out-of-range values ⇒ `-32602` with the offending variable in `data`.
3. `completion/complete`: given `ref: {"type": "ref/resource", "uri": "metrics://{host}/{metric}/{window}", "name": ...}` — use the ref shape from the completion page — and `argument: {"name": "host", "value": "pr"}`, return `{"completion": {"values": ["prod-api-1", "prod-api-2"], "total": 2, "hasMore": false}}` filtered by prefix.
4. Declare the `completions` capability in `server/discover` (`{"completions": {}}`).

**Starter code.**

```python
# metrics_template.py
FLEET = ("prod-api-1", "prod-api-2", "prod-worker-1", "staging-api-1")
METRICS = ("cpu", "mem", "rps", "p99")
WINDOWS = ("1h", "24h", "7d")


def resolve_metrics_uri(uri: str) -> tuple[str, str, str] | None:
    """Return (host, metric, window) if uri matches the template shape,
    else None. Raises ValueError on shape-match-but-invalid values."""
    prefix = "metrics://"
    if not uri.startswith(prefix):
        return None
    parts = uri[len(prefix):].split("/")
    if len(parts) != 3:
        return None
    host, metric, window = parts
    if host not in FLEET:
        raise ValueError(f"unknown host {host!r}")
    if metric not in METRICS:
        raise ValueError(f"unknown metric {metric!r}")
    if window not in WINDOWS:
        raise ValueError(f"unknown window {window!r}")
    return host, metric, window
```

**Acceptance criteria.**

- `resources/templates/list` includes the template with the correct `uriTemplate`.
- Reading `metrics://prod-api-1/cpu/1h` returns text contents; reading `metrics://nope/cpu/1h` returns `-32602` whose `data` names the host variable.
- `completion/complete` for `host` with value `"pr"` returns only prod hosts; for `metric` with `"9"` returns `["p99"]`.
- An unknown template-ref URI in `completion/complete` returns an empty `values` list (graceful), not an error.

**Hints.**

- The completion page's ref types are `ref/prompt` and `ref/resource`; the resource ref identifies the *template* URI (with `{...}` placeholders), not a concrete resource.
- Distinguish "doesn't match the template at all" (fall through to not-found) from "matches but invalid" (reject with `data`) — that is the difference between a generic `-32602` and an actionable one.

---

## Exercise 3 (design) — URI scheme design doc

**Statement.** Write the URI design document for an internal infrastructure MCP server ("Acme Infra Context Server") serving: service logs, runbooks, deployment manifests, database schemas, and live metric snapshots.

**Requirements.** The document (`uri-design.md`, ≤ 1.5 pages) must specify, for each data class:

1. **Scheme** and rationale: which use `file://`, which custom schemes, and — critically — whether *any* should be `https://` (only if the client can fetch them directly without the server).
2. **Template variables** and their domains (e.g. `logs://{service}/{date}` with date as `YYYY-MM-DD`).
3. **Cache policy**: `ttlMs` + `cacheScope` per class, with reasoning (metrics snapshot: short TTL, `private`; runbooks: long TTL, `public` if identical for all users; logs: `private`).
4. **Freshness channel**: which classes get `resourceSubscriptions` watchers vs. TTL-only.
5. **Stability rules**: URIs survive server restarts and re-shards; identity-not-location (encode `logs://api`, never `logs://host-9200`).

**Acceptance criteria.**

- Five data classes, each with scheme, template, cache policy, freshness channel, and one stability rule.
- No scheme choice contradicts the spec's guidance: `https://` only for client-fetchable content; custom schemes **MUST** be RFC 3986-compliant.
- The cache section names the privacy rule: `private` results **MUST NOT** be cached across authorization contexts.
- A short "anti-patterns" list (≥ 3): URIs with query strings doing template duty, location-encoded URIs, unbounded template variables.

**Hints.**

- Model each row on the lesson's §4.8 design heuristics — then push further: what breaks a host's cache if two variables swap positions (`logs/{date}/{service}` vs `logs/{service}/{date}`)?
- RFC 3986 compliance for custom schemes: scheme = `ALPHA *( ALPHA / DIGIT / "+" / "-" / "." )` — check your scheme names against it explicitly.

---

## Exercise 4 (debugging) — The data leak and the empty read

**Statement.** A modified resource server below has two planted bugs with production-grade symptoms: a client cache that leaks contents across users, and a not-found path that returns `contents: []`. Find both, prove the blast radius, and fix.

**Buggy code (excerpt).**

```python
# buggy_resource_client.py — BUG 1: cache keyed only by URI
class BuggyResourceClient:
    def __init__(self, transport) -> None:
        self._transport = transport
        self._cache: dict[str, dict] = {}          # uri -> reply  (no auth context!)

    def read(self, uri: str, auth_token: str) -> dict | None:
        cached = self._cache.get(uri)              # BUG: user A's result may be
        if cached:                                 # served to user B
            return cached
        reply = self._request("resources/read", {"uri": uri}, auth_token)
        if "result" in reply:
            self._cache[uri] = reply                # BUG: stored without scope
            return reply
        return None


# buggy_resource_server.py — BUG 2: not-found as empty contents
def _resources_read_buggy(self, request_id, params):
    uri = params.get("uri")
    contents = self.store.read(uri)
    if contents is None:
        return json.dumps({"jsonrpc": "2.0", "id": request_id, "result": {
            "resultType": "complete",
            "contents": [],                        # BUG: MUST be -32602
            "ttlMs": 60000, "cacheScope": "private",
        }})
    ...
```

**Requirements.**

1. `test_leak.py`: user A (token `"token-a"`) reads `config://prod/database` — the fake server returns scopes-filtered contents per token; user B (token `"token-b"`) reads the same URI; assert the buggy client serves A's cached contents to B (the leak), then assert your fixed client does not (either refetches or misses).
2. `test_empty_read.py`: reading a missing URI through the buggy server yields a *successful* result with `contents: []` — assert a naive caller sees "success"; then fix the server to return `-32602` with `data.uri` and assert the client surfaces the error.
3. Write the two blast-radius sentences (in the test docstrings): what the leak means operationally (cross-user data exposure through a shared host process) and what the empty read means (a silently missing resource the model treats as empty).

**Acceptance criteria.**

- The leak test fails on the buggy client and passes on the fixed one (fixed = cache keyed by `(auth_context, uri)`; `private` results never shared across contexts — cite the caching page).
- The empty-read test asserts the buggy server's result has `resultType: "complete"` with empty `contents`, then the fixed server's `-32002`-era behavior: `-32602` + `data.uri` and **no** result field.
- The fixed server's not-found path is exercised for both a static URI and a template-shaped URI.

**Hints.**

- For the fake server's scope filtering: `if auth_token == "token-a": contents = [...] else: -32602` — the point is that the *server* is correct and the *client cache* is the bug.
- The spec's rule for the empty array is about *ambiguity*: an empty `contents` could mean "exists, no content" — your fix must remove the ambiguity, not document it.

---

## Exercise 5 (advanced) — Full subscription loop over real stdio

**Statement.** Put the whole notify machinery on a real subprocess: watch a file with asyncio, acknowledge-first, emit `notifications/resources/updated` on change, honor `notifications/cancelled`, and prove the restart contract.

**Requirements.**

1. Server main (`resource_server_main.py`): newline-JSON stdio loop; supports `resources/list`, `resources/read`, `subscriptions/listen`; a background task polls a watched file's `mtime`/size every 100 ms (a `watchfiles`-free fallback) and emits `notifications/resources/updated` (with `subscriptionId`) on change.
2. **Acknowledgment ordering**: the ack is the first message the client receives after `subscriptions/listen` — assert it precedes any updated notification.
3. Client: `StdioChannel` (from Exercise 02-04 E2), `subscribe()`, `on_message()` demux by `subscriptionId`, cache invalidation on `updated`.
4. Cancellation: client sends `notifications/cancelled` with the listen request id; server stops watching; a subsequent file change produces **no** notification (assert via a quiet window).
5. Restart contract: kill the subprocess, relaunch, re-send `subscriptions/listen`, and assert the fresh ack arrives with the new subscription id (the old server's watcher state is gone by construction).

**Acceptance criteria.**

- An end-to-end pytest: write file → within 1 s the client's cache for that URI is invalidated (poll your client's state with a deadline, not a fixed sleep).
- The ack-before-update ordering is asserted from captured wire lines.
- Post-cancellation quiet window: no updated notifications for 500 ms of file churn.
- Post-restart: new subscription id differs from the old one and the ack arrives.

**Hints.**

- The 100 ms poll loop is `while True: stat; if changed: emit; await asyncio.sleep(0.1)` — cancel it in the watcher task's `finally`.
- Demux correctness on stdio is *the* reason `subscriptionId` exists: have two concurrent subscriptions (two URIs) and assert updates route to the right cache entries.
- For the quiet-window assertion, use `await asyncio.sleep(0.5)` *after* churn and assert an empty notification queue — flake-free because cancellation is deterministic here.

---

## Exercise 6 (stretch) — MRTR on `resources/read`

**Statement.** Implement the read-path MRTR interaction: a gated resource demands acknowledgment before its contents are served, via `InputRequiredResult`.

**Requirements.**

1. Resource `secrets://prod/db-password` is marked gated. First `resources/read` returns:
   - `resultType: "input_required"`;
   - `inputRequests: {"unlock": {"method": "elicitation/create", "params": {"mode": "form", "message": "Reveal prod DB password?", "requestedSchema": {"type": "object", "properties": {"confirm": {"type": "boolean"}}, "required": ["confirm"]}}}}`;
   - `requestState`: HMAC-protected blob binding the original URI (Exercise 02-05 E5's machinery).
2. Retry: verify state integrity, require `inputResponses["unlock"]["action"] == "accept"` and `content.confirm == true`; serve contents on accept, return an `isError`-style refusal… careful: `resources/read` errors are JSON-RPC errors — return `-32602`-family refusal with a clear message on decline (there is no `isError` on resource reads; that is tools-only).
3. A client driver (Exercise 02-03 E5) completes the exchange with a new request id.
4. Tampered `requestState` ⇒ error naming integrity failure.

**Acceptance criteria.**

- Happy path: gated read returns the secret after confirmation; retry id ≠ initial id.
- Decline path: JSON-RPC error (not an empty `contents`), message says "declined by user".
- Tamper path: distinct integrity-failure message.
- A pytest asserts the first response's `resultType` is exactly `"input_required"` and that the retry request contains both `inputResponses` and the verbatim `requestState`.

**Hints.**

- The MRTR page's table is your conformance sheet: `resources/read` **MAY** return `InputRequiredResult`; anything else about the flow is the same as `tools/call`.
- Remember the channel asymmetry: tools have `isError`, resources do not — refusal on a resource read is a JSON-RPC error with an actionable message.

---

**When you are done:** your server exposes pull and push correctly, your templates expand and complete, your cache respects authorization boundaries, and your gated reads ask before they tell. Season 02's raw-protocol track is complete — Season 03 will hand you the official SDKs and show how much of this machinery they hide.
