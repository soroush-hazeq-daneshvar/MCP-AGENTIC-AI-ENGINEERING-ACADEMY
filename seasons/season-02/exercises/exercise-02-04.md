# Exercise 02-04 — Connection Lifecycle and Negotiation

- **Lesson:** [seasons/season-02/lessons/02-04-connection-lifecycle-and-negotiation.md](../lessons/02-04-connection-lifecycle-and-negotiation.md)
- **Estimated time:** 4–6 hours
- **Environment:** Python 3.12, `pydantic` v2, `pytest`, `asyncio`. No MCP SDKs — raw JSON-RPC only.
- **Setup:** work in `exercises/work/02-04/`; copy the lesson's `lifecycle_server.py` and `dual_mode_client.py` into it.

---

## Exercise 1 (basic) — Full modern round trip, asserted

**Statement.** Drive the in-process server through the complete modern flow — `server/discover` → `tools/list` → `tools/call` — with assertions on every normative detail, so the happy path is pinned before you break things.

**Requirements.**

1. Use `DualModeClient` + `LifecycleServer` from the lesson over an `InProcessChannel`.
2. Assert on the discover result: `supportedVersions` contains `"2026-07-28"`; `capabilities.tools` is present; `_meta['io.modelcontextprotocol/serverInfo']` has `name` and `version`; `ttlMs` ≥ 1; `cacheScope` in `{"public", "private"}`.
3. Assert on every subsequent result: `resultType == "complete"`.
4. Assert the client's era and negotiated version after the probe.

**Acceptance criteria.**

- One pytest per stage (discover / list / call), plus one that runs the full sequence and asserts the request IDs strictly increase.
- No assertion sleeps or retries — the happy path is deterministic.

**Hints.**

- The lesson's `test_lifecycle.py` already shows the channel wiring; this exercise is about *assertion depth*, not plumbing.
- `Implementation.model_dump()` gives you the serverInfo dict to check field-by-field.

---

## Exercise 2 (intermediate) — Real stdio subprocess transport

**Statement.** Replace the in-process channel with a real subprocess: wrap `LifecycleServer` in a `__main__` block reading newline-delimited JSON from stdin and writing responses to stdout, and point the client at it with `asyncio.create_subprocess_exec`.

**Requirements.**

1. `python server_main.py` reads lines from stdin until EOF; for each line, writes exactly one response line (notifications produce nothing); on EOF, exits `0` promptly (the stdio page: servers **SHOULD** exit promptly when stdin closes).
2. A `StdioChannel` class: `send(raw)` writes a line and flushes; `recv()` awaits one line with a timeout.
3. The probe (`detect_era`) must work over this transport: spawn, probe, run one `tools/list`, close stdin, `await process.wait()` — all within `asyncio.timeout(5)`.

**Starter code.**

```python
# stdio_channel.py
from __future__ import annotations

import asyncio
import sys


class StdioChannel:
    def __init__(self, process: asyncio.subprocess.Process) -> None:
        self._process = process

    async def send(self, raw: str) -> None:
        assert self._process.stdin is not None
        self._process.stdin.write(raw.encode() + b"\n")
        await self._process.stdin.drain()

    async def recv(self) -> str:
        assert self._process.stdout is not None
        line = await self._process.stdout.readline()
        if not line:
            raise ConnectionError("server closed stdout")
        return line.decode().strip()


async def launch(command: list[str]) -> StdioChannel:
    process = await asyncio.create_subprocess_exec(
        *command, stdin=asyncio.PIPE, stdout=asyncio.PIPE,
    )
    return StdioChannel(process)
```

**Acceptance criteria.**

- `test_stdio_probe.py::test_modern_era_over_stdio` passes using `sys.executable, "server_main.py"`.
- After `stdin.close()`, the server process exits within the test's timeout (assert `returncode == 0`).
- One end-to-end test: probe → tools/list → tools/call → clean shutdown, total wall time < 5 s.

**Hints.**

- Run the server with `python` (`sys.executable`) — it must be the same interpreter that has your modules importable; set `cwd` to the work directory.
- `process.stdin.close()` then `await process.wait()` — do not `kill()` in the happy path; that is the escalation ladder's last resort, not its first step.

---

## Exercise 3 (design) — Era-cache persistence spec

