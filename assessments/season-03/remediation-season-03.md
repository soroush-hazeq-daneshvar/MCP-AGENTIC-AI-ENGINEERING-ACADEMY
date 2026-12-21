# Season 03 Remediation Bank

**Scope:** This bank covers chapters 03-01 through 03-06 (Python SDK v2 architecture, tool engineering, resources/templates/subscriptions, prompts/completions, structured outputs, TypeScript SDK v2). Remediation sections for later chapters (03-07 onward) are maintained alongside those chapters' assessments.

**Purpose:** If you scored below 80 on a chapter quiz, this file helps you identify what went wrong, re-study the specific lesson section, complete a targeted re-practice exercise, and retake the quiz after at least 24 hours. This is not a punishment — it is the standard engineering loop: identify the gap, close it, verify it is closed.

**How to use this file:**

1. Find the chapter you failed below.
2. Read the misconception patterns. Each has a one-line diagnostic question — try to answer it from memory.
3. If you cannot answer a diagnostic question confidently, you have found your gap.
4. Re-read the exact lesson section listed for that gap.
5. Complete the re-practice exercise. Do not skip it — reading alone does not close conceptual gaps.
6. Wait **at least 24 hours** from completing the exercise, then retake the quiz (see the Retest Rule at the end).
7. If you fail again, repeat the cycle for the same gap at greater depth, and consider writing a short explanation of the concept in your own words before retaking.

**A note on versions:** every gap pattern below is pinned to the Season 03 SDK versions — Python `mcp` **2.4.0** and TypeScript `@modelcontextprotocol/server` **2.6.0**, both implementing the `2026-07-28` protocol revision with legacy `2025`-era interop. Before re-reading, remind yourself which SDK and which protocol era a statement is about. Most Season 03 failures come from importing v1 habits into v2 answers.

---

## Chapter 03-01 — Python SDK v2 Architecture

**If you scored below 80 on quiz 03-01, you likely have one of these gaps:**

**Gap 1.1 — "The SDK sends the schema on every tool call."**
- *Diagnostic:* When a client calls a tool, which wire message carries the tool's `inputSchema`?
- If you said anything involving `tools/call`, you have this gap. The schema is generated once from your type hints and published in the `tools/list` entry at discovery; `tools/call` carries only the tool `name` and the `arguments`. The decorator is registration, not per-call packaging.
- **Re-read:** `seasons/season-03/lessons/03-01-python-sdk-v2-architecture.md` §The Mapping: What the SDK Writes for You.
- **Re-practice:** Run a server with one tool and dump the raw `tools/list` response (with the in-memory `Client(mcp)` or the Inspector). Point at the exact field where the schema lives. Then dump a `tools/call` exchange and confirm the schema appears nowhere in it.

**Gap 1.2 — "Transport options go to the constructor."**
- *Diagnostic:* A teammate writes `MCPServer("Inventory", port=9000)`. What happens, and where does `port` belong?
- If you did not say "`TypeError` — the constructor describes what the server *is*; `host`, `port`, `stateless_http`, `json_response`, and the endpoint paths are arguments to `run()`," you have this gap.
- **Re-read:** §Transports and `run()`.
- **Re-practice:** Write one server and serve it twice from the same file's `__main__` block logic: once with `mcp.run(transport="streamable-http", port=9000)` and once with defaults. List which options `stdio` accepts and which `streamable-http` accepts, using the typed overloads in your editor.

**Gap 1.3 — "FastMCP muscle memory: `from mcp import MCPServer`."**
- *Diagnostic:* Write the import line for the v2 high-level server class, and the v1 line it replaced.
- If you wrote `from mcp import MCPServer`, `from mcp.server.fastmcp import FastMCP`, or anything under `mcp.server.fastmcp.*`, you have this gap. The v2 rule: `from mcp.server import MCPServer` (and `from mcp import Client` for the client half); the v1 fastmcp module is gone, not deprecated.
- **Re-read:** §The Import Rule; §Install and Toolchain.
- **Re-practice:** Port a five-line v1 server to v2: fix the import, rename the class, and note the two other renames you'd hit in bigger files (`ctx.fastmcp` → `ctx.mcp_server`, `FastMCPError` → `MCPServerError`). Then install the CLI correctly with `uv add "mcp[cli]"` and run `mcp version` to confirm 2.4.0.

