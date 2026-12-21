# Chapter 03-05 — Structured Tool Outputs: The Return Annotation as Contract

```yaml
chapter_code: "03-05"
title: "Structured Tool Outputs: The Return Annotation as Contract"
season: "Season 03 — Professional MCP Server Engineering"
estimated_time: "4–5 hours"
prerequisites:
  - "Chapters 03-01..03-04 (decorators, errors, Context, resources, prompts)"
  - "Season 02: 02-05-tools.md (outputSchema, structuredContent, SEP-2106 any-type loosening)"
sdk_versions:
  python_mcp: "2.4.0 (PyPI; requires Python >= 3.11 — this season uses 3.12)"
  pydantic: "v2 (output schema generation and result validation)"
spec_revision: "2026-07-28 (SEP-2106 any-type structuredContent); legacy clients served wrapped objects"
exercise_file: "exercises/exercise-03-05.md"
quiz_file: "assessments/season-03/quizzes/quiz-03-05.md"
doc_verification_date: "2026-12-21 (official SDK doc trees, downloaded from modelcontextprotocol/python-sdk@main)"
```

## 1. Chapter Introduction

In Season 02 lesson 02-05 you wrote `structuredContent` by hand: a JSON value beside the text, an `outputSchema` published in `tools/list` describing it, and the SEP-2106 loosening that lets `structuredContent` be *any* JSON value at 2026-07-28 — not just the object shape the 2025 revisions required. You also learned why the channel exists at all: `content` is what the **model** reads; `structuredContent` is what the **application** the model runs inside consumes — "code that wants `17`, not a sentence containing '17'" (`py/docs_servers_structured-output.md`).

The Python SDK closes the loop by making the **return type annotation** the output schema. "You already wrote it" — the same line of the signature that your type checker reads is compiled by Pydantic into the `output_schema` your Season 02 server built by hand. One return value fills all three wire slots: the text the model reads, the data the application parses, and the contract published before the tool is ever called.

This chapter is the completion of the tool story: where the value you `return` goes, every shape it can take (scalars, models, `TypedDict`s, dataclasses, lists, dictionaries, `RootModel`s), the wrapping rules and their era-dependence, the validation that guards the outbound channel, the quiet opt-outs that silently produce text-only tools, and the design judgment of when structured output beats content blocks. The recurring warning is the silent one: "It gives up **silently**. `output_schema` is `None`, `structured_content` is `None`, and the text the model reads is the object's `repr` … No error, no warning, a useless tool" (structured-output).

**Sources used in this chapter** (local corpus, verified 2026-12-21): `py/docs_servers_structured-output.md`, `py/docs_servers_tools.md`, `py/docs_servers_media.md`, `py/docs_run_legacy-clients.md`, `py/docs_get-started_testing.md`.

## 2. Learning Objectives

By the end of this chapter you will be able to:

1. **Predict the `output_schema`** from any return annotation: which shapes wrap in `{"result": ...}` (scalars, `list[...]`, `tuple[...]`, `set[...]`, unions) and which stay as objects (models, `TypedDict`s, dataclasses, annotated classes, `dict[str, ...]`).
2. **Explain the two channels and the contract**: `content` for the model, `structured_content` for the application, `output_schema` published in `tools/list` before the first call.
3. **Use every declaration spelling**: `BaseModel`, `TypedDict`, dataclass, annotated class — "Three spellings, one schema" — plus `RootModel` for non-object roots and `Field(description=...)` on outputs.
4. **State the SEP-2106 era rules**: any JSON value at 2026-07-28; "Legacy clients only accept an object there, so for them the SDK wraps the schema and the value."
5. **Rely on output validation**: what happens when the returned value doesn't match the annotation (a failed call, not a corrupt result), and the NaN/infinity rule (`float | None`).
6. **Diagnose the silent opt-outs**: content blocks and media, bare `list`/`tuple`/`dict`, and the class-without-annotations trap — plus `structured_output=True` as the import-time tripwire and `structured_output=False` as the deliberate exit.

## 3. Prerequisites

