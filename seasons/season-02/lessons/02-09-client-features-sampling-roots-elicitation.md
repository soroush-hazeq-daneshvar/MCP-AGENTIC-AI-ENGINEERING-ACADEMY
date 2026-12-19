# Chapter 02-09: Client Features — Sampling, Roots, Elicitation, and MRTR

```
Chapter:      02-09
Title:        Client Features — Sampling, Roots, Elicitation, and MRTR
Est. time:    5–7 hours
Prerequisites: Season 01 (JSON-RPC dispatcher 01-03; tool-calling loop 01-14), Season 02 chapters 02-01..02-08
Lesson file:  seasons/season-02/lessons/02-09-client-features-sampling-roots-elicitation.md
Exercises:    seasons/season-02/exercises/exercise-02-09.md
Quiz:         assessments/season-02/quizzes/quiz-02-09.md
Spec revision: 2026-07-28 (primary), with 2025-11-25 legacy interop flagged
```

## 1. Chapter Introduction

Everything you have built so far flows one way: the client asks, the server answers.
This chapter is about the reverse channel — cases where the *server needs something
from the client side*: a completion from the user's LLM (sampling), the directories
the user is working in (roots), or a direct answer from the user (elicitation). These
are called **client features**, and they are the most turbulent corner of the entire
protocol: all three were **deprecated in revision `2026-07-28`** (SEP-2577), and the
mechanism that used to carry them — servers initiating JSON-RPC requests to clients —
was **replaced outright** by the Multi Round-Trip Requests pattern (MRTR, SEP-2322).

That makes this chapter three lessons stacked into one, and we will be explicit about
which is which:

1. **The legacy wire forms** (`2025-11-25` and earlier): servers sent
   `sampling/createMessage`, `roots/list`, and `elicitation/create` as their own
   JSON-RPC requests over the connection. You must recognize these because they are
   still on the wire in every pre-July-2026 deployment.
2. **The modern delivery mechanism** (rev `2026-07-28`, SEP-2322): the server never
   initiates a request. It answers the client's request with an `InputRequiredResult`
   whose `inputRequests` map carries the sampling/roots/elicitation payloads; the
   client gathers the input and **retries the original request** with
   `inputResponses` in its params.
3. **The deprecations** (SEP-2577): roots → pass paths via tool parameters, resource
   URIs, or server configuration; sampling → integrate directly with LLM provider
   APIs; logging we covered in 02-08. Elicitation, delivered via MRTR, is *not* on
   the deprecated list — it is the surviving way for a server to ask a user something.

We finish with the full security model — consent, the `requestState` integrity rules,
URL-mode phishing — and an end-to-end MRTR implementation in raw Python: a server that
needs input, a client that responds, and a legacy elicitation handler for interop.

> **Spec sources for this chapter** (local corpus, downloaded 2026-12-19):
> `client__sampling.mdx`, `client__roots.mdx`, `client__elicitation.mdx`,
> `basic__patterns__mrtr.mdx` (all rev `2026-07-28`), `deprecated.mdx` (registry, rev
> `2026-07-28`), `changelog.mdx` (rev `2026-07-28`), `basic__index.mdx`
> (clientCapabilities), `schema.ts` (rev `2026-07-28`: `InputRequiredResult`,
> `InputRequests`, `InputResponses`, `InputResponseRequestParams`, `ElicitRequest`,
> `ElicitResult`, `CreateMessageRequest`, `ListRootsRequest`).

## 2. Learning Objectives

After completing this chapter you can:

1. State the deprecation status of each client feature in rev `2026-07-28` — which
   SEP, what migration path, what earliest-removal date — and which feature survives
   (elicitation) and in what form.
2. Describe the legacy server-initiated request model (`2025-11-25`): servers sending
   `sampling/createMessage`, `roots/list`, `elicitation/create` as JSON-RPC requests,
   and why rev `2026-07-28` removed it ("This is a breaking change", MRTR spec).
3. Implement the MRTR round trip exactly: `InputRequiredResult` (`resultType:
   "input_required"`, `inputRequests`, `requestState`) → client retry with
   `inputResponses` + `requestState` in params → final `complete` result; new JSON-RPC
   id on the retry.
4. Explain sampling's request shape: messages, `modelPreferences` (hints +
   cost/speed/intelligence priorities), `maxTokens` (client MUST respect),
   `systemPrompt`/`temperature`/`stopSequences` (client MAY modify or ignore), tools
   in sampling, `stopReason` values, and the tool-use/tool-result message constraints.
5. Explain roots: `file://` URIs, informational guidance not access control, and the
   migration to tool parameters/resource URIs/configuration.
6. Implement elicitation both modes: form mode (restricted JSON Schema subset) and
   URL mode (out-of-band, consent-gated), with the three response actions
   (`accept`/`decline`/`cancel`).
7. Apply the security model: human-in-the-loop consent, `requestState` as
   attacker-controlled input (HMAC/AEAD, replay binding), capability gating
   (`-32021`), URL-mode phishing defenses, sensitive-data rules for form mode.
8. Build a dual-mode client: MRTR-native, with a legacy elicitation handler for
   pre-`2026-07-28` servers.

## 3. Prerequisites

- **Season 01**: JSON-RPC dispatcher and the pending-request table (`01-03`); the
  tool-calling loop over Ollama (`01-14`) — sampling is the same loop, inverted.
- **Season 02**: per-request `_meta` and client capabilities (02-01..02-03);
  `resultType` polymorphism and prompts MRTR shape (02-07); utilities (02-08).
- Python 3.12, pydantic v2, httpx, pytest.

## 4. Theory: Detailed Explanation

### 4.1 The big picture: what changed and why

In revisions through `2025-11-25`, MCP connections were bidirectional at the JSON-RPC
level: a server processing `tools/call` could *pause* and send its own request —
`sampling/createMessage`, `roots/list`, or `elicitation/create` — to the client, wait
for the response, and continue. This required the server to hold in-flight state keyed
to the connection, which is precisely what a stateless, load-balanced protocol cannot
do.

Revision `2026-07-28` removed server-initiated requests entirely. The MRTR page states
it flatly: servers **MUST** send server-to-client requests (such as `roots/list`,
`sampling/createMessage`, or `elicitation/create`) using the MRTR pattern; "The
previous pattern of server-initiated requests is no longer supported. This is a
breaking change" (MRTR, rev `2026-07-28`). The transports page confirms the wire-level
consequence: on Streamable HTTP the server **MUST NOT** send independent JSON-RPC
requests on the SSE stream; on stdio the server **MUST NOT** write JSON-RPC requests
to stdout at all.

