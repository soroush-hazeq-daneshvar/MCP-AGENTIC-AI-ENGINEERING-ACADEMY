# Chapter 06-11 — Building the Multi-Agent Runtime

```yaml
chapter_code: "06-11"
title: "Building the Multi-Agent Runtime"
season: "Season 06 — Advanced Agent Architectures"
estimated_time: "6–7 hours"
prerequisites:
  - "Season 06 lessons 06-01..06-10 (every pattern — this chapter assembles them)"
  - "Season 05 season project (the single-agent substrate the runtime replicates per role)"
  - "Season 02 (the wire discipline: the runtime's shapes are protocol-shaped from day one)"
runtime: "Python 3.12, httpx, pydantic v2, pytest; no agent frameworks"
exercise_file: "exercises/exercise-06-11.md"
quiz_file: "assessments/season-06/quizzes/quiz-06-11.md"
doc_verification_date: "2026-12-27"
```

## 1. Chapter Introduction

Ten chapters built the parts: the decision, the supervisor, the channel, the board, the shared fleet layer, the plan tree, the memory, the consensus, the eval, the battery. This chapter assembles them into the thing the season promised: **the multi-agent runtime** — the reference implementation that runs the Fleet Incident Response Team end to end, offline and deterministic, on the scripted reasoners, with every control live and every record kept.

The assembly chapter is where the season's method pays its dividend, and the method is worth naming before the build: *every component was built as a typed contract with its failure modes attached* — so the assembly is mostly *wiring contracts together*, and the places where wiring is hard are exactly the places the design has something to teach. There are four of those places, and they structure the chapter. **The composition root**: one `build_team()` that constructs the roster, the tokens, the pool, the board, the mailboxes, the memory, the supervisor — with the dependency graph explicit and the prohibition enforced at construction (the supervisor's token has no scopes *because the builder gave it none* — the invariant is a construction fact, not a runtime hope). **The run loop, one level up**: Season 05's iteration loop (observe → reason → act, bounded) becomes the *team* loop (schedule → dispatch → collect → fold), with the same termination ladder and the same audit discipline — the recursion of 05-03, now at the system boundary. **The seams' order of operations**: the exact sequence a message, a delegation, a board write, and a fleet call traverse (the defense-in-depth order the battery asserts: view → gate → pool → fleet, with the audit at every hop). **The configuration surface**: everything the season made a policy (weight tables, retrieval slices, budget partitions, bounds) becomes one versioned, auditable config — the system's dials, in one place, with the eval as the only legitimate way to turn them.

The chapter's deliverable is the season project's skeleton — but taught as a *walkthrough*: each module of `fleet-response-team/` is presented with its contract, its construction, and its tests, in the order the builder wires them. By the end, `make test` runs the battery (12/12 attacks refused), `make demo` runs the incident end to end (the scripted team resolving the payment-service OOM with the full paper trail), and `make eval` produces the baseline report — the three commands that define a working multi-agent system in this academy: **the controls proven, the work demonstrated, the quality measured.**

## 2. Learning Objectives

After completing this chapter you can:

1. Write the composition root: `build_team()` with the explicit dependency graph, construction-time invariant enforcement (the supervisor's empty token; the disjoint scope partition; the roster's allowlist), and no hidden singletons.
2. Implement the team run loop: schedule → dispatch → collect → fold, with the termination ladder at the system boundary (goal_complete, iteration_cap, budget_exhausted, escalated, human_stop) and the audit chain as the loop's own transcript.
3. State and enforce the seams' order of operations: the four-path walkthrough (message, delegation, board write, fleet call) with the defense-in-depth order and the audit hop at each boundary.
4. Build the configuration surface: one versioned config (policies, weights, budgets, bounds) loaded at construction, recorded in the audit, and changed only with an eval delta — the dials, governed.
5. Wire the per-role substrates: each specialist as a Season 05-shaped agent (its own loop, gates, budgets, ScriptedReasoner) behind its mailbox and view — the season's recursion, made concrete.
6. Run the three commands and read their outputs as the system's contract: battery green, demo's paper trail, eval's baseline report.
7. Extend the runtime deliberately: the exercise's fourth specialist (a capacity-planning agent) added by touching exactly three files — the roster, the config, the battery — and nothing else (the open/closed property, proven by doing it).

