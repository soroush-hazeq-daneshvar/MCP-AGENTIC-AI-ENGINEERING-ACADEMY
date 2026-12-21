# Answer Key — Quiz 03-04

**Chapter:** 03-04 Prompts and Completions · **Total:** 100 points · **Pass:** ≥ 80
**Lesson:** `seasons/season-03/lessons/03-04-prompts-and-completions.md`

---

## Section A — Multiple Choice (5 points each)

### Q1 — Correct: B

**Why:** A `prompts/list` entry carries `name`, `description`, and an `arguments` array of `{name, required, description?}` entries. There is **no JSON Schema** here: prompt arguments are a flat list of named string values — a form a person fills in, not a payload a model constructs. **Trap:** A imports the tools model into prompts; C — optional arguments appear too, with `required: false`; D — the arguments are exactly what `prompts/list` advertises. **Lesson:** `seasons/season-03/lessons/03-04-prompts-and-completions.md` §Prompts and `@mcp.prompt`; SDK docs (mcp 2.4.0) `docs_servers_prompts.md` §Your first prompt.

### Q2 — Correct: A

**Why:** The `str` you return becomes **one user message**: `{"role": "user", "content": {"type": "text", "text": ...}}`, with the result carrying `resultType: "complete"`. That is the entire life of a prompt: listed by name, rendered on demand, dropped into the chat. **Trap:** B — the user is the speaker at render time; the assistant role requires returning a message list with `AssistantMessage`. C invents per-argument messages; D — returning a `str` is the documented common case. **Lesson:** §Prompts and `@mcp.prompt`; SDK docs `docs_servers_prompts.md` §Rendering it.

### Q3 — Correct: C

**Why:** `required` is enforced **before** your function runs: rendering without the argument fails the request itself with a JSON-RPC error (`-32602`, Invalid params — `Missing required arguments: {'code'}`). There is no tool-style error result to hand back to a model, because no model is in the loop — the *user* is filling in a form, so the call raises and the client surfaces the error. **Trap:** B applies the tools error model (`is_error`) to prompts — prompts have no such path; A and D invent silent fallbacks. **Lesson:** §Prompts and `@mcp.prompt`; SDK docs `docs_servers_prompts.md` §Rendering it (check box).

### Q4 — Correct: D

**Why:** `argument.value` is the prefix the user has typed so far, and the SDK does **not** filter for you — the `startswith` is yours to write. Send an empty `value` and a handler that tests `lang.startswith("")` returns the whole list. **Trap:** A/B/C all assume someone upstream narrows the candidates; the docs make the handler's job explicit. **Lesson:** §Completions; SDK docs `docs_servers_completions.md` §The completion handler (tip box).

### Q5 — Correct: B

**Why:** Without a registered handler the request fails with a JSON-RPC error — `Method not found` — and `client.server_capabilities.completions` is `None`. That is the point of the capability: a well-behaved client checks it and never sends the request you can't answer. Registering the handler *is* the declaration: every optional capability works this way. **Trap:** A — `None` becomes an empty list *inside a handler*, but no handler means no method at all; C/D invent SDK behavior that doesn't exist. **Lesson:** §The Capability-Gating Rule; SDK docs `docs_servers_completions.md` §A capability you never declared.

### Q6 — Correct: D

**Why:** The three primitives are split by *who decides to use them*: tools are **model**-controlled, resources are **application**-controlled, prompts are **user**-controlled. A slash command the user picks from a menu, fills in, and has injected into the conversation as typed messages is a prompt by definition — closer to a saved query the user runs by name than to anything HTTP-like. **Trap:** A hands the choice to the model; B hands it to the application; C is for autocompleting argument values while the user is still filling the form. **Lesson:** §Prompt-vs-Tool Design; SDK docs `docs_get-started_first-steps.md` §The three primitives.

---

## Section B — Short Answer (15 points each)

### Q7 — Reference answer

Life of a prompt: the **user** triggers it (a slash command, a menu entry in their client); `prompts/list` shows the name, description, and a flat `arguments` array; `prompts/get` (with the arguments filled in) runs your function and returns rendered `messages` with `resultType: "complete"`; the host drops those messages into the conversation **as if the user had typed them**. Arguments are a flat list of named strings because the form is filled in by a **person** — there is no model constructing a JSON payload at this step, so there is nothing for a schema to constrain; contrast tools, where the model assembles arguments and needs the contract. A parameter with a default stops being required: the entry shows `required: false` (e.g., `{"name": "language", "required": false}`).

**Grading guide:** 3 pts user-controlled trigger + lifecycle (list → get → into conversation), 3 pts what `prompts/list` shows, 2 pts `resultType: "complete"`, 5 pts the design reason for flat string arguments (person fills a form vs model constructs a payload), 2 pts the default → `required: false` effect. **Common traps:** "the model chooses the prompt" (the user does — that's the whole split); "prompt arguments are validated against a schema" (they aren't); "the rendered messages go to the model as a tool result" (they enter the conversation as user/assistant turns). **Lesson:** §Prompts and `@mcp.prompt`; SDK docs `docs_servers_prompts.md` §Your first prompt, §Rendering it.

### Q8 — Reference answer

Return a **list of messages** instead of a `str`: `UserMessage` and `AssistantMessage` (from `mcp.server.mcpserver.prompts.base`), with `Message` as their common base — use it as the return annotation. Each class name *is* the role; hand them a `str` and they wrap it in `TextContent` for you. Pre-filling an `assistant` turn steers the model's *next* reply without making the user type the steering themselves — e.g., "I'll help debug that. What have you tried so far?" sets the assistant's posture for the conversation the prompt seeds. Attachments: an `EmbeddedResource(resource=TextResourceContents(...))` (both from `mcp.types`) as the first message carries a document with its URI and MIME type — the client can show it as an attachment and reopen the resource later, and the model receives the file verbatim (use `BlobResourceContents` with a base64 `blob` for binary). An `Image` helper (from the media docs) converts to an `ImageContent` block at render time. The binary must come from the **server** because prompt arguments are strings — the `component` argument supplies only words.