Independently, SEP-2577 deprecated two of the three features (deprecated.mdx, rev
`2026-07-28`):

| Feature | Status in `2026-07-28` | Migration path | Earliest removal |
|---|---|---|---|
| Roots | **Deprecated** (SEP-2577) | Pass directories/files via tool parameters, resource URIs, or server configuration | First revision on/after 2027-07-28 |
| Sampling | **Deprecated** (SEP-2577) | Integrate directly with LLM provider APIs | First revision on/after 2027-07-28 |
| Elicitation | **Active** — delivered via MRTR | n/a (survives) | n/a |

So the modern stack is: **elicitation over MRTR** for user input; **tool
parameters/resource URIs/config** instead of roots; **direct provider APIs** instead
of sampling. But every piece of the legacy stack is still on the wire somewhere, so
we learn both.

### 4.2 MRTR — the modern mechanism (SEP-2322)

The flow (MRTR, rev `2026-07-28`):

1. Client sends an initial request with the parameters needed for the operation.
2. Server determines it needs more information and responds requesting it.
3. Client gathers the information from the user or other sources, then **retries the
   original request** including the additional information.
4. Server determines it has enough and responds with the final result.

The three core types (schema.ts, rev `2026-07-28`):

**`InputRequests`** — a map of server→client requests. Keys are server-assigned string
identifiers, unique within the scope of the request; values are request objects that
MUST be one of `ElicitRequest`, `CreateMessageRequest`, `ListRootsRequest`:

```json
{
  "github_login": {
    "method": "elicitation/create",
    "params": {
      "mode": "form",
      "message": "Please provide your GitHub username",
      "requestedSchema": {
        "type": "object",
        "properties": { "name": { "type": "string" } },
        "required": ["name"]
      }
    }
  },
  "capital_of_france": {
    "method": "sampling/createMessage",
    "params": {
      "messages": [ { "role": "user", "content": { "type": "text", "text": "What is the capital of France?" } } ],
      "systemPrompt": "You are a helpful assistant.",
      "maxTokens": 100
    }
  }
}
```

**`InputResponses`** — the client's answers. Keys correspond to the `inputRequests`
keys; values are the matching results (`ElicitResult`, `CreateMessageResult`,
`ListRootsResult`):

```json
{
  "github_login": { "action": "accept", "content": { "name": "octocat" } },
  "capital_of_france": {
    "role": "assistant",
    "content": { "type": "text", "text": "The capital of France is Paris." },
    "model": "claude-3-sonnet-20240307",
    "stopReason": "endTurn"
  }
}
```

**`InputRequiredResult`** — the interim result. Fields: `resultType` — the literal
string `"input_required"`; optional `inputRequests`; optional `requestState`, an
opaque string meaningful only to the server. At least one of `inputRequests` or
`requestState` MUST be present (schema.ts doc comment; MRTR server requirements).

Where MRTR is allowed: servers **MAY** return `InputRequiredResult` on exactly three
client requests — `prompts/get`, `resources/read`, `tools/call` — and **MUST NOT** on
any other (MRTR, rev `2026-07-28`, Supported Requests).

**Server requirements** (MRTR, rev `2026-07-28` — each is normative):

- `inputRequests` keys MUST be unique within the scope of the request.
- `requestState`, if present, is opaque to the client; servers may encode it in any
  format (base64 JSON, encrypted JWT, serialized binary).
- If a client request contains `requestState`, servers **MUST** treat it as
  attacker-controlled input. If it influences authorization, resource access, or
  business logic, servers **MUST** protect its integrity (e.g. HMAC or AEAD) and
  **MUST** reject state that fails verification. Integrity protection MAY be omitted
  only when tampering can cause nothing worse than request failure.
- To prevent replay, servers **SHOULD** bind into the integrity-protected payload: the
  authenticated principal (reject state from a different principal), a short expiry
  (TTL), and an identifier for the originating request (e.g. method name + digest of
  salient parameters). These bound the replay window but do not guarantee single-use —
  servers needing one-time semantics MUST enforce that server-side.
- Servers **MUST NOT** send an `inputRequests` the client has not declared support
  for in its capabilities (e.g. no `elicitation/create` unless the client declared
  `elicitation`).
- Servers **MUST NOT** assume clients will fulfill the requests or retry — a server
  MAY return `InputRequiredResult` repeatedly to keep prompting.

**Client requirements** (MRTR, rev `2026-07-28`):

- If `inputRequests` is present, the client **MUST** construct the requested inputs
  before retrying; if absent, it **MAY** retry immediately.
- If `requestState` is present, the client **MUST** echo it back exactly on retry;
  **MUST NOT** inspect, parse, modify, or make assumptions about it; if absent, the
  client **MUST NOT** include one in the retry.
- The JSON-RPC `id` **MUST** be different between initial request and retry — they
  are independent requests.
- `inputRequests`/`requestState` affect only the retry of the original request — they
  MUST NOT leak into other concurrent requests.

**Error handling**: servers SHOULD validate that `inputResponses` is a valid object
and parse its contents; they SHOULD ignore unrecognized fields; if the client failed
to send all requested information and it is necessary, the server SHOULD respond with
a *new* `InputRequiredResult` asking again, rather than an error. If the user declines
or an error occurs, the client does not need to replay the initial call with an error
message — the server is not waiting for anything (the initial request already
terminated).

### 4.3 Sampling — LLM access through the client (deprecated)

Sampling lets a server request LLM completions *through* the client, so the client
keeps control of model access, selection, and permissions — "with no server API keys
necessary" (Sampling, rev `2026-07-28`). It is deprecated as of `2026-07-28`
(SEP-2577): new implementations SHOULD NOT adopt it; existing ones SHOULD migrate to
integrating directly with LLM provider APIs. We still learn the shape because (a)
legacy servers emit it, (b) it still arrives via MRTR `inputRequests` during the
deprecation window, and (c) its design constraints (model preferences, tool loops)
transfer directly to provider-API integration.

**Request** (`sampling/createMessage` params, delivered inside
`InputRequiredResult.inputRequests` in rev `2026-07-28`; as a standalone
server-initiated request in legacy revisions):

- `messages`: role (`user`/`assistant`) + content (text, image, audio, `tool_use`,
  `tool_result` blocks). The list of messages SHOULD NOT be retained between separate
  requests.
- `modelPreferences`: `hints` (advisory model-name substrings, evaluated in order;
  clients MAY map hints to equivalent models from different providers) plus three
  normalized priorities (0–1): `costPriority`, `speedPriority`, `intelligencePriority`.