- **Chapters 03-01..03-04** — especially 03-02's error channels (a failed output validation is a crash-class failure) and 03-03's media content blocks.
- **Season 02 lesson 02-05** — the raw wire contract: `Tool.outputSchema`, `CallToolResult.structuredContent`, SEP-2106's any-type loosening and the backwards-compatible text mirror.
- **Software**: Python 3.12, `mcp` 2.4.0, `pytest`. No paid APIs.

## 4. Theory: Detailed Explanation

### 4.1 The return annotation is the output schema

"Declare the shape as a Pydantic `BaseModel` and return an instance … `WeatherData` **is** the schema now" (structured-output). The line that matters is the signature: `-> int`, `-> WeatherData`, `-> list[WeatherData]`. Because of it, "the tool the SDK sends during `tools/list` carries an `output_schema` next to the input schema it builds from your parameters." For `-> int`:

```json
{
  "properties": {"result": {"type": "integer"}},
  "required": ["result"],
  "type": "object"
}
```

"A bare `int` isn't a JSON object, so the SDK **wraps** it in `{"result": ...}`. Call the tool and both channels are filled":

```python
result.content             # [TextContent(text="17")]
result.structured_content  # {"result": 17}
```

"Every scalar gets the same wrapper: `str`, `int`, `float`, `bool`, `bytes`, `None`." One caveat on `bytes`: "A `bytes` value is sent as text, not base64, so it must be valid UTF-8 or the call fails. For binary data, return an `Image`, `Audio` or `EmbeddedResource` instead."

### 4.2 Two channels, one contract

Why the same value twice? The docs' three-line answer:

- "`content` is for the **model**. A language model reads text; this is the only part of the result it sees."
- "`structured_content` is for the **application** the model runs inside: code that wants `17`, not a sentence containing '17'."
- "`output_schema` is the contract between them, published before the tool is ever called."

"You return one Python value. The SDK fills in all three." This is the wire fact from Season 02, now generated rather than hand-built — and it is why a tool that returns a model gets a JSON serialization in `content` too: "the SDK serializes the same object to JSON text for `content`."

### 4.3 Models, `TypedDict`s, dataclasses — one schema

A `BaseModel` return type is not wrapped (it is already a JSON object); its `Field(description=...)` land in the output schema exactly as input descriptions do — "The same `Field` that described your **inputs** describes your outputs." The docs' FastAPI aside: "If you've used FastAPI's `response_model`, you already know this: a Pydantic model as the declared response, serialized and documented for you. The only difference is that here the return annotation is the whole declaration."

- **`TypedDict`**: "produces the same schema … A `TypedDict` is a plain `dict` at runtime, so that is what you build and return." A class docstring or `Annotated[..., Field(description=...)]` become the descriptions; "a `NotRequired` key you leave out of the dict stays out of `structured_content`."
- **Dataclasses and annotated classes**: "Dataclasses work too, and so does any ordinary class whose attributes have type hints. The SDK builds a Pydantic model out of the annotations behind the scenes … Three spellings, one schema. Use whichever your codebase already has."

Concretely, the docs' three spellings of the same output shape — all producing the same `output_schema` and the same `structured_content`:

```python
from dataclasses import dataclass
from typing import TypedDict

from pydantic import BaseModel, Field


class WeatherModel(BaseModel):
    """Current conditions."""
    temperature: float = Field(description="Degrees Celsius.")
    humidity: float = Field(description="Relative humidity, 0 to 1.")
    conditions: str


class WeatherDict(TypedDict):
    """Current conditions."""
    temperature: float
    humidity: float
    conditions: str


@dataclass
class WeatherData:
    """Current conditions."""
    temperature: float
    humidity: float
    conditions: str


# -> WeatherModel, -> WeatherDict, or -> WeatherData: identical wire surface.
```

### 4.4 Lists, dictionaries, and `RootModel`

