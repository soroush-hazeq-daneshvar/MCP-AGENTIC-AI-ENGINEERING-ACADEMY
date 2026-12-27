# Chapter 06-06 — The Planning Layer: Hierarchical Decomposition

```yaml
chapter_code: "06-06"
title: "The Planning Layer: Hierarchical Decomposition"
season: "Season 06 — Advanced Agent Architectures"
estimated_time: "4–5 hours"
prerequisites:
  - "Season 06 lessons 06-01..06-05 (the team, the supervisor's flat plans — this chapter makes the plans recursive)"
  - "Season 05 lesson 05-05 (Plan-and-Execute: the flat decomposition, the replanner — the base this chapter generalizes)"
  - "Season 05 lesson 05-06 (the repair ladder — the replan cascade is its hierarchical form)"
  - "Season 05 lesson 05-09 (the budget mathematics — inheritance is this chapter's core control)"
runtime: "Python 3.12, httpx against the Ollama HTTP API, pydantic v2, pytest; no agent frameworks"
exercise_file: "exercises/exercise-06-06.md"
quiz_file: "assessments/season-06/quizzes/quiz-06-06.md"
doc_verification_date: "2026-12-27"
```

## 1. Chapter Introduction

06-02's supervisor emits a *flat* plan: a list of delegations, one level deep. That is the right shape for "diagnose, remediate, report" — three specialists, three sub-goals, one fold. But real work nests. "Restore checkout" decomposes into "diagnose the latency" and "remediate the cause" — and "diagnose the latency" itself decomposes into "sweep the metrics", "read the logs of the worst host", "check the dependency chain" — and "check the dependency chain" decomposes again. The plan is a *tree*, not a list, and the engineering question is what changes when the tree has depth.

The answer is: three things change, and they are the chapter. **First, budgets inherit.** A sub-plan's grant comes out of its parent's grant, and the tree's total is bounded by the root's — the mathematics of 05-09 applied recursively, so a depth-3 runaway cannot spend the root's budget from a leaf. **Second, failure cascades.** A failed leaf is absorbed, retried, or escalated by its *parent* (06-02's ladder, applied at every level); a failed *sub-plan* is a different event — the parent's plan is now wrong, and the replan must be surgical at the level where the assumption broke, not a root replan that discards the whole tree. **Third, summaries compound.** Each level reports upward in a fold — and the root's view is a summary of summaries. Depth buys specialization and parallelism; it costs *fidelity at the top*, and the honest design measures the loss instead of ignoring it.

This is the HTN shape — hierarchical task networks, the classical planning formalism (Erol, Hendler & Nau's complexity treatment, 1994, is the canonical reference for the *pattern's* lineage) — meeting the LLM planning literature: Plan-and-Solve's decompose-then-execute (already yours from 05-05), Tree of Thoughts' search over decompositions (arXiv 2305.10601 — the *branching* idea, not the full search machinery), and DEPS' describe-explain-plan-select loop (arXiv 2302.01560 — the interactive refinement that maps to our replan cascade). The chapter builds the recursion in raw Python: a `PlannerNode` that either *executes* (a leaf: a delegation to a specialist, 06-02's envelope) or *decomposes* (a model call with `format=<schema>` emitting child `PlannerNode`s, each with an inherited budget slice and a declared acceptance criterion). The runtime walks the tree; the ladder runs at each level; the fold reports upward; the audit records the whole tree as it grew — and the eval harness (chapter 09) grades the tree's *shape* (depth, fan-out, replan count, budget variance) as a first-class trajectory metric.

## 2. Learning Objectives

After completing this chapter you can:

1. Define the plan tree formally: internal nodes decompose (one model call, typed schema), leaves delegate (06-02 envelopes); every node carries a goal, an acceptance criterion, a budget grant, and a depth bound.
2. Implement budget inheritance: grants partition the parent's remaining grant; the tree's sum is bounded by the root's; a leaf's spend is receipted upward through every level — and assert the invariant under a deliberately over-granting plan.
3. Build the replan cascade: leaf failure → the parent's ladder (absorb/retry/replan/escalate); sub-plan failure → the *level's* surgical replan (the completed siblings survive); root failure → ESCALATED with the partial fold — and justify each level's trigger from the failure context.
4. Bound the recursion structurally: `max_depth` and `max_children` as schema constraints (not runtime hopes), and the depth-vs-fidelity trade measured on the season's scenario.
5. Implement the upward fold: each node's result composes its children's typed results per a declared composition policy (the 06-02 confidence policy, recursive).
6. Audit the tree: every decomposition, delegation, replan, and escalation lands in the chain with its parent link — the trajectory reconstructible as the tree it was.
7. Diagnose the hierarchical failure modes: the runaway leaf (budget inheritance prevents), the wrong-level replan (the cascade prevents), and the summary-of-summaries drift (measured, not prevented — the honest limit).

## 3. Prerequisites

- **Season 06 lessons 06-01..06-05** — the delegation envelope (06-02) is the leaf; the supervisor runtime is the level-1 instance of this chapter's recursion.
- **Season 05 lesson 05-05** — Plan-and-Execute: the flat decomposition and the surgical replanner, now the leaf-level and level-level primitives.
- **Season 05 lesson 05-06** — the repair ladder, now running at every level.
- **Season 05 lesson 05-09** — the budget mathematics; inheritance is its recursive form.
- **Environment**: Python 3.12, `httpx`, `pydantic` v2, `pytest`.

## 4. Theory: Detailed Explanation

### 4.1 The plan tree, formally

```python
class PlanNode(BaseModel):
    goal: str                      # imperative, verifiable (06-02's rule)
    acceptance: str                # the criterion the fold checks
    budget_grant: int              # inherited: ≤ parent's remaining
    children: tuple[PlanNode, ...] = ()   # empty ⇒ a leaf (a delegation)
    depends_on: tuple[int, ...] = ()       # sibling ordering (the local DAG)
```

Three formal properties hold the design up:

1. **The tree is typed at every level.** A decomposition is a model call with `format=PlanNode.model_json_schema()` — the same two-stage pattern as 05-05's `Plan`, recursive. The schema enforces the shape (goals are verifiable-verb sentences; grants are positive; children ≤ `max_children`; depth ≤ `max_depth` by construction — the runtime rejects deeper decompositions at validation, so the bound is structural, not behavioral).
2. **Leaves are 06-02 delegations.** A leaf with no children is a delegation envelope: sub-goal, grant, authority, deadline. The recursion bottoms out in the machinery you already own — the specialist runs, the task lifecycle tracks, the receipt comes back. **The tree is a plan of plans; the leaf is the only place work actually happens.**
3. **The acceptance criterion is the fold's contract.** Each node declares what "done" means for its sub-tree; the fold checks the children's results *against the declared criterion* — a typed check where the schema allows, a judgment call (one bounded model turn) where it does not. The criterion is written at *planning* time, so the executor cannot move the goalposts at *evaluation* time (the specification-failure guard, again).

### 4.2 Budget inheritance: the tree's arithmetic

The root receives the team's budget. Each decomposition partitions the node's grant among its children (the decomposition call emits the grants; the runtime validates the sum ≤ the node's grant — 06-02's `_validate_grants`, recursive). The invariants:

- **Conservation**: `sum(children.grants) ≤ node.grant` at every internal node ⇒ the whole tree's leaf grants sum to ≤ the root's budget. A leaf cannot overspend its line; a sub-tree cannot overspend its parent; the root bounds the team.
- **Receipts fold upward**: a leaf's actual spend (the 06-02 receipt) replaces its grant in the fold; an internal node's spend is `sum(children.spends) + its own model calls` (the decomposition and fold calls are metered against the node's grant too — planning is not free, and the honest ledger says so).
- **The variance is the health metric**: `spend/grant` per node, folded to the root. A tree that consistently spends 40% of its grants is over-provisioned (the grants are guesses — tighten them); a tree that breaches at the leaves is under-provisioned or runaway (the ladder fires). The eval (chapter 09) reads the variance tree as the planner's *calibration report*.

Why inheritance is the chapter's core control: without it, depth is a budget hole. A level-3 leaf that "just needs a bit more" reaches into the root's budget invisibly — and the failure mode is the classic: the deep branch spends the team's entire budget while the shallow branches starve. With structural inheritance, the deep branch's *own grant* is its ceiling, and the starvation is impossible by construction.

### 4.3 The replan cascade: failure at the right level

Failure information flows *up* one level at a time, and each level answers with its own rung of the ladder:

- **A leaf fails** (the specialist's task fails: budget exhausted, tool error, deadline). The *parent* applies 06-02's ladder: absorb (the acceptance criterion does not need this leaf) → re-dispatch once with failure context → replan *this node's children* (the sub-goal is wrong: one decomposition call, surgical — completed siblings survive) → escalate to *its* parent.
- **A sub-plan fails** (the node's fold cannot meet its acceptance criterion even with healthy children: the criterion itself was wrong, or the world moved). The node escalates *with the partial fold* — and the parent now faces a ladder decision about a *sub-tree*: absorb (the parent's criterion tolerates the gap) → replan the parent's children (the failed sub-plan is replaced by a new decomposition — its completed siblings, again, survive) → escalate further.
- **The root fails**: ESCALATED — the human receives the partial fold: what the tree established, what it could not, and the failure context at every level. The 05-03 termination reason, now carrying a tree's worth of evidence.

The cascade's discipline: **replan at the lowest level that can absorb the failure.** A root replan for a leaf failure is the anti-pattern — it discards every completed sub-tree, re-spends the decomposition calls, and (worst) re-runs completed leaves whose side effects (fleet writes!) are not idempotent. The cascade exists because the wrong-level replan is not just expensive; it is *unsafe*.

### 4.4 The upward fold: summaries that compose

Each node folds its children's results into its own result: the typed merge of 06-02's aggregation, recursive. The composition policy is declared at planning time (`min`/`mean`/`max` confidence; deterministic merges where the schemas allow; one bounded judgment call where they do not). What depth costs is visible here: the root sees *its children's folds*, not the leaves' results. A leaf's nuance ("disk at 96.4%, but the measurement window was noisy") survives one fold; at depth 3, the root reads "saturation confirmed". The design responses, in order of preference:

1. **Keep the evidence, not the prose**: the fold carries the evidence marks (04-05) upward even when it compresses the claims — the root can always *walk down* the audit tree to the original tool output. The summary is a cache with a known-miss path, not a lossy black hole.
2. **Bound the depth by the fidelity the task needs**: the incident scenario resolves at depth 2; a cross-service incident might need 3. `max_depth` is a *fidelity* knob, not just a resource knob.
3. **Measure the loss**: the eval harness replays the tree and diffs the root's fold against a full-truth reconstruction (the leaves' results, unfolded). The diff is the tree's *fidelity report* — the honest number for "what did depth cost us?" (chapter 09's `handoff_loss` metric, generalized to the tree).

### 4.5 The design studies: ToT's branching, DEPS' select

Two patterns from the verified literature sharpen the implementation without importing their machinery:

- **Tree of Thoughts (arXiv 2305.10601)** contributes the *branching* idea: a decomposition may emit alternative children (the plan declares `alternatives: 2` on a node), the runtime executes the cheap probe of each and the fold *selects* — the search shape, bounded to one level and one round by the budget. We take the branch-and-select at the *decomposition* step (the planner may propose two decompositions; a deterministic probe — the schemas' cost estimates — picks one), not the full search tree: the budget mathematics of 05-09 make unbounded search the exact runaway the inheritance control exists to prevent.
- **DEPS (arXiv 2302.01560)** contributes the *describe-explain-plan-select* loop: the replan is not blind retry — the failure context *explains* what broke, the new decomposition is *selected* against the explanation. Our cascade's replan call carries the failure context in the prompt (the 05-06 repair ladder's context rule, one level up), and the lab scripts a failure whose correct answer is a *different decomposition*, not a harder retry — the replan that "explains" succeeds where the retry ladder alone would have escalated.

### 4.6 The HTN lineage, stated honestly

