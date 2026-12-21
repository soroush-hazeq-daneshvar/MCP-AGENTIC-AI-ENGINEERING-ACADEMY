# Chapter 03-10: Concurrency, State, and Database Integration

```
Chapter:      03-10
Title:        Concurrency, State, and Database Integration — Stateless Servers, Handles, Lifespans, Pools, Transactions
Est. time:    5–7 hours
Prerequisites: Season 01 (asyncio engineering 01-06 — never block the loop; SQLite/PostgreSQL basics), Season 02 (statelessness SEP-2567 02-04/02-11; tasks extension 02-10), Season 03 chapters 03-01..03-09
Lesson file:  seasons/season-03/lessons/03-10-concurrency-state-database-integration.md
Exercises:    seasons/season-03/exercises/exercise-03-10.md
Quiz:         assessments/season-03/quizzes/quiz-03-10.md
SDK pin:      Python mcp 2.4.0 (PyPI) — `uv add "mcp[cli]"`; Python 3.12, pydantic v2, sqlite3 (stdlib), anyio; PostgreSQL via container for the production path
Spec revision: 2026-07-28 (primary; 2025-11-25 interop)
```

## 1. Chapter Introduction

Season 02's most consequential design decision — the `2026-07-28`
statelessness rule (SEP-2567) — was a wire-level fact: no `Mcp-Session-Id`,
no GET stream, every request self-contained. This chapter is what that rule
*costs* and what it *buys* once you build real servers on an SDK.

What it buys is operational: "For a client speaking the `2026-07-28`
protocol, no [session]. A modern request is one self-contained POST: no
`initialize` handshake before it, no `Mcp-Session-Id` on the response,
nothing for a second request to come back *to*. Route it to any worker"
([docs/run/deploy.md]). Any replica, round-robin, no stickiness.

What it costs is every place you were quietly storing state in "the
connection": the shopping cart keyed by session, the in-progress wizard, the
per-user cache. The `2026-07-28` answer is a three-way split this chapter
teaches in full:

1. **Process state** — build it once in the **lifespan** and share it across
   every request: "The lifespan runs **once**. It is entered when the server
   starts (before the first request) and exited when the server stops. Every
   request in between shares the same `AppContext`"
   ([docs/handlers/lifespan.md]).
2. **Shared-infrastructure state** — databases, caches, pub/sub buses; the
   thing every replica can see. This chapter's database half: SQLite
   (stdlib, offline) as the lab default, PostgreSQL via container as the
   production path, connection pools, and transaction discipline inside tools.
3. **Client-carried state** — server-minted **handles** passed as tool
   arguments or sealed in `requestState`: the SEP-2567 pattern the tasks
   extension made canonical (a `taskId` is just a handle the server minted),
   and the one place where "stateless" still means *state somewhere* —
   either sealed into an HMAC-protected token or stored server-side behind
   an opaque ID.

And underneath all three: the Season 01 `01-06` concurrency rules — never
block the event loop, `def` tools run on worker threads, `async def` tools
own the loop — now applied to database calls.

> **Doc sources for this chapter** (local corpus, downloaded 2026-12-21):
> `py/docs_handlers_lifespan.md`, `py/docs_handlers_dependencies.md`,
> `py/docs_handlers_context.md`, `py/docs_run_deploy.md`,
> `py/docs_run_asgi.md`, `py/docs_whats-new.md`. Every SDK claim below is
> quoted or paraphrased from those files.

## 2. Learning Objectives

After completing this chapter you can:

1. State the `2026-07-28` statelessness rule and its load-balancer
   consequence (any worker, no stickiness), and explain why
   `stateless_http=True` is a *legacy-only* knob that the modern path never
   reads.
2. Build a typed **lifespan**: an `@asynccontextmanager` that receives the
   server and yields one object, startup before the `yield`, shutdown in
   the `finally`, reached from handlers as
   `ctx.request_context.lifespan_context` with `Context[AppContext]` typing
   — and know the v2 change: the Streamable HTTP lifespan runs **once**,
   shared by every session and request.
3. Use **dependencies** (`Annotated[T, Resolve(fn)]`) for per-call values
   the model must not invent — parameters filled by your own functions,
   invisible to the input schema, each resolver run at most once per call —
   and know why a database pool belongs in the lifespan, not a resolver.
4. Design **server-minted handles** for cross-call state (SEP-2567's
   pattern): opaque IDs stored server-side (or sealed in `requestState`),
   passed back as tool arguments — the tasks extension's `taskId` as the
   canonical example — and explain why handles are untrusted input.
5. Build DB-backed tools on **SQLite** (stdlib, offline) with a connection
   pool owned by the lifespan, and name the PostgreSQL-via-container
   production path and what changes (pool sizing, `RETURNING`, advisory
   locks).
6. Apply transaction discipline inside tools: explicit `BEGIN`/`COMMIT`,
   `ROLLBACK` on any exception, checkouts returned in a `finally`, and
   idempotency keys for tools that must survive client retries.
7. Apply the 01-06 rules to DB access: `async def` tools never call blocking
   drivers on the loop (`await anyio.to_thread.run_sync(...)` or an async
   driver); plain `def` tools already run on a worker thread.
8. Configure multi-replica state correctly: `RequestStateSecurity(keys=[...])`
   **and** the same server name (the audience claim) for MRTR across
   workers, and a shared `SubscriptionBus` for change notifications across
   replicas.

## 3. Prerequisites

- **Season 01**: asyncio engineering (`01-06`) — the never-block-the-loop
  rules, thread offloading, cancellation-safe cleanup; SQL basics.
- **Season 02**: the `2026-07-28` lifecycle and statelessness (SEP-2567)
  from `02-04`/`02-11`; the tasks extension (`02-10`) — the canonical
  handle pattern.
- **Season 03**: chapters 03-01..03-09; especially 03-09's cancellation
  discipline (transactions meet cancellation here) and 03-08's client
  patterns.