- **`list[...]`** is not a JSON object either, so it wraps: `{"result": [...]}` with the item type as a `$defs` reference. Two rendering details: "`content` becomes **two** `TextContent` blocks, one per item: a list is flattened for the model rather than dumped as one string. An empty list becomes a single `[]` block, so the model still gets an answer." `tuple`, `set`, `frozenset`, unions, and `Optional[...]` wrap the same way.
- **`dict[str, ...]`** "is the one generic that already *is* a JSON object, so it isn't wrapped" — `{"London": 16.2, "Reykjavik": 4.4}` arrives as itself, with `additionalProperties` in the schema. The keys must be `str`: "A `dict[int, float]` can't be a JSON object, so it falls back to the `{"result": ...}` wrapper. A bare `dict` says nothing about its keys or values, so it gets no structured output. To get a schema, write `dict[str, Any]`, or pass `structured_output=True`, which treats `dict` as `dict[str, Any]`." Dictionary results validate through Pydantic's `TypeAdapter`.
- **`RootModel`**: "A Pydantic `RootModel` is a model, so it isn't wrapped, even when its root is a list, a scalar or a union. Return a `RootModel[list[str]]` and `structured_content` is the list itself: `["rain", "wind"]`."

### 4.5 SEP-2106 and the era split

Season 02 lesson 02-05 covered the loosening: at 2026-07-28, `structuredContent` may be any JSON value, and `outputSchema` may use any JSON Schema 2020-12 keywords. The SDK's use of that freedom is era-aware: "Legacy clients only accept an object there, so for them the SDK wraps the schema and the value: `{"result": ["rain", "wind"]}`" (structured-output, on `RootModel`). So the same `RootModel[list[str]]` tool serves a 2026 client the bare list and a 2025-era client the wrapped object — the dual-era discipline from lesson 03-01 applied to the result channel, with no branch in your code. (The plain-scalar wrapper, §4.1, is applied on both eras.)

### 4.6 Validation: the outbound guard

"`output_schema` is not documentation. Whatever your function returns is **validated against it** before it leaves the server" (structured-output). You don't notice while building values by hand — Pydantic already made the `WeatherData` a `WeatherData` — "You notice the day the data comes from somewhere you don't control": an upstream API drops a field, and "it does not quietly hand the client a half-empty object. The call fails: the client gets `is_error=True` with `Error executing tool get_weather`, so the model knows the call failed instead of confidently reading weather that isn't there. The field name is for you, in the server log at `ERROR`" — the crash-class failure from lesson 03-02, reached from the return path. And a permissive rule worth knowing: "Returning a plain `dict` from a `-> WeatherData` tool is fine, by the way … Validation is on the value, not on the Python type."

**NaN and infinity.** "JSON has no way to write `nan` or `inf`, so in `structured_content` they are sent as `null` … the schema for a plain `float` doesn't allow `null`, so a client that checks the result rejects it. This SDK's `Client` raises a `RuntimeError`." The fix is the annotation: "If a number can be undefined, declare it `float | None`" — then the null is schema-conformant and the call succeeds.

### 4.7 Opting out, and the silent opt-outs

- **Deliberate exit**: `structured_output=False` — "the tool is text-only … No `output_schema`, no wrapping, no validation. `structured_content` is `None` and `content` is the string you returned." Use it when the annotation is for your type checker, not the protocol.
- **Deliberate requirement**: `structured_output=True` — "turns the automatic detection into a requirement: a tool whose return type can't produce a schema raises at import time instead of falling back to text."
- **Automatic opt-outs**: "Content blocks and media (`TextContent`, `EmbeddedResource`, `Image`, `Audio` and friends, on their own, as the items of a `list`, `tuple` or `Sequence`, or as the arms of a union) are opted out for you: they are for the model to read, so auto-detection derives no schema from them." A bare `list`/`tuple` is opted out too, "because its items could be content blocks. With an output schema, the SDK would send each image twice: once as a block for the model, and again as base64 in `structured_content`. Write the item type (`list[str]`, `tuple[int, ...]`) to get a schema." Note the boundary: "Only a bare `list` or `tuple` as the whole annotation is opted out: `list | None` is wrapped like any other union."
- **The silent trap**: a class with **no annotations on its body**. "The SDK reads class annotations, finds none, and gives up … `output_schema` is `None`, `structured_content` is `None`, and the text the model reads is the object's `repr`: `"<server.Station object at 0x7f539d75b230>"` … No error, no warning, a useless tool. Move the annotations onto the class body, or pass `structured_output=True`, which turns this into a hard error the moment the module imports: `Function get_station: return type <class 'server.Station'> is not serializable for structured output`."

