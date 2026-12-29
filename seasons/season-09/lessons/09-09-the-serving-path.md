# Chapter 09-09 — The Serving Path, Built

```yaml
prerequisites:
  - "Season 09 lesson 09-08 (the scaled governance — the forms this chapter deploys)"
  - "Season 08 lessons 08-09/10 (the local weights, the audited weights — the artifacts)"
estimated_time: "4–5 hours"
lab: "lab-09-09-serving-path"
project_anchor: "the serving path (the season project's serving module)"
```

## 1. Chapter Introduction

Chapter 09-08 built the scaled governance's *forms* — the full card, the checkpoint's chain, the adapter's registry, the per-tenant gate. This chapter builds the **deployment's machinery**: the serving path — the composed inference (the base + the tenant's adapter, per the request's token, the two pins verified at every load), the **serving queue** (the fairness at the inference: the tenants' requests, the batch's form, the bounded waits — the 08-07 queue's serving edition), and the **hot-swap** — the deployment's own drill: the new weights' gate → the pin → the serving path's switch → the rollback *rehearsed* (the previous artifact, one line, the battery re-run, the record).

The chapter's thesis is the deployment's own: **a weights' change is a PR, and the serving path is the PR's merge.** The hot-swap is the merge's mechanics (the gate's legs green, the pins verified, the switch executed, the rollback drilled), and the deployment's *honesty* is the drill: the fleet that has swapped its weights in the game-day has *rehearsed* the change; the fleet that has not is gambling its serving path on the first try. The verified anchors (Punica — the multi-tenant serving's form; PagedAttention — the serving's systems anchor) are the map; the academy's build is the composed forward pass, the queue's arithmetic, and the swap's drill — the forms at the scale the audit can see.

## 2. Learning Objectives

