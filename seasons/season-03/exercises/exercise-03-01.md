# Exercise 03-01 — The Python SDK v2: Architecture and the Wire Beneath It

- **Lesson:** [seasons/season-03/lessons/03-01-python-sdk-v2-architecture.md](../lessons/03-01-python-sdk-v2-architecture.md)
- **Estimated time:** 4–6 hours
- **Environment:** Python 3.12, `mcp` SDK **2.4.0** (`uv add "mcp[cli]"`), `pytest`, `uv`. `mcp dev` needs `npx` on `PATH`. No paid APIs; everything runs in-process or on localhost.
- **Setup:** `uv init s03e01 && cd s03e01 && uv add "mcp[cli]" && uv add --dev pytest`. Record the SDK version (`uv run mcp version`) in a `NOTES.md` — this season's labs pin versions at install time.

---

## Exercise 1 (basic) — Port one tool from Season 02 raw to the SDK

**Statement.** Take the `restart_service` tool you built in `exercises/exercise-02-05.md` (or the tool registry in `seasons/season-02/season-project/raw-mcp/src/raw_mcp/server.py`) and re-implement it as a single decorated function. Then prove, with a client, that the wire surface is equivalent.

**Requirements.**

1. A `server.py` with `MCPServer("Infra")`, `instructions=` guidance about tool ordering, and `@mcp.tool()` on a function with: a `Literal["api", "worker", "scheduler"]` argument, a `grace_seconds: int` with `Annotated[..., Field(ge=0, le=300)]` and a default, and a docstring.
2. Serve it two ways from the same file: default `mcp.run()` (stdio) and a `__main__`-guarded branch is not enough — add a second entry `serve_http.py` that imports `server.mcp` and calls `run(transport="streamable-http", port=8000)`.
3. A `client.py` that connects by URL, prints `client.protocol_version`, `client.server_capabilities`, and the `tools/list` entry for your tool (via `client.list_tools()`).

**Starter code.**

```python
# server.py
from typing import Annotated, Literal

from pydantic import Field

from mcp.server import MCPServer

mcp = MCPServer("Infra", instructions="Always check status before restart. Grace is in seconds.")


@mcp.tool()
def restart_service(
    service: Literal["api", "worker", "scheduler"],
    grace_seconds: Annotated[int, Field(ge=0, le=300, description="Drain time before kill.")] = 30,
) -> str:
    """Restart a service with a graceful drain period."""
    return f"Restarted {service} with {grace_seconds}s grace."
```

**Acceptance criteria.**

- `client.list_tools()` shows `restart_service` with `enum` values in the schema, `grace_seconds` carrying `minimum: 0`, `maximum: 300`, `default: 30`, and **not** in `required`.
- Calling with `grace_seconds=999` returns an `is_error=True` result whose text names the constraint — and your function never ran (assert this with a log line or a sentinel).
- The schema contains no auto-generated `title` keys (the SDK strips them) and no `$schema` key (absence means JSON Schema 2020-12).

**Hints.**

- The validation-before-invocation rule is in lesson 03-01 §7 step 5; the doc reference is `py/docs_servers_tools.md` ("Type hints aren't documentation here. They are **the contract**.").
- For the sentinel: set a module-level flag inside the function and assert it is untouched after the rejected call.

---

## Exercise 2 (basic) — Wire-transcript diff, raw vs SDK

**Statement.** Produce a side-by-side transcript of the same `tools/call` served by your Season 02 raw server and by the SDK server, and write a short diff document.

**Requirements.**

