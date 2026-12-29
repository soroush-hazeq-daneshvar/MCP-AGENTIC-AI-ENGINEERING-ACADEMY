# Season 08 Labs — Regional Fleets and the Inherited Limits

> The MCP & Agentic AI Engineering Academy — Season 08's lab companion · All labs: **offline, deterministic, CPU-only** — the logical clock (never the wall-clock sleep), the seeded scenarios, the scripted adversaries (honestly noted in every lab).

## The verified setup

- **Python 3.12+ and pydantic v2** — the same stack as the lessons and the project. **No frameworks, no brokers, no PyTorch, no numpy** — the season's weights are pure Python (the constraint is the teacher).
- **The regions are simulated**: the latency matrix in config (the seeded jitter profiles), the logical clock's accounting — no real network, no sleeps. The tests assert the *budgets' arithmetic* and the *machinery's decisions*, never the weather.
- **The adversaries are scripted**: the Byzantine specialist (our own process, honestly noted), the leak attempts (the seeded fixtures) — the tolerance and the isolation are real machinery exercised against the controlled shapes.
- **The run's discipline**: every notebook executes headless in < 30 seconds; the validation is the subprocess-per-notebook form (the season's validator); the reproducibility is the seeded k-form.

## The lab inventory

| Lab | The chapter | The build | The student's §13 |
|---|---|---|---|
| [lab-08-02-latency-budgets.ipynb](lab-08-02-latency-budgets.ipynb) | 08-02 | The matrix, the four-term derivation, the validator's leg, the logical clock, the bands' re-tune | the tiered monitor's build |
| [lab-08-03-quorums-across-distance.ipynb](lab-08-03-quorums-across-distance.ipynb) | 08-03 | The quorum writer/reader, the certificate, the dial, the anti-entropy, the partition | the dial's policy build |
| [lab-08-04-the-inconsistent-liar.ipynb](lab-08-04-the-inconsistent-liar.ipynb) | 08-04 | The three models, the four shapes, the bound's derivation, the detection audit | the bound's edge cases |
| [lab-08-05-byzantine-tolerance.ipynb](lab-08-05-byzantine-tolerance.ipynb) | 08-05 | The two-phase vote, the comparison, the certificate, the four shapes' defenses | the reinforced error's walk |
| [lab-08-06-multi-tenant-fleet.ipynb](lab-08-06-multi-tenant-fleet.ipynb) | 08-06 | The registry, the mint, the seam's gates, the chargeback | the SLA's config build |
| [lab-08-07-isolation-and-fairness.ipynb](lab-08-07-isolation-and-fairness.ipynb) | 08-07 | The fairness queue, the every-seam gates, the export's emptiness | the SLO's derivation |
| [lab-08-08-the-weights-question.ipynb](lab-08-08-the-weights-question.ipynb) | 08-08 | The card's build, the supply chain's depth, the policy | the trade's table |
| [lab-08-09-local-weights.ipynb](lab-08-09-local-weights.ipynb) | 08-09 | The tiny MLP, the hand-written backprop, the numerical check, the LoRA form | the k=3 drill |
| [lab-08-10-audited-weights.ipynb](lab-08-10-audited-weights.ipynb) | 08-10 | The registry, the three-legged gate, the runtime's pin, the rollback's drill | the card's verification |
| [lab-08-11-regional-team.ipynb](lab-08-11-regional-team.ipynb) | 08-11 | The composition: the wiring, the timeline, the reconciliation | the decay map's entries |

*(Chapters 01 and 12 have no notebook — the audit and the doctrine are the exercises' and the project's terrain. The solutions: [`solutions/`](solutions/) — the §13 exercises completed and the §15 answers carried.)*

## The honest notes (stated in every lab)

- The **regions** are the deterministic matrix's rows — the distance is accounting, and the real network's weather stays inherited.
- The **liar** is our own process, scripted (the four shapes, the seeded scripts) — the tolerance is proven against the controlled adversary.
- The **tenants** are simulated principals — the isolation machinery is real, battery-exercised.
- The **weights** are the tiny pure-Python model — the pipeline's visibility is the purpose, and the scale's capability is never claimed.

## The troubleshooting (the discipline's answers)

- **"The test flaked on the latency"** — no: the seeded draws reproduce; the flake is the wall-clock's leak (grep for `time.sleep` and the global `random`). The logical clock is the only clock the tests know.
- **"The digests differ between runs"** — the unseeded shuffle or the unseeded init: the three seeds (the init, the shuffle, the data) are the determinism's whole source; the k-form's gate exists to catch exactly this.
- **"The notebook passed locally but not headless"** — the cell's hidden state (the §14 validation must be self-contained: the fixtures re-declared, never the section's locals assumed). The validator runs each notebook in a fresh subprocess — the same discipline as the fleet's own reproducibility.
