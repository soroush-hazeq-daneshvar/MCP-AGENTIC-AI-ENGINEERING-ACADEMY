# Chapter 10-02 — The Live Drill Connector

```yaml
prerequisites:
  - "Season 10 lesson 10-01 (the bridge's audit — this chapter's contract)"
  - "Season 09 lessons 09-02/03 (the harness, the catalogue — the method translated)"
estimated_time: "3–4 hours"
lab: "lab-10-02-live-drill-connector"
project_anchor: "the connector module (the season project's connector.py)"
```

## 1. Chapter Introduction

Chapter 10-01 built the bridge's law — the method unchanged, the surface swapped — and the fidelity ladder's map. This chapter builds the first adapter: **the live drill connector** — the translation layer that points the S09 harness's method at the real environment's interface. The connector's source is the *fetched target*: the AWS Fault Injection Service's own documentation (2026-12-29) — the experiment template (the blueprint: the actions, the targets, the stop conditions), and the service's own warning, quoted as the adapter's honest frame.

The connector's build is the mapping, not the execution: the academy's catalogue entry (the seeded parameters) becomes the *FIS experiment template's shape* (the action's duration, the target's selection, the stop condition's alarm) — and the mapping is *verified against the target's documentation*, with the execution deferred to the production team (the hand-off's delivery, chapter 10). The connector's own tests run against the *fixture target* (the adapter's test double: the same interface, the recorded rung's injects) — the mapping validated, the wall intact, the first real drill one hand-off away.

The chapter's honest note, riding everything: the connector is the *translation*; the FIS's execution is the production's act; the bridge quotes the target's own pre-production recommendation — the frame is not the academy's invention.

## 2. Learning Objectives