- Python 3.12, `mcp` 2.4.0, stdlib `sqlite3`, anyio. PostgreSQL optional
  (container). No paid APIs; everything runs offline on a laptop.

## 4. Theory: Detailed Explanation

### 4.1 The statelessness rule, restated for SDK authors

From the deploy page's worker table: a `2026-07-28` client has **no session**
("`Mcp-Session-Id` is never set") and the load balancer must do **nothing**
("Any worker serves any request"). Legacy clients (`2025-11-25` and earlier)
keep sessions held in one worker's memory and need sticky sessions — unless
`stateless_http=True`, which removes the session at the cost of "the
server-to-client back-channel (sampling, push elicitation, `roots/list`) and
resumability."

The trap the docs defuse: "`stateless_http=True` looks like it should be [the
2026 mode], but the transport routes on the `MCP-Protocol-Version` request
header, hands a modern request to the modern handler, and **returns**. The
line that reads `stateless_http` comes *after* that return... `stateless_http`
is a knob for the **legacy** leg only, and the modern path is sessionless by
construction." You do not configure modern statelessness; you *design for*
it.

Design-for-it means answering, for every piece of state your server touches:
*where does it live?* The three answers — process (lifespan), shared
infrastructure (DB/cache/bus), client-carried (handles) — are the rest of
this chapter.

### 4.2 The lifespan: process state, built once

"Most real servers hold something for their whole life: a database pool, an
HTTP client, a loaded model. You don't want to build it on every call, and
you do want to close it cleanly. That's what the **lifespan** is for"
([docs/handlers/lifespan.md]).

The shape: "A lifespan is an `@asynccontextmanager` that receives the server
and `yield`s **one object**. Whatever you yield is available to every
handler for as long as the server runs." Read it bottom-up:

- "Code before the `yield` is startup. The `finally` after it is shutdown."
- "It runs once, around the whole life of the server, not per request."
- Inside a tool, the yielded object is `ctx.request_context.lifespan_context`.
- The wiring is one constructor argument: `MCPServer("Bookshop",
  lifespan=app_lifespan)`.
- The annotation `ctx: Context[AppContext]` makes the access fully typed:
  "`.db` autocompletes; `.dbb` is an error before you ever run the server."
  A bare `Context` types `lifespan_context` as `dict[str, Any]`.
- "There is always a lifespan. If you don't pass one, the SDK's default
  yields an empty `dict`, so `ctx.request_context.lifespan_context` is `{}`,
  never `None`."

The v2 behavioral change is load-bearing for pools: "The streamable HTTP
lifespan runs **once**, at startup, and its state is shared by every session
and request. In v1 it ran once per session, and once per request under
`stateless_http=True`. Pools and caches built in a lifespan get dramatically
cheaper; anything that acquired a per-connection resource there belongs in
the handler body now" ([docs/whats-new.md]). If you are porting a v1 server
that opened a DB connection per session in the lifespan, that connection
now wants to be a *pool* in the lifespan with *checkouts* in handler bodies.

What the model sees: nothing. "A `Context` parameter... the SDK injects it
and it never reaches the input schema" — the lifespan is "your server's
business."

### 4.3 Dependencies: per-call state the model must not supply

Where the lifespan is *server-lifetime* state, **dependencies** are *per-call*
state: "A tool's arguments come from the model. Some values never should: a
price looked up from your records, a confirmation only a person can give,
anything the model could get wrong by inventing it" ([docs/handlers/
dependencies.md]).

The mechanism: wrap the parameter's type in `Annotated[...]` and add
`Resolve(fn)`:

```python
async def reserve_book(title: str,
                       stock: Annotated[Stock, Resolve(check_stock)]) -> str:
    ...
```

- `check_stock` is "a plain function the SDK runs before `reserve_book`,
  whose return value becomes the `stock` argument." Its own parameters
  resolve exactly like a tool's: "another `Resolve(...)`, the tool's own
  arguments by name, or the `Context`."
- "A resolved parameter is invisible to the model and cannot be supplied by
  a client" — the input schema shows only `title`; "a client that sends a
  `stock` value anyway is ignored."
- The graph runs each resolver "at most once per call, no matter how many
  declare it"; "Bad graphs fail at registration with `InvalidSignature`,
  not mid-call."
- Resolvers can ask the user: return `Elicit(message, Model)` and the SDK
  runs the elicitation machinery for you (MRTR on `2026-07-28`, a live
  request on legacy). Unwrapped annotations abort on decline;
  `ElicitationResult[T]` lets the tool branch. `Sample(...)` and
  `ListRoots()` ask the client instead (deprecated capabilities, carried by
  MRTR on modern connections).

The boundary rule the docs state explicitly: "*Once per call* means exactly
that: the next `tools/call` runs `check_stock` again. A resource that should
outlive a request — a database pool, an HTTP client — belongs in
**Lifespan**, and a resolver can reach it through
`ctx.request_context.lifespan_context`." Dependencies are for *values*;
the lifespan is for *resources*.

One security note that belongs in any state chapter: "On HTTP transports
the `Context` includes `ctx.headers`. Headers are **client-supplied input**,
like any tool argument: fine for a locale or a feature flag, never an
identity."

### 4.4 Server-minted handles: cross-call state without sessions

When state must span *calls* — a multi-step export, a shopping cart, a
long-running job — and there is no session to hang it on, the SEP-2567
answer is: **the server mints an opaque handle, stores the state behind it,
and the client passes the handle back as a tool argument.** The protocol's
own canonical instance is the tasks extension (Season 02, `02-10`): a
`tools/call` materialized as a task returns a `CreateTaskResult` whose
`taskId` is exactly such a handle, and every later `tasks/get` /
`tasks/update` / `tasks/cancel` carries it. (Note the Python SDK's status:
"`2026-07-28` moves tasks out of the core protocol and into an official
extension (SEP-2663), which this SDK does not implement yet"
([docs/whats-new.md]) — so in Python you build the *pattern* yourself; the
rmcp SDK ships a `TaskManager` for it, per 03-07.)

