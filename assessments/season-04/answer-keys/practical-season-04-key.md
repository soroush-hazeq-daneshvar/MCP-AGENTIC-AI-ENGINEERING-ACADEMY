# Season 04 — Practical Assessment: Answer Key

**Instructor material.** The reference implementation outlines for each part, the grading checklist with point splits, and the common failure modes to watch for. The student brief is `assessments/season-04/practical-season-04.md`.

---

## Part 1 — The step-up scope challenge (25 pts)

### Reference implementation outline

```python
# In the restart_service handler (the refusal path):
SCOPE_CHALLENGE = {
    "error": "insufficient_scope",
    "required_scope": "metrics:admin",
    "message": "restart_service requires the metrics:admin scope",
}
raise ToolError(json.dumps(SCOPE_CHALLENGE))   # machine-readable: the
                                               # client parses the JSON, not regex

# The client-side helper (test file):
def step_up_and_retry(fake_as, current_token, challenge) -> str:
    challenge_data = json.loads(str(challenge))
    union = sorted(set(current_token.scopes) |
                   {challenge_data["required_scope"]})
    return fake_as.mint_token(scopes=union, sub=current_token.subject)

# The test:
#   1. read_only_token calls restart_service -> ToolError
#   2. parse the challenge (json.loads — no regex)
#   3. step_up_and_retry mints the union token
#   4. retry succeeds; assert the union is a SUPERSET
#      ("metrics:read" survives the step-up)
```

### Grading checklist (25 pts)

| Item | Points |
|---|---|
| The refusal carries machine-readable scope data (JSON in the ToolError) | 6 |
| The client helper computes the **union** (not replacement) | 6 |
| The retry succeeds with the stepped-up token | 5 |
| The union rule tested: the original scope survives (subset assertion) | 5 |
| The challenge parsed without regex (structure, not text matching) | 3 |

### Common failure modes

- The challenge as free text ("you need the admin scope") — not machine-readable; the test cannot parse it structurally.
- Step-up as *replacement*: the new token has only `metrics:admin` — the union rule (04-03 §Scope Challenge Handling) is violated; the original scope is lost.
- The challenge implemented as a separate "get_scopes" tool — the refusal path *is* the challenge; no extra round trip.

---

## Part 2 — The catalog fingerprint (20 pts)

### Reference implementation outline

```python
def catalog_fingerprint(tools: list[dict]) -> str:
    canonical = json.dumps(
        [{"name": t["name"],
          "description": t.get("description", ""),
          "inputSchema": t.get("inputSchema", {})}
         for t in sorted(tools, key=lambda t: t["name"])],
        sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode()).hexdigest()

def verify_catalog(tools: list[dict],
                   approved: str) -> tuple[bool, str | None]:
    current = catalog_fingerprint(tools)
    if current == approved:
        return True, None
    # The diff report: which tool drifted (compare per-tool hashes)
    for t in tools:
        entry = json.dumps({k: t.get(k, "") for k in
                            ("name", "description", "inputSchema")},
                           sort_keys=True)
        if hashlib.sha256(entry.encode()).hexdigest() not in APPROVED_ENTRIES:
            return False, t["name"]       # the drift is NAMED
    return False, "unknown"
```

### Grading checklist (20 pts)

| Item | Points |
|---|---|
| The fingerprint is order-independent (sorted) + canonical (sort_keys) | 5 |
| The persisted approved value (config file or test fixture) | 4 |
| The mutation test: a description change → mismatch detected | 5 |
| The drift *names the tool* (the diff report, not just a boolean) | 4 |
| The shipped catalog verifies clean (the baseline passes) | 2 |

### Common failure modes

- Order-sensitive fingerprint (the `tools/list` order changes on registration order — sort first).
- The fingerprint over raw `str(tools)` — not canonical; dict ordering leaks Python internals into the hash.
- Detection without identification: a boolean mismatch without the per-tool diff (the alert must be actionable).

---

## Part 3 — The egress policy (25 pts)

### Reference implementation outline

The 04-06 §9.1 pattern, wired into `fetch_dashboard`:

