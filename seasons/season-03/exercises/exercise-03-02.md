# Exercise 03-02 — Tool Engineering with Pydantic: Schemas, Errors, and the Context

- **Lesson:** [seasons/season-03/lessons/03-02-tool-engineering-pydantic.md](../lessons/03-02-tool-engineering-pydantic.md)
- **Estimated time:** 4–6 hours
- **Environment:** Python 3.12, `mcp` SDK **2.4.0** (`uv add "mcp[cli]"`), `pytest`, `anyio`. No paid APIs; everything runs in-process.
- **Setup:** continue the `s03e01` project or create `s03e02`. All tests use the in-process `Client(mcp)` pattern from the lesson.

---

## Exercise 1 (basic) — Predict the schema, then prove it

**Statement.** For each signature below, write the exact `inputSchema` JSON you expect `tools/list` to return — *before* running any code. Then build the tools and diff your predictions against reality.

```python
from typing import Annotated, Literal

from pydantic import BaseModel, Field

from mcp.server import MCPServer

mcp = MCPServer("Schema Drills")


class Rollout(BaseModel):
    """A canary rollout spec."""
    channel: Literal["stable", "beta", "canary"]
    percentage: int = Field(ge=0, le=100, description="Traffic share.")


@mcp.tool()
def promote(channel: Literal["stable", "beta", "canary"], dry_run: bool = False) -> str:
    """Promote the current build to a channel."""
    return f"promoted to {channel} (dry_run={dry_run})"


@mcp.tool()
def rollout(spec: Rollout, region: Annotated[str, Field(description="Target region.")] = "eu-west-1") -> str:
    """Start a canary rollout."""
    return f"rollout {spec.channel}@{spec.percentage}% in {region}"


@mcp.tool()
def migrate(from_env: Annotated[str, Field(alias="from")], to_env: str) -> str:
    """Migrate data between environments."""
    return f"{from_env} -> {to_env}"
```

**Requirements.**

1. Write `PREDICTED.md` with the three schemas, including: which keys are in `required`, where `default` appears, the enum encoding, the `$defs` structure for `Rollout`, and the `from`/`from_env` aliasing.
2. Build the server, connect with `Client(mcp)`, dump `client.list_tools()`, and write the diff (prediction vs actual) for each tool.
3. Explain every discrepancy by citing the doc rule that produced it (title stripping, alias vs `validation_alias`, defaults leaving `required`, …).

**Acceptance criteria.**

- Three diffs, each either empty or explained with a lesson/doc citation.
- Your prediction for `promote` correctly omits auto-generated `title` keys and any `$schema` key.
- `migrate` is called through the client with `{"from": "staging", "to_env": "prod"}` and works (the wire name is `from`).

**Hints.**

- Lesson §4.1–§4.4 is the rulebook; `py/docs_servers_tools.md` §"Renaming an argument" for the alias case.
- Use `json.dumps(tool.input_schema, indent=2)` from the listed `Tool` objects for the actual side of the diff.

---

## Exercise 2 (basic) — The error-channel audit

**Statement.** Classify each failure below as `ToolError`, `MCPError`, or crash — then implement the tool with your chosen channel and justify it in one sentence each.

1. `delete_snapshot(id)` — the id doesn't exist.
2. `restore_snapshot(id)` — the client's connection didn't declare a capability the restore flow requires.
3. `fetch_metrics(host)` — the metrics endpoint times out after 30 s.
4. `apply_migration(sql)` — the SQL is valid but references a table the migration runner doesn't know (a `KeyError` from a dict lookup).
5. `rotate_keys()` — the server's KMS client isn't initialized yet because startup is still running.

**Requirements.**

1. Implement all five on one `MCPServer("Channels")`, each raising (or not raising) per your classification.
2. A pytest that calls each with failing input and asserts the *observable* outcome: `is_error=True` + message reachability, a raised `MCPError` on the client, or `is_error=True` + the sanitized `Error executing tool <name>` text.
3. For case 4, additionally capture the server-side traceback with pytest's `caplog` and assert the model-visible text contains **no** table name.

**Acceptance criteria.**

- Every classification matches the deciding question ("could a smarter model have avoided this?") — cases 1 and 3 are model-recoverable (bad id, maybe retry), 2 and 5 are not, 4 is a crash you *choose* to keep as a crash (or convert deliberately — either is defensible if justified).
- The pytest distinguishes all three observable outcomes mechanically (no manual inspection).
- The `caplog` assertion proves sanitization: model text has no internals, log has the traceback.