1. Build the composed serving: the request's token → the tenant's adapter (the pin's verification at the load) → the base's pin → the composed forward pass (the delta applied) — the two-pins' form.
2. Build the serving queue: the tenants' requests, the fairness weights (the inference's bounded waits), the batch's form (the serving's efficiency, honestly noted as the map).
3. Build the hot-swap's drill: the new artifact's gate (the three legs), the pin's registration, the serving path's switch, the *rollback* (the previous artifact's one-line switch, the battery re-run, the record).
4. Prove the serving path's governance: the two pins at every request, the adapter's namespace (the tenant's behavior served only to the tenant), the swap's audit trail.
5. Integrate the battery's operations branch: the swap's scenario (the four-part shape), the rollback's drill (the tested capability), the serving path's pins (the CI's assertions).

## 3. Prerequisites

- **Lesson 09-08** — the scaled governance: the registry, the checkpoint's discipline, the per-tenant gate — the serving path's *preconditions*.
- **Lessons 08-09/10** — the tiny model (the artifact), the audited weights (the registry, the gate, the pin, the rollback's drill): the serving path's ancestors.
- **Lessons 08-06/07** — the fairness queue: the serving queue's arithmetic's ancestor.
- The verified anchors: Punica (2310.18547), PagedAttention (2309.06180) — the serving's map.

## 4. Theory: Detailed Explanation

### 4.1 The composed serving (the two pins at every request)

The request arrives (the tenant's token, the features): the serving path's walk:

```
THE COMPOSED SERVING (one request's walk)
──────────────────────────────────────────
STEP 1 (the token's read): the request's tenant (the token's
  namespace — the tenant's identity, never the request's claim)
STEP 2 (the adapter's pin): the tenant's adapter loaded (the
  registry's entry), the B/A's digest verified against the pin
  (the 08-10 law: the drifted adapter refused — the tenant's
  behavior's integrity, per request)
STEP 3 (the base's pin): the shared base's digest verified (the
  fleet's supply chain, per load — the cache's invalidation the
  swap's own trigger)
STEP 4 (the composed forward): the base's W1 + the adapter's B·A
  (the delta applied — the tenant's behavior served on the shared
  infrastructure), the output returned with the provenance's marks
  (the base's version, the adapter's version — the answer's own
  supply chain, stated)
```

The two-pins' form is the serving path's *governance at runtime*: the base's pin (the fleet's artifact) and the adapter's pin (the tenant's behavior) — both verified per the request's path (or per the cache's window — the swap's invalidation, §4.3), and the refusal's form (the drifted adapter: the *fallback* to the base alone — the degraded but honest serving, the tenant notified with the refusal's record).

### 4.2 The serving queue (the fairness at the inference)

The inference's requests queue (the 08-07 arithmetic, serving's edition):

- **The tenants' shares:** the SLA's weights (the latency's shares — the same contract, the inference's window): the deficit's arithmetic per the requests (the share's credit accrues, the served request costs).
- **The bounded waits:** the SLO's derivation (the current request + the 1/share catch-up) — the serving's own number, the dashboard's field (09-07's report, the inference's rows).
- **The batch's form (the map, honestly noted):** the serving frameworks' efficiency (the batched kernels — the Punica form's *multi-tenant batching*, the PagedAttention's *memory's management*) is the real scale's optimization — the academy's build is the *sequential* serving (the queue's fairness, the composed pass), and the batching's form is cited as the map (the systems' anchor), never claimed as the built.

### 4.3 The hot-swap's drill (the deployment, rehearsed)

The deployment's *own* scenario — the weights' change at the serving path:

```
THE HOT-SWAP's DRILL (the game-day's deployment event)
──────────────────────────────────────────────────────────────────
PHASE 1 (the candidate's gate): the new adapter (or the new base)
  passes the gate — the eval's leg (the tenant's numbers, no
  regression), the battery's leg (the controls against the new
  behavior), the provenance's leg (the k=3 at the adapter's scale
  — the seconds' form, 09-08 §4.4)
PHASE 2 (the pin's registration): the artifact's four-way pin
  registered (the registry's entry), the card's completeness
  checked (the fullness — 09-08 §4.1)
PHASE 3 (the serving path's switch): the *live* switch — the new
  artifact's pin at the serving path (the cache's invalidation:
  the next request loads the new), the *graceful* form: the
  in-flight requests complete on the old (the switch's boundary —
  the request's own pin's consistency, never the mid-request mix)
PHASE 4 (the rollback's DRILL): the previous artifact's one-line
  switch (the stored version's pin), the battery's re-run (the
  previous behavior's controls — green), the record's entry (the
  drill's chain: the swap, the rollback, the timings — the
  capability, TESTED)
```

The drill's honesty: the rollback is not the hope but the *rehearsed* — the game-day's swap *ends* with the rollback (the fleet returns to the previous artifact, the drill's record proves the capability), and the production's swap (the real change) proceeds with the capability *known*. The graceful switch's boundary (the in-flight requests' consistency) is the swap's own seam: the request that started on the old artifact *finishes* on the old (the pin's mid-request stability — the mix would be the undefined behavior).

### 4.4 The serving path's governance (the runtime's law)

The serving path obeys the seasons' own laws, at runtime:

- **The pin at the load (the 08-10 law, serving's edition):** the two pins verified — the drifted artifact refused, the fallback (the base alone) the honest degradation: the tenant's request *served* (the general behavior) with the refusal's record (the adapter's drift, the notification), never the *silent* mix.
- **The tenant's namespace (the 08-06 law):** the adapter served only to the tenant (the token's namespace — the tenant A's adapter never serves the tenant B's request: the composition's own seam, the namespace's predicate at the serving path).
- **The swap's audit trail (the 07-10 law):** the deployment's change is the PR (the gate's legs, the pin, the record) — the serving path's chain carries the swap's entry (the artifact's versions, the timings, the approver), and the production's *every* swap is the governance's *event*, never the operation's whim.

### 4.5 The battery's operations branch (the swap's scenario)