The design rules for handles, each with a reason:

- **Opaque.** A random ID (`secrets.token_urlsafe`), never a sequence number
  and never encoded state. Guessable handles are an access-control bug.
- **Untrusted on the way in.** A handle arriving in `arguments` is
  client-supplied input: validate it against your registry, check ownership
  (which principal minted it), and answer a miss with a tool error the model
  can read ("unknown or expired export id — call `start_export` again").
- **Expiry and bounds.** A TTL and a max-live-handles cap; a stateless fleet
  cannot rely on "the client will close it."
- **Multi-replica reality.** If the handle's state lives in a worker's
  memory, only that worker can serve it — stickiness you didn't want. Put
  handle state in the shared store (a DB table is the lab default), or seal
  it into the token.

The sealed variant is **`requestState`** — MRTR's cross-round state: "the
client holds an opaque `request_state` token the server minted. On the
retry the server has to open that token again" ([docs/run/deploy.md]). The
default key is "one the server generated with `os.urandom(32)` at
construction time" — per process, which is exactly wrong for a fleet:
"Let that retry reach worker B. B tries to unseal a token it did not mint,
cannot, and refuses the whole round" with the frozen client error
`-32602 "Invalid or expired requestState"`. The fix has two halves, both
required: "**`keys=[...]`** is the half everyone finds... The server's
**name** is the half almost nobody finds" — the sealed token carries the
server's `name` as an audience claim, so per-instance names
(`MCPServer(f"billing-{POD}")`) break cross-instance retries even with
shared keys. "Same keys, same name." For explicit fleets:
`RequestStateSecurity(keys=[...], audience="billing")`.

### 4.5 DB-backed tools: SQLite in the lab, PostgreSQL in production

**The lab default is stdlib `sqlite3`** — offline, zero-install, and a
surprisingly faithful stand-in for the production discipline (transactions,
pools, checkouts). Two SQLite facts shape the design:

- **One connection per transaction** is the sane unit: SQLite serializes
  writers at the database level, so a small pool of connections with
  `BEGIN IMMEDIATE` for writes behaves like a real pool under contention.
- **Blocking calls**: `sqlite3` is a synchronous driver. The 01-06 rules
  apply without exception — see §4.7.

