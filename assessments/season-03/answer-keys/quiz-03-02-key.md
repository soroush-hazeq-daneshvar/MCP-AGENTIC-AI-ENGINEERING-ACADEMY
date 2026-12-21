# Answer Key — Quiz 03-02

**Chapter:** 03-02 Tool Engineering with Pydantic · **Total:** 100 points · **Pass:** ≥ 80
**Lesson:** `seasons/season-03/lessons/03-02-tool-engineering-pydantic.md`

---

## Section A — Multiple Choice (5 points each)

### Q1 — Correct: A

**Why:** The description the model sees is the function's **docstring** — the same three-part derivation as every decorator in this SDK: name from the function name, description from the docstring, schema from the type hints. The server's `instructions=` is for guidance about how tools work *together*; `Field(description=...)` describes one *argument*, not the tool. **Trap:** C confuses argument-level descriptions with the tool-level one; D is what a client *displays* is derived from nothing — the name is used as-is. **Lesson:** `seasons/season-03/lessons/03-02-tool-engineering-pydantic.md` §From Type Hints to inputSchema; SDK docs (mcp 2.4.0) `docs_servers_tools.md` §Your first tool.

### Q2 — Correct: C

**Why:** A default value is the entire mechanism for optionality: `limit` leaves `required`, gains `"default": 10` in the schema, and a client that omits it gets `10`, exactly as Python would. It's just Python — the schema follows the function. **Trap:** A ignores the default rule; B removes the property (the property stays, only `required` changes); D confuses optional with nullable (`X | None` would produce a nullable type — a different thing from a default). **Lesson:** §Defaults Make Arguments Optional; SDK docs `docs_servers_tools.md` §Optional arguments.

### Q3 — Correct: C

**Why:** Annotations are behavioural **hints** for the client: a well-behaved client uses them to decide things like "do I need to ask the user before running this?" — but they are hints, not security, and you must never rely on a client honouring them. The spec defines `destructive_hint` and `idempotent_hint` only for non-read-only tools. **Trap:** A upgrades a hint to a client obligation; B upgrades it to an SDK enforcement — nothing checks it server-side; D invents a requirement. **Lesson:** §Annotations Are Hints, Not Security; SDK docs `docs_servers_tools.md` §Names, titles, and annotations.

### Q4 — Correct: D

**Why:** `ToolError` (from `mcp.server.mcpserver.exceptions`) is how a tool tells the model something went wrong: the request **succeeds**, `is_error` is `True`, and your message is in `content` exactly where the model reads — it realises it guessed the title wrong and calls again. One `raise`, self-correcting agent. The deciding question — "could a smarter model have avoided this?" — answers Yes here. **Trap:** A is the classic bug: a returned string has `is_error=False`, so model and UIs see success; B (`MCPError`) fails the whole request with a JSON-RPC error and the model sees *nothing*; C is a crash — the model learns only "Error executing tool <name>". **Lesson:** §Tool Errors vs Protocol Errors; SDK docs `docs_servers_handling-errors.md` §An error the model can fix.

### Q5 — Correct: B

**Why:** A parameter annotated `Context` is injected by the SDK and is invisible on the wire: it never appears in the schema, the model is never told about it, and no client can fill it in. The parameter **name doesn't matter** (`ctx`, `context`, `c`) and neither does its position — the SDK finds it by its annotation, FastAPI-style. **Trap:** A invents a position rule; C and D assume `ctx` leaks into the schema. **Lesson:** §The Context Object; SDK docs `docs_handlers_context.md` §Invisible to the model.

### Q6 — Correct: B

**Why:** Constraints are not decoration: the SDK validates the call against the input schema **before your function runs**. `limit=999` is answered with a tool error — `Input should be less than or equal to 50` — which goes back to the model as the tool result; it reads the message and retries with a valid value. You wrote `le=50` once and got self-correcting agents for free. **Trap:** A and D both push the work into your function — the whole point is that bad arguments never reach it; C confuses a *tool error* (an `is_error=True` result the model reads) with a *protocol error* (a JSON-RPC failure the model never sees). **Lesson:** §From Type Hints to inputSchema; SDK docs `docs_servers_tools.md` §Richer schemas with `Field`.

