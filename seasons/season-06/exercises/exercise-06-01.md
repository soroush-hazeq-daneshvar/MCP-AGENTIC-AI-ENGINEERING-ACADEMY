# Season 06 — Exercise 06-01: Topologies and the Decision

**Lesson:** `seasons/season-06/lessons/06-01-from-one-agent-to-many-topologies-and-the-decision.md`
**Lab:** — (this chapter has no notebook; the exercise set is its lab)
**Est. total time:** 4–6 hours · **Stack:** Python 3.12, pydantic v2, pytest. Offline, deterministic.

---

## Exercise 1: The System Design Document — the Fleet Incident Response Team (90 min)

**Statement:** Produce the season project's design document, using the chapter's §6 template: (1) the task decomposition, with the "could one agent do it?" test applied to each sub-task; (2) the delegation graph — nodes and edges, each edge labeled with its payload and authority; (3) the topology choice, justified against §4.3's five canonical failure modes; (4) the per-agent contract (role, tools, scopes, budget, termination) for the supervisor and the three specialists; (5) the coordination contract — which seams are message-shaped and which are board-shaped; (6) the security floor — the per-agent gates plus the delegation attack surface; (7) the evaluation plan — what "the team worked" will mean, measured.

**Expected deliverable:** `docs/team-design.md` (the project will be built against it in the season's later chapters).

**Acceptance criteria:**
- The decomposition names at least one sub-task where the cheap alternative (one agent + fan-out) was tried or measured, per the four-buys test.
- The delegation graph is drawn (text/ASCII acceptable) with the supervisor holding **no** fleet scopes.
- The topology choice names the failure mode it accepted (not just the one it avoided).

**Hints:**
- Start from §4.6's seed audit — the Infrastructure Agent is the "one agent" baseline.
- The workflow-vs-system test (§4.4) is the document's §1: if the graph closes, stop and write the workflow instead.

**Estimated time:** 90 minutes.

---

## Exercise 2: The closed-graph audit — workflow or system? (45 min)

**Statement:** Take the tier-1 triage pipeline (§10.3's scenario): intake → classify → enrich → route → close, with the classification as the only model decision. Enumerate its delegation graph. Then do the same for the 40-host diagnosis (§10.1) and for diagnose→remediate→report (§10.2). For each: closed or open? What should be built, and what changes in the *engineering* (testing, audit, failure surface) between the answers?

**Expected deliverable:** `docs/graph-audits.md` — three enumerated graphs, three verdicts, and a one-paragraph "what the verdict buys" per case.

**Acceptance criteria:**
- The triage pipeline is correctly identified as a workflow, with the router as a one-step agent inside fixed code paths.
- The 40-host case is correctly identified as one agent with fan-out (the cheap alternative suffices).
- The third case is the only multi-agent system, and the write-up names which of the four buys is load-bearing.

**Hints:**
- The test is the *shape* of the graph, not the number of prompts.
- For the 40-host case, compute the context budget: 40 × ~80 tokens of observations fits one managed window.

**Estimated time:** 45 minutes.

---

## Exercise 3: The anti-pattern debugger — the "team" that is a workflow in disguise (60 min)

**Statement:** You are handed `anti_patterns/five_agent_system.py`: five prompted roles (intake, classify, enrich, solve, close) invoked in a fixed order by an orchestrator script, marketed as a "five-agent system". Audit it: (a) which of the chapter's definitions does it satisfy, and which does it fail? (b) what are the *real* failure modes of this shape (hint: they are workflow failure modes — silent stage-2 poisoning, no recovery path, fixed-path brittleness); (c) rewrite the marketing honestly and list what the team actually gains by making it a real multi-agent system — or what they lose.

**Expected deliverable:** `docs/disguise-audit.md` with (a), (b), (c) and a verdict: keep-as-workflow or rebuild-as-system, with reasons.

**Acceptance criteria:**
- The audit uses the control-flow definition (does a second reasoner's output select actions?), not prompt-counting.
- The failure-mode list is the workflow's own (not invented multi-agent failures the shape cannot have).
- The verdict is defensible from the four buys / four costs test — not from sophistication preference.

**Hints:**
- Anthropic's category (verified in the lesson): "workflows: systems where LLMs and tools are orchestrated through predefined code paths."
- If you keep it a workflow: what do you *gain*? (Predictability, testability, auditability — say where they come from.)

**Estimated time:** 60 minutes.

---

## Exercise 4: The topology failure-mode drill (45 min)

**Statement:** For each of the five topologies (supervisor, pipeline, peer-to-peer, hierarchical, blackboard): write the canonical failure scenario as a short narrative (3–5 sentences), name the required contract that was missing, and name the control from this season that prevents it. Example shape: "The peer-to-peer mesh deadlocks: agent A waits for B's verification, B waits for A's — no scheduler, no quiescence condition. Contract missing: deadlock freedom. Control: the blackboard's scheduler-as-component (06-04)."

**Expected deliverable:** `docs/topology-drill.md` — five rows: topology, failure narrative, missing contract, the season's control.

**Acceptance criteria:**
- Each failure is *canonical* (the topology's structural weakness, not a generic bug).
- Each control cites the season chapter that builds it.
- The hierarchical row's failure must involve depth (fidelity or budget), and the blackboard row's must involve the read or the scheduler.

**Hints:**
- §4.3's table is the drill's backbone — but the narratives must be your own, concrete to the fleet domain.

**Estimated time:** 45 minutes.

---

## Exercise 5: The Cemri mapping (30 min)

**Statement:** Map the taxonomy's three categories (specification/system design; inter-agent misalignment; task verification) to the season's chapters: for each category, name the two chapters whose controls most directly answer it, and one concrete failure from the category that the season's project *would* exhibit without those controls.

**Expected deliverable:** `docs/failure-mapping.md`.

**Acceptance criteria:**
- All three categories have two chapters each, with a one-sentence justification per mapping.
- The "without the control" failure is specific to the fleet-response domain (not abstract).

**Hints:**
- The paper is the lesson's §4.5 — cite it as the taxonomy's source (arXiv 2503.13657, verified 2026-12-27).

**Estimated time:** 30 minutes.

---

## Exercise 6 (stretch): The decision test as code (60 min)

**Statement:** Implement `decision.py`'s `justify(proposal)` from the lesson's §9.2, plus the missing piece: a `cheap_alternative_tried(proposal)` check that reads a measurements file (`docs/budget-measurements.md`) and rejects a `context_isolation` buy whose measurement is absent. Write the pytest cases: a justified proposal passes; an unmeasured one is rejected with the "apply the cheap alternative first" message.

**Expected deliverable:** `src/decision.py` + `tests/test_decision.py`, all passing offline.

**Acceptance criteria:**
- The four buys and four costs are enumerated in code (the vocabulary is data, not prose).
- The rejection messages name the missing measurement.
- The test suite runs in < 1 second, no network, no model calls.

**Hints:**
- This is the exercise the season project's design review will actually run — make the messages good.

**Estimated time:** 60 minutes.
