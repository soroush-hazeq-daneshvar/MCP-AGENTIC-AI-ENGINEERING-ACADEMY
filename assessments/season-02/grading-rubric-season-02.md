# Season 02 Grading Rubric

**Season:** 02 — MCP Protocol Engineering (Raw Protocol)
**Effective:** All Season 02 assessments, including chapter quizzes, practical work, and the season examination.

---

## 1. Per-Chapter Quizzes

Each chapter quiz (02-01 through 02-12) is an individual assessment:

- **Points:** 100 points per quiz.
- **Pass threshold:** ≥ 80 points.
- **Structure:** Section A multiple choice (30 pts), Section B short answer (45 pts), Section C code comprehension (25 pts).
- **Rules:** closed-book; answers in learner's own words; no external aids; no consultation of the lessons, the spec corpus, or the answer keys during the attempt.
- **Version discipline:** every protocol-behavior claim in an answer must be consistent with the revision named in the question. An answer that describes legacy (initialize-based) behavior where the question names `2026-07-28`, or vice versa, is wrong for that question — MCP changed materially between revisions, and the quizzes test that precision.
- **On failure (< 80):** the learner does **not** re-take immediately. They consult `assessments/season-02/remediation-season-02.md`, identify the specific gap pattern, complete the targeted re-practice exercise(s), wait **at least 24 hours**, then retake the quiz.
- **All chapter quizzes must be attempted** before the season practical and examination can be submitted for grading.

---

## 2. Season Grade Weights

The final season grade is a weighted composite. Weights follow the academy standard:

| Component | Weight | Source |
|---|---|---|
| **Conceptual knowledge** | 20% | Quiz sections A (MCQ) + B (short answer) across all chapter quizzes |
| **Technical knowledge** | 20% | Quiz sections B (short answer) + C (code comprehension); examination technical section |
| **Code comprehension** | 20% | Quiz section C (code comprehension); examination code section |
| **Practical implementation** | 30% | Season practical (graded separately with its own rubric); lab notebook completion |
| **Architecture and design** | 10% | Design exercises (from `seasons/season-02/exercises/`); examination architecture section |

All components are scored 0–100; the final season grade is the weighted sum.

---

## 3. Passing the Season

Two conditions must **both** be met:

1. **Overall weighted score ≥ 80%**, and
2. **All chapter quizzes attempted** (attempt = submitted answer set, regardless of score; a missing quiz counts as un-attempted).

A learner who meets the attempt requirement but scores 70–79% overall is **below threshold** and must complete remediation before reassessment. A learner who misses one or more quizzes has not met the attempt requirement; the season cannot be assessed until all quizzes are completed.

Progression to Season 03 is gated: the learner must pass Season 02 as defined above, and the learner (or the learner's approved mentor) must explicitly approve advancement. No automatic progression from a failed season.

---

## 4. Scoring Table

| Range | Level | Meaning |
|---|---|---|
| **90–100** | Excellent | Thorough mastery; ready to implement and debug raw-protocol MCP clients and servers independently. |
| **80–89** | Satisfactory | Solid understanding; minor gaps acceptable; proceed to next chapter. |
| **70–79** | Needs Work | Significant gaps identified; remediation required; reassessment after remediation. |
| **Below 70** | Unsatisfactory | Fundamental gaps; must repeat chapter-level remediation for affected topics before attempting season reassessment. |

Remediation is not punitive — it is the standard engineering practice of closing gaps before moving to heavier material.

---

## 5. Season Examination

The season examination is a cumulative assessment covering all Season 02 chapters. It is scored 0–100 and maps to the season grade weights as follows:

| Exam section | Maps to grade component |
|---|---|
| Section A — Conceptual short answer | Conceptual knowledge (20%) |
| Section B — Technical applied problems | Technical knowledge (20%) |
| Section C — Code analysis and debugging | Code comprehension (20%) |
| Section D — Architecture and design scenario | Architecture and design (10%) |

The Practical implementation component is assessed from the season practical and lab notebooks, not from the exam. The exam score **replaces** the corresponding quiz-derived portion of the grade — i.e., the final conceptual-knowledge score is the exam Section A result, not a quiz average. The quizzes are formative checks; the exam is the summative measure.

---

## 6. Remediation and Reassessment Flow

```
Quiz score < 80
    │
    ▼
Consult remediation-season-02.md → identify gap pattern(s)
    │
    ▼
Re-read the exact lesson section for the gap
    │
    ▼
Complete targeted re-practice exercises
    │
    ▼
Wait ≥ 24 hours
    │
    ▼
Retake quiz (new attempt, independently graded)
    │
    ▼
Pass → continue to next chapter
Fail again (score still < 80) → escalate: repeat remediation at greater depth;
    if three attempts fail, loop in a mentor or peer for structured review
```

For the season examination, the same flow applies but with a single retake after remediation; a second exam failure triggers a formal review of season readiness before any further assessment is offered.

---

## 7. Honesty and Integrity

All assessments are closed-book. Consulting the answer keys (`assessments/season-02/answer-keys/`) or the remediation file during a quiz or exam attempt is a violation. The answer keys are instructor material — they exist for self-grading **after** submission, not during the attempt. The remediation bank is a post-failure resource, not a study guide to use during the quiz.

The academy operates on professional trust: the learner is expected to follow the rules because the objective is real engineering capability, not a certificate.

---

## 8. Season-02-Specific Grading Notes

These notes apply to every quiz and exam answer in this season:

1. **Revision precision.** An answer is correct only for the revision it names. The dominant failure mode this season is mixing the 2026-07-28 per-request model with the 2025-11-25 initialize model; graders should read every lifecycle/capability answer with that in mind.
2. **MUST / SHOULD / MAY wording.** Where a question quotes a normative keyword, the answer must preserve the keyword's strength (e.g., "clients MAY call `server/discover`" — not "must"). Upgrading or downgrading a keyword is a substantive error, not a style issue.
3. **Removed vs. deprecated.** Answers treating removed features (initialize handshake, batching, `resources/subscribe`, `ping`) as current, or deprecated features (Roots, Sampling, Logging, HTTP+SSE) as removed, lose the relevant points.
4. **Error codes.** Numeric codes and their meanings must match the 2026-07-28 allocation policy (`-32022` UnsupportedProtocolVersion, `-32021` MissingRequiredClientCapability, `-32020` HeaderMismatch, `-32602` for missing `_meta`/unknown tool/missing resource, legacy `-32002` acceptance).

---

*End of Season 02 Grading Rubric. Version 1.0 — 2026-12-19.*