**Statement.** Write the design for era-cache persistence for a long-lived client host (restarts daily, fronts ~50 servers). The spec allows: clients **SHOULD** cache the era for the server process (stdio) or origin (HTTP) lifetime, and **MAY** persist across restarts, re-probing if the cached assumption later fails.

**Requirements.** Your document (`era_cache.md`) must specify:

1. **Cache key**: what identifies a server stably across restarts (stdio: the launch command tuple + cwd; HTTP: the origin — scheme://host:port). Why `serverInfo.name` is *not* a key (self-reported, not unique).
2. **Value**: era (`modern`/`legacy`), `supportedVersions`, `detected_at`, `last_success_at`.
3. **Invalidation**: on any recognized-modern-error after a cached `legacy` verdict (or vice versa); TTL (justify yours — e.g. 24 h); explicit `--reprobe` flag.
4. **Failure semantics**: what happens when the cache says modern but the probe fails — stale-cache fallback with a warning, or hard failure? Justify in one paragraph, citing the spec's "re-probing if the cached assumption later fails".
5. A data model in pydantic (`EraCacheEntry`) implementing the spec.

**Acceptance criteria.**

- ≤ 1 page; every normative statement cites the versioning page (`2026-07-28`).
- `EraCacheEntry` round-trips through `model_dump_json()`/`model_validate_json()` in a pytest.
- The invalidation section handles the exact re-probe trigger the spec names.

**Hints.**

- The tension to resolve: persistence makes cold starts fast but can pin a stale era after a server upgrade. The spec's escape hatch is failure-triggered re-probing — build your invalidation around *errors observed in normal traffic*, not just probes.
- Store `supportedVersions`, not just one version — a server that drops your pinned version on upgrade still answers `-32022` with the list.

---

## Exercise 4 (debugging) — The intermittently hanging client

**Statement.** A modified `DualModeClient` below has two planted bugs that produce an intermittent hang on legacy servers and a wrong-era verdict on a slow modern server. Reproduce both, diagnose, and fix.

**Buggy code (`buggy_dual_client.py`).**

```python
class BuggyDualClient(DualModeClient):
    def __init__(self, channel: Channel, name: str = "ops-host") -> None:
        super().__init__(channel, name)
        self._probe_timeout = 0.05          # BUG SEED 1

    async def detect_era(self, timeout: float = 2.0) -> Era:
        probe = self._modern_request("server/discover")
        await self._channel.send(probe)
        try:
            reply = json.loads(await asyncio.wait_for(
                self._channel.recv(), self._probe_timeout))
        except asyncio.TimeoutError:
            self.era = Era(Era.LEGACY)       # BUG SEED 2
            return self.era
        if "result" in reply:
            supported = tuple(reply["result"].get("supportedVersions", ()))
            self.era = Era(Era.MODERN, supported)
        elif "error" in reply and reply["error"]["code"] == -32601:
            self.era = Era(Era.MODERN, ())    # BUG SEED 3 (see below)
        elif "error" in reply:
            self.era = Era(Era.LEGACY)
        return self.era
```

**The three bugs.**

1. **Probe timeout too aggressive** (`0.05` s): a *slow but modern* server (cold start, container throttle) misses the deadline and gets classified legacy — then the legacy `initialize` path "hangs" because the modern server never answers `initialize` with a legacy result. Symptom: intermittent hang on slow servers.
2. **Timeout ⇒ legacy without verification**: the timeout branch commits to `legacy` unconditionally instead of treating timeout as *inconclusive-and-retryable*. Per the spec, a timeout is one of the legacy indicators, but a 50 ms budget is not "a reasonable timeout".
3. **`-32601` classified as modern**: the fallback "MUST NOT be keyed to one specific error code" — legacy servers commonly answer unknown pre-`initialize` methods with exactly `-32601`. Classifying it as modern sends the client down a modern path that never succeeds.

**Requirements.**

1. `test_bug_repro.py` uses a fake channel with configurable delay (e.g. `await asyncio.sleep(0.08)` before replying) and a fake `-32601` replier; it reproduces: (a) a modern server misclassified as legacy; (b) a legacy server misclassified as modern; (c) the resulting hang (use `asyncio.wait_for(..., 1.0)` and catch the timeout).
2. Fix the client: default probe timeout ≥ 1 s; timeout handling retries once at a longer budget before falling back; `-32601` is *not* a recognized modern error (recognized set is exactly `-32020`, `-32021`, `-32022`).
3. Document each fix in a comment citing the spec rule it enforces.

**Acceptance criteria.**

- The repro tests fail on the buggy class and pass on the fixed class (run them against both via a parameterized fixture).
- The fixed client's recognized-modern set is `frozenset({-32020, -32021, -32022})` — asserted in a test.
- A delayed-modern-server test (delay 0.3 s) now probes successfully at the default budget.

**Hints.**

- Simulate delay with a channel whose `recv()` does `await asyncio.sleep(delay)` — no real network needed.
- The hang reproduction: after misclassification, the client's legacy path awaits an `initialize` response the modern server will never send; wrap the whole flow in `asyncio.wait_for` to convert the hang into a testable timeout.

---

## Exercise 5 (advanced) — HTTP-era detection and `HeaderMismatch`

**Statement.** Implement the Streamable HTTP era-detection variant: a modern-first POST, `400`-body classification, and correct handling of a mismatched `MCP-Protocol-Version` header (`-32020` `HeaderMismatch`).

**Requirements.**

1. A fake HTTP layer (no server framework needed): `FakeHttp.post(url, headers, body) -> (status, content_type, body)` simulating three servers:
   - modern, correct behavior;
   - modern, but returns `400` + `{"error":{"code":-32022,...}}` for unsupported versions;
   - legacy: returns `400` with an empty body for modern requests.
2. `HttpEraDetector.detect(url) -> Era` implementing the spec rule: attempt a modern request; on `400`, inspect the body — "if the body contains a recognized modern JSON-RPC error, the server speaks a modern version … if the body is empty or is not a recognized modern JSON-RPC error, fall back to `initialize`".
3. Header discipline: every POST includes `MCP-Protocol-Version` matching the body's `_meta` version, `Mcp-Method`, and (for `tools/call`) `Mcp-Name`; a test proves a mismatched header/body pair yields the `400` + `-32020` path (the fake enforces it).
4. On a successful modern response, assert the client **stays modern** and caches the era keyed by origin.

**Acceptance criteria.**

- Three parametrized tests (one per fake server) assert: modern→modern era; modern/`-32022`→modern era with version retry; legacy-fake→legacy era via empty-body `400`.
- The `HeaderMismatch` test constructs a request with header `2025-11-25` and body `_meta` `2026-07-28`, and asserts the fake's `400` + `-32020` response, per the streamable HTTP page ("the header value MUST match … otherwise the server MUST reject … with a `HeaderMismatch` JSON-RPC error").
- Era caching is asserted: a second `detect()` call does not issue another probe (count POSTs in the fake).

**Hints.**

- Reuse `DualModeClient._modern_request` to build bodies; only headers differ per transport.
- The fake's `HeaderMismatch` check: compare `headers["MCP-Protocol-Version"]` to `json.loads(body)["params"]["_meta"]["io.modelcontextprotocol/protocolVersion"]` — exactly what real servers validate.

---

## Exercise 6 (advanced, optional stretch) — Restart and re-subscribe

**Statement.** Prove the restart contract from the stdio page: after an unexpected server termination, the client restarts the subprocess, retries an in-flight request with a **new request ID**, and re-establishes `subscriptions/listen` (the server holds no subscription state across reconnections).

**Requirements.**

1. Kill the subprocess mid-conversation (`process.kill()`), observe the client's error, relaunch, and complete a pending `tools/list`.
2. Before the kill, open a `subscriptions/listen` with a `resourceSubscriptions` filter; after relaunch, re-send it; assert the fresh server's acknowledgment arrives with the *new* subscription ID.

**Acceptance criteria.**

- The retried request's JSON-RPC id differs from the pre-kill request's id (assert on captured wire lines).
- The re-subscribed acknowledgment's `io.modelcontextprotocol/subscriptionId` equals the new listen request's id.

**Hints.**

- Capture wire lines in your `StdioChannel` for the id assertions.
- This is the exercise that makes the statelessness claims tangible: nothing about the restart needs protocol-level recovery — only re-issuance.

---

**When you are done:** your client can find any server's era, negotiate a version, survive restarts, and never hang on a slow probe. Chapter 02-05's tool surface will run on exactly this foundation.