### 4.8 When structured outputs beat content blocks

The channel decision, from the docs' own framing plus Season 02's design rules:

- **Choose structured output** when the consumer is code: a dashboard reading `{temperature, humidity, conditions}`, an orchestration layer branching on a status enum, a client validating against `output_schema`. The application gets typed data without parsing prose.
- **Choose content blocks** when the consumer is the model: prose, explanations, an `Image` to look at, an `EmbeddedResource` to read verbatim. "Media results carry no `structured_content` and no output schema" (media) — by design.
- **Both, when both consume**: that is the default for every structured return — the model reads the JSON text, the application reads the object. The docs' forecast example: a `list[WeatherData]` flattens to one text block per item *and* ships `{"result": [...]}`.
- **Neither, deliberately**: `structured_output=False` when the return type is internal plumbing (`Path` objects, DB sessions, ORM rows) — annotate for the checker, keep the wire text-only.

## 5. Fundamental Concepts

- **The return annotation is the output schema** — the third thing the SDK reads from a function, after name and description.
- **Wrap-or-not is a JSON-shape question**: not-an-object (scalars, lists, tuples, unions) wraps in `{"result": ...}`; already-an-object (models, `TypedDict`s, `dict[str, ...]`, `RootModel`) doesn't.
- **Two channels, one value**: `content` for the model, `structured_content` for the application; the SDK fills both from one return.
- **Outbound validation is a guard, not a formality**: a mismatch is a failed call (`is_error=True`, sanitized message), never a corrupt result.
- **Era-aware wrapping**: 2026-07-28 accepts any JSON value (SEP-2106); legacy clients get wrapped objects — the SDK decides, not your code.
- **Silent opt-outs are the failure mode to fear**: bare containers, content blocks, and unannotated classes all degrade to text-only without a warning; `structured_output=True` converts the fear into an import-time error.

## 6. Technical Architecture

Mapping-table additions:

| SDK abstraction | Wire effect | Season 02 proof |
|---|---|---|
| `-> int` (any scalar) | `output_schema` `{"result": ...}`; `structuredContent` wrapped | 02-05 |
| `-> WeatherData` (model/TypedDict/dataclass) | `output_schema` = the model's schema; `structuredContent` = the object | 02-05 |
| `-> list[WeatherData]` | wrapped `{"result": [...]}` + `$defs`; `content` one block per item | 02-05 |
| `-> dict[str, float]` | unwrapped object; `additionalProperties` in schema | 02-05 |
| `-> RootModel[list[str]]` | 2026: bare list; legacy: wrapped `{"result": [...]}` | 02-05/02-12 |
| return-value validation | mismatch ⇒ `is_error=True` `Error executing tool <name>`; field name in server log | 02-05 error channels |
| `structured_output=False/True` | no schema / import-time requirement | — |
| `Image`/`Audio`/content-block returns | `ImageContent`/`AudioContent` blocks; no `structuredContent` | 02-06 media |

The outbound pipeline:

```text
 return value
   │
   ▼
 validate against return annotation (Pydantic)
   │ fail ──► is_error=True "Error executing tool <name>" + ERROR log w/ field
   │ pass
   ▼
 serialize: structured_content (era-aware wrapping) + content (text mirror)
   │
   ▼
 CallToolResult(content=[...], structured_content={...}) ──► resultType stamp ──► wire
```

## 7. Internal Execution Details

