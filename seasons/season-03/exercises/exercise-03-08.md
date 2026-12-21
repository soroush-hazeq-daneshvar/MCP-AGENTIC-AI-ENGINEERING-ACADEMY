# Season 03 — Exercise 03-08: MCP Client Engineering

**Lesson:** `seasons/season-03/lessons/03-08-mcp-client-engineering.md`
**Est. total time:** 4–6 hours
**Stack:** Python 3.12, `mcp` 2.4.0, `httpx2`, `pytest`, `anyio` (for watcher
backoff tests). No paid APIs; in-process `Client(mcp)` testing where
possible.

Record the pinned version in your `pyproject.toml` / `requirements.txt` and in
a `README.md`, per the Season 03 lab rules.

---

## Exercise 1: The `ClientManager` — one Client per server, namespaced tools (60 min)

**Statement.** Implement the `ClientManager` pattern from §9.1 of the lesson:
one `Client` per server, a namespaced tool index (`server.tool`), and
per-server policy (timeout and default cache mode). Use in-process
`Client(mcp)` testing so you do not need real URLs.

**Starter sketch:**

```python
from __future__ import annotations
from dataclasses import dataclass, field
from mcp import Client
from mcp.server import MCPServer

@dataclass
class ServerPolicy:
    read_timeout_seconds: float = 30.0
    default_cache_mode: str = "use"

class ClientManager:
    def __init__(self) -> None:
        self._servers: dict[str, Any] = {}
        self._index: dict[str, tuple[Any, Any]] = {}

    def register(self, name: str, target: Any, policy: ServerPolicy | None = None) -> None:
        ...

    async def connect(self, name: str) -> Client:
        ...

    async def refresh_tools(self, name: str) -> None:
        ...
```

**Acceptance criteria:**

1. Register two in-process `MCPServer` instances under the names `git` and
   `ci`. Each server exposes at least one tool. `manager.connect("git")` and
   `manager.connect("ci")` each return a connected `Client`.
2. After connecting, `manager.call("git.describe", {})` invokes the correct
   tool on the correct client, and `manager.call("ci.build", {})` invokes the
   other; a lookup for an unknown namespaced name raises `KeyError` with a
   message that lists known tools.
3. Per-server policy is applied: the `git` client is constructed with
   `read_timeout_seconds=5.0`; the `ci` client with `read_timeout_seconds=120.0`.
   Verify by inspecting `client.session` construction (a unit test that mocks
   or introspects the `Client` constructor is fine, or test the observable
   timeout behavior).
4. `refresh_tools` uses `cache_mode=policy.default_cache_mode` when calling
   `list_tools`; demonstrate that `cache_mode="refresh"` reaches the wire
   (the server handler is invoked, not served from a cached entry).
5. Calling `manager.aclose()` cleanly closes every open client. Prove no task
   leaks by running under `pytest-asyncio` with strict mode and no warnings.

**Hints.** `async with` is the lifecycle; the manager's `connect` must enter
`client.__aenter__()`. Remember: "There is no `connect()` / `close()` pair" —
use `__aenter__` / `__aexit__` directly when the manager owns the lifetime.
For in-process tests, define `mcp = MCPServer("...")` in the same process and
pass it as the `target`.

---

## Exercise 2: Discovery caching with `prior_discover` (45 min)

**Statement.** Prove the era-mode cost/benefit by persisting a
`DiscoverResult`, reconnecting with a version pin, and counting negotiation
round trips.

**Acceptance criteria:**

1. Start a modern `MCPServer` over Streamable HTTP (`mcp.run(..., transport=
   "streamable-http", port=8000)` or `uvicorn server:app`). Open an first
   `Client` with `mode="auto"`; save `client.session.discover_result` to a
   JSON file with `model_dump_json()`.
2. Close the first client. Open a second `Client` to the same URL with
   `mode="2026-07-28", prior_discover=saved` and assert that
   `client.server_info` and `client.server_capabilities` are populated from
   the saved result (not `None`, as they would be with a plain pin).
3. Capture (via a small `httpx2` probe or by monkey-patching the transport to
   log) that the second connection sends no `server/discover` probe and no
   `initialize` handshake — zero negotiation round trips.
4. Demonstrate the cost of a stale `prior_discover`: point the saved result
   at a now-legacy-only server and show the first real call fails (the SDK
   expected `2026-07-28` but the server speaks only the handshake era).