---

## Section B — Short Answer (15 points each)

### Q7 — Reference answer

Derivation: the **name** is the function name; the **description** is the docstring; the **inputSchema** is generated from the type hints as JSON Schema. The SDK strips the `title` keys Pydantic generates (they only repeat class/field names); a title you set yourself with `Field(title=...)` is kept. There is no `$schema` key — MCP treats a schema without one as JSON Schema 2020-12, which is what Pydantic generates. A **default** moves the parameter out of `required` and adds `"default"` to its property; `Field(ge=1, le=50)` lands as `"minimum": 1, "maximum": 50`; `Literal["a", "b", "c"]` becomes an enum the model must pick from. When a client sends arguments that violate the schema, the SDK rejects the call **before the function runs**, returning a tool error the model can read and recover from — which is why you don't re-validate your own type hints and don't `raise` for bad arguments: that entire class of `raise` statements is now the SDK's job.

**Grading guide:** 3 pts name/description/schema derivation + title stripping, 2 pts the `$schema`/2020-12 point, 4 pts the three schema effects (default, constraints, Literal), 4 pts the pre-execution rejection behavior, 2 pts the "don't re-validate" conclusion. **Common traps:** claiming a `$schema` key is emitted; claiming Pydantic titles survive (only self-set ones do); describing the rejection as a JSON-RPC protocol error (it is an `is_error=True` tool result). **Lesson:** §From Type Hints to inputSchema; SDK docs `docs_servers_tools.md` §The input schema, §Optional arguments, §Richer schemas with `Field`.

### Q8 — Reference answer

- **`ToolError`:** the call *returns* a result with `is_error=True`; your message (prefixed with the tool name) is in `content` where the model reads it; `structured_content` is `None`; on the server it is one `INFO` log line, no traceback. For failures of *execution* the model could have avoided.
- **`MCPError`:** the one exception the tool wrapper does not catch — it propagates and the whole `tools/call` request fails with a JSON-RPC error (your `code`, `message`, `data` arrive intact). There is **no result** — nothing for the model to read; the host gets the error instead. For requests that should be *rejected*.
- **Any other exception:** a crash — the call still returns `is_error=True` but with only `Error executing tool <name>` for the model (the message never leaves the server, because it may describe internals), and the full traceback goes to your log at `ERROR`.
- The deciding question: **could a smarter model have avoided this?** Yes → `ToolError`; No → `MCPError`.
- Returning an error string is a bug because `is_error` stays `False`: to the model and every client UI it looks like the tool worked and the string was the answer. The flag is the signal — `raise`.