1. **Decoration time.** The return annotation is compiled once into an output model (Pydantic `TypeAdapter`/model); the wrap decision (scalar/list vs object) is made here, and the `output_schema` is attached to the tool's `tools/list` entry. `structured_output=True` makes an uncompilable annotation fail at import; auto-detection silently opts out.
2. **Call time, return path.** The value is validated against the annotation — on the *value*, not the Python type (a plain dict returned from a `-> WeatherData` tool validates fine). NaN/inf serialize as `null`; whether that survives depends on the annotation (`float` rejects it downstream; `float | None` conforms).
3. **Serialization.** `structured_content` is built with era awareness: object roots pass through; non-object roots wrap for legacy clients (SEP-2106 freedom on the modern era). `content` is the text mirror: JSON serialization for objects, one block per item for lists, the string itself for scalars.
4. **Failure path.** A validation mismatch raises inside the return wrapper; the tool funnel (lesson 03-02 §6) treats it as a crash-class failure — sanitized to the model, full `pydantic_core` `ValidationError` with the field name in the server log at `ERROR`.
5. **Client side.** A client that has the `output_schema` from `tools/list` can validate `structuredContent` against it; the Python `Client` raises `RuntimeError` on a schema-violating null (the NaN case).

## 8. Diagrams

```text
one return value, three wire slots:

   def get_weather(city: str) -> WeatherData: ...  return WeatherData(...)
        │
        ├── tools/list ──► Tool(output_schema = WeatherData's JSON Schema)
        │
        └── tools/call ──► validate return ──► CallToolResult:
                                content          = [TextContent('{"temperature": 16.2, ...}')]
                                structuredContent = {"temperature": 16.2, ...}
                                (resultType stamped by the dispatcher)

wrap decision (era-aware for non-object roots):

   -> int            ──► {"result": 17}                    (both eras)
   -> WeatherData    ──► {"temperature": ...}              (object: as-is)
   -> list[str]       ──► 2026: ["rain","wind"]   legacy: {"result": ["rain","wind"]}
   -> RootModel[list[str]] ──► same as list[str] (model: no wrapper on modern era)
```

## 9. Code Examples

### 9.1 A capacity-planning tool with a model output

```python
# capacity.py — mcp 2.4.0, Python 3.12
from typing import Annotated

from pydantic import BaseModel, Field

from mcp.server import MCPServer

mcp = MCPServer("Capacity")


class CapacityReport(BaseModel):
    """Headroom analysis for one service."""
    service: str = Field(description="Service analyzed.")
    current_rps: float = Field(description="Observed requests/second.")
    max_rps: float = Field(description="Provisioned ceiling.")
    headroom_pct: float | None = Field(
        default=None, description="Percent headroom; null when max is unknown."
    )
    action: str = Field(description="One of: ok, scale-up, investigate.")


@mcp.tool()
def analyze_capacity(
    service: Annotated[str, Field(description="e.g. checkout-api.")],
) -> CapacityReport:
    """Analyze headroom for a service and recommend an action."""
    current, maximum = probe(service)  # pseudo: metrics lookup
    headroom = None if maximum is None else (maximum - current) / maximum * 100
    action = "ok" if headroom and headroom > 20 else "scale-up"
    return CapacityReport(
        service=service,
        current_rps=current,
        max_rps=maximum if maximum is not None else 0.0,
        headroom_pct=headroom,
        action=action,
    )


def probe(service: str) -> tuple[float, float | None]:
    return 812.0, 1000.0
```

`tools/list` publishes `CapacityReport`'s schema (descriptions included — the same `Field` that documents inputs documents outputs); the application reads `result.structured_content["action"]` without parsing anything; the model reads the JSON text mirror. `headroom_pct` is `float | None` by design — the NaN rule from §4.6, applied before it bites.

### 9.2 The silent opt-out, reproduced and fixed

