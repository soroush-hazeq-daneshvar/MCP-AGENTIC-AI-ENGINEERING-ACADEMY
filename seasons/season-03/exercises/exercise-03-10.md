# Season 03 — Exercise 03-10: Concurrency, State, and Database Integration

**Lesson:** `seasons/season-03/lessons/03-10-concurrency-state-database-integration.md`
**Est. total time:** 5–6.5 hours
**Stack:** Python 3.12, `mcp` 2.4.0, stdlib `sqlite3`, anyio, pytest. PostgreSQL via container is optional (Exercise 6). No paid APIs.

Record the pinned version in your `pyproject.toml` / `requirements.txt` and in
a `README.md`, per the Season 03 lab rules.

---

## Exercise 1: Lifespan + pool + transactional tools (60–75 min)

**Statement.** Build the `db_server.py` from §9.1 of the lesson: a typed
lifespan owning a SQLite pool, one transactional `async def` tool
(`promote`), and one `def` tool (`list_deployments`). Then prove the
discipline with tests.

**Starter sketch:**

```python
@dataclass
class SQLitePool:
    path: str
    size: int = 4

    async def checkout(self) -> sqlite3.Connection: ...
    async def checkin(self, conn: sqlite3.Connection) -> None:
        if conn.in_transaction:
            conn.rollback()   # rollback-on-return: the pool's invariant
        ...

@asynccontextmanager
async def app_lifespan(server: MCPServer):
    pool = SQLitePool("ops.db")
    await pool.startup()
    try:
        yield AppContext(pool=pool)
    finally:
        await pool.shutdown()
```

**Acceptance criteria:**

