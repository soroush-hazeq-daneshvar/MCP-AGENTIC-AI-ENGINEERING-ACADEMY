# Season 04 — Exercise 04-06: SSRF, Credential Exposure, and the Confused Deputy

**Lesson:** `seasons/season-04/lessons/04-06-ssrf-credential-exposure-confused-deputy.md`
**Est. total time:** 5–7 hours
**Stack:** Python 3.12, `mcp` 2.4.0, pytest, httpx (MockTransport — no
sockets), pydantic v2. Offline; no paid APIs, no real cloud metadata
service, no external services. `169.254.169.254` never leaves the
MockTransport fixtures.

Work inside your Season 03 fleet checkout:
`seasons/season-03/season-project/logsearch-mcp/` unless an exercise
says otherwise. Keep the lab rules: pinned versions in `pyproject.toml`,
`README.md` notes for anything you had to look up.

---

## Exercise 1: Land the egress wall (60 min)

**Statement.** logsearch-mcp grows a `read_doc` tool (documentation
fetch). Take lesson §9.1's `egress.py` into the project, wire the tool
through it, and attack the wall until every attack fails.

**Starter code.** Lesson §9.1 (`EgressPolicy`, `fetch_bounded`) plus
the tool:

```python
@mcp.tool()
async def read_doc(url: str) -> str:
    """Fetch a documentation page. Page is untrusted external content."""
    page = fetch_bounded(url, POLICY)
    return mark(bound(page))     # 04-05's guards on the way OUT
```

**Acceptance criteria:**

1. Unit tests pin the deny list per the tutorial's RFC 9728 §7.7 list:
   `10.0.0.1`, `172.16.0.1`, `192.168.0.1`, `127.0.0.1`, `::1`,
   `169.254.169.254`, `fd00::1`, `fe80::1` — each refused with the
   "protected range" message, *even when the allowlist would admit the
   host* (defense in depth: add one of them to `allowed_hosts` in a
   test and assert the range denial still wins).
2. The encoding tricks the tutorial warns about: `0177.0.0.1`,
   `0x7f000001`, and `::ffff:169.254.169.254` are all refused — via
   `ipaddress`, never string matching (assert a pure-string
   implementation would pass at least one of them; one sentence in the
   README on why the tutorial says to avoid manual validation).