## 3. Prerequisites

- **Season 06 lessons 06-01..06-10** — the patterns; this chapter is their assembly.
- **Season 05 season project** — the per-agent substrate (runtime, gates, budgets, the ScriptedReasoner pattern) each specialist replicates.
- **Season 02** — the wire discipline: every inter-component shape is protocol-shaped (IDs, correlation, error splits), ready for the process boundary without rework.
- **Environment**: Python 3.12, `httpx`, `pydantic` v2, `pytest`.

## 4. Theory: Detailed Explanation

### 4.1 The composition root: invariants as construction facts

The builder is the system's constitution, enforced once, at construction:

```python
def build_team(config: TeamConfig) -> TeamRuntime:
    audit = AuditChain()
    fleet = FleetSimulator(seed=config.fleet_seed)          # 06-05: one shared fleet
    pool = TeamPool(servers={"linuxops": bridge(fleet)}, ...) # one transport
    tokens = issue_tokens(config.roles)                      # the disjoint partition
    assert tokens["supervisor"].scopes == frozenset()         # the prohibition,
    assert tokens["remediation"].can_write is True            # enforced HERE —
    assert all(not t.can_write for k, t in tokens.items()     # a construction
               if k != "remediation")                          # fact, not a hope
    board = Blackboard(slots=config.slots, audit=audit)      # 06-04
    mail = {name: Mailbox(name) for name in config.roles}    # 06-03
    dispatcher = Dispatcher(roster=mail, audit=audit)
    memory = MemoryController(audit=audit)                   # 06-07
    specialists = {name: build_specialist(name, config)       # 06-05 views +
                  for name in ("diagnostics", "remediation", "reporting")}
    supervisor = Supervisor(reasoner=config.supervisor_reasoner(),
                           roster=capability_cards(specialists),  # 06-02
                           audit=audit)
    return TeamRuntime(supervisor=supervisor, specialists=specialists,
                       board=board, dispatcher=dispatcher, pool=pool,
                       memory=memory, audit=audit, config=config)
```

