# Season 06 — Grading Rubric

**Season:** 06 — Advanced Agent Architectures · **Policy:** pass ≥ 80 at every level

---

## 1. Per-Chapter Quizzes

| Component | Points | Notes |
|---|---|---|
| Section A — 6 MC × 5 | 30 | One option only; no partial credit |
| Section B — 3 short × 15 | 45 | Graded against the key's reference answer + guide; partial credit per the guide's splits |
| Section C — 1 code question × 25 | 25 | Part-by-part per the key; the code must be *read*, not recalled |
| **Total / pass** | **100 / 80** | Below 80 → the remediation bank's chapter section, then retake |

**Grading discipline (all quizzes):** answers are graded on the *concept carried*, not phrasing — the keys' "Why" sections name the required concept. The "Traps" in the keys are the common wrong answers: an answer matching a trap's shape earns 0 for that item even if the prose is confident. Short-answer partial credit follows the key's splits; a technically-correct answer that misapplies it (right words, wrong mechanism) earns at most half.

## 2. Season Grade Weights

| Component | Weight | Minimum |
|---|---|---|
| Per-chapter quizzes (12, averaged) | 30% | avg ≥ 80 |
| Season exam | 30% | ≥ 80 |
| Season practical | 30% | ≥ 80 |
| Labs (10 notebooks, executed with validation passing) | 10% | all 10 executed |

**Rationale:** the quizzes verify the reading; the exam verifies the synthesis; the practical verifies the *build* — this is a production season, and the build carries the weight. The labs are a floor (executed, not graded for polish): the §14 validation cells are binary.

## 3. Passing the Season

1. **All 12 quizzes ≥ 80** on average, no more than two individual quizzes below 70 (a third sub-70 routes to full remediation before the retake cycle).
2. **Exam ≥ 80** (Sections A–C closed-book; D and E take-home/design per the exam's rules).
3. **Practical ≥ 80** (tests passing + the report documenting what they prove; the cross-part quality bar applies).
4. **All 10 labs executed** — every notebook's §14 validation cell passing (the student's own runs, not the solutions').

## 4. Scoring Table

| Weighted score | Outcome |
|---|---|
| ≥ 90 | Pass with distinction — the two-gate CI story and the manifesto chapters' artifacts both strong |
| 80–89 | Pass — progression to Season 07 unlocked |
| 70–79 | Conditional — targeted remediation, one retake of the weakest component |
| < 70 | Repeat the season's project track (lessons + labs may be carried over) |

## 5. Season Examination — grading notes

- **Section A (20 × 1):** one or two sentences; grade for the bolded concept. Half-points allowed for partially-correct.
- **Section B (8 × 2.5):** the key's guides award 2.5/2/1.5 tiers — the full tier requires the *mechanism* (named controls, traced paths), not the conclusion.
- **Section C (20):** the code questions are read-the-code; an answer that restates the lesson without engaging the excerpt's specifics caps at half.
- **Section D (30):** all-or-nothing per part *except* a failing assertion with an honest documented finding earns half — the debugging skill is the point of the escape hatch.
- **Section E (10):** design graded per the key's per-row splits; the workflow test must be applied *honestly* (a wrong answer of "multi-agent, obviously" with no test shown caps at 1 of 3 on part (a)).

## 6. Season Practical — grading notes

- The per-task checklists in the key are the rubric: each row is points, summed to the task.
- **The quality bar deductions apply before the total** (instrumentation, model judges, lazy lies, unseeded nondeterminism) — they are discipline, not style.
- **The report is graded as engineering writing:** each part's "what the tests prove" must be one paragraph that a reviewer could act on; a report that restates the test names without the proof earns at most half of the (implicit) report credit embedded in each task's checklist.
- **Retake policy:** one retake of the failed part after remediation; the retake is a *variant* fixture (different seeded incidents, same contracts) — the contracts must transfer, which is the skill the practical certifies.

## 7. Remediation and Reassessment Flow

```
quiz < 80 ─────────► remediation bank (the chapter's section) ──► quiz retake (variant)
exam < 80 ─────────► the key's weakest-section map ─────────────► section-targeted retake
practical < 80 ────► the failed part's chapter + the key's
                      checklist rows ───────────────────────────► the part's variant
two quizzes < 70 ──► full chapter remediation (lesson + lab + exercise) before any retake
< 70 weighted ─────► repeat the project track (lessons/labs carried)
```

**Variant discipline:** every retake is a *variant* — a different seeded fleet, different scripted incidents, the same contracts and assertions. A pass on a variant demonstrates the transferable skill; a pass on the identical fixture demonstrates only the fixture.

## 8. Integrity Notes

- Quizzes and exam Sections A–C are closed-book: the answer keys are instructor material; any key content found in student files is an integrity event (the season's own two-record doctrine, applied to the academy).
- The practical and take-home sections permit the repo and the lessons; they prohibit the keys and *other students' implementations*. The graded artifacts are the tests' passing runs — the report's honesty about findings is part of the grade (the documented-failure escape hatch exists precisely so honesty is never penalized).
- The labs' §14 cells are self-reporting but spot-checkable: the validator's run logs are the artifact (a notebook whose outputs were edited rather than executed fails the spot check).