1. Start the Season 02 server (`seasons/season-02/season-project/raw-mcp/`) and your Exercise 1 server on different ports (or one over stdio, one over HTTP — the framing differs, the payloads don't).
2. From a Python client (SDK `Client` for the SDK server; the Season 02 `raw_mcp/client.py` or your own framing for the raw one), capture the JSON of: the discovery exchange, `tools/list`, and one successful `tools/call`.
3. Write `DIFF.md`: for each frame, list the fields the SDK added or moved (envelope keys in `_meta`, `serverInfo` stamp, `resultType`, `structuredContent`) and the fields that are byte-identical.

**Acceptance criteria.**

- `DIFF.md` contains at least three concrete frame comparisons with real captured JSON, not invented examples.
- It names the mechanism for each difference found (e.g. "`resultType` present because the SDK stamps it and the client consumes it before application code" — lesson 03-01 §4.8).
- It explicitly lists the four things first-steps says you did not write, each mapped to a line in your Season 02 code where you *did* write it.

**Hints.**

- `client.session` hands you the low-level surface if you need to see rawer frames; but for the raw server you already have the transcript tooling from Season 02's transport tests.
- Over stdio you can also tee the child's stdout; remember the warning that stdout *is* the wire (lesson 03-01 §4.3) — that's exactly why this works.

---

## Exercise 3 (intermediate) — In-process test suite with era pinning

**Statement.** Replace the direct-handler test shims you used in Season 02 with a pytest suite driven by `Client(mcp)`, and pin one test to the legacy era.

**Requirements.**

1. `test_server.py` with an `anyio` fixture and a `client` fixture yielding `async with Client(mcp, raise_exceptions=True) as c`.
2. Tests: schema shape (from `list_tools`), happy path (`structured_content`), validation rejection (`is_error=True`), and `client.server_capabilities` containing `tools`.
3. One test pinned `mode="legacy"` asserting `client.protocol_version == "2025-11-25"` — and a comment explaining why the docs say to drop `raise_exceptions=True` on that connection.

**Starter code.**

```python
# test_server.py
import pytest
from mcp import Client

from server import mcp


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture
async def client():
    async with Client(mcp, raise_exceptions=True) as c:
        yield c


@pytest.mark.anyio
async def test_restart_happy_path(client: Client) -> None:
    result = await client.call_tool("restart_service", {"service": "api"})
    assert result.is_error is not True
    assert "Restarted api" in result.content[0].text
```

**Acceptance criteria.**

- All tests pass with `uv run pytest`, no subprocess, no port (prove it: run with networking disabled or just note the absence of any URL/stdio parameter).
- The legacy-pinned test passes against the *same* server object without any server-side change — one server, both eras.
- A comment in the legacy test quotes the rule from `py/docs_get-started_testing.md` (the flag re-raises inside the server task on a legacy connection).

**Hints.**

- `pytest.mark.anyio` needs the `anyio_backend` fixture — this is the same pattern the SDK docs use.
- To assert "no subprocess, no port", grep your test file for `Client(` calls and check every argument is the server object.

---

## Exercise 4 (intermediate — debugging) — The broken deployment

**Statement.** A colleague's deployment is broken in three distinct ways, all layered on one file. Diagnose each from its symptom, without touching the wire.

```python
# broken.py — DO NOT run as-is before diagnosing; three separate bugs.
from mcp.server import MCPServer

mcp = MCPServer("Fleet", instructions="Use health_check first.", port=9000)


@mcp.tool()
def health_check() -> str:
    print("checking fleet health")  # intentional
    """Return fleet health summary."""
    return "12/12 nodes healthy"


if __name__ == "__main__":
    import logging

    logging.basicConfig(level=logging.INFO)
    mcp.run(transport="streamable-http")
```

**Symptoms (each maps to exactly one bug):**

- **S1:** The process fails at startup with `TypeError: MCPServer.__init__() got an unexpected keyword argument 'port'`.
- **S2:** After fixing S1, the Inspector shows the tool's description as `None` and the model ignores it.
- **S3:** After fixing S2, an HTTP client intermittently receives garbage interleaved with protocol frames when the tool runs.

**Requirements.**

1. For each symptom: name the layer at fault (constructor vs `run()` vs function body vs logging), explain the mechanism in one paragraph citing the lesson section, and write the minimal fix.
2. Add a fourth check: explain why `logging.basicConfig` before `mcp.run()` is *not* one of the bugs here (and what would change if `MCPServer` had been constructed after it).

**Acceptance criteria.**

- Three diagnoses, each with: the one-line mechanism, the lesson/doc reference, and a corrected code block.
- The corrected file runs under `uv run mcp dev broken.py`, the Inspector shows the proper description, and no stray output reaches stdout while serving.
- The fourth check correctly distinguishes "configure logging yourself" (wins, per `py/docs_handlers_logging.md`) from `log_level=` (what the constructor would otherwise do).

**Hints.**

- S1 is the constructor/`run()` division (lesson §11, mistake 2). S2: where does the description come from — and what does that stray statement *before* the docstring do to the function's `__doc__`? S3: `print` vs the stdio/HTTP wire, and what "flushed" vs "buffered" means for the diversion (lesson §4.3; `py/docs_run_index.md`).
- For S2, check `health_check.__doc__` in a REPL after reproducing the pattern.

---

## Exercise 5 (advanced — design) — The dual-era capacity plan

**Statement.** Design (on paper, then verify two claims in code) the deployment for a server that must serve 200 modern clients, 50 legacy clients with open `subscriptions/listen`-free sessions, and 3 legacy clients that need server-initiated elicitation. Two replicas behind a round-robin load balancer.

**Requirements.**

1. A `DESIGN.md` answering, with doc citations: does the modern traffic need stickiness? What exactly breaks for legacy clients on the wrong worker, and with what status? Is `stateless_http=True` acceptable given the 3 elicitation clients? What are the per-process session ceilings with your chosen `max_sessions`/`session_idle_timeout`?
2. Verify in code: (a) a legacy client whose `initialize` landed on replica A gets `404 Session not found` semantics when its next request is routed to replica B — simulate this with two server *processes* on different ports and a client that talks to each; (b) with `stateless_http=True`, the modern client's behavior is unchanged — same call, same result, same protocol version.
3. State the one place your handler code must fork on era (change notifications) and write the two-line pattern the docs prescribe.

**Acceptance criteria.**

- `DESIGN.md` gives a definitive sticky-or-stateless answer with the trade-off stated in the docs' own terms ("sessionful and sticky, or stateless and one-directional").
- The two-process simulation demonstrates the 404-class failure (or documents the exact observed error if the SDK surfaces it differently — quote it verbatim).
- The two-line fork (`await ctx.notify_*()` and `await ctx.session.send_*()`) appears in a working handler with a comment on which era each reaches.

**Hints.**

- The in-process session dict is the mechanism: two *ports* = two dicts. You don't need a real load balancer — alternate the client's target URL to emulate round-robin.
- `py/docs_run_legacy-clients.md` §"What a legacy session costs you" and §"Where your code actually forks" are the whole answer key; your job is to demonstrate it.
- For (b): assert `client.protocol_version` and the call result against both `stateless_http` values.

---

## Exercise 6 (advanced) — The v2 port audit

**Statement.** You are handed a v1-era `server.py` (below, historically plausible v1 style) that must run on `mcp` 2.4.0. Audit it against the v2 changes and produce the port.

```python
# legacy_v1.py — v1-era code; will not import on mcp 2.4.0.
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("Audit", port=8000)


@mcp.tool()
def add(a: int, b: int) -> int:
    """Add two numbers."""
    return a + b


if __name__ == "__main__":
    mcp.run(transport="streamable-http")
```

**Requirements.**

1. List every breaking change this file hits, citing `py/docs_whats-new.md` (import path, class rename, transport-option relocation — check all three).
2. Produce `ported.py` on 2.4.0 that preserves behavior, including the port setting (in the right place this time).
3. Write one pytest proving the port preserved the tool's wire surface (`inputSchema` equality against the v1 schema you can derive by hand from the signature).

**Acceptance criteria.**

- The audit names at least: `from mcp.server.fastmcp import FastMCP` → `from mcp.server import MCPServer`; `FastMCP(...)` → `MCPServer(...)`; `port=8000` on the constructor → `run(transport="streamable-http", port=8000)`.
- `ported.py` serves over HTTP on port 8000 and the in-process client test passes.
- The test asserts the exact `input_schema` dict (type object, two integer properties, both required — no `title`, no `$schema`).

**Hints.**

- The `Migration Guide` is summarized in whats-new; the lesson's §11 (mistake 6) lists the renames.
- The schema assertion doubles as a check on the SDK's title-stripping behavior from `py/docs_servers_tools.md`.
