# Exercise 05-04 — Tool Selection and Task Decomposition

**Linked lesson:** [05-04-tool-selection-and-task-decomposition.md](../lessons/05-04-tool-selection-and-task-decomposition.md)  
**Estimated total time:** 4–5 hours  
**Prerequisites:** Lessons 05-01..05-03; the Season 02 lesson 02-05 (tool definitions); the Season 01 lesson 01-06 (the semaphore governor); Python 3.12 with `pydantic` (v2) and `pytest`. All exercises run **offline** — the fleet bridge is simulated by a fake bridge with the verified result shape.

---

## Exercise 05-04-1 — Descriptions that select: the fleet envelope

**Statement:** Author the three fleet tool declarations (`service_status`, `host_metrics`, `parse_log_file`) from Example 1 of the lesson — each description carrying purpose, neighbor boundary ("do NOT use ... use X instead"), and argument contracts — plus the pydantic args models and the JSON Schemas. Then a sync test in the spirit of Season 01-14's exercise: for each tool, `ArgsModel.model_json_schema()` and the hand-written schema agree on property names, types, `required`, and `enum`/bounds (ignoring pydantic-added keys like `title`).

**Starter code:**

```python
from pydantic import BaseModel, Field


class HostMetricsArgs(BaseModel):
    host: str = Field(description="The hostname, e.g. 'host-7'")
    metric: str = Field(default="cpu",
                        description="Which metric: 'cpu', 'memory', or 'disk'")


# ToolDecl for host_metrics: description must name its TWO confusable
# neighbors (service_status for state questions, parse_log_file for causes).
```

**Acceptance criteria:**
- Every description contains an explicit when-not-to-use clause naming at least one *specific* neighbor tool — and the neighbor's own description reciprocates (the both-sides rule).
- The sync test passes for all three tools and *fails loudly* when you deliberately drift one bound (change `le=500` to `le=400` in the model, watch the test go red, revert).
- A comment on `max_lines` states why the bound is a security control and not just tidiness (the injection flood, 04-05).

**Hints:**
- Write the confusion table first: service_status ↔ host_metrics ↔ parse_log_file, and for each pair, which direction each description must warn about.
- The deliberate-drift step is the real deliverable: a sync test you have *seen fail* is a test you trust.

**Estimated time:** 35 minutes.

---

## Exercise 05-04-2 — Debugging: the fan-out that lied about order

**Statement:** The batch runner below executes a batched response's three `tool_calls` concurrently (governed), but appends results in *completion* order. Symptom: the model attributes host-7's CPU reading to host-9 and concludes wrongly. Reproduce with a scripted bridge whose handlers complete at different simulated speeds, diagnose the defect, fix it (proposal-order append), and assert the fix.

**Starter code:**

```python
class BuggyBatch:
    def __init__(self, executor: Executor, max_inflight: int = 4) -> None:
        self._executor = executor
        self._sem = asyncio.Semaphore(max_inflight)

    async def run_batch(self, calls: list[tuple[str, dict]],
                        messages: list[dict]) -> None:
        async def one(name: str, args: dict, call_id_ref: list[int]):
            async with self._sem:
                result = await self._executor.execute(name, args)
            call_id_ref[0] += 1                     # id assigned at completion!
            shaped = observer.shape(name, call_id_ref[0], result)
            messages.append({"role": "tool", "content": shaped,
                             "tool_name": name})    # appended at completion!
        await asyncio.gather(*(one(n, a, [0]) for n, a in calls))
```

**Tasks:**
1. Name both defects: completion-order appends and the call id assigned at completion (provenance marks no longer match the order the model reads).
2. Fix: gather the *results* (proposal order is the input order of `asyncio.gather`), then append in a second loop with ids assigned at append time.
3. The reproducing test: a fake bridge with three handlers — the third resolves first (use small `asyncio.sleep` values or an injected event loop clock) — asserting the *messages* order is proposal order regardless.
4. State in a comment why completion order is not merely cosmetic: which model bookkeeping breaks (the `tool_name`-attributed result read), citing the lesson's §7.

**Acceptance criteria:**
- The test fails before the fix (completion order) and passes after (proposal order) — keep both assertions in the test's history via a comment showing the pre-fix output order.
- Call ids are strictly increasing in the appended history and match proposal positions (1, 2, 3).
- The governor still bounds concurrency: with `max_inflight=2` and three calls, at most two execute simultaneously (assert via a counter in the fake handlers).

**Hints:**
- `asyncio.gather` preserves input order in its result list — that single property is the fix; the second loop does the appending.
- The concurrency assertion is easiest with a mutable counter incremented on entry and decremented on exit of each fake handler; assert `max_seen <= max_inflight`.

**Estimated time:** 45 minutes.

---

## Exercise 05-04-3 — Design: the envelope-trimming policy

