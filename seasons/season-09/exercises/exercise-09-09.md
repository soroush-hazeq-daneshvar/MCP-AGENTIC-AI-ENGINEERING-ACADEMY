# Season 09 — Exercise 09-09: The Serving Path

**Lesson:** `seasons/season-09/lessons/09-09-the-serving-path.md`
**Lab:** `labs/season-09/lab-09-09-serving-path.ipynb`
**Est. total time:** 5–7 hours · **Stack:** Python 3.12, pydantic v2, pytest. Offline, deterministic — the two pins at the request, the graceful boundary by construction. The honest note: the serving is at lab scale — the forms transfer; the GPU scale remains the map, taught as doctrine.

---

## Exercise 1: The serving path's build (90 min)

**Statement:** The composed serving: the request's token → the namespace's read → the *two pins* (the adapter's and the base's, verified) → the composed forward (the delta applied) — the answer with the provenance's marks; the drift's honest fallback.

**Deliverables:**
1. `serving.py` — the `ServingPath` (the lesson's §9 code): the token's read, the two pins' verification, the composed pass (the base's `W1 + B·A` per the request), the provenance's marks (the base's version, the adapter's version, the fallback's flag), the fallback's record.
2. `test_serving.py` — the three:
   - **The healthy request:** the two pins verified, the composed prediction, the provenance's marks (the versions).
   - **The drift's fallback:** the adapter's pin's mismatch (the tampered B/A) — the fallback (the base alone), the refusal's record (both digests named), the *stated* degradation (never the silent mix).
   - **The namespace's predicate:** the tenant A's adapter never serves the tenant B's request (the composition's own seam).

**Assertions:**
- The fallback's record names *both* digests (the current and the pinned) — the operator's diagnosis from the record.
- The graceful boundary is *by construction* (the request's own resolution — the versions captured at the start; the swap's mid-flight never reaches the in-flight).

---

## Exercise 2: The hot-swap's drill (90 min)

**Statement:** The four phases — the gate's legs, the pin's registration, the graceful switch (the in-flight's boundary), the **rollback** (the rehearsed one-line, the battery re-run, the timings recorded) — and the *rejected* candidate's contrast.

**Deliverables:**
1. `hotswap.py` — the `HotSwap` (the four phases' orchestration, the timings' capture, the chain's entries).
2. `test_hotswap.py` — the two runs:
   - **The rejected candidate:** the new adapter passes the eval (+6%) and *fails* the battery's leg (the character's scenario — the over-ask's shift): the gate refuses, the pin never minted, the serving path untouched — the legs' records.
   - **The good candidate:** the legs green, the pin, the switch (the in-flight complete on the old — the boundary asserted), the new serving (the provenance's marks updated), the **rollback** (the previous pin's re-registration, the battery re-run green, the timings).

**Assertions:**
- The rejected candidate's refusal carries the *leg's* evidence (the battery's scenario — the character's check, named).
- The rollback's drill *ends* the swap (the game-day's form — the capability proven, the timings the receipt).
- The in-flight's boundary: the requests that started on the old artifact *finish* on the old (the versions' consistency by construction).

---

## Exercise 3: The serving queue (45 min)

**Statement:** The fairness at the inference: the tenants' requests, the SLA's shares, the bounded waits — the 08-07 arithmetic, serving's edition; the batching's form *cited* as the map.

**Deliverables:**
1. `serving_queue.py` — the queue (the 08-07 `FairnessQueue`'s reuse — the shares from the SLA's config) + the bounded wait's derivation (the serving's SLO).
2. `test_queue.py` — the burst's A/B at the inference (the steady tenant's requests not starved — the bounded wait within the derived SLO), and the map's honest note (the batching's form — the Punica-style — cited, never claimed).

**Assertions:**
- The serving's SLO is *derived* (the same arithmetic as the SLA's clause 1 — the inference's edition).
- The batching's placement is the map's form (the claim's honesty, restated).

---

## Exercise 4: The swap's audit trail (30 min)

**Statement:** The deployment's governance: the swap's chain entry (the versions, the legs' evidence, the timings, the approver) — the 07-10 law, serving's edition; the ungated push's honest name.

**Deliverables:**
1. `test_swap_trail.py` — the trail's assertions (the entry's fields present, the approver's field non-empty) and the ungated's variant (the push without the gate — the honest name: *the governance's breach*, caught by the trail's absence).

**Assertions:**
- The trail's absence is the *catch* (the ungated push has no entry — the test fails loudly).
- The approver's field is the human's signature (the deployment's authority, recorded).

---

## Grading

| Exercise | Points | Pass |
|---|---|---|
| 1 (the serving path) | 30 | both digests named; the boundary by construction |
| 2 (the hot-swap) | 35 | the rejected contrast; the rollback ends the drill |
| 3 (the queue) | 20 | the derived SLO; the map's honest note |
| 4 (the trail) | 15 | the ungated's catch; the approver's field |

**Total: 100 · Pass ≥ 80.**
