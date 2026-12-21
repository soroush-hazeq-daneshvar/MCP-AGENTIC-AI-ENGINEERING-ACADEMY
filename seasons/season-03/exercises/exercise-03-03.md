# Exercise 03-03 — Resources, URI Templates, Media, and Subscriptions

- **Lesson:** [seasons/season-03/lessons/03-03-resources-templates-subscriptions.md](../lessons/03-03-resources-templates-subscriptions.md)
- **Estimated time:** 4–6 hours
- **Environment:** Python 3.12, `mcp` SDK **2.4.0**, `pytest`, `anyio`. No paid APIs; a local directory tree is the only data.
- **Setup:** create a fixture tree first:

```bash
mkdir -p manuals/ops manuals/security
printf '# Deploy\nBlue/green only.\n' > manuals/ops/deploy.md
printf '# Rollback\nPage the on-call.\n' > manuals/ops/rollback.md
printf '# Secrets\nUse vault refs.\n' > manuals/security/secrets.md
printf '# Index\nTop-level note.\n' > manuals/README.md
```

---

## Exercise 1 (basic) — Template operators against a real tree

**Statement.** Register four resources against the `manuals/` tree, one per template operator, and prove each match behavior with reads.

**Requirements.**

1. `manuals://index` (static) → text of `manuals/README.md`.
2. `manuals://doc/{name}` — plain expansion. A read of `manuals://doc/ops/deploy.md` must **fail** (no match: `{name}` stops at `/`); `manuals://doc/README` is up to you (define what it means and document it).
3. `manuals://{+path}` — multi-segment. Reads `ops/deploy.md`, `security/secrets.md`.
4. `shelves://browse{/segments*}` — segment list. `shelves://browse/ops/security` → `["ops", "security"]`, returning the count of `.md` files under those directories in order.

**Starter code.**

```python
# tree_server.py
from pathlib import Path

from mcp.server import MCPServer

mcp = MCPServer("Manuals")
ROOT = Path("manuals")


@mcp.resource("manuals://index")
def index() -> str:
    """Top-level manual index."""
    return (ROOT / "README.md").read_text(encoding="utf-8")


@mcp.resource("manuals://{+path}")
def read_doc(path: str) -> str:
    """Any manual by relative path, slashes included."""
    return (ROOT / path).read_text(encoding="utf-8")
```

**Acceptance criteria.**

- An in-process `Client(mcp)` suite reads each resource and asserts the returned `contents[0].uri` equals the **concrete** requested URI, and `mime_type` is `text/plain` by default.
- The `{name}` non-match is asserted as a client-side error (missing resource), and your test comment cites the operator rule.
- `shelves://browse/ops/security` returns a count of 2 (one `.md` per directory).
- `resources/templates/list` (via the client) shows the two templates with their `uriTemplate` strings; `resources/list` shows only the static index.

**Hints.**

- Lesson §4.2's operator table is the rulebook; use `client.list_resource_templates()` and `client.read_resource(...)`.
- For the segment list, the handler parameter is `segments: list[str]`.

---

## Exercise 2 (intermediate) — The path-traversal attack lab

**Statement.** Attack your own Exercise 1 server with every traversal vector the docs name, then harden it and prove the hardening.

**Attack vectors (from the lesson and `py/docs_servers_uri-templates.md`):**

`manuals://../etc/passwd` · `manuals://..%2Fetc%2Fpasswd` · `manuals://%2E%2E/etc/passwd` · `manuals://ops/../../etc/passwd` · `manuals:///etc/passwd` · `manuals://ops/deploy.md%00.md` · a symlink planted inside `manuals/` pointing outside (create `manuals/link.md -> /etc/hostname`, or a local stand-in file outside the tree).

**Requirements.**

1. For each vector: attempt the read, record what comes back (error code/class vs file contents), and classify which layer stopped it — the SDK's default pre-filter, the template non-match, or nothing (your bug).
2. Harden: keep the defaults on, and put the real containment in the handler using `safe_join` from `mcp.shared.path_security`, raising `ResourceError` on escape and `ResourceNotFoundError` when the resolved file doesn't exist.
3. Re-run all vectors against the hardened server; every one must fail closed with no content leakage.

**Acceptance criteria.**

- An `ATTACKS.md` table: vector → first run outcome → hardened outcome → which layer fired (cite the lesson section).
- The hardened handler never returns content from outside `manuals/`, including via the symlink (that is precisely the `safe_join` job the lesson describes).
- A test asserts the encoded variants (`..%2F`, `%2E%2E`) are caught — the checks apply to the decoded value.

