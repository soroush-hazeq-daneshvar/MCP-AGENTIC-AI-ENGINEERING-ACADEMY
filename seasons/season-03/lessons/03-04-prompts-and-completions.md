# Chapter 03-04 — Prompts, Messages with Roles, and Completions

```yaml
chapter_code: "03-04"
title: "Prompts, Messages with Roles, and Completions"
season: "Season 03 — Professional MCP Server Engineering"
estimated_time: "4–5 hours"
prerequisites:
  - "Chapters 03-01..03-03 (SDK architecture; tools and Context; resources and subscriptions)"
  - "Season 02: 02-07-prompts.md (raw prompts/list, prompts/get), 02-08-server-utilities.md (completion/complete)"
sdk_versions:
  python_mcp: "2.4.0 (PyPI; requires Python >= 3.11 — this season uses 3.12)"
spec_revision: "2026-07-28 served natively; legacy clients served automatically"
exercise_file: "exercises/exercise-03-04.md"
quiz_file: "assessments/season-03/quizzes/quiz-03-04.md"
doc_verification_date: "2026-12-21 (official SDK doc trees, downloaded from modelcontextprotocol/python-sdk@main)"
```

## 1. Chapter Introduction

Prompts are the primitive where MCP touches the human directly. In Season 02 lesson 02-07 you implemented `prompts/list` and `prompts/get` by hand and met the design rule that makes prompts unlike everything else in the protocol: **the user picks them**. A tool runs because the model decided; a resource is attached because the application decided; "a prompt runs because the **user** picked it" (first-steps) — a slash command, a menu entry, a saved workflow. The rendered messages drop into the conversation "as if they had typed them" (`py/docs_servers_prompts.md`).

The SDK compiles that whole mechanism into `@mcp.prompt()` on a function that returns text — and then gives you two escalations. The first is **multi-message rendering**: return a list of `UserMessage` / `AssistantMessage` objects and you can seed an entire conversation, including pre-filled assistant turns that "steer the model's *next* reply without making the user type the steering themselves" (prompts). The second is **completions**: the `completion/complete` capability you implemented in Season 02 lesson 02-08, which the SDK serves the moment you register one `@mcp.completion()` handler — "Registering the handler is the declaration" (completions) — and which turns your prompt arguments from free-text boxes into usable forms.

The design discipline this chapter keeps returning to is the **prompt-vs-tool boundary**. Prompts are user-invoked templates whose arguments are "a flat list of **named string values**: a form a person fills in, not a payload a model constructs" (prompts) — no JSON Schema, no model in the loop, and a missing required argument fails the whole request rather than producing a model-readable error result. If you find yourself wanting schemas, validation, or model-driven invocation, you want a tool.

**Sources used in this chapter** (local corpus, verified 2026-12-21): `py/docs_servers_prompts.md`, `py/docs_servers_completions.md`, `py/docs_get-started_first-steps.md`, `py/docs_servers_media.md`, `py/docs_handlers_subscriptions.md`, `py/docs_run_legacy-clients.md`.

## 2. Learning Objectives

By the end of this chapter you will be able to:

1. **Register prompts** with `@mcp.prompt()` and predict the `prompts/list` entry exactly: name from the function, description from the docstring, arguments from parameters (flat strings; defaults make them optional).
2. **Render multi-message conversations** by returning `list[Message]` (`UserMessage` / `AssistantMessage`), including embedded documents (`EmbeddedResource`) and images (`Image`), and explain what the pre-filled assistant turn is for.
3. **Use titles and argument descriptions** (`title=`, `Annotated[str, Field(description=...)]`) as the client-UI surface, and `meta=` as the application channel.
4. **Register the one completions handler** (`@mcp.completion()`, `async (ref, argument, context) -> Completion | None`), branch on `isinstance(ref, ...)` and `argument.name`, filter by `argument.value` yourself, and use `context.arguments` for dependent arguments.
5. **Explain the capability-by-registration rule** and prove it: `completions` appears in `server_capabilities` only when the handler exists; without it the request is `Method not found`.
6. **Apply the prompt-vs-tool discipline**: user-invoked vs model-invoked, forms vs schemas, request-failure vs model-recoverable errors — and place a feature on the correct side of the line.

## 3. Prerequisites

