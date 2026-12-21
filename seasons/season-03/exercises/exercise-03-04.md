# Exercise 03-04 — Prompts, Messages with Roles, and Completions

- **Lesson:** [seasons/season-03/lessons/03-04-prompts-and-completions.md](../lessons/03-04-prompts-and-completions.md)
- **Estimated time:** 3–5 hours
- **Environment:** Python 3.12, `mcp` SDK **2.4.0**, `pytest`, `anyio`. No paid APIs; everything runs in-process.
- **Setup:** continue your season project or create `s03e04`. All tests use `Client(mcp)`.

---

## Exercise 1 (basic) — The prompt suite, listed and rendered

**Statement.** Build a three-prompt server covering the three rendering shapes: single string, multi-message with an assistant steer, and an embedded document.

**Requirements.**

1. `deploy_checklist` (`-> str`): takes `service: str` and an optional `env: str = "staging"`; returns one user message.
2. `incident_review` (`-> list[Message]`): takes `incident_id: str`; returns a `UserMessage` with the incident framing, a second `UserMessage` with the timeline request, and an `AssistantMessage` that opens with the first question.
3. `style_review`: embeds a style guide as an `EmbeddedResource` (URI `style://python`, `text/markdown`) followed by a plain-text user turn referencing it.
4. Every prompt: docstring as description, `title=` on at least one, and `Annotated[str, Field(description=...)]` on at least two arguments.

**Acceptance criteria.**

- A test asserts the `prompts/list` entries: flat `arguments` arrays (no schema anywhere), `required` true/false exactly matching the defaults, descriptions present.
- A test renders each prompt and asserts the message roles and order: `deploy_checklist` → one user message; `incident_review` → user, user, assistant; `style_review` → first message's content is a `resource` block with the right URI and MIME type.
- The rendered `incident_review` messages' texts contain the incident id exactly once each where interpolated.

**Hints.**

- `UserMessage`/`AssistantMessage` come from `mcp.server.mcpserver.prompts.base`; `EmbeddedResource` and `TextResourceContents` from `mcp.types` (lesson §9.1).
- On the client, `result.messages[i].role` and `.content` are your assertions' handles.

---

## Exercise 2 (basic) — Required-argument failure, on the wire

**Statement.** Prove the no-model error path: a missing required prompt argument fails the *request*, not the render.

**Requirements.**