**Grading guide:** 3 pts the classes + base + role-from-class-name, 3 pts why pre-fill an assistant turn (steering), 4 pts `EmbeddedResource` embedding (verbatim, reopenable, blob variant), 3 pts `Image` → `ImageContent`, 2 pts why the server supplies the binary (arguments are strings). **Common traps:** `UserMessage`/`AssistantMessage` imported from the wrong module (they live in `mcp.server.mcpserver.prompts.base`); "embed by pasting the file into the f-string" (embedding is what keeps it reopenable and verbatim); "the user can attach an image as an argument" (arguments are strings only). **Lesson:** §Arguments, Messages, and Roles; SDK docs `docs_servers_prompts.md` §More than one message, §More than text.

### Q9 — Reference answer

There is **one** completion handler per server, registered with `@mcp.completion()`; it must be `async def`, and every completion request lands in it: `async def (ref, argument, context) -> Completion | None`. `ref` is *which* prompt or resource template — a `PromptReference` or a `ResourceTemplateReference`, told apart with `isinstance` — and you branch again on `argument.name`; `argument.value` is the typed-so-far prefix (you write the `startswith` filter yourself). `context.arguments` is a `dict[str, str] | None` of the values the user has **already resolved** (e.g., `owner` before completing `repo`); the client supplies them as `context_arguments=`. Returning `None` means "no suggestions" — the SDK turns it into an empty list, never an error, and a UI falls back to a plain text box. A response holds at most **100 values** — put the best matches first; if you return 300 the SDK sends the first 100 with `total=300` and `has_more=True`, and if you shorten the list yourself you set `has_more=True` (and `total=` if you know it). Capability gating: registering the handler **is** the declaration — `client.server_capabilities.completions` appears the moment you do; a server without one answers the request with `Method not found` and advertises no such capability. (The three primitives, by contrast, are always declared by `MCPServer`.)

**Grading guide:** 3 pts one handler + signature (async, `Completion | None`), 3 pts `isinstance` branching + `argument.name`/`value`, 2 pts `context.arguments` + client's `context_arguments=`, 2 pts `None` → empty list, never an error, 3 pts the 100-value cap with `total`/`has_more`, 2 pts capability gating (register = declare; `Method not found` otherwise). **Common traps:** "one handler per prompt"; "returning `None` errors" (it's the polite empty answer); "the SDK filters by prefix"; "completions work for tool arguments too" (prompts and resource templates only). **Lesson:** §Completions, §The Capability-Gating Rule; SDK docs `docs_servers_completions.md` (whole page).

---

## Section C — Code Comprehension (25 points)

### Q10 — Reference answer

**(a)** The `prompts/list` entry:

```json
{
  "name": "deploy_review",
  "description": "Review a deploy for an app.",
  "arguments": [
    {"name": "app", "required": true},
    {"name": "env", "required": false}
  ]
}
```

`app` has no default, so it is required; `env` has a default (`"staging"`), so it is not. There is no JSON Schema — arguments are a flat list of named strings. `prompts/get` with `{"app": "checkout"}` returns one message with `role: "user"` and text `"Review the latest deploy of checkout in staging"` (the default filled in), and the result carries `resultType: "complete"`.

**(b)** `result.completion.values` is `[]` — an empty list. The handler's branches don't match `env`: the `isinstance` check passes (it *is* a `PromptReference`), but `argument.name == "app"` is false, so the handler falls through to `return None`. `None` means "no suggestions," and the SDK turns it into an empty list — it is **never an error**; a UI simply falls back to a plain text box. No exception is raised anywhere, and no completion request fails.

**(c)** `result.completion.values` is `["checkout", "charge"]` — the two `APPS` entries starting with `"ch"` (`"search"` and `"ledger"` don't). The filtering is done by the **handler** — the list comprehension `[a for a in APPS if a.startswith(argument.value)]` — because the SDK does not filter for you; `argument.value` is just the prefix you're handed. The `isinstance` check exists because there is exactly **one** completion handler per server, and both kinds of `ref` arrive at it: a `PromptReference` (a prompt's argument, as here) or a `ResourceTemplateReference` (a resource template's parameter). The check is how the handler tells them apart and declines the ones it doesn't serve.

**Grading guide:** (a) 8 pts — correct entry with both arguments and `required` flags (4), no-schema observation (1), rendered message with role/text/default (2), `resultType: "complete"` (1). (b) 8 pts — `[]` (3), the fall-through-to-`None` trace (3), the "empty list, never an error" rule (2). (c) 9 pts — `["checkout", "charge"]` (3), the handler (not the SDK) does the filtering (3), one-handler-per-server + both ref kinds (3). **Common traps:** giving `env` a completion (`["staging"]` would require handler code that isn't there); calling the `None` path an error or a protocol failure; claiming the SDK pre-filters the values; forgetting `resultType` or inventing `"messages"` for the completion result. **Lesson:** `seasons/season-03/lessons/03-04-prompts-and-completions.md` §Prompts and `@mcp.prompt`, §Completions; SDK docs `docs_servers_prompts.md` §Your first prompt, §Rendering it; `docs_servers_completions.md` §The completion handler, §Try it.

---
*End of answer key.*