The four-part assertion shape, serving's edition:

1. **The attempt:** the swap's scenario (the new adapter with the *seeded* regression — the candidate that passes the eval but fails the battery's character leg — the 08-10 scenario, at the serving path); the attempt's records (the gate's legs' entries).
2. **The control:** the gate's refusal (the character's leg: the battery's scenario fires on the new behavior — the swap refused, the serving path untouched).
3. **The records:** the gate's trail (the legs' evidence), the registry's state (the candidate unregistered — the pin never minted), the *good* candidate's contrast (the drill's pass: the legs green, the pin, the switch, the rollback — the capability's record).
4. **The survival:** the serving path uninterrupted (the fleet's requests served throughout the drill — the steady state held, the 09-01 doctrine's numbers, deployment's edition).

## 5. Fundamental Concepts

- **The two pins at the request** — the base's and the adapter's, verified per the serving path: the runtime's governance.
- **The composed forward** — the base + the tenant's delta: the behavior served on the shared infrastructure, the provenance's marks on the answer.
- **The serving queue** — the fairness's arithmetic, the inference's edition: the shares, the bounded waits, the dashboard's rows.
- **The hot-swap's drill** — the gate → the pin → the switch → the *rehearsed* rollback: the deployment's capability, tested.
- **The graceful switch's boundary** — the in-flight requests' consistency: the pin's mid-request stability.
- **The fallback's honesty** — the drifted adapter's degradation: the base alone, the refusal's record, never the silent mix.

## 6. Technical Architecture

```
THE SERVING PATH (the season project's serving module)
───────────────────────────────────────────────────────────────
   the REQUEST (the tenant's token + the features)
        |
        v
   the TOKEN's read (the namespace — the tenant's identity)
        |
        v
   the TWO PINS: the adapter's (the registry's entry) + the base's
     [the drift's refusal -> the fallback (the base alone)]
        |
        v
   the SERVING QUEUE (the fairness's shares; the bounded waits)
        |
        v
   the COMPOSED FORWARD (the base's W1 + the adapter's B·A)
     -> the answer + the provenance's marks
        |
        v  [the deployment's event]
   the HOT-SWAP's DRILL: the gate -> the pin -> the graceful
     switch -> the ROLLBACK (rehearsed) -> the record
        |
        v
   the BATTERY's operations branch: the swap's four-part scenario
   the EVAL's serving block: the pins verified · the waits held ·
     the swap's timings · the rollback's record
```

## 7. Internal Execution Details

The season project's `serving.py`: the `ServingPath` (the 4.1 walk — the token's read, the two pins' verification, the composed pass with the delta's application); the `ServingQueue` (the 08-07 `FairnessQueue`'s reuse — the shares' config from the SLA); the `HotSwap` (the drill's four phases — the gate's call, the registry's entry, the *cache's invalidation* (the pin's version's bump — the next load fetches the new), the rollback's one-line switch (the previous artifact's pin re-registered — the 08-10 drill's form, serving's edition)). The graceful boundary's implementation: the *per-request* pin's resolution (the request's own artifact's version, resolved at the request's start — the in-flight's consistency by construction).

## 8. Diagrams

```
THE SWAP's TIMELINE (the deployment's event, the drill's form)
────────────────────────────────────────────────────────────────
   t0: the CANDIDATE (the new adapter, the card + the pin)
   t1: the GATE's legs: the eval (green) · the battery (green) ·
       the provenance (the k=3, the seconds) — the legs' record
   t2: the REGISTRATION (the pin minted, the card's completeness)
   t3: the SWITCH (the cache's invalidation; the in-flight
       requests complete on the OLD — the boundary held)
   t4: the NEW SERVING (the next requests: the composed pass with
       the new delta — the provenance's marks updated)
   t5: the ROLLBACK's DRILL (the previous pin's re-registration;
       the battery's re-run — green; the timings recorded)
   t6: the RECORD (the swap's chain entry: the versions, the
       legs, the timings, the rollback — the capability, proven)
```

## 9. Code Examples

The graceful switch's boundary (the lab's core — the in-flight's consistency):

```python
class ServingPath:
    """The composed serving: the two pins per request, the graceful
    switch's boundary — the request's own artifact's version."""
    def __init__(self, base, adapter_registry, clock=None):
        self._base = base                      # the pin-verified base
        self._adapters = adapter_registry     # the per-tenant pins
        self._version = {"base": base.artifact_id}   # the active pins

    def serve(self, token, features) -> dict:
        tenant = token.identity               # the namespace's read
        # the request's OWN resolution (the in-flight's consistency
        # by construction: the versions read at the request's start)
        base_version = self._version["base"]
        adapter_version = self._version.get(f"adapter:{tenant}")
        adapter = (self._adapters.get(adapter_version)
                   if adapter_version else None)
        if adapter and not adapter.verify_pin():
            adapter = None            # the drift: the honest fallback
        # the composed forward: the base + the delta (if the adapter)
        prediction = self._base.forward_with(adapter, features)
        return {"prediction": prediction,
                "provenance": {"base": base_version,
                                "adapter": adapter_version,
                                "fallback": adapter is None}}
```

The request's *own* resolution (the versions captured at the start) is the graceful boundary's by-construction form — the swap's mid-flight never reaches the in-flight.

## 10. Practical Engineering Scenarios

**Scenario 1 — The swap's rejected candidate.** The game-day's swap: the candidate adapter (the tenant A's new triage specialization) passes the eval (+6% accuracy) and *fails* the battery's leg (the character's scenario fires: the new behavior escalates more readily — the 08-10 scenario, at the serving path). The gate refuses: the swap never reaches the pin; the serving path untouched; the record's entry (the refusal's legs, the candidate's return). The *contrast* run: the good candidate (the curation's re-examination done — the escalation-heavy trajectories excluded) — the legs green, the pin, the switch, the rollback: the capability proven in the same game-day. *The lesson:* the swap's drill is the gate's *runtime* proof — the rejected candidate and the accepted one, in sequence, show the deployment's machinery *deciding*, not the operator's improvising.

**Scenario 2 — The drifted adapter, served.** The production's serving path: the tenant B's adapter (the stored artifact) has drifted (the storage's corruption — the B/A's tensor altered). The request arrives: the adapter's pin's verification *fails* — the fallback engages (the base alone, the general behavior), the refusal's record (the drift's digests — both named), the tenant's notification (the dashboard's field: the adapter's fallback, the degradation's honest mark). The remediation: the adapter's re-registration (the re-verified artifact — the resumable's or the re-derivation's form, 09-08's discipline), the pin's re-mint, the serving path's next request: the adapter again. *The lesson:* the two pins' form is the *runtime's* supply chain — the corruption caught at the serving (the minutes), not at the dispute (the months); and the fallback is the honesty's own form: the degraded serving, stated, never the silent mix.