**Grading guide:** 4 pts `ToolError` path (result + message in content + INFO log), 4 pts `MCPError` path (no result, JSON-RPC error, host sees it), 3 pts crash path (sanitized message + ERROR traceback), 2 pts the deciding question, 2 pts the returned-string bug. **Common traps:** "an exception always becomes `is_error=True` with your message" (only `ToolError`'s message reaches the model; crashes are sanitized); "MCPError is the strict version of ToolError" (they answer different questions and land on different wire shapes); "so use MCPError to be safe" (it is strictly worse whenever the model could retry). **Lesson:** §Tool Errors vs Protocol Errors; SDK docs `docs_servers_handling-errors.md` (whole page).

### Q9 — Reference answer

Injection: add a parameter **annotated** `Context` (import `from mcp.server.mcpserver import Context`) to any tool/resource/prompt handler. The SDK finds it by its annotation — name and position are yours — and builds a **fresh `Context` for every request**, so `ctx.request_id` changes call to call. It is invisible to the model: the input schema only ever contains your real arguments. It provides, among others: `ctx.request_id` (the request being served), `await ctx.report_progress(progress, total, message)` (progress is a no-op when the caller didn't ask — report unconditionally), `await ctx.read_resource(uri)` (read the server's own resources), `ctx.session` (notifications back to the client), and `ctx.headers` (client-supplied; `None` on stdio; fine for a locale, never an identity). Injection only happens for the registered function: a helper your tool calls doesn't get its own `Context`, and there is no ambient "current context" — pass `ctx` down as an ordinary argument. Logging is deliberately **not** on the list: a server logs with Python's `logging` module; the protocol-level logging capability (`ctx.info()` and friends) is deprecated by the `2026-07-28` revision (SEP-2577) and not replaced, and log output never reaches the model — only what you `return` does.

**Grading guide:** 3 pts the injection mechanism (annotation, name irrelevant, fresh per request), 2 pts invisibility, 4 pts four members with names (any four of request_id / report_progress / read_resource / session / headers / request_context.lifespan_context), 2 pts the helper rule (pass it down; no ambient context), 4 pts logging (Python `logging` module; protocol logging deprecated and off the Context; model never sees logs). **Common traps:** "the model can pass `ctx`" (no client can fill it); "a helper can fetch the current context" (no such API — `get_context()` was removed in v2); "progress needs an `if someone is listening` check" (report unconditionally; it's a no-op when nobody asked). **Lesson:** §The Context Object; SDK docs `docs_handlers_context.md` (whole page) and `docs_handlers_logging.md` §The level.

---

## Section C — Code Comprehension (25 points)

### Q10 — Reference answer

**(a)** The published `inputSchema`:

```json
{
  "type": "object",
  "properties": {
    "title": {"type": "string", "description": "The book title."},
    "days": {"type": "integer", "default": 3, "minimum": 1, "maximum": 10},
    "fmt": {"type": "string", "enum": ["pdf", "epub"], "default": "pdf"}
  },
  "required": ["title"]
}
```

Only `title` is in `required` — `days` and `fmt` have defaults, so they are optional. The `Field(ge=1, le=10)` bounds land as `minimum`/`maximum`; the `Literal` lands as an `enum`. No `title` key appears anywhere: the SDK removes the titles Pydantic generates for **input** schemas because they only repeat the class and field names (only a `Field(title=...)` you set yourself survives).

**(b)** The function body never runs. `days=99` violates `le=10`, and the SDK validates arguments against the input schema **before** calling you. The client receives a tool error — an `is_error=True` result whose text is the validation message (`Input should be less than or equal to 10`) — and the model reads it and can retry with a valid value. (The request itself does not fail: there is a result, unlike a protocol error.)

**(c)** The returned string is a failure reported as success: `return` leaves `is_error=False`, so to the model — and to every client UI — the tool *worked* and "Sorry, 'Nothing' is not available." was the answer; nothing steers the model to retry with a real title. The fix is to raise, so the flag becomes the signal:

```python
from mcp.server.mcpserver.exceptions import ToolError

if title not in CATALOG:
    raise ToolError(f"No book titled '{title}' in the catalog.")
```

A missing title is exactly the "could a smarter model have avoided this? → yes" case, so `ToolError` (model-visible, retryable), not `MCPError`.

**Grading guide:** (a) 9 pts — all three properties with constraints/defaults (4), `required` exactly `["title"]` (2), title-stripping rule (2), (accept either `fmt` or `format` as the property name — the quiz uses `fmt` — and either `enum` or `"enum"` phrasing) plus 1 pt for overall JSON-ness. (b) 8 pts — function never runs (2), tool error with the readable message (3), model can read and retry (2), request still returns a result rather than a protocol error (1). (c) 8 pts — the `is_error=False` problem (3), corrected `raise ToolError(...)` with the right import (4), why ToolError rather than MCPError (1). **Common traps:** putting `days`/`fmt` in `required` (defaults make them optional); claiming a `title` key appears in the input schema (stripped — that rule is input-side); claiming the call raises a `-32602` protocol error (schema violations are tool errors the model reads); fixing (c) with `MCPError` (the model then sees nothing at all). **Lesson:** `seasons/season-03/lessons/03-02-tool-engineering-pydantic.md` §From Type Hints to inputSchema, §Tool Errors vs Protocol Errors; SDK docs `docs_servers_tools.md` §The input schema, §Optional arguments, §Richer schemas with `Field`; `docs_servers_handling-errors.md` §An error the model can fix.

---
*End of answer key.*
