# Chapter 04-06 — SSRF, Credential Exposure, Confused Deputy

```yaml
chapter_code: "04-06"
title: "SSRF, Credential Exposure, Confused Deputy"
season: "Season 04 — Advanced MCP, Security and Production"
estimated_time: "6 hours"
prerequisites:
  - "Season 04 chapters 04-01 (threat model), 04-03 (scopes, identity), 04-05 (injection — the model-as-channel is this chapter's deputy input)"
  - "Season 01 lesson 01-04 (the first SSRF introduction: 'never follow redirects blindly')"
  - "Season 03 lesson 03-10 (parameterized SQL — the input-validation discipline this chapter generalizes)"
sdk_versions:
  python_mcp: "2.4.0 (PyPI; Python 3.12)"
spec_revision: "2026-07-28 (spec citations); official security best-practices tutorial as the primary framing"
exercise_file: "exercises/exercise-04-06.md"
quiz_file: "assessments/season-04/quizzes/quiz-04-06.md"
doc_verification_date: "2026-12-22 (local corpus: spec-basic_authorization_security-considerations.mdx, tutorial-security-best-practices.mdx §Token Passthrough/SSRF/Confused Deputy)"
```

## 1. Chapter Introduction

Chapter 04-05 defended the *reading* — the context window where injected instructions arrive. This chapter defends the *spending*: the three ways an MCP server's own position — its network reach, its credentials, its privileges — gets spent on an attacker's behalf. **SSRF** turns the server's network position into the attacker's proxy. **Credential exposure** leaks the secrets that position runs on. The **confused deputy** is the composite: a privileged server acting on input the attacker influenced, through the one channel every agent has and no firewall sees — the model.

The unifying structure is a single sentence: **the server holds privileges the attacker lacks, and something attacker-influenced becomes the input to an action that spends those privileges.** For SSRF the influence is a URL argument; for credential exposure it is what the argument's response carries back; for the confused deputy it is the model's output itself, steered by chapter 04-05's injections. The defenses follow a shared grammar too: validate at the point of use against an allowlist; deny by class what you cannot enumerate; never forward authority you were not the audience of; and re-check at action time, because a verdict from one request authorizes nothing in another.

The chapter closes the attack-class arc (04-05 + 04-06); what remains of the season is operational — packaging the defenses (04-07..04-09), making violations visible (04-08, 04-12), and shipping it all.

## 2. Learning Objectives

After completing this chapter you can:

1. Name the high-value SSRF target classes from a server's network position and what each yields an attacker; apply the four defenses with the reason each exists.
2. Explain why the spec's *authorization server* fetching Client ID Metadata Documents is itself SSRF-shaped (the client controls the URL), and what it SHOULD consider.
3. Walk the four credential-exposure paths — environment, logs, errors, tool outputs — with a concrete control for each, and state the token-theft requirements (storage, lifetime/rotation) from the authorization security considerations.
4. Define the confused deputy in MCP terms (privilege + attacker-influenced input, arriving as model output), cite the spec's two concrete instances (the proxy/consent MUST; the stolen-authorization-code path), and enforce the token-passthrough refusal.
5. Apply action-time scope checks: why a check in one tool call authorizes nothing in another, what a TOCTOU window between calls looks like, and the bound-to-current-request fix.

## 3. Prerequisites

- Chapters 04-01, 04-03, 04-05.
- Season 01 lesson 01-04 (SSRF first principles), Season 03 lesson 03-10 (parameterized inputs).

## 4. Theory: Detailed Explanation

### 4.1 SSRF Targets and Defenses

