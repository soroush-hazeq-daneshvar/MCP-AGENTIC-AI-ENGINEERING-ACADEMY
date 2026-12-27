# Season 05 Grading Rubric

**Season:** 05 — Agentic AI Fundamentals and Principles (From LLM Applications to Agents, Anatomy of an Agent, The Agent Loop, Tool Selection and Task Decomposition, Planning: ReAct and Plan-and-Execute, Reflection, Human-in-the-Loop, Agent Safety, Context Engineering, the Controlled Agent Loop)
**Effective:** All Season 05 assessments, including chapter quizzes, practical work, and the season examination.

---

## 1. Per-Chapter Quizzes

Each chapter quiz (05-01 through 05-10) is an individual assessment:

- **Points:** 100 points per quiz.
- **Pass threshold:** ≥ 80 points.
- **Structure:** Section A multiple choice (30 pts), Section B short answer (45 pts), Section C code comprehension (25 pts).
- **Rules:** closed-book; answers in learner's own words; no external aids; no consultation of the lessons, the papers, the Ollama API docs, or the answer keys during the attempt.
- **Source discipline:** every claim in an answer must match the sources the lessons cite — this academy's own repo artifacts (the Season 01 tool loop and `OpsAssistantAgent`, the Season 02 protocol bridge, the Season 04 defense stack), the verified research papers (**ReAct**, Shunyu Yao, arXiv 2210.03629; **Plan-and-Solve Prompting**, Lei Wang, arXiv 2305.04091; **Reflexion**, Noah Shinn, arXiv 2303.11366 — research-tier, citable for *patterns* only), and the Ollama API reference for runtime shapes. An answer that invents API behavior, misattributes a design to a paper, or cites **any framework's documentation** (LangChain, LangGraph, CrewAI, OpenAI SDK, the `mcp` SDK) as authority for the agent's design is wrong for that question — Season 05 builds the machine; Season 07 compares the frameworks that automate it.
- **On failure (< 80):** the learner does **not** re-take immediately. They consult `assessments/season-05/remediation-season-05.md`, identify the specific gap pattern, complete the targeted re-practice exercise(s), wait **at least 24 hours**, then retake the quiz.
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
| **Architecture and design** | 10% | Design exercises (from `seasons/season-05/exercises/`); examination architecture section |

All components are scored 0–100; the final season grade is the weighted sum.

---

## 3. Passing the Season

Two conditions must **both** be met:

1. **Overall weighted score ≥ 80%**, and
2. **All chapter quizzes attempted** (attempt = submitted answer set, regardless of score; a missing quiz counts as un-attempted).

A learner who meets the attempt requirement but scores 70–79% overall is **below threshold** and must complete remediation before reassessment. A learner who misses one or more quizzes has not met the attempt requirement; the season cannot be assessed until all quizzes are completed.

Progression to Season 06 is gated: the learner must pass Season 05 as defined above, and the learner (or the learner's approved mentor) must explicitly approve advancement. No automatic progression from a failed season.

---

## 4. Scoring Table

| Range | Level | Meaning |
|---|---|---|
| **90–100** | Excellent | Thorough mastery; ready to design, build, and bound agent loops independently, from scratch. |
| **80–89** | Satisfactory | Solid understanding; minor gaps acceptable; proceed to next chapter. |
| **70–79** | Needs Work | Significant gaps identified; remediation required; reassessment after remediation. |
| **Below 70** | Unsatisfactory | Fundamental gaps; must repeat chapter-level remediation for affected topics before attempting season reassessment. |

Remediation is not punitive — it is the standard engineering practice of closing gaps before moving to heavier material.

---

## 5. Season Examination

The season examination is a cumulative assessment covering all Season 05 chapters. It is scored 0–100 and maps to the season grade weights as follows:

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
Consult remediation-season-05.md → identify gap pattern(s)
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

All assessments are closed-book. Consulting the answer keys (`assessments/season-05/answer-keys/`) or the remediation file during a quiz or exam attempt is a violation. The answer keys are instructor material — they exist for self-grading **after** submission, not during the attempt. The remediation bank is a post-failure resource, not a study guide to use during the quiz.

The academy operates on professional trust: the learner is expected to follow the rules because the objective is real engineering capability, not a certificate.

---

## 8. Season-05-Specific Grading Notes

These notes apply to every quiz and exam answer in this season:

1. **No-framework discipline.** The design authority for the agent is this academy's own artifacts (the Season 01 loop, the Season 02 protocol bridge, the Season 04 controls) plus the verified papers. Any answer that attributes the agent's design to a framework, cites a framework's documentation as authority, or proposes an SDK the season forbids (`mcp` inside the agent; LangChain/LangGraph/CrewAI/OpenAI SDK anywhere in Season 05) is wrong for the claim it supports. Naming a framework for *comparison* is acceptable only where the lesson itself does (Season 07's domain).
2. **Research-tier citation discipline.** The papers are citable for the *patterns* — ReAct for interleaved reasoning-and-acting, Plan-and-Solve for plan-then-execute, Reflexion for the reflection loop — never for implementation claims about this codebase, and never for wire behavior (the Ollama API reference is the only authority for request/response shapes). An answer that says "the paper mandates pydantic" or "ReAct requires a framework" is wrong.
3. **Wire-shape precision.** Where a question touches the Ollama contract, the shapes are part of the answer: `/api/chat` with `tools` / `tool_calls` / `{"role": "tool", "content", "tool_name"}` / `format` = `"json"` or a JSON Schema / `options` (`temperature`, `seed`, `num_ctx`, `num_predict`) / the stats (`prompt_eval_count`, `eval_count`, `eval_duration`). A right idea with the wrong message shape loses the shape's points, not the whole question.
4. **Assertions on controls, not model behavior (Section C and labs).** The scripted-reasoner doctrine: a correct test or code answer asserts on what the machinery did — which requests were made, what executed, what was blocked, what was audited — with the model's decisions scripted. An answer that asserts model behavior (convergence, choice quality) as the test's subject, or that proposes wiring the loop to a live model to make it "deterministic," loses the relevant points.
5. **The observation contract.** Any answer describing tool results entering the transcript must carry the contract: bounded (with an explicit truncation marker), attributed (`tool_name` byte-identical to the `tool_calls` name), provenance-marked. "Append the raw result" loses the contract's points in every question it appears in — this is the season's most-failed check and is graded as such.
6. **Termination and bounds are runtime-owned.** Answers that leave bounding to the model (no cap, no failure threshold, "the model stops when it's done") lose the relevant points. Bounded autonomy means the four termination conditions (goal, cap, failure threshold, human stop) are enforced by the runtime; the two-stage structured finish is the success exit's required artifact.
7. **Read-only-first, inherited.** Season 04's doctrine carries wholesale: writes require an explicit write scope **and** an approval gate, and a tool result never directly triggers a write — regardless of what the model decided. Any Season 05 answer that lets a steered model execute a write loses the relevant points, exactly as in Season 04.
8. **Reasoning chains for Section B.** Section B answers are graded for reasoning chains, not keyword matching: the mechanism named, the failure it prevents, and the boundary it sits at. Partial credit (up to roughly half) for a correct chain with imprecise terminology; zero for a correct-sounding term with no chain. Where a question asks "why," an answer that only restates "what" loses the why's points.
9. **Code-comprehension grading (Section C).** Section C snippets each have a definite set of properties and defects. Graders award per-part points; a learner who finds a real property or defect the key does not list gets credit for it; a learner who invents a defect the code does not have loses the point and should be flagged for the matching remediation pattern.

---

*End of Season 05 Grading Rubric. Version 1.0 — 2026-12-26.*