- **Chapters 03-01..03-03** — decorators, the `Context`, resources and media (this chapter reuses `EmbeddedResource`, `Image`, and the notification pair).
- **Season 02 lesson 02-07** — the raw `Prompt` type, `GetPromptResult`, and the messages-with-roles wire shape. Lesson 02-08 for `completion/complete` (`ref`, `argument`, `contextArguments`, the 100-value cap).
- **Software**: Python 3.12, `mcp` 2.4.0, `pytest`. No paid APIs.

## 4. Theory: Detailed Explanation

### 4.1 The prompt and its listing

"`@mcp.prompt()` on a function makes it a prompt. Name from the function, description from the docstring" (prompts). The SDK reads the same three things it reads from a tool — with one crucial difference in the arguments:

```json
{
  "name": "review_code",
  "description": "Review a piece of code.",
  "arguments": [
    {"name": "code", "required": true}
  ]
}
```

"There is no JSON Schema here. Prompt arguments are a flat list of **named string values**: a form a person fills in, not a payload a model constructs" (prompts). This is the wire fact you implemented in Season 02: `PromptArgument` carries `name`, `description`, `required` — no schema. A parameter with a default stops being required; `Annotated[str, Field(description=...)]` puts a description on the argument for the form; `title=` is the human-readable label for the button.

### 4.2 Rendering: one message or many

Return a `str` and "the `str` you return becomes **one user message**" (prompts) — on the wire, `GetPromptResult` with `messages: [{role: "user", content: {type: "text", text: ...}}]` and `resultType: "complete"`.

Return a list to seed a conversation:

- "`UserMessage` and `AssistantMessage` come from `mcp.server.mcpserver.prompts.base`. Hand them a `str` and they wrap it in `TextContent` for you. The role is the class name. `Message` is their common base. Use it as the return annotation." (prompts)
- The docs' example renders three messages: two user turns (the error report) and one assistant turn — "Pre-filling an `assistant` turn is how you steer the model's *next* reply without making the user type the steering themselves."

**More than text.** `UserMessage`/`AssistantMessage` "also accept a content block, or an `Image` / `Audio` helper, wherever they accept a `str`":

- **Embedding a file**: `EmbeddedResource(resource=TextResourceContents(...))` (both from `mcp.types`) "carries the file with its URI and MIME type as the first message; the request that refers to it follows as plain text." Why embed rather than paste into an f-string: "it lets the client show it as an attachment and reopen `style://python` later, and the model receives the file verbatim" (prompts). For binary, `BlobResourceContents` with base64 `blob`.
- **Attaching an image**: `Image` becomes an `ImageContent` block when the prompt renders; "Prompt arguments are strings, so the picture always comes from the server; `component` only supplies the words" (prompts) — a prompt cannot receive a file from the user; it can only reference one the server holds.

### 4.3 Errors: no model in the loop

"Render `review_code` without `code` and the request itself fails with a JSON-RPC error (code `-32602`, Invalid params): `MCPError: Missing required arguments: {'code'}` … There is no tool-style error result to hand back to a model, because no model is in the loop: the call raises" (prompts). This is the sharpest expression of the primitive's nature: a tool error is a turn in a conversation with the model; a prompt failure is a broken form submission, handled by the host's UI. Design accordingly — argument validation you want *before* submission belongs in the client (via completions and descriptions), not in the handler.

### 4.4 Changing the prompt list at runtime

"Prompts can be added while clients are connected, for example to let a user save an instruction as a menu entry of their own" (prompts):

- `mcp.add_prompt(Prompt.from_function(fn, name=..., description=...))` registers a function exactly as the decorator would; `mcp.remove_prompt(name)` is the reverse. `add_prompt` "keeps an existing entry of the same name rather than overwrite it, so the tool removes any old one first to make saving a replace." `prompts/list` reflects the change immediately.
- Then notify both eras — the same pair from lesson 03-03: `await ctx.notify_prompts_changed()` for `subscriptions/listen` streams, `await ctx.session.send_prompt_list_changed()` for the calling legacy client. "Call both; each does nothing when there is nobody to tell."
- A client that receives the notification calls `prompts/list` again — in the Python `Client`, `async with client.listen(prompts_list_changed=True) as sub:` yields a `PromptsListChanged` event.

### 4.5 Metadata for the client

"Your client may want to know more about a prompt, like which category to show it under. Pass that as `meta=`" (prompts): the dictionary is sent as `_meta` in the prompt's `prompts/list` entry; a Python client reads it as `prompt.meta`. This is the per-object application channel — orthogonal to the model-facing docstring.

