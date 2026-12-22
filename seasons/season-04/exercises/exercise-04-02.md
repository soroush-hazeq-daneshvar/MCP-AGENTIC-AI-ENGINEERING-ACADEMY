# Season 04 — Exercise 04-02: OAuth 2.1 and Protected Resource Metadata

**Lesson:** `seasons/season-04/lessons/04-02-oauth-21-and-protected-resource-metadata.md`
**Est. total time:** 5–7 hours
**Stack:** Python 3.12, `mcp` 2.4.0, pytest, httpx, Starlette (bundled with the SDK). Offline; no external services, no paid APIs, no live identity provider — the fake AS runs on localhost.

Work inside your Season 03 fleet checkout:
`seasons/season-03/season-project/monitoring-mcp/` unless an exercise
says otherwise. Keep the lab rules: pinned versions in `pyproject.toml`,
`README.md` notes for anything you had to look up.

---

## Exercise 1: Protected Resource Metadata — the document drill (60–75 min)

**Statement.** Build a PRM document for monitoring-mcp that satisfies
every MCP normative requirement, and a pytest suite that verifies each
requirement is met. The document is served at the well-known path
(both the root and path-inserted forms).

**Acceptance criteria:**

1. A module `src/monitoring_mcp/prm.py` that returns the PRM document
   as a dict:
   - `resource`: the server's canonical resource identifier (an https
     URL with no fragment).
   - `authorization_servers`: a list with at least one AS issuer
     (MCP **MUST** — RFC 9728 leaves this OPTIONAL for general OAuth;
     MCP tightens it).
   - `scopes_supported`: the RECOMMENDED list, minimal per the lesson's
     sizing rule (read-only first; write scopes only where tools need
     them).
   - `bearer_methods_supported`: `["header"]` per RFC 6750 §2.1.
   - `resource_name`, `resource_documentation`: set.
2. A Starlette route at both `/.well-known/oauth-protected-resource`
   and `/.well-known/oauth-protected-resource/mcp` serving the document
   (the path-inserted form: the well-known string is inserted between
   host and path — see RFC 9728 §3).