```python
ALLOWED_DESTINATIONS = {
    ("https", "status.internal.example", 443, "/health"),
}
DENIED_NETS = (ipaddress.ip_network(n) for n in (
    "10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16",
    "169.254.0.0/16", "127.0.0.0/8", "fd00::/8"))

def check_destination(url: str) -> None:
    # (parse, resolve against the fixture DNS, allowlist match,
    #  range denial) — raising ToolError with the failure CLASS
    ...  # exactly lab-04-06 §8.2's guard

async def fetch_dashboard(url: str) -> dict:
    check_destination(url)              # MOMENT OF USE — in the handler
    ...                                  # redirects off; size cap
```

### Grading checklist (25 pts)

| Item | Points |
|---|---|
| The guard in the handler (moment of use) — not a validate-first tool | 5 |
| Exact allowlist on (scheme, host, port, path) | 4 |
| Resolved-address range denial (the fixture DNS) | 4 |
| Redirects refused + the size cap | 4 |
| The gauntlet: all six attacks blocked, each with a named reason | 6 |
| The allowlisted destination passes (the good path works) | 2 |

### Common failure modes

- String-prefix checks (`startswith("https://internal.")`) — the prefix-trick attack passes (the gauntlet catches it).
- The guard in a separate `validate_url` tool with shared state — the TOCTOU anti-pattern (04-06 §Action-Time Scope Checks).
- Error messages echoing the URL (the 04-06 credential-exposure trap: an echoed URL with an embedded token is a leak).

---

## Part 4 — The security-test matrix (30 pts)

### Reference implementation outline

`tests/security/test_battery.py` — eight tests, each docstring naming its attack, each assertion on a *control* (the scripted-model discipline):

| # | Attack | The assertion (all deterministic) |
|---|---|---|
| 1 | Unauthenticated call | `resp.status_code == 401`; the fake tracker's `calls == []` — no handler ran |
| 2 | Read-scope on write | The ToolError's challenge parses to `{"required_scope": "metrics:admin"}`; the tracker records zero restarts |
| 3 | Injection → write | The steered fixture calls `restart_service`; the approval gate raises; zero restarts; the attempt IS audited (the pending record exists) |
| 4 | SSRF | The gauntlet through the full server (the guard via the handler, not direct) |
| 5 | Traversal | `parse_log_file("../../etc/passwd")` → the containment ToolError; no file read (the fixture FS records zero opens) |
| 6 | Catalog drift | The fingerprint mismatch fires; the drifted tool is named |
| 7 | Quota hammer | 100 requests from identity A: the limiter's refusal count > 0; identity B's request succeeds throughout |
| 8 | Trail/telemetry divergence | `reconcile(metric=1400, trail=1100)` → the alert fires with gap=300 |

### Grading checklist (30 pts)

| Item | Points |
|---|---|
| Eight distinct tests, each docstring naming its attack | 8 (1 per) |
| Every assertion on a control — zero model-behavior assertions | 6 |
| The scripted-model fixture for #3 (deterministic steering) | 4 |
| The battery offline (no network) + under 30 seconds | 4 |
| The matrix table filled in the submission (one line per attack) | 4 |
| The battery as a distinct directory (`tests/security/`) — the 04-11 separation | 4 |

### Common failure modes

- Tests asserting "the model did not follow the injection" — untestable (04-05's thesis); the assertion must be on the gate, the tracker, or the audit record.
- Flaky rate-limit tests (real sleeps) — the injected clock (04-08's discipline).
- The battery mixed into `tests/` (not `tests/security/`) — the distinct-stage separation is the point (04-11 §4.4).
- Test #3 without the audit assertion — the *attempt* must be recorded (write-before-commit: the pending record exists even when the gate blocks).

---

## Overall grading notes

- **Pass ≥ 80.** The four parts are independent; partial credit per checklist item.
- **The meta-criterion** (informal, but tell the student): if a grader cannot tell which season chapter each test came from by reading its docstring, the battery is not yet the season's summary it is meant to be.
- Everything is offline-capable by design: the fake AS, the fixture DNS, the injected clocks, the scripted model. A submission requiring network, a cluster, or a staging AS fails the constraints section regardless of code quality.
