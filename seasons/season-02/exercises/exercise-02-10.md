# Season 02 — Exercise 02-10: Progress, Cancellation, and Tasks

**Lesson:** `seasons/season-02/lessons/02-10-progress-cancellation-pagination-tasks.md`
**Est. total time:** 4–5.5 hours
**Stack:** Python 3.12, pydantic v2, pytest — no MCP SDK (raw JSON-RPC only)

---

## Exercise 1: Progress pump (35 min)

Implement `ProgressPump` (Progress spec, rev `2026-07-28`).

**Starter code:**

```python
class ProgressPump:
    def __init__(self, token: str | int, sink: list[dict], min_interval_s: float = 0.05):
        ...

    async def report(self, progress: float, total: float | None = None,
                     message: str | None = None) -> None:
        ...
```

**Requirements:**

- `progress` MUST increase with each *emitted* notification — reject (raise) any
  non-increasing value.
- Rate limit: frames closer than `min_interval_s` are dropped silently.
- Emit `{"jsonrpc": "2.0", "method": "notifications/progress", "params":
  {"progressToken": token, "progress": ..., ["total": ...], ["message": ...]}}`.
- `close()` makes all further `report()` calls no-ops (MUST stop after completion).

**Acceptance criteria:**

- 10 rapid reports (0.1..1.0, 1 ms apart, interval 50 ms) emit ≤ 2 frames, all
  strictly increasing.
- A report of `0.5` after `0.7` raises `ValueError` (monotonicity MUST).
- After `close()`, `report(0.9)` appends nothing.
- Float progress/total (0.2/1.0) round-trips exactly.

**Hint:** track `_last_value` for monotonicity and `_last` timestamp for rate
limiting separately — a dropped frame must still not allow a later *lower* value.

---

## Exercise 2: Cancellation watcher + drop-the-response (45 min)

Implement the stdio-side cancellation machinery (Cancellation spec, rev `2026-07-28`).

**Requirements:**

- `handle_notification({"requestId": 42, "reason": "..."})`: registered, running →
  `task.cancel()` + mark cancelled; unknown or already done → **silently ignore**
  (server MAY ignore; invalid cancellations SHOULD be ignored).
- The dispatcher: if the work task completes *after* cancellation was recorded
  (the race), the response is dropped (client SHOULD ignore late responses
  anyway — the server SHOULD NOT send it).
- Log the reason (both parties SHOULD log cancellation reasons for debugging) to a
  test-inspectable list, not to the protocol stream.

**Acceptance criteria (pytest-asyncio):**

1. Cancel a sleeping task → the work task is cancelled within ~50 ms and no
   response dict is produced.
2. Cancel an unknown id → no exception, no state change.
3. Cancel an already-completed id → ignored; the original response was already sent.
4. **Race**: start work that finishes in 10 ms; send cancellation at 5 ms; assert
   either (a) no response (cancel won) or (b) response present and cancellation
   arrived after completion (ignore-won) — both outcomes are spec-legal; the test
   must accept exactly these two and reject a "response + cancelled-while-running"
   combination.
5. The reason string lands in the log list.

---

## Exercise 3: Task store — status machine, TTL, auth binding (50 min)

Implement `TaskStore` per the concepts inherited from the `2025-11-25` design
(status machine, TTL, pollInterval, security rules) — the store behind the
`io.modelcontextprotocol/tasks` extension.

**Starter code:**

```python
class TaskStatus(StrEnum): ...

TERMINAL: set[TaskStatus]
VALID: dict[TaskStatus, set[TaskStatus]]   # transition table

class Task: ...      # taskId (secrets.token_urlsafe), status, timestamps, ttl,
                     # pollInterval, principal, result
class TaskStore: ... # create / get / sweep / transition
```

**Requirements:**

- IDs from `secrets.token_urlsafe(16)` (MUST be unguessable when tasks are not
  bound to an auth context).
- Transitions validated against the table: `working` → `input_required` |
  terminal; `input_required` → `working` | terminal; terminal → **nothing**
  (raise `IllegalTransition`).
