# Season 04 Grading Rubric

**Season:** 04 — Security & Production Hardening (Threat Modeling, Authorization, Token Validation, Edge Security, Injection, SSRF/Confused Deputy)
**Effective:** All Season 04 assessments, including chapter quizzes, practical work, and the season examination.

---

## 1. Per-Chapter Quizzes

Each chapter quiz (04-01 through 04-12) is an individual assessment:

- **Points:** 100 points per quiz.
- **Pass threshold:** ≥ 80 points.
- **Structure:** Section A multiple choice (30 pts), Section B short answer (45 pts), Section C code comprehension (25 pts).
- **Rules:** closed-book; answers in learner's own words; no external aids; no consultation of the lessons, the specification pages, the RFCs, or the answer keys during the attempt.
- **Source discipline:** every protocol claim in an answer must match the sources the lessons cite — the MCP `2026-07-28` authorization specification, the RFCs it builds on (RFC 9728, RFC 8414, RFC 8707, RFC 9207, RFC 7519, RFC 7636, RFC 7591), the OAuth 2.1 draft (`draft-ietf-oauth-v2-1-13`, always cited as a draft), and the pinned SDK docs (`mcp` 2.4.0). An answer that invents protocol behavior, misattributes a claim to the spec, or cites OWASP material as normative is wrong for that question.
- **On failure (< 80):** the learner does **not** re-take immediately. They consult `assessments/season-04/remediation-season-04.md`, identify the specific gap pattern, complete the targeted re-practice exercise(s), wait **at least 24 hours**, then retake the quiz.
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
| **Architecture and design** | 10% | Design exercises (from `seasons/season-04/exercises/`); examination architecture section |

All components are scored 0–100; the final season grade is the weighted sum.

---

## 3. Passing the Season

Two conditions must **both** be met:

1. **Overall weighted score ≥ 80%**, and
2. **All chapter quizzes attempted** (attempt = submitted answer set, regardless of score; a missing quiz counts as un-attempted).

A learner who meets the attempt requirement but scores 70–79% overall is **below threshold** and must complete remediation before reassessment. A learner who misses one or more quizzes has not met the attempt requirement; the season cannot be assessed until all quizzes are completed.

Progression to Season 05 is gated: the learner must pass Season 04 as defined above, and the learner (or the learner's approved mentor) must explicitly approve advancement. No automatic progression from a failed season.

---

## 4. Scoring Table

| Range | Level | Meaning |
|---|---|---|
| **90–100** | Excellent | Thorough mastery; ready to threat-model, authorize, and harden MCP services independently. |
| **80–89** | Satisfactory | Solid understanding; minor gaps acceptable; proceed to next chapter. |
| **70–79** | Needs Work | Significant gaps identified; remediation required; reassessment after remediation. |
| **Below 70** | Unsatisfactory | Fundamental gaps; must repeat chapter-level remediation for affected topics before attempting season reassessment. |

Remediation is not punitive — it is the standard engineering practice of closing gaps before moving to heavier material.

---

## 5. Season Examination

The season examination is a cumulative assessment covering all Season 04 chapters. It is scored 0–100 and maps to the season grade weights as follows:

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
Consult remediation-season-04.md → identify gap pattern(s)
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

All assessments are closed-book. Consulting the answer keys (`assessments/season-04/answer-keys/`) or the remediation file during a quiz or exam attempt is a violation. The answer keys are instructor material — they exist for self-grading **after** submission, not during the attempt. The remediation bank is a post-failure resource, not a study guide to use during the quiz.

The academy operates on professional trust: the learner is expected to follow the rules because the objective is real engineering capability, not a certificate.

---

## 8. Season-04-Specific Grading Notes

These notes apply to every quiz and exam answer in this season:

1. **Spec precision on authorization MUSTs.** Where a question asks what the specification requires, the normative keyword is part of the answer. Graders must not accept a MUST stated as SHOULD (or vice versa) when the question names the requirement: authorization OPTIONAL / HTTP SHOULD conform / STDIO SHOULD NOT; AS MUST implement OAuth 2.1; servers MUST implement RFC 9728 and clients MUST use it for discovery; clients MUST support both AS-discovery mechanisms; clients MUST treat challenged scopes as authoritative; servers MUST validate `Origin`; clients MUST implement PKCE and MUST refuse to proceed when `code_challenge_methods_supported` is absent; proxy servers using static client IDs MUST obtain user consent per dynamically registered client. An answer that gets the substance right but the keyword wrong loses the keyword's points, not the whole question.
2. **Deprecation and draft discipline.** DCR is taught as **deprecated as of `2026-07-28`** with Client ID Metadata Documents as the current path — an answer presenting DCR as the default registration mechanism for new code is wrong. OAuth 2.1 is cited as a draft (`draft-ietf-oauth-v2-1-13`); answers presenting it as a final RFC are wrong. The `iss` parameter's SHOULD is current, with the expected upgrade to MUST noted as future work, not present law.
3. **Security-reasoning credit for Section B.** Section B answers are graded for reasoning chains, not keyword matching. Full credit requires: the threat named concretely (who, what channel, what crosses which boundary), the control matched to the threat, and the failure mode the control prevents. Partial credit (up to roughly half) is available for a correct chain with imprecise terminology; zero reasoning credit is available for a correct-sounding term with no chain ("use defense in depth" with nothing behind it). Where a question asks "why," an answer that only restates "what" loses the why's points.
4. **Threat vs. control separation.** Answers must keep threats (what an attacker achieves), controls (what deterministically prevents it), and hardening (what reduces likelihood) distinct. Treating prompt-hardening, tool annotations, or CORS as a control that carries a guarantee loses the relevant points — annotations are hints, CORS is browser-enforced, and prompt-level instructions are probabilistic.
5. **Source-tier discipline.** OWASP material is supplementary, community-tier — citable for vocabulary and patterns, never as authority for MCP protocol behavior. Protocol claims must trace to the spec pages or RFCs. An answer citing OWASP for a wire-behavior claim is wrong for that claim.
6. **The read-only-first doctrine.** Write operations require an explicit write scope plus an approval gate. Any answer that has a write action gated by a read scope alone, or that lets a tool result directly trigger a write, loses the relevant points — this doctrine is enforced from this season through the capstone.
7. **Code-comprehension grading (Section C).** Section C snippets each have a definite set of defects. Graders award per-defect points for: the defect identified, the concrete attack or failure it enables, and the fix. A learner who finds a real defect the key does not list gets credit for it; a learner who invents a defect the code does not have (e.g., calling a correct prefix check a bypass) loses the point and should be flagged for the matching remediation pattern.

---

*End of Season 04 Grading Rubric. Version 1.0 — 2026-12-21.*