3. Tests: the document is valid JSON; `resource` has no fragment; the
   scheme is https; `authorization_servers` is a non-empty list; every
   scope in `required_scopes` (from the server's `AuthSettings`) also
   appears in `scopes_supported`.
4. A test that fetches both well-known URLs and asserts both serve the
   same document — the two probes a client makes in the fallback order.
5. README note: which fields are REQUIRED/RECOMMENDED/OPTIONAL per
   RFC 9728 §2, and which MCP tightens (the `authorization_servers`
   MUST).

**Hints.** Use the lesson §4.3 table for field statuses. The
path-inserted well-known construction (RFC 9728 §3.1) is the quiz Q4
topic: `https://example.com/public/mcp` publishes at
`https://example.com/.well-known/oauth-protected-resource/public/mcp`
— strip the terminating slash after the host before insertion.

---

## Exercise 2: The discovery walker — 401 to token, offline (75–90 min)

**Statement.** Implement the client-side discovery chain with httpx
against your own server + a fake AS on localhost: the 401 challenge,
the well-known fallbacks in order, AS metadata selection, issuer
validation, and PKCE verification. Every HTTP exchange is asserted.

**Acceptance criteria:**

1. A module `src/fleet_client/discovery.py` with
   `async def discover(mcp_url: str) -> Discovered` that:
   - POSTs an unauthenticated request to the MCP endpoint; on `401`,
     parses `WWW-Authenticate` for `resource_metadata` (RFC 9728 §5.1).
   - If `resource_metadata` is absent, probes well-known URIs **in
     order**: path-inserted form first, then the root form (the quiz
     Q4 order — reversing it is the Q10(a) defect).
   - Fetches the PRM document, reads `authorization_servers`, selects
     one (client's choice).
   - Fetches AS metadata, attempting **multiple** well-known endpoints
     per the three-endpoint priority order for path issuers:
     (1) `/.well-known/oauth-authorization-server/<path>`,
     (2) `/.well-known/openid-configuration/<path>`,
     (3) `/<path>/.well-known/openid-configuration`.
   - Validates `issuer` in the AS metadata is **identical** to the
     issuer identifier used to build the URL (RFC 8414 §3.3) — and
     **refuses to proceed** on mismatch.
   - Checks `code_challenge_methods_supported` for `"S256"`; if the
     field is **absent**, refuses to proceed (the lesson's PKCE MUST).
2. The fake AS (from the lesson's §9) running in-process on a test
   port, serving both its metadata and JWKS.
3. Tests:
   - Happy path: `discover()` returns the AS issuer, the metadata, and
     the JWKS URL.
   - 401-with-header path: the `resource_metadata` URL is used, the
     well-known probes are not.
   - No-header path: the well-known probes fire in the documented
     order (assert with a call-recorder transport).
   - Issuer-mismatch: the AS metadata claims a different issuer —
     `discover()` raises, and the test asserts the error names the
     mismatch.
   - PKCE-absent: the AS metadata omits `code_challenge_methods_supported`
     — `discover()` refuses (asserts the refusal, not a fallback).
4. README note: which probe would a real client hit first in the
   fleet's configuration, and why.

**Hints.** httpx `MockTransport` keeps the probe-order test fully
offline and deterministic. The quiz Q10 is the four-violation walker —
your implementation is the conforming version. The `first_that_returns_200`
helper from the answer key's rewrite is the shape.

---

## Exercise 3: Dual-era interop — the legacy fallback (60 min)

**Statement.** The fleet's fleet-client must talk to both a
`2026-07-28` server and a `2025-11-25` server. Implement the
era-detection logic: attempt a modern request first, and on `400`
inspect the response body before falling back.

**Acceptance criteria:**

1. A module `src/fleet_client/era_detection.py` with
   `async def detect_era(client, server_url) -> Era` returning
   `"modern"` or `"legacy"`.
2. The logic (per the spec's Backward Compatibility section):
   - POST a modern request (protocol version `2026-07-28`, the
     `MCP-Protocol-Version` + `Mcp-Method` headers).
   - If the response is `200` (JSON or SSE): modern.
   - If the response is `400`, inspect the body **before** falling
     back: a recognized modern JSON-RPC error
     (`UnsupportedProtocolVersionError`, header-validation failure)
     means the server is modern but rejected the specific request —
     retry per the error, **do not** fall back to legacy.
   - If the body is empty or unrecognized: fall back — issue the
     legacy `initialize` handshake and continue as legacy.
3. Tests with a scripted fake server (httpx `MockTransport` or a
   local ASGI app):
   - A modern server returns 200 → `detect_era` returns `"modern"`.
   - A modern-only server returns 400 with
     `UnsupportedProtocolVersionError` → still `"modern"` (the era
     is modern; the version is wrong — the caller retries with an
     advertised version).
   - A legacy server returns 400 with an empty body → `"legacy"`,
     and the test asserts an `initialize` request was issued.
   - A legacy server that assigns `Mcp-Session-Id` on initialize —
     your client records it for subsequent requests (the legacy
     session discipline; the modern path never sets it).
4. A test asserting the modern path **never** sends `initialize` and
   never reads `Mcp-Session-Id` from the response.
5. README note: the two eras' session behavior in one table (the
   deploy.md table — modern: no session, any worker; legacy:
   `Mcp-Session-Id`, sticky), and which one the fleet's load
   balancer must handle.

**Hints.<arg_value> The spec's Backward Compatibility section is the source; the
lesson's §4.6 (or the transports section of your edition) has the
matrix. The 405 response for GET on a modern-only server is a related
signal — worth an extra assertion if you probe with GET.

---

## Exercise 4: Debug — the broken discovery walker (45–60 min)

**Statement.** This walker passed review. It has **four** violations of
the spec's discovery requirements. Find them, write a failing test for
each (against a fake AS you control), and fix them.

**Starter code (buggy — the quiz Q10 shape):**

```python
async def discover_as(mcp_url: str) -> ASMeta:
    resp = await client.post(mcp_url, json=payload)
    meta_url = parse_www_authenticate(resp).get("resource_metadata")

    if meta_url is None:
        # No header: probe the well-known root directly.
        meta_url = mcp_url_origin + "/.well-known/oauth-protected-resource"

    prm = await client.get(meta_url)
    as_issuer = prm.json()["authorization_servers"][0]

    # Fetch the AS metadata (single endpoint form).
    as_meta_url = as_issuer + "/.well-known/oauth-authorization-server"
    as_meta = (await client.get(as_meta_url)).json()

    # PKCE: default to S256 if the AS doesn't say.
    methods = as_meta.get("code_challenge_methods_supported", ["S256"])
    if "S256" not in methods:
        raise DiscoveryError("AS must support S256")

    return ASMeta(issuer=as_issuer, metadata=as_meta, pkce="S256")
```

**Acceptance criteria:**

1. A written flaw list (one line each) naming the violated requirement
   and its keyword (MUST/MUST NOT/SHOULD) per the quiz Q10 answer
   key's four: (a) wrong well-known fallback order — path-inserted
   form MUST come first; (b) no issuer validation — RFC 8414 §3.3
   MUST NOT use metadata whose issuer doesn't match; (c) single
   AS-metadata endpoint — clients MUST attempt multiple forms; (d)
   PKCE fabricated — when `code_challenge_methods_supported` is
   absent the client MUST refuse, not default.
2. One failing test per flaw before the fix, passing after. The
   issuer-validation test uses a fake AS that serves metadata
   claiming `issuer: https://honest.example` from
   `https://attacker.example` — the pre-fix walker accepts it, the
   fixed one refuses.
3. The fixed walker delegates to the Exercise 2 `discover()` — this
   exercise's fix is Exercise 2's implementation; the file shrinks to
   a thin wrapper.
4. README note: which of the four violations is the most dangerous
   (the issuer-validation gap — it hands the client to the attacker),
   and which review question would have caught it.

**Hints.** The quiz Q10(b) scenario — the honest-looking issuer
served from the attacker's host — is the security story: without the
identity check, the attacker becomes your authorization server and
harvests every authorization code. The PKCE-fabrication flaw is the
quieter one: it silently downgrades protection the requirement exists
to guarantee.

---

## Exercise 5: Design — the fleet's scope contract (45–60 min)

**Statement.<arg_value> Write the scope contract for the fleet's three servers
(linux-ops-mcp, monitoring-mcp, logsearch-mcp): the
`scopes_supported` advertisement, the `required_scopes` door check,
and the challenge strategy for write tools. The contract is a
document; the tests are assertions against the servers'
`AuthSettings`.

**Acceptance criteria:**

1. A file `docs/fleet-scope-contract.md` with one section per server:
   - `scopes_supported`: the minimal advertisement per the lesson's
     sizing rule (clients request every scope in it — keep it short;
     the gap between it and `required_scopes` is exactly the set of
     tools that must self-check per-action).
   - `required_scopes`: the door check (typically one read scope).
   - Per-tool scopes: the write tools with their scope and the
     challenge strategy (`WWW-Authenticate` with
     `error="insufficient_scope"` and `scope="..."` naming exactly
     what the tool needs — the minimum approach, not the full
     catalog).
2. A test file `tests/test_scope_contract.py` that imports each
   server's `AuthSettings` and asserts: `required_scopes ⊆
   scopes_supported`; every write tool's scope appears in
   `scopes_supported`; no omnibus scopes (`*`, `all`, `admin`).
3. A README note: the scope-selection strategy the contract implies
   for a fresh client — the initial 401's `scope` parameter first,
   then `scopes_supported` — and why the contract deliberately
   keeps the two lists tight (the quiz Q6 semantics: the challenge
   is authoritative for the current request; a subset challenge is
   legal; clients MUST NOT assume a set relationship).
4. One design sentence per server: what the step-up path looks like
   when a read-only client first attempts a write tool (the union
   rule — 04-03's step-up).

**Hints.** The lesson §4.3's sizing rule and the quiz Q6 semantics
are the contract's backbone. The `Scope Minimization` section of the
security best-practices tutorial (in the season's sources) is the
canonical reference for the progressive model: minimal initial set,
incremental elevation via targeted challenges.

---

## Exercise 6 (stretch): The 401 challenge drill (30 min)

**Statement.<arg_value> Write a parametrized test that drives every `WWW-Authenticate`
variant your server emits: no token → 401 with
`resource_metadata`; expired token → 401 with
`error="invalid_token"`; valid token + insufficient scope → 403 with
`error="insufficient_scope"` + `scope=`; malformed token → 400.
One table, one test, four rows.

**Acceptance criteria:**

1. `tests/test_www_authenticate_table.py` with a parametrized test
   covering the four rows above (the fake AS mints each token
   variant; the expired one uses `exp` in the past).
2. Each row asserts: the HTTP status code, the `WWW-Authenticate`
   header's `error=` value, and (where applicable) the
   `resource_metadata` and `scope=` parameters.
3. The malformed-token row asserts a JSON-RPC error with no `id`
   (the spec's allowance for a body without `id` on transport-level
   rejections).
4. README note: which row is the client's entry point to discovery
   (the no-token 401 — its `resource_metadata` starts the walker
   from Exercise 2), and which row triggers step-up (the 403 — its
   `scope=` names what to re-request).

**Hints.<arg_value> This is the 401/403/400 table from the authorization spec's
error handling — the quiz Q3 distractor (the 403
`insufficient_scope` arriving only for a token that is already
valid) is the check that your table distinguishes the rows by
*state*, not just by code.