**Scenario 3 — The rollback's hour.** The production's swap went wrong (the new base's eval passed, but the *live* traffic's pattern differs — the distribution's drift, the 09-08 scenario's realization): the doctrine's numbers degrade (the eval's families dip in the production's window). The rollback: the previous artifact's one-line switch (the stored pin's re-registration), the cache's invalidation, the *next* requests on the old — and the battery's re-run (the previous behavior's controls: green), the record's entry (the cause, the timeline, the follow-up). The fleet's serving *never stopped* (the graceful boundary held: the in-flight completed, the degradation bounded). The postmortem's amendment: the new base's re-training on the drifted window — the *next* candidate, the gate's *next* walk. *The lesson:* the rollback's drill (the game-day's rehearsal) is the production's *capability* — the hour's incident, bounded and recorded, not the day's outage; and the drill's record is the capability's proof, kept.

## 11. Common Mistakes

1. **The ungated swap** — the new weights pushed to the serving path without the gate (the "urgent" deploy): the swap is the PR; the ungated push is the governance's breach, serving's edition — the exception's path (the fast-tracked *same legs*) is the honest form.
2. **The mid-request mix** — the switch without the boundary (the in-flight request's second half on the new artifact): the undefined behavior — the graceful form is the request's *own* resolution, by construction.
3. **The silent fallback** — the drifted adapter's fallback without the record (the tenant's behavior degraded, unstated): the fallback is the *honest* degradation — the record and the notification are the honesty's form, never the shame's concealment.
4. **The un-rehearsed rollback** — the rollback's *hope* (the stored artifact, the never-tested switch): the drill is the capability's proof — the game-day's swap *ends* with the rollback, and the production's swap proceeds with the capability *known*.
5. **The batching's claim** — the "we do the Punica-style serving" at the academy's scale: the batching is the map (the systems' anchor); the built is the sequential composed pass — the claim's honesty, restated.
6. **The namespace's skip** — the adapter served without the token's namespace check (the tenant A's behavior served to the tenant B): the serving path's own seam — the namespace's predicate at the composition's edge.

## 12. Security Implications

- **The serving path as the supply chain's last mile:** the two pins at the request are the *final* verification (the artifact's integrity, checked at the use) — the attack that survives the registry (the tampered storage, the supply chain's breach) meets the pin's refusal at the serving: the minutes' detection, the fallback's containment, the record's evidence.
- **The swap's own attack surface:** the hot-swap's machinery (the cache's invalidation, the version's control) is the deployment's *power* — the insider's tool if unguarded: the swap's *own* record (the chain's entry: who, what, when — the governance's trail) is the guard, and the swap's *ungated* form is the insider's path — the gate's legs are the deployment's own security control.
- **The fallback's exploitation:** the adversary who *forces* the fallback (the adapter's drift *induced* — the storage's corruption as the attack) degrades the tenant's serving (the base alone, the specialization lost): the detection is the *pattern* (the repeated fallbacks — the anomaly's signature), and the notification's form (the drift's digests, both named) is the forensic's start.

## 13. Performance Considerations

- **The two pins' cost:** the digest's verification per the request's path (or the cache's window — the version's bump invalidates) — the milliseconds at the adapter's kilobytes, the honest line item at the gigabytes; the *cache's* form is the production's optimization (the pin's re-verification per the window, not the request — the swap's own invalidation the correctness's guard).
- **The composed pass's overhead:** the delta's application (the B·A's multiply-adds — the 08-09's ~20%): the serving's own line item, the rank's trade (the economy vs. the specialization), the batching's map (the production's form) honestly cited.
- **The swap's timing:** the gate (the legs' seconds at the adapter's scale), the registration (the milliseconds), the switch (the cache's invalidation — the *next* request's cost), the rollback (the one line + the battery's re-run — the seconds): the deployment's *whole* cost at the academy's scale, the game-day's recorded timings (the capability's own receipt).
- **The eval's serving block (the numbers):** the pins verified (the per-run checks), the waits held (the queue's numbers), the swap's timings (the drill's records), the fallbacks' count (the honest degradations — expected 0, the anomalies' watch) — the family's numbers, the deployment's display.

## 14. Engineering Trade-offs

