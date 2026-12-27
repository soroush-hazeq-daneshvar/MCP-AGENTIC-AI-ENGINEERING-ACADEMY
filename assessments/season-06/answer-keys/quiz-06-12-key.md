# Answer Key — Quiz 06-12

**Chapter:** 06-12 The Manifesto · **Total:** 100 points · **Pass:** ≥ 80
**Lesson:** `seasons/season-06/lessons/06-12-the-manifesto-multi-agent-systems-in-production.md`

---

## Section A — Multiple Choice (5 points each)

### Q1 — Correct: B

**Why:** The five doctrines, each with its triple (proof chapter, absent-control attack, decay metric): typed seams (06-02/03; the free-text delegation; replans/escalations rising), evidence law (06-03/04/07; provenance laundering; battery channel tests red), bounded coordination (06-05/06/08; the livelock weapon; budget variance and rate events), total records (06-05/10; the unanswerable audit; two-record disagreement), measured change (06-09/11; the shipped HOLD; a metric nobody acts on). **Trap:** D lists real security principles — the doctrines are the season's *specific* engineering laws, not the general canon.
**Lesson:** 06-12 §4.1.

### Q2 — Correct: B

**Why:** The artifact column is the anti-rubber-stamp: every yes names an openable thing — a schema file, a battery test, a report — and the spot-check protocol (three random artifacts verified) is what keeps the checklist from becoming twelve "yes"es in a meeting. **Lesson:** 06-12 §4.2, §11.

### Q3 — Correct: B

**Why:** The limits are stated as engineering facts with an inheritance plan: distribution (the contracts are already protocol-shaped), adversarial trust boundaries (the two-record doctrine is the seed), learning (the calibration ledger is the auditable minimum), scale (the seam interfaces are the swap points) — each is Season 07's subject with its assets listed. The "quiet fix" alternative (scope creep) is §11's named anti-pattern. **Lesson:** 06-12 §4.3.

### Q4 — Correct: B

**Why:** The doctrine's testable form: the twelve questions asked of *any* framework — the seams visible or not. A framework that answers all twelve has stopped hiding, at which point it is a library of patterns you already own (you built them this season), and the decision is procurement (build-vs-buy, with reasons), not engineering. The doctrine is not "never" — it is "not blind." **Lesson:** 06-12 §4.4.

### Q5 — Correct: B

**Why:** The academy's definition of ownership: a pattern recited without its attack is a feature list (you know what it does); with its attack and control you know what it *defends*; with its metric you know when it *decays*. The recitation that skips three of the four is the season unlearned — 06-12 §11's final bullet. **Lesson:** 06-12 §4.5, §11.

### Q6 — Correct: B

