# Season 02 — Exercise 02-07: Prompts on the Raw Protocol

**Lesson:** `seasons/season-02/lessons/02-07-prompts.md`
**Est. total time:** 3–4.5 hours
**Stack:** Python 3.12, pydantic v2, pytest — no MCP SDK (raw JSON-RPC only)

---

## Exercise 1: Prompt registry and paginated `prompts/list` (40 min)

Build the typed models and the paginated list operation exactly as the spec shapes them
(schema.ts rev `2026-07-28`: `Prompt`, `PromptArgument`, `ListPromptsResult` extends
`PaginatedResult, CacheableResult`).

**Starter code:**

```python
from __future__ import annotations

import base64, hashlib, hmac, json, os
from typing import Any


def encode_cursor(offset: int, digest: bytes) -> str:
    payload = json.dumps({"o": offset, "d": digest.hex()}, separators=(",", ":"))
    body = base64.urlsafe_b64encode(payload.encode()).decode().rstrip("=")
    mac = hmac.new(os.environ["MCP_CURSOR_SECRET"].encode(), body.encode(), hashlib.sha256)
    return f"{body}.{mac.hexdigest()[:16]}"


def list_prompts(registry: list[dict[str, Any]], params: dict[str, Any],
                 digest: bytes, page_size: int = 2) -> dict[str, Any]:
    """Return a ListPromptsResult dict: resultType, prompts, nextCursor?, ttlMs, cacheScope."""
    raise NotImplementedError("your job")
```

**Requirements:**

- `params.cursor` is optional; absent means "start from the beginning".
- Verify the HMAC before trusting the offset; on any tamper or digest mismatch return
  a JSON-RPC error `-32602` ("Invalid cursor") — the pagination spec (rev `2026-07-28`)
  says invalid cursors SHOULD yield `-32602`.
- The result carries `resultType: "complete"`, `ttlMs`, `cacheScope`, and `nextCursor`
  only when more pages exist.

**Acceptance criteria:**

- With 5 prompts and `page_size=2`: three calls (no cursor → cursor → cursor) return
  2+2+1 prompts, the third has no `nextCursor`.
- A cursor with one flipped character is rejected with `-32602`, never decoded.
- A pytest test proves the cursor is opaque: `json.loads(cursor)` fails or does not
  contain a readable offset without the secret.

**Hints:**

- The empty string is a valid cursor per the pagination spec — do not treat it as
  "no cursor".
- Registry digest: hash the ordered list of names; if the registry changes between pages,
  old cursors fail the digest check and the client restarts from page one.

---

## Exercise 2: `prompts/get` with validation and multi-message output (40 min)

Implement `get_prompt` for two infra prompts:

- `incident_review` — required argument `incident_id`; returns **two** messages: a
  `text` message framing the task, then a `resource_link` message pointing at
  `pagerduty://incidents/{incident_id}/timeline`.
- `deploy_summary` — required `service`, optional `env` (default `"prod"`); returns one
  `text` message.

**Requirements (Prompts spec, rev `2026-07-28`):**

- Unknown prompt name → `-32602` with `data: {"prompt": name}`.
- Missing required argument → `-32602` naming the missing argument in `data`.
- Result: `resultType: "complete"`, optional `description`, `messages` with
  `role` ∈ {"user", "assistant"}.
- Argument values are strings (`GetPromptRequestParams.arguments` is a string map) —
  reject non-string values with `-32602`.

**Acceptance criteria:**

- Happy path for both prompts returns spec-shaped JSON (assert with pydantic models).
- Three failure tests: unknown prompt, missing `incident_id`, non-string `service`.
- The `resource_link` block contains `uri`, `name`, and `mimeType`.

**Hint:** validate first, render second; the renderer should never see an argument map
that has not passed validation.

---

## Exercise 3: `completion/complete` backed by a service catalog (35 min)

Implement argument autocompletion for the `deploy_summary` prompt's `service` argument
(Completion spec, rev `2026-07-28`; capability: `completions`).

**Starter code:**

```python
SERVICES: list[str] = ["api", "api-gateway", "auth", "worker", "web", "warehouse"]


def complete(params: dict[str, Any], registry: set[str]) -> dict[str, Any]:
    """Handle completion/complete. Returns CompleteResult: resultType + completion{values,total,hasMore}."""
    raise NotImplementedError("your job")
```

**Requirements:**

- `ref.type` must be `"ref/prompt"` (or `"ref/resource"` — return `-32602` for anything
  else); the referenced prompt must exist, else `-32602`.
- Case-insensitive prefix match on `argument.value`; sort exact-prefix matches first.
- Cap `values` at 100 (schema `@maxItems 100`); set `total` to the full match count and
  `hasMore` when matches were truncated.
- Support `context.arguments` for previously resolved values (echo-aware narrowing is a
  stretch goal: if `env=dev` is resolved, prefer dev-only services).

**Acceptance criteria:**