Server-Side Request Forgery is an attack where the attacker induces the server to make HTTP requests to unintended destinations — "potentially accessing internal network resources, cloud metadata endpoints, or other protected services" (the best-practices tutorial's definition). The defining property: **the server's network position is the privilege, and the URL is the attacker-influenced input.** An MCP tool that fetches a URL supplied as an argument is an SSRF surface by construction; so is any OAuth flow that fetches a client-controlled URL.

The high-value target classes from inside a server's network position, and what each yields:

| Target class | Examples | What the attacker gains |
|---|---|---|
| **Cloud metadata services** | `http://169.254.169.254/…` (AWS/GCP/Azure IMDS) | IAM credentials, API keys, and other secrets — the tutorial names this outcome explicitly: credential exfiltration via metadata endpoints |
| **Internal panels and admin services** | `http://localhost:8080/admin`, `http://10.0.0.5:9090/` | Reach without authentication paths: internal recon (topology from error messages), service interaction (POST to token endpoints = mutations), data exfiltration reflected back through error messages or tool outputs |
| **Localhost-only services** | anything bound to 127.0.0.1 the server shares a host with | The services 04-04 told you to bind loopback — reachable from the server's position; also the firewall-bypass property: "the MCP client acts as a proxy, bypassing network perimeter controls" |

The four defenses, each with the reason it exists:

1. **Exact-destination allowlists** — enumerate the hosts/schemes/paths the tool may touch, and match against the *fully resolved* destination. Exists because pattern-prefix checks ("must start with `https://internal`") are bypassable (`https://internal.evil.com`), and because the legitimate set for an internal tool is small and stable.
2. **Private/link-local range denial** — resolve the hostname and reject RFC 1918 (`10/8, 172.16/12, 192.168/16`), link-local (`169.254/16` — the metadata services), loopback, and (per deployment) unique-local ranges. Exists because *you cannot enumerate all dangerous targets* — the ranges are the class; this is deny-by-class where allowlist-by-identity is impossible.
3. **Never follow redirects** — a URL that passes both checks can redirect to one that fails them; the redirect hop re-opens everything the checks closed. (01-04's rule, now load-bearing.)
4. **Size caps on responses** — exists because a response you cap cannot become a context-flood (04-05's bounding) or a memory exhaustion primitive; also because exfiltration *through* your server is rate-limited by what you will buffer.

The spec-level instance is instructive: the authorization security considerations tell authorization servers fetching **Client ID Metadata Documents** to **SHOULD** consider SSRF risks — because the *client* controls the metadata document's URL, and the AS fetching it is a privileged component making a request to a client-supplied destination: SSRF-shaped by definition, acknowledged in the CIMD draft itself. If the specification's own trust machinery treats client-supplied URLs this way, your URL-taking tool has no lesser obligation. (The tutorial's deployment-tier mitigations for the client side: require HTTPS for OAuth URLs in production — a SHOULD; and egress proxies for server-side deployments — another SHOULD, with Smokescreen named as the designed-to-prevent-SSRF example.)

### 4.2 Credential Exposure Paths

Four paths, each with a concrete control. The unifying rule: a credential exists to cross one boundary, once, into one consumer — every additional place it appears is exposure.

**1. Environment.** The host passes the server's credentials as environment variables (04-04's STDIO model — the correct channel). Three sub-exposures: what the host passes (must be minimal — the overcollection threat from 04-05's tutorial), what subprocesses inherit (every child gets the parent's env by default; your tool's child gets the upstream key unless you construct its env minus it — the Season 03 sandboxing discipline), and what a crash dump captures (core files and crash reporters snapshot the environment; a captured dump is a leaked secret store). **Control:** minimal env at launch, per-call constructed env for children, and crash-dump hygiene (disable core dumps or treat them as secret-bearing artifacts).

**2. Logs.** Which lines carry bearer tokens: request logging that records headers (the `Authorization: Bearer …` on every request — 04-04's every-request rule makes this *continuous*), token-exchange logs on any AS-adjacent component, and debug logs that dump full request bodies. **Control:** structured logging with a redaction filter on known secret shapes (`Bearer …`, `sk-…`, `AKIA…`) applied at the logging boundary — never "we'll be careful what we log"; a filter is testable (04-05's exercise built one).

**3. Errors.** Stack traces echo local variables (the token in scope when the exception flew); tool error messages echo inputs — an invalid-URL error that helpfully repeats `https://api.example.com/v2?token=sk-…` has printed the token into the transcript; OAuth errors can echo redirect/authorize URLs with embedded credentials. **Control:** error sanitization at the boundary (the message names the *class* of failure, not the values), and input validation *before* the failing call so the echo never happens.

**4. Tool outputs.** The subtlest and most MCP-specific path: a tool that legitimately fetches from an internal service can return **secrets into the model's context** — the model's context is not a secret store; it is the most-exfiltrated artifact in the system (it flows into logs, traces, provider APIs, and any tool the steered model calls — 04-05's whole attack class). **Control:** output contracts — tools return *derived facts* (the digest, the status, the count), never raw secret-bearing payloads; and the annotation/output review question for every tool: "what is the most sensitive thing this can return, and who is allowed to read it?"

The authorization security considerations add the two theft-side requirements: implementors **MUST** follow OAuth 2.1 §7.1's secure token storage (the spec's own words: clients and servers MUST implement secure token storage and follow OAuth best practices), and authorization servers **SHOULD** issue short-lived access tokens to reduce the impact of leaked tokens (with refresh-token rotation a **MUST** for public clients). Storage discipline limits path 1–4 yield; lifetime limits the value of whatever leaks anyway.

### 4.3 The Confused Deputy in MCP

The classic definition: a component holding privilege that acts on input from a party who lacks it. The MCP shape has one twist worth precision, and the key's formulation is the right one: **the input arrives as the model's output, and the model is steerable because its context is assembled from untrusted channels** (tool results, fetched content, descriptions — all of 04-05). Privilege + attacker-influenced input = confused deputy, *regardless of OS privileges*: a server running as an unprivileged user that holds an upstream API key and acts on model-chosen arguments is a confused deputy in exactly the way a root-running one is.

The specification names two concrete instances (security-considerations page):

1. **The proxy/consent MUST**: "MCP proxy servers using static client IDs **MUST** obtain user consent for each dynamically registered client before forwarding to third-party authorization servers (which may require additional consent)." The attack it closes (best-practices tutorial, §Confused Deputy Problem): malicious clients obtain authorization codes without proper user consent by exploiting the combination of static client IDs, dynamic client registration, and consent cookies — the proxy's privilege (its static ID and the user's consent cookie) is spent forwarding an attacker's registration. The consent gate is placed exactly where the privilege would otherwise be delegated silently. (The tutorial notes dynamic client registration is deprecated as of `2026-07-28`, and the attack still applies to proxies that support it.)
2. **The stolen-authorization-code path**: "By using stolen authorization codes, they can obtain access tokens without user consent" through an intermediary server — the deputy (the intermediary) redeems a code the user never consented to *that* redemption of. PKCE (04-04's client-side MUST) is what makes the stolen code useless.

And the anti-pattern that is confused-deputy-adjacent and explicitly named: **token passthrough** — an MCP server accepting tokens from a client *without validating they were issued to the MCP server* and passing them downstream. The tutorial calls it an anti-pattern; the authorization spec states the hard rule you already carry from 04-03: MCP servers **MUST** only accept tokens valid for their own resources and **MUST NOT** accept or transit any other tokens. On-behalf-of (04-03) exists so you never forward raw authority: you exchange *validated* identity for *new, correctly-audience'd* credentials.

### 4.4 Action-Time Scope Checks and TOCTOU

The lesson's most operational rule, and the one the quiz's code question plants: **a check performed in one tool call authorizes nothing in a later one.**

Between the check and the use — the TOCTOU (time-of-check-time-of-use) window, which for an MCP server is *the gap between requests* — everything can change: the token can be revoked, the scopes can change, the *user* can be different (a second request reusing a verdict stored in shared state), the destination can stop qualifying. The Q10 shape is the canonical bug: `validate_destination()` adds the destination to a **module-global set** shared by all requests; `export_report()` in a *different request* — possibly from a *different user* — trusts the set's membership as its own authorization. Nothing in the acting request re-establishes: that the current token has the *right* scope (it checks `reports:read`, but an export is a *write*-shaped action — the scope doesn't match the action); that the current user approved this destination; that the destination still resolves where it did.

The fix has three parts, each a named discipline:

1. **Revalidate at the moment of use** — the export re-runs the destination check *itself*, against the allowlist, on the resolved destination, in the acting request. A verdict is data, not authority.
2. **Bind checks to the current request and token** — the authorization inputs are `get_access_token()` *in this request*: scopes, subject, approval. Module-global verdict state is deleted, not narrowed; per-request state (the handle pattern from 03-10, minted *per request* and carrying *its* authorization) is the sanctioned cross-call form.
3. **Match the scope to the action** — `reports:read` authorizes reading reports; an *export* (moving salary data out of the boundary) is a write-shaped action: read-only-first demands its own scope *and* an approval gate. A read scope on a write action is the quiet overgrant that turns a validated check into a rubber stamp.

The same grammar closes the chapter's other threads: SSRF checks at the fetch (moment of use), credential redaction at the logging boundary (moment of emission), consent at the forwarding (moment of delegation). Validate where the privilege is spent.

## 5. Fundamental Concepts

| Term | Definition |
|---|---|
| SSRF | Attacker-induced requests from a privileged network position to unintended destinations |
| Metadata services | Link-local endpoints (169.254.169.254) exposing IAM credentials — the highest-value SSRF target |
| Exact-destination allowlist | Enumerated hosts/schemes/paths, matched against the fully resolved destination |
| Private/link-local denial | Deny-by-class (RFC 1918, 169.254/16, loopback) where enumeration is impossible |
| No-redirect rule | A passing URL can redirect to a failing one; the hop re-opens the checks |
| CIMD SSRF rule | AS fetching client-controlled metadata URLs SHOULD consider SSRF — spec-level instance |
| Credential-exposure paths | Environment (inheritance, crash dumps), logs (every-request bearers), errors (echoes), tool outputs (secrets into context) |
| Output contract | Tools return derived facts, never raw secret-bearing payloads |
| Confused deputy (MCP) | Privileged server acting on input arriving as model output — steerable by 04-05's channels |
| Proxy/consent MUST | Static-ID proxies MUST obtain per-client consent before forwarding to third-party AS |
| Token passthrough | The anti-pattern: accepting and forwarding tokens not issued to *this* server (MUST NOT) |
| TOCTOU window | The gap between requests — verdicts from one call authorize nothing in another |
| Action-time check | Revalidate at the moment of use, bound to the current request and token |
| Scope-action match | A read scope on a write action is an overgrant; exports/reads differ in kind |

## 6. Technical Architecture

```
THE THREE EXPOSURES (one sentence, three diagrams)

SSRF:                        the server's network position as the prize
  attacker ──url arg──► [tool handler] ──fetch──► { metadata | internal | loopback }
                            │ validate HERE: allowlist + range-deny +
                            ▼ no redirects + size caps (all at moment of use)
                        169.254.169.254 → IAM creds → exfiltration (if unblocked)

CREDENTIALS:                 everywhere the secret appears beyond its one consumer
  launch env ──► child env (inherit!)     crash dumps
  request log ◄── Authorization: Bearer … (EVERY request)
  error text  ◄── echoed inputs/URLs      stack traces
  tool output ──► MODEL CONTEXT (the most-exfiltrated artifact)
                            │ controls: minimal env / redaction filter /
                            ▼ error sanitization / output contracts

CONFUSED DEPUTY:             privilege + attacker-influenced input
  attacker ──(04-05)──► model context ──steers──► model output ──args──►
    [privileged tool] ──spends──► upstream privilege
                            │ controls: action-time scope+approval /
                            ▼ destination allowlist / no passthrough
```

## 7. Internal Execution Details

**Why URL checks must run on the *resolved* destination.** The argument's hostname resolves; the check that matters is on the address the connection will open. A name that resolves into `169.254.169.254` passes any string-level allowlist that names hosts; a `redirect` chain defeats checks on the first hop. Correct order: parse → resolve → *check the address against the range rules* → check the (scheme, host, port, path) against the allowlist → fetch with redirects off → cap the read.

**Where a redaction filter must sit.** At the logging boundary — a `logging.Filter` on the handler, not a convention on the call sites. The property to test (04-05's exercise): a poisoned message, logged, comes out clean; the filter never sees the *decision* of what to log, only the bytes. The same placement rule holds for error sanitization: at the exception→message boundary, not at each `raise`.

**Why the model's context is a credential-exposure path.** The context flows to: the model provider (an external API — your prompts and tool results are its input), the trace/log pipeline, any tool the model calls next, and the transcript storage. A secret in context is in *all* of those. The output contract is the only structural fix: the tool derives, never forwards.

**The consent gate's placement (the spec's MUST).** Before the third-party authorization flow — *per dynamically registered client*, on the proxy, with the user. The tutorial's mermaid sequence puts it exactly there; the gate is not at registration time, not at first use, but *before each forwarding* — action-time consent, the same grammar as action-time scopes.

## 8. Diagrams

```
TOCTOU BETWEEN TOOL CALLS (the Q10 bug, generalized)

 request 1 (user A):                          request 2 (user B):
   validate_destination(url)                    export_report(url, …)
     └─► verdict stored in                        └─ trusts ─┐
         MODULE-GLOBAL set  ◄──────── shared ────────────────┘
   (checked: prefix only)                      (never re-checked; wrong scope;
                                                different user; different moment)

 the window: everything between the two requests
   token revoked? scopes changed? user different? destination re-resolved?
 the fix: delete shared verdicts; revalidate at the moment of use,
   bound to THIS request's token + approval — the handle pattern (03-10),
   minted per request, carrying its own authorization
```

## 9. Code Examples

### 9.1 The SSRF-guarded fetch (all four defenses, moment-of-use)

```python
"""A URL-taking tool with the full SSRF defense set — checked at the fetch."""
from __future__ import annotations

import ipaddress
import socket

import httpx

from mcp.server.mcpserver.exceptions import ToolError

ALLOWED_DESTINATIONS = {                          # defense 1: exact allowlist
    ("https", "status.internal.example", 443, "/health"),
    ("https", "reports-share.internal", 443, "/"),
}
DENIED_NETS = tuple(ipaddress.ip_network(n) for n in (   # defense 2: deny-by-class
    "10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16",
    "169.254.0.0/16", "127.0.0.0/8", "fd00::/8",
))
MAX_FETCH_BYTES = 65_536                          # defense 4: size cap


def _resolve_all(host: str) -> list[ipaddress.IPv4Address | ipaddress.IPv6Address]:
    return [ipaddress.ip_address(ai[4][0])
            for ai in socket.getaddrinfo(host, None)]


def check_destination(url: str) -> None:
    """Moment-of-use validation: resolved, allowlisted, range-denied."""
    scheme, _, host_port, path, _, _ = _split_url(url)
    host, _, port = host_port.partition(":")
    if (scheme, host, int(port or 443), path.rstrip("/") or "/") not in ALLOWED_DESTINATIONS:
        raise ToolError(f"destination not allowlisted")          # no echo of url
    for addr in _resolve_all(host):
        if any(addr in net for net in DENIED_NETS):
            raise ToolError("destination resolves to a denied range")


async def guarded_fetch(url: str) -> bytes:
    check_destination(url)                                       # at the fetch
    async with httpx.AsyncClient(follow_redirects=False) as client:   # defense 3
        resp = await client.get(url)
        if resp.has_redirect_location:                           # 3xx: refuse
            raise ToolError("redirects are not followed")
        return resp.content[:MAX_FETCH_BYTES]
```

### 9.2 Action-time export: the Q10 pair, fixed

```python
"""The quiz Q10 tools with the confused-deputy + TOCTOU repairs.

Deleted: the module-global verdict set. Added: the export validates the
destination ITSELF (moment of use), checks the action-matching scope,
requires approval, and re-runs the egress controls per request.
"""
from mcp.server.mcpserver import Context
from mcp.server.mcpserver.exceptions import ToolError

EXPORT_SHARE_PREFIX = "https://reports-share.internal/"


@mcp.tool()
async def export_report(report_id: str, destination: str,
                        ctx: Context) -> str:
    """Export a report to the internal share (write-shaped: scope + approval)."""
    token = ctx.get_access_token() if hasattr(ctx, "get_access_token") else None
    scopes = set(token.scopes) if token else set()
    if "reports:export" not in scopes:            # ACTION-matched scope
        raise ToolError("reports:export required")  # (read ≠ export)
    if not ctx_approved_for("export"):            # the approval gate
        raise ToolError("export requires human approval")
    # Moment-of-use egress check — re-validated here, per request:
    if not destination.startswith(EXPORT_SHARE_PREFIX):
        raise ToolError("destination must be the internal share")
    check_destination(destination)                # resolved + range-denied
    report = await db.fetch_report(token.subject, report_id)   # user-scoped
    await post_capped(destination, report)        # size-capped egress
    return f"exported {report_id}"
# No validate_destination tool: verdicts live per-request, or they are
# shared state — and shared state is the bug, not the feature.
```

### 9.3 Credential hygiene: the three boundary filters

```python
"""Redaction at the log boundary; sanitization at the error boundary;
an output contract at the tool boundary. Filters, not conventions."""
import logging
import re

BEARER_RE = re.compile(r"Bearer\s+[A-Za-z0-9._-]+")
KEY_RE = re.compile(r"\bsk-[A-Za-z0-9]{16,}\b")


class RedactingFilter(logging.Filter):
    """Testable: a poisoned record comes out clean."""
    def filter(self, record: logging.LogRecord) -> bool:
        record.msg = KEY_RE.sub("sk-***", BEARER_RE.sub("Bearer ***", str(record.msg)))
        return True


def safe_error(action: str, exc: Exception) -> str:
    """The message names the failure class — never the values."""
    return f"{action} failed ({type(exc).__name__}); contact ops"  # no echo


async def service_status(service: str) -> dict:
    """Output contract: derived facts, never raw secret-bearing payloads."""
    raw = await internal_client.get_status(service)   # may contain tokens
    return {"service": service,                        # the derived summary
            "state": raw.state, "latency_ms": raw.latency_ms}
    # raw.body (secrets included) never enters the model's context
```

## 10. Practical Engineering Scenarios

**Scenario — the fleet's egress review.** monitoring-mcp gains a `fetch_dashboard(url)` tool for webhook URLs. The review applies this chapter as a checklist: exact allowlist of the two dashboard hosts; range denial (the server runs in a cloud VPC — the metadata endpoint is one crafted `host` header away); redirects off; 64 KB cap; the *same checks re-run per request* in the handler, not in a "validate" tool; output contract (dashboard *summary*, not the page body). The security tests craft each bypass: metadata URL, private-range resolution via a DNS name, a passing URL that 302s to 169.254.169.254, and a 10 MB response — each asserted blocked.

**Scenario — the deputy report.** An audit asks "is our reports server a confused deputy?" The answer, in this chapter's terms: yes by structure (it holds DB privileges users lack; its inputs arrive as model output), and the compensating controls are the action-matched scopes, the approval gate, the per-request egress validation, and the output contracts. The report cites the spec's proxy/consent MUST as the design precedent: consent at the moment of privilege delegation.

## 11. Common Mistakes

1. **String-prefix destination checks** — `startswith("https://internal")` matches `https://internal.evil.com`.
2. **Checking the argument, not the resolution** — a hostname that resolves into a denied range passes string-level checks.
3. **Following redirects** — the hop re-opens every check the first URL passed.
4. **"Validate first" tools with shared verdict state** — the TOCTOU bug: cross-request, cross-user verdict reuse.
5. **Read scope on a write-shaped action** — `reports:read` gating an *export*; the action's kind, not its noun, picks the scope.
6. **Token passthrough "just for this upstream"** — the spec's MUST NOT is absolute; on-behalf-of exists instead.
7. **Echoing inputs in error messages** — the helpful `invalid URL https://…?token=sk-…` printed the token.
8. **Returning raw internal payloads from tools** — the model context is the most-exfiltrated artifact in the system.
9. **Relying on the perimeter firewall** — the server's own fetches *are* the perimeter crossing; SSRF is the firewall bypass.
10. **Fixing TOCTOU by checking faster** — the fix is revalidation at use, bound to the current request, not narrowing the window.

## 12. Security Implications

- SSRF, credential exposure, and the confused deputy are the *spending* half of the threat model's injection rows: 04-05 put hostile instructions into the context; this chapter is what those instructions try to *buy*.
- **The model context is part of the credential-exposure surface** — treat tool outputs with the same discipline as log lines: derived facts only.
- **Shared mutable authorization state is a vulnerability class**, not a style issue: module-global verdicts are cross-user authorization reuse.
- **Consent and scope checks are action-time controls** (the spec's own placement of the consent MUST) — the moment of privilege delegation is the moment of validation.

## 13. Performance Considerations

- Range-denial and allowlist checks are microseconds (one DNS resolve the fetch needed anyway); never a reason to skip them.
- **Resolve once, check once, fetch once** — the same resolution serves the range check and the connection; don't resolve per check.
- Size caps are also throughput protection: a hostile response is rate-limited by what you buffer.
- The redaction filter is per-record regex — two small patterns; if hot-path logs are high-volume, filter at the *handler* (one placement), not per call site.

## 14. Engineering Trade-offs

| Decision | Wins | Costs |
|---|---|---|
| Allowlist vs pattern checks | Unbypassable for the enumerated set | Maintenance when destinations legitimately grow |
| Deny-by-class (private ranges) | Covers the unenumerable | Can break legitimate internal fetches (needs an explicit allowlist escape hatch) |
| Redirects off | Closes the re-opening hop | Some legitimate flows need them (then: validate each hop) |
| Per-request revalidation | Closes TOCTOU outright | Marginal per-request cost (the checks are cheap) |
| Output contracts | The context stays secret-free | Tool design effort; some tools are inherently raw (then: bounding + marking + the boundary) |
| Egress proxy (deployment tier) | Policy-enforced SSRF prevention by design | One more component to operate (the tutorial's SHOULD, not MUST) |

## 15. Official References

All MCP citations are the `2026-07-28` revision; sources verified 2026-12-22 via the official GitHub repository, per the academy's site-vs-repo convention.

- MCP authorization — security considerations (proxy/consent MUST; stolen-code path; CIMD SSRF SHOULD; token storage MUST / short-lived SHOULD): https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization/security-considerations
- MCP security best practices — Token Passthrough (the anti-pattern), SSRF (definition, targets, HTTPS/egress-proxy SHOULDs), Confused Deputy Problem (the attack; per-client consent MUST): https://modelcontextprotocol.io/docs/2026-07-28/tutorials/security/security_best_practices
- OAuth Client ID Metadata Document draft — SSRF attacks section (the spec-level SSRF instance): https://datatracker.ietf.org/doc/html/draft-ietf-oauth-client-id-metadata-document-00#name-server-side-request-forgery
- OAuth 2.1 (draft-ietf-oauth-v2-1-13) §7.1 (secure token storage — the MUST the security considerations incorporate): https://datatracker.ietf.org/doc/html/draft-ietf-oauth-v2-1-13#section-7.1
- Season 01 lesson 01-04 (SSRF first principles; the no-redirects rule): `seasons/season-01/lessons/01-04-http-and-transport-fundamentals.md`
- Season 03 lesson 03-10 (per-request handles — the sanctioned cross-call state): `seasons/season-03/lessons/03-10-concurrency-state-database-integration.md`
- Season 04 lesson 04-05 (the injection channels that steer the deputy's input): `seasons/season-04/lessons/04-05-prompt-injection-and-tool-poisoning.md`

## 16. Practical Exercises

Full set in `exercises/exercise-04-06.md`. Highlights:

1. **The bypass gauntlet** — five crafted URLs (prefix-trick, DNS-to-metadata, redirect-hop, localhost, oversized) against a naive checker and the guarded fetch.
2. **The deputy, executed** — the Q10 pair with the module-global set; the cross-user exfiltration demonstrated; then fixed per-request.
3. **The credential audit** — all four paths found and closed in a fixture server.
4. **Design: the fleet's egress policy** — allowlist + ranges + cap, as tested policy.

## 17. Knowledge Review

1. **Q:** Why must URL checks run on the *resolved* destination? **A:** String-level checks pass hostnames that resolve into denied ranges (metadata, private nets); the connection opens on the address, so the address is what the guard must judge.
2. **Q:** What does a module-global "validated" set actually authorize? **A:** Nothing, for any request: it stores verdicts from *other* requests (other users, other tokens, other moments) — cross-request authorization reuse; the acting request must revalidate, bound to its own token.
3. **Q:** Why is the AS fetching a Client ID Metadata Document SSRF-shaped? **A:** The *client* controls the document's URL; the AS is a privileged component fetching a client-supplied destination — the definition of the attack class; the spec's SHOULD acknowledges it.
4. **Q:** Why is `reports:read` the wrong scope for an export? **A:** Exports move data *out of* the boundary — a write-shaped action; read-only-first demands an action-matched export scope plus an approval gate.
5. **Q:** What makes the model's context a credential-exposure path? **A:** It flows to the provider API, traces, logs, and every tool the (steerable) model calls — a secret in context is in all of them; only output contracts keep it out.

## 18. Chapter Examination

Take the closed-book quiz: `assessments/season-04/quizzes/quiz-04-06.md` (100 points, pass ≥ 80). Lab: `labs/season-04/lab-04-06-ssrf-and-confused-deputy.ipynb`.