**Gap 1.4 — "I still have to declare capabilities and handle protocol eras."**
- *Diagnostic:* What do you configure so one server process serves both a `2025-11-25` host and a `2026-07-28` client?
- If you named any flag, second deployment, or era-specific code, you have this gap. The answer is *nothing*: the same server answers both eras, and `MCPServer` declares the three primitive capabilities for you whether or not you registered handlers for all three.
- **Re-read:** §Capability Declaration; §Serving Both Protocol Eras.
- **Re-practice:** Connect `Client(mcp)` to a one-tool server and print `client.server_capabilities`. Write down which parts of that dictionary you never wrote a line of code for, and where each part surfaces on the wire (`initialize` result for a legacy client, `server/discover` for a modern one).

**Gap 1.5 — "`mcp run` executes my `__main__` block."**
- *Diagnostic:* What do `mcp dev`, `mcp run`, and `mcp install` each do — and what happens to your `if __name__ == "__main__":` block under `mcp run`?
- If you said the block runs under `mcp run`, you have this gap. `mcp run` imports the file, finds the module-level server object (`mcp`, `server`, or `app`; `file.py:name` otherwise), and calls `run()` itself — your block never executes. `mcp dev` runs the server under the Inspector (needs `npx`); `mcp install` registers with Claude Desktop only.
- **Re-read:** §The `mcp` CLI.
- **Re-practice:** Take one server file and run it all three ways (`python server.py`, `uv run mcp dev server.py`, `uv run mcp run server.py --transport streamable-http`). For each, write one sentence on what executed and what was merely imported. Add a `print("imported")` at module top level (outside the guard) and explain why you see it in all three.

---

## Chapter 03-02 — Tool Engineering with Pydantic

**If you scored below 80 on quiz 03-02, you likely have one of these gaps:**

**Gap 2.1 — "`readOnlyHint: true` means the tool is safe."**
- *Diagnostic:* Can a client skip user confirmation for a tool annotated `read_only_hint=True`? Why not?
- If you said yes, you have this gap. Annotations are behavioural **hints** for the client (UI labels, pre-confirmation emphasis); they are not security, the SDK does not enforce them, and you must never rely on a client honouring them.
- **Re-read:** `seasons/season-03/lessons/03-02-tool-engineering-pydantic.md` §Annotations Are Hints, Not Security.
- **Re-practice:** Write the four tool annotations with their meanings (`read_only_hint`, `destructive_hint`, `idempotent_hint`, `open_world_hint`). For each, write one sentence on what a host could *legitimately* use it for, and one sentence on what it must never be used to conclude.

**Gap 2.2 — "I'll just `return` the error message."**
- *Diagnostic:* A lookup misses inside a tool. Compare `return f"No book titled '{title}'"` with `raise ToolError(f"No book titled '{title}'")` — what does the model conclude in each case?
- If you don't immediately see that the returned string has `is_error=False` and therefore looks like a *successful answer* to the model and every client UI, you have this gap. The flag is the signal; `raise`.
- **Re-read:** §Tool Errors vs Protocol Errors.
- **Re-practice:** Write the same failing tool both ways and call each with the in-memory `Client(mcp)`. Print `result.is_error` and `result.content` for both. Then write the two-line fix and confirm the client sees `is_error=True` with your message in `content`.

**Gap 2.3 — "`ToolError` and `MCPError` are interchangeable."**
- *Diagnostic:* What does the caller receive for `raise ToolError("x")` vs `raise MCPError(code, "x")`? Which one produces a JSON-RPC error and no result at all?
- If you could not keep them straight, you have this gap. `ToolError` → a *result* with `is_error=True`, your message in `content`, the model can retry. `MCPError` → the *request fails* with a JSON-RPC error; there is no result, and the model sees nothing (the host handles it). Deciding question: could a smarter model have avoided this? Yes → `ToolError`. No → `MCPError`.
- **Re-read:** §Tool Errors vs Protocol Errors.
- **Re-practice:** Classify these five as `ToolError`, `MCPError`, or neither: a misspelled title; an upstream API timeout; the client lacking a capability your tool depends on; a `KeyError` you didn't plan for; a `limit` that violates `Field(le=50)`. For the last one, state who rejects it and when (the SDK, before your function runs — it's neither exception).