Three properties make the builder more than a convenience. **Invariants are assertions at construction**: the empty supervisor token, the disjoint scopes, the roster's completeness — a misconfiguration dies at build time with a named invariant, not at incident time with a mystery. **The dependency graph is explicit and acyclic**: audit → fleet → pool → tokens → board/mail → specialists → supervisor — the wiring order is the review order, and there are no hidden singletons (every component is injected; every test builds its own). **The config is the only source of policy**: the weight tables, the budget partitions, the bounds — all from `TeamConfig`, versioned, recorded in the audit's first entry (the run's constitution, hashed, so every later record can reference "under config v1.4").

### 4.2 The team loop: Season 05's recursion, at the boundary

The single-agent loop was: observe → reason → act, bounded by caps and budgets, audited per iteration. The team loop is the same shape one level up:

```
schedule (the supervisor's plan, or the board's policy — the topology's choice)
   → dispatch (the DAG walk: delegations to specialists, under the governor)
   → collect (the task lifecycle: working → terminal; the receipts)
   → fold (the aggregation: typed results → the SystemAnswer)
   → check (the termination ladder, at the SYSTEM boundary)
```

The system-level termination ladder mirrors 05-03's reasons with the team's additions: `goal_complete` (the fold met the acceptance), `iteration_cap` (the scheduling rounds exhausted — 06-04's quiescence guard, one level up), `budget_exhausted` (the team's ledger breached — the sum of the members'), `escalated` (a conflict or a sub-plan failure reached the human), `human_stop` (the operator's flag, honored at the next boundary — the same respect as 05-03). Every termination carries the partial fold: what the team established, what it did not, and the audit's tree. **The run's result is a typed `TeamResult`** — termination, report, the delegation tree, the budget ledger, the flags — the eval's input and the operator's artifact, one object.

### 4.3 The seams' order of operations: the four walkthroughs

The assembly's discipline is the *order* the controls fire. Four paths, each walked once in the chapter and asserted by the battery:

1. **A message** (06-03): dispatcher resolves identity → validates the act's payload → routes against the roster → tracks the obligation → delivers to the bounded inbox → audits. Identity first (the spoofing control), validation second (the payload never enters a mailbox malformed), routing third (unknown = loud), the audit last (the delivered fact).
2. **A delegation** (06-02): the plan's validator (grants, roster, authority) → the specialist's view check → the specialist's own gate (scope, approval) → the task lifecycle → the receipt → the supervisor's fold. The authority grant is *intent* at every hop and *token* at the only hop that matters (the gate).
3. **A board write** (06-04): the slot schema → the ownership policy → the lock → the append → the chain record. Schema before ownership (a malformed entry never tests the policy), the lock shortest (no awaits inside), the chain always.
4. **A fleet call** (06-05): the view (the tool is in this agent's allowlist) → the gate (scope + approval) → the per-agent queue → the governor → the shared limiter (per-agent + aggregate) → the pool's `_meta` (the caller's token) → the fleet's own scope check → the fleet's audit. Seven checks, and the battery's assertion is that a scripted attack fails at *exactly the layer the attack targets* — the order is the defense-in-depth proof, made mechanical.

### 4.4 The configuration surface: the dials, governed

Everything the season made a policy lives in one place: the `TeamConfig` — the weight tables (06-08), the retrieval weights and slices (06-07), the budget partitions (06-06), the bounds (rounds, queues, rates), the slot schema and ownership (06-04), the scheduler's triggers (06-04), the scenario suite's version (06-09). Three rules govern the surface: **versioned** (every config change is a commit; the audit's first record names the version — every run is reproducible against its constitution), **audited** (the config's hash is in the chain; a post-incident review answers "which dials were set?" from the record, not from memory), and **eval-gated** (the process rule: no dial turns without a report delta — the config is code, and its "tests" are the battery and the eval). The config surface is the season's answer to the framework question: *the framework's hidden defaults are the dials you cannot see; this runtime's dials are one reviewed file.*

### 4.5 The per-role substrate: the recursion, concrete

Each specialist is a Season 05 agent, wrapped at its boundary — and the wrap is thin *because* the substrate was built right:

- **Its own loop** (05-03): observe → reason → act, its own iteration cap, its own budget manager, its own termination reasons — the specialist is a complete agent, not a function.
- **Its own ScriptedReasoner** in tests (per-role scripts: the diagnostics scripts are the metrics/log turns; the remediation scripts are the approval-and-restart turns) — the system's script is the product of the per-role scripts and the coordination code, deterministic end to end.
- **Its own gates** (05-04/04-08): the scope check against *its* token, the approval gate for the remediation agent's writes — the per-agent controls the battery attacks individually.
- **Its boundary**: the mailbox (its ear), the view (its tool list), the board (its shared picture), the pool (its fleet path) — the four interfaces, each a chapter's contract, each injected by the builder.

The recursion's payoff: a specialist can be developed, tested, and red-teamed *alone* (its scripts, its battery slice), then composed — the composition's tests are the team-level scenarios, and a specialist regression is localized by construction.

### 4.6 The three commands: the system's contract

The runtime is done when its three commands mean what they say:

- **`make test`** — the battery: every scripted attack refused at its layer, every control asserted, the two-record agreement checked on every refusal. Green means *the controls are proven* — this is the security contract.
- **`make demo`** — the scripted incident: the team resolves the payment-service OOM end to end — the plan, the delegations, the board's lineage, the memory's retrieval, the fold, the report — with the full paper trail printed (the audit tree, the budget ledger, the fleet's records). Success means *the work is demonstrated* — this is the functional contract.
- **`make eval`** — the harness over the scenario suite: the four families, the levels, the `pass^k` distribution, the baseline report. The report means *the quality is measured* — this is the engineering contract.

A fourth command exists and is deliberately boring: **`make live`** — the optional Ollama-backed run (the same team, the same controls, real reasoners) — boring because it is *the same system*: the live mode swaps the reasoners and nothing else, and every control that held offline holds live (the guard: the live pre-flight, 05-10's discipline, and the same battery).

## 5. Fundamental Concepts

- **Composition root** — `build_team()`: the explicit dependency graph, construction-time invariants, no singletons; the system's constitution, enforced once.
- **Team loop** — schedule → dispatch → collect → fold → check, with the system-level termination ladder and the typed `TeamResult`.
- **The four walkthroughs** — message, delegation, board write, fleet call: the defense-in-depth order, made mechanical and asserted.
- **Configuration surface** — one versioned, audited, eval-gated config: the dials, governed.
- **Per-role substrate** — each specialist a complete Season 05 agent behind four injected interfaces; developed alone, composed deliberately.
- **The three commands** — battery (controls proven), demo (work demonstrated), eval (quality measured): the runtime's contract.
- **Open/closed by construction** — the fourth specialist exercise: roster + config + battery, nothing else.

## 6. Technical Architecture

```
 build_team(config)  — the composition root (invariants asserted at construction)
      │
      ▼
 ┌───────────────────────────────────────────────────────────────────────┐
 │ TeamRuntime                                                          │
 │  the loop: schedule ─► dispatch ─► collect ─► fold ─► check           │
 │  the termination ladder: goal_complete · iteration_cap ·              │
 │    budget_exhausted · escalated · human_stop                          │
 │  the result: TeamResult (report, tree, ledger, flags)                 │
 └──────┬────────────────────────────────────────────────────────────────┘
        │
        ├── supervisor (scopes ∅) ── the plan (06-02/06-06)
        ├── specialists: diagnostics · remediation · reporting
        │     each: own loop · own gates · own budget · own scripts
        │     behind: mailbox (03) · view (05) · board (04) · pool (05)
        ├── the board (04) + the scheduler (04) — the shared picture
        ├── the memory controller (07) — the stores + retrieval
        ├── the consensus layer (08) — detector · weights · debate · vote
        ├── the fleet pool (05) — identity · limiter · shared cache
        └── the audit chain (04-08) — every hop, both records
                     │
        make test (the battery: 12/12 attacks refused)
        make demo (the incident, end to end, the paper trail)
        make eval  (the suite: families × levels × pass^k → the report)
```

## 7. Internal Execution Details

- **The runtime holds no policy constants**: every number (caps, weights, slices, bounds) comes from the config — the grep test asserts it (no magic numbers in the runtime; the dials are one file).
- **The audit's first record is the constitution**: the config hash, the roster, the token partition, the suite version — every later record references it; a run is reproducible against its own first entry.
- **The team's ledger is the fold of the members'**: the `TeamResult`'s budget block is the variance tree (06-06), the per-role receipts, and the aggregate — the eval reads it directly, no re-derivation.
- **The demo's printed trail is the audit, rendered**: the tree view (delegations, receipts, board lineage), the ledger, and the fleet's records — the same objects the tests assert, pretty-printed for the operator. The demo is not a separate artifact; it is the system's own records, read aloud.

## 8. Diagrams

### 8.1 The incident, end to end (the demo's shape)

```
 goal: "diagnose and remediate the payment-service incident on host-7"
   │
   ▼ the supervisor's plan (validated: grants sum ≤ 20k, roster ✓)
   ├── d1: diagnostics — "check the fleet status and host-7 metrics"
   │      board: saturation (host-7, 96.4%, marks) · oom_evidence (marks)
   │      memory: retrieval pages in the host-7 lesson (relevance .8)
   ├── d2: remediation — "restart payment-service upon approval" (depends d1)
   │      the gate: input_required → the human approves → the write
   │      fleet: restart_service (identity=remediation, scopes=[r,w]) ✓
   │      board: remediation_status (owned slot) ✓
   └── d3: reporting — "draft the postmortem" (depends d1,d2)
          the fold: SystemAnswer (severity, evidence marks, artifacts)
   │
   ▼ termination: goal_complete · 3 delegations · 0 replans · 0 conflicts
     ledger: 14.2k/20k tokens · variance tree healthy
     the paper trail: the audit tree + the fleet's records, agreeing
```

### 8.2 The extension path (the open/closed proof)

```
 ADD: capacity-planning (a fourth specialist)
   1. the roster: the card (finding types, scope class: read-only, cost)
   2. the config: the token (fleet:read), the view, the budget slice,
      the scheduler trigger (saturation@disk>90 → capacity-planning)
   3. the battery: the new agent's slice (its scripts, its attacks)
   ── and NOTHING else: the runtime, the supervisor, the board, the pool,
      the memory, the consensus layer — untouched. The composition root
      wires the new role from the config; the system opens one seat.
```

## 9. Code Examples

### 9.1 The TeamResult and the check

```python
"""runtime.py — the team loop and its typed result."""
from __future__ import annotations

from enum import Enum
from pydantic import BaseModel, Field


class TeamTermination(str, Enum):
    GOAL_COMPLETE = "goal_complete"
    ITERATION_CAP = "iteration_cap"          # scheduling rounds exhausted
    BUDGET_EXHAUSTED = "budget_exhausted"    # the team ledger breached
    ESCALATED = "escalated"                  # a conflict/sub-plan reached the human
    HUMAN_STOP = "human_stop"               # the operator's flag, honored


class TeamResult(BaseModel):
    termination: TeamTermination
    report: dict | None = None               # the folded SystemAnswer
    delegations: int = 0
    replans: int = 0
    conflicts: int = 0
    escalations: int = 0
    budget: dict = Field(default_factory=dict)   # the variance tree + receipts
    flags: tuple[str, ...] = ()
    detail: str = ""


class TeamRuntime:
    def __init__(self, supervisor, specialists, board, dispatcher,
                 pool, memory, audit, config):
        self._supervisor = supervisor
        self._specialists = specialists
        self._board = board
        self._dispatcher = dispatcher
        self._pool = pool
        self._memory = memory
        self._audit = audit
        self._config = config
        self._stop_requested = False

    async def run(self, goal: str) -> TeamResult:
        self._audit.append(tool="team/constitution", decision="executed",
                          args_digest=_digest(self._config.public_view()))
        rounds = 0
        while rounds < self._config.max_schedule_rounds:
            if self._stop_requested:
                return self._finish(TamTermination.HUMAN_STOP, "operator stop")
            rounds += 1
            plan = await self._supervisor.decompose(goal, self._config.team_budget)
            results = await self._supervisor.delegate_all(plan)
            answer = await self._supervisor.aggregate(plan, results)
            if answer.get("status") == "completed":
                return self._finish(TeamTermination.GOAL_COMPLETE,
                                    report=answer, delegations=len(plan.delegations))
            if self._ledger_breached():
                return self._finish(TeamTermination.BUDGET_EXHAUSTED,
                                    "the team ledger breached")
        return self._finish(TeamTermination.ITERATION_CAP,
                            f"{self._config.max_schedule_rounds} rounds")
```

### 9.2 The grep test (the dials, governed)

```python
def test_the_runtime_holds_no_policy_constants():
    """The config is the only source of policy: no magic numbers in the
    runtime's code. The dials are one reviewed, versioned file."""
    import re
    from fleet_response_team import runtime
    src = open(runtime.__file__).read()
    magic = re.findall(r"\b(?:max|cap|limit|budget|threshold|weight)[a-z_]*\s*=\s*\d+", src)
    assert magic == [], f"policy leaked into the runtime: {magic}"
    # and the config's hash is the audit's first record (the constitution):
    team = build_team(TEST_CONFIG)
    first = team.audit.records[0]
    assert first.method == "team/constitution"
    assert first.args_digest == _digest(TEST_CONFIG.public_view())
```

*(The full walkthrough — every module, its contract, and its tests, in wiring order — is the lab: `labs/season-06/lab-06-11-multi-agent-runtime.ipynb`, and the project itself: `seasons/season-06/season-project/fleet-response-team/`.)*

## 10. Practical Engineering Scenarios

1. **The demo run, read as a review.** The operator watches `make demo`'s trail: the plan's grants, the board's lineage, the approval's relay, the fleet's records. The review questions answer from the trail: why did the supervisor grant diagnostics 8k? (the config's partition, versioned) — why did the memory page in the host-7 lesson? (retrieval weights, the relevance score printed) — who restarted the service? (the fleet's record: remediation, scopes [r, w], the approval's delegation_id). The demo is the audit, read aloud.
2. **The misconfiguration, caught at build.** A config gives the supervisor `fleet:read` "for sanity checks". `build_team` refuses: the invariant assertion fires, the error names the invariant (the prohibition), and the fix is the config — never the builder. The constitution holds at construction time; there is no runtime path around it.
3. **The dial turn, eval-gated.** The conflict weight table's `w_corroboration` goes 0.3 → 0.4 (the team trusts corroboration more). The PR carries the battery (green) and the eval delta: L2's conflict resolution improves, cost +2%. The dial turned with evidence; the audit's constitution record shows the new config hash. This is the governance story in one PR.
4. **The fourth specialist.** The capacity-planning agent (8.2): three files touched, the battery extended, the eval's suite gains an L2 that needs it. The open/closed property is not a slogan — it is the composition root's design, proven by the exercise's diff.

## 11. Common Mistakes

- **The god builder.** `build_team()` grows conditionals ("if config.has_memory: ..."), feature flags, and optional wiring — the constitution becomes a menu. The builder wires *the* system; variants are *configs* (the same wiring, different dials), not code paths.
- **Policy leaking into the runtime.** A cap "temporarily" hardcoded, a weight "just for the demo": the grep test exists because this leak is the system's most common rot. The dials are one file; the runtime is dial-free.
- **The demo as a separate script.** A hand-staged demo that doesn't run the real system — the theater anti-pattern. The demo *is* the system's run, rendered from its own records; if the demo needs fakery, the system is not done.
- **Singletons and import-order magic.** The audit, the pool, or the board as module-level globals: the tests cannot build isolated teams, the invariants cannot be asserted per-construction, and the cross-test contamination arrives exactly when the suite grows. Everything is injected; every test builds its own.
- **Skipping the constitution record.** The config hash missing from the audit's first entry: the run is unreproducible against its dials, and the post-incident review's first question ("what was the config?") has no record. The constitution record is one line; skipping it costs the whole forensic story.

## 12. Security Implications

1. **Construction-time invariants are the cheapest security control in the season.** The empty supervisor token, the disjoint scopes, the roster's allowlist — asserted once at build, they cannot be *forgotten* at runtime; the attack that relies on a misconfiguration dies before the system exists. The battery still attacks the running system (construction is not a substitute); the builder guarantees the *floor*.
2. **The config is an attack surface.** A hostile PR that turns a dial (the escalation rate limit up, the debate rounds out) is the quietest attack in the tree — hence the eval gate: every dial turn carries a report delta, and the battery's bounds are config-validated (a config that sets `max_rounds=99` fails the config validator — the bounds have bounds). Governance as a security layer, mechanical.
3. **The composition root is trusted computing base.** It builds the tokens, the pool, and the dispatcher — the components whose integrity everything else assumes. Its code is the shortest, most reviewed module in the project; the exercise's review task reads it line by line with exactly this question: *what does the builder trust, and why?*
4. **The two-record doctrine, preserved in assembly.** The team chain and the fleet chain, wired by the builder to agree on identity and digests — the assembly's job includes not *merging* them (one record is not "simpler"; it is one point of failure for the forensic story).

## 13. Performance Considerations

- **The team's fixed overhead is the coordination, not the agents**: the schedule/dispatch/fold cycle costs microseconds of code and a handful of model calls (the supervisor's decompose + aggregate); the specialists' loops are the token budget. The composition root's wiring cost is *zero* at runtime — it is construction.
- **The governor and the aggregate limiter are the throughput dials**: the team's wall-clock is the critical chain (06-06) under the in-flight caps (06-05) — the config's `max_in_flight` and `aggregate_per_minute` are the two numbers that decide whether the team is fast or merely parallel.
- **The audit's cost is the record rate**: every hop writes a chain entry; the incident's run produces ~40 records (the demo's count). The chain's append is O(1); the verification pass is O(n) — the honest note from 06-10: at system scale (thousands of records), the verification pass becomes the first real "infrastructure" cost, and the pagination design (04-08) is the answer already in the repo.

## 14. Engineering Trade-offs

| Decision | Left | right |
|---|---|---|
| Invariants | construction-time assertions | runtime checks (forgettable, attackable) |
| Policy home | one versioned config | distributed constants (the rot) |
| Builder shape | one system, many configs | feature-flag menus (the god builder) |
| Demo | the system's records, rendered | a staged script (theater) |
| Records | two chains, agreeing | one merged chain (one point of failure) |

## 15. Official References

- **Season 06 lessons 06-01..06-10** (repo): the assembled patterns — this chapter's every section cites them.
- **Season 05 season project** (repo): the per-agent substrate each specialist replicates.
- **MCP Tasks extension + A2A v1.0** (verified 2026-12-27): the delegation and communication shapes the runtime hand-rolls — the protocol studies, assembled.
- **Cemri et al., Why Do Multi-Agent LLM Systems Fail?** (arXiv 2503.13657, verified 2026-12-27): the failure taxonomy the battery maps; the assembly's controls are its answers.

## 16. Practical Exercises

The full set is in `exercises/exercise-06-11.md`: build the composition root with the invariant assertions; walk the four seams' order and assert each layer's refusal; add the fourth specialist (three files, nothing else); and the line-by-line review of the builder as trusted computing base.

## 17. Knowledge Review

1. The composition root's three properties — and why is a construction-time invariant stronger than a runtime check?
2. The team loop's five terminations: which are Season 05's, and which two are new at the system boundary?
3. The four walkthroughs' orders: why does identity resolution come first on the message path, and the view first on the fleet path?
4. The configuration surface's three rules — and which attack does the eval gate stop?
5. Why is each specialist "a complete agent, not a function", and what does that buy in development, testing, and red-teaming?
6. The three commands' contracts: what does each prove, and why does the demo render the audit rather than stage a script?
7. The open/closed proof: which three files does the fourth specialist touch, and why nothing else?

## 18. Chapter Examination

Section A (5 points each):

1. A reviewer asks why the supervisor's token is empty "even though it never calls tools anyway". Answer with the invariant's security story (the construction fact; the steered-supervisor containment).
2. The config validator rejects `max_rounds=99`. Explain the "bounds have bounds" rule and the attack it stops.

Section B (15 points):

3. Walk the fleet-call path's seven checks in order, naming each check's chapter and the attack it refuses — then state the two-record agreement the battery asserts at the end of the path.

*(The full quiz for this chapter is `assessments/season-06/quizzes/quiz-06-11.md`; the key is in `answer-keys/`.)*
