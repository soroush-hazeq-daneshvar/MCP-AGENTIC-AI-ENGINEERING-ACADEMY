# Season 09 — Exercise 09-10: The Operations Runbook

**Lesson:** `seasons/season-09/lessons/09-10-the-operations-runbook.md`
**Lab:** `labs/season-09/lab-09-10-operations-runbook.ipynb`
**Est. total time:** 4–5 hours · **Stack:** Python 3.12, pydantic v2, pytest. Offline, deterministic. The honest note: the runbook is the interface (the tested recipes, never the literature) — the machinery it points to is the simulated harnesses' output; the actual production's events remain the inherited reality. The honest note: the runbook is the interface (the tested recipes, never the literature); the calendar fails loudly.

---

## Exercise 1: The triage's tree (75 min)

**Statement:** The five eval's blocks' entries: the symptom (the field) → the machinery (the chapter's domain) → the three-item checklist (the usual causes) → the pointer (the *tested* action's recipe).

**Deliverables:**
1. `triage.py` — the `TriageTree` (the entries as the declarative config — each with the symptom's field, the implicated module, the checklist's three, the pointer's *test's name*).
2. `test_triage.py` — the entries' completeness (the five blocks covered) and the **pointers' audit** (the lesson's §10 scenario 3): every leaf's target exists in the repo's tests — the unrehearsed pointer (the leaf citing a text instead of a test) injected and *caught*.

**Assertions:**
- Every checklist is the *three-item* form (the 80% walk — the 3 a.m.'s route).
- The pointers' audit is the machine-checked honesty (the leaf's target's verification).

---

## Exercise 2: The calendar's execution (60 min)

**Statement:** The decay map's legs as the CI's assertions: the per-run, the quarterly's *dated* entries (the overdue fails loudly), the semi-annual — and the waiver's honest path.

**Deliverables:**
1. `calendar.py` — the `CalendarLeg` (the item, the check, the interval, the last-run's date) + the `assert_not_overdue` (the lesson's §9 code) + the legs' config (the 08-12 map's entries, the 09-10 additions).
2. `test_calendar.py` — the three:
   - **The green legs:** the per-run's legs current, the quarterly's dates within.
   - **The overdue's loud failure:** the dated leg 12 days past — the `AssertionError` with the item, the date, the mandate (the maintenance that cannot be skipped silently).
   - **The waiver's PR:** the honest exception (the dated entry's amendment — the version, the reasoning, the signature) vs. the *mute* (the anti-form, caught by the leg's own persistence).

**Assertions:**
- The overdue's message names the *mandate* (the 08-12 §4.4 — the doctrine's own citation).
- The waiver's form is the PR (never the mute) — the exception's governance.

---

## Exercise 3: The command's display (60 min)

**Statement:** The incident's display: the reconciliation's live fields (the commander's first glance — *what is red?*), the findings' feed (the drills' and the red team's records, rendered as they land), the merge's story (the incident's timeline from the chains) — the decision made *from* the display, the command's own entry joining the chain.

**Deliverables:**
1. `display.py` — the `CommandDisplay.render(team)`: the fields (the doctrine's numbers, live), the feed (the recent findings' records), the story (the merge's windowed rendering).
2. `test_display.py` — the scenario 2's walk: the red field (the false-timeout) spotted, the feed's citation (the documented inject — the carve-out's basis), the decision's record (the commander's entry — the chain's own form), and the *opinion's* prohibition (the display renders the records; the commander decides from them — the test asserts the display's data is the records' pure function).

**Assertions:**
- The display's every field cites its record (the 09-07 discipline, command's edition).
- The command's own entry joins the chain (the decision's record — the incident's closing form).

---

## Exercise 4: The game-day's agenda (30 min)

**Statement:** The quarterly's agenda: the four items (the sweep, the search, the disputes' review, the swap) — the findings' closure as the *next* agenda's first item.

**Deliverables:**
1. `agenda.md` — the agenda's form: the four items with the owners and the durations, the closure's check (the previous game-day's findings — the fixes verified, the entries re-run), and the theater's anti-form named (the always-passing agenda is the confidence's anti-form).

**Assertions:**
- The closure's check is the *first* item (the findings' verification before the new sweep).
- The agenda's honest form includes the *expected findings* (the game-day is the exam — the findings are the harvest, not the embarrassment).

---

## Grading

| Exercise | Points | Pass |
|---|---|---|
| 1 (the triage) | 30 | the three-item checklists; the pointers' audit |
| 2 (the calendar) | 30 | the loud failure; the waiver's PR |
| 3 (the display) | 25 | the records' pure function; the command's entry |
| 4 (the agenda) | 15 | the closure first; the exam's honest form |

**Total: 100 · Pass ≥ 80.**