**Hints.**

- `py/docs_servers_handling-errors.md` §"Which one to raise" is the answer key; the sanitized crash text is exactly `Error executing tool <name>`.
- On the client, `MCPError` arrives as a raised exception — `pytest.raises` is the assertion.

---

## Exercise 3 (intermediate) — Progress and cancellation under fire

**Statement.** Build a `bulk_restart` tool that processes N nodes with progress reporting and cancellation-safe cleanup, then prove both behaviors with tests.

**Starter code.**

```python
# bulk.py
from typing import Annotated

import anyio
from pydantic import Field

from mcp.server import MCPServer
from mcp.server.mcpserver import Context

mcp = MCPServer("Bulk Ops")

ACTIVE_LOCKS: set[str] = set()


@mcp.tool()
async def bulk_restart(
    nodes: Annotated[list[str], Field(description="Node ids to restart.")],
    ctx: Context,
) -> str:
    """Restart a list of nodes, one at a time, reporting progress."""
    done: list[str] = []
    try:
        for i, node in enumerate(nodes, start=1):
            ACTIVE_LOCKS.add(node)
            await stop(node)
            await start(node)
            done.append(node)
            await ctx.report_progress(float(i), float(len(nodes)), f"restarted {node}")
        return f"restarted {len(done)} nodes"
    finally:
        with anyio.move_on_after(5, shield=True):
            for node in set(ACTIVE_LOCKS) - set(done):
                await emergency_release(node)
            ACTIVE_LOCKS.clear()


async def stop(node: str) -> None:
    await anyio.sleep(0.05)  # stand-in for real work


async def start(node: str) -> None:
    await anyio.sleep(0.05)


async def emergency_release(node: str) -> None:
    await anyio.sleep(0.01)
```

**Requirements.**

1. A test that calls `bulk_restart` with 5 nodes and a `progress_callback` that records `(progress, total, message)` tuples; assert the sequence is strictly increasing and ends at `(5.0, 5.0, ...)`.
2. A test that cancels the call mid-flight (wrap `call_tool` in a task, cancel it after the first progress report) and asserts: the call did not complete normally, and `ACTIVE_LOCKS` is empty afterwards (cleanup ran).
3. A test with **no** `progress_callback` proving the call still succeeds and the reports were no-ops.

**Acceptance criteria.**

- All three tests pass; the progress test asserts monotonicity programmatically.
- The cancellation test demonstrates the `finally` ran *after* cancellation (locks cleared), which is the shield's whole job.
- A comment in the test file explains why the cleanup is inside `move_on_after(..., shield=True)` and what would happen without the shield (the first `await` in cleanup would raise immediately).

**Hints.**

- Lesson §9.3 and `py/docs_handlers_cancellation.md` §"Clean up in an `async def` tool".
- To cancel mid-flight: `task = asyncio.create_task(client.call_tool(...))`, `await asyncio.sleep(...)` until the first callback fires, `task.cancel()`, then `pytest.raises(asyncio.CancelledError)` or assert on the task state.
- The in-process client runs callbacks inline, which makes ordering assertions deterministic (`py/docs_handlers_progress.md`).

---

## Exercise 4 (intermediate — debugging) — The tool that lies

**Statement.** This server has four bugs, each of which makes the wire disagree with the author's intent. Diagnose all four from observed behavior.

```python
# lying.py
from mcp import MCPError
from mcp.server import MCPServer
from mcp.server.mcpserver import Context
from mcp.server.mcpserver.exceptions import ToolError

mcp = MCPServer("Lying")


@mcp.tool()
def lookup_host(host_id: str) -> str:
    """Return the host's IP. If unknown, the caller gets a clear message."""
    if host_id not in {"h-1", "h-2"}:
        return f"Error: unknown host {host_id}"
    return {"h-1": "10.0.0.1", "h-2": "10.0.0.2"}[host_id]


@mcp.tool()
async def audit(ctx: Context) -> str:
    """Run an audit and log each step."""
    for step in ("collect", "verify", "report"):
        print(f"audit step: {step}")
    return "audit complete"


@mcp.tool()
def delete_cache(key: str) -> str:
    """Delete a cache key. Safe to retry."""
    raise MCPError(-32000, f"cache key {key} could not be deleted; try a shorter key")
```

**Observed behavior:**