**Gap 2.4 — "`ctx` shows up in the schema, and my helpers can fetch it."**
- *Diagnostic:* A tool is `def search(query: str, ctx: Context) -> str`. What does `tools/list` report, and what does a helper function called by `search` receive?
- If you put `ctx` in the schema or assumed a helper can obtain "the current context," you have this gap. The `Context` parameter is found by its **annotation** (name and position don't matter), is invisible to the model, and a fresh one is built per request. Injection happens only for the registered function — there is no ambient context; pass `ctx` down as an ordinary argument.
- **Re-read:** §The Context Object.
- **Re-practice:** Write a tool whose only parameter is a `Context` and confirm its input schema has **no properties**. Then refactor a tool so its logging helper takes `ctx` as an explicit argument, and note what `get_context()` would have done in v1 (it's gone — that's why you pass it).

**Gap 2.5 — "I should validate my own type hints."**
- *Diagnostic:* A client sends `limit="ten"` to a tool declared `limit: int`. Where does that get rejected?
- If you wrote a `try/except` or an `isinstance` check inside the tool, you have this gap. The SDK validates arguments against the generated input schema **before your function runs** and returns a readable tool error the model can retry with. Type hints are the contract, not documentation.
- **Re-read:** §From Type Hints to inputSchema.
- **Re-practice:** Declare a tool with `Annotated[int, Field(ge=1, le=50)]` and call it with `999` and with `"ten"`. Capture both error texts. Delete any argument-validation code you find in your own project's tools and note which ones were redundant.

---

## Chapter 03-03 — Resources, Templates, and Subscriptions

**If you scored below 80 on quiz 03-03, you likely have one of these gaps:**

**Gap 3.1 — "The resource function runs during `resources/list`."**
- *Diagnostic:* A server registers 500 resources. A client lists them. How many registered functions execute?
- If you said 500 (or any number above zero), you have this gap. Listing is metadata-only: the function runs during `resources/read`, and only for the URI that was asked for.
- **Re-read:** `seasons/season-03/lessons/03-03-resources-templates-subscriptions.md` §Resources and `@mcp.resource`.
- **Re-practice:** Add a `print` (or `logger.info`) inside a resource function, call `resources/list` from a client, and confirm the log stays silent. Then read one URI and confirm it fires exactly once.

**Gap 3.2 — "A placeholder/parameter mismatch fails at the first request."**
- *Diagnostic:* `@mcp.resource("users://{user_id}/profile")` with parameter named `user` — when does this break?
- If you said "on the first read" or "never, it just won't match," you have this gap. The decorator raises `ValueError` at **import time**: a mismatch can only be a bug, so the SDK refuses to start the server with one.
- **Re-read:** §URI Templates.
- **Re-practice:** Introduce the mismatch on purpose and run `python -c "import server"` to see the exact error. Fix it, then write one sentence on why import-time failure is the safe design (you cannot ship it to production).

**Gap 3.3 — "The SDK guesses the MIME type from my return value."**
- *Diagnostic:* A resource returns `bytes` of a PNG and declares no `mime_type`. What does the listing advertise, and what does the client receive?
- If you said `image/png` (or anything the SDK "figured out"), you have this gap. The listing says `text/plain` — the default — because the SDK never inspects what you return. The client receives a `BlobResourceContents` with the bytes base64-encoded in `blob`.
- **Re-read:** §MIME Types and Binary Content.
- **Re-practice:** Write three resources returning `str`, `dict`, and `bytes`, each without `mime_type`. Dump the listing and read each one; write down what arrived and what was advertised. Then fix all three with explicit `mime_type=` values.

**Gap 3.4 — "`resources/subscribe` is how subscriptions work."**
- *Diagnostic:* On a `2026-07-28` connection, how does a client hear that one resource URI changed — and what does the server call to publish?
- If you said `resources/subscribe` or "the server notifies all connected clients," you have this gap. The 2026-era mechanism is one `subscriptions/listen` stream per client with a filter; the server publishes with `await ctx.notify_resource_updated(uri)`, which reaches every subscribed stream — nobody subscribed, no work. Pre-2026 clients are served by `ctx.session.send_resource_updated(uri)`.
- **Re-read:** §Subscriptions: Publishing and Listening.
- **Re-practice:** Build a one-resource server with a tool that publishes `notify_resource_updated`. Open `async with client.listen(...)` naming the URI, trigger the tool, and confirm the event arrives. Then read the event's fields and write one sentence on why it carries no content (events are cues to refetch).

**Gap 3.5 — "Templates are listed in `resources/list` (or read directly)."**
- *Diagnostic:* Where does a client find `users://{user_id}/profile`, and what are the two steps to get one profile?
- If you said `resources/list`, or that the template itself is read, you have this gap. Templates live in `resources/templates/list` as a `uriTemplate` pattern; the client expands the placeholder into a concrete URI and `resources/read`s *that*.
- **Re-read:** §URI Templates.
- **Re-practice:** Register one concrete resource and one template. Dump both list responses and label which house each lives in. Read `users://42/profile` and point at the `uri` field in the result — concrete, never the template.

---

## Chapter 03-04 — Prompts and Completions

**If you scored below 80 on quiz 03-04, you likely have one of these gaps:**

**Gap 4.1 — "Prompt arguments have a JSON Schema like tools."**
- *Diagnostic:* What does the `arguments` field of a `prompts/list` entry contain?
- If you described a schema with `properties`/`required` objects, you have this gap. Prompt arguments are a flat list of named **string** values (`name`, `required`, optional `description`) — a form a person fills in, not a payload a model constructs.
- **Re-read:** `seasons/season-03/lessons/03-04-prompts-and-completions.md` §Prompts and `@mcp.prompt`.
- **Re-practice:** Register a prompt with two arguments (one with a default) and dump `prompts/list`. Compare it side by side with a tool's `tools/list` entry and write two sentences on why the shapes differ (who fills each in).

**Gap 4.2 — "A missing prompt argument returns an `is_error` result."**
- *Diagnostic:* A client calls `prompts/get` without a required argument. What comes back?
- If you described an `is_error=True` result the model could read, you have this gap. The request itself fails with a JSON-RPC error (`-32602`, Invalid params) **before** the function runs — there is no model in the loop to hand an error result to; the call raises on the client side.
- **Re-read:** §Prompts and `@mcp.prompt`.
- **Re-practice:** Render a prompt with and without its required argument. Capture both wire outcomes (a `messages` result vs a raised `MCPError` with `-32602`), then write one sentence on why prompts have no tool-style error channel.

**Gap 4.3 — "The SDK filters my completion values."**
- *Diagnostic:* The user has typed `"py"`. Where does the narrowing to `["python"]` happen?
- If you assumed the SDK or client filters, you have this gap. `argument.value` is the typed-so-far prefix handed to your handler; the `startswith` is yours to write. Returning `None` means "no suggestions" — the SDK turns it into an empty list, never an error.
- **Re-read:** §Completions.
- **Re-practice:** Write a handler that forgets the `startswith` and confirm an empty prefix returns everything while `"py"` also returns everything (the bug). Fix it, then test the `None` path with an argument you don't complete and confirm the client sees `[]`, not an error.

**Gap 4.4 — "One completion handler per prompt (and it's sync)."**
- *Diagnostic:* How many `@mcp.completion()` handlers does a server have, what is the signature, and how does it tell a prompt argument from a template parameter?
- If you said one per prompt, or forgot the handler must be `async def (ref, argument, context) -> Completion | None`, you have this gap. There is one handler per server; every completion request lands in it; you branch with `isinstance(ref, PromptReference | ResourceTemplateReference)` and on `argument.name`.
- **Re-read:** §Completions.
- **Re-practice:** Register a prompt and a resource template, then write one handler that completes one argument of each. Call both from a client and confirm both branches fire. Add the 100-value rule to your notes: cap, best-first ordering, `total=`/`has_more=True`.

**Gap 4.5 — "Everything the user picks should be a tool."**
- *Diagnostic:* Product wants a slash command that seeds a debugging conversation, picked from a menu. Tool, resource, or prompt — and why?
- If you said tool, you have this gap. The split is about *who decides*: tools are model-controlled, resources application-controlled, prompts user-controlled. A menu entry the user picks that injects messages into the conversation is a prompt by definition.
- **Re-read:** §Prompt-vs-Tool Design.
- **Re-practice:** Classify these five as tool/resource/prompt: a database write the model decides on; a config file the app loads as context; a "review my code" menu command; an API call the model makes to look something up; a saved query the user runs by name. Justify each with the "who decides" rule.

---

## Chapter 03-05 — Structured Tool Outputs

**If you scored below 80 on quiz 03-05, you likely have one of these gaps:**

**Gap 5.1 — "`structuredContent` is always wrapped in `{"result": ...}`."**
- *Diagnostic:* Which of these produce a wrapped `structured_content` — `-> int`, `-> list[str]`, `-> WeatherData` (a `BaseModel`), `-> dict[str, float]`?
- If you wrapped the model or the dict, you have this gap. Scalars, `list[...]`/`tuple[...]`/`set[...]`, and unions get the wrapper; models, `TypedDict`s, dataclasses, `dict[str, ...]`, and `RootModel` are objects already and stay as they are.
- **Re-read:** `seasons/season-03/lessons/03-05-structured-tool-outputs.md` §The Return Annotation Is the Output Schema.
- **Re-practice:** Write four one-line tools with the annotations above, call each, and print `structured_content`. Build a two-column table: annotation → wrapped or not. Add `RootModel[list[str]]` and note the legacy-client exception (wrapped *for them*).

**Gap 5.2 — "`output_schema` is documentation."**
- *Diagnostic:* A tool annotated `-> WeatherData` returns a dict missing a required field. What does the client receive?
- If you said the client receives the object (with or without a null), you have this gap. The return value is **validated against the schema before it leaves the server**: the client gets `is_error=True` with `Error executing tool <name>`, and the pydantic `ValidationError` with the field name goes to your log at `ERROR`. A mismatch is a tool error, not a corrupt result.
- **Re-read:** §Output Validation.
- **Re-practice:** Reproduce it: annotate a tool `-> Model` with two required fields and return a dict with one. Call it, capture `is_error` and the content text, then find the field name in the server log. Also confirm the inverse: returning a plain dict for a *valid* value is fine — validation is on the value, not the Python type.

**Gap 5.3 — "A class without type hints still gets structured output."**
- *Diagnostic:* A tool returns an instance of a class whose attributes are set only in `__init__` (no class-body annotations). What does the model read?
- If you expected a schema or an error, you have this gap. The SDK reads class annotations, finds none, and gives up **silently**: `output_schema` is `None`, `structured_content` is `None`, and the model reads the object's `repr` (`"<server.Station object at 0x...>"`).
- **Re-read:** §The Return Annotation Is the Output Schema; §Output Validation.
- **Re-practice:** Build the annotation-less class, call the tool, and read the repr in `content`. Fix it by moving the annotations to the class body, then set `structured_output=True` on a deliberately-broken variant and watch it fail loudly at import time instead.

**Gap 5.4 — "Media belongs in `structuredContent`."**
- *Diagnostic:* A tool returns `list[Image]`. What does the SDK derive for `output_schema`, and why?
- If you expected a schema, you have this gap. Content blocks and media (`TextContent`, `EmbeddedResource`, `Image`, `Audio`) are opted out for you — they are for the model, and a schema would send each image twice (once as a block, once as base64). A bare `list`/`tuple` opts out for the same reason: its items could be content blocks.
- **Re-read:** §When Structured Beats Content Blocks.
- **Re-practice:** Write `-> list[str]` and `-> list` versions of the same tool and compare `output_schema` and `structured_content`. Then write `-> Image` and confirm text-only. Record the rule: write the item type to opt in, or pass `structured_output=True` (and note that content-block items then make the call fail).

**Gap 5.5 — "NaN is fine."**
- *Diagnostic:* A `-> float` tool returns `float("nan")`. What is sent, and what does a schema-checking client do?
- If you expected `NaN` on the wire or an error from your server, you have this gap. JSON cannot write `nan`/`inf`, so they are sent as `null` — but a plain `float` schema does not allow `null`, so a checking client rejects it (this SDK's `Client` raises `RuntimeError`). If a number can be undefined, declare `float | None`.
- **Re-read:** §Output Validation.
- **Re-practice:** Return `float("nan")` from a `-> float` tool and from a `-> float | None` tool. Capture both `structured_content` values and the client-side outcome of each, then write one sentence on why the annotation is the fix.

---

## Chapter 03-06 — TypeScript SDK v2

**If you scored below 80 on quiz 03-06, you likely have one of these gaps:**

**Gap 6.1 — "`npm install @modelcontextprotocol/sdk` for my v2 server."**
- *Diagnostic:* Which packages make up the v2 TypeScript SDK, and what is the status of `@modelcontextprotocol/sdk`?
- If you installed the v1 name or didn't know the split, you have this gap. v2 is `@modelcontextprotocol/server` + `@modelcontextprotocol/client`; v1 `@modelcontextprotocol/sdk` is legacy — bugfix-only until at least **2027-01-27** (six months after the v2 release, 2026-07-27).
- **Re-read:** `seasons/season-03/lessons/03-06-typescript-sdk-v2.md` §Split Packages and the v1 Window.
- **Re-practice:** Set up the tutorial project from scratch: `npm init -y`, `npm pkg set type=module`, `npm install @modelcontextprotocol/server zod tsx`. Run `npm ls @modelcontextprotocol/server` and confirm 2.6.0. Write one sentence on why `type=module` matters (the SDK ships ES modules only).

**Gap 6.2 — "Any Zod version works, and raw shapes are fine."**
- *Diagnostic:* Which schema libraries does `inputSchema` accept, which one needs a wrapper, and what is wrong with `inputSchema: { name: z.string() }`?
- If you didn't say "Zod v4 (`zod/v4`) and ArkType as-is; Valibot via `toStandardJsonSchema` from `@valibot/to-json-schema`; the raw-shape form is deprecated — pass a schema object like `z.object({...})`," you have this gap.
- **Re-read:** §Standard Schema.
- **Re-practice:** Register the same tool three ways: `z.object`, ArkType `type({...})`, and `fromJsonSchema({...})` with the generic parameter. Call each with valid and invalid arguments and confirm all three validate before the handler runs.

**Gap 6.3 — "`registerTool`'s schema is just for the model."**
- *Diagnostic:* What three things does the SDK derive from the single `inputSchema` you pass?
- If you stopped at "the JSON Schema for `tools/list`," you have this gap. The schema also drives argument **validation before your handler runs** and the **handler's argument types**. Call it with bad arguments and the handler never runs — the client gets an `isError: true` result the model can read and retry with.
- **Re-read:** §McpServer and registerTool; §Standard Schema.
- **Re-practice:** Register a tool with `z.object({ state: z.string().length(2) })` and call it with `"California"`. Capture the exact failure text, confirm the handler's log line never printed, then call it with `"CA"` and confirm success.

**Gap 6.4 — "`console.log` for logging on stdio."**
- *Diagnostic:* Your stdio server prints a banner with `console.log`. What happens?
- If you didn't say "stdout is the protocol channel — one `console.log` corrupts the JSON-RPC stream; use `console.error`," you have this gap.
- **Re-read:** §stdio: `StdioServerTransport` and `serveStdio`.
- **Re-practice:** Reproduce it: add a `console.log` to a working stdio tool handler and watch a client connection break. Change it to `console.error` and confirm both the log line (in stderr) and the protocol stream survive.

**Gap 6.5 — "Middleware packages add MCP features."**
- *Diagnostic:* What are `@modelcontextprotocol/node`, `/express`, `/fastify`, and `/hono`, and what must they never do?
- If you described feature-rich integrations, you have this gap. They are intentionally **thin adapters** for wiring MCP into a runtime or framework (Node.js `IncomingMessage`/`ServerResponse`, Express, Fastify, Hono — app defaults, Host header validation, a JSON body parsing hook for Hono); they introduce no new MCP functionality and no business logic.
- **Re-read:** §Middleware Packages.
- **Re-practice:** Write the four package names with a one-line "adapts what" each. Then design a deployment choice: stdio host-launched server vs one HTTP endpoint for many clients — and name which middleware package you'd reach for in an Express app, and what you'd still implement in *your* code (the business logic).

---

## Retest Rule (applies to all chapters)

After completing the re-read and re-practice for your identified gap(s):

1. **Wait at least 24 hours** from the time you finished the exercise.
2. Retake the full quiz (all sections, not just the ones you failed).
3. A retake score of ≥ 80 closes the gap. Below 80: repeat the remediation cycle for the same chapter at greater depth — re-read the full lesson, not just the gap section, and write a one-page summary of the chapter in your own words before the next retake.
4. After **three failed attempts** on the same quiz, pause and seek structured review (a mentor, a peer, or a fresh walkthrough of the lesson) before attempting again. Three failures on the same material is a signal that the study method, not the effort, needs adjustment.

---

*End of Season 03 Remediation Bank. Version 1.0 — 2026-12-21.*