**Statement:** Design the per-task envelope policy for three standing tasks: (a) "diagnose the slow checkout" (needs `service_status`, `host_metrics`, `parse_log_file`); (b) "summarize last night's incidents" (needs `search_incidents` only); (c) "run the monthly access review" (needs `list_hosts`, `top_hosts`, `search_incidents`). For each: the trimmed tool set, the token arithmetic (estimate schema tokens per tool from description + parameter schema lengths; state the per-request and per-run savings at an expected iteration count), and the *under-selection risk* — what the task loses if you trimmed wrong, and how you would detect it (the transcript's calls-per-run rate, unknown-tool signals, ungrounded-answer flags).

**Expected deliverable:** `docs/envelope-trimming-policy.md` with a table per task, the arithmetic shown, and a short section on the default when a task is *not* on the list (full envelope? refuse? prompt the operator?).

**Acceptance criteria:**
- The arithmetic is explicit: schema tokens per tool × tools in envelope × expected iterations, with the savings stated against the full envelope — numbers, not "it saves tokens".
- Each task names its top under-selection risk concretely (e.g., task (b) trimmed without `parse_log_file` cannot ground "incidents clustered after the 03:00 deploy" claims in log evidence).
- The default-policy section takes a position and defends it (the academy's lean: unknown task → full envelope + a transcript flag, because under-selection is the more dangerous failure mode).
- A maintenance rule: who may edit the task list, and what review the edit triggers (the registry-fingerprint discipline, applied to the policy).

**Hints:**
- Measure, do not guess: serialize one tool's entry with `json.dumps` and count characters; tokens ≈ chars/4 as the Season 01-11 heuristic — show the division.
- The under-selection risk section is where this exercise connects to 05-04 §4.3: trimming trades selection focus against reachability; the policy is where you *choose* and record the trade.

**Estimated time:** 45 minutes.

---

## Exercise 05-04-4 — The generalized repair loop, driven offline

**Statement:** Wire the full repair cycle from Example 2 of the lesson into the 05-03 `AgentLoop`: a script that (1) calls `parse_log_file` with `max_lines: 99999` → `invalid_arguments` refusal with the specific pydantic message; (2) calls with `path: "var/log/app.log"` (relative) → refusal from the path-prefix validator (add a pydantic `field_validator` requiring the `/var/log/` prefix); (3) calls correctly → success; (4) stops → typed finish. Assert at every stage: the refusal *contents* (field and constraint named), the streak's rise and reset, and that the whole cycle stayed inside one iteration each.

**Starter code:**

```python
class ParseLogArgs(BaseModel):
    path: str = Field(description="Absolute path under /var/log/")
    max_lines: int = Field(default=50, ge=1, le=500)

    @field_validator("path")
    @classmethod
    def under_var_log(cls, v: str) -> str:
        ...
```

**Acceptance criteria:**
- Refusal 2's message names the violated *policy*, not just the type ("path must be under /var/log/") — the model's correction depends on it.
- The streak: 1 after refusal 1, 2 after refusal 2, **0** after the success, and the run terminates `GOAL_ACHIEVED` with three action records in the transcript.
- A negative test: four consecutive bad-arg calls terminate with `FAILURE_THRESHOLD` at iteration 3 — the repair loop is bounded, and the bound is asserted.
- The success record's `args_digest` differs from both refusal records' — and the two refusal records share *their* digest only if the arguments were identical (they are not: different fields were wrong).

**Hints:**
- The `field_validator` is the least-privilege scoping rule from Season 01-14 §12 — this exercise is where it earns its place in the repair loop.
- Check the digests assertion carefully: refusal 1 and refusal 2 have different args, therefore different digests; only *identical* repeated calls share a digest (that is the 05-03 diagnosis signal).

**Estimated time:** 45 minutes.

---

## Exercise 05-04-5 — Advanced: the fleet executor, assembled

**Statement:** Assemble the full fleet path from Example 3: `make_fleet_executor` completed (bridge handlers for the three fleet tools, per-request `_meta` on every `tools/call`, `isError` normalization into `tool_failed` with the server's actionable text preserved), the `GovernedBatch` with a configurable `max_inflight`, and the startup registry-fingerprint check from 04-05 (`catalog_fingerprint` over your `FLEET_TOOLS`, persisted hash, alert-on-drift). Drive it all offline: a fake bridge implementing the Season 02 result shape, a batched three-tool fan-out, one fleet-side `isError` refusal flowing into the repair loop, and a fingerprint test that detects a description drift.

**Acceptance criteria:**
- Every outgoing bridge call carries `_meta = {protocolVersion, clientCapabilities, clientInfo}` — assert it on the recorded fake-bridge calls.
- The `isError` result surfaces as `tool_failed` whose content *contains the server's actionable text* (e.g., "fail over first with promote_replica") — the model's correction path must not lose the fleet's hint.
- The governor test: 6 batched calls, `max_inflight=2` — the fake bridge's concurrency counter never exceeds 2, and the results list is in proposal order.
- The fingerprint test: mutate one description → the computed fingerprint differs from the persisted one → the startup check raises with the drifted tool's name if you implement per-tool hashes (recommended: per-tool digest + a catalog digest).

**Hints:**
- Per-tool digests make the drift alert *actionable* ("which tool changed") — the catalog digest alone only says "something changed". Hash `name + description + parameters` canonicalized.
- The fake bridge is 20 lines and the season's most reused fixture — record calls into a list, return from a dict of responders, and put it in your test utilities file for 05-05.

**Estimated time:** 60 minutes.
