# Season 06 Architecture — 04: The Budget's Arithmetic — From Working Memory to the Plan Tree

> Season 06 architecture reference · Companion lessons: 06-06 (inheritance), 06-07 (the stores and paging), 06-09 (the cost family) · Season 05 anchor: 05-09's context budget and 05-04's governor

## 1. One currency, three ledgers

Everything in Season 06 is metered in the same currency — tokens (the 01-11 rule: ~4 chars per token, deterministic, auditable) — and accounted in three ledgers that compose:

1. **The working-memory ledger** (per agent): the context window's budget — the system prompt, the tool array, the history, the observations — managed by 05-09's strategies (truncation, summarization, compression, retention), with deflation as the page-out and the retrieval slice as a declared share.
2. **The specialist's run ledger** (per delegation): the grant in (the envelope's `budget_grant`), the spend out (the receipt's `cost_tokens`) — the specialist's own manager caps the run at the grant.
3. **The plan tree's ledger** (per node, folding to the team): grants partition downward with conservation validated at decomposition; receipts and per-node model calls fold upward; the variance (`spend/grant`) is the planner's calibration report.

The team's budget is the fold of the ledgers — and the eval's cost family reads all three, per role and in aggregate, from the records alone.

## 2. Conservation, stated inductively

The plan tree's core invariant: **at every internal node, the children's grants sum to ≤ the node's grant** (validated at the `PlanNode` parse — the over-granting plan dies before it runs). By induction, the whole tree's leaf grants sum to ≤ the root's budget: each level bounds the next, transitively. The consequence: a depth-3 runaway leaf is bounded by *its own line* — the deepest branch cannot reach the root's budget invisibly; the starvation failure (one deep branch eating the team) is structurally impossible.

The receipts close the loop: a leaf's actual spend replaces its grant in the fold; an internal node's own model calls (decompose, fold-judgment — one each) are metered to its grant too. Planning is not free, and the honest ledger says so.

## 3. The variance tree

`spend/grant` per node, folded to the root — the planner's calibration report:

- **Healthy band** [0.3, 1.0]: the grants are honest estimates; the escalations teach at the right rate.
- **Chronic over-provisioning** (variance ~0.3 everywhere): the grants are guesses nobody examines — the team's budget buys half of what it could; the next plan tightens.
- **Chronic breach**: under-provisioning or a runaway — the ladder fires; the variance tree names the node.

The variance tree is also an **abuse signal** (06-06 §12.3): the denial-of-spend attack (a compromised sub-plan failing every leaf expensively) shows as a variance spike at one node with normal siblings — the eval's alerting reads it, and the inheritance bound is the containment (the attack wastes *its own* grant).

## 4. Paging: the working memory as a managed cache

The memory controller (06-07) makes the working context's fill an explicit budget operation:

- **Page-in is budget-aware retrieval**: the three-factor score (recency × importance × relevance) ranks the stores; the page-in fills a *declared slice* of the run budget (the default: 15%); a top fact that cannot fit is a **ledgered policy failure** (the slice is too small — a config event, not a silent truncation).
- **Page-out is 05-09's deflation**: under the run's own pressure, the strategies fire — the working context demotes while the stores keep everything. The system never "forgets"; it demotes from working.
- **Every store mutation is audited**: writes, consolidations, supersessions, retention — the memory's integrity is a security property, and the chain is its proof.

The retrieval-first inversion is the budget's best friend: the memory-backed context opens with ~1.5k tokens of *relevant* history instead of paying the first incident's replay cost — the two-incident A/B measures the curve bending down.

## 5. The coordination costs (the seams' price list)

The tokens the seams themselves consume — small, explicit, and worth knowing:

| Seam | The cost | The control |
|---|---|---|
| A delegation envelope | ~10² tokens (the sub-goal, the grants, the context) | the context field's selection rule (never the transcript) |
| A result envelope | ~10² (the finding, the receipt, the notes ≤400 chars) | the bounded `notes` |
| A board projection | the reader's declared slice | the budget argument — the truncation is in-band |
| A handoff brief + receipt | ~2×10² (the selected facts, the re-statement) | the selection *is* the summary; the diff is the detector |
| A debate (bounded) | N agents × R rounds ≤ the conflict's grant | the round bound and the grant |
| The supervisor's fixed costs | 2 model calls (decompose, fold) + the specialists' | the plan's `max_length` and the deterministic-fold fraction |

The aggregate read volume (projections + briefs + envelopes) is the system's dominant token sink after the model turns themselves — which is why the slot vocabulary's smallness and the selection rules are *performance* features, not just tidiness.

## 6. The governors (time as a budget)

Two resources besides tokens, governed the same way:

- **In-flight executions**: 05-04's semaphore, at the pool (the team's `max_in_flight`) — the Ollama process's `OLLAMA_NUM_PARALLEL` is the physical floor the governor respects.
- **Wall-clock**: every delegation carries `deadline_ms`; every REQUEST/QUERY carries one; the cooperative-cancel path converts hangs into typed failures. The team's worst case is bounded by the critical chain of deadlines — and the rounds' cap bounds the schedule itself.

**Everything that coordinates gets a grant** — tokens, in-flight slots, rounds, rates, escalation counts. The unbounded coordination resource is both a failure mode (the livelock) and an attack surface (the budget vampire, the escalation flood); the bounds are the armor, and the budget's variance records are the receipt.

## 7. The eval's cost family (the accounting's consumer)

The harness reads the three ledgers and produces: `tokens_total` and per-role, `wall_clock_ms`, the variance tree, `model_calls` per role, `aggregate_rate_events`, the planning overhead ratio (internal nodes' calls against leaf calls), and the deterministic-fold fraction. The baseline report diffs them; the TUNE verdict fires on cost drift even when the task family is green — a well-intentioned change is *priced* before it ships.

The one-sentence summary of the whole document: **the budget is the season's deepest control** — it bounds the runaway, prices the seams, amortizes the memory, detects the abuse, and — through the eval — turns every design decision into a number someone acts on.