- `systemPrompt`: optional; the client MAY modify or ignore it without telling the
  server.
- `temperature`, `stopSequences`, `metadata`: the client MAY modify or ignore them.
- `maxTokens`: **required**; the client **MUST** respect it.
- `includeContext`: `"none"` (default) / `"thisServer"` / `"allServers"` — the latter
  two deprecated since `2025-11-25` (SEP-2596); omit the field or use `"none"`.
- `tools` + `toolChoice` (with client `sampling.tools` capability declared):
  tool definitions scoped to the sampling request; `toolChoice.mode` is `"auto"`
  (default), `"required"`, or `"none"`.

**Result** (returned in `inputResponses` on the retried request): `role`
(`assistant`), `content` (single block or array — e.g. `tool_use` blocks for parallel
tool calls), `model`, `stopReason` — defined (non-exhaustively) as `"endTurn"`,
`"stopSequence"`, `"maxTokens"`, `"toolUse"`.

**Tool-loop constraints** (Sampling, rev `2026-07-28`): user messages containing tool
results MUST contain *only* tool results (no mixing with text/image/audio) — this
mirrors provider roles like OpenAI's "tool" role; every assistant message with
`tool_use` blocks MUST be followed by a user message of matching `tool_result` blocks
(each `id` matched by `toolUseId`) before anything else. The server executes the tool
uses itself, then continues with a new sampling request carrying the results —
capped by an iteration limit, optionally forcing `toolChoice: {mode: "none"}` on the
last iteration.

**Consent**: "there SHOULD always be a human in the loop with the ability to deny
sampling requests"; applications SHOULD provide UI to review requests, let users view
and edit prompts before sending, and present responses for review before delivery.

### 4.4 Roots — filesystem context (deprecated)

Roots inform servers about the directories and files the client considers relevant
(Roots, rev `2026-07-28`). Two sentences carry all the security weight: roots "are
informational guidance rather than an access-control mechanism. The protocol does
not enforce that servers stay within roots."

- `Root`: `uri` — **MUST** be a `file://` URI in the current specification — plus an
  optional display `name`.
- Deprecated as of `2026-07-28` (SEP-2577); migration: pass directories or files via
  tool parameters, resource URIs, or server configuration.
- In rev `2026-07-28`, a server that needs roots sends `roots/list` inside
  `InputRequiredResult.inputRequests`; the client returns `ListRootsResult`
  (`{"roots": [...]}`) in `inputResponses`. In legacy revisions it was a standalone
  server-initiated request, and clients could push changes with
  `notifications/roots/list_changed` — which SEP-2575 **removed** in `2026-07-28`
  (changelog, major change 5).
- Security: clients MUST only expose roots with appropriate permissions, validate
  URIs against path traversal, implement access controls; clients SHOULD prompt for
  consent before exposing roots; servers SHOULD respect root boundaries and validate
  paths against provided roots.

The deprecation rationale is practical: a tool parameter (`paths: [...]`) or a
resource URI is an explicit, per-request grant — stronger and simpler than a
connection-scoped informational list.

### 4.5 Elicitation — asking the user (active, via MRTR)

Elicitation lets a server request additional information from users through the
client, with the client maintaining control of the interaction (Elicitation, rev
`2026-07-28`). It has two modes:

**Form mode** — structured, in-band data collection. The request carries `mode`
(optional for form mode; defaults to `"form"` if omitted — clients MUST treat a
missing mode as form mode), `message` (why the interaction is needed), and
`requestedSchema`: a **restricted subset of JSON Schema** — flat objects whose
properties are strings, numbers, booleans, or enums; the only arrays allowed are
multi-select enums; supported string formats are `email`, `uri`, `date`,
`date-time`; all types support optional `default`s (clients SHOULD pre-populate).
Complex nested structures and advanced schema features are intentionally excluded to
keep client UIs simple.

**URL mode** — out-of-band interaction for sensitive data that must *not* pass
through the MCP client. The request carries `mode: "url"`, a `message`, and a `url`
(MUST be valid). Introduced in `2025-11-25`. The client presents the URL for consent,
opens it in a secure context, and the interaction happens between the user and the
server's page — credentials never transit the client. The client result is
`{"action": "accept"}` — meaning the user consented to *navigate*, not that the
interaction completed; the server learns completion from its own state when the
client retries. Note that in rev `2026-07-28` the `elicitationId` field and
`notifications/elicitation/complete` notification (introduced in `2025-11-25`) were
removed: under MRTR the client learns outcomes by retrying, and servers correlate
retries via their own identifier inside `requestState` (changelog, minor change 11).

**Response actions** — three, for both modes: `accept` (form: `content` contains the
submitted data matching the schema; URL: `content` omitted), `decline` (explicit
refusal), `cancel` (dismissed without a choice). Servers MUST NOT assume requests
always succeed and MUST handle decline/cancel/client-failure.

**Sensitive-data rule** (Elicitation, rev `2026-07-28`): servers **MUST NOT** use form
mode to request passwords, API keys, access tokens, or payment credentials, and
**MUST** use URL mode for interactions involving such information. General contact or
profile info (name, email, username) is not categorically prohibited.

**Capability declaration**: clients that support elicitation MUST declare the
`elicitation` capability in `_meta.io.modelcontextprotocol/clientCapabilities` on
each request, with `form` and/or `url` sub-objects; an empty object is equivalent to
form-mode-only (backwards compatibility); clients declaring the capability MUST
support at least one mode; servers MUST NOT send modes the client has not declared.

### 4.6 The security model, assembled

Three layers protect these flows:

1. **Capability gating.** Client capabilities travel per-request in `_meta`
   (`io.modelcontextprotocol/clientCapabilities`). Servers MUST NOT send
   `inputRequests` the client has not declared support for; the base spec provides
   `MissingRequiredClientCapabilityError` (`-32021`) for requests that require a
   capability the client did not include.
2. **Consent and review.** Sampling: SHOULD have a human in the loop who can deny,
   view, and edit. Elicitation: clients MUST make clear which server is asking,
   respect privacy, provide decline/cancel options, and let users review form
   responses before sending; URL mode requires explicit consent, full URL display,
   and secure opening (e.g. on iOS, SFSafariViewController is acceptable, WKWebView
   is not — the client/LLM must not be able to inspect content or user inputs).
3. **State integrity.** `requestState` passes through the client — a malicious or
   compromised client could modify it to alter server behavior, bypass authorization,
   or corrupt logic (MRTR, rev `2026-07-28`, Security). Hence: treat as
   attacker-controlled, integrity-protect with HMAC/AEAD when it matters, bind to
   principal + TTL + originating request, reject on verification failure.