5. Write a small helper `save_discover(path)` / `load_discover(path)` that
   records the SDK version (`mcp.__version__`) alongside the result and refuses
   to load a result saved by a different SDK version.

**Hints.** `DiscoverResult` is a Pydantic model; it serializes and validates
just like any other. The docs: "`prior_discover=` only does anything when
`mode` is a version pin. Under `'auto'` the client probes the server anyway".
The test in step 4 uses a second server instance or a second process that
only speaks `initialize`.

---

## Exercise 3: Subscriptions watcher with both endings (60 min)

**Statement.** Build a watcher that keeps a local snapshot of `tools/list`
current via `subscriptions/listen` and recovers from both stream endings,
with a test that exercises each ending.

**Acceptance criteria:**

1. Register a server tool at runtime and use `ctx.session.send_tool_list_changed()`
   to trigger a `ToolsListChanged` event. The watcher refetches `list_tools`
   and updates its local set.
2. Show the watcher handles a *graceful* close (the server calls
   `close()`/shutdown while a listen stream is open) by re-listening and
   continuing to receive events after a short backoff.
3. Show the watcher handles an *abrupt* drop (`SubscriptionLost`) by
   re-listening and refetching. You can trigger this by making the watcher's
   loop fall more than 1024 events behind (simulate with a slow consumer) or
   by restarting the server process mid-stream.
4. Demonstrate the "1024 unconsumed events" cap by publishing 1025 rapid
   events and catching `SubscriptionLost`.
5. The watcher's `on_change` callback must not perform slow work inside the
   loop; move slow work to another task and use a queue. Prove the loop body
   is non-blocking (profile with `anyio.sleep` injected as a slow operation
   moved to a worker task).

**Hints.** The lesson's `keep_following` snippet is the target shape.
"Nothing is replayed" — events published before the stream opens are missed.
Use `anyio.create_task_group()` to run the watcher and the main agent loop
side by side in the test. For step 4, `asyncio.Queue` can hold 1024 items if
you want to avoid losing them; the subscription itself gives you
`SubscriptionLost` instead.

---

## Exercise 4: DEBUG — the client that shares, omits, and mishandles (45–60 min)

**Debugging exercise.** The following client code has five bugs, each
corresponding to a documented rule in the lesson. Reproduce each, explain the
rule it breaks, and fix it.

```python
import anyio
from mcp import Client
from mcp.types import TextContent

SHARED_CLIENT = None  # Bug 1: a shared global client.

async def run_agent(user_token: str, mcp_url: str):
    global SHARED_CLIENT
    if SHARED_CLIENT is None:
        SHARED_CLIENT = Client(mcp_url)  # Construction without async with

    # Bug 2: swapping the auth header on a live shared client.
    SHARED_CLIENT.session.http_client.headers["Authorization"] = f"Bearer {user_token}"

    # Bug 3: assuming a tool error raises.
    result = await SHARED_CLIENT.call_tool("lookup", {"id": "missing"})
    print(result.content[0].text)  # Bug 3a: not narrowing the union

    # Bug 4: catching by error code.
    try:
        result = await SHARED_CLIENT.call_tool("slow", {}, read_timeout_seconds=1)
    except Exception as e:
        if e.code == -32000:  # made-up comparison
            print("timeout")

    # Bug 5: no callback declared, but the server elicits.
    result = await SHARED_CLIENT.call_tool("issue_card", {"tier": "gold"})
    print(result.structured_content)
```

**Acceptance criteria (per bug):**

1. **Bug 1** — quote the rule that a `Client` must be used within an
   `async with`; fix by creating the client inside the block and closing it at
   the end. Explain why reusing a client across blocks is unsafe even if the
   SDK did not raise.
2. **Bug 2** — quote the transport docs' warning: "Don't swap tokens on one
   shared `Client`. It has one **cache**, and the cache doesn't look at
   headers: a resource read for Alice can be served to Bob." Fix: one
   `Client` per user (or per server/user pair), sharing only the HTTP pool.
3. **Bug 3 / 3a** — state that a tool error returns an `is_error=True`
   result, not an exception, and that `content` is a union; fix by checking
   `is_error` first and narrowing with `isinstance(block, TextContent)`
   before reading `.text`.
