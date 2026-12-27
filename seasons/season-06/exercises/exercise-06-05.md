# Season 06 — Exercise 06-05: Multi-Agent Tool Use

**Lesson:** `seasons/season-06/lessons/06-05-multi-agent-tool-use.md`
**Lab:** `labs/season-06/lab-06-05-shared-servers-and-scope-isolation.ipynb`
**Est. total time:** 5–6 hours · **Stack:** Python 3.12, asyncio, httpx, pydantic v2, pytest, the shared FleetSimulator. Offline.

---

## Exercise 1: The pool and the four-token partition (90 min)

**Statement:** Build the `TeamPool` on the Season 05 bridge pattern: one transport per server, per-agent bounded queues, the round-robin drain, the shared tool-list cache, and the `_meta` construction from the **caller's token** (the pool resolves identity; agents never write `_meta`). Issue the four tokens (supervisor: ∅; diagnostics: `fleet:read`; remediation: read+write; reporting: `fleet:read`) and prove the partition on the shared simulator: the remediation restart executes; the same call from diagnostics and reporting fails at the fleet's own scope check; the supervisor cannot even form the call (no tools, no scopes).

**Expected deliverable:** `src/pool.py` + `tests/test_pool.py`.

**Acceptance criteria:**
- Exactly one fleet write across the whole scenario — counted from the **simulator's** records, with `identities_for("restart_service") == ["remediation"]`.
- The scope failures' messages name the missing scope (the fleet's own gate, not the pool's pre-check).
- The `_meta` identity test: an agent's submitted args containing a forged `sender`/`scopes` field never reaches the wire (the pool overwrites from the token).

**Hints:**
- The simulator is shared state with one `.calls` list — the assertion surface is global.
- The pool's `call(agent, server, tool, args)` signature *forbids* passing scopes: identity is a resolution, not a parameter.

**Estimated time:** 90 minutes.

---

## Exercise 2: The collision rule, proven (45 min)

**Statement:** Script the collision: two servers, each exposing a tool named `status`. Merge them naively (one registry key) and demonstrate the failure — a call resolves to whichever server registered second, and the audit cannot name the server. Then implement the team namespace: `linuxops.status` and `monitoring.status` (prefixes from the **roster**, never `serverInfo.name`), and assert: both tools addressable, a call records its server, and the roster is the naming authority (a self-declared duplicate `serverInfo.name` does not collide).

**Expected deliverable:** `tests/test_namespace.py`.

**Acceptance criteria:**
- The naive merge's failure is demonstrated (documented: which server won, and why the audit is ambiguous).
- The prefixed namespace resolves both, and the audit names the server for every call.

**Hints:**
- The spec's guidance (verified 2026-12-27): aggregating clients **SHOULD** disambiguate; `serverInfo.name` is **not** guaranteed unique. The roster is the fix.

**Estimated time:** 45 minutes.

---

## Exercise 3: The visibility filter and the aggregate limiter (90 min)

**Statement:** Build the per-agent views: scope-class filtering at registry build (the write tool never enters the read-only agents' prompts). Measure the context savings: four views' tool-array token costs against the full list (the lab's ~15% claim, verified on your fixture). Then the two-bucket limiter: per-agent buckets plus the **aggregate** bucket at the pool, with round-robin fairness. Script (a) the polite herd — four agents each under their own cap but summing past the aggregate; assert the pool's typed `AggregateBudgetExceeded` fires *before* the fleet's limiter; (b) the starve test — a burst from diagnostics does not starve the approved remediation call (the round-robin interleaves).

**Expected deliverable:** `src/views.py` + `tests/test_limiter.py`.

**Acceptance criteria:**
- The visibility measurement is a printed table (view → tokens), with the write-schema cost shown as the delta.
- The aggregate breach is an *audited event* (the ledger's `rate_events`), not a silent 429.
- The fairness assertion: under a diagnostics burst, the remediation call's latency is bounded (the interleaving is visible in the call order).

**Hints:**
- The visibility filter is also a token saving — measure both facts in one table.
- The aggregate cap is the fleet's contract with itself: derive it from the simulator's configured limit.

**Estimated time:** 90 minutes.

---

## Exercise 4: The identity cross-check (30 min)

**Statement:** Run the incident scenario and pull both records for the one fleet write: the team's chain (`pool/call:linuxops.restart_service`, agent=remediation) and the fleet's own audit (identity=remediation, scopes=[read, write], args digest). Assert they agree on identity and digest — the two-record doctrine's floor. Then corrupt one (a scripted team-chain edit) and assert the eval's disagreement check fires (the security event from 06-09, met early).

**Expected deliverable:** `tests/test_two_records.py`.

**Acceptance criteria:**
- Agreement holds on the clean run; the corruption is detected by the digest comparison.

**Hints:**
- The digests are join keys — the comparison is one line per record pair.

**Estimated time:** 30 minutes.

---

## Exercise 5: The list-churn discipline (45 min)

**Statement:** Implement the shared cache with version tags: one subscription per server; `tools/list_changed` invalidates wholesale and re-lists **once**; each agent's view carries the version it was built from; each request is tagged with the current version. Script a mid-incident tool addition (the monitoring server gains a tool) and assert: one re-list round-trip (not four), the version tags bump, the diagnostics agent's next payload includes the new tool, and the view/operating-list mismatch is *detectable* (a v3 view operating against v4 is flagged, not latent).

**Expected deliverable:** `tests/test_churn.py`.

**Acceptance criteria:**
- The re-list count is exactly one per change (the simulator's request log proves it).
- The version-mismatch detection fires on the scripted stale-view case.

**Hints:**
- Invalidate wholesale, never patch — patching is how caches drift.

**Estimated time:** 45 minutes.