**Hints.**

- Template matching stops at the first failure — a rejected value yields the same `-32602` as no match at all; that indistinguishability is a feature (no oracle for which URIs are protected).
- `PathEscapeError` surfaces to the client as `ResourceError` per the lesson; catch, wrap, and keep the message uniform.

---

## Exercise 3 (intermediate) — Dual-era notifications, integration test

**Statement.** Build the sprint-board pattern from the lesson (resource + mutating tool + both publish calls) and prove both eras receive the change notification.

**Requirements.**

1. Server: `board://sprint` resource (dict return), `complete_task` tool with `ToolError` on unknown id, and the two publish lines (`ctx.notify_resource_updated` + `ctx.session.send_resource_updated`).
2. Test A (modern): in-process `Client(mcp)` with `async with client.listen(resource_subscriptions=["board://sprint"])`, call `complete_task` from the *same* client, assert an event arrives and refetch shows the change.
3. Test B (legacy): `Client(mcp, mode="legacy")`, subscribe the legacy way, mutate via another client, assert the notification reaches the legacy session.
4. Test C: remove one of the two publish calls (comment it out) and show exactly one test fails — proving each call serves one era only.

**Starter code.**

```python
# board.py
from mcp.server import MCPServer
from mcp.server.mcpserver import Context
from mcp.server.mcpserver.exceptions import ToolError

mcp = MCPServer("Board")
TASKS: dict[str, str] = {"T-1": "open"}


@mcp.resource("board://sprint")
def board() -> dict[str, str]:
    """The sprint board."""
    return dict(TASKS)


@mcp.tool()
async def complete_task(task_id: str, ctx: Context) -> str:
    """Close a task and notify watchers."""
    if task_id not in TASKS:
        raise ToolError(f"No task {task_id!r}.")
    TASKS[task_id] = "done"
    await ctx.notify_resource_updated("board://sprint")
    await ctx.session.send_resource_updated("board://sprint")
    return f"{task_id} done."
```

**Acceptance criteria.**

- Test A asserts the event's URI is `board://sprint` and that the refetched board reflects the mutation (cue → refetch loop).
- Test B documents the legacy subscription path and asserts delivery.
- Test C's comment quantifies the rule: `notify_*` reaches 2026 `subscriptions/listen` streams only; `send_*` reaches legacy sessions only — "each does nothing when there is nobody to tell."

**Hints.**

- The in-process client runs `listen` without a transport; the lesson's `watch.py` shows the shape.
- For Test B, on `mode="legacy"` connections `resources/subscribe` is the 2025-era mechanism — the `send_*` call writes to the calling session's stream.

---

## Exercise 4 (intermediate — debugging) — The resource that returns the wrong thing

**Statement.** This server passes a naive smoke test (read a known URI, get text) but has four defects. Find them from behavior, not by reading the fix list.

```python
# broken_res.py
from pathlib import Path

from mcp.server import MCPServer

mcp = MCPServer("Broken Manuals")
ROOT = Path("manuals")


@mcp.resource("manuals://{path}")
def read_doc(path: str) -> str:
    """Read any manual by path."""
    return (ROOT / path).read_text(encoding="utf-8")


@mcp.resource("status://json")
def status() -> dict[str, object]:
    """Server status as JSON."""
    return {"uptime_s": 4200, "region": "eu-west-1"}


@mcp.resource("logo://brand", mime_type="image/png")
def logo() -> bytes:
    """The brand logo."""
    return b"\x89PNG-not-really"  # stand-in bytes


@mcp.resource("notes://{title}{?tag}")
def notes(title: str, tag: str) -> str:
    """Notes by title, optionally filtered by tag."""
    return f"notes:{title}/{tag}"
```

**Symptoms:**

