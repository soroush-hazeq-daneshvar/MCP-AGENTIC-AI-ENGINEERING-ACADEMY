# Answer Key — Quiz 06-05

**Chapter:** 06-05 Multi-Agent Tool Use · **Total:** 100 points · **Pass:** ≥ 80
**Lesson:** `seasons/season-06/lessons/06-05-multi-agent-tool-use.md`

---

## Section A — Multiple Choice (5 points each)

### Q1 — Correct: B

**Why:** The spec's invariant — the tool set does not vary per connection — makes the *connection* shareable infrastructure. N agents × M servers as individual bridges = N×M connections, N tool-list caches (drift as a structural property), N re-connection storms the server pays for. The pool amortizes: one transport, one cache, one subscription per server. **Trap:** C is a real effect, not the reason — the argument is structural (shared-by-spec) and operational (drift, churn), not speed.
**Lesson:** 06-05 §4.1.

### Q2 — Correct: B

**Why:** Verified 2026-12-27: `serverInfo.name` is not unique — two servers may both call themselves `metrics`. The collision disambiguation the spec asks aggregating clients to implement needs a naming authority, and the team's roster (which registered the servers in the first place) is it — the same resolution rule as delegation targets (06-02) and mail recipients (06-03). **Trap:** C overstates — the self-declared name is data; it is just not *authority*.
**Lesson:** 06-05 §4.2 (rule 1), §11.

### Q3 — Correct: B

**Why:** The view is defense-in-depth: the write tool never enters the read-only agent's prompt, so the model never selects it (no wasted iterations on refused calls — the repair-loop churn). But the gate still checks every executed call — a registry bug that leaks a tool into a view fails *closed* at the gate, independently. And it saves context: three agents never carry the write tool's schema. **Trap:** A is the dangerous inversion — the gate is the boundary; the view is a layer.
**Lesson:** 06-05 §4.2 (rule 2), §12.2.

### Q4 — Correct: B

**Why:** Politeness is per-governor; the fleet sees the sum. Four agents, each capped at 2 in-flight, arrive as up to 8 concurrent calls — over the fleet's own limiter. The team layer's two-bucket answer (per-agent + aggregate) makes the team's own cap the fleet's contract: it throttles itself first, and a fleet 429 becomes a bug in your layer, not the fleet's. **Lesson:** 06-05 §4.4, §11.

### Q5 — Correct: B