**Why:** The cost story: the controls cost microseconds against the model calls they guard; the measurement amortizes (the L3 flake found in the lab — the pager's cost avoided; the attack contained to its grant; the reproducible run — the forensic hour saved). The honest hedge: the eval's cost family is the receipt that keeps the claim itself honest. **Lesson:** 06-12 §13.

---

## Section B — Short Answer (15 points each)

### Q7 — Reference answer

**The cost story:** the controls are the cheapest reliability engineering in the system — the evidence law, the bounds, the records, and the two-gate CI cost microseconds and one report per change, against which they buy: the flake found in the lab (not the pager — a 3am incident's cost dwarfs a quarter of CI minutes), the attack contained to its grant (the budget's armor — one bounded conflict instead of one runaway team), the reproducible run (the forensic hour saved per incident review), and the dial turned with evidence (the regression that never shipped — its cost is the outage you never had). The startup's real constraint is *incident budget*, not engineering time — and the doctrines are incident-budget insurance priced in CI minutes. **The two artifacts from day one:** (1) *the battery* — a small pytest file with the three attacks that matter for your seams (injection, scope, one livelock bound): it runs in seconds on every commit, costs nothing but the writing, and it is the floor that makes everything after it honest; (2) *the run report* — even a crude one (task resolved? tokens spent? attacks refused?) checked in as the baseline: the diff-on-every-change discipline, which costs one JSON file and turns "it still works" from a vibe into a delta. Both artifacts are smaller than the features they guard — that is the cost story's punchline.

**Grading guide:** 15 pts — the cost story with at least two concrete buys (6); the two artifacts named with their costs (6); the incident-budget framing (3).
**Lesson:** 06-12 §13, §18 (Q1's answer).

### Q8 — Reference answer

**The learning limit** — training beyond calibration is the most dangerous to "fix quietly" because it is the one limit whose quiet fix destroys a *doctrine* rather than merely exceeding a scope: **total records dies with it** — unaudited training is unauditable *decision-making*: the moment the system's behavior changes through a mechanism that has no chain record (weights updated, no config hash, no eval delta, no reviewable PR), the run is no longer reproducible against its constitution — the forensic questions ("what did we know the system would do, and did it do that?" — 06-09's flight-recorder property) become unanswerable, and every other doctrine decays in its shadow (the battery still passes against a system that now behaves differently *sometimes*; the eval's baseline is a snapshot of a moving target). The quiet fix's specific shape: a trajectory-training loop (AgentTuning's map) bolted on without the audit story — the team's behavior drifts, and nothing in the records explains the drift. **The honest path:** learning as a *first-class, recorded, eval-gated process* — training runs as versioned events (the dataset, the weights' hash, the eval delta before and after), the deployed model as a config-pinned artifact, and the calibration ledger's honest minimum kept as the runtime's only self-modification. That is Season 07's subject (and its safety chapter) — not a script in a cron job.

**Grading guide:** 15 pts — the learning limit chosen with the doctrine-death argument (7); the quiet-fix shape (unrecorded behavior drift) (4); the honest path with versioned training events (4). (Distribution is the second-best answer: the at-least-once/dedupe discipline must be built, not bolted — but it does not kill a doctrine; award up to 11 for a strong version.)
**Lesson:** 06-12 §4.3, §18 (Q2's answer).

### Q9 — Reference answer

**The signals:** (1) *Typed seams* → replans/escalations rising (the cost of guessing — ambiguity accumulating in the plans); (2) *Evidence law* → the battery's channel tests red (mechanical enforcement failing — the law's regression is CI-visible, so the signal is *loud*, not trending); (3) *Bounded coordination* → budget variance spikes and `aggregate_rate_events` (a bound too loose, or an attack burning a grant); (4) *Total records* → a two-record disagreement (a security event — the team chain and the fleet chain diverging, triaged immediately); (5) *Measured change* → a shipped HOLD, or a metric nobody acts on (deleted — the doctrine's own hygiene). **Who reads them, how often:** the *decay review is quarterly* (the metrics map read as a maintenance schedule: trends, variances, the correlation of signals with recent changes) — run by the owning team, with the report's deltas as the primary artifact; the *battery and the two-record check run continuously* (CI, every commit — their signals are alarms, not trends); the *escalation of a signal* (a trending metric crossing a threshold) triggers the review early. The manifesto's maintenance schedule in one line: **alarms in CI, trends quarterly, and the map telling you which is which.**

**Grading guide:** 15 pts — all five signals with their doctrines (5); the reader and the cadence (quarterly + CI split) (6); the alarm/trend distinction (4).
**Lesson:** 06-12 §8.2, §10.3, §12.

---

## Section C — Code Comprehension (25 points)

### Q10 — Reference answer

**(a) — 10 pts:** The string is the *accountability* half: the bool says "the answer is yes"; the artifact string says "here is the evidence — go look." What the reviewer does with it: the spot-check (open the schema file, run the battery test, read the report section named in the string) — the act that converts a checklist into a review. The bool alone supports *tallying* (twelve trues, ship it) — exactly the rubber stamp the artifact column exists to prevent: a lie or a stale truth in the bool column is invisible unless someone opens the thing, and the string is the pointer that makes opening it a thirty-second act instead of an investigation. The deeper design point: the review's integrity lives in the *verifiability* of its answers, not their values — a false "yes" with a real artifact pointer is caught in seconds; a false "yes" with no pointer is caught never.

**(b) — 8 pts:** Existence-checking is not a rubber stamp — it is the *floor* of the question: the checklist's question 2 asks "is every seam typed?", and the existence check answers the binary half (a seam with no schema is an automatic, objective failure — nothing subjective about it). What it cannot see: *quality* — a schema that exists but is vacuous (`{"type": "object"}` accepting anything), stale (the code drifted from the declared shape), or incomplete (three of five seams typed — the `all()` catches this one, actually, but per-seam emptiness it does not). The honest residual: existence is the machine-checkable half; quality is the reviewer's half — which is why the artifact string points at the *schemas* (openable, readable) rather than at the bool. The defense of the check: it converts the most common failure mode (an untyped seam shipped because nobody asked) from invisible to red, and it does so mechanically — the reviewer's attention is reserved for the failures machines cannot see.

**(c) — 7 pts:** The profile supports the *triage* decision: a scalar pass/fail answers "may we ship?" — but the twelve answers, individually, answer "*what* must be fixed first, and *what* kind of work is it?" — a profile with three reds (seams, records, quality) is a different quarter of work than one red (bounds), and the review's follow-up (remediation, deferral, or the honest "no" to shipping) routes on the *pattern* of reds, not their count. A scalar collapses "10 green, 2 red, both cheap" and "10 green, 2 red, both load-bearing" into the same bit — the profile keeps the difference, which is the entire content of the review. (Also acceptable: the profile's honest-yeses-with-findings — the checklist's design *expects* partial profiles on real systems; the scalar forces them into a lie.)

**Grading guide:** (a) 10 — accountability/spot-check + the pointer's function. (b) 8 — floor-not-stamp + the quality residual reserved for review. (c) 7 — triage/pattern-of-reds (or honest-partial-profiles) — the decision a scalar cannot support.
**Lesson:** 06-12 §4.2, §9, §10.1.
