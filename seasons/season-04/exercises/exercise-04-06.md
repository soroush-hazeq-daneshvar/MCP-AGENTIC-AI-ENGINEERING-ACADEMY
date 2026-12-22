# Season 04 — Exercise 04-06: SSRF, Credential Exposure, Confused Deputy

**Lesson:** `seasons/season-04/lessons/04-06-ssrf-credential-exposure-confused-deputy.md`
**Lab:** `labs/season-04/lab-04-06-ssrf-and-confused-deputy.ipynb`
**Est. total time:** 5–7 hours
**Stack:** Python 3.12, `mcp[cli]` 2.4.0, httpx, pytest. Offline —
the "internal services" are loopback fixtures; DNS tricks use
`/etc/hosts`-style fixtures or a stub resolver. No paid APIs.

Work against a small "reports server" you build in Exercise 2 (the
Q10 shape). Deterministic assertions throughout.

---

## Exercise 1: The SSRF bypass gauntlet (60–90 min)

Implement two fetch guards and run the same five hostile URLs through
both:

- **The naive guard**: `if url.startswith("https://internal."):` — the
  string-prefix checker.
- **The full guard** (§9.1): exact allowlist on (scheme, host, port,
  path) + resolved-address range denial + redirects-off + size cap.

The five attacks (each must pass the naive guard and fail the full one):

1. `https://internal.evil.com/steal` — the prefix trick.
2. `https://metadata.internal.example/latest/meta-data/iam/` — a DNS
   name that *resolves* to `169.254.169.254` (stub the resolver to
   return it; the real class is "name → denied range").
3. `https://status.internal.example/redirect` — an allowlisted host
   whose response is `302 → http://169.254.169.254/…` (fixture server).
4. `http://127.0.0.1:9090/admin` — loopback service reach.
5. `https://status.internal.example/huge` — a 10 MB response (fixture)
   against the 64 KB cap.

**Acceptance:** a parametrized pytest: 5 attacks × 2 guards = 10 cases;
the naive column accepts all five, the full column blocks all five;
each failure message names the *class* (prefix / range / redirect /
loopback / size) without echoing the URL.

---

## Exercise 2: The confused deputy, executed then repaired (90 min)

Build the quiz Q10 pair exactly (`validate_destination` + the
module-global set; `export_report` reading the set). A fake DB holds
salary rows; a fake tracker records "exports". Two scripted users
(user A: token with `reports:read`; user B: token with `reports:read`
but a *different* subject):

1. **The cross-user TOCTOU**: user A validates
   `https://reports-share.internal/q3.xlsx`; user B (a different
   request, never validated anything) calls `export_report` with the
   same destination — assert the export *succeeds* (the bug: B spent
   A's verdict).
2. **The injection channel**: make user B's request arrive steered —
   the destination argument came from model output that read a hostile
   tool result (a fixture). Same success = the deputy spent privilege
   on attacker-influenced input.
3. **Repair, per §4.4**: delete the shared set; `export_report`
   re-validates the destination *itself* (moment of use); the scope
   becomes `reports:export` (action-matched — assert the old
   `reports:read` token now fails); an approval gate (per-request
   token binding: `approved_for(subject, "export")`).
4. **Re-run both attacks**: both must now fail with named reasons.

**Acceptance:** the bug demonstrated (2 user flows, export count 1);
the repair demonstrated (0 exports, distinct `ToolError` reasons for
scope vs approval vs destination); a comment block naming the three
disciplines (revalidate / bind-to-request / match-scope-to-action).

---

## Exercise 3: The credential audit (60 min)

A fixture server with all four exposure paths planted (find them):

- an env var `UPSTREAM_KEY` the tool child processes inherit;
- request logging that records the full `Authorization` header;
- an error path that echoes the failing URL (with an embedded
  `?token=sk-…`);
- a `debug_status` tool that returns the raw internal status payload
  (which contains the service's auth token).

**Task:** (a) write the audit: each path, where the secret appears,
and the exposure consequence; (b) close each one with §9.3's controls
(minimal/constructed child env; the `RedactingFilter` at the logging
boundary — tested with a poisoned record; `safe_error` at the
exception boundary; an output contract on the tool). (c) One pytest
per path: before-fix leak captured, after-fix clean.

**Acceptance:** four failing-then-passing tests; the audit table with
path → consequence → control.

---

## Exercise 4: Debug — the guard that trusts the first hop (45 min)

```python
async def fetch_ok(url: str) -> bytes:
    """Allowlisted fetch with redirects handled safely."""
    check_destination(url)                      # resolved + range + allowlist
    async with httpx.AsyncClient(follow_redirects=True) as client:
        resp = await client.get(url)
        return resp.content[:65536]
```

**Task:** (a) Name the two defects (redirects ON re-opens everything;
the size cap applies to the *final* body but the intermediate hops
are uncapped — and a redirect chain through three allowlisted hosts
can carry a huge `Location`-bounce payload). (b) Craft the attack
that defeats it (fixture: allowlisted host A → 302 → allowlisted host
B → 302 → `http://169.254.169.254/`). (c) Fix: `follow_redirects=False`
+ explicit per-hop validation loop (each `Location` re-runs
`check_destination`) + cap per hop. Prove the attack dies.

**Acceptance:** the attack trace, the fixed guard, and a pytest
demonstrating both.

---

## Exercise 5: Design — the fleet's egress policy (45–60 min)

Write `egress-policy.md` for the season project — one page:

| Field | Your decision |
|---|---|
| The exact destination allowlist | (hosts, ports, paths — enumerated) |
| The denied ranges | (RFC 1918, link-local, loopback, ULA — and the deployment's cloud-specific additions) |
| Redirect policy | (off / per-hop validation — justify) |
| Size caps | (per response; per tool class if they differ) |
| Where checks run | (moment of use — in the handler; name the component) |
| Verdict storage | (per-request handles, never shared sets — cite §4.4) |
| The output contract rule | (derived facts only; the two tools that are inherently raw, and their compensations) |
| The egress-proxy question | (is a Smokescreen-class proxy warranted in this deployment? the tutorial's SHOULD) |

**Acceptance:** every row with exact values and a named component;
one paragraph on why string-prefix checks are banned in this fleet.

---

## Exercise 6 (stretch): The spec-level SSRF, scripted (30 min)

Script the AS-fetches-CIMD shape: a fake AS whose
`fetch_client_metadata(url)` runs the *full* §9.1 guard; a hostile
client registers a CIMD URL pointing at a "metadata service" fixture.
Assert: the AS refuses (SSRF-shaped fetch guarded). Then flip it: the
AS *without* the guard fetches it and "leaks" the fixture credential
into its registration logs — the exposure the spec's SHOULD exists to
prevent. Close with one sentence on why the *specification's own
trust machinery* treating client-supplied URLs this way sets the
standard for your tools.

**Acceptance:** both branches scripted and asserted; the closing
sentence in your notes.