1. Build the connector's mapping: the catalogue entry → the FIS experiment template (the action, the target, the stop condition) — each field's translation named and cited to the target's docs.
2. Build the fixture target: the adapter's test double (the same interface, the recorded rung) — the connector's validation without the wall's crossing.
3. Prove the adapter's contract: the acceptance test (the same drill through the connector → the identical findings; the method unforked).
4. Map the tripwires to the stop conditions: the alarm's threshold as the blast radius's guardrail — the S09 ethics translated to the target's own form.
5. Deliver the hand-off's first protocol: the first real drill's checklist (the template with the team's names, the steady state's fields, the abort's runbook).

## 3. Prerequisites

- **Lesson 10-01** — the bridge's law and the acceptance test: this chapter's contract.
- **Lessons 09-02/03** — the harness and the catalogue: the method the connector translates.
- **The fetched target**: the AWS FIS user guide (fetched 2026-12-29) — the mapping's source, quoted.

## 4. Theory: Detailed Explanation

### 4.1 The mapping (the catalogue entry → the experiment template)

The FIS's own concepts (fetched), mapped to the academy's forms:

```
THE CONNECTOR's MAPPING (the method unchanged, the surface swapped)
──────────────────────────────────────────────────────────────────
the ACADEMY's form          ->  the TARGET's form (the FIS docs)
──────────────────────────────────────────────────────────────────
the catalogue entry         ->  the experiment template (the
  (the entry's id, the          blueprint: the actions, the
  parameters, the expected)      targets, the stop conditions)
the inject's parameters     ->  the ACTIONS (the disruption's
  (the drop rate, the            kind + the DURATION: "each action
  window, the flap's             runs for a specified duration")
  schedule)                   the TARGETS (the resources: "by
                                tags or state" — the reachable
                                set's analogue)
the tripwires (the          ->  the STOP CONDITIONS ("a mechanism
  degradation's bound, the       to stop an experiment if it
  cascade's check)               reaches a threshold that you
                                define as a CloudWatch alarm")
the graceful abort (the     ->  the GUARDRAILS ("automatically
  recorded firing)              rolling back or stopping the
                                experiment if specific conditions
                                are met")
the steady state's capture   ->  the EXPERIMENT's tracking (the
                                status, the progress — the
                                production's own dashboard)
```

The mapping's citation form: every translated field *cites the target's docs* ("the stop condition: the FIS's own concept, quoted") — the mapping is the auditable translation, never the undocumented guess. And the mapping's *untranslated* core: the steady state's fields, the disproof's comparison, the finding's shape — the *method* that survives the swap (10-01's law).

### 4.2 The fixture target (the validation without the crossing)

The connector's tests need a target — and the wall says: not the real FIS. The **fixture target**: the adapter's test double, implementing the *same interface* the mapping declares (the template's shape, the action's start/stop, the alarm's threshold) with the *recorded rung's* injects:

```python
class FixtureFISTarget:
    """The connector's test double: the FIS's interface (the
    template, the actions, the stop conditions), the recorded
    rung's execution — the wall intact, the mapping validated.
    The honest label: the fixture target (the test double), never
    the real service."""
    def create_template(self, mapping: dict) -> str:
        return f"fixture-experiment-{mapping['entry_id']}"

    def start_experiment(self, template_id: str) -> dict:
        # the recorded rung's inject: the fixture executes the
        # mapped action's effect on the S09 fleet (the lossy
        # wrapper) — the same steady state, the same disproof
        return {"experiment_id": f"fx-{template_id}", "status": "running"}

    def check_stop_condition(self, observation: dict) -> bool:
        # the tripwire's analogue: the alarm's threshold
        return observation.get("overhead_pct", 0) > 20.0
```

The fixture's honesty: it *is* the FIS's shape (the template, the stop condition) and it *is not* the FIS (the execution is the recorded rung's wrapper, the honest label rides the output) — the mapping validated against the interface, the crossing deferred. The fixture target is the bridge's own quality gate: the connector that works against the double is the connector that arrives at the real service with the mapping's receipts.

### 4.3 The adapter's contract, proven

The acceptance test (10-01's law, this chapter's proof):

1. **The method's invariants:** the connector's drill produces the *same* `SteadyState`/findings/receipt as the direct S09 run — the adapter translated the inject, not the disproof.
2. **The surface named:** the connector's output declares the target ("the FIS's experiment template, mapped per the 2026-12-29 docs") — never implicit.
3. **The label riding:** the output's fidelity rung ("the fixture target: the recorded rung's execution, the real service pending the hand-off") — the label is the data.

The test's form: the same catalogue entry, run *directly* (the S09 harness) and run *through the connector* (the fixture target) — the findings identical, the acceptance proven. The connector that changes the findings is the fork (10-01's scenario 1), and the test is the fork's catch.

### 4.4 The tripwires' translation (the stop conditions)

The S09 tripwires' ethics, translated to the target's own form:

- **The degradation's bound → the alarm's threshold:** the S09 bound (the overhead ≤ the declared + 20%) becomes the *stop condition's* CloudWatch alarm's threshold — the same arithmetic, the target's own mechanism. The mapping's note: the alarm's threshold is the *operational* form of the tripwire — the S09 `Tripwire` class and the FIS's alarm are the *same guardrail*, two surfaces.
- **The cascade's check → the experiment's scope:** the FIS's targets (the resources by tags) bound the inject's *reach* — the cascade's prevention by the targeting's precision (the lossy link's action targets *the network's path*, never "the whole account").
- **The graceful abort → the guardrail:** the FIS's own auto-stop ("automatically rolling back or stopping") is the graceful abort's target form — the S09 abort's record (the finding, named) maps to the experiment's *state* (the stopped, the reason) — the record's translation is the hand-off's runbook entry (the stopped experiment's postmortem, the bridge's own receipt).

### 4.5 The hand-off's first protocol (the checklist)

The connector's delivery (chapter 10's preview): the **first real drill's checklist**:

```
THE FIRST REAL DRILL's CHECKLIST (the hand-off's protocol)
─────────────────────────────────────────────────────────────────
BEFORE (the planning phase — the target's own recommendation):
  [ ] the steady state's fields mapped to YOUR dashboard (the
      same doctrine numbers, your observability's names)
  [ ] the tripwires' thresholds set as YOUR alarms (the stop
      conditions: the CloudWatch's thresholds — the same bounds)
  [ ] the catalogue's entry chosen (the first drill: the gentlest
      — the baseline drop, never the flap on day one)
  [ ] the pre-production environment confirmed (the target's own
      warning, followed)
THE DRILL:
  [ ] the template created from the connector's mapping (the
      entry's parameters → the actions + the targets)
  [ ] the stop conditions armed (the alarms live BEFORE the start)
  [ ] the experiment started; the steady state watched (the
      dashboard's fields — the disproof's inputs)
AFTER:
  [ ] the findings compared (the control vs. the experimental:
      your dashboard's fields — the S09 disproof, unchanged)
  [ ] the receipt kept (the experiment's log, the template's ID:
      the bridge's own receipt — the mapping's execution, proven)
  [ ] the entry's closure (the finding's fix or the pass's record)
```

The checklist's form: the academy's method, the production's names — and every item's citation (the target's warning followed, the S09 disproof unchanged) is the bridge's own transparency.

## 5. Fundamental Concepts

- **The mapping** — the catalogue entry → the experiment template: every field's translation cited to the target's docs.
- **The fixture target** — the adapter's test double: the same interface, the recorded rung's execution — the mapping validated, the wall intact.
- **The acceptance test** — the same drill through the connector → the identical findings: the fork's catch.
- **The tripwires' translation** — the alarm's threshold (the degradation's bound), the targets' scope (the cascade's prevention), the guardrail (the graceful abort).
- **The hand-off's checklist** — the first real drill's protocol: the planning, the arming, the watching, the receipt.

## 6. Technical Architecture

```
THE CONNECTOR (the translation layer)
───────────────────────────────────────────────────────────
   the CATALOGUE ENTRY (the S09 form: the parameters, the
     watched, the expected, the tripwire's bound)
        |
        v  [the mapping — every field cited to the FIS docs]
   the EXPERIMENT TEMPLATE's SHAPE (the target's form):
     the actions (the kind + the duration) · the targets (the
     tags) · the stop conditions (the alarms' thresholds)
        |
        v  [the fixture target: the test double, the recorded rung]
   the EXECUTION (the wall's side: the fixture's inject on the
     S09 fleet — the same steady state, the same disproof)
        |
        v
   the FINDINGS (the S09 shape, byte-identical) + the LABEL
     ("the fixture target: the recorded rung") + the RECEIPT
     (the experiment's log — the mapping's validation)
        |
        v  [the hand-off: the real service's execution pending]
   the FIRST REAL DRILL's CHECKLIST (ch. 10's delivery)
```

## 7. Internal Execution Details

The season project's `connector.py`: the `ConnectorMapping` model (the entry's fields → the template's shape, each field's `citation` — the FIS's docs' concept, quoted); the `FixtureFISTarget` (the interface's double, the recorded rung's execution — the lossy wrapper over the S09 fleet); the `translate(entry)` (the mapping's pure function: the entry → the template's shape, no side effects); the `run_through_connector(entry)` (the translate → the fixture's start → the S09 disproof — the acceptance test's subject). The connector's own honest label: the module's docstring carries the frame (the FIS's warning, quoted; the execution pending the hand-off).

## 8. Diagrams

```
THE MAPPING's FLOW (one entry, one template)
─────────────────────────────────────────────────────
   the ENTRY: loss/burst-1pct (the drop 1%, the window 200ms,
     the watched: the false-timeout, the expected: the receipt
     within the headroom, the bound: +20%)
        |
   the TRANSLATE (the mapping, cited):
     the action  = "the network's drop: the duration 200ms"
     the target  = "the tagged path (the specialist's route)"
     the stop    = "the alarm: the overhead > 20% of the line"
        |
   the FIXTURE's RUN (the recorded rung): the lossy wrapper on
     the S09 fleet — the steady state captured, the disproof run
        |
   the FINDINGS: [] (the S09 shape) + the LABEL: "fixture-
   recorded" + the RECEIPT: the template's ID, the drops' count
─────────────────────────────────────────────────────────────
   the ACCEPTANCE: the direct run's findings == the connector's
     findings — the method unforked, the bridge proven
```

## 9. Code Examples

The mapping, with the citations (the lab's core):

```python
class ConnectorMapping(BaseModel):
    """The entry → the template: every field's translation CITED
    to the target's docs (fetched 2026-12-29) — the auditable
    translation, never the undocumented guess."""
    entry_id: str
    action: dict          # {"kind": ..., "duration_ms": ...}
    target: dict         # {"selection": "the tagged path"}
    stop_conditions: dict  # {"alarm": ..., "threshold_pct": 20.0}
    citation: str = ("the FIS user guide (fetched 2026-12-29): "
                     "the experiment template — 'it contains the "
                     "actions, targets, and stop conditions'")

def translate(entry) -> ConnectorMapping:
    """The mapping's pure function: the S09 entry → the FIS's
    template shape. The METHOD is untouched (the steady state,
    the disproof are the S09 forms) — only the INJECT's surface
    is translated."""
    return ConnectorMapping(
        entry_id=entry.id,
        action={"kind": f"the {entry.weather_class}'s disruption",
                "duration_ms": entry.parameters.get("window_ms", 200)},
        target={"selection": "the tagged path (the reachable set)"},
        stop_conditions={"alarm": "the overhead's alarm",
                         "threshold_pct": entry.tripwire_bound_pct})
```

The translate is the *pure function* — the mapping has no side effects; the execution (the fixture's or the real service's) is the separate, labeled step: the connector's own hygiene.

## 10. Practical Engineering Scenarios

**Scenario 1 — The mapping's gap.** The team maps the entry's `flap-3x` (the heal-and-break schedule) to the FIS's template and finds *no native action* for the scheduled repetition (the FIS's actions run for a duration; the flap needs the *sequence*). The mapping's honest answer: the gap is *named* (the template's limitation, cited to the docs), and the workaround is the *sequence of templates* (the flap as three chained experiments, each with its own stop conditions — the mapping's composition, documented). The hand-off's checklist gains the note: "the flap's drill requires the chained experiments; the single-template assumption is the gap, named." *The lesson:* the mapping's gaps are as important as its fields — the connector that hides the target's limitations is the bridge that breaks at the first real use; the gap, named, is the hand-off's own honesty.

**Scenario 2 — The alarm's first firing.** The fixture target's run: the lossy wrapper's overhead crosses the bound (the fixture's drop rate set too high — the calibration's error), and the *stop condition* fires (the fixture's alarm's threshold, translated from the S09 bound). The connector's output: the experiment *stopped* (the guardrail's form), the finding recorded (the calibration's — the same finding the S09 tripwire would have made), the receipt kept (the stopped experiment's log). The acceptance test: the *direct* S09 run with the same miscalibration produces the *same* tripwire's firing — the findings match, the translation held through the abort. *The lesson:* the tripwires' translation is proven *by the abort*: the guardrail that fires on the fixture is the guardrail that arrives at the real service, and the abort's record is the same finding, two surfaces.

**Scenario 3 — The production's first morning (the connector's use).** The hand-off delivered; the production team's first drill: the connector's mapping loaded with *their* entry (the gentlest — the baseline drop), the template created in *their* pre-production account, the stop conditions armed (their CloudWatch's alarms, the thresholds from the connector's output). The drill runs; the steady state holds (their dashboard's fields); the receipt kept (their experiment's log — the bridge's first real receipt). The postmortem's entry: "the first real drill: the connector's mapping executed; the findings' shape identical to the academy's fixtures — the bridge held." *The lesson:* the connector's success is the *first real receipt* — the academy's method, the production's execution, the confidence crossing the wall *with the receipts*, never without them.

## 11. Common Mistakes

1. **The execution's crossing** — the connector that launches the real FIS experiment from the academy's tests: the wall is the feature; the connector *maps* and *validates against the double*; the execution is the hand-off's, on the production's watch.
2. **The undocumented mapping** — the template's shape built from the team's memory of the FIS ("it probably works like..."): the mapping cites the fetched docs, every field — the undocumented translation is the un-auditable bridge.
3. **The gap's hiding** — the target's limitations (the flap's sequence, the action's kinds) left implicit: the named gap is the hand-off's honesty; the hidden gap is the first real drill's surprise.
4. **The alarm's absence** — the template without the stop conditions (the "we'll watch it manually"): the target's own guardrails are the tripwires' translation, and the unarmed drill is the blast radius's breach, the target's own form.
5. **The label's omission** — the connector's output without the fidelity's rung ("the fixture target, the recorded rung"): the label is the data; the unlabeled output is the rung's dishonesty.
6. **The method's silent fork** (10-01's mistake, the connector's form) — the adapter that "improves" the steady state's capture: the acceptance test is the catch, and the connector's convenience is the fork's cause.

## 12. Security Implications

- **The connector's own supply chain:** the mapping (the translation layer the production will run) is the *delivered artifact* — the connector's card (the mapping's source, the docs' version, the validation's record) is the bridge's own governance: the adapter arrives with its own receipts, or it does not arrive.
- **The target's credentials:** the real FIS's execution requires the production's credentials — the connector *never* holds them (the fixture target has none; the hand-off's checklist has the production's own credential's step): the bridge's separation is the security's own form (the academy's code, the production's authority — never mixed).
- **The template's reach:** the targets' selection (the tags) bounds the experiment's scope — the connector's mapping defaults to the *narrowest* target (the specific path, never the account-wide wildcard): the blast radius's prevention is the targeting's precision, and the mapping's review checks the scope's field as the security's own gate.

## 13. Performance Considerations

- **The mapping's cost: the pure function's microseconds** — the translate is the config's shaping; the fixture's execution is the S09 run's cost (the seconds); the connector adds *nothing* to the method's runtime (the translation is not the re-implementation).
- **The fixture target's overhead:** the interface's double (the template's creation, the experiment's start/stop) — the in-memory operations, the milliseconds: the validation's cost, the wall's price (and the cheapest line item in the bridge's table).
- **The hand-off's runtime:** the *real* drill's cost (the production's FIS minutes — the service's own pricing, cited from the fetched page) is the production's budget: the connector's output names it (the action's duration, the target's count), and the checklist's "the pricing's awareness" is the hand-off's own cost's transparency.
- **The eval's bridge block:** the connector's contract (the acceptance's three checks), the mapping's citations (the fields' presence), the fixture's runs (the identical findings), the hand-off's completeness — the family's numbers, the adapter's own display.

## 14. Engineering Trade-offs

- **The fixture's fidelity vs. the build's cost:** the double that mimics the FIS's *every* behavior (the state machine, the rollbacks) vs. the minimal interface (the template, the start, the alarm): the season's line is the *minimal + the named gaps* — the double implements the mapping's needs, and the gaps (the FIS's behaviors the fixture does not model) are the hand-off's notes, honestly stated.
- **The chained experiments vs. the single template:** the flap's sequence (the workaround, documented) vs. the "simple" single template (the gap, hidden): the season's form is the *named composition* — the bridge that documents the workaround is the bridge that arrives without the surprises.
- **The connector's generality** (the mapping for "any" chaos tool) vs. the specificity (the FIS's exact shape): the contract + the concrete example (10-01's trade, the connector's form): the general law (the mapping's fields), the specific hand-off (the FIS's checklist) — the *second* target (the k8s's chaos, the other cloud's) is the connector's extension, named as the future's work.

## 15. Official References

- **The fetched target** (the mapping's source, quoted throughout): the AWS FIS user guide (https://docs.aws.amazon.com/fis/latest/userguide/what-is.html — fetched 2026-12-29): the experiment template, the actions, the targets, the stop conditions, the guardrails, the pricing's note — and the service's own warning (the pre-production recommendation), quoted as the bridge's frame.
- **The carried method**: the chaos principles (principlesofchaos.org — fetched 2026-12-29): the four steps the connector translates, unchanged (the method's invariants, the acceptance test's subject).
- The academy's own anchors: `10-01` (the bridge's law — the contract), `09-02/03` (the harness and the catalogue — the method), `09-10` (the runbook — the hand-off's form).

## 16. Practical Exercises

1. **The mapping's build** (90 min): the three entries' mappings (the baseline drop, the clean cut, the slow disk) — each field cited to the fetched docs, the gaps named (the flap's sequence, the composed workaround) — the lab's §13: the acceptance test (the direct vs. the connector's findings, identical).
2. **The fixture's alarm** (60 min): the stop condition's translation (the threshold's arithmetic), the abort's firing on the miscalibrated run, the finding's record — the tripwires' translation, proven by the abort.
3. **The hand-off's checklist** (45 min): the first real drill's protocol, fully fielded (the team's names, the alarms' step, the receipt's keeping) — the connector's delivery, drafted.

*(The full exercise set: `seasons/season-10/exercises/exercise-10-02.md`.)*

## 17. Knowledge Review

1. The mapping's five fields (the entry, the action, the target, the stop condition, the citation): name each and its FIS-docs source.
2. The fixture target: what it is (the double), what it is not (the real service) — and why the mapping's validation against the double is the bridge's own quality gate.
3. The acceptance test's three checks: the invariants, the surface, the label — and the fork's catch's mechanism.
4. The tripwires' translation: the alarm, the scope, the guardrail — and the abort's record as the same finding, two surfaces.
5. The hand-off's checklist's sections: the before (the planning — the target's own recommendation), the drill, the after (the receipt) — and the connector's role in each.

## 18. Chapter Examination

**Question 1 (the mapping's authorship):** Map the `latency/slow-disk-3x` entry to the FIS's template: the action (the kind, the duration), the target (the tags — the *narrowest* selection), the stop condition (the alarm's threshold from the entry's bound), and the citation (the fetched docs' concept). Name the gap (if any) and the workaround's form (the named composition).

**Question 2 (the abort's proof):** The fixture's alarm fires on the miscalibrated run (the drop rate too high). Walk the translation: the S09 tripwire's finding (the calibration's) vs. the fixture's stop condition's record — and prove the acceptance (the direct run's identical firing): the tripwires' translation held *through* the abort. What does the abort's record add that the direct run's does not (the experiment's log — the target's own receipt)?

**Question 3 (the wall's defense, the connector's edition):** The stakeholder: "the fixture target is a fake FIS — why not just call the real service from the tests?" Write the three-part answer: the wall as the feature (the tests' reproducibility — the real service's state cannot be k-formed), the credentials' separation (the academy's code never holds the production's authority), and the hand-off's form (the real drill's protocol — the production's act, the bridge's receipts).

*(The exam's key, the rubric, and the remediation bank: `assessments/season-10/`.)*

*Chapter 10-02 of the MCP & Agentic AI Engineering Academy's Season 10. The honest notes: the connector maps and validates against the fixture double (the recorded rung); the real FIS's execution is the production's act (the target's own warning, quoted); the acceptance test proves the method unforked. All third-party material cited remains the property of its respective owners.*
