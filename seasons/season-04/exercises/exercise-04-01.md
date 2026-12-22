# Season 04 — Exercise 04-01: Threat Modeling for MCP Services

**Lesson:** `seasons/season-04/lessons/04-01-threat-modeling-for-mcp-services.md`
**Est. total time:** 5–7 hours
**Stack:** Python 3.12, `mcp` 2.4.0, pytest, httpx. Offline; no containers, no external services.

Work inside your Season 03 fleet checkout:
`seasons/season-03/season-project/monitoring-mcp/` unless an exercise
says otherwise. Keep the lab rules: pinned versions in `pyproject.toml`,
`README.md` notes for anything you had to look up.

---

## Exercise 1: STRIDE on the monitoring-mcp fleet (75–90 min)

**Statement.** Systematically apply STRIDE to monitoring-mcp as it stands
in the Season 03 codebase (before the Season 04 security chapters add
controls). Write one concrete threat per STRIDE category that is specific
to *this server* — not a generic web-app threat — and for each, name the
control that would mitigate it (even if that control does not yet exist
in the Season 03 code; state whether it is present or missing).

**Acceptance criteria:**

1. A file `docs/threat-model-stride-v1.md` containing exactly one
   paragraph per STRIDE category (six total). Each paragraph names:
   the threat (specific to monitoring-mcp: a tool, a parameter, a data
   flow, a trust boundary), the STRIDE category, the component at risk,
   and the control — with a note saying whether the Season 03 codebase
   has it or this season will add it.
2. At least two of the six threats reference tool-argument injection or
   tool-output consumption by the LLM — the boundary (B4) the lesson
   identifies as "the one conventional API threat models forget."
3. At least one threat names the *missing audit trail* (§R —
   Repudiation: no record of who called what with which arguments) and
   identifies 04-08 as the control chapter.
4. At least one threat names a resource-exhaustion surface (the
   `deep_scan` tool without per-request timeouts — per the quiz Q6
   surface) and identifies the Season 01 governors (01-06) as the
   existing partial control, with 04-08 upgrading them to per-tenant.
5. The STRIDE table from the lesson is referenced by section; the
   answer-key Q8 format is the guide — not the only correct format, but
   the bar for specificity.

**Hints.** The lesson §4.3 draws five trust boundaries (B0–B4). Map each
threat to the boundary it crosses — that is what "specific to this
server" means. The missing-control notation ("missing — 04-03 adds this")
is as important as the threat description; the threat model is as much
a *gap analysis* as an inventory.

---

## Exercise 2: The attack-surface map (60–75 min)

**Statement.** Draw a diagram (ASCII or Mermaid) of monitoring-mcp's
attack surfaces — every place untrusted input enters or trusted output
leaves. Each surface is annotated with the entry point (the HTTP header,
the JSON-RPC method, the tool argument, the SQL query), the trust
boundary it crosses, and the validation that currently applies (or does
not). Include the LLM-context surface (tool results as instruction
input) as the lesson's B4.

**Acceptance criteria:**

1. A file `docs/attack-surface-map.md` with a Mermaid or ASCII diagram
   showing the monitoring-mcp process at the center and every surface
   as a labelled arrow in (untrusted input) or out (output to an
   attacker-influenced consumer).
2. Each surface has three annotations: (a) the protocol layer/HTTP
   route/field name; (b) the trust boundary it crosses; (c) current
   validation (including a note if validation is absent).
3. Minimum surfaces: the HTTP endpoint (`POST /mcp`), the
   `Authorization` header (not yet validated in S03 — missing), every
   tool argument (schema-validated, purpose unvalidated), the
   `resources/read` URI, the tool *result* (enters model context,
   unvalidated), and the SQL connection (parameterized, but the ORDER BY
   direction unbindable per §9).
4. One additional surface, specific to `deep_scan`: the scan-handle
   registry (caller-supplied strings on `scan_status`/`scan_report`).
5. A one-sentence note per surface on which chapter (04-02, 04-03,
   04-05, 04-07, 04-08) closes the gap, if the gap exists.

**Hints.** The lesson §4.4 enumerates the attack surfaces by number; your
map is the visual form of that list. Use the quiz Q6 surface mapping
(`deep_scan` ↔ resource exhaustion) as a cross-check: if your map
doesn't make the resource risk visible, add the annotation.

---

## Exercise 3: The MCP threat catalog — self-test (30–45 min)

**Statement.** Write a five-entry reference card — one sentence per
threat class from the lesson's catalog (untrusted tool output, confused
deputy, SSRF, credential exposure, resource exhaustion) — that names:
the component whose privilege is abused, the attack vector, and the
chapter of this season that owns the control.

**Acceptance criteria:**

1. A file `docs/threat-catalog-card.md` with exactly five entries.
2. Each entry matches the quiz Q3 catalog exactly — the five classes
   named in the lesson §4.5 (or the equivalent section in your edition).
3. At least two entries include a code-level example: a tool parameter
   or a data-flow path that is the vector.
4. A README note: which class is the most difficult to test for
   (explain why — observability, non-determinism, dependency on external
   behavior) and how you would design a test that catches it.

