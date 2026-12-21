# Season 03 Grading Rubric

**Season:** 03 — SDK-Based Server Engineering (Python & TypeScript)
**Effective:** All Season 03 assessments, including chapter quizzes, practical work, and the season examination.

---

## 1. Per-Chapter Quizzes

Each chapter quiz (03-01 through 03-12) is an individual assessment:

- **Points:** 100 points per quiz.
- **Pass threshold:** ≥ 80 points.
- **Structure:** Section A multiple choice (30 pts), Section B short answer (45 pts), Section C code comprehension (25 pts).
- **Rules:** closed-book; answers in learner's own words; no external aids; no consultation of the lessons, the SDK documentation, or the answer keys during the attempt.
- **Version discipline:** every SDK-behavior claim in an answer must match the pinned versions — Python `mcp` **2.4.0** and TypeScript `@modelcontextprotocol/server` **2.6.0**, both implementing the `2026-07-28` protocol revision with legacy `2025`-era interop. An answer that describes v1 SDK APIs as current (`FastMCP`, `mcp.server.fastmcp.*`, `@modelcontextprotocol/sdk` as the install target), or that mixes the two protocol eras where the question names one, is wrong for that question.
- **On failure (< 80):** the learner does **not** re-take immediately. They consult `assessments/season-03/remediation-season-03.md`, identify the specific gap pattern, complete the targeted re-practice exercise(s), wait **at least 24 hours**, then retake the quiz.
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
| **Architecture and design** | 10% | Design exercises (from `seasons/season-03/exercises/`); examination architecture section |

All components are scored 0–100; the final season grade is the weighted sum.

---

## 3. Passing the Season

Two conditions must **both** be met:

1. **Overall weighted score ≥ 80%**, and
2. **All chapter quizzes attempted** (attempt = submitted answer set, regardless of score; a missing quiz counts as un-attempted).

A learner who meets the attempt requirement but scores 70–79% overall is **below threshold** and must complete remediation before reassessment. A learner who misses one or more quizzes has not met the attempt requirement; the season cannot be assessed until all quizzes are completed.

Progression to Season 04 is gated: the learner must pass Season 03 as defined above, and the learner (or the learner's approved mentor) must explicitly approve advancement. No automatic progression from a failed season.

---

## 4. Scoring Table

| Range | Level | Meaning |
|---|---|---|
| **90–100** | Excellent | Thorough mastery; ready to build, test, and debug SDK-based MCP servers independently. |
| **80–89** | Satisfactory | Solid understanding; minor gaps acceptable; proceed to next chapter. |
| **70–79** | Needs Work | Significant gaps identified; remediation required; reassessment after remediation. |
| **Below 70** | Unsatisfactory | Fundamental gaps; must repeat chapter-level remediation for affected topics before attempting season reassessment. |

Remediation is not punitive — it is the standard engineering practice of closing gaps before moving to heavier material.

---

## 5. Season Examination

The season examination is a cumulative assessment covering all Season 03 chapters. It is scored 0–100 and maps to the season grade weights as follows:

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
Consult remediation-season-03.md → identify gap pattern(s)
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

All assessments are closed-book. Consulting the answer keys (`assessments/season-03/answer-keys/`) or the remediation file during a quiz or exam attempt is a violation. The answer keys are instructor material — they exist for self-grading **after** submission, not during the attempt. The remediation bank is a post-failure resource, not a study guide to use during the quiz.

The academy operates on professional trust: the learner is expected to follow the rules because the objective is real engineering capability, not a certificate.

---

## 8. Season-03-Specific Grading Notes

These notes apply to every quiz and exam answer in this season:

1. **SDK version discipline.** Answers must use the pinned SDK APIs exactly: Python `mcp` 2.4.0 (`from mcp.server import MCPServer`, `@mcp.tool()`, `mcp.run()`, `ToolError` from `mcp.server.mcpserver.exceptions`, `MCPError` from `mcp`) and TypeScript `@modelcontextprotocol/server` 2.6.0 (`new McpServer({name, version})`, `registerTool`, `serveStdio`, `zod/v4`). v1 spellings (`FastMCP`, `mcp.server.fastmcp.*`, `@modelcontextprotocol/sdk` as the v2 install target) are wrong in Season 03 answers.
2. **Era discipline.** The v2 SDKs serve both protocol eras at once — no flag, no second deployment. Answers claiming the developer must configure era switching are wrong. Equally, answers must not claim `resources/subscribe` or the standalone GET stream are how a `2026-07-28` client subscribes: that era uses `subscriptions/listen`, and the SDK's `notify_*` publish methods are the server-side counterpart.
3. **Hints are not security.** Tool annotations (`readOnlyHint` et al.) are behavioural hints for clients; any answer treating them as guarantees, enforcement, or a reason to skip confirmation loses the relevant points.
4. **Error taxonomy.** Graders must keep three paths distinct: `ToolError`/`isError: true` (a *result* the model reads and can retry), `MCPError`/JSON-RPC error (the *request* fails; the model sees nothing), and unexpected exceptions (a crash: `is_error=True` with a sanitized message; traceback only in the server log). Schema violations are tool errors before the handler runs — on both input and output sides.
5. **Schema derivation.** Python derives the input schema from type hints and the output schema from the return annotation; TypeScript takes an explicit Standard Schema (`z.object`) and derives the JSON Schema, pre-handler validation, and handler types from it. Answers that have the developer hand-writing JSON Schema on the high-level APIs, or claiming validation happens inside the handler, lose the relevant points.

---

*End of Season 03 Grading Rubric. Version 1.0 — 2026-12-21.*