```python
# silent.py — the trap, then the two fixes
from mcp.server import MCPServer

mcp = MCPServer("Stations")


class Station:
    # BUG: attributes set in __init__, no annotations on the class body.
    def __init__(self) -> None:
        self.name = "berlin-central"
        self.online = True


@mcp.tool()
def get_station() -> Station:
    """Return the monitored station."""
    return Station()
# Consequence: output_schema is None, structured_content is None,
# and the model reads "<silent.Station object at 0x...>" — no error anywhere.


# Fix 1: annotations on the class body (dataclass or plain annotated class):
from dataclasses import dataclass


@dataclass
class StationFixed:
    """A monitored station."""
    name: str
    online: bool


@mcp.tool()
def get_station_fixed() -> StationFixed:
    """Return the monitored station (structured)."""
    return StationFixed(name="berlin-central", online=True)


# Fix 2 (tripwire): force the requirement on every tool in the module:
#   @mcp.tool(structured_output=True)
# — an unserializable return type now fails at IMPORT time with:
#   "Function get_station: return type <class 'silent.Station'>
#    is not serializable for structured output"
```

### 9.3 The validation guard against a lying upstream

```python
# upstream.py — output validation as a circuit breaker
import json

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from pydantic import BaseModel

mcp = MCPServer("Weather")


class WeatherData(BaseModel):
    """Current conditions."""
    temperature: float = Field(description="Degrees Celsius.")
    humidity: float = Field(description="Relative humidity, 0 to 1.")
    conditions: str


@mcp.tool()
async def get_weather(city: str) -> WeatherData:
    """Current weather for a city, validated before it leaves."""
    raw = await fetch_upstream(city)  # pseudo: an API you don't control
    # A plain dict is fine — validation is on the value, not the type.
    # If upstream dropped "humidity", the call FAILS here with
    # is_error=True "Error executing tool get_weather" (model-safe),
    # and the field name lands in the server log at ERROR (operator-visible).
    return WeatherData.model_validate(raw)


async def fetch_upstream(city: str) -> dict[str, object]:
    return {"temperature": 16.2, "conditions": "Overcast"}  # humidity missing!
```

The test that proves the guard, using the in-process client:

```python
# test_upstream.py
import pytest
from mcp import Client

from upstream import mcp


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.mark.anyio
async def test_missing_field_fails_closed() -> None:
    async with Client(mcp, raise_exceptions=True) as client:
        result = await client.call_tool("get_weather", {"city": "london"})
        assert result.is_error
        assert result.content[0].text == "Error executing tool get_weather"
        assert result.structured_content is None  # no half-empty object shipped
```

## 10. Practical Engineering Scenarios

- **Dashboards consuming tool calls.** An ops UI runs the model but reads `structured_content` itself for gauges and tables — the model reasons about the text mirror, the UI renders the object, and `output_schema` documents the integration without an OpenAPI file.
- **Orchestration layers branching on results.** An agent supervisor reads `action: "scale-up"` from `analyze_capacity` and routes accordingly — enum-typed fields in a model output are machine contracts, and the outbound validation guarantees they arrive or the call fails.
- **Third-party API wrapping.** The 9.3 pattern: annotate the upstream's promised shape and let the SDK turn schema drift into a loud, model-safe failure instead of a silently corrupted payload.
- **Reports for humans, rows for machines.** `list[Report]` gives the model one text block per item (readable) and the application the array (processable) — both channels from one return, no dual-format code.
- **Schema-as-documentation for client teams.** A consumer team integrates against your `output_schema` from `tools/list` alone — the same way they would against an OpenAPI document — and the outbound validation means the document cannot silently lie. Your Season 02 hand-built `outputSchema` was already this contract; the SDK makes its truthfulness enforced.
- **Multi-era client fleets, one tool.** A 2026-era internal client and a 2025-era third-party integration both consume the same tool; the `RootModel`/wrapper era logic means neither sees a shape it can't parse, with zero version checks in your handler — the lesson 03-01 dual-era discipline, this time on the result channel.

## 11. Common Mistakes