1. The lifespan is provably once-around-the-server: a module-level counter
   increments in startup; run 10 concurrent in-process `call_tool`s and the
   counter reads 1. (The docs: "It runs once, around the whole life of the
   server, not per request.")
2. `promote` commits: after a successful call, `list_deployments` sees the
   row with `status='live'`.
3. `promote` rolls back on failure: inject a failing statement (e.g. a
   `FOREIGN KEY` violation or a `CHECK` constraint) and assert no partial
   row survives.
4. `promote` rolls back on *cancellation*: cancel the client task mid-call
   (`anyio.move_on_after`), then assert (a) no row was inserted, and (b) the
   checkout was returned — the pool's idle count is back to its starting
   size.
5. `list_deployments` (plain `def`) never blocks the loop: run it
   concurrently with a subscription stream or another async tool and assert
   both complete (a `def` tool "runs on a worker thread").
6. `checkin` refuses to return a connection with an open transaction: a test
   that checks out, begins, and checks in without commit asserts the pool
   rolled it back (`conn.in_transaction` is `False` after checkin).

**Hints.** Use `isolation_level=None` (autocommit) so `BEGIN IMMEDIATE` /
`commit` / `rollback` are explicit in your code. For the cancellation test,
make `promote` await something slow between statements (e.g.
`await anyio.sleep(1)` after the insert) so the cancel lands mid-transaction.
In-process `Client(mcp)` is fine for all of this.

---

## Exercise 2: Server-minted handles — the resumable export (45–60 min)

**Statement.** Implement the `start_export` / `poll_export` handle pair from
§9.2, then harden it: ownership, expiry, bounds, and the
indistinguishable-miss rule.

**Acceptance criteria:**

1. `start_export` returns an opaque id: 16+ bytes of `secrets.token_urlsafe`,
   no sequential or decodable component.
2. `poll_export` with a valid, owned, unexpired handle returns status.
3. `poll_export` with an unknown id raises `ToolError` (the model can read it
   and call `start_export` again) — assert `is_error=True` and the message.
4. Ownership: two different principals (simulate with a `principal` attribute
   on the request context or a resolver) each start an export; A cannot poll
   B's handle, and the error message is *byte-identical* to the unknown-id
   error (no enumeration oracle).
5. Expiry: set TTL to 1 second in a test; sleep; poll returns the
   expired-message tool error and the registry entry is gone.
6. Bounds: with `MAX_LIVE=3`, the fourth `start_export` raises the capacity
   tool error.
7. A test documents the multi-replica gap: with an in-process registry, a
   second server object cannot see the first server's handles. Write a
   `test_registry_is_per_process` that demonstrates the miss, and a comment
   naming the production fix (a DB table or Redis keyed by handle id).

**Hints.** The canonical protocol precedent is the tasks extension's
`taskId` (Season 02): `CreateTaskResult` hands back a handle; `tasks/get` /
`tasks/update` / `tasks/cancel` carry it. The Python SDK does not implement
the tasks extension yet, so the pattern is yours to build. Identity: use a
`Resolve`-injected principal or an attribute you set on the request context —
never `ctx.headers` ("client-supplied input... never an identity").

---

## Exercise 3: Two workers, one fleet — `requestState` and the bus (60–75 min)

**Statement.** Reproduce the deploy page's two multi-replica failures and fix
them: MRTR `requestState` across workers, and change notifications across
replicas.

**Part A — requestState across workers:**

1. Build an `MCPServer` with a tool that uses `Resolve(...)` with an
   `Elicit(...)` resolver (per the docs: "A tool whose parameters use
   `Resolve(...)` is a multi-round-trip tool, and the SDK mints and seals its
   `request_state` for it").
2. Simulate two workers: two server objects in one process, each with its
   own default `requestState` key (the default is `os.urandom(32)` per
   construction). Drive the MRTR round so round 1 lands on server A and the
   retry lands on server B (two clients, or a routing stub).
3. Assert the documented frozen client error: `-32602` with
   `"Invalid or expired requestState"` and `data.reason
   == "invalid_request_state"`.
4. Fix: both servers get `RequestStateSecurity(keys=[SAME_KEY])` — assert
   the retry now succeeds.
5. Break it the second way: give the two servers *different names* with
   shared keys; assert the retry fails again (the audience claim), and
   capture the server log line that says `audience` (vs `unknown key`).
6. Fix properly: same name, or `RequestStateSecurity(keys=[...],
   audience="billing")`.

**Part B — notifications across replicas:**

7. Two `MCPServer` objects, one `InMemorySubscriptionBus` handed to both
   (the docs: "Two servers holding one `InMemorySubscriptionBus` already
   behave this way: open a listen stream on one, `edit_note` on the other,
   and the stream hears about it").
8. A client listens on server A; a tool on server B publishes
   `ctx.notify_resource_updated(uri)`; assert the event arrives on A's
   stream.
9. Write the `SubscriptionBus` Protocol stub (two methods: `publish`,
   `subscribe`) and a Redis-shaped sketch class with a comment block citing
   the constraint: "Streams are **not** resumable and events are **not**
   replayed."

**Hints.** The frozen error is the diagnostic: the client cannot tell
expired/tampered/sibling-worker apart, but the server log names the real
cause in one `WARNING`. For Part A step 2, the simplest faithful simulation
is two `Client(server_a)` / `Client(server_b)` connections and a manual
retry: capture the `request_state` from round 1's result and re-send the
call with it against server B.

---

## Exercise 4: DEBUG — the loop-blocker, the checkout leak, the trusted handle (45–60 min)

**Debugging exercise.** The following server has five bugs, each violating a
documented rule from the lesson. Reproduce, explain (quoting the rule), fix.

```python
mcp = MCPServer("OpsDB")

POOL: list[sqlite3.Connection] = []          # Bug 1: module-level pool, no lifespan

@mcp.tool()
async def get_status(service: str, ctx: Context) -> dict:
    conn = POOL[0]
    row = conn.execute(                       # Bug 2: blocking call on the loop
        "SELECT status FROM services WHERE name=?", (service,)).fetchone()
    return dict(row) if row else {}

@mcp.tool()
async def deploy(service: str, version: str, ctx: Context) -> str:
    conn = POOL[0]
    conn.execute("BEGIN IMMEDIATE")
    conn.execute("INSERT INTO deployments(service, version) VALUES(?, ?)",
                 (service, version))
    if version.startswith("x-"):
        raise ValueError("bad version")       # Bug 3: no rollback, no checkin
    conn.commit()
    return "deployed"                          # Bug 4: checkout never returned even on success path? (check)

@mcp.tool()
async def resume(session_id: str, ctx: Context) -> str:
    state = SESSIONS[session_id]               # Bug 5: trusted handle, KeyError crash
    return f"resuming {state}"
```

**Acceptance criteria (per bug):**

1. **Bug 1** — quote the lifespan docs ("Most real servers hold something
   for their whole life... That's what the lifespan is for") and the v2 note
   that the lifespan runs once and is shared; move the pool into a typed
   lifespan with startup/shutdown.
2. **Bug 2** — demonstrate the stall: run `get_status` concurrently with a
   subscription stream and show the stream starves; fix with
   `await anyio.to_thread.run_sync(...)` (or make the tool a plain `def`,
   which runs on a worker thread).
3. **Bug 3** — show the abandoned transaction: after the `ValueError`, the
   connection still has `in_transaction` true and the next `BEGIN IMMEDIATE`
   on the shared connection misbehaves; fix with `except BaseException:
   rollback; raise` + a `finally` checkin (03-09's rule: the cancellation
   must keep travelling).
4. **Bug 4** — audit the success path: the checkout is never returned on
   *any* path; after N calls the pool is empty and calls hang on checkout.
   Fix with `finally: await pool.checkin(conn)`.
5. **Bug 5** — a `KeyError` here is a *crash*: the client gets the sanitized
   `Error executing tool resume` and the model learns nothing (03-09). Fix
   with an ownership+existence check and a `ToolError` naming the recovery
   ("call start_provision to begin a new session"); add expiry while you are
   there.

**Hints.** Bugs 2–4 are all the same lesson: the checkout/transaction
lifecycle must hold on *every* exit path. Bug 5 is §4.4's "untrusted on the
way in."

---

## Exercise 5: DESIGN — the state plan for a provisioning service (45–60 min)

**Design exercise.** You are building `provision-tenant`, a multi-step
service: create the tenant record, call a vendor API (slow, 30–90 s), create
a billing account, emit a welcome resource. Clients are agents that may
retry, vanish mid-flow, or arrive at a different replica on the next call.
Write the state plan (markdown, in your repo) and implement its skeleton.

**Required decisions, each with a justification citing the lesson or docs:**

1. Which state is **per-call** (e.g. the vendor quote, the operator's
   approval) → `Resolve(...)` dependencies; show one annotated signature.
2. Which state is **server-lifetime** (DB pool, vendor HTTP client) →
   lifespan; show the `AppContext` dataclass.
3. Which state is **cross-call** (the in-flight provisioning) → a
   server-minted handle; specify: field name in the tool schema, storage
   (DB table with columns), TTL, ownership check, and the tool-error
   messages for miss/expired/wrong-owner.
4. Which state is **cross-round** (an MRTR confirmation inside one call) →
   `requestState`; specify the fleet configuration (shared keys, name or
   audience) and why the default per-process key fails at two replicas.
5. **Idempotency**: the vendor API charges money. Specify the idempotency
   key mechanism (who mints it, where it is stored, the
   `INSERT ... ON CONFLICT DO NOTHING` guard) and what happens when a client
   retries a timed-out `provision_tenant`.
6. **Transactions**: which steps are inside one transaction and which are
   not (the vendor call must not hold a transaction open for 90 s — quote
   the lesson's "slow work outside the transaction" rule).
7. **Notifications**: a UI wants to see progress; specify whether
   `report_progress`, a subscription event, or both, and the cross-replica
   bus requirement.

**Acceptance criteria:**

1. Every decision names the state's home (lifespan / resolver / handle /
   requestState / DB) and cites at least one doc sentence.
2. The handle spec includes all four properties (opaque, ownership, TTL,
   bounds) and the indistinguishable-miss rule.
3. The idempotency section states, in one sentence each, what the client
   sees after: (a) a successful call, (b) a timed-out call whose work
   completed, (c) a retried call after (b).
4. A skeleton implementation compiles and its tests cover: handle
   validation, the ON CONFLICT no-op, and rollback-on-cancellation.

**Hints.** The lesson's §8 decision diagram is the map. For (b)/(c): the
retry reads the existing row by idempotency key and reports the original
outcome — "the second execution becomes a no-op that reports the original
outcome."

---

## Exercise 6: Bonus — the PostgreSQL integration slice (advanced, 45–60 min)

**Statement.** Swap the lab pool for PostgreSQL via container and prove the
checkout contract survives the swap.

**Acceptance criteria:**

1. A `docker compose.yml` (or `podman run`) starts PostgreSQL; a
   `conftest.py` fixture creates the schema and tears it down.
2. The pool becomes a real async pool (e.g. `psycopg`'s connection pool or
   an equivalent); the lifespan still owns it; checkouts still happen in
   handler bodies with `finally` returns.
3. Exercise 1's tests pass unchanged against PostgreSQL (the discipline is
   the contract — that is the point).
4. One PostgreSQL-specific test: two concurrent `promote` calls on the same
   service serialize correctly (`SELECT ... FOR UPDATE` or a unique
   constraint), where SQLite's database-level lock hid the race.
5. A rollback-on-cancellation test: cancel mid-transaction; assert the next
   checkout sees no partial row (the pool's discard/rollback-on-return).

**Hints.** Keep the SQLite lab as the default test path (offline-first,
minimum hardware) and mark this exercise's tests so they run only when the
container is up (`pytest -m postgres`). The lesson's SQLite/PostgreSQL table
is your migration checklist.
