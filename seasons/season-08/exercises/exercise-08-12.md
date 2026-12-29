# Season 08 — Exercise 08-12: The Third Manifesto

**Lesson:** `seasons/season-08/lessons/08-12-the-third-manifesto.md`
**Lab:** none (the doctrine chapter — the exercises are the doctrine's practice)
**Est. total time:** 3 hours · **Stack:** Python 3.12, pydantic v2. Offline — the checklist's drill and the hand-off are the deliverables. The honest notes: the regions are simulated, the liar is scripted, the tenants are fixtures, the weights are tiny — the doctrine's own first law applies to the doctrine.

---

## Exercise 1: The checklist's drill (60 min)

**Statement:** The spot-check's practice: pick five of the v3 checklist's twenty questions at random (the seeded pick — `random.Random(42).sample(range(1, 21), 5)`), find the artifact that answers each in the season's project (or the S07 project for the base questions), and write the review's verdict.

**Deliverables:**
1. `checklist_drill.md` — the five rows: the question, the artifact's location (the file, the test's name), the verdict (present/absent), and the one-line evidence (what the artifact asserts).

**Assertions:**
- The pick is **seeded and reproducible** (the same five questions for every run of the drill — the sampling's determinism).
- Each verdict cites the **specific artifact** (the test's name, the config's key — never "the tests cover it").
- Any absent artifact is **named as the gap** (the honest review finds one — the drill's value is the finding, not the pass).

---

## Exercise 2: The decay map's calendar (45 min)

**Statement:** The doctrine's calendar, built: the map's ten entries (the lesson's §4.4 table) as the project's config — the intervals, the checks, the owners — and the *next* dates computed from the chain's records.

**Deliverables:**
1. `decay_map.py` — the entries' config (the item, the kind, the interval, the check's form, the owner) + the `next_due(item, last_review_record)` computation (the calendar's arithmetic, from the chain's entry).
2. `test_decay_map.py` — the assertions: the battery's and the merge's entries are **every run** (the per-run legs); the others' quarterly/semi-annual intervals; the next-due's derivation from a seeded "last review" record (the date's arithmetic, deterministic).

**Assertions:**
- The map's table is **complete** (the ten entries — the matrix, the budget, the dial, the f-budget, the SLAs, the card, the data, the eval, the battery, the merge's number).
- The next-due's computation reads the **chain's record** (the last review's entry — the calendar's provenance, auditable).
- The per-run entries' check is the **CI's assertion** (the battery's green, the merge's 0 — the legs the suite already keeps, named in the map).

---

## Exercise 3: The hand-off document (60 min)

**Statement:** The Season 09 team's inheritance, written: the four assignments' brief — the weather, the adversary's budget, the contracts, the scale — each with the asset inherited, the assignment's form, and the first week's concrete action.

**Deliverables:**
1. `handoff.md` — the four sections, each:
   - **The asset:** the machinery that transfers (the logical harness, the raised-cost mechanisms, the seam's form, the governance's questions) — named specifically.
   - **The assignment:** the form (the real-network drills, the threat model's maintenance, the contract's process, the real training's governance).
   - **The first step:** the concrete action (the week-one item — e.g., "run the partition's scenario against the staging deployment's real network" — the assignment's beginning, not its abstraction).

**Assertions:**
- Each asset is **named machinery** (the specific module, the specific test — not "the architecture").
- Each first step is **executable within a week** (the concrete action, the named owner).
- The document's form follows the 07-12/08-12 discipline: the limits as **assignments with assets**, never the embarrassments — the inheritance's tone, held.

---

## Exercise 4: The laws' posting (30 min)

**Statement:** The seven laws as *your* fleet's posted doctrine — the wall's content with the pager's absence: each law, one line, with its metric and its owner.

**Deliverables:**
1. `doctrine.md` — the seven rows: the law (one line), the metric (the number and where it lives — the eval's line, the suite's assertion), the owner (the role that keeps it).

**Assertions:**
- Each metric is a **CI-checkable number** (the suite's assertion, the eval's output — the law's enforcement, machine-checked).
- Each owner is a **role** (the on-call, the reviewer, the platform's owner — the accountability, named).
- The posting is *readable in one screen* (the wall's form — the seven lines, the metrics, the owners; the doctrine the team can recite).

---

## Exercise 5: The honest answer (25 min)

**Statement:** The market's question, answered (the lesson's exam question 3, now your own): "is your fleet fault-tolerant?" — the three sentences: the proven list, the inherited limits, the standing invitation.

**Deliverables:**
1. `answer.md` — the three sentences, written for your fleet's context (the classes you have proven, the limits you have named, the checklist your buyer can use).

**Assertions:**
- The proven list is the **battery's scope** (the classes, the shapes — the metadata's form).
- The inherited limits are **named** (the specific four — or your fleet's own — with the assets).
- The invitation is **practical** (the checklist's questions the buyer can ask — the honesty as the differentiator, the tool as the proof).

---

## Grading

| Exercise | Points | Pass |
|---|---|---|
| 1 (the checklist's drill) | 30 | the seeded pick; the specific artifacts; the honest gap |
| 2 (the decay map) | 25 | the ten entries; the per-run distinction; the chain's provenance |
| 3 (the hand-off) | 25 | the named machinery; the week-one steps |
| 4 (the laws' posting) | 10 | the CI-checkable metrics; the named owners |
| 5 (the honest answer) | 10 | the three sentences, aligned |

**Total: 100 · Pass ≥ 80.**
