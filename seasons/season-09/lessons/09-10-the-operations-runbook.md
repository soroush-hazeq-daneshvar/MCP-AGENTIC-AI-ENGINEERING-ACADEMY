# Chapter 09-10 — The Operations Runbook

```yaml
prerequisites:
  - "Season 09 lessons 09-01..09 (the drills, the threat model, the contracts, the serving)"
  - "Season 08 lesson 08-12 (the decay map — the calendar this chapter executes)"
estimated_time: "3–4 hours"
lab: "lab-09-10-operations-runbook"
project_anchor: "the runbook module (the season project's triage/calendar entry points)"
```

## 1. Chapter Introduction

The season's machinery is built: the drills (02/03), the red team (04/05), the contracts and the observability (06/07), the scaled governance and the serving path (08/09). This chapter builds the **human surface**: the operations runbook — the on-call's triage (the doctrine's numbers as the pager's fields: the eval's blocks read as the symptom's tree), the **incident's command** (the fleet's own vocabulary — the supervisor, the merge, the reconciliation — as the commander's display), the **decay map executed** (the 08-12 calendar as the CI's legs — the maintenance that cannot be skipped), and the **game-day's schedule** (the drills' sweep and the red team's walk, the calendar's operational form).

The chapter's thesis is the runbook's own: **the runbook is the code's interface to the human under stress.** The on-call at 3 a.m. does not read the lessons; they read the *fields* — the eval's blocks (which number is red?), the triage's tree (which chapter's machinery does this number's breach implicate?), and the *action's pointer* (the remediation's section, the drill's entry, the rollback's line). The runbook's honesty is the same as the SLA's: the typed finding (never the vague alarm), the path to the record (every field cited), and the *rehearsed* action (every pointer's target drilled — the runbook's entry that cites an untested action is the promise the game-day must break).

## 2. Learning Objectives

1. Build the on-call's triage: the doctrine's numbers as the symptom's tree (the eval's blocks → the implicated machinery → the action's pointer).
2. Build the incident's command display: the fleet's own records rendered for the commander (the live merge, the reconciliation's fields, the findings' feed).
3. Execute the decay map: the calendar's entries as the CI's legs (the per-run, the quarterly, the semi-annual — the maintenance that runs or fails loudly).
4. Schedule the game-day: the drills' sweep + the red team's walk + the swap's drill — the operational calendar's form.
5. Assert the runbook's own honesty: every pointer rehearsed, every field cited, every action tested — the runbook as the *interface*, never the literature.

## 3. Prerequisites

- **All of Season 09's chapters** — the machinery the runbook interfaces: the drills (the findings' feed), the red team (the ledger's updates), the observability (the dashboards' forms), the serving path (the swap's drill).
- **Lesson 08-12** — the decay map's calendar (the runbook executes it).
- The canonical lineage: the SRE books' incident command's vocabulary (the commander's roles — adopted); the ICS's form (the roles' structure, cited as the lineage).

## 4. Theory: Detailed Explanation

### 4.1 The on-call's triage (the numbers as the tree)

The pager fires (the eval's block's red field); the triage's walk:

```
THE TRIAGE's TREE (the eval's blocks as the symptom's map)
─────────────────────────────────────────────────────────────────
SYMPTOM: the false_timeout_rate > 0 (the latency's block, red)
  -> THE IMPLICATED MACHINERY: the budget's deadline (08-02's
     arithmetic — the deadline's misfire class)
  -> THE USUAL CAUSES' CHECKLIST (the runbook's entries):
     (a) the matrix's drift? (the decay map's quarterly — was the
         re-measurement skipped? -> the re-derivation, the drill)
     (b) the weather? (the drill's report — was there a documented
         inject in the window? -> the carve-out's check, the SLA's
         clause 5)
     (c) the budget's edit? (the changes' chain — was the deadline
         tuned without the derivation? -> the PR's audit)
  -> THE ACTION's POINTER: the remediation's entry (the budget's
     misfire — the lesson 08-02's §11 + the drill's receipt's
     comparison + the deadline's re-derivation)
```

The tree's form: the *field* (the eval's number — the objective symptom), the *machinery* (the chapter's name — the domain of the causes), the *checklist* (the three usual causes — the 3 a.m.'s walk), and the *pointer* (the action's location — the remediation's section, the drill's entry). The tree's discipline: every leaf is a **tested action** (the remediation's entry cites the drill that rehearsed it; the pointer's target exists in the CI's records) — the runbook's leaf that cites the untested action is the tree's rot.

### 4.2 The incident's command (the fleet as the display)

The incident's live view (the commander's display — the fleet's own records, rendered):

- **The reconciliation's fields, live:** the doctrine's numbers (the goal's completion, the isolation's violations, the merge's number, the false-timeout) — the commander's first glance: *what is red?* (the triage's input).
- **The findings' feed:** the drills' and the red team's findings (the game-day's form — the live rendering of the reports as they land): the *documented* weather, the *blocked* attack, the *typed* breach — the incident's components, named.
- **The merge's story:** the incident's own records (the chains' walk — the 07-06 rendering, incident's edition): the timeline's events, the cause's trail, the attribution's components — the commander's *narrative*, from the records.
- **The roles' adoption (the lineage's form):** the commander (the decision-holder — the fleet's policy's human), the scribe (the records' keeper — the chain's own entries), the comms (the tenants' notifications — the dashboard's typed findings): the ICS's structure, cited as the lineage, adopted as the display's roles.

### 4.3 The decay map, executed (the calendar as the CI's legs)

The 08-12 calendar, *executed* — the maintenance that runs or fails loudly:

```
THE CALENDAR's LEGS (the CI's assertions, the maintenance's guards)
──────────────────────────────────────────────────────────────────────
THE PER-RUN legs (every CI run):
  the battery (the controls re-proven — the suite's own)
  the merge's number (the doctrine's 0 — the composition's test)
  the drift's checks (the weights' pin at the load; the card's
    digest at the serving — the runtime's own legs)
THE QUARTERLY legs (the calendar's CI form — the dated entries):
  the matrix's re-measurement (the drill's receipt vs. the new
    numbers — the deadlines' re-derivation, the PR's record)
  the card's re-review (the intended use's drift — the limits'
    re-statement)
  the data's re-curation (the store's new windows — the rails'
    re-run, the next candidate's substrate)
  the eval's re-baseline (the distribution's drift — the families'
    update, the PR's record)
  the catalogue's re-review (the drills' pass rates — the new
    entries from the incidents, 09-03's protocol)
THE SEMI-ANNUAL legs:
  the f-budget's re-estimation (09-04's reasoning — the version's
    bump, the signature)
```

The *executed* calendar's honesty: the dated entries exist as the CI's *assertions* (the test that checks the *last-run's date* — the overdue leg fails the run, loudly): the maintenance that cannot be skipped silently. The decay map's execution is the doctrine's own *upkeep*, mechanized — the 08-12 manifesto's "the honesty, scheduled," made structural.

### 4.4 The game-day's schedule (the operational calendar)

The game-day (the drills' sweep + the red team + the swap, the scheduled form):

- **The cadence:** the quarterly game-day (the full catalogue's sweep, the red team's deep search, the swap's drill) — the calendar's entry with the *owner* and the *duration*; the monthly *fast* form (the CI's drills, the branch's scenarios) — the every-run legs' extension.
- **The agenda's form:** the drills' sweep (the eight entries — the receipts, the findings), the red team's walk (the three scenarios + the deep search's exploration), the contracts' review (the windows' reports, the disputes' queue), the swap's drill (the gate, the switch, the *rollback*) — the four hours' agenda, the game-day's own receipt.
- **The findings' closure:** the game-day's report (the pass rates, the findings, the actions' owners) — the *next* game-day's first item (the closure's check — the finding's fix verified, the entry's re-run).

### 4.5 The runbook's own honesty (the interface's tests)

The runbook's three honesties:

1. **Every field is cited:** the triage's symptom → the eval's block → the *record's* location (the number's provenance — the 09-07 discipline, the runbook's edition): the field without the path is the opinion.
2. **Every pointer is rehearsed:** the action's target exists in the CI's records (the drill that tested it, the remediation's entry that verified it) — the runbook's test: the pointers' audit (the automated check that every pointer's target exists in the repo's tests — the runbook's own CI leg).
3. **Every action is typed:** the action's entry carries the *form* (the re-derivation's steps, the drill's re-run, the rollback's line — the tested action's recipe, never the "investigate" vagueness) — the runbook's leaves are the *recipes*, and the recipes are the code's own documentation.

## 5. Fundamental Concepts

- **The triage's tree** — the symptom (the eval's field) → the machinery (the chapter's domain) → the checklist (the usual causes) → the pointer (the tested action).
- **The incident's command display** — the reconciliation's live fields, the findings' feed, the merge's story: the fleet's records as the commander's interface.
- **The executed calendar** — the decay map's legs as the CI's assertions: the per-run, the quarterly (dated, failing loudly), the semi-annual.
- **The game-day's schedule** — the drills + the red team + the swap: the quarterly agenda, the findings' closure.
- **The runbook's three honesties** — the cited fields, the rehearsed pointers, the typed actions: the interface's own tests.

## 6. Technical Architecture

```
THE RUNBOOK's PLACE (the season project's runbook module)
──────────────────────────────────────────────────────────────────
   the MACHINERY (the season's builds): the drills · the red
     team · the observability · the serving path
        |
        v
   the TRIAGE's TREE (the eval's blocks -> the machinery -> the
     checklist -> the pointer)  [§4.1 — the data, not the doc]
        |
        v
   the COMMAND's DISPLAY (the reconciliation's fields, live; the
     findings' feed; the merge's story)  [§4.2]
        |
        v
   the EXECUTED CALENDAR (the decay map's legs as the CI's
     assertions — the overdue leg fails loudly)  [§4.3]
        |
        v
   the GAME-DAY's SCHEDULE (the quarterly agenda; the closure's
     check)  [§4.4]
        |
        v
   the RUNBOOK's own TESTS: the pointers' audit (every leaf's
     target in the CI's records) — the interface's CI leg  [§4.5]
```

## 7. Internal Execution Details

The season project's `runbook.py`: the `TriageTree` (the data structure — the entries as the declarative config: the symptom's field, the implicated module, the causes' checklist, the pointer's path — *and the pointer's test's name*, the CI's verification); the `CommandDisplay` (the rendering: the reconciliation's fields from the live run, the findings' feed from the drills' and the red team's chains, the merge's story from the composition's records); the `Calendar` (the decay map's entries with the *last-run's date* — the CI's assertion: the `test_calendar_not_overdue` leg that fails the run when the quarterly's date passes); the `GameDay` (the agenda's runner — the sweep, the search, the swap: the 09-11 composition's scheduled form).

## 8. Diagrams

```
THE 3 A.M.'s WALK (the runbook's use, the honest form)
───────────────────────────────────────────────────────────────
   the PAGER: "the false_timeout_rate: 0.03 (the threshold 0)"
   the TRIAGE: the tree's walk — the field -> the budget's
     machinery -> the checklist:
       (a) the matrix's drift? -> the calendar's check: the
           re-measurement OVERDUE (the leg's date passed — the
           CI's warning was muted) -> THE CAUSE
       (b) the weather? -> the drill's receipt: no inject in the
           window
       (c) the budget's edit? -> the changes' chain: none
   the ACTION: the matrix's re-measurement (the pointer's recipe:
     the drill's entry "latency/slow-disk-3x" re-run with the new
     numbers) -> the deadlines' re-derivation -> the PR's record
   the CLOSURE: the finding's entry (the overdue calendar's cause,
     the fix's verification) — the next game-day's first item
```

## 9. Code Examples

The calendar's executed leg (the maintenance that fails loudly — the lab's core):

```python
class CalendarLeg(BaseModel):
    """The decay map's entry, executable: the check, the interval,
    the last-run's date — the CI's assertion."""
    item: str
    check: str                    # the action's test's name
    interval_days: int
    last_run: str                 # the ISO date (the chain's record)

def assert_not_overdue(leg: CalendarLeg, today: date) -> None:
    """The calendar's own CI leg: the overdue entry fails the run —
    the maintenance that cannot be skipped silently."""
    last = date.fromisoformat(leg.last_run)
    if (today - last).days > leg.interval_days:
        raise AssertionError(
            f"the CALENDAR's OVERDUE: {leg.item!r} — the last run "
            f"{leg.last_run}, the interval {leg.interval_days}d: "
            "the maintenance's date has passed (the decay map's "
            "entry — the 08-12 §4.4 mandate, executed)")
```

The leg's *failing loudly* is the calendar's honesty: the overdue maintenance surfaces in the CI (the run's red), never in the incident's postmortem.

## 10. Practical Engineering Scenarios

**Scenario 1 — The muted warning's cost.** The quarterly matrix's re-measurement was skipped (the calendar's leg muted — the CI's warning ignored in the release's rush); the production's carrier changed (the p99's rise — the 08-02 scenario's realization, unmapped); the false-timeouts begin (the deadline's misfire — the old matrix's arithmetic). The 3 a.m.'s walk: the triage's tree → the checklist's (a) → the calendar's check → the *overdue* leg (the cause, named: the skip). The action: the re-measurement (the drill's re-run with the new numbers), the re-derivation, the PR — and the postmortem's finding: *the warning was the finding* (the muted leg was the incident's predecessor). The fix's double form: the deadlines re-derived *and* the CI's leg unmuted (the warning's enforcement restored — the mute itself now the PR's subject). *The lesson:* the decay map's execution exists precisely for this — the maintenance skipped is the incident scheduled; the loud leg is the cheap predecessor.

**Scenario 2 — The commander's display, used.** The incident's command (the game-day's form, live): the display's first glance — the reconciliation's fields (the isolation's violations: 0 — green; the merge's number: 0 — green; the false-timeout: 0.03 — *red*); the findings' feed (the drill's receipt: the lossy burst, documented — the carve-out's basis; the red team's walk: the attack blocked at the edge 2 — the ledger's update). The commander's decision (the display's *use*): the weather is documented (the carve-out holds — no tenant's remedy due), the fleet's response is within the bounds (the tripwires unpassed) — the *decision*: the monitor continues, the tenants notified (the dashboards' typed findings), the postmortem's entry. The display's honesty: the decision was made from the *records* (the receipts, the findings, the fields — all cited), and the command's own entry joins the chain (the decision's record — the incident's closing form). *The lesson:* the incident's command is the *reading* of the machinery's output — the display that cites its records is the command that survives the dispute.

**Scenario 3 — The pointers' audit.** The runbook's own CI leg runs: the pointers' audit (the automated check — every tree's leaf's target exists in the repo's tests). The audit *fails*: the triage's entry for the `byzantine` block (the vote's stall) points to the remediation's section — the section exists, but the *drill* it cites (the vote's re-run scenario) was never scripted (the pointer's target: the lesson's §18 question, not the test). The fix: the drill scripted (the vote's stall's fixture — the withholding's variant at the deadline's edge), the four-part assertions, the pointer updated (the target: the new test). The audit's re-pass: every leaf rehearsed. *The lesson:* the runbook's rot is the *unrehearsed pointer* — the leaf that cites the literature instead of the drill — and the pointers' audit is the runbook's own honesty, machine-checked.

## 11. Common Mistakes

1. **The literature's runbook** — the narrative's "best practices" (the doc that reads well and points nowhere): the runbook is the *interface* — the tree's data, the pointers' targets, the tested recipes.
2. **The vague leaf** — "investigate the latency" (the action without the form): the leaf is the *recipe* (the checklist's steps, the drill's entry, the re-derivation's walk) — the vagueness is the 3 a.m.'s time tax.
3. **The calendar's silent skip** — the quarterly's leg muted (the warning ignored): the executed calendar's whole point is the *loud* leg; the mute is the incident's scheduling.
4. **The display's opinion** — the commander's "summary" (the fleet's *interpretation* instead of the fields): the display is the *records'* rendering — the fields, the findings, the story from the merge; the opinion is the commander's own (made *from* the display, never *in* it).
5. **The un-rehearsed pointer** (the scenario 3's rot) — the leaf citing the lesson's text instead of the test: the pointers' audit is the guard, and the unrehearsed leaf is the runbook's own gap.
6. **The game-day's theater** — the agenda that always passes (the gentle drills, the known attacks, the swap without the rollback): the game-day is the *exam* — the catalogue's findings, the search's exploration, the *rehearsed* rollback; the theater is the confidence's anti-form.

## 12. Security Implications

- **The runbook as the insider's map:** the tree's entries (the machinery's domains, the causes' checklists) are the fleet's *weakness map* if leaked: the runbook's access is the internal's scope (the 09-07 audiences' form — the internal's fullness, the tenants' bounds), and the pointers' targets are the repo's own (the open tests, the scoped tree).
- **The pager's spoofing:** the triage's *input* (the eval's red field) is the attack's newest surface (the forged alarm — the field's corruption that triggers the *wrong* action's pointer): the defense is the fields' own provenance (the cited records — the 09-07 discipline: the number's path), and the runbook's *first* step is the verification (the field's record's check — the two-record doctrine, pager's edition).
- **The calendar's coercion:** the overdue leg's *waiver* (the "we'll do it next week" — the maintenance's social engineering): the waiver is the PR's own subject (the dated entry's amendment — the governance's form, never the mute), and the executed calendar's *test* is the waiver's honest record.

## 13. Performance Considerations

- **The triage's cost:** the tree's walk (the config's read, the checklist's checks — the records' queries) — the milliseconds: the on-call's *time* is the runbook's own metric (the 3 a.m.'s resolution in minutes, the tree's depth the design's lever — the shallow tree, the cited paths).
- **The display's rendering:** the reconciliation's fields (the run's summary — already computed), the findings' feed (the chains' recent entries — the merge's own windowed form), the story (the composition's rendering) — the seconds at the academy's scale, the *live* window's form at the production's.
- **The calendar's CI cost:** the legs' assertions (the dates' arithmetic — the microseconds) + the overdue legs' *own runs* (the re-measurement's drill, the re-curation's pass — the quarterly's hours, scheduled): the executed calendar's cost is the maintenance's own — the honest line item, priced.
- **The eval's runbook block (the numbers):** the triage's depth (the tree's levels — the design's audit), the pointers' pass rate (the audit's green), the calendar's legs (the on-time count — the overdue: 0), the game-days' record (the quarterly's receipt — the findings closed) — the family's numbers, the operations' own display.

## 14. Engineering Trade-offs

- **The tree's depth:** the shallow (the symptom → the pointer — the fast walk, the coarse routing) vs. the deep (the checklist's branches — the fine diagnosis, the 3 a.m.'s tax): the season's line is the *three-item checklist* (the usual causes — the 80% walk) with the pointer's *depth* (the recipe's completeness) — the coarse routing to the fine recipe.
- **The display's liveness:** the live rendering (the current state — the command's form) vs. the snapshot (the pinned report — the postmortem's form): the two forms serve the two moments (the incident's live view, the review's pinned evidence), and the 09-07 discipline's split applies, runbook's edition.
- **The calendar's strictness:** the hard legs (the overdue fails the CI — the loud form) vs. the soft (the warnings only — the gentle form): the season's line is the hard (the maintenance that cannot be skipped silently), with the *waiver's PR* as the honest exception's path.

## 15. Official References

- The canonical lineage: the SRE books' incident command's vocabulary (the commander's roles, the blameless postmortems — the display's and the closure's ancestors); the ICS's form (the roles' structure — cited as the lineage, adopted as the display's roles); the DORA lineage (the delivery's observability — the calendar's metrics' vocabulary).
- The fetched source (the drills' method — the game-day's agenda's ancestor): the chaos principles (the automation, the continuous — the calendar's own form's source).
- The academy's own anchors: `08-12` (the decay map — the executed calendar's content), `09-02/03` (the drills — the game-day's sweep), `09-05` (the red team — the walk), `09-07` (the observability — the display's discipline), `09-09` (the swap — the game-day's deployment event).

## 16. Practical Exercises

1. **The tree's build** (75 min): the five blocks' entries (the eval's fields → the machinery → the three-item checklists → the pointers) — the lab's §13: the pointers' audit (every leaf's target verified in the tests).
2. **The calendar's execution** (60 min): the legs (the per-run, the quarterly's dated, the semi-annual), the overdue's assertion (the failing loudly), the waiver's PR — the 08-12 mandate, mechanized.
3. **The display's rendering** (45 min): the command's view (the reconciliation's live fields, the findings' feed, the merge's story) — the scenario 2's walk (the decision from the records, the command's own chain entry).

*(The full exercise set: `seasons/season-09/exercises/exercise-09-10.md`.)*

## 17. Knowledge Review

1. The triage's tree's four elements: the symptom, the machinery, the checklist, the pointer — and why must every leaf's target be a *tested* action?
2. The command's display: the three renderings (the fields, the feed, the story) — and the opinion's prohibition (the commander makes from, never in).
3. The executed calendar: the three cadences' legs, the overdue's assertion — and the waiver's honest form.
4. The runbook's three honesties: the cited fields, the rehearsed pointers, the typed actions — name the audit that guards them.
5. The game-day's agenda: the four items, the findings' closure — and the theater's anti-form.

## 18. Chapter Examination

**Question 1 (the tree's authorship):** Write the triage's entry for the `byzantine` block's red field (the vote's stall — the decision's non-completion): the implicated machinery (the quorum's phases), the three-item checklist (the liar's withholding? the deadline's budget? the transcripts' corruption?), and the pointer's recipe (the drill's re-run, the exposure's check, the remediation's walk). Audit your own entry: is the pointer's target a *test* or a text?

**Question 2 (the calendar's failure):** The quarterly's re-measurement is 12 days overdue; the CI's leg failed loudly three times; the release's rush muted it twice. Write the honest postmortem: the incident's predecessor (the muted leg), the fix's double form (the re-measurement AND the mute's restoration), and the waiver's proper path (the PR that would have been honest). What does the loud leg's *existence* prove about the fleet's maturity?

**Question 3 (the honesty, interfaced):** The ops director claims: "our runbook is comprehensive — 200 pages." Write the honest reply: the runbook's measure (the interface — the cited fields, the rehearsed pointers, the tested recipes — the *audit's* green), the literature's tell (the pages' count as the vanity's metric), and the one sentence the 3 a.m. on-call would say (the tree's walk's *minutes* — the real measure).

*(The exam's key, the rubric, and the remediation bank: `assessments/season-09/`.)*

*Chapter 09-10 of the MCP & Agentic AI Engineering Academy's Season 09. The honest notes: the runbook is the interface (the tested recipes, never the literature); the calendar fails loudly (the maintenance that cannot be skipped silently); the game-day is the exam, not the theater. All third-party material cited remains the property of its respective owners.*