1. **The unannotated class.** The silent killer: no schema, no structured data, and the model reads a `repr`. Move annotations to the class body, or set `structured_output=True` to fail at import (§4.7).
2. **Bare `list`/`tuple`/`dict` returns.** They opt out silently (items could be content blocks; keys unknown). Write `list[str]`, `dict[str, Any]` — or pass `structured_output=True`.
3. **Expecting `bytes` to carry binary data.** "A `bytes` value is sent as text, not base64, so it must be valid UTF-8 or the call fails" — return `Image`/`Audio`/`EmbeddedResource` for binary (structured-output, media).
4. **Plain `float` for a value that can be undefined.** NaN/inf serialize as `null`, which violates a `float` schema — the Python `Client` raises `RuntimeError`. Declare `float | None`.
5. **Assuming the wrapper is era-invariant.** A `RootModel` root ships bare on 2026-07-28 and wrapped to legacy clients; a client integration tested only against one era breaks against the other.
6. **Catching the validation failure and returning a message.** That converts a crash-class failure (sanitized, logged) into a fake success string with `is_error=False` — the lesson 03-02 mistake, reached from the return path. Let it fail.
7. **Double-shipping media.** An `Image` in a bare `list` would ship twice (block + base64) if it had a schema — that opt-out is protective; don't defeat it with `structured_output=True` on media lists.

## 12. Security Implications

- **Outbound validation is a data-integrity control.** Without it, a compromised or drifting upstream flows into client applications that trust `output_schema`; with it, the failure is contained at the tool boundary. Treat a validation failure as a signal of upstream compromise, not just drift.
- **The sanitized crash message protects internals** on the return path exactly as on the exception path: the model sees `Error executing tool <name>`, the log sees the field and value fragments. Do not stringify `ValidationError` into a `ToolError` — that leaks upstream payload content to the model.
- **`output_schema` is published inventory.** It describes your internal data shapes to every connected client; annotate with the same care you'd give a public API contract (no internal hostnames in descriptions).
- **`structured_content` bypasses the model's judgment.** An application consuming structured data may act on it without the model reviewing it — make sure what you ship in that channel is what you authorize the application to act on (an `action: "scale-up"` field is an instruction channel, not just a report).
- **Validation messages are a leak surface in the other direction.** The `ValidationError` in your log quotes the offending `input_value` fragments; the model-facing sanitized message does not. Keep the two channels separate: never forward the log line into a `ToolError`.
- **The text mirror is prompt-injection surface.** `content` for a structured return is a JSON serialization of your data — if any field contains text from an untrusted source (an upstream description, a user-supplied label), it reaches the model verbatim inside what looks like inert JSON. Sanitize at the source, not in the serializer.

## 13. Performance Considerations

- **Every structured return pays one validation + one serialization.** Pydantic-core's Rust validators keep this small, but on hot paths returning large lists, measure; `structured_output=False` on genuinely text-only tools skips it entirely.
- **The text mirror costs tokens.** A large model output is serialized to JSON text for the model *and* shipped as data — for very large results, consider whether the model needs the whole payload or a summary (a smaller model-facing field plus the full object).
- **List flattening multiplies content blocks**: 100 items = 100 text blocks for the model. Prefer `RootModel[list[...]]`-style object outputs or paginated tools for large result sets.
- **Era wrapping is per-call, not cached per era** — the dispatcher wraps for legacy clients per result; the cost is one small object allocation, negligible but nonzero on high-throughput legacy fleets.

## 14. Engineering Trade-offs

- **Structured vs text-only.** Structured buys machine consumption, a published contract, and the validation guard; text-only buys zero serialization overhead and freedom from schema maintenance. The default (annotation-driven) gives structure for free — opt out per tool when the annotation is plumbing.
- **`BaseModel` vs `TypedDict` vs dataclass.** Same schema, different ergonomics: models give validators and methods; `TypedDict` stays a plain dict at runtime; dataclasses fit existing domain code. The docs' rule: "Use whichever your codebase already has."
- **`RootModel` vs wrapped `list`.** `RootModel` uses SEP-2106's freedom (bare list on modern era) at the cost of legacy clients seeing a wrapped shape — fine when you control the clients; the wrapped `list[...]` is the maximally compatible spelling.
- **`structured_output=True` as policy vs per-tool.** As a default it turns every silent opt-out into an import error — excellent for teams; but it forbids deliberate text-only tools unless each opts back out. Choose per codebase discipline.
- **Fail-closed vs degrade-gracefully on upstream drift.** The SDK's answer is fail-closed (validation ⇒ error). A degrade-gracefully path (fill defaults, flag `partial: true`) is sometimes right for user-facing tools — but it must be an explicit model field, never a silent half-object.