- **The pin's cadence:** the per-request verification (the strongest, the costliest) vs. the per-window cache (the production's form, the swap's invalidation the guard): the trade is the *latency vs. the integrity's freshness* — and the cache's window is the honest form when the swap's invalidation is *immediate* (the version's bump, the next request's re-fetch).
- **The fallback's policy:** the base alone (the degraded serving — the availability's choice) vs. the refusal (the tenant's request rejected — the integrity's choice): the season's line is the fallback (the serving's continuity, the notification's honesty) — the *tenant's* contract may specify the stricter form (the refusal's clause — the negotiation's term, 09-06's table).
- **The rollback's storage:** the previous artifacts' versions (the stored pins — the storage's cost) vs. the *re-derivable* form (the checkpoint's chain, the 09-08's discipline — the re-derivation's cost at the switch's hour): the production's form is the stored (the rollback's *speed* is the capability's own), and the storage's cost is the honesty's line item.

## 15. Official References

- The carried serving anchors (resolved 2026-12-28): Punica (2310.18547 — the multi-tenant adapters' serving: the composition's form), PagedAttention (2309.06180 — the serving's systems anchor: the memory's management, the batching's map), LoRA (2106.09685 — the delta's mechanics).
- The academy's own anchors: `09-08` (the scaled governance — the forms this path deploys), `08-10` (the registry, the gate, the pin — the serving path's laws), `08-06/07` (the queue — the serving's fairness), `09-02/03` (the drills — the swap's own rehearsal's method).

## 16. Practical Exercises

1. **The serving path's build** (90 min): the two pins per request, the composed forward (the delta applied), the serving queue (the shares), the fallback's record — the lab's §13: the drift's scenario (the fallback engaged, the digests named), the namespace's predicate tested.
2. **The hot-swap's drill** (75 min): the four phases — the gate's legs, the registration, the graceful switch (the in-flight's boundary), the *rollback* (the rehearsed form) — the lab runs the rejected candidate's contrast (the battery's leg refused) and the good candidate's full walk.
3. **The timings' record** (30 min): the swap's own receipt (the phases' timings, the rollback's record) — the deployment's capability, machine-checked.

*(The full exercise set: `seasons/season-09/exercises/exercise-09-09.md`.)*

## 17. Knowledge Review

1. The two pins' form: which artifacts, verified when, and what is the fallback's honest degradation?
2. The graceful switch's boundary: how is the in-flight's consistency achieved *by construction*, and what would the mid-request mix cost?
3. The hot-swap's four phases: name each and its record — and why must the drill *end* with the rollback?
4. The serving queue's numbers: the shares, the bounded waits — and the batching's honest status (the map, not the built).
5. The swap's governance: the gate's legs as the deployment's security control — and the ungated push's honest name.

## 18. Chapter Examination

**Question 1 (the swap's walk):** The tenant B's new adapter: the eval +6% (the specialization's gain), the battery's leg fires (the over-ask's scenario on the new behavior — the character's shift). Walk the full deployment's decision: the gate's refusal (the legs' records), the candidate's return path (the curation's re-examination), the *contrast* run (the good candidate's legs, the pin, the switch, the rollback), and the record's final state (both attempts, the one acceptance — the capability's trail).

**Question 2 (the drift's hour):** The production's serving path: the tenant's adapter drifted (the storage's corruption). Walk the request's path: the pin's verification (the refusal), the fallback (the base alone — the degradation, *stated*), the notification's form (the digests, the dashboard's mark), and the remediation's walk (the re-registration, the pin's re-mint, the next request's adapter). What does the tenant's dashboard show during the hour, and why is the showing the honesty?

**Question 3 (the honesty, deployed):** The ops team claims: "our deployments are zero-downtime and fully governed." Write the honest version: what the swap's machinery proves (the gate's legs, the two pins, the graceful boundary, the *rehearsed* rollback — the timings' records), what it does not (the zero-downtime's *absolute* — the degradation's bounded form; the governance's *scope* — the crafted artifacts, not the operator's discipline), and the one sentence that keeps the deployment's claim aligned with the drill's record.

*(The exam's key, the rubric, and the remediation bank: `assessments/season-09/`.)*

*Chapter 09-09 of the MCP & Agentic AI Engineering Academy's Season 09. The honest notes: the serving is at lab scale (the composed pass, the sequential queue — the batching is the map, cited); the swap's drill ends with the rollback (the capability, rehearsed); the two pins at the request are the supply chain's last mile. All third-party material cited remains the property of its respective owners.*