**Hints.** The quiz Q3 traps include a distractor with four correct
classes and one invented "protocol downgrade" — the self-test is "can
you reproduce the catalog exactly." For the hardest-to-test class,
consider injection (the model is the consumer; the test must simulate
or observe model behavior) or SSRF (network calls to attacker-controlled
endpoints are difficult to isolate offline).

---

## Exercise 4: Debug — the misplaced trust boundary (45–60 min)

**Statement.** A teammate added a `fetch_dashboard` tool to
monitoring-mcp that calls an internal dashboard API and returns the
result. The threat model has three flaws. Find them, write one failing
test (conceptual — a paragraph describing what it would test) per flaw,
and document the corrected trust-boundary placement.

**Starter description.** The teammate's design memo says:

> `fetch_dashboard` takes a dashboard URL, fetches it with `httpx`,
> caches the result in `scan_results` table, and returns the first
> 200 KB. The dashboard is a Grafana instance on the same cluster.
> The tool filters private IPs after fetching. The memo lists threats:
> "the dashboard URL is user-input, so we allowlist it. The cache is
> fine because it's local."

**Acceptance criteria:**

1. A file `docs/debug-misplaced-boundary.md` with three flaws, each
   with: what the teammate wrote, why the boundary is wrong (name
   the correct boundary), and a one-paragraph failing-test description.
2. Flaw 1 addresses the fetch-before-filter ordering — the lesson
   §4.10 (or the SSRF section) explains that filtering *after* the
   fetch defeats the filter (the server has already connected to the
   internal target).
3. Flaw 2 addresses the cached result entering the model context —
   the cache prevents re-fetching but stores untrusted content that
   the model will read as instructions (B4: tool result to model).
4. Flaw 3 addresses the missing authorization gate — the tool has no
   scope or approval check, meaning any bearer token that reaches the
   server can trigger an internal API call.
5. A corrected trust-boundary diagram (Mermaid or ASCII) showing the
   four boundaries the tool actually crosses (model→server, server→API,
   API→server, server→model) with validation placed *before* each
   crossing.

**Hints.** The quiz Q10 is the code-comprehension version of this
exercise — the four threat classes named in Q10(a) (SSRF, injection,
credential exposure, exhaustion) are the check. The "private IP filter
after fetch" is the quiz's "the `[:200_000]` slice runs *after*
`client.get` has already downloaded the entire body."

---

## Exercise 5: Design — the living threat model (60–90 min)

**Statement.** monitoring-mcp is about to add a `restart_service` tool
(see 04-07 exercise 5 for the implementation). Before writing code,
update the threat model: enumerate the new threats the tool introduces,
define the controls (scope gate, approval gate, audit record), and
specify the monitoring signals that will tell you the controls are
working (and which signals mean they are being tested).

**Acceptance criteria:**

1. A file `docs/restart-service-threat-model.md` (≤2 pages). Contents:
   - **New threats:** at least three, each with the STRIDE category,
     the trust boundary, and the control that mitigates it.
   - **Controls:** the scope gate (04-03), the approval gate (04-08),
     and the audit record (04-08) — with a one-sentence description of
     what each proves and what happens when it fails (the 401/403/429
     signals layered per 04-03 and 04-08).
   - **Monitoring signals:** what a Prometheus alert for this tool
     looks like — name the metric(s), the threshold, the runbook
     entry's diagnosis ladder (one sentence each: what to check first,
     second, third).
   - **Revision trigger:** what new feature would force another model
     revision (name one concrete example — not "any change").
2. A README note: how the threat model for an *existing* tool differs
   from modeling a tool that doesn't exist yet — which is easier? why?
3. One sentence: when was this model last revised, and what was the
   trigger?

**Hints.** The quiz Q9 asks the two-part revision-trigger question with
monitoring signals as the answer. Your design is the applied version.
For the monitoring signals, use the 04-12 vocabulary (auth-failure
breakdown by reason, 429 pattern analysis) — this is a forward
reference; the design is a contract the observability chapter fulfills.

---

## Exercise 6 (stretch): The `tools/list` as threat intelligence (30–45 min)

**Statement.** `tools/list` returns every tool's name, description, and
input schema. An attacker calls it first — it is their map of your
server. Write a short (4–5 sentence) note explaining why `tools/list`
is valuable threat intelligence, what an attacker learns from it, and
what your deployment should do about it (rate-limiting unauthenticated
calls, tool-name hygiene, description discipline).

**Acceptance criteria:**

1. A file `docs/tools-list-as-threat-intel.md` with 4–5 sentences.
2. Names the attacker's goal (map capabilities, identify write paths,
   find injection surfaces in descriptions).
3. Names the defense: pre-auth rate limit on `tools/list` + `tools/call`
   per 04-08, and the discipline of writing tool descriptions that
   describe behavior without revealing implementation details.
4. Names one thing that *should not* be in a tool description: internal
   paths, credential names, or phrases that an injected prompt can
   leverage ("this tool has admin access").
5. Connects to the 04-05 tool-poisoning threat: the description itself
   is an instruction to the model, and an attacker who injects a
   helpful-looking description abuses the model's trust.

**Hints.** This is a short thinking exercise — the deliverable is a note,
not code. The 04-05 chapter (tool-result integrity and provenance)
covers this class of threat in depth; your note bridges 04-01's threat
modeling and 04-05's specific controls.