## 15. Official References

Verified 2026-12-21. Convention: the documentation site (`py.sdk.modelcontextprotocol.io`) is built from the `modelcontextprotocol/python-sdk` repository's `docs/` tree; each page below was checked against the local copy of that tree (file names in parentheses), downloaded from the repo's `main` branch on the verification date. Where the site and repo could disagree, the repo is the source of truth.

- Structured Output: https://py.sdk.modelcontextprotocol.io/servers/structured-output/ (`py/docs_servers_structured-output.md`)
- Tools (input side, `Field`/`Annotated`): https://py.sdk.modelcontextprotocol.io/servers/tools/ (`py/docs_servers_tools.md`)
- Images, audio & icons: https://py.sdk.modelcontextprotocol.io/servers/media/ (`py/docs_servers_media.md`)
- Serving legacy clients (era wrapping): https://py.sdk.modelcontextprotocol.io/run/legacy-clients/ (`py/docs_run_legacy-clients.md`)
- Testing: https://py.sdk.modelcontextprotocol.io/get-started/testing/ (`py/docs_get-started_testing.md`)
- Pydantic JSON Schema: https://docs.pydantic.dev/usage/json_schema/
- Repository: https://github.com/modelcontextprotocol/python-sdk

## 16. Practical Exercises

Work `exercises/exercise-03-05.md` — wrap-rule prediction drills, the silent opt-out hunt, a fail-closed upstream wrapper, and a design exercise on the two-channel architecture of a reporting tool.

## 17. Knowledge Review

1. **Q: Which return annotations wrap in `{"result": ...}` and which do not?**
   **A:** Scalars (`str`, `int`, `float`, `bool`, `bytes`, `None`), `list[...]`, `tuple[...]`, `set[...]`, `frozenset[...]`, unions, and `Optional[...]` wrap — they are not JSON objects. Models, `TypedDict`s, dataclasses, annotated classes, `dict[str, ...]`, and `RootModel` are (or carry) a JSON object already and stay as they are.
2. **Q: What are the three wire slots a structured return fills, and who consumes each?**
   **A:** `content` (text, the only part the model reads), `structured_content` (data, for the application), and `output_schema` (the contract, published in `tools/list` before the first call).
3. **Q: An upstream API drops a field your annotation promises. What does the model see, and what does your log show?**
   **A:** The call fails closed: the model gets `is_error=True` with `Error executing tool <name>` (no half-empty object ships); the server log at `ERROR` carries the `ValidationError` naming the missing field.
4. **Q: Why does a `RootModel[list[str]]` tool serve different `structuredContent` to different clients?**
   **A:** SEP-2106 lets 2026-07-28 results carry any JSON value, so the modern client gets the bare list; legacy clients only accept an object, so the SDK wraps the schema and the value as `{"result": [...]}` for them. Your code contains no branch.
5. **Q: Name three returns that silently produce no structured output, and the one-line fix for each.**
   **A:** A class with no annotations on its body (annotate it / make it a dataclass); a bare `list`, `tuple`, or `dict` (write the item/key types, e.g. `list[str]`, `dict[str, Any]`); content blocks or media on their own (intended — keep them, or restructure). And the tripwire: `structured_output=True` makes all of the accidental ones fail at import.

## 18. Chapter Examination

The graded assessment is `assessments/season-03/quizzes/quiz-03-05.md`: wrap-rule prediction, era-aware serialization, the validation failure path, and the silent opt-out taxonomy.

Chapter 03-06 leaves Python for the other official SDK: TypeScript v2 — split packages, Standard Schema with Zod v4, and a side-by-side comparison that decides which language wins for which deployment.