URL-mode phishing deserves its own paragraph because it is the sharpest attack in the
chapter (Elicitation, rev `2026-07-28`): a malicious user (Alice) triggers an
elicitation from a benign server; the server generates an OAuth authorization URL;
Alice tricks a victim (Bob) into clicking it; Bob completes the flow thinking it is
his own; the server binds the third-party tokens to Alice's session — account
takeover. The mitigation is normative: the server **MUST** verify that the user who
opens the URL is the same user who triggered the elicitation (e.g. session cookie
compared against the authorization `sub` claim). Client-side rules: MUST NOT
auto-prefetch the URL or its metadata; MUST NOT open without explicit consent; MUST
show the full URL; SHOULD highlight the domain (subdomain spoofing) and warn on
Punycode. Servers MUST NOT include user-identifying info in the URL, and MUST NOT
provide pre-authenticated URLs.

## 5. Fundamental Concepts

1. **No server-initiated requests** (rev `2026-07-28`) — servers answer; they never
   ask. All server→client information needs ride inside results.
2. **Retry-with-input** — MRTR converts a mid-request dialogue into two independent
   client requests; the server reconstructs context from `requestState` alone, which
   is what keeps it stateless and load-balancer-friendly.
3. **Deprecation with a window** — roots and sampling remain functional until at
   least 2027-07-28; teach the legacy wire shapes because they are still deployed.
4. **Client capabilities are per-request** — `sampling`, `roots`, `elicitation`
   (with `form`/`url`) ride in `_meta` on every request; nothing is remembered.
5. **Hints vs requirements** — model hints, `systemPrompt`, `temperature` are
   advisory (client MAY modify/ignore); `maxTokens` is binding (client MUST respect).
6. **Informational ≠ authorization** — roots guide servers; they do not constrain
   them. Access control lives in the client's grants and the server's checks.
7. **Opaque server state** — `requestState` is a sealed blob: echo exactly, never
   parse; integrity-protect server-side.
8. **Three-action responses** — accept/decline/cancel is a complete grammar for user
   interaction; servers must handle all three.

## 6. Technical Architecture

The MRTR round trip as components:

```text
        CLIENT                                          SERVER (stateless)
┌───────────────────────────┐                 ┌────────────────────────────────┐
│ request builder           │                 │ handler for tools/call          │
│  params + _meta (version, │  POST           │  ├─ needs input?                │
│  clientInfo, caps)        │ ──────────────► │  │   └─ build InputRequests    │
│                           │                 │  │      (elicitation/create,   │
│ response demux            │                 │  │       sampling/createMsg,   │
│  ├─ resultType=complete   │ ◄────────────── │  │       roots/list)           │
│  │    → resolve future    │  InputRequired │  ├─ seal requestState:         │
│  └─ resultType=input_req  │  Result         │  │   payload{principal, exp,    │
│       → input pipeline    │                 │  │   request digest} + AEAD     │
│                           │                 │  └─ return resultType:         │
│ input pipeline            │                 │      "input_required"          │
│  ├─ capability check      │                 │                                │
│  ├─ consent UI (form/url/ │                 │ on retry:                      │
│  │   sampling review)     │                 │  ├─ verify requestState (AEAD, │
│  ├─ gather ElicitResult / │                 │  │   principal, TTL, digest)   │
│  │   CreateMessageResult / │  POST retry   │  ├─ validate inputResponses     │
│  │   ListRootsResult       │ ──────────────►│  ├─ ignore unknown keys         │
│  └─ retry ORIGINAL method │  same params   │  ├─ missing info? → new         │
│     + inputResponses      │  + inputResp.  │  │   InputRequiredResult        │
│     + requestState        │  + reqState    │  └─ complete → resultType:     │
│     (NEW jsonrpc id)      │ ◄────────────── │      "complete"                │
└───────────────────────────┘                 └────────────────────────────────┘
```

Legacy interop lane (for pre-`2026-07-28` servers):

```text
┌───────────────────────────┐                 ┌────────────────────────────────┐
│ legacy request listener   │  server-init.   │ legacy server (2025-11-25)      │
│  pending table keyed by   │ ◄────────────── │  sends elicitation/create as   │
│  server-chosen id         │   JSON-RPC      │  its own JSON-RPC request      │
│  → consent UI             │    request      │  (on SSE stream / stdio)       │
│  → result with same id    │ ──────────────► │                                │
└───────────────────────────┘   response      └────────────────────────────────┘
```

Design notes:

- **The client's response demux is the heart**: one place inspects `resultType`; a
  `complete` resolves the pending future, an `input_required` routes to the input
  pipeline, which must know how to satisfy all three request types the server may
  embed.
- **The server's requestState sealer** is a small AEAD (e.g. AES-GCM or HMAC) box:
  payload = principal + expiry + method + digest of salient params. It is the *only*
  state that crosses the round trip, and it is self-verifying.
- **The legacy listener** coexists with the MRTR pipeline: era detection (02-12)
  decides which lane a server uses; the pending table for server-initiated requests is
  the same `{id: Future}` structure you built in Season 01 — the roles are just
  reversed.

## 7. Internal Execution Details

**Server: deciding to ask.** Inside a `tools/call` handler, "needs input" is a branch
on the arguments: `deploy_rollback` without a confirmed ticket number → build an
`ElicitRequest` (form mode, one string field), seal the original arguments into
`requestState`, return `InputRequiredResult`. The handler must check the request's
`clientCapabilities` first: no `elicitation` declared → do not embed
`elicitation/create` (the server MUST NOT); either fail with `-32021` (the base-spec
error for a required missing capability) or degrade (e.g. return an error result
asking the user to supply the ticket as an argument).