1. Call `get_prompt` (client-side: `client.get_prompt("incident_review", {})` or the SDK's equivalent) without `incident_id`.
2. Assert the failure is a raised `MCPError` with code `-32602` and a message naming the missing argument — not an `is_error` result.
3. Contrast: call a *tool* with a missing required argument and assert you get an `is_error=True` **result** instead. Write the contrast as a two-row table in `FINDINGS.md`.

**Acceptance criteria.**

- Both assertions are mechanical (pytest.raises for the prompt; result inspection for the tool).
- `FINDINGS.md` states the rule in one sentence each: prompts fail as JSON-RPC errors because no model is in the loop; tools fail as readable results because the model is the recovery agent.

**Hints.**

- Lesson §4.3 is the rulebook; the tool contrast reuses your Exercise 03-02 fixtures.
- The error message shape is `Missing required arguments: {'incident_id'}`.

---

## Exercise 3 (intermediate) — The completions dispatch table

**Statement.** Build one `@mcp.completion()` handler serving three completion surfaces, structured as a dispatch table rather than an `elif` chain.

**Requirements.**

1. Surfaces: prompt `deploy_checklist` argument `env` (suggest `staging`, `prod`, `dr`); prompt `incident_review` argument `incident_id` (suggest from a fixture list, best-first); template `github://repos/{owner}/{repo}` parameters `owner` and `repo` (dependent: repo suggestions require a resolved owner).
2. The handler must: filter by `argument.value` itself, return `None` for unknown refs/arguments, and set `has_more=True` + `total=` when the candidate list exceeds what you return.
3. A test proving the capability appears in `client.server_capabilities.completions` **only** on the server with the handler — register a second, handler-less server and assert `None`.

**Starter code.**

```python
# dispatch.py
from mcp.server import MCPServer
from mcp.types import Completion, PromptReference, ResourceTemplateReference

mcp = MCPServer("Ops Console")

ENVS = ["staging", "prod", "dr"]
INCIDENTS = [f"INC-{n}" for n in range(1, 31)]  # 30 candidates > any page
REPOS: dict[str, list[str]] = {"acme": ["api", "worker", "cli"]}


@mcp.completion()
async def complete(ref, argument, context) -> Completion | None:
    """One handler, dispatched by (ref, argument.name)."""
    key = (getattr(ref, "name", None)
           or getattr(ref, "uri", None), argument.name)
    suggesters = {
        ("deploy_checklist", "env"): lambda v: [e for e in ENVS if e.startswith(v)],
        ("incident_review", "incident_id"): lambda v: [i for i in INCIDENTS if i.startswith(v)],
        ("github://repos/{owner}/{repo}", "owner"): lambda v: [
            o for o in REPOS if o.startswith(v)],
        # repo: dependent on owner — needs context.arguments
    }
    ...
```

**Acceptance criteria.**

- Typed-prefix tests: `env` with `"p"` → `["prod"]`; `incident_id` with `"INC-2"` → ten matches, and the returned `Completion` carries `has_more=True` with `total=30` if you cap below ten — or the SDK caps at 100 and you assert the full list.
- `repo` with no resolved `owner` → empty list (via `None`); with `owner="acme"` → the three repos.
- The handler-less server test asserts `server_capabilities.completions is None` and that a direct `complete` call fails with `Method not found`.

**Hints.**

- Lesson §4.6 and §9.2; the 100-value cap and `has_more`/`total` semantics are in `py/docs_servers_completions.md` §"Long lists".
- `context.arguments` is `dict[str, str] | None`; guard for `None` before `.get`.

---

## Exercise 4 (intermediate — debugging) — The completion handler that breaks forms

**Statement.** This handler has four defects that degrade the client's autocomplete UX. Diagnose from the observed behavior.

```python
# broken_complete.py
from mcp.server import MCPServer
from mcp.types import Completion

mcp = MCPServer("Broken Console")

LANGS = ["go", "javascript", "python", "rust", "typescript"]


@mcp.completion()
async def complete(ref, argument, context) -> Completion:
    """Suggest languages for the review_code prompt."""
    return Completion(values=LANGS)  # S1..S4 all live in and around this line
```

**Symptoms:**

- **S1:** The user types `py` into the language field and the suggestion box shows all five languages.
- **S2:** The same handler is asked to complete the `code` argument (a big free-text field on the same prompt) and the box fills with languages again.
- **S3:** A second server (a resource-template server with a `{region}` parameter) registers *this same handler style* for its region field; the client's request fails with `Method not found` even though the handler exists — until you check `server_capabilities`.
- **S4:** The team's 300-language internal catalog returns `Completion(values=all_300)` and the UI shows exactly 100 with no "and 200 more" affordance.

**Requirements.**

1. For each symptom: mechanism, lesson/doc citation, minimal fix.
2. For S3 specifically: explain the capability-by-registration rule and why the *second* server's failure was a registration mistake, not a protocol one.
3. For S4: implement both remedies the docs name (order best-first + let the SDK cap with `total`/`has_more`; or cap yourself with `LIMIT` and set the flags).

**Acceptance criteria.**

- S1's fix adds the `startswith` filter (the SDK does not filter for you).
- S2's fix returns `None` for unknown arguments (never an error, never irrelevant suggestions).
- S3's explanation names the rule verbatim ("the handler is the declaration") and identifies what was missing on the second server.
- S4's test asserts `has_more=True` and `total=300` on the wire result.

**Hints.**

- All four are in lesson §4.6 and §11 (mistakes 3, 4, 5, 6); the S4 numbers come straight from the completions doc.

---

## Exercise 5 (advanced — design) — Five features, three doors

**Statement.** Place each of these product features behind the correct primitive (prompt, tool, or resource) and defend each placement against the strongest counterargument.

1. **"Draft postmortem"** — a user-picked workflow that seeds a conversation with the postmortem template and asks the model to draft from an incident id.
2. **"Get incident"** — fetch a structured incident record the model will reason about mid-conversation.
3. **"On-call runbook"** — a markdown document the IDE attaches to context when the user opens the incident view.
4. **"Acknowledge page"** — an action that marks a page acknowledged; the model invokes it after confirming with the user.
5. **"Team norms"** — a short document the *host application* injects into every conversation involving this server.

**Requirements.**

1. `DESIGN.md`: for each feature — the door, the wire method(s) it generates, the arguments/shape, and the failure channel (JSON-RPC error vs `is_error` result vs none).
2. For each, write the strongest counterargument (e.g. "make *Draft postmortem* a tool so the model can chain it after *Get incident*") and rebut it with the who-decides rule.
3. Implement the two most interesting ones (your choice) end to end, with the completions handler serving any form fields they create.

**Acceptance criteria.**

- All five placements match the lesson's §4.7 table (1 → prompt; 2 → tool; 3 → resource; 4 → tool; 5 → resource).
- Each rebuttal cites who-decides (user/model/application), not convenience.
- The two implementations include at least one multi-message prompt or one structured tool, and a completion surface that demonstrably improves its form.

**Hints.**

- The counterarguments are the point: every one of these *could* be forced through another door; the discipline is the cost of doing so.
- For 5, note the difference between a resource the application attaches and server `instructions` — which one is "team norms" and why?

---

## Exercise 6 (advanced) — Saved playbooks with live menus

**Statement.** Extend the lesson's runtime-registration pattern (§9.3) into a small product feature: users save prompts at runtime, and connected clients of both eras see the menu update.

**Requirements.**

1. A `save_playbook` tool (name, body) that replaces any existing prompt of the same name — handle the `add_prompt`-keeps-existing behavior deliberately.
2. A `delete_playbook` tool with `remove_prompt`, plus both notifications on both mutations.
3. Tests: (a) after save, `prompts/list` (fresh client) shows the new prompt with correct argument metadata; (b) a `listen`-subscribed client receives `PromptsListChanged` after a save; (c) a legacy-mode client receives the legacy notification; (d) rendering the saved playbook produces the saved body as a user message.
4. A guard: saved names must match `^[a-z][a-z0-9_]{2,40}$` — reject with a `ToolError` naming the rule (the model can fix that).

**Acceptance criteria.**

- All four tests pass; (b) and (c) demonstrate the two-pipe rule from lesson 03-03/03-04.
- The guard failure is a model-readable `ToolError`, not a protocol error — justify why (the model chose the name; a smarter model avoids the failure).
- The save/replace semantics are asserted: saving the same name twice leaves exactly one entry with the second body.

**Hints.**

- `Prompt.from_function(fn, name=..., description=...)` registers exactly as the decorator would (lesson §4.4).
- For (b): `async with client.listen(prompts_list_changed=True) as sub:` yields a `PromptsListChanged` event — mutate from a *second* client so the stream isn't also the mutator.
- The regex guard is one `re.match` — the exercise is the error-channel choice, not the regex.