- `value="ap"` → `["api", "api-gateway"]`, `total=2`, `hasMore=false`.
- `value=""` → all services, `hasMore=false` (6 < 100).
- A 150-entry synthetic catalog with `value=""` returns exactly 100 values,
  `hasMore=true`, `total=150`.
- Unknown prompt in `ref` → `-32602`.

---

## Exercise 4 (Debugging): The broken pagination server (45 min)

The handler below has **four** bugs. Write tests that expose each, then fix them.

```python
def list_prompts_buggy(registry: list[dict], params: dict[str, Any]) -> dict[str, Any]:
    cursor = params.get("cursor")
    offset = 0
    if cursor:
        offset = json.loads(base64.urlsafe_b64decode(cursor + "=="))["o"]  # bug zone
    page = registry[offset : offset + PAGE_SIZE]
    result = {"resultType": "complete", "prompts": page}
    if len(page) == PAGE_SIZE:
        result["nextCursor"] = encode_cursor(offset + PAGE_SIZE)
    return result
```

**Bugs to find (write one failing test per bug first):**

1. **Off-by-one on the final page:** when the registry length is an exact multiple of
   PAGE_SIZE, the last page emits a `nextCursor` that yields an empty page — the client
   then can't tell "end" from "empty page" (spec: missing `nextCursor` = end of results).
2. **Unsigned cursor:** no HMAC — a client can mint `{"o": -5}` or `{"o": 999999999}`
   and read arbitrary offsets (attacker-controlled input).
3. **`if cursor:` treats the empty string as absent:** the spec says an empty string is
   a *valid* cursor and MUST NOT be treated as end-of-results — here it silently
   restarts from 0, hiding data.
4. **Missing cache hints:** `ListPromptsResult` extends `CacheableResult` in rev
   `2026-07-28` — `ttlMs` and `cacheScope` are required on `prompts/list` results.

**Acceptance criteria:** four red tests → four green tests; a one-sentence explanation
per bug citing the spec rule it violates.

**Hint for bug 2:** think about what an offset into a *filtered* (per-authorization)
registry means — the digest should cover the view, not just the names.

---

## Exercise 5 (Design): Prompt or tool? (30 min)

For each capability, decide **prompt**, **tool**, or **both**, and justify in ≤3
sentences each, citing the user-controlled vs model-invoked distinction (Prompts spec,
rev `2026-07-28`, User Interaction Model):

1. `/oncall-handoff` — generates a structured handoff document from the last 24h of
   alerts; the on-call engineer invokes it deliberately at shift end.
2. `get_disk_usage(host)` — current filesystem usage for one host; the model should
   call it while investigating "why is prod slow".
3. `/deploy-summary service env` — post-deployment report the release manager runs
   after every rollout.
4. `restart_service(service)` — a mutating operation the model may request during
   incident triage.
5. `/capacity-review` — a multi-message prompt that frames a weekly capacity review
   conversation, during which the model is expected to call `get_disk_usage` and
   `query_metrics` repeatedly.

**Acceptance criteria:** a table with your verdicts; for #5 explain how a prompt and
tools compose in one conversation (prompt seeds it; tools serve it); for #4 note the
security control you would add regardless of mechanism (human approval).

---

## Exercise 6 (Advanced): `prompts/get` returning `InputRequiredResult` (50 min)

Make `restore_runbook` return an MRTR interim result when the backup point is unknown
(shape per MRTR spec, rev `2026-07-28`; full client-side flow is chapter 02-09's
exercise — here only the server side).

**Requirements:**

- `prompts/get` with `arguments: {"volume": "data"}` and no `inputResponses` → result:

```json
{
  "resultType": "input_required",
  "inputRequests": {
    "backup_point": {
      "method": "elicitation/create",
      "params": {
        "mode": "form",
        "message": "Choose a backup point for volume 'data'",
        "requestedSchema": {
          "type": "object",
          "properties": { "snapshot": { "type": "string", "enum": ["snap-001", "snap-002"] } },
          "required": ["snapshot"]
        }
      }
    }
  },
  "requestState": "<opaque server string>"
}
```

- On retry with `inputResponses.backup_point = {"action": "accept", "content":
  {"snapshot": "snap-001"}}` and the same `requestState`, return the final
  `resultType: "complete"` messages.
- `requestState` must be HMAC-protected and expire (encode a TTL; reject stale state
  with `-32602`).
- Only emit `elicitation/create` if the request's
  `_meta["io.modelcontextprotocol/clientCapabilities"]` declares `elicitation` —
  otherwise return `-32021` `MissingRequiredClientCapability` (base spec, rev
  `2026-07-28`).

**Acceptance criteria:** round-trip test (input_required → retry → complete); tampered
`requestState` rejected; missing-capability path returns `-32021`; a comment mapping
each field to its schema.ts source (`InputRequiredResult`, `InputResponseRequestParams`).

**Hint:** the retry is a *new, independent request* with a different JSON-RPC id — the
server must reconstruct everything it needs from `requestState` alone.