**Server: sealing and verifying.** The seal is `base64(aead_encrypt(key, nonce,
payload))`. The payload includes: the authenticated principal (from request
credentials), an expiry (we use 10 minutes), the method name, and a digest of the
salient original params (so state cannot be replayed onto a different request). On
retry: decrypt (reject on auth failure — the spec's MUST), check principal match,
check expiry, check the digest matches the retried params. Unknown-but-valid state
from a *different* request fails the digest check — that is the cross-request replay
defense the spec's SHOULD asks for.

**Client: the retry builder.** Given `InputRequiredResult`, the client: (1) for each
key in `inputRequests`, dispatch on `method` — `elicitation/create` → render the
form (or URL consent flow); `sampling/createMessage` → consent + LLM call;
`roots/list` → return configured roots; (2) collect results into `inputResponses`
under the *same keys*; (3) rebuild the original request with a **new id**, original
params, plus `inputResponses` and `requestState` (only if the server sent one); (4)
send. If the user declines, the client MAY simply not retry — the server is not
waiting (the spec says so explicitly for sampling and roots error handling); our
client surfaces the decline to the caller and drops the operation.

**Client: legacy elicitation listener.** For a legacy server, the client's
JSON-RPC *server* side (it must implement one!) receives `elicitation/create` as a
request with a server-chosen id, shows the same consent UI, and responds with an
`ElicitResult` carrying that id. The form rendering and URL consent code is shared
between the MRTR pipeline and the legacy listener — only the transport of the
request differs (embedded in a result vs. standalone request).

**Sampling internals (when you must support it).** The client maps `modelPreferences`
to a concrete model: hints are substrings matched against available model names in
order; priorities (cost/speed/intelligence, 0–1) trade off against each other and
your fleet's catalog. With Ollama (Season 01), "cost" is local GPU time — the mapping
is yours to define; the spec only fixes the wire shape. Enforce `maxTokens` at the
provider call; normalize `stopReason` from the provider's finish reason into
`endTurn`/`maxTokens`/`stopSequence`/`toolUse`.

## 8. Diagrams

**MRTR end-to-end (elicitation inside `tools/call`):**

```text
 User        Client                                    Server
  │            │ tools/call (id: 1, rollback,         │
  │            │           {service: "api"})           │
  │            │──────────────────────────────────────►│ no ticket → needs input
  │            │◄──────────────────────────────────────│
  │            │ result: { resultType: "input_required",│
  │            │   inputRequests: { "ticket": {        │
  │            │     method: "elicitation/create",    │
  │            │     params: {mode:"form", message,   │
  │            │       requestedSchema:{ticket:string}}│
  │            │   }},                                 │
  │            │   requestState: "gAAAA..." }          │
  │  form:     │                                       │
  │  "OPS-42"  │ (user reviews; accept)                 │
  │ ──────────►│                                       │
  │            │ tools/call (id: 2, rollback,           │
  │            │   {service:"api"},                    │
  │            │   inputResponses: { ticket:           │
  │            │     {action:"accept",                 │
  │            │      content:{ticket:"OPS-42"}} },     │
  │            │   requestState: "gAAAA...")           │
  │            │──────────────────────────────────────►│ verify state; validate
  │            │◄──────────────────────────────────────│ resultType:"complete"
  │            │ CallToolResult                        │
```

**URL-mode elicitation (out-of-band):**

```text
 Client                                Server                User's browser
   │ tools/call (id: 1)                  │                       │
   │────────────────────────────────────►│                       │
   │◄────────────────────────────────────│                       │
   │ input_required: elicitation/create │                       │
   │   {mode:"url", url:"https://srv/   │                       │
   │    connect?state=...", message}     │                       │
   │ show full URL, consent ── User: "open it"                    │
   │────────────────────────────────────────────────────────────►│ user enters API key
   │                                     │◄──────────────────────│ on the server's page
   │ tools/call (id: 2, action:accept,  │   (credentials NEVER   │ over HTTPS
   │   requestState)                    │    transit the client) │
   │────────────────────────────────────►│ server checks its own
   │◄────────────────────────────────────│ state: flow complete?
   │ final result (or another           │
   │ input_required — retry later)      │
```

**Legacy lane (pre-2026-07-28 server):**

```text
 Client                                          Legacy Server
   │ tools/call (id: 1)                             │
   │──────────────────────────────────────────────►│
   │◄──────────────────────────────────────────────│
   │   elicitation/create (id: "srv-9")   ← SERVER-INITIATED REQUEST
   │   (user answers)                              │
   │ result: ElicitResult (id: "srv-9")           │
   │──────────────────────────────────────────────►│
   │◄──────────────────────────────────────────────│
   │   tools/call response (id: 1)                 │
```

## 9. Code Examples

### 9.1 Server: `requestState` sealing and the `InputRequiredResult` builder

```python
"""MRTR server side: seal/verify requestState; build InputRequiredResult.
All rules per basic__patterns__mrtr.mdx (rev 2026-07-28)."""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import time
from typing import Any

STATE_TTL_S = 600  # short expiry: spec SHOULD (replay bound)


def _key() -> bytes:
    return os.environ["MCP_STATE_KEY"].encode()  # 32 bytes


def seal_request_state(principal: str, method: str, params: dict[str, Any]) -> str:
    """Opaque state: payload + HMAC-SHA256. Client MUST NOT inspect it."""
    payload = {
        "principal": principal,
        "method": method,
        "digest": hashlib.sha256(
            json.dumps(params, sort_keys=True).encode()
        ).hexdigest(),
        "exp": int(time.time()) + STATE_TTL_S,
    }
    body = json.dumps(payload, separators=(",", ":")).encode()
    mac = hmac.new(_key(), body, hashlib.sha256).digest()
    return base64.urlsafe_b64encode(body + mac).decode()


def verify_request_state(
    state: str, principal: str, method: str, params: dict[str, Any]
) -> dict[str, Any] | None:
    """Returns the payload, or None → reject with -32602.

    Spec: requestState is attacker-controlled input; MUST verify integrity and
    reject on failure; SHOULD bind principal, expiry, and originating request.
    """
    try:
        raw = base64.urlsafe_b64decode(state.encode())
        body, mac = raw[:-32], raw[-32:]
    except Exception:
        return None
    if not hmac.compare_digest(hmac.new(_key(), body, hashlib.sha256).digest(), mac):
        return None
    payload = json.loads(body)
    if payload["principal"] != principal:      # cross-user replay
        return None
    if time.time() > payload["exp"]:           # expired
        return None
    if payload["method"] != method:            # cross-request replay
        return None
    digest = hashlib.sha256(json.dumps(params, sort_keys=True).encode()).hexdigest()
    if payload["digest"] != digest:            # state from a different request
        return None
    return payload


def build_input_required(
    input_requests: dict[str, dict[str, Any]] | None,
    request_state: str | None,
) -> dict[str, Any]:
    """InputRequiredResult. At least one of the two MUST be present (spec MUST)."""
    if input_requests is None and request_state is None:
        raise ValueError("InputRequiredResult needs inputRequests or requestState")
    result: dict[str, Any] = {"resultType": "input_required"}
    if input_requests is not None:
        result["inputRequests"] = input_requests
    if request_state is not None:
        result["requestState"] = request_state
    return result
```

### 9.2 Server: a `tools/call` handler that asks, then completes

```python
"""tools/call "rollback" — needs a confirmed ticket; asks via MRTR elicitation."""
from __future__ import annotations

from typing import Any

from mrtr_server import build_input_required, seal_request_state, verify_request_state


def _client_caps(meta: dict[str, Any]) -> dict[str, Any]:
    return meta.get("io.modelcontextprotocol/clientCapabilities", {})


async def handle_rollback(params: dict[str, Any], meta: dict[str, Any],
                          principal: str) -> dict[str, Any]:
    caps = _client_caps(meta)
    if "elicitation" not in caps:
        # Spec: servers MUST NOT send inputRequests the client did not declare.
        # Base spec: MissingRequiredClientCapabilityError = -32021.
        raise JsonRpcError(-32021, "rollback requires the elicitation capability",
                           {"requiredCapabilities": ["elicitation"]})

    responses = params.get("inputResponses")
    if not responses:
        # First attempt: ask for the ticket via form-mode elicitation.
        ask = {
            "ticket": {
                "method": "elicitation/create",
                "params": {
                    "mode": "form",
                    "message": "Rollback of service "
                               f"{params['arguments']['service']} needs a ticket id",
                    "requestedSchema": {
                        "type": "object",
                        "properties": {"ticket": {"type": "string",
                                                   "minLength": 3}},
                        "required": ["ticket"],
                    },
                },
            }
        }
        state = seal_request_state(principal, "tools/call", params)
        return build_input_required(ask, state)

    # Retry: verify state, read the answer.
    payload = verify_request_state(
        params["requestState"], principal, "tools/call", params
    )
    if payload is None:
        raise JsonRpcError(-32602, "Invalid or expired requestState")
    answer = responses.get("ticket", {})
    if answer.get("action") != "accept":
        return tool_text(f"User {answer.get('action', 'cancel')}ed the rollback.")
    ticket = answer.get("content", {}).get("ticket", "")
    return tool_text(f"Rolled back {params['arguments']['service']} "
                     f"under ticket {ticket}.")


def tool_text(text: str) -> dict[str, Any]:
    return {"resultType": "complete",
            "content": [{"type": "text", "text": text}], "isError": False}
```

### 9.3 Client: MRTR pipeline + legacy elicitation listener

```python
"""Client side: response demux, input pipeline, retry builder, legacy listener."""
from __future__ import annotations

import itertools
from typing import Any

_ids = itertools.count(1)


class MrtrClient:
    def __init__(self, transport: Any, capabilities: dict[str, Any]) -> None:
        self._transport = transport
        self._caps = capabilities  # e.g. {"elicitation": {"form": {}, "url": {}}}

    async def call_tool(self, name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        params: dict[str, Any] = {"name": name, "arguments": arguments}
        while True:
            response = await self._transport.request("tools/call", dict(params))
            result = response["result"]
            if result.get("resultType", "complete") == "complete":
                return result  # absent resultType (older server) == "complete"
            # input_required: gather inputs, retry the ORIGINAL request.
            responses: dict[str, Any] = {}
            for key, req in result.get("inputRequests", {}).items():
                responses[key] = await self._fulfill(req["method"], req.get("params", {}))
            if responses:
                params["inputResponses"] = responses
            if "requestState" in result:
                # MUST echo exactly; MUST NOT inspect/modify; MUST NOT invent one.
                params["requestState"] = result["requestState"]
            # Loop continues with a NEW jsonrpc id (transport.request mints one).

    async def _fulfill(self, method: str, params: dict[str, Any]) -> dict[str, Any]:
        if method == "elicitation/create":
            return await self._elicit(params)
        if method == "sampling/createMessage":
            return await self._sample(params)      # deprecated feature: consent first
        if method == "roots/list":
            return {"roots": self._configured_roots()}
        raise ValueError(f"Unsupported input request method: {method}")

    async def _elicit(self, params: dict[str, Any]) -> dict[str, Any]:
        mode = params.get("mode", "form")           # missing mode == form (spec MUST)
        if mode == "url":
            # Client MUST: show full URL, get explicit consent, open securely,
            # never auto-prefetch. Result carries no content.
            ok = await self._consent_url(params["url"], params["message"])
            return {"action": "accept"} if ok else {"action": "decline"}
        content = await self._render_form(params["requestedSchema"], params["message"])
        if content is None:
            return {"action": "cancel"}
        return {"action": "accept", "content": content}


class LegacyElicitationListener:
    """Interop lane for pre-2026-07-28 servers: they send elicitation/create as a
    standalone JSON-RPC request with their own id; we answer with the same id."""

    def __init__(self, client: MrtrClient) -> None:
        self._client = client

    async def on_server_request(self, message: dict[str, Any]) -> dict[str, Any]:
        if message.get("method") != "elicitation/create":
            raise JsonRpcError(-32601, "Unsupported server-initiated request")
        result = await self._client._elicit(message.get("params", {}))
        return {"jsonrpc": "2.0", "id": message["id"], "result": result}
```

### 9.4 Sampling fulfillment (deprecated feature, interop only)

```python
"""sampling/createMessage fulfillment for the input pipeline.
Deprecated since 2026-07-28 (SEP-2577) — kept for legacy interop; the migration
is direct LLM provider API calls. Wire shapes per client__sampling.mdx."""
from __future__ import annotations

from typing import Any


async def fulfill_sampling(params: dict[str, Any], ollama: Any,
                           consent: Any) -> dict[str, Any]:
    if not await consent(params):                  # human-in-the-loop (spec SHOULD)
        raise SamplingDeclined()
    messages = [
        {"role": m["role"], "content": _to_ollama(m["content"])}
        for m in params["messages"]
    ]
    # maxTokens: client MUST respect. temperature/stopSequences: MAY be ignored.
    completion = await ollama.chat(
        model=_pick_model(params.get("modelPreferences")),  # hints + priorities
        messages=messages,
        options={"num_predict": params["maxTokens"]},
    )
    return {
        "role": "assistant",
        "content": {"type": "text", "text": completion["message"]["content"]},
        "model": completion["model"],
        "stopReason": _stop_reason(completion),   # endTurn|maxTokens|stopSequence|toolUse
    }


def _pick_model(prefs: dict[str, Any] | None) -> str:
    """Hints are advisory substrings evaluated in order; client makes final choice."""
    for hint in (prefs or {}).get("hints", []):
        for candidate in ("qwen3:8b", "llama3.2:3b"):   # your local catalog
            if hint["name"].lower() in candidate:
                return candidate
    return "llama3.2:3b"
```

## 10. Practical Engineering Scenarios

1. **Rollback with human confirmation.** A `rollback` tool that must not run on vibes:
   the server returns `input_required` with a form-mode elicitation asking for the
   ticket id; the client renders the form; the retry carries the answer sealed to the
   original request. Deterministic human sign-off, zero server-side session state —
   the pattern replaces the "are you sure?" confirmation you would otherwise hack
   into tool arguments.
2. **Server needs a third-party API key.** A Jira-integration server needs the user's
   API token. Form mode is forbidden for credentials (MUST NOT, per the elicitation
   spec); URL mode sends the user to `https://jira-bridge.example/connect`, where they
   authenticate directly with the server's page. The token never touches the client,
   the LLM context, or your logs.
3. **Code-review server that summarizes diffs.** Pre-2026-07-28 this server used
   sampling: it sent the diff to the client's LLM for a first-pass summary. The
   migration path (SEP-2577) is direct provider-API integration — the server calls the
   LLM itself with its own key. During the window, a dual-mode server embeds
   `sampling/createMessage` in `inputRequests` for clients that still declare
   `sampling`.
4. **Workspace-aware file tools.** A code-search server used `roots/list` to learn the
   repos in scope. Migration: the client passes `paths` as tool arguments (explicit
   per-request grant), or the server reads configured roots from its own config. The
   deprecated flow remains recognizable in older deployments.
5. **Load-balanced fleet.** Your MRTR servers sit behind an L7 balancer with no
   sticky sessions. Because all state is in `requestState` (sealed, verified,
   expiry-bound), the retry can land on a *different* instance and still complete.
   This is the entire reason server-initiated requests died.

## 11. Common Mistakes

1. **Reusing the JSON-RPC id on the MRTR retry.** The spec is a MUST: the retry is an
   independent request with a different id. Reusing the id breaks correlation tables
   and makes retries indistinguishable from duplicates.
2. **Parsing `requestState` client-side.** MUST NOT inspect, parse, modify, or
   assume. The classic bug: "optimizing" by reading the state to prefill the form.
   It is a sealed blob; echo it verbatim.
3. **Inventing a `requestState` when the server sent none.** Client MUST NOT include
   one in the retry if the result had none. A fabricated state fails server
   verification and turns a working flow into a `-32602`.
4. **Sending `inputRequests` for undeclared capabilities.** Server MUST NOT embed
   `elicitation/create` for a client that declared no `elicitation` — the correct
   behavior is `-32021` (or graceful degradation), not "send it anyway."
5. **Returning `InputRequiredResult` from an unsupported method.** Only `prompts/get`,
   `resources/read`, `tools/call` MAY carry it (MUST NOT elsewhere) — e.g. answering
   `completion/complete` with `input_required` is a spec violation.
6. **Treating roots as a security boundary.** The spec says it plainly: roots are
   informational; the protocol does not enforce that servers stay within them.
   Access control is the client's grants and the server's own checks.
7. **Requesting secrets via form mode.** MUST NOT — passwords, API keys, access
   tokens, payment credentials go through URL mode. This is the sharpest MUST in the
   chapter.
8. **Mixing tool results with other content in sampling messages.** User messages
   with `tool_result` blocks MUST contain only tool results; every `tool_use` MUST be
   matched by a `tool_result` with the same `toolUseId` before the conversation
   continues.
9. **Ignoring `maxTokens`.** The client MUST respect it; a fulfillment that forwards
   provider defaults silently changes the contract (and the cost profile).
10. **Assuming the user accepted.** Three actions exist; decline and cancel are
    first-class. A server that only handles `accept` hangs or corrupts state on the
    first decline.

## 12. Security Implications

- **`requestState` is the crown-jewel attack surface.** It crosses the client
  boundary and comes back attacker-controlled. The spec's server requirements are
  non-negotiable: treat as attacker input; HMAC/AEAD when state influences
  authorization, resource access, or business logic; reject on verification failure;
  bind principal, expiry, and originating-request digest to bound replay. Skimping
  here is how you get cross-user state injection — one tenant's retry completing
  another tenant's operation.
- **Consent is the sampling firewall.** A server you connect to can ask your LLM to
  generate anything; the human-in-the-loop SHOULD (review, edit, deny) is what keeps
   a malicious server from laundering prompts through your model and your API budget.
  Rate-limit and audit every fulfillment.
- **URL mode is a phishing vector by design.** The defenses are normative on both
  sides: server MUST verify the URL-opener is the elicitation-triggering user
  (session-vs-`sub` comparison); server MUST NOT ship pre-authenticated URLs or
  user-identifying data in them; client MUST NOT auto-prefetch, MUST get explicit
  consent, MUST show the full URL, SHOULD highlight domains and flag Punycode.
- **Form-mode schema restrictions are a safety feature, not a limitation.** The flat
  subset exists so clients can render *and validate* without executing arbitrary
  schema logic. A client that "helpfully" supports nested schemas is building an
  attack surface the spec explicitly excluded.
- **Capability gating is enforcement, not documentation.** Per-request
  `clientCapabilities` mean a server cannot claim "the client said yes at connect
  time" — there is no connect time. Every request re-states the grants; every
  `inputRequests` MUST fall inside them.
- **Elicitation binds identity server-side.** Servers MUST NOT rely on
  client-provided user identification without verification ("I am joe@example.com"
  is not authentication); derive identity from authorization credentials (e.g. the
  `sub` claim) when the server stores state across the round trip.

## 13. Performance Considerations

- **MRTR trades a server-held connection for a client retry.** The legacy
  server-initiated model kept one request in flight while the user thought; MRTR
  terminates it and re-issues. Server memory drops from O(pending dialogues) to
  O(state-blob size), at the cost of retransmitting the original params on retry —
  usually a few hundred bytes. For fleets, this is a large win.
- **`requestState` size discipline.** Seal the *minimum* salient params (or a digest
  plus a server-side store id if params are large). A 10 KB state blob on every
  retry adds up at scale; the digest approach keeps the wire small while the server
  keeps the payload in its own cache.
- **TTL on state is a garbage collector.** The 10-minute expiry bounds both replay
  risk and your state-verification cache growth; expired states fail fast with
  `-32602` and the client restarts the flow.
- **Sampling latency is consent latency.** The LLM call is usually faster than the
  human review step. Budget UI round trips; pre-render consent forms from
  `requestedSchema` while the request is in flight if you want to shave perceived
  latency.
- **Completion vocabularies for elicitation.** Form-mode enums are the cheap path:
  a 5-option radio beats a free-text field for both validation cost and downstream
  LLM token cost. Prefer enums wherever the answer space is known.

## 14. Engineering Trade-offs

- **MRTR vs server-initiated requests.** MRTR wins on statelessness, load-balancer
   friendliness, and retry semantics (the "request" is always client-owned); it
   costs a second round trip and a state-sealing discipline. The protocol chose
   correctly for the fleet case; a single-user local tool barely notices either way.
- **Elicitation vs tool-argument design.** Asking mid-flow (elicitation) moves the
   decision to the moment of need but interrupts automation; requiring the argument
   up front (tool params) keeps flows scriptable but pushes the burden to the caller.
   Rule of thumb: if a script should be able to run it unattended, make it a
   parameter; if a human *must* decide, elicit.
- **URL mode vs form mode.** URL mode is strictly safer for credentials but requires
   a server-hosted page, an identity check, and a user with a browser — heavy for
   "what's your email?". Form mode is one round trip but MUST NOT carry secrets.
   Choose by data sensitivity, full stop.
- **Sealing state vs storing it.** Sealed `requestState` (our choice) needs no
   server-side store and survives instance loss; stored state (server-side id in the
   blob) allows richer context and smaller wires but re-introduces a stateful
   dependency — the thing MRTR exists to kill. Seal unless the params are huge.
- **Supporting legacy sampling vs migrating.** Every month of legacy support extends
   interop and delays the security win of dropping a deprecated, LLM-spend-bearing
   feature. Plan the drop against the registry's earliest-removal date
   (≥ 2027-07-28), not "when clients stop asking".

## 15. Official References

All URLs accessed 2026-12-19.

- Multi Round-Trip Requests (basic pattern), revision `2026-07-28`:
  https://modelcontextprotocol.io/specification/2026-07-28/basic/patterns/mrtr
- Sampling (client feature), revision `2026-07-28` — deprecation notice, request and
  result shapes, tool-loop constraints:
  https://modelcontextprotocol.io/specification/2026-07-28/client/sampling
- Roots (client feature), revision `2026-07-28` — deprecation notice, `file://` URIs:
  https://modelcontextprotocol.io/specification/2026-07-28/client/roots
- Elicitation (client feature), revision `2026-07-28` — form/URL modes, response
  actions, security requirements:
  https://modelcontextprotocol.io/specification/2026-07-28/client/elicitation
- Deprecated features registry, revision `2026-07-28`:
  https://modelcontextprotocol.io/specification/2026-07-28/deprecated
- Key changes (changelog), revision `2026-07-28` — MRTR introduction, removal of
  `notifications/elicitation/complete` and `elicitationId`:
  https://modelcontextprotocol.io/specification/2026-07-28/changelog
- Base protocol `_meta` (clientCapabilities, `-32021`), revision `2026-07-28`:
  https://modelcontextprotocol.io/specification/2026-07-28/basic/index
- Canonical TypeScript schema, revision `2026-07-28`:
  https://github.com/modelcontextprotocol/specification/blob/main/schema/2026-07-28/schema.ts
- SEP-2322 (MRTR): https://github.com/modelcontextprotocol/modelcontextprotocol/pull/2322
- SEP-2577 (deprecate Roots/Sampling/Logging):
  https://github.com/modelcontextprotocol/modelcontextprotocol/pull/2577
- SEP-2596 (feature lifecycle policy):
  https://github.com/modelcontextprotocol/modelcontextprotocol/pull/2596

## 16. Practical Exercises

Work the exercises in `seasons/season-02/exercises/exercise-02-09.md`:

1. Implement the server-side `requestState` sealer/verifier with full replay binding.
2. Build the MRTR client pipeline: demux, fulfill, retry with a new id.
3. Add URL-mode elicitation with consent and phishing defenses.
4. **Debug**: fix a client that reuses ids and fabricates `requestState`.
5. **Design**: choose elicitation vs tool parameters vs URL mode for five flows.
6. Wire the legacy elicitation listener for pre-`2026-07-28` interop.

## 17. Knowledge Review

**Q1. In revision `2026-07-28`, how does a server ask a client for input, and on
which requests may it do so?**
A1. By returning an `InputRequiredResult` (`resultType: "input_required"`,
`inputRequests` map, optional `requestState`) on `prompts/get`, `resources/read`, or
`tools/call` — and no other requests. The client gathers the input and retries the
original request with `inputResponses` (and `requestState` if provided) in params,
using a new JSON-RPC id. Servers MUST NOT initiate JSON-RPC requests to clients
(MRTR, rev `2026-07-28`).

**Q2. Which client features are deprecated in `2026-07-28`, with what migrations, and
which survives?**
A2. Roots (→ pass directories/files via tool parameters, resource URIs, or server
configuration) and Sampling (→ integrate directly with LLM provider APIs) are
deprecated per SEP-2577, earliest removal ≥ 2027-07-28. Elicitation survives,
delivered via MRTR (deprecated.mdx, rev `2026-07-28`).

**Q3. What are the client's four obligations when it receives an
`InputRequiredResult` with `requestState`?**
A3. (1) Construct the requested inputs before retrying (if `inputRequests` present);
(2) echo `requestState` back exactly on the retry; (3) never inspect, parse, modify,
or make assumptions about its contents — and never include one if the server did not
send it; (4) use a different JSON-RPC id on the retry (MRTR, rev `2026-07-28`).

**Q4. Which sampling parameters must the client respect, and which may it modify or
ignore?**
A4. The client MUST respect `maxTokens` (required). It MAY modify or ignore
`systemPrompt`, `temperature`, `stopSequences`, `metadata`, and `includeContext`
without communicating this to the server. Model hints are advisory — the client makes
the final selection (Sampling, rev `2026-07-28`).

**Q5. Why must servers use URL mode (not form mode) for API keys, and what identity
check does URL mode impose?**
A5. Form-mode data passes through the MCP client, so servers MUST NOT use it for
passwords, API keys, access tokens, or payment credentials — URL mode keeps the
interaction out-of-band. The server MUST verify that the user who opens the URL is
the same user who triggered the elicitation (e.g. session cookie vs authorization
`sub` claim), preventing the phishing/account-takeover flow (Elicitation, rev
`2026-07-28`).

## 18. Chapter Examination

Take the chapter quiz: `assessments/season-02/quizzes/quiz-02-09.md` (10 questions:
MRTR shapes and rules, deprecation registry details, sampling constraints, roots
semantics, elicitation modes and actions, requestState security, capability gating).
Then proceed to chapter 02-10 — progress, cancellation, pagination in practice, and
the tasks extension for long-running work.