**The production path is PostgreSQL via container** (`docker run
postgres` / your platform's equivalent; no paid services). What changes
from the SQLite lab, and what doesn't:

| Concern | SQLite (lab) | PostgreSQL (production) |
|---|---|---|
| Driver | stdlib `sqlite3` (sync) | async driver (e.g. `psycopg`/`asyncpg`) or sync via threads |
| Pool | small, in-lifespan, lock-guarded | real pool with min/max, health checks, `pool_pre_ping`-style liveness |
| Writes | `BEGIN IMMEDIATE` (DB-level lock) | row locks, `SELECT ... FOR UPDATE`, advisory locks |
| Upserts | `INSERT OR IGNORE` / `ON CONFLICT` | `INSERT ... ON CONFLICT DO UPDATE ... RETURNING` |
| Ident/concurrency | single writer | MVCC; watch for deadlock retries |
| Deployment | a file next to the server | a container/service the server reaches over the network |

The *discipline* — checkout, transaction, commit/rollback, return the
checkout — is identical in both, which is the point of doing it in SQLite
first.

### 4.6 Transactions inside tools

A tool that mutates the database is a transaction boundary, and 03-09's
cancellation rules apply *inside* it:

1. **Checkout in the handler, not the lifespan.** The lifespan owns the
   pool; the handler owns a checkout, and returns it in a `finally` — the
   same pattern as 03-09's cleanup, because cancellation is one of the ways
   a handler ends.
2. **Explicit transactions.** `BEGIN` (or the driver's transaction API),
   work, `COMMIT`; on *any* exception, `ROLLBACK` — then decide whether the
   failure is a tool error (model-fixable) or a protocol error, per 03-09.
3. **Rollback on cancellation.** A cancelled handler unwinds through the
   `finally`; if the checkout is returned mid-transaction, the driver must
   roll back (SQLite: `conn.rollback()` on a connection with an open
   transaction; PostgreSQL drivers: the pool's discard/rollback-on-return).
   Never return a connection to the pool with an open transaction.
4. **Idempotency keys for retryable mutations.** Because "the tool may
   finish anyway" after a client timeout (03-09), a mutation that must
   survive a retry takes a client-supplied or server-minted key and does
   `INSERT ... ON CONFLICT DO NOTHING` first: the second execution becomes
   a no-op that reports the original outcome.
5. **Keep transactions short.** A transaction held across an LLM call, an
   elicitation round, or a slow upstream is a lock held against every other
   replica. Do slow work outside the transaction; commit the small thing.

### 4.7 Async DB access without blocking the loop

The 01-06 rules, applied to drivers:

- **Plain `def` tools already run on a worker thread** — "Sync functions run
  on a worker thread. A `def` tool (or resource, prompt, or resolver) no
  longer blocks the event loop" ([docs/whats-new.md]). A stdlib `sqlite3`
  tool written as `def` is correct by construction. The trade: "its body no
  longer runs *on the event-loop thread*, which matters to thread-affine
  code" — and cancellation is cooperative only (03-09's
  `check_cancelled()`).
- **`async def` tools must not call sync drivers directly.** Wrap the
  blocking call: `await anyio.to_thread.run_sync(conn.execute, sql, params)`
  — or use an async driver end-to-end. One blocking `conn.execute()` on the
  loop stalls *every* concurrent handler, subscription stream, and
  notification dispatch on that worker.
- **Cancellation reaches `async def` tools at their next `await`** — which
  is exactly the offload point. A thread-offloaded DB call that gets
  cancelled leaves the thread running to completion (threads cannot be
  interrupted); the checkout-return `finally` still runs, and the driver's
  rollback-on-return covers the orphaned transaction. Design for "the call
  finished, the result was discarded."
- **One connection per concurrent transaction.** The pool exists because
  two concurrent tools cannot share one SQLite connection mid-transaction;
  size the pool to your real concurrency (a handful for a lab, measured for
  production).

## 5. Fundamental Concepts

- **The statelessness rule** — `2026-07-28` requests are self-contained; any
  worker can serve any request; `stateless_http` is legacy-only.
- **The lifespan** — server-lifetime state, built once, shared by every
  session and request (v2), typed via `Context[AppContext]`.
- **Dependencies (`Resolve`)** — per-call values the model cannot supply or
  invent; each resolver runs at most once per call; resources belong in the
  lifespan, not resolvers.
- **Server-minted handles** — opaque, expiring, ownership-checked IDs for
  cross-call state; the tasks extension's `taskId` is the canonical case.
- **`requestState`** — MRTR's sealed cross-round state; HMAC-protected,
  audience-bound, per-process keys by default (a fleet must share keys
  *and* the server name).
- **The pool/checkout/transaction triad** — lifespan owns the pool, handler
  owns the checkout (`finally`), transaction commits or rolls back on every
  exit path.
- **Idempotency keys** — mutations that survive client retries.
- **The 01-06 rule, DB edition** — `def` tools are off-loop by design;
  `async def` tools offload sync drivers or use async ones.

## 6. Technical Architecture

Where each kind of state lives in a stateless fleet:

```
                       ┌──────────────────────────────────────────┐
                       │            2026-07-28 request            │
                       │  (self-contained POST; any worker serves) │
                       └───────────────┬──────────────────────────┘
                                       ▼
   ┌─────────────────────────── one worker ────────────────────────────┐
   │  handler ──▶ Resolve(...) resolvers   (per-call values)            │
   │      │                                                             │
   │      ├──▶ ctx.request_context.lifespan_context                     │
   │      │      └── AppContext: DB pool, HTTP client, config            │
   │      │              (built once; shared by every request)          │
   │      │                                                             │
   │      ├──▶ handle registry: opaque ids → state rows                 │
   │      │      (cross-call state; lives in the shared store)           │
   │      │                                                             │
   │      └──▶ RequestStateCodec: sealed requestState                   │
   │             (cross-ROUND state; HMAC key shared fleet-wide         │
   │              + same server name / audience claim)                   │
   └─────────────────────────────────────────────────────────────────────┘
                                       │
                                       ▼
              shared infrastructure: SQLite file (lab) / PostgreSQL
              (production) / SubscriptionBus backend (Redis, NATS, ...)
```

The transaction slice inside one handler:

```
 tool body                       pool (lifespan)            database
 ─────────                       ────────────────            ────────
 checkout = pool.get() ───────▶ pop idle connection
 try:
   BEGIN ─────────────────────────────────────────────────▶ txn open
   ... statements ...
   COMMIT ───────────────────────────────────────────────▶ durable
 except anything (incl. cancellation):
   ROLLBACK ─────────────────────────────────────────────▶ discarded
 finally:
   pool.put(conn) ◀──────────── return checkout
                 (rollback-on-return guards an abandoned txn)
```

## 7. Internal Execution Details

- **The lifespan is entered once, before the first request** — "It is entered
  when the server starts (before the first request) and exited when the
  server stops. Every request in between shares the same `AppContext`." The
  docs prove it with a `connected` flag: `False` before the server starts,
  `True` while running, `False` after the `finally`.
- **No `lifespan=` still yields an object** — the default is an empty
  `dict` (`{}`, never `None`), which is why a bare `Context` types
  `lifespan_context` as `dict[str, Any]`.
- **Resolver graphs are analyzed at registration.** "The SDK analyses the
  graph when the tool is registered, not when it is called. A parameter it
  can't classify... and a cycle of resolvers both raise `InvalidSignature`
  at startup" — bad wiring fails before a client ever connects.
- **Resolved parameters are enforced server-side.** "A parameter the model
  cannot supply is a parameter the model cannot get wrong... a client that
  sends a `stock` value anyway is ignored."
- **The default `requestState` key is per-process** — `os.urandom(32)` at
  construction; four workers are four keys. The client error is frozen
  (`-32602 "Invalid or expired requestState"` with
  `data.reason: "invalid_request_state"`); the real cause (unknown key vs
  audience) is one `WARNING` in the server log.
- **A `Resolve(...)` tool is an MRTR tool.** "A tool whose parameters use
  `Resolve(...)` is a multi-round-trip tool, and the SDK mints and seals its
  `request_state` for it. Same default key, same failure across workers,
  same fix" — the deploy page's checklist applies to dependency-using tools
  even if you never typed `InputRequiredResult`.
- **Change notifications cross replicas through one shared `SubscriptionBus`.**
  "Whatever bus you give a server is the one every publish goes into and
  every open stream listens on... Across real processes, the SDK ships no
  bus that can help you. `SubscriptionBus` is a two-method `Protocol`
  (`publish` and `subscribe`) that you implement over your own pub/sub
  backend." Streams are not resumable and events are not replayed.
- **Sync handlers run on worker threads** — so a `def` tool's `sqlite3`
  calls never touch the loop; an `async def` tool's sync calls must be
  offloaded explicitly.

## 8. Diagrams

**The three homes for state (decision diagram):**

```
 piece of state
      │
 ├─ outlives the server process? ──no──▶ per-call? ──yes──▶ Resolve(...) dependency
 │        (pool, client, config)                    (price, stock, approval)
 ▼
 needs to span calls (not rounds)?
      │                                   │yes
      │no                                 ▼
      ▼                        server-minted handle (opaque id,
 sealed requestState               state in shared store, TTL,
 (MRTR cross-round;                 ownership check on the way in)
  HMAC + audience)                          │
      │                                     └─ the tasks extension's taskId
      ▼                                      is the canonical instance
 shared infrastructure: DB / cache / bus
```

**Lifespan timeline (v2: once, shared):**

```
 process start ──▶ enter lifespan ──▶ [startup: connect pool, load config]
                        │ yield AppContext(pool=..., http=...)
   request 1 ──────────┼────────▶ handler: ctx.request_context.lifespan_context.pool
   request 2 ──────────┼────────▶ handler: same object, same pool
   request N ──────────┼────────▶ handler: same
 process stop ──▶ finally ──▶ [shutdown: close pool] ──▶ exit
 (v1 note: on streamable HTTP v1 this ran per session; v2 runs it once —
  per-connection resources moved into handler bodies)
```

**Handle lifecycle (cross-call state, stateless fleet):**

```
 client                          server (any replica)           shared store
 ─────                           ─────────────────────           ────────────
 start_export(dataset=...) ───▶ mint handle id (token_urlsafe)
                                 INSERT exports(id, owner, state, expires_at)
   ◀── result: "export id X" ────
 ...later, maybe another replica...
 poll_export(export_id=X) ─────▶ validate: exists? owner? unexpired?
                                 ├── miss → ToolError (model can retry start_export)
                                 └── hit ──▶ read/advance state ──▶ result
```

## 9. Code Examples

### 9.1 The lifespan with a SQLite pool, and a transactional tool

The full pattern: typed lifespan, pool with checkouts, transaction with
commit/rollback, checkout returned in a `finally` — plus a `def`-tool
variant showing the worker-thread path.

```python
"""db_server.py — lifespan-owned pool + transactional tools (SQLite lab)."""
from __future__ import annotations

import sqlite3
from contextlib import asynccontextmanager
from dataclasses import dataclass
from typing import Annotated, Any

import anyio
from mcp import Context
from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError


@dataclass
class SQLitePool:
    """A minimal pool: idle connections behind a lock. Production swaps in
    PostgreSQL and a real pool library; the checkout contract is identical."""
    path: str
    size: int = 4
    _idle: list[sqlite3.Connection] | None = None
    _lock: anyio.Lock = anyio.Lock()

    def _new_conn(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.path, isolation_level=None)  # autocommit;
        conn.row_factory = sqlite3.Row                            # we BEGIN ourselves
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA foreign_keys=ON")
        return conn

    async def startup(self) -> None:
        self._idle = [self._new_conn() for _ in range(self.size)]

    async def shutdown(self) -> None:
        assert self._idle is not None
        for conn in self._idle:
            conn.close()
        self._idle = None

    async def checkout(self) -> sqlite3.Connection:
        async with self._lock:
            assert self._idle is not None
            return self._idle.pop() if self._idle else self._new_conn()

    async def checkin(self, conn: sqlite3.Connection) -> None:
        # Rollback-on-return: a cancelled handler may abandon a transaction.
        if conn.in_transaction:
            conn.rollback()
        async with self._lock:
            assert self._idle is not None
            self._idle.append(conn)


@dataclass
class AppContext:
    pool: SQLitePool


@asynccontextmanager
async def app_lifespan(server: MCPServer):
    # Startup: before the yield. Runs once, shared by every request (v2).
    pool = SQLitePool("ops.db")
    await pool.startup()
    with pool._new_conn() as conn:            # schema migration at startup
        conn.execute("""CREATE TABLE IF NOT EXISTS deployments (
            id INTEGER PRIMARY KEY,
            service TEXT NOT NULL, version TEXT NOT NULL,
            status TEXT NOT NULL)""")
    try:
        yield AppContext(pool=pool)
    finally:
        # Shutdown: after the yield, however the server stops.
        await pool.shutdown()


mcp = MCPServer("OpsDB", lifespan=app_lifespan)


@mcp.tool()
async def promote(service: str, version: str, ctx: Context[AppContext]) -> str:
    """Promote a service to a version. Transactional; safe under cancellation."""
    pool = ctx.request_context.lifespan_context.pool
    conn = await pool.checkout()
    try:
        await anyio.to_thread.run_sync(          # 01-06: never block the loop
            lambda: conn.execute("BEGIN IMMEDIATE"))
        await anyio.to_thread.run_sync(
            lambda: conn.execute(
                "INSERT INTO deployments(service, version, status) "
                "VALUES(?, ?, 'promoting')", (service, version)))
        await anyio.to_thread.run_sync(
            lambda: conn.execute("UPDATE deployments SET status='live' "
                                 "WHERE service=? AND version=?",
                                 (service, version)))
        await anyio.to_thread.run_sync(conn.commit)
    except BaseException:                        # includes cancellation
        await anyio.to_thread.run_sync(conn.rollback)
        raise                                    # let it keep travelling (03-09)
    finally:
        await pool.checkin(conn)
    return f"promoted {service} to {version}"


@mcp.tool()
def list_deployments(service: str, ctx: Context[AppContext]) -> list[dict[str, Any]]:
    """List deployments. Plain def: runs on a worker thread, sqlite3 is fine."""
    conn = ctx.request_context.lifespan_context.pool._new_conn()
    try:
        rows = conn.execute(
            "SELECT id, service, version, status FROM deployments "
            "WHERE service=? ORDER BY id DESC LIMIT 50", (service,)).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()
```

Two deliberate choices: `isolation_level=None` (autocommit) so the tool owns
`BEGIN`/`COMMIT` explicitly — the commit/rollback discipline is visible in
the code, not hidden in driver magic — and the `except BaseException` +
`raise` pair, which rolls back on cancellation *and* lets the cancellation
keep travelling (03-09's rule).

### 9.2 Server-minted handles: a resumable export

The SEP-2567 pattern as a tool pair: `start_export` mints an opaque handle
whose state lives in the shared store; `poll_export` validates ownership and
expiry on the way in.

```python
"""handles.py — cross-call state as opaque, expiring, owned handles."""
from __future__ import annotations

import secrets
from datetime import UTC, datetime, timedelta
from typing import Any

from mcp import Context
from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

mcp = MCPServer("Exporter")

# Lab: in-process registry. Production: a DB table or Redis keyed by the
# handle id, so ANY replica can serve poll_export (§4.4's multi-replica rule).
EXPORTS: dict[str, dict[str, Any]] = {}
TTL = timedelta(minutes=30)
MAX_LIVE = 1_000


def _owner(ctx: Context) -> str:
    # Identity comes from your authorization layer — never ctx.headers,
    # which are client-supplied input (dependencies docs' warning).
    return getattr(ctx.request_context, "principal", "anonymous")


@mcp.tool()
def start_export(dataset: str, ctx: Context) -> dict[str, str]:
    """Start a long export; returns an export_id handle to poll."""
    if len(EXPORTS) >= MAX_LIVE:
        raise ToolError("export capacity reached; retry shortly")
    export_id = secrets.token_urlsafe(16)        # opaque, unguessable
    EXPORTS[export_id] = {
        "owner": _owner(ctx),
        "dataset": dataset,
        "state": "running",
        "expires_at": datetime.now(UTC) + TTL,
    }
    return {"export_id": export_id}


@mcp.tool()
def poll_export(export_id: str, ctx: Context) -> dict[str, str]:
    """Poll an export started with start_export."""
    record = EXPORTS.get(export_id)
    if record is None:
        # A handle is untrusted input: a miss is a model-fixable tool error.
        raise ToolError(f"unknown or expired export id {export_id!r}; "
                        "call start_export to begin a new export")
    if record["owner"] != _owner(ctx):
        # Do not confirm existence to a non-owner: same message as a miss.
        raise ToolError(f"unknown or expired export id {export_id!r}; "
                        "call start_export to begin a new export")
    if datetime.now(UTC) >= record["expires_at"]:
        del EXPORTS[export_id]
        raise ToolError("export expired; call start_export to begin a new export")
    if record["state"] == "running":
        return {"status": "running"}
    return {"status": "complete", "dataset": record["dataset"]}
```

The canonical precedent: the tasks extension's `taskId` (Season 02) is this
exact pattern at protocol level — `CreateTaskResult` hands back a handle,
and `tasks/get`/`tasks/update`/`tasks/cancel` carry it. The Python SDK does
not implement the tasks extension yet (per the v2 docs), so the pattern is
yours to build; rmcp ships `TaskManager` for it (03-07).

### 9.3 Multi-replica: shared `requestState` keys and a `SubscriptionBus`

The deploy page's two checklists, as code. First, MRTR across workers —
"same keys, same name":

```python
"""replica_server.py — fleet-safe requestState + cross-replica notifications."""
import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from mcp import Context
from mcp.server import MCPServer
# Both names import from mcp.server.request_state (low-level Server docs):
from mcp.server.request_state import RequestStateSecurity

# One secret, minted once, handed to every instance (32+ bytes):
KEY = os.environ["MCP_REQUEST_STATE_KEY"].encode()

# The deploy page's fix has two halves. Same keys: every instance gets
# the same RequestStateSecurity(keys=[...]) — consult the deploy page's
# example for the exact wiring on your server class. Same name: the
# sealed token carries the server's name as an audience claim, so
# per-instance names (billing-pod-1, billing-pod-2) break cross-instance
# retries even with shared keys.
mcp = MCPServer("billing")        # same name on every instance
# If per-instance names are load-bearing for you, name the fleet instead:
#   RequestStateSecurity(keys=[KEY], audience="billing")
```

Second, change notifications across replicas — the two-method `Protocol`:

```python
from typing import Protocol

# The SDK's seam is the SubscriptionBus: a two-method Protocol (publish
# and subscribe) you implement over your own backend, then pass as
# MCPServer(subscriptions=...) — the verified kwarg from the deploy page.
# (The docs name the contract, not an import path; wire yours accordingly.)


class PubSubBackend(Protocol):
    """Your existing backend (Redis, NATS, whatever you already run)."""
    async def publish(self, event) -> None: ...
    def subscribe(self) -> AsyncIterator: ...


class RedisSubscriptionBus:
    """Sketch: fan publish() into the backend; subscribe() feeds the SDK's
    open listen streams, whatever server object (or process) they attach to."""
    def __init__(self, backend: PubSubBackend) -> None:
        self._backend = backend

    async def publish(self, event) -> None:
        await self._backend.publish(event)

    async def subscribe(self):
        async for event in self._backend.subscribe():
            yield event


bus = RedisSubscriptionBus(your_pubsub_backend())   # your existing pub/sub
billing = MCPServer("billing", subscriptions=bus)
```

The docs' constraints are the design brief: "Nothing about the fan-out cares
which server object a stream is attached to"; the in-memory bus "only spans
server objects inside one process, which makes it the model, not the
deployment"; and "Streams are **not** resumable and events are **not**
replayed. Losing a replica drops its streams; the clients re-listen and
re-fetch."

## 10. Practical Engineering Scenarios

1. **The ops database server.** The §9.1 pattern, productionized: swap
   `SQLitePool` for a PostgreSQL pool (container), keep the checkout/
   transaction/`finally` contract untouched — the lab discipline transfers
   line for line.
2. **The resumable wizard.** A multi-step "provision tenant" flow spans
   calls; sessions are gone; handles are the answer. `start_provision`
   mints one, `provision_status` polls it, and the state rows live in the
   DB so any replica serves any step.
3. **The fleet rollout.** Your two-replica deployment starts failing MRTR
   tools "exactly as often as your load balancer separates" the rounds.
   Diagnosis: the frozen `-32602 "Invalid or expired requestState"` plus a
   server log line (`unknown key` vs `audience`) tells you which half of
   the fix you missed — keys, name, or both.
4. **The chatty dashboard.** A UI subscribes to deployment changes; two
   replicas publish. Without a shared bus, half the events never arrive;
   with one, "a `ctx.notify_resource_updated(...)` published on a
   **different** replica has to reach" the stream — through the bus.
5. **The retryable refund.** 03-09's `refund_order` gains an idempotency
   key: `INSERT ... ON CONFLICT DO NOTHING` on `(order_id, idem_key)`
   first; the retry after a timeout becomes a no-op reporting the original
   outcome. The DB, not the client, owns once-ness.

## 11. Common Mistakes

- **Looking for a `stateless_http` switch on the modern path.** It "is a
  knob for the **legacy** leg only, and the modern path is sessionless by
  construction" — the modern work is *designing* for statelessness.
- **Building the pool per request (or per session).** v2 runs the lifespan
  once; per-request construction throws away the "dramatically cheaper"
  pools and adds connection storms.
- **Putting a pool in a resolver.** Resolvers are once-per-call; "a
  database pool, an HTTP client" belongs in the lifespan, reachable via
  `ctx.request_context.lifespan_context`.
- **Trusting a handle because the server minted it.** It comes back through
  client-controlled `arguments`: validate existence, ownership, and expiry
  every time; answer misses with a tool error.
- **Encoding state into the handle.** Opaque means opaque — a base64 JSON
  blob is a tampering and enumeration surface. Store state server-side, or
  seal it properly (HMAC, audience, TTL) as `requestState` does.
- **Sharing `RequestStateSecurity` keys but not the name.** The audience
  claim breaks cross-instance retries; "Same keys, *and* the same name."
- **Returning a connection with an open transaction.** Cancellation can
  unwind mid-transaction; rollback-on-return is the pool's invariant.
- **Calling sync drivers in `async def` tools.** One `conn.execute()` on the
  loop stalls every handler on that worker; offload or use `def` tools.
- **Holding a transaction across slow work.** An elicitation round or an
  upstream call inside `BEGIN...COMMIT` is a lock held against the fleet.
- **Deriving identity from `ctx.headers`.** "Headers are **client-supplied
  input**... never an identity."

## 12. Security Implications

- **Handles are capability tokens.** Opaque, unguessable (`secrets`), expiring,
  and ownership-checked; a miss and a wrong-owner get the *same* error so
  the registry cannot be enumerated through the difference.
- **`requestState` is untrusted input** — the client echoes it verbatim;
  the SDK seals and verifies it (HMAC, audience, per-round TTL), and the
  fleet must share keys *and* the name. A tampered token gets the frozen
  client error; the real reason stays in your log.
- **Resolved parameters close an attack surface the schema cannot**: "a
  parameter the model cannot supply is a parameter the model cannot get
  wrong" — prices, permissions, identities come from your functions, never
  from `arguments`.
- **Identity lives in your authorization layer**, not in headers, not in
  handle-adjacent metadata; the dependencies docs' warning is explicit.
- **Transactions are integrity controls**: rollback-on-any-exit prevents
  half-applied mutations from a cancelled or crashed handler; idempotency
  keys prevent double-application from a retried one. Both are security
  properties in a billing domain.
- **The default per-process `requestState` key is a single-instance
  assumption.** Behind a load balancer it is a correctness bug; in an
  adversarial reading, it is also a silent dependency on never scaling.
- **Shared buses carry only the four typed events** — "The bus carries four
  small typed events, never JSON-RPC... your bus cannot break the protocol;
  it can only move events between processes." Do not widen that channel.

## 13. Performance Considerations

- **Pool sizing is concurrency sizing.** Too small: checkouts queue behind
  the lock; too large: SQLite write contention or PostgreSQL connection
  limits. Measure, then set `size` to real handler concurrency.
- **The lifespan amortizes everything.** One pool, one HTTP client, one
  loaded model — "Pools and caches built in a lifespan get dramatically
  cheaper" versus per-session construction.
- **`BEGIN IMMEDIATE` up front** for SQLite writes avoids a wasted
  read-then-upgrade deadlock window mid-transaction.
- **WAL mode** (`PRAGMA journal_mode=WAL`) lets readers proceed during a
  write — the single biggest SQLite concurrency win, set once per
  connection at checkout creation.
- **Short transactions** keep row locks (PostgreSQL) or the write lock
  (SQLite) held briefly; slow work happens outside `BEGIN...COMMIT`.
- **Thread offload has a cost** — each `to_thread.run_sync` is a thread
  hop; batch statements inside one offloaded function rather than offloading
  per statement (the §9.1 lambdas are deliberately readable, not optimal —
  see the exercises).
- **Idempotency-key inserts** are one extra statement per mutation, and
  they convert retry storms into no-ops — the cheapest resilience money
  you will ever spend.

## 14. Engineering Trade-offs

- **Handles vs sealed state.** A handle + shared store costs a registry
  (table, TTL job) and one lookup per call, but scales across replicas and
  survives restarts. Sealed state (`requestState`-style) costs nothing at
  runtime but carries size limits, TTL discipline, and key management —
  and everything you seal is visible to the client (signed, not encrypted).
  Rule of thumb: small, short-lived, round-scoped → seal; anything bigger
  or user-visible → handle + store.
- **`def` vs `async def` for DB tools.** `def` gets free off-loop execution
  and cooperative-only cancellation; `async def` gets real cancellation at
  awaits and composes with anyio scopes, but must offload sync drivers.
  Cancellation fidelity (03-09) vs mechanical simplicity.
- **SQLite vs PostgreSQL for the lab.** SQLite proves the discipline
  (transactions, pools, rollback-on-return) with zero infrastructure; it
  cannot prove pool behavior under real contention, network failure, or
  MVCC. Do the lab in SQLite, run the integration suite against the
  container, keep the checkout contract identical.
- **Per-replica memory vs shared store for handles.** In-memory registries
  are fast and single-replica-only — stickiness you didn't ask for. The DB
  table costs a query and buys any-replica service.
- **The lifespan as DI container.** A typed `AppContext` is a poor man's
  dependency injection; it is also exactly enough for most servers. Teams
  that outgrow it reach for resolver graphs for *values* — the boundary
  rule (resources in lifespan, values in resolvers) keeps both honest.

## 15. Official References

All URLs accessed 2026-12-21. Local copies verified against the SDK doc
corpus downloaded the same day (Python SDK `mcp` 2.4.0 docs).

- Lifespan (typed context, once-around-the-server, v2 semantics):
  local `.../mcp-sdks/py/docs_handlers_lifespan.md`.
- Dependencies (`Resolve`, resolver graphs, `Elicit`, the lifespan
  boundary rule, the headers warning): local
  `.../mcp-sdks/py/docs_handlers_dependencies.md`.
- The Context (`request_context.lifespan_context`, `read_resource`,
  `ctx.headers`): local `.../mcp-sdks/py/docs_handlers_context.md`.
- Deploy & scale (workers table, `requestState` across workers, same keys
  + same name, `SubscriptionBus`): local
  `.../mcp-sdks/py/docs_run_deploy.md`.
- What's new in v2 (lifespan runs once; sync handlers on worker threads;
  tasks extension status in this SDK): local
  `.../mcp-sdks/py/docs_whats-new.md`.
- Python SDK repository: https://github.com/modelcontextprotocol/python-sdk
- MCP specification, rev `2026-07-28` (statelessness, SEP-2567):
  https://modelcontextprotocol.io/specification/2026-07-28
- MCP Tasks extension (SEP-2663 — the canonical handle pattern):
  https://modelcontextprotocol.io/extensions/tasks/overview
- SQLite WAL mode and concurrency:
  https://www.sqlite.org/wal.html
- PostgreSQL (production path, containerized):
  https://hub.docker.com/_/postgres
- anyio (`to_thread.run_sync`, shields, cancellation):
  https://anyio.readthedocs.io/

## 16. Practical Exercises

Work the exercises in `seasons/season-03/exercises/exercise-03-10.md`:

1. Build the lifespan + SQLite pool + transactional tools and prove
   rollback under cancellation.
2. Build the resumable-export handle pair with ownership and expiry.
3. Break and fix a two-worker deployment: shared `requestState` keys, the
   audience claim, and a cross-replica `SubscriptionBus`.
4. **Debug**: fix a server that blocks the loop, leaks checkouts, and
   trusts its handles.
5. **Design**: the state plan for a multi-step provisioning service —
   which state goes where, and why.

## 17. Knowledge Review

**Q1. What does the `2026-07-28` statelessness rule mean for a load
balancer, and what is `stateless_http=True` actually for?**
A1. A modern request is one self-contained POST — no `initialize`, no
`Mcp-Session-Id`, nothing for a second request to come back to — so any
worker behind a plain round-robin load balancer can serve any request; no
stickiness. `stateless_http=True` is a knob for the *legacy* leg only: the
transport routes on the `MCP-Protocol-Version` header and hands modern
requests to the modern handler *before* the line that reads the flag; it
removes sessions for 2025-era clients at the cost of the server-to-client
back-channel and resumability. The modern path is sessionless by
construction.

**Q2. Where does per-call, per-server, and cross-call state each belong?**
A2. Per-call values the model must not invent: a `Resolve(...)` dependency —
the SDK runs your resolver and injects the value, invisible to the input
schema, each resolver at most once per call. Server-lifetime resources (a
DB pool, an HTTP client): the lifespan — built before the `yield`, shared by
every request (v2 runs it once), closed in the `finally`. Cross-call state:
a server-minted opaque handle passed back as a tool argument (state in a
shared store), or — for MRTR's cross-*round* state — a sealed `requestState`
token. The boundary rule: "a database pool, an HTTP client belongs in
Lifespan"; resolvers are once-per-call.

**Q3. What two things must a multi-replica deployment share for MRTR
`requestState` to work, and why is the second one commonly missed?**
A3. The same keys (`RequestStateSecurity(keys=[...])`, at least 32 bytes,
minted once and handed to every instance) *and* the same server name — the
sealed token carries the server's `name` as an audience claim, checked
strictly on re-entry, so per-instance names (`billing-pod-1`) refuse every
cross-instance retry even with shared keys. The second is missed because two
instances built from the same code have the same name and never notice —
until someone "improves" observability with per-pod names. If per-instance
names are required, set an explicit fleet audience:
`RequestStateSecurity(keys=[...], audience="billing")`.

**Q4. Why is a server-minted handle untrusted input, and what four
properties must it have?**
A4. Because it returns through client-controlled `arguments` — anything the
client sends, it can also resend, alter, or invent. It must be opaque
(random, never a sequence or encoded state), ownership-checked (which
principal minted it), expiring (TTL; a stateless fleet cannot rely on
clients closing things), and bounded (a max-live cap). A miss and a
wrong-owner should produce the same tool error so the registry cannot be
enumerated. The canonical protocol instance is the tasks extension's
`taskId`.

**Q5. How do the 01-06 rules apply to a synchronous SQLite driver in an SDK
server?**
A5. Plain `def` tools already run on a worker thread, so stdlib `sqlite3`
calls never block the event loop by construction — the trade is
thread-affinity and cooperative-only cancellation (`check_cancelled()`).
`async def` tools must not call the sync driver directly: one blocking
`conn.execute()` on the loop stalls every concurrent handler and stream on
that worker — offload with `await anyio.to_thread.run_sync(...)` or use an
async driver. Cancellation lands at the next `await` (the offload point);
the thread runs to completion, so the checkout's `finally` plus
rollback-on-return must guard the abandoned transaction.

## 18. Chapter Examination

Take the chapter quiz: `assessments/season-03/quizzes/quiz-03-10.md` (10
questions: the statelessness rule and `stateless_http`'s real scope,
lifespan semantics and typing, the resolver/lifespan boundary, handle
design, `requestState` fleet configuration, pool/checkout/transaction
discipline, idempotency keys, sync-vs-async DB access). Then continue to
chapter 03-11: testing, debugging, the Inspector, and conformance — how you
prove everything this chapter built.