- `get(task_id, principal)`: returns `None` for unknown, **expired** (TTL elapsed —
  MAY delete regardless of status), or **foreign principal** (MUST reject tasks
  outside the requestor's authorization context when binding exists).
- `sweep()` removes expired tasks.
- Snapshots expose `taskId`, `status`, `createdAt`, `lastUpdatedAt`, `ttl`
  (remaining, ≥ 0), `pollInterval`, optional `statusMessage`.

**Acceptance criteria:**

- Legal transition chain `working → input_required → working → completed` succeeds.
- `completed → failed` raises; `cancelled → working` raises.
- Expired task: `get` returns `None`; `sweep()` removes it.
- Task created with `principal="alice"`: `get(..., "bob")` → `None`;
  `get(..., "alice")` → task.
- `lastUpdatedAt` changes on every transition.

---

## Exercise 4 (Debugging): The haunted task server (50 min)

The server below has **five** bugs. Expose each with a failing test, then fix.

```python
async def tools_call(self, message: dict) -> dict:
    work = asyncio.create_task(self._run_job(message["id"]))
    self._running[message["id"]] = work
    result = await work                      # bug zone A
    return {"jsonrpc": "2.0", "id": message["id"], "result": result}

async def _run_job(self, rid: int) -> dict:
    task = self._store.create(ttl_ms=10_000, principal=None)     # bug B
    pump = ProgressPump(token=rid, sink=self._stdout)
    for i in range(100):
        await asyncio.sleep(0.01)
        await pump.report(i, total=100)      # bug zone C
    task.transition(TaskStatus.COMPLETED)
    self._store._tasks[task.task_id].status = TaskStatus.WORKING  # bug D
    return {"resultType": "complete", "task": task.snapshot()}

async def on_cancelled(self, params: dict) -> None:
    rid = params["requestId"]
    task = self._running.pop(rid, None)
    if task is None:
        raise JsonRpcError(-32602, "unknown request")            # bug E
    task.cancel()
```

**Bugs:**

1. **A — no cancellation response-drop:** `tools_call` answers even when the request
   was cancelled while running (SHOULD NOT send a response; the race branch is
   missing).
2. **B — no principal binding:** the store is auth-aware but the tool path passes
   `principal=None` (task IDs become the only guard; with an available auth context
   the tasks MUST be bound to it).
3. **C — off-by-one + never-closed pump:** `report(i, ...)` starts at 0 — `progress`
   MUST increase with each notification (0 after nothing is the first violation);
   and the pump is never closed, so progress could continue after completion (MUST
   stop).
4. **D — post-terminal mutation:** after transitioning to `completed` (terminal),
   the code pokes `status = WORKING` directly — terminal states MUST NOT transition
   (bypassing the state machine makes the illegal transition invisible).
5. **E — loud unknown-id error:** raising `-32602` from a *notification* handler
   violates fire-and-forget (invalid cancellation notifications SHOULD be ignored;
   notifications have no response edge).

**Acceptance criteria:** five red tests → five green; each fix annotated with its
spec sentence (rev `2026-07-28` Cancellation / Progress, plus the tasks status rules).

**Hint for bug C:** the first legal `progress` value is anything greater than the
initial "no value" sentinel — emit `i + 1` (or track a sentinel), and close the pump
in a `finally:`.

---

## Exercise 5 (Design): handle or immediate result? (30 min)

For each `tools/call`, decide **immediate result**, **task handle** (with
`pollInterval`/TTL choices), or **handle + progress on the originating request**.
Justify each in ≤3 sentences citing the decision criteria (expensive computations,
batch processing, external job APIs, bounded-fast operations; task costs: store,
polling, TTL discipline):

1. `get_metrics(host, range)` — a Prometheus query, ~300 ms.
2. `rebuild_search_index()` — reindexes 8 GB, 12 minutes, observable step count.
3. `restart_pod(namespace, pod)` — one kubectl call, ~2 s.
4. `migrate_database(from, to)` — runs a Kubernetes Job you already track, 45
   minutes, pauses at a destructive step for confirmation.
5. `validate_manifest(file)` — schema validation, ~50 ms.

**Acceptance criteria:** a table with verdicts and parameters; #1/#3/#5 immediate
with a one-line rationale each; #2 handle + progress (explain how both compose on
one request); #4 handle with an `input_required` checkpoint — describe the
`tasks/update` confirmation step (2026-07-28 redesign) and how it maps onto the
Kubernetes Job you already have.

---

## Exercise 6 (Advanced): end-to-end long-running tool (60 min)

Wire everything: server + client, over an in-memory transport.

**Server requirements:**

- `extensions` capability advertises `{"io.modelcontextprotocol/tasks": {}}` in
  `server/discover` results.
- `batch_redeploy {services: [...]}`: creates a task (TTL 10 min, pollInterval
  250 ms), returns an **unsolicited** handle, runs the "rollout" (sleep 20 ms per
  service) in the background, streams `notifications/progress` with the request's
  `progressToken` (if any) as `(i+1)/n`, transitions to `completed` with a result
  payload.
- `tasks/get {taskId}` returns snapshots; foreign-principal and expired lookups →
  `-32602`.
- `notifications/cancelled {requestId}` cancels the rollout; the task transitions to
  `cancelled`; no response is sent for the cancelled request; the pump closes.
- A client that did **not** advertise the extension gets an immediate result
  instead of a handle (fallback).

**Client requirements:**

- Sends `clientCapabilities` including `"extensions":
  {"io.modelcontextprotocol/tasks": {}}` and a `progressToken` on the call.
- Records progress frames; asserts monotonic values and that no frame arrives after
  the terminal snapshot (MUST stop after completion).
- Polls with jitter (`random.uniform(0, 0.25) * pollInterval`); stops at a terminal
  status; enforces `max_polls`.
- On cancel: sends `notifications/cancelled`, then verifies the task reaches
  `cancelled` via polling (a cancelled task stays cancelled even if work finishes).

**Acceptance criteria:** pytest-asyncio end-to-end tests for (a) happy path with 4
progress frames and a completed task, (b) cancellation mid-run, (c) extension-less
client fallback, (d) foreign `tasks/get` rejection, (e) no progress after terminal.
Keep the whole suite under 2 s of wall time (use tiny sleeps).
