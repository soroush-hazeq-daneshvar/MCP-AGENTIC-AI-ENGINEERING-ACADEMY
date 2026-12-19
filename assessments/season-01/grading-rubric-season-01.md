# Season 01 Grading Rubric

**Season:** 01 — Software, AI and LLM Foundations  
**Effective:** All Season 01 assessments, including quizzes, project, and final examination.

---

## 1. Per-Chapter Quizzes

Each of the seven chapter quizzes (01-01 through 01-07) is an individual assessment:

- **Points:** 100 points per quiz.
- **Pass threshold:** ≥ 80 points.
- **Structure:** Section A multiple choice (30 pts), Section B short answer (45 pts), Section C code comprehension (25 pts).
- **Rules:** closed-book; answers in learner's own words; no external aids.
- **On failure (< 80):** the learner does **not** re-take immediately. They consult `assessments/season-01/remediation-season-01.md`, identify the specific gap pattern, complete the targeted re-practice exercise(s), wait **at least 24 hours**, then retake the quiz.
- **All seven quizzes must be attempted** before the season project and examination can be submitted for grading.

---

## 2. Season Grade Weights

The final season grade is a weighted composite. Weights follow the academy standard:

| Component | Weight | Source |
|---|---|---|
| **Conceptual knowledge** | 20% | Quiz sections A (MCQ) + B (short answer) across all seven quizzes |
| **Technical knowledge** | 20% | Quiz sections B (short answer) + C (code comprehension); examination technical section |
| **Code comprehension** | 20% | Quiz section C (code comprehension); examination code section |
| **Practical implementation** | 30% | Season project (graded separately with its own rubric in `seasons/season-01/season-project/`); lab notebook completion |
| **Architecture and design** | 10% | Design exercises (from `seasons/season-01/exercises/`); examination architecture section |

All components are scored 0–100; the final season grade is the weighted sum.

---

## 3. Passing the Season

Two conditions must **both** be met:

1. **Overall weighted score ≥ 80%**, and
2. **All seven chapter quizzes attempted** (attempt = submitted answer set, regardless of score; a missing quiz counts as un-attempted).

A learner who meets the attempt requirement but scores 70–79% overall is **below threshold** and must complete remediation before reassessment. A learner who misses one or more quizzes has not met the attempt requirement; the season cannot be assessed until all quizzes are completed.

Progression to Season 02 is gated: the learner must pass Season 01 as defined above, and the learner (or the learner's approved mentor) must explicitly approve advancement. No automatic progression from a failed season.

---

## 4. Scoring Table

| Range | Level | Meaning |
|---|---|---|
| **90–100** | Excellent | Thorough mastery; ready to build and extend the concepts independently. |
| **80–89** | Satisfactory | Solid understanding; minor gaps acceptable; proceed to next season. |
| **70–79** | Needs Work | Significant gaps identified; remediation required; reassessment after remediation. |
| **Below 70** | Unsatisfactory | Fundamental gaps; must repeat chapter-level remediation for affected topics before attempting season reassessment. |

Remediation is not punitive — it is the standard engineering practice of closing gaps before moving to heavier material.

---

## 5. Final Season Examination

The season examination (`assessments/season-01/season-exam-01.md`) is a cumulative assessment covering all seven chapters. It is scored 0–100 and maps to the season grade weights as follows:

| Exam section | Maps to grade component |
|---|---|
| Section A — Conceptual short answer | Conceptual knowledge (20%) |
| Section B — Technical applied problems | Technical knowledge (20%) |
| Section C — Code analysis and debugging | Code comprehension (20%) |
| Section D — Architecture and design scenario | Architecture and design (10%) |

The Practical implementation component is assessed from the season project and lab notebooks, not from the exam. The exam score **replaces** the corresponding quiz-derived portion of the grade — i.e., the final conceptual-knowledge score is the exam Section A result, not a quiz average. The quizzes are formative checks; the exam is the summative measure.

---

## 6. Remediation and Reassessment Flow

```
Quiz score < 80
    │
    ▼
Consult remediation-season-01.md → identify gap pattern(s)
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

All assessments are closed-book. Consulting the answer keys (`assessments/season-01/answer-keys/`) or the remediation file during a quiz or exam attempt is a violation. The answer keys are instructor material — they exist for self-grading **after** submission, not during the attempt. The remediation bank is a post-failure resource, not a study guide to use during the quiz.

The academy operates on professional trust: the learner is expected to follow the rules because the objective is real engineering capability, not a certificate.

---

*End of Season 01 Grading Rubric. Version 1.0 — 2026-12-19.*