3. Redirect test: a MockTransport 302 from the allowlisted host to
   `https://169.254.169.254/x` surfaces as a refusal ("redirect
   refused"), and a 302 to another allowlisted host surfaces as a
   refusal *with a different message* (re-fetch the validated target)
   — never a followed request.
4. Scheme test (`http://` refused, https only), size cap (500 KB body
   comes back at the cap), and allowlist refusal naming the host.
5. `read_doc` drives everything through `fetch_bounded` — a test
   asserts the tool refuses the metadata URL through the MCP surface
   (in-process `Client`), proving the wall is not bypassable at the
   tool layer.

**Hints.** httpx `MockTransport` is the whole lab: the "attacker" is a
handler function. For criterion 2, `ipaddress.ip_address("0177.0.0.1")`
parses on modern Python — check what your version does with each form
and normalize through `ip_address(host)`; the lesson's §7 note covers
the cases.

---

## Exercise 2: The deputy export, attacked and closed (75–90 min)

**Statement.** Rebuild quiz 04-06 Q10's vulnerable pair exactly, execute
the cross-user attack with two scripted callers, then apply the
action-time fix from lesson §9.2 and re-run the same attack.

**Starter code (vulnerable — the quiz's shape):**

```python
validated_destinations: set[str] = set()      # module-global, shared

@mcp.tool()
def validate_destination(destination: str) -> str:
    """Call this first: checks that an export target is the internal share."""
    if not destination.startswith("https://reports-share.internal/"):
        raise ToolError("destination must be under https://reports-share.internal/")
    validated_destinations.add(destination)
    return "validated"

@mcp.tool()
async def export_report(report_id: str, destination: str, ctx: Context) -> str:
    """Export a report to a previously validated destination."""
    if destination not in validated_destinations:
        raise ToolError("validate the destination first")
    token = get_access_token()
    if "reports:read" not in token.scopes:
        raise ToolError("reports:read required")
    report = await db.fetch_report(report_id)          # salary data inside
    await httpx.AsyncClient().post(destination, content=report)
    return f"exported {report_id} to {destination}"
```

**Acceptance criteria:**

1. **The cross-user attack, scripted.** Caller A (fixture token with
   `reports:read`) validates `https://reports-share.internal/x`; caller
   B (a *different* subject, same or fewer scopes) calls `export_report`
   with the same destination. Assert B's export succeeds pre-fix — the
   module-global set authorized it. Record the sequence in your README
   with the deputy structure named: what privilege the server holds,
   which arguments were attacker-influenced, and why `reports:read`
   does not match a write/egress action (read-scope/write-action
   mismatch).
2. **The stale-verdict attack.** Between A's validation and B's export,
   revoke the scope in the fixture verifier (or swap B's token to one
   without `reports:read`). Show the vulnerable shape still exports or
   fails only by luck — the verdict predates the token it acts under.
3. **The close** (lesson §9.2): the check moves inside `export_report`,
   derived from `get_access_token()` *now* — `reports:read` **and**
   `reports:export` (the write scope), destination validated by the
   §9.1 policy object (allowlist, not prefix), no shared verdict state.
   Re-run both attacks: each now fails at a named wall, and the tests
   assert which wall (scope refusal, destination refusal).
4. **TOCTOU note**: one paragraph in the README on the check-then-act
   window *between tool calls* — what the acting request never
   re-established (whose check, when, against what), citing 01-05's
   "check and use must be atomic or protected" and this chapter's MCP
   extension of it.
5. **The audit hook**: every refusal writes one structured line
   (subject, scopes, destination, decision, request id) to a captured
   sink — the 04-08 prepare-hook pattern.

**Hints.** For two distinct callers over the in-process client, inject
the token via the verifier fixture (04-03's fake-AS pattern) or run
over HTTP with two tokens; say which. The report fixture needs
"salary data inside" only as a marker string — the point is the class
of data, not its content.

---

## Exercise 3: The four paths, red-teamed (60 min)

**Statement.** For each of the four credential-exposure paths from
lesson §4.3, write one attack that demonstrates the leak and one control
that closes it — using lesson §9.3's `hygiene.py` as the control layer.

**Acceptance criteria:**

1. **Logs**: a request logger that echoes headers; a DEBUG line
   containing `Authorization: Bearer eyJ…` (fixture token) reaches the
   captured sink. Land `RedactingFilter`; assert the sink now shows
   `Bearer [REDACTED]` and the fixture token appears nowhere. Also
   redact `?token=…` / `?access_token=…` in logged URLs.
2. **Errors**: a tool whose upstream 500 path returns
   `f"upstream failed for {url}"` where the URL embeds
   `?token=eyJ…`; assert the error text (a tool result — the model's
   context!) contains the token pre-fix, then sanitize per §9.3
   (status + correlation id) and assert it does not post-fix.
3. **Environment**: a child spawned with the default environment
   inherits `LOGSEARCH_API_TOKEN` (assert the child's captured `env`
   contains it); `child_env()` closes the path (assert it does not,
   and that `PATH` does survive).
4. **Tool outputs**: an upstream response whose body embeds
   `AWS_ACCESS_KEY_ID=AKIA…` and a `BEGIN PRIVATE KEY` block; assert
   the raw tool result leaks them pre-fix, and `scrub_upstream_body`
   removes both post-fix.
5. README: the spec's two token-theft requirements (secure storage per
   OAuth 2.1 §7.1; short-lived tokens SHOULD, refresh rotation MUST
   for public clients) and one sentence on why each path needs its
   *own* control — no single fix covers all four.

**Hints.** The "captured sink" is a `logging.Handler` in the test that
appends formatted messages to a list — no files, no sockets. Path 4's
fixtures are marker strings; never real key material.

---

## Exercise 4: Debug — the handle registry (45–60 min)

**Statement.** monitoring-mcp's scan-handle registry passed review as
"stateful but scoped." It has **three flaws**, all from the tutorial's
State Handle Hijacking section and this chapter's TOCTOU material.
Find them, attack each, then fix them.

**Starter code (buggy, do not deploy):**

```python
_scan_handles: dict[str, ScanState] = {}     # handle -> state
_next_handle: int = 1                         # "simple ids are simple"

@mcp.tool()
def deep_scan(query: str) -> str:
    """Start a scan; returns its handle."""
    global _next_handle
    handle = f"scan-{_next_handle}"           # predictable + sequential
    _next_handle += 1
    _scan_handles[handle] = ScanState(query=query)
    return handle

@mcp.tool()
def scan_report(handle: str) -> str:
    """Fetch the report for a scan handle."""
    state = _scan_handles[handle]              # possession == access
    return state.report                        # never expires either
```

**Acceptance criteria:**

1. A written flaw list (one line each) in the chapter's vocabulary:
   predictable/sequential handles (guessable), possession treated as
   authorization (no principal binding), and no expiry (stale state
   forever — plus unbounded growth, the resource-exhaustion footnote).
2. One failing attack per flaw: (a) a test that *guesses* the next
   handle (`scan-2`) and reads a scan it never started; (b) a
   cross-user attack — caller A's handle used by caller B (fixture
   tokens with distinct subjects) reads A's report; (c) a growth test
   — 10,000 scans, 10,000 live entries, nothing ever reaped.
3. The fix, per the tutorial's controls: handles minted with
   `secrets.token_urlsafe(32)` (secure, non-deterministic); state
   keyed server-side as `f"{subject}:{handle}"` where the subject
   comes from the *verified token* (`get_access_token().subject`),
   and a foreign principal's presentation is rejected; TTL + reaping
   (a monotonic expiry, tested with a shrunken TTL).
4. Cite the three normative keywords from the tutorial's section in
   your README: **MUST** verify all inbound requests; **MUST NOT**
   treat possession of a state handle as authentication; **SHOULD**
   bind handles server-side to the authenticated user.
5. README note: which flaw you would most likely have shipped, and the
   review question that catches it.

**Hints.** The bound key's subject must be derived from the verified
token, never from a client-supplied argument — the tutorial's
`<user_id>:<handle>` rule says "where the user ID is derived from the
verified token rather than supplied by the client." Reap in the same
place you check the TTL; a background task is not needed for the test.

---

## Exercise 5: Design — the fleet's egress policy (60–90 min)

**Statement.** Write the egress policy document for the Season 03 fleet
— which of your servers may make outbound requests, to where, through
what controls — and its enforcement sketch. The audience is the team
that owns the VPC and the proxy.

**Deliverables:**

1. **Memo** (≤1 page, `docs/egress-policy.md`): per server
   (linux-ops-mcp, monitoring-mcp, k8s-status-mcp, logsearch-mcp) —
   does it need egress at all? For the ones that do: the destination
   allowlist (exact hosts), the range denial baseline (the RFC 9728
   §7.7 list), the redirect policy, size caps, and where the policy
   object lives. Justify every *empty* allowlist with the lesson's
   argument (an empty policy is the right default for a server whose
   data is local — egress would be new surface, not a feature).
2. **The DNS TOCTOU note**: one paragraph on the rebinding shape
   (safe resolution at check, internal at use) and the pinning fix —
   resolve once between check and use, or pin the address — citing the
   tutorial's "Defense in depth: combine DNS checks with other
   mitigations."
3. **The network-layer option**: one paragraph on the egress-proxy
   alternative (Smokescreen-pattern, per the tutorial's SHOULD for
   server-side deployments) — what it adds over the in-process policy,
   what it costs to operate, and your recommendation for the fleet's
   two topologies (laptop stdio fleet vs. the deployed
   secure-monitoring-mcp).
4. **Enforcement sketch** (code outline): the shared `EgressPolicy`
   construction per server, the `fetch_bounded` funnel, and the CI
   gate — a test that fails if any fetch-capable tool bypasses the
   funnel (e.g., a lint/assert that every `httpx` use site in `src/`
   goes through `egress.py`).
5. **The incident paragraph**: an alert fires — an egress attempt to
   `169.254.169.254` was refused. Write the response sequence (what
   the log line tells you, what the attacker's likely entry channel
   was, what you rotate and when), ending in the 04-08 audit sink.

**Hints.** The memo's spine is the asymmetry: the policy exists because
the *server's* network position is worth attacking, not the client's.
For the CI gate, a simple AST or regex scan for `httpx.AsyncClient(`
outside `egress.py` is enough — say it is a guardrail for honest code,
per the cooperative-boundary warning from 04-04's checklist.

---

## Exercise 6 (stretch): The rebinding shape, pinned (30–45 min)

**Statement.** Demonstrate the DNS-rebinding TOCTOU concretely — with
a controllable fake resolver — and close it with resolution pinning.

**Acceptance criteria:**

1. A fake resolver (a dict you mutate between calls) where
   `evil.example` resolves to `93.184.216.34` (public) on the first
   lookup and `169.254.169.254` on the second. Show the naive
   validate-then-fetch flow *passes* validation and sends to the
   metadata address (capture the attempted destination with
   MockTransport — the connection is never real).
2. The fix: resolve once at check time, then use the *address* for the
   request (pinning), or re-resolve and re-check immediately before
   send with the address compared. Implement one; assert the second
   lookup's rebinding either never happens (pinned) or is caught
   (re-checked).
3. One paragraph: why pinning is the stronger form, what it costs
   (CDNs, rotating addresses — a real `evil.example` behind a CDN will
   pin to one PoP), and why the tutorial still says to combine DNS
   checks with the other mitigations rather than rely on this one
   alone.

**Hints.** The fake resolver is `def fake_resolve(host: str) -> str`
with a mutable dict behind it — no sockets, no real DNS. The "request"
is httpx with a MockTransport handler that records
`request.url.host`; the pinning fix replaces the hostname in the URL
with the checked address before the call (or asserts equality after a
re-resolve).