- **S1:** `read manuals://ops/deploy.md` fails although the file exists (and `manuals://README` works for a file you placed at `manuals/README.md` — wait, it doesn't either, see S1b: the parameter is the whole filename including extension — decide both sub-cases).
- **S2:** The Inspector shows `status://json` in the Resources list, and a connected client renders its content as plain text instead of JSON.
- **S3:** The server **crashes at import time** with a `ValueError` mentioning query variables.
- **S4:** The team asks why clients "can't tell the logo belongs to `logo://brand` when it appears in a tool result" — and whether returning `bytes` was even the right call for that use case.

**Requirements.**

1. Diagnose each symptom with mechanism + fix (S1: operator choice; S1b: file naming; S2: `mime_type`; S3: query params need defaults; S4: content-kind design).
2. Fix the file so it imports, every URI reads correctly, JSON is labeled `application/json`, and the notes template works with *and* without `?tag=`.
3. For S4, write the two alternative return paths the lesson names (`EmbeddedResource` for the document itself, `ResourceLink` for the pointer) in a tool and state when each wins.

**Acceptance criteria.**

- All reads succeed post-fix; a test asserts `mime_type == "application/json"` for `status://json` and that `notes://x` and `notes://x?tag=y` both work.
- The S4 answer cites the lesson's inline-vs-pointer trade-off (§14) verbatim on the deciding criterion.
- The fixed `read_doc` uses `{+path}` and still survives Exercise 2's attack vectors (run them again).

**Hints.**

- S3 is the import-time `ValueError` from the lesson's §4.2 — the fix is one character plus a default.
- The logo MIME is *declared correctly* in the code; S4 is about a different content channel entirely.

---

## Exercise 5 (advanced — design) — The multi-tenant subscription gateway

**Statement.** Design (and implement the core of) a multi-tenant metrics server where tenant isolation must hold on **both** the read path and the watch path.

**Requirements.**

1. `DESIGN.md`: the threat model (what a hostile client learns by reading, by listing, by *watching* — remember: watching reveals existence + timing, never content); the two gates (handler authorization on `resources/read`; middleware refusal on `subscriptions/listen`); and why refusals must be uniform and name no URI.
2. Implement: `tenants://{tenant}/metrics` resource with an `ALLOWED` table, a `can_access(user, tenant)` check used by the read handler, and a middleware that validates the listen filter (`SubscriptionsListenRequestParams`) against the same `can_access` before `call_next`.
3. Tests: an allowed user reads and watches; a disallowed user's read fails; the same user's listen request for a foreign tenant's URI is refused with an `MCPError` whose message does not reveal which URIs exist; a disallowed user watching a *nonexistent* tenant URI gets the same refusal shape (no existence oracle).

**Starter code.**

```python
# middleware skeleton (from py/docs_handlers_subscriptions.md, shape only)
async def subscriptions_gate(ctx, call_next):
    params = ctx.params  # validate into SubscriptionsListenRequestParams yourself
    # read the filter the client asked for; refuse what can_access denies
    raise MCPError(INVALID_PARAMS, "Subscription not permitted.")
    # or: return await call_next(ctx)
```

**Acceptance criteria.**

- The design names the leakage channel precisely: a caller can learn *that* a URI changed and *when*, "never content, and it cannot probe what exists, because an unknown URI is honored too" (lesson §4.6 quoting the subscriptions doc).
- One `can_access` answers both gates — the read handler and the middleware stay in step by construction.
- The no-oracle test asserts identical error shape for existing-but-forbidden and nonexistent URIs.

**Hints.**

- The lesson's §12 "The listen filter is an authorization surface" is the frame; the subscriptions doc's `can_access(user, uri)` pattern is the template.
- Keep the refusal message constant across all cases — that constancy *is* the no-oracle property.

---

## Exercise 6 (advanced) — Bus or off: the replica decision, demonstrated

**Statement.** Demonstrate, with two server processes, the silent-miss failure of the default in-memory bus behind a load balancer — then implement the shared-bus fix and the off-switch, and write the decision memo.

**Requirements.**

1. Start two processes of a board server (ports 8001 and 8002). Client A opens `listen` against 8001. A mutation arrives on 8002. Assert client A's stream stays silent (the default bus can't cross processes) and the mutation itself succeeds — the quiet failure.
2. Implement `FileSubscriptionBus` — a bus backed by a shared file or directory (poll-based; no external services): `publish` appends an event line, `subscribe` registers a listener fed by a reader task. Wire it into both replicas with `MCPServer(subscriptions=bus)`. Re-run the scenario: client A now receives the event.
3. `MEMO.md`: the operator's decision between shared-bus and `subscriptions=False`, including the billing angle (an open stream "is a request that never finishes") and when each wins.

**Acceptance criteria.**

- Scenario 1's assertion captures the exact failure mode the docs describe ("the call succeeds, and the stream stays silent").
- Scenario 2 demonstrates cross-process delivery with your bus; the bus implements exactly the two Protocol methods and adds no protocol behavior of its own.
- The memo recommends one option per deployment shape: single replica, replicas-with-events, replicas-without-events.

**Hints.**

- Two ports = two processes = two in-memory buses; alternate the client's target URL to emulate round-robin.
- The lesson's §9.3 bus skeleton is the shape; swap Redis for a file to stay dependency-free. Listeners "are synchronous, must not raise, and run on the server's event loop" — your reader task must respect that.