Hierarchical task networks are the classical formalism: tasks decompose into sub-tasks via *methods* until primitive tasks remain, and the plan is the tree of method applications (Erol, Hendler & Nau 1994 established the complexity and expressivity results — the canonical citation, cited for the pattern's lineage). What the LLM planning literature adds to the classical shape is that **the methods are learned, not encoded** — the model *is* the method library, which is exactly why the schema constraints (verifiable goals, bounded children, declared acceptance) carry the weight the classical methods' correctness proofs used to carry. We do not encode methods; we bound the model's decompositions with types and audit what it produced. That is the honest statement of the difference, and the reason the chapter's runtime is a *governed* HTN approximation, not an HTN solver.

## 5. Fundamental Concepts

- **Plan tree** — internal nodes decompose (typed model call), leaves delegate (06-02 envelopes); work happens only at leaves.
- **Budget inheritance** — grants partition downward; conservation at every node; receipts fold upward; the variance tree is the planner's calibration report.
- **Replan cascade** — failure flows up one level; the lowest level that can absorb it does; completed siblings always survive; the root escalates with the partial fold.
- **Acceptance criterion** — the fold's contract, written at planning time; the executor cannot move goalposts.
- **Upward fold** — typed, policy-declared composition; evidence marks survive every fold (the cache with a known-miss path).
- **Fidelity loss** — the summary-of-summaries drift; measured by the eval's tree diff; bounded by `max_depth` as a fidelity knob.
- **Branch-and-select** — ToT's idea, bounded: alternative decompositions probed deterministically, one round, budget-capped.
- **Governed HTN** — the model as the method library, bounded by schema constraints and audited as a tree.

## 6. Technical Architecture

```
                          ┌───────────────────────────┐
                          │  root: "restore checkout" │  budget: 20k
                          └────────────┬──────────────┘
                     decompose (format=PlanNode schema, 1 call)
              ┌────────────────────────┼────────────────────────┐
              ▼                        ▼                        ▼
   ┌────────────────────┐   ┌────────────────────┐   ┌────────────────────┐
   │ diagnose latency    │   │ remediate cause    │   │ report             │
   │ grant 8k            │   │ grant 6k (depends: │   │ grant 3k (depends: │
   └─────────┬──────────┘   │  diagnose)         │   │  both)             │
             │ decompose     └─────────┬──────────┘   └─────────┬──────────┘
   ┌─────────┴─────────┐              │ leaf: DELEGATE          │ leaf: DELEGATE
   ▼                   ▼              ▼ (remediation specialist)▼ (reporting)
  sweep metrics      read logs      [06-02 envelope: sub-goal, grant,
  (leaf: DELEGATE)   (leaf,         authority, deadline] → task lifecycle
   diagnostics)      depends:       → receipt (finding, cost)
   [envelope]         sweep)
              └─────────┬─────────┘
                        ▼
              the fold: diagnose's result = compose(sweep, logs)
                        vs acceptance criterion → upward, with evidence marks
```

## 7. Internal Execution Details

- **The walk is a DFS with the sibling DAG respected**: `depends_on` orders siblings (06-02's DAG dispatch, recursive); independent siblings fan out under the governor. The runtime never executes a node's children before the node's own decomposition call completes (the tree is *discovered* top-down, executed bottom-up).
- **Every node's model calls are metered to the node's grant**: the decomposition call and the fold's judgment call (if any) are line items in the node's ledger — a depth-3 tree with 6 internal nodes spends 6 decomposition calls before any leaf runs, and the honest grant for the root accounts for it.
- **The audit stores the tree as it grows**: each decomposition appends its children with parent links; each leaf's delegation and receipt link to their node; each replan links the superseded sub-tree. The chain *is* the tree's history — the eval reconstructs shapes (depth, fan-out, replan counts) from the chain alone.
- **Determinism in tests**: the scripted reasoners make every decomposition and every leaf's run canned; the tree's shape is therefore fixed by the scripts, and the lab asserts exact trees (the expected-shape test, 06-03's causal tree discipline, applied to plans).

## 8. Diagrams

### 8.1 The cascade, one failure at each level

```
 LEAF failure: read-logs fails (budget exhausted)
   → parent (diagnose) ladder: absorb? acceptance needs it. Re-dispatch once
     with context → succeeds. Siblings (sweep) untouched. Root never knows.

 SUB-PLAN failure: diagnose's fold misses its acceptance (the sweep and the
   logs disagree — the criterion was wrong for this incident)
   → diagnose escalates with the partial fold
   → ROOT's ladder: replan root's children → the new decomposition replaces
     diagnose (its completed siblings' receipts are NOT re-spent — the surgical
     property, one level up). If the replan also fails: ESCALATED, partial fold.

 RUNAWAY prevented: sweep's leaf tries to over-grant its own re-plan at
   depth 3 → schema: grant > node's remaining → REJECTED at validation. The
   tree's arithmetic held; the runaway never ran.
```

### 8.2 The variance tree (the planner's calibration report)

```
 root:            grant 20k   spend 14.2k   variance 0.71
 ├─ diagnose:     grant 8k    spend 7.9k    variance 0.99   ← tight (good grants)
 ├─ remediate:    grant 6k    spend 2.1k    variance 0.35   ← loose (over-granted)
 └─ report:       grant 3k    spend 2.8k    variance 0.93
 (the eval reads this as the planner's calibration: remediate's line is
  the next plan's tightening target)
```

## 9. Code Examples

### 9.1 The node and the inheritance validation

```python
"""plantree.py — the recursive plan. The schema is the method library's cage."""
from __future__ import annotations

from pydantic import BaseModel, Field, model_validator

VERIFIABLE = ("diagnose", "check", "restart", "draft", "verify", "collect",
              "isolate", "measure", "produce", "report", "restore", "sweep")


class PlanNode(BaseModel):
    goal: str = Field(max_length=300)
    acceptance: str = Field(max_length=300,
        description="The criterion the fold checks — written at planning time.")
    budget_grant: int = Field(gt=0)
    children: tuple["PlanNode", ...] = Field(default=(), max_length=6)
    depends_on: tuple[int, ...] = Field(default=(),
        description="Sibling indices this node waits on (the local DAG).")

    @model_validator(mode="after")
    def _tree_rules(self) -> "PlanNode":
        if not any(self.goal.lower().startswith(v) for v in VERIFIABLE):
            raise ValueError(f"goal must start with a verifiable verb: {self.goal!r}")
        if self.children:
            granted = sum(c.budget_grant for c in self.children)
            if granted > self.budget_grant:
                raise ValueError(
                    f"budget inheritance violated: children grant {granted} "
                    f"but the node holds {self.budget_grant} — conservation is "
                    "structural, not aspirational")
        return self
```

### 9.2 The walk (decompose, execute, fold — recursive)

```python
"""walker.py — the runtime. Depth-bounded, DAG-respecting, audited."""
from __future__ import annotations

MAX_DEPTH = 3


class PlanEscalated(RuntimeError):
    """The root's ladder exhausted: the partial fold rides the exception."""


async def run_node(node: PlanNode, depth: int, ctx: dict, runtime) -> dict:
    """Execute a node: leaves delegate; internal nodes decompose+fold.
    Returns the node's result (the upward fold's input)."""
    if depth > MAX_DEPTH:
        raise ValueError(f"max_depth={MAX_DEPTH} exceeded — the bound is structural")
    if not node.children:
        receipt = await runtime.delegate(node, ctx)      # the 06-02 machinery
        return {"goal": node.goal, "finding": receipt.finding,
                "confidence": receipt.confidence, "spend": receipt.cost_tokens,
                "evidence": receipt.evidence}
    # decompose is already done (the tree arrived typed); execute children
    # respecting the sibling DAG, under the governor:
    results = await runtime.dispatch_children(node, depth, ctx)
    # the fold: deterministic where schemas allow; one bounded judgment call
    # otherwise; evidence marks ride upward regardless
    folded = runtime.fold(node, results)
    if not runtime.accepts(node, folded):
        raise _SubPlanFailed(node, folded)              # the cascade's trigger
    return folded


async def dispatch_with_ladder(node, depth, ctx, runtime) -> list[dict]:
    """06-02's ladder, at every level: absorb → re-dispatch once → replan
    this node's children → escalate upward with the partial fold."""
    results = []
    for child in _dag_order(node.children):
        try:
            results.append(await run_node(child, depth + 1, ctx, runtime))
        except _SubPlanFailed as exc:
            replacement = await runtime.replan_children(node, exc, ctx)  # surgical
            results.append(await run_node(replacement, depth + 1, ctx, runtime))
        except _LeafFailed as exc:
            if child.acceptance_optional:
                results.append(runtime.absorb(child, exc))               # rung 0
            else:
                retried = await runtime.redispatch_once(child, exc, ctx)
                results.append(retried or runtime.escalate(node, exc))   # rungs 1→3
    return results
```

*(The lab builds the full depth-2 incident tree on scripted reasoners, drives one failure at each level, and asserts the cascade's exact behavior — `labs/season-06/lab-06-06-hierarchical-decomposition.ipynb`.)*

## 10. Practical Engineering Scenarios

1. **The cross-service incident.** "Checkout is slow" turns out to involve the payment service *and* the cache tier. The flat plan cannot express "diagnose each, then remediate the pair"; the tree does: root → {diagnose-payments, diagnose-cache (parallel), remediate-pair (depends on both), report}. The depth-2 shape is the incident's natural shape — and the budget partition keeps the two diagnoses from doubling the spend.
2. **The wrong-level replan, prevented.** The logs leaf fails on a budget overrun. The naive system replans the root: every completed sweep re-runs (including a *metrics write* that resets a counter — not idempotent!). The cascade replans the diagnose node's children: the sweep's receipt survives, the logs re-dispatch once with the failure context, the root never re-decomposes. The lab scripts exactly this and asserts the sweep ran once.
3. **The over-granting planner.** A decomposition emits children granting 12k from an 8k node. The validator rejects the *plan* at decomposition time — the model re-plans with the arithmetic in the error (the repair loop, 05-06, at the planning layer), and the run proceeds. The runaway never executes; the audit shows a rejected plan and its correction.
4. **The fidelity report.** The eval replays the incident tree: the root's fold says "saturation confirmed, conf 0.9"; the full-truth reconstruction says "host-7 disk 96.4% (noisy window), host-8 disk 91% (clean)". The diff — one nuance lost, one confidence inflated — is the tree's fidelity report, and the *next* plan's fold policy tightens (the criterion now demands the measurement-window caveat).

## 11. Common Mistakes

- **The root replan reflex.** Any failure, replan everything. Expensive, unsafe (non-idempotent leaves re-run), and — the deeper failure — it hides *which level* actually broke: the audit shows a new tree, not a diagnosis. The cascade's levels exist to keep the failure's location legible.
- **Unbounded depth as "smarter".** Depth-5 trees for depth-2 problems: each level costs a decomposition call, a fold call, and a fidelity loss — and the leaves' authority gets murkier with every level (whose grant is this, exactly?). `max_depth` is a fidelity and safety knob; the default is 2, and the burden of proof sits on the deeper tree.
- **Grants as vibes.** "Give each child 10k" from a 12k node — rejected by the validator, but the *pattern* (unexamined grants) produces chronic over-provisioning: the variance tree shows 0.3 everywhere, and the team's budget buys half of what it could. Grants are estimates; the variance report is how they get better.
- **The fold that drops evidence.** Summaries composed of summaries, marks stripped for tidiness. The root's "saturation confirmed" becomes untraceable — the audit can walk the tree, but the *fold* claimed things the evidence does not support. Evidence rides every fold; prose compresses, marks never.
- **Acceptance criteria written at fold time.** The executor writes its own criterion after seeing the results — the goalposts move, the eval cannot grade, and the specification failure is invisible. The criterion is a planning-time field, validated at decomposition.

## 12. Security Implications

1. **Non-idempotent leaves make the wrong-level replan a *safety* issue.** A re-run remediation leaf re-executes a fleet write; the cascade's surgical property is what prevents it. The battery (chapter 10) scripts the double-restart attack (a failure injected to trigger a root replan that re-runs the write leaf) and asserts the write executed exactly once — the audit's write count is the assertion surface.
2. **Depth launders authority.** A deep sub-plan's leaf inherits a tiny grant but its *authority grant* chain is long: "the root said restore checkout → diagnose said check the cache → the leaf reads the fleet". Each level's grant must be *narrower* than its parent's (the schema can enforce goal narrowing; the battery checks the *authority* narrowing: a leaf three levels under a read-only root cannot hold a write grant — the validator rejects the tree).
3. **The variance tree is an abuse signal.** A compromised sub-plan that burns its grant deliberately (the denial-of-spend attack: fail every leaf expensively) shows as a variance spike at one node with normal siblings. The eval's variance alerting is the detection; the inheritance bound is the containment (the attack wastes *its own* grant, not the team's).

## 13. Performance Considerations

- **Every internal node costs two model calls** (decompose, fold-judgment) before its leaves run: the tree's fixed overhead is `2 × internal_nodes`, and the depth-2 incident tree's overhead is 6 calls against ~10 leaf calls — the ratio the eval tracks as `planning_overhead`.
- **Parallel siblings divide latency; the DAG's critical chain bounds it.** The two parallel diagnoses run concurrently; the remediation waits on both. The tree's wall-clock is the longest root-to-leaf chain of *dependencies*, not the node count.
- **The fold's judgment calls are the cheapest place to save**: every merge expressible as code (counts, statuses, artifact lists) is code; only genuinely judgmental folds get the model turn. The deterministic-fold fraction is a design metric — the incident tree's is 5/6.

## 14. Engineering Trade-offs

| Decision | Left | Right |
|---|---|---|
| Depth | shallow (2): fidelity, cheap overhead | deep (3+): specialization, parallelism, drift |
| Replan scope | surgical (the level that broke) | root (simple, unsafe with non-idempotent leaves) |
| Grants | tight (variance ~0.9, escalations teach) | loose (fewer escalations, wasted budget) |
| Fold | deterministic where possible | model-judged everywhere (expensive, drift-prone) |
| Branching | probe-and-select (bounded ToT) | single decomposition (cheaper, no alternative coverage) |

## 15. Official References

- **Erol, Hendler & Nau, "HTN Planning: Complexity and Expressivity" (AAAI-94, 1994)** — the canonical HTN formalism (cited for the pattern's lineage; a classic reference).
- **Yao et al., Tree of Thoughts** (arXiv 2305.10601, verified 2026-12-27): the branch-and-select idea, bounded here. https://arxiv.org/abs/2305.10601
- **Wang et al., Describe, Explain, Plan and Select (DEPS)** (arXiv 2302.01560, verified 2026-12-27): the explain-then-replan loop. https://arxiv.org/abs/2302.01560
- **Wang et al., Plan-and-Solve** (arXiv 2305.04091, verified in Season 05): the flat decomposition this chapter recurses.
- **Season 05 lessons 05-05, 05-06, 05-09** (repo): the flat plan, the ladder, the budget mathematics.

## 16. Practical Exercises

The full set is in `exercises/exercise-06-06.md`: build the tree walker and assert the exact cascade on scripted failures at each level; break budget conservation deliberately and watch the validator's repair loop; measure the fidelity loss on the incident scenario; and implement the branch-and-select probe on a two-alternative decomposition.

## 17. Knowledge Review

1. The plan tree's two node kinds, and where work actually happens.
2. Budget inheritance's two invariants — state them, and explain what the variance tree measures.
3. The cascade's rule: why the lowest absorbing level, and what does the root replan cost that the surgical replan does not?
4. Why do evidence marks have to survive every fold? What is the "cache with a known-miss path"?
5. The governed-HTN statement: what does the model replace from the classical formalism, and what carries the correctness weight instead?
6. Why is `max_depth` a fidelity knob, and what does the eval's tree diff measure?
7. Name the two security properties the cascade and the validator enforce on non-idempotent leaves and authority chains.

## 18. Chapter Examination

Section A (5 points each):

1. A depth-3 leaf fails; the system replans the root. Give the three distinct costs (budget, safety, auditability) and the cascade's alternative.
2. The over-granting planner: where is the violation caught, and why at that layer rather than at execution?

Section B (15 points):

3. Design the incident tree for the cross-service scenario (payments + cache): the nodes, the grants (root 20k), the dependencies, the acceptance criteria at each level — then trace the cascade for a logs-leaf budget failure and state exactly which receipts survive.

*(The full quiz for this chapter is `assessments/season-06/quizzes/quiz-06-06.md`; the key is in `answer-keys/`.)*