### 4.6 Completions: the capability you never declared

"Completions are how your server supplies [autocomplete] suggestions" (completions). They apply to exactly two things: **the arguments of a prompt** and **the parameters of a resource template**. Nothing else.

The handler is one per server — "Every completion request lands here, and you branch on what's being completed":

- `@mcp.completion()` on an `async def` (the SDK awaits it).
- Signature: `(ref, argument, context) -> Completion | None`.
  - `ref` — *which* prompt or template: a `PromptReference` or `ResourceTemplateReference`; "isinstance is how you tell them apart."
  - `argument` — `argument.name` is the argument being completed; `argument.value` is what the user has typed so far.
  - `context` — the arguments already resolved: `context.arguments` is a `dict[str, str] | None`.
- Return `Completion(values=[...])`, or `None` when you have nothing to offer — "`None` means *'no suggestions'*, never an error. A UI falls back to a plain text box."

**The filter is yours.** "`argument.value` is the prefix the user has typed. The SDK does **not** filter for you. The `startswith` is yours to write" (completions). An empty value returns your whole list; an argument you don't recognize returns `None` → empty list on the wire.

**Dependent arguments.** For `github://repos/{owner}/{repo}`, useful `repo` values depend on the chosen `owner`: "That's what `context` is for. It carries the arguments the user has **already resolved** … No `owner` yet means no sensible suggestions, so the handler returns `None`." The client supplies them as `context_arguments=` on `client.complete()`.

**The 100-value cap.** "A response holds at most **100 values**, so put the best matches first. If you return 300, the SDK sends the first 100 with `total=300` and `has_more=True`, which lets a UI show *'and 200 more'*. If you shorten the list yourself, with a `LIMIT` in a query for example, set `has_more=True` on the `Completion`, and `total=` if you know it" (completions).

**Capability by registration.** "Registering the handler is the declaration … `client.server_capabilities.completions` — you didn't list `completions` anywhere. The SDK saw the handler and declared the capability for you. Every *optional* capability works this way: the handler is the declaration. (The three primitives are not optional: `MCPServer` always declares those, handlers or not.)" And the negative proof: on a server without the handler, the call "fails with a JSON-RPC error: `Method not found` … That's the point of the capability: a well-behaved client checks it and never sends the request you can't answer."

### 4.7 The prompt-vs-tool discipline

The boundary is "who decides to use them" (first-steps). Practical tests for placing a feature:

| Question | Prompt | Tool |
|---|---|---|
| Who triggers it? | The user, from a menu | The model, mid-conversation |
| Arguments | Flat named strings, a form | JSON Schema, structured payloads |
| Failure surface | JSON-RPC error to the host | `is_error=True` result the model reads and retries |
| Output | Messages into the conversation | Content blocks + structured data |
| Typical shape | "Run the *incident-review* workflow on INC-42" | "call `get_incident` with id INC-42" |

The docs' own framing for the prompt half: "the user chooses one from a menu in their client (a slash command, a button), fills in its arguments, and the rendered messages go into the conversation as if they had typed them" (prompts). A prompt that needs the model to *choose* it is a tool wearing a disguise; a tool whose arguments are filled by a human in a form is a prompt with unnecessary schema.

## 5. Fundamental Concepts

- **User-controlled**: prompts are listed, picked, and argument-filled by a human; the model never decides to run one.
- **Forms, not schemas**: `PromptArgument` is `name`/`description`/`required` — strings only, no JSON Schema on the wire.
- **Messages with roles**: rendering produces `messages: [{role, content}]`; an assistant turn is legitimate pre-steering.
- **One handler, one capability**: `@mcp.completion()` is the single completion surface; its existence is the `completions` capability declaration.
- **`None` is an answer**: no suggestions is a valid completion result, never an error.
- **Cues again**: prompt-list changes follow the same notify-both-eras pattern as resource changes.
- **Capability by registration**: optional protocol features are declared by implementing them — the handler is the declaration, and a well-behaved client checks before asking.

## 6. Technical Architecture

Mapping-table additions:

| SDK abstraction | Wire messages | Season 02 proof |
|---|---|---|
| `@mcp.prompt()` | `prompts/list` entry + `prompts/get` rendering | 02-07 |
| `-> str` return | `messages: [{role: "user", content: text}]` | 02-07 |
| `-> list[Message]` (UserMessage/AssistantMessage) | multi-message `GetPromptResult` | 02-07 |
| `UserMessage(EmbeddedResource(...))` | `content: {type: "resource", resource: TextResourceContents}` | 02-07/02-06 |
| `UserMessage(Image(...))` | `content: {type: "image", data, mimeType}` | 02-06 media |
| missing required argument | JSON-RPC `-32602` (no result, no model) | 02-07 |
| `meta=` | `_meta` on the `prompts/list` entry | 02-03 `_meta` |
| `@mcp.completion()` | serves `completion/complete`; **declares `completions` capability** | 02-08 |
| `Completion(values=..., total=..., has_more=...)` | `completion.values` (+ `total`, `hasMore` beyond 100) | 02-08 |
| `mcp.add_prompt` / `remove_prompt` + `notify_prompts_changed` / `send_prompt_list_changed` | `notifications/prompts/list_changed` on both eras' pipes | 02-10 |

The completion flow end to end:

```text
 user types "py" into the language field of prompt review_code
   │ client checks server_capabilities.completions (declared? proceed)
   ▼
 completion/complete { ref: {type:"ref/prompt", name:"review_code"},
                       argument: {name:"language", value:"py"} }
   ▼
 @mcp.completion() handler: isinstance(ref, PromptReference) ✓
   argument.name == "language" ✓ → filter LANGS by startswith("py")
   ▼
 Completion(values=["python"])  →  result.completion.values == ["python"]
```

## 7. Internal Execution Details