**Why:** The trusted-component pattern (the same rule as 06-03's dispatcher): the payload is data; the resolution is authority. The pool reads the agent's *token* (by name, from its own registry) — the submitted call cannot carry scopes or identity, so a forged `_meta` is structurally impossible: agents never write it. Per-request credentials (the 2026-07-28 model) are built at the only place that knows the truth. **Lesson:** 06-05 §4.3, §7, §12.1.

### Q6 — Correct: B

**Why:** Wholesale invalidation + one re-list (patching is how caches drift — §11); versioned views + request tagging make a v3 view operating against a v4 list *detectable* instead of latent; the graceful refresh happens on the next call. Four agents see the change through one shared subscription — the churn is one round-trip, not four. **Lesson:** 06-05 §4.5.

---

## Section B — Short Answer (15 points each)

### Q7 — Reference answer

**The path:** the remediation agent's model emits `restart_service(payment-service)` → (1) the *view*: the tool is in remediation's registry (it is the only agent whose view includes it) → (2) the *gate*: scope ✓ (`fleet:write` on its token) and approval ✓ (the recorded human consent) → (3) the agent's bounded *queue* → (4) the pool's *governor* (in-flight cap) → (5) the *limiter buckets* (per-agent ✓, aggregate ✓) → (6) the pool builds *`_meta`*: identity=remediation, scopes from its token, tool-list version tag → (7) the fleet's own *scope check* (per-request credentials — the server re-verifies) → (8) the fleet's *audit*: (restart_service, args digest, identity=remediation, scopes=[read, write]). **What the fleet's record proves alone:** the event's ground truth *outside the team's perimeter* — that the write genuinely reached the server, under which identity, with which scopes, at which time. If the team's chain is corrupted (an attacker edits the team's records to hide or shift blame), the fleet's chain still answers: the independent record is the cross-check that survives one side's compromise — the 04-08 doctrine, spanning the boundary.

**Grading guide:** 15 pts — all eight checks in order (8); the fleet-side independence point (4); the corruption scenario answered (3). Order errors in (1)–(2) or (5)–(6) dock 2 each.
**Lesson:** 06-05 §8.1, §10.4, §12.3.

### Q8 — Reference answer

**Rebuttal 1 (repair-loop churn):** with the write tool visible, a steered or merely curious model selects it; the gate refuses; the refusal feeds back as a structured error; the model re-tries (perhaps rephrased) — each cycle burns an iteration, context, and audit noise, and the failure threshold or loop detector may terminate the run for a selection the prompt should never have offered. The visibility filter prevents the *attempt*: the model cannot select what it cannot see. **Rebuttal 2 (least privilege at the prompt layer):** the tool list is the model's entire world — offering an action the token forbids is incoherent interface design: the prompt says "you may" while the gate says "you may not." The view's coherence (prompt = capability) is the 02-05 lesson (descriptions as the model's only interface) turned into a security property. **The context saving:** the write tool's JSON schema rides in every payload — three read-only agents × every turn × the schema's tokens is a per-turn cost the filter removes (~15% on the season's fixture — the lab's measured table). The filter is a security layer *and* a budget line.

**Grading guide:** 15 pts — the churn scenario traced (5); the prompt/gate coherence point (5); the measured context saving (5).
**Lesson:** 06-05 §4.2, §11, §13.

### Q9 — Reference answer

**The team's chain** shows: the delegation that authorized the action, the gate's approval record (the human's consent, per-delegation), the pool's dispatch (agent, server, tool, args digest), and the result's receipt — the *intent and authorization* story. **The fleet's chain** shows: the actual wire event — identity, scopes, the args digest, the timestamp, the effect on the fleet's state — the *execution* story. **Why independent agreement beats one merged record:** a merged record has a single point of failure — the component that writes it; if it is compromised (or merely buggy), the event's history is whatever the attacker says it was. Two records, written by two components with two different trust domains, cannot be consistently forged without compromising *both* — and their agreement (identity, digest, time) is checkable mechanically (the digest is the join key). **Each side's catch:** the fleet's record catches a team-side compromise (a forged or deleted team-chain entry disagrees with the server's ground truth — who *actually* called); the team's record catches fleet-side misreporting (a server claiming an action nobody authorized — the intent and approval trail has no counterpart in the server's story). The disagreement itself is a security event (06-09 treats it as one).

**Grading guide:** 15 pts — each record's independent content (6); the single-point-of-failure argument (5); the two compromise directions each caught (4).
**Lesson:** 06-05 §4.3, §12.3, §10.4.

---

## Section C — Code Comprehension (25 points)

### Q10 — Reference answer

**(a) — 10 pts:** The chain record answers the forensic question "was the team throttled, by which bucket, for which agent?" — without it, the refused call is invisible: the sender saw an exception, but the *system* has no memory of the boundary's activity. The alternative failure — the silent 429 — is the lost-message class one layer down: rate events that appear nowhere cannot be counted (the eval's `rate_events` seam metric reads them), cannot be triaged (a chronically-throttled agent is a coordination-health alarm), and cannot be distinguished at review from a fleet-side outage. The audited refusal is also *honesty about policy*: the team's self-throttle is a designed event, and the chain is where designs show they worked. (06-05 §4.4: the breach is an event, not a surprise.)

**(b) — 8 pts:** The digest scheme (04-08) records *tamper-evidence and correlation without payload retention*: the throttle record needs no tool/args (nothing was called — the bucket check fired first), and in general the pool's records carry digests, not payloads, so sensitive arguments never persist in the audit while any record's integrity is still verifiable (recompute the digest, compare). On a *successful* call, the same digest computed over `(agent, args)` is the join key to the fleet's own record — the two chains' agreement check (Q9's mechanism) is exactly this: same digest, two independent writers. The trade: the audit cannot answer "what were the arguments?" without the tool result or a payload store — the answer is deliberately bounded (correlation yes, reconstruction only via the digested source).

**(c) — 7 pts:** If the aggregate cap exceeds the fleet's configured limit, the team's contract with the fleet is broken: under load, the team's calls pass its own bucket and arrive at the fleet over *its* limiter — the fleet 429s (or, worse, degrades), the agents see fleet-side errors, and the diagnosis confusion is exactly what the message warns about ("a 429 from your own resource is a bug in your layer, not the fleet's"). The misbehaving component is the *config* (the aggregate cap is a deployment number derived from the fleet's limit — 06-09's config-governance subject), and the battery's aggregate test (06-10's battery slice) is what catches it: the fleet's request log shows refused connections that the team's own throttle never attempted to prevent.

**Grading guide:** (a) 10 — the forensic question + the silent-429 failure. (b) 8 — the retention trade + the digest-as-join-key. (c) 7 — the inverted contract, the fleet firing first, and the config as the misbehaving component.
**Lesson:** 06-05 §4.4, §7, §12; 04-08's digest doctrine.