4. **Bug 4** — explain that exceptions are identified by class, not code;
   fix by catching `RequestTimeoutError` / `ConnectionClosedError` /
   `SessionNotFoundError` before `MCPError`. Show that `read_timeout_seconds=1`
   on a `time.sleep(5)` tool raises `RequestTimeoutError`.
5. **Bug 5** — explain that registering a callback is declaring the
capability, and that without the callback the SDK refuses the server's
`elicitation/create` request with `MCPError: Elicitation not supported`. Fix
by passing an `elicitation_callback` (or pinning `mode="legacy"` when the
server genuinely needs push elicitation).

**Hints.** Every bug maps to a single sentence in the lesson. Do not invent
non-existent API; the fixes are exactly the documented `Client` semantics.

---

## Exercise 5: DESIGN — multi-tenant cache partition policy (30–45 min)

**Design exercise.** Your team is building a gateway that proxies many users
to the same upstream MCP servers. Write a short design doc (markdown, in your
repo) choosing the cache policy for four server/tenant pairs and defending
each choice with at least one doc-verified fact.

| Server | Tool / resource examples | Tenant model |
|---|---|---|
| `github` | `create_issue`, `list_repos`, `repo://{owner}/{name}/README` | one enterprise, many employees |
| `billing` | `refund`, `invoice_pdf`, `usage_report` | one enterprise, many customers |
| `docs` | `search`, `page://{slug}` | public company wiki |
| `ci` | `list_runs`, `run_logs`, `artifact://{run_id}` | one enterprise, many teams |

**Acceptance criteria:**

1. For each server, specify:
   - Whether to use `CacheConfig(store=...)` (in-memory, Redis, etc.) and
     why the default per-client in-memory store is or is not sufficient.
   - The `partition` value (derived from what verified credential), or `""` if
     none.
   - Whether `share_public=True` is acceptable, and which server-wide
     `cache_hints` the upstream server should emit (method + TTL + scope).
   - Per-call cache mode policy, if any (e.g., `bypass` for `run_logs` to
     avoid stale CI logs).
2. Cite the docs at least four times, including the rule "Derive `partition`
   from a **verified credential**, such as a validated token's subject" and
   the warning that `share_public=True` serves server-asserted-`"public"`
   entries to **every** partition.
3. Identify at least one server above where the upstream server's
   `cache_hints` alone are insufficient to enforce tenant isolation, and
   explain why the gateway's `partition` setting is load-bearing.
4. Include a threat: "What happens if an upstream server marks a per-tenant
   result as `cacheScope: 'public'` by mistake or malice?" and state how
   your design limits the blast radius.

**Hints.** `cacheScope: "public"` means "identical for every caller" and is
not access control. A company wiki might legitimately be public; a billing
`usage_report` never is, regardless of the scope it claims. The default
`ttlMs: 0` keeps traffic at wire speed unless the server opts in.

---

## Exercise 6: Bonus — callbacks across both eras (advanced, 45 min)

**Statement.** Write a single `elicitation_callback` that works both on a
legacy session (`mode="legacy"`) and on a modern session where the same
question arrives via MRTR, and test that the same callback body is fed in both
cases.

**Acceptance criteria:**

1. Implement an `MCPServer` tool that asks for a "manager approval" using
   the SDK's `Resolve(...)` / `Elicit(...)` machinery (modern path) and a
   second `MCPServer` that calls `ctx.elicit()` directly inside a tool
   (legacy path, `mode="legacy"` on the client).
2. Register the same callback function with both clients. The callback
   accepts the form question and returns `ElicitResult(action="accept",
   content={"approved": True})`.
3. Call the tool on the modern client and verify the result includes the
   recorded approval.
4. Call the tool on the legacy client and verify the result includes the
   same approval.
5. Demonstrate that the modern call produces `resultType: "input_required"`
  on the wire by tracing with `client.session` or a transport middleware that
  logs raw frames.

**Hints.** The docs say the same callback is fed differently: on `2026-07-28`
"when a tool returns an `InputRequiredResult` carrying an `ElicitRequest`,
`Client` dispatches that entry to the same `elicitation_callback` and retries
the call for you." For the legacy side, `ctx.elicit()` sends a real
server-to-client request mid-call; the client must be in `mode="legacy"`.
Use `Client(mcp, mode="legacy", ...)` for in-process testing.