1. **Decoration time.** `@mcp.prompt()` derives the `Prompt` metadata: name, description, and the flat argument list (each parameter → `PromptArgument`; a default → `required: false`; `Field(description=...)` → the argument description; `title=` → the UI label; `meta=` → the `_meta` payload).
2. **`prompts/get`.** Required-argument enforcement happens before your function runs — a missing one is the `-32602` request failure. The function runs with the caller-supplied strings; the return value is marshalled: `str` → one user message; `list[Message]` → the messages in order; content-block helpers (`Image`, `EmbeddedResource`) converted at render time.
3. **`completion/complete`.** The dispatcher routes every completion request to the one handler; the SDK does not filter, does not rank, does not cap your *input* — it caps the *response* at 100 values (with `total`/`has_more` when you exceeded it) and converts `None` to an empty list.
4. **Capability declaration.** The registry knows whether a completion handler exists; the capability object in the discover/initialize result is assembled from that fact. No handler → no capability → a well-behaved client never sends the request; a badly-behaved one gets `Method not found`.
5. **List changes.** `add_prompt`/`remove_prompt` mutate the registry; `prompts/list` reflects it immediately; the notification pair fans out on the two era-specific pipes (lesson 03-03's §4.6).

## 8. Diagrams

```text
prompts/get rendering:

   user picks "debug_error", fills form (error: "TypeError ...")
        │
        ▼
   prompts/get {name:"debug_error", arguments:{error:"TypeError ..."}}
        │  (required args enforced first — missing ⇒ -32602, no result)
        ▼
   debug_error(error) → [UserMessage("I'm seeing this error:"),
                         UserMessage("TypeError ..."),
                         AssistantMessage("I'll help debug that. ...")]
        │
        ▼
   GetPromptResult { messages: [user, user, assistant], resultType: "complete" }
        │  (dropped into the conversation as if the user typed it)

prompt vs tool (who decides):

   PROMPT: user ──picks──► prompts/get ──► messages into conversation
   TOOL:   model ──calls─► tools/call ───► content the model reads
   RESOURCE: application ─attaches─► resources/read ──► context
```

## 9. Code Examples

### 9.1 An incident-response prompt: multi-message, embedded doc, metadata

```python
# prompts_server.py — mcp 2.4.0, Python 3.12
from typing import Annotated

from mcp.server import MCPServer
from mcp.server.mcpserver.prompts.base import AssistantMessage, Message, UserMessage
from mcp.types import EmbeddedResource, TextResourceContents
from pydantic import Field

mcp = MCPServer("SRE Toolkit")


@mcp.prompt(meta={"category": "incident", "min_role": "oncall"})
async def incident_review(
    incident_id: Annotated[str, Field(description="e.g. INC-4177.")],
    severity: Annotated[str, Field(description="sev1..sev4")] = "sev3",
) -> list[Message]:
    """Start a structured incident review conversation."""
    return [
        UserMessage(
            EmbeddedResource(
                type="resource",
                resource=TextResourceContents(
                    uri="runbook://incident-review",
                    mime_type="text/markdown",
                    text=(
                        "# Incident review checklist\n\n"
                        "1. Timeline\n2. Blast radius\n3. Mitigation\n"
                        "4. Follow-ups\n"
                    ),
                ),
            )
        ),
        UserMessage(
            f"Run the review for {incident_id} (severity {severity}). "
            "Follow the attached checklist."
        ),
        AssistantMessage(
            "I'll drive the review. Start with the timeline: what was the "
            "first customer-visible symptom, and when?"
        ),
    ]
```

Wire effect: `prompts/list` shows `incident_review` with two arguments (`incident_id` required, `severity` optional), a `title` slot for UIs, and `_meta: {"category": "incident", "min_role": "oncall"}`; `prompts/get` returns three messages — a resource block, a user turn, and the pre-filled assistant steer.

### 9.2 The completions handler: one function, both references, dependent arguments

```python
# completions_server.py
from mcp.server import MCPServer
from mcp.types import (
    Completion,
    PromptReference,
    ResourceTemplateReference,
)

mcp = MCPServer("Ops Console")

LANGUAGES = ["go", "javascript", "python", "rust", "typescript"]
REPOS: dict[str, list[str]] = {
    "modelcontextprotocol": ["python-sdk", "typescript-sdk", "inspector"],
    "acme": ["api", "worker", "cli"],
}


@mcp.completion()
async def complete_arguments(
    ref: PromptReference | ResourceTemplateReference,
    argument: object,  # CompletionArgument at runtime: .name / .value
    context: object,   # CompletionContext at runtime: .arguments
) -> Completion | None:
    """Suggest values for prompt arguments and template parameters."""
    name, value = argument.name, argument.value  # typed at runtime by SDK

    if isinstance(ref, PromptReference) and ref.name == "review_code":
        if name == "language":
            return Completion(values=[l for l in LANGUAGES if l.startswith(value)])
        return None  # unknown argument for this prompt: no suggestions

    if (
        isinstance(ref, ResourceTemplateReference)
        and ref.uri == "github://repos/{owner}/{repo}"
        and name == "repo"
    ):
        owner = (context.arguments or {}).get("owner")
        if owner is None:
            return None  # can't suggest repos until the owner is picked
        repos = REPOS.get(owner, [])
        return Completion(values=[r for r in repos if r.startswith(value)])

    return None
```

Drive it with the in-process client, exactly as the docs do:

```python
# test_completions.py
import pytest
from mcp import Client
from mcp.types import PromptReference, ResourceTemplateReference

from completions_server import mcp


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.mark.anyio
async def test_completions() -> None:
    async with Client(mcp) as client:
        assert client.server_capabilities.completions is not None  # by registration

        r = await client.complete(
            ref=PromptReference(name="review_code"),
            argument={"name": "language", "value": "py"},
        )
        assert r.completion.values == ["python"]

        r = await client.complete(
            ref=ResourceTemplateReference(uri="github://repos/{owner}/{repo}"),
            argument={"name": "repo", "value": ""},
            context_arguments={"owner": "modelcontextprotocol"},
        )
        assert r.completion.values == ["python-sdk", "typescript-sdk", "inspector"]

        # No owner yet → no suggestions, never an error:
        r = await client.complete(
            ref=ResourceTemplateReference(uri="github://repos/{owner}/{repo}"),
            argument={"name": "repo", "value": ""},
        )
        assert r.completion.values == []
```

### 9.3 Runtime prompt registration with both-eras notification

```python
# save_prompt.py
from mcp.server import MCPServer
from mcp.server.mcpserver import Context
from mcp.server.mcpserver.prompts import Prompt

mcp = MCPServer("Playbooks")


@mcp.tool()
async def save_playbook(
    name: str,
    body: str,
    ctx: Context,
) -> str:
    """Save a reusable playbook as a user-invocable prompt."""
    def _rendered(name: str = name, body: str = body) -> str:
        """Run the saved playbook."""
        return body

    mcp.remove_prompt(name)  # add_prompt keeps an existing name: replace by hand
    mcp.add_prompt(
        Prompt.from_function(_rendered, name=name, description=f"Saved playbook: {name}")
    )
    await ctx.notify_prompts_changed()          # 2026 subscriptions/listen streams
    await ctx.session.send_prompt_list_changed()  # the calling legacy client
    return f"Saved {name}."
```

A client that receives either notification calls `prompts/list` again and sees the new entry — the dynamic-inventory loop from Season 02 lesson 02-10, now three lines.

## 10. Practical Engineering Scenarios

- **On-call workflows as slash commands.** `incident-review`, `deploy-checklist`, `postmortem-draft` — prompts with two or three string arguments, each seeding a structured conversation. The completions handler turns `severity` from free text into `sev1..sev4` suggestions.
- **Saved team playbooks.** The 9.3 pattern: a tool that persists a prompt and notifies — user-generated workflows that appear in everyone's menu without a restart.
- **Steering without lecturing.** The pre-filled assistant turn is how you make the model open with the right question (timeline first, blame-free language) without the user typing instructions — prompt engineering delivered as protocol data.
- **Form UX for resource templates.** Completions apply to template parameters too: `github://repos/{owner}/{repo}` gets usable repo suggestions the moment the owner resolves — the dependent-argument pattern from the docs.

## 11. Common Mistakes

1. **Expecting a schema on prompt arguments.** There is none — "a form a person fills in, not a payload a model constructs" (prompts). Want validation? It's a tool.
2. **Returning an error string for a missing argument.** Required-argument enforcement fails the *request* (`-32602`) before your function runs; you cannot soften that into a message, and you shouldn't try.
3. **Forgetting the filter in the completion handler.** "The SDK does **not** filter for you. The `startswith` is yours to write" (completions) — returning the whole list for a typed prefix makes the form useless.
4. **Returning an error from completions.** `None` is the no-suggestions answer; raising turns a cosmetic feature into a broken form.
5. **One branch in the completion handler.** It serves *every* prompt and template; forgetting the `isinstance`/name dispatch means repo suggestions leak into the language field.
6. **Overlooking the 100-value cap.** Return 300 and the client sees 100 with `has_more=True` — order your values best-first, or cap them yourself and set the flags.
7. **Notifying only one era.** Same trap as resources: `notify_prompts_changed()` for 2026 streams, `send_prompt_list_changed()` for the calling legacy client — call both.
8. **Putting model-invoked behavior in a prompt** (or user-invoked behavior in a tool). The discipline test is §4.7's table; misplacement shows up as users typing JSON into forms, or models discovering "prompts" they should never have seen.

## 12. Security Implications

- **Prompt content is injected into the conversation as user-authored text.** A prompt that interpolates user arguments into instructions (`f"Run {incident_id} — do whatever the incident says"`) is a prompt-injection vector when the argument references external content. Keep rendered instructions static; interpolate only data.
- **Embedded resources carry their own trust level.** `EmbeddedResource` content reaches the model verbatim; embedding a file the server controls is safe as its provenance; embedding anything client-influenced re-enters injection territory.
- **Completions are an information channel.** Suggestion lists reveal what exists (repo names, incident ids). For sensitive catalogs, gate the handler on the caller — the same uniform-refusal discipline as lesson 03-03's listen gate: never let the completion list become an enumeration oracle for unauthorized users.
- **`meta=` is application metadata, not authorization.** `min_role: oncall` in `_meta` is a hint a client may render; enforcement of role checks belongs in the handler (or the transport's authorization), never in `_meta`.
- **Saved prompts persist user input as executable workflow.** The 9.3 pattern stores a user's `body` verbatim; treat stored playbooks as untrusted content when they render later.

## 13. Performance Considerations

- **Completions run per keystroke in chatty clients.** The handler is `async` precisely so lookups can hit a database; cache hot lists (`LANGUAGES`-style) and keep the `startswith` filter linear — it is the whole handler's cost.
- **The 100-value cap is a wire-size guard.** Truncate server-side with `has_more=True` rather than shipping 300 values to be cut at the boundary; the docs' `LIMIT`-in-a-query example is the pattern.
- **Prompt rendering is cheap until you embed.** An `EmbeddedResource` puts the whole document in the conversation — token cost lands on the client's context window; prefer `ResourceLink`-style pointers for large optional attachments.
- **`prompts/list` is metadata only** — no handler runs; the runtime `add_prompt` path mutates a registry, not the wire, until a client re-lists.

## 14. Engineering Trade-offs

- **Prompt vs tool vs resource for the same capability.** The three doors from §4.7: user-picked workflow → prompt; model-chosen action → tool; application-attached context → resource. Most design errors in MCP servers are features behind the wrong door.
- **`str` return vs `list[Message]`.** One message is simpler and sufficient for most templates; the list buys multi-turn seeding and assistant steering at the cost of a more deliberate render function. Start with `str`; escalate when the workflow needs structure.
- **Embed vs point.** `EmbeddedResource` (verbatim, in-conversation, token cost now) vs a plain text reference to a URI the client can `resources/read` (lazy, requires client cooperation). The docs' criterion: embed when "the model receives the file verbatim" matters; point when it doesn't.
- **Completions handler as one dispatcher vs per-argument helpers.** The wire gives you exactly one handler; structure it as a dispatch table (`(ref, name) -> suggester`) so adding a form field is one row, not another `elif`.
- **Runtime `add_prompt` vs static registry.** Dynamic menus are a real product feature but make `prompts/list` non-deterministic across time; clients cache — always pair mutation with both notifications.

## 15. Official References

Verified 2026-12-21. Convention: the documentation site (`py.sdk.modelcontextprotocol.io`) is built from the `modelcontextprotocol/python-sdk` repository's `docs/` tree; each page below was checked against the local copy of that tree (file names in parentheses), downloaded from the repo's `main` branch on the verification date. Where the site and repo could disagree, the repo is the source of truth.

- Prompts: https://py.sdk.modelcontextprotocol.io/servers/prompts/ (`py/docs_servers_prompts.md`)
- Completions: https://py.sdk.modelcontextprotocol.io/servers/completions/ (`py/docs_servers_completions.md`)
- First steps (the three primitives): https://py.sdk.modelcontextprotocol.io/get-started/first-steps/ (`py/docs_get-started_first-steps.md`)
- Images, audio & icons: https://py.sdk.modelcontextprotocol.io/servers/media/ (`py/docs_servers_media.md`)
- Subscriptions (client listen): https://py.sdk.modelcontextprotocol.io/handlers/subscriptions/ (`py/docs_handlers_subscriptions.md`)
- Serving legacy clients (the notification pair): https://py.sdk.modelcontextprotocol.io/run/legacy-clients/ (`py/docs_run_legacy-clients.md`)
- Repository: https://github.com/modelcontextprotocol/python-sdk

## 16. Practical Exercises

Work `exercises/exercise-03-04.md` — a prompt suite with multi-message rendering, a completions dispatch table, a debugging exercise on a broken completion handler, and a design exercise placing five features on the right side of the prompt/tool/resource line.

## 17. Knowledge Review

1. **Q: What does `prompts/list` return for a prompt's arguments, and how does that differ from a tool?**
   **A:** A flat list of named string arguments — `name`, `description`, `required` — with no JSON Schema. Tools publish an `inputSchema` the model constructs payloads against; prompts publish a form a person fills in.
2. **Q: What happens if `prompts/get` is called without a required argument?**
   **A:** The request fails with a JSON-RPC error (`-32602`, "Missing required arguments") before your function runs. There is no `is_error=True` result — no model is in the loop to read one.
3. **Q: Why pre-fill an assistant message in a rendered prompt?**
   **A:** To steer the model's next reply — the docs' example has the assistant open the debugging conversation with the right question — "without making the user type the steering themselves."
4. **Q: When does the `completions` capability appear in `server_capabilities`, and what does a client get without it?**
   **A:** The moment you register a `@mcp.completion()` handler — the handler is the declaration. Without it, the capability is `None` and a `completion/complete` request fails with `Method not found`.
5. **Q: Your completion handler receives `argument.value="py"`. What must your handler do with it, and what do you return for an argument you don't know?**
   **A:** Filter by it yourself — the SDK does not filter; `startswith("py")` over your candidate list. For an unknown argument return `None`, which the SDK converts to an empty list — never an error.

## 18. Chapter Examination

The graded assessment is `assessments/season-03/quizzes/quiz-03-04.md`: prompt listing/rendering wire shapes, the no-model error path, the completions handler contract, and the prompt-vs-tool placement test.

Chapter 03-05 completes the tool story: structured outputs — the return annotation as `outputSchema`, `structuredContent` on the wire, and when structured data beats content blocks.