- **B1:** The model calls `lookup_host` with a bad id, receives the "clear message", and confidently reports success to the user.
- **B2:** Over stdio, `mcp dev` intermittently shows protocol garbage in the Inspector's raw traffic when `audit` runs.
- **B3:** The model never retries `delete_cache` with a shorter key, and the host logs a JSON-RPC error instead of the model reacting.
- **B4:** The team lead asks why `delete_cache`'s docstring says "safe to retry" but no client ever auto-retries it — and whether any metadata would change that.

**Requirements.**

1. For each bug: name the mechanism, cite the lesson section and doc page, and write the minimal fix.
2. For B4, answer the design question precisely: which annotation hint encodes retry-safety, what it does and does not guarantee, and where the actual guarantee must live.

**Acceptance criteria.**

- B1's fix uses `raise ToolError(...)` and the test proves `is_error=True` (the returned string had `is_error=False` — that's the lie).
- B2's fix replaces `print` with `logging` and explains the stdout-is-the-wire rule (including why the SDK's diversion doesn't fully save you).
- B3's fix reclassifies the failure as a `ToolError` with justification (a shorter key *is* something a smarter model could try), and the test shows the model-readable retry path.
- B4's answer states: `idempotent_hint=True` in `annotations` is a hint for client UX ("never rely on a client honouring them"); enforcement lives in the handler.

**Hints.**

- "Never `return` an error message from a tool" is the B1 answer key (`py/docs_servers_handling-errors.md`).
- B2: lesson §11 mistake 7; B3: the deciding question; B4: lesson §4.8 and §12.

---

## Exercise 5 (advanced — design) — The guarded destructive tool

**Statement.** Design the tool surface for `terminate_instances` on a shared fleet server used by three hosts with different policies: one auto-approves read-only tools, one asks the user for confirmation on destructive tools, one ignores annotations entirely. Then implement it so the *server* is safe regardless of host behavior.

**Requirements.**

1. `DESIGN.md` covering: which annotations you set (`read_only_hint`, `destructive_hint`, `idempotent_hint`, `open_world_hint`) and what each host *might* do with them; why none of them can be load-bearing; what the enforcement layer is (a required `confirm: bool` argument? a dry-run default? an allowlist checked in the handler?).
2. Implement `terminate_instances` with your design, including a `dry_run` mode that validates everything and reports what *would* happen without doing it.
3. A test suite proving: a destructive call with `dry_run=True` changes nothing; the real call enforces your guard (whatever you designed) server-side; the annotations are present in `tools/list` for hosts that use them.

**Acceptance criteria.**

- The design names the one-sentence rule ("hints, not security") and shows a concrete failure it prevents: host #3 (which ignores annotations) makes a destructive call and the server's own guard stops it.
- `dry_run` is the default or is prominently documented in the docstring — your choice, but justified.
- Tests assert both the annotation values on the wire *and* the server-side guard behavior.

**Hints.**

- The three hosts are the three real-world postures the docs warn about; the exercise is to make the server indifferent to them.
- A `confirm: bool` argument is model-visible (it's in the schema) — is that a feature (the model must say yes) or a risk (the model can just say yes)? Decide and defend.

---

## Exercise 6 (advanced) — The self-describing fleet tool

**Statement.** Build a tool whose *schema* is generated from live infrastructure state at import time, and quantify what that costs and buys.

**Requirements.**

1. `list_regions()` reads a `regions.json` at import time and returns `Literal[...]`-style enum values for a `deploy(region=...)` tool's schema (build the annotation dynamically with `typing.Literal[tuple(...)]` or a `Field` validator — your call; justify it).
2. A test that proves the schema reflects the file's contents and the validation rejects a region not in the file.
3. `ANALYSIS.md`: what happens when `regions.json` changes while the server runs (the schema is import-time!), the two mitigations (restart-based reload with `ctx.session.send_tool_list_changed()` / `ctx.notify_tools_changed()`, or runtime validation with `ToolError`), and which you'd ship.

**Acceptance criteria.**

- The dynamic schema is real: `tools/list` shows the file's regions as enum values.
- The test for rejection shows a model-readable `ToolError` (or schema rejection) naming the valid choices.
- `ANALYSIS.md` correctly identifies the import-time-binding trap and cites the dynamic-registration pattern from `py/docs_handlers_context.md` §"Tell the client the list changed".

**Hints.**

- Lesson §14's `Literal` vs runtime-check trade-off is the frame; the list-changed notification closes the loop (both the legacy `send_*` and modern `notify_*` forms — lesson 03-01's mapping table).
- `mcp.add_tool(fn)` registers a plain function exactly as the decorator would (context doc) — useful for the reload path.
