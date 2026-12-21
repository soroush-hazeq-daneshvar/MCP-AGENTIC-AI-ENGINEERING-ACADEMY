# Exercise 03-05 — Structured Tool Outputs: The Return Annotation as Contract

- **Lesson:** [seasons/season-03/lessons/03-05-structured-tool-outputs.md](../lessons/03-05-structured-tool-outputs.md)
- **Estimated time:** 3–5 hours
- **Environment:** Python 3.12, `mcp` SDK **2.4.0**, `pytest`, `anyio`. No paid APIs; everything runs in-process.
- **Setup:** continue your season project or create `s03e05`. Every assertion runs through `Client(mcp)`.

---

## Exercise 1 (basic) — Wrap-rule prediction drills

**Statement.** As in Exercise 03-02/1: predict first, then prove. For each signature, write the expected `output_schema` and the expected `structured_content` for a sample return — then build and diff.

```python
from typing import TypedDict

from pydantic import BaseModel, Field, RootModel

from mcp.server import MCPServer

mcp = MCPServer("Shapes")


class Gauge(BaseModel):
    """One metric gauge."""
    name: str
    value: float = Field(description="Current value.")


class Gauges(TypedDict):
    """Metric map."""
    cpu: float
    mem: float


@mcp.tool()
def t_int() -> int:
    """Scalar int."""
    return 17


@mcp.tool()
def t_model() -> Gauge:
    """Single model."""
    return Gauge(name="cpu", value=41.2)


@mcp.tool()
def t_models() -> list[Gauge]:
    """List of models."""
    return [Gauge(name="cpu", value=41.2), Gauge(name="mem", value=63.0)]


@mcp.tool()
def t_dict() -> dict[str, float]:
    """String-keyed dict."""
    return {"cpu": 41.2, "mem": 63.0}


@mcp.tool()
def t_typed() -> Gauges:
    """TypedDict."""
    return {"cpu": 41.2, "mem": 63.0}


@mcp.tool()
def t_root() -> RootModel[list[str]]:
    """RootModel list."""
    return RootModel[list[str]](["rain", "wind"])
```

**Requirements.**

1. `PREDICTED.md`: for each tool, the `output_schema` (wrap or not, `$defs` where applicable, `additionalProperties` for the dict) and the `structured_content` for the sample value.
2. Build, list, call, and diff — every discrepancy explained with the doc rule that produced it.
3. For `t_models`, additionally assert the `content` channel: **two** text blocks (one per item), not one JSON dump.

**Acceptance criteria.**

- Six diffs, each empty or explained (wrap rule, `$defs` reference, TypedDict-equals-model, dict unwrapped).
- The `t_root` case documents the era split: what the in-process (2026-era) client sees vs what a legacy client would see (`{"result": ["rain", "wind"]}`).
- The `t_models` content assertion is mechanical.

**Hints.**

- Lesson §4.1–§4.5 is the rulebook; the `RootModel` era note is §4.5.
- `client.list_tools()` gives you each `Tool.output_schema`; `call_tool` results give you `.structured_content` and `.content`.

---

## Exercise 2 (basic) — The silent opt-out hunt

**Statement.** Six tools below produce **no** structured output (or degraded output) without raising. Identify which rule silences each, then fix the fixable ones.

```python
from mcp.server import MCPServer
from mcp.types import Image, TextContent

mcp = MCPServer("Silent")


class LegacyRow:
    def __init__(self) -> None:
        self.id = "r-1"
        self.qty = 3


@mcp.tool()
def row() -> LegacyRow:
    """A row object (S?)."""
    return LegacyRow()


@mcp.tool()
def tags() -> list:
    """All tags (S?)."""
    return ["alpha", "beta"]


@mcp.tool()
def blob() -> dict:
    """A blob of settings (S?)."""
    return {"theme": "dark"}


@mcp.tool()
def logo() -> Image:
    """The logo (S? — and is it even a problem?)."""
    return Image(path="logo.png")


@mcp.tool()
def mixed() -> list[TextContent]:
    """Text blocks (S? — intended?)."""
    return [TextContent(type="text", text="one"), TextContent(type="text", text="two")]


@mcp.tool()
def maybe() -> "str | None":
    """Sometimes nothing (S? — wrapped or not?)."""
    return None
```

**Requirements.**

1. For each: name the rule (unannotated class / bare container / content-block opt-out / union wrap), whether it is a *defect* or *intended behavior*, and the minimal fix where one applies.
2. Fix `row`, `tags`, and `blob` (annotations/dataclass, `list[str]`, `dict[str, Any]`); leave `logo` and `mixed` as they are with a justification; predict `maybe`'s wire shape and prove it.
3. Re-run everything with `structured_output=True` on one deliberately-broken tool and capture the import-time error verbatim.

**Acceptance criteria.**

- A table: tool → silencing rule → defect-or-intended → fix.
- Post-fix, `row`, `tags`, `blob` all publish `output_schema` and ship `structured_content`.
- `maybe`'s prediction is proven: `str | None` is a union, so it wraps — `{"result": None}` with the schema to match.
- The `structured_output=True` run produces the exact import-time message from the lesson (`... is not serializable for structured output`).

**Hints.**

- Lesson §4.7 is the taxonomy; the media/content-block opt-outs are *protective* (double-shipping media) — that's your justification column.
- `Image(path=...)` needs a real PNG beside the file, or use `Image(data=b"...", format="png")` (lesson 03-03 §4.3).

---

## Exercise 3 (intermediate) — Fail-closed upstream wrapper

**Statement.** Build the lesson's 9.3 pattern for real: a tool wrapping a flaky local "API" (a fixture function), with the annotation as the circuit breaker.

**Requirements.**

1. `fetch_inventory(sku)` — a fixture returning full or degraded payloads depending on a scenario flag (`"ok"`, `"missing_field"`, `"wrong_type"`, `"nan"`).
2. `InventoryLevel` model: `sku: str`, `on_hand: int`, `reserved: int`, `backorder_eta_days: float | None`.
3. `check_inventory(sku)` tool returning `InventoryLevel.model_validate(raw)` — no defensive `if`s in the tool body.
4. Tests per scenario: `ok` ships structured data; `missing_field` and `wrong_type` fail closed (`is_error=True`, sanitized message, `structured_content is None`, field/type name in `caplog`); `nan` (a `float("nan")` in `backorder_eta_days`) — decide from the lesson what happens and assert it (the annotation is `float | None`, so the null must be schema-conformant; verify the call *succeeds* with `None`).

**Acceptance criteria.**

- Four scenario tests, all mechanical; the two failure scenarios assert both the model-facing sanitization and the log-facing detail (two channels, two assertions).
- The `nan` test documents the rule: NaN serializes as `null`; `float | None` makes it conformant — and the lesson's warning about plain `float` is written as a comment.
- A fifth test proves "validation is on the value, not the Python type": return a plain `dict` from a `-> InventoryLevel` tool and assert success.

**Hints.**

- Lesson §4.6 (validation, NaN/infinity) and §9.3; the sanitized message is exactly `Error executing tool check_inventory`.
- For `caplog`, assert on the `pydantic` `ValidationError` text naming the field.

---

## Exercise 4 (intermediate — debugging) — The tool that ships garbage

**Statement.** A teammate's tool "works" — the model happily reads its output — but the consuming dashboard crashes. Diagnose from the observed behavior.

```python
# inventory.py
from mcp.server import MCPServer

mcp = MCPServer("Inventory")


class Level:
    def __init__(self, sku: str, on_hand: int) -> None:
        self.sku = sku
        self.on_hand = on_hand


@mcp.tool()
def check(sku: str) -> Level:
    """Check stock for one SKU."""
    return Level(sku, 12)
```

**Observed behavior:**

- **B1:** The dashboard reads `result.structured_content["on_hand"]` and gets a `TypeError` (subscripting `None`).
- **B2:** The model's answer to "how many do we have?" is `"<inventory.Level object at 0x104c...>"`.
- **B3:** `tools/list` shows `check` with an `inputSchema` but no `outputSchema`.
- **B4:** After the teammate "fixes" it by returning `str(Level(...))` instead, the dashboard still crashes — and now the model reads a Python-ish string. Classify this second failure too.

**Requirements.**

1. Explain all four observations from the silent-opt-out rule (they are one root cause plus one bad fix).
2. Fix it properly: dataclass or annotated class, and a test asserting the dashboard's read path works (`structured_content["on_hand"] == 12`).
3. Add the team-wide guard you'd ship so this class of bug can't recur, and show the error it produces on the *unfixed* code.

**Acceptance criteria.**

- B1–B3 traced to the unannotated-class silent opt-out; B4 classified as "stringly-typed output" (worse: `is_error=False`, no schema, no validation).
- The fix's test asserts both channels: model-facing text is the JSON mirror, application-facing dict has the fields.
- The guard is `structured_output=True` (per tool or as a module convention) with the verbatim import-time error captured.

**Hints.**

- Lesson §4.7's trap paragraph is the entire diagnosis; §11 mistake 1 is the prevention.
- The repr string in B2 is the docs' own example of the failure's signature.

---

## Exercise 5 (advanced — design) — The two-channel reporting tool

**Statement.** Design a `runbook_report` tool whose two channels serve two different consumers with different needs, and defend every field placement.

**Consumers:**

- **The model** must decide whether to page a human (needs a one-line verdict and the top anomaly).
- **The dashboard** renders a table of all checks (needs the full array with statuses and durations).
- **The audit system** stores every result (needs a stable, versioned schema it can validate offline).

**Requirements.**

1. `DESIGN.md`: the output model (fields, types, descriptions — descriptions land in `output_schema`, remember); which fields matter to which consumer; how the model's text mirror serves the verdict case; how the audit system uses `output_schema` for offline validation; and your answer to "should the full table be in the model's channel at all?" (token cost — lesson §13).
2. Implement the tool with a `list[CheckResult]` field inside a `Report` model (nested list-in-model: no wrapper, `$defs` for the item type).
3. Tests: schema shape (nested `$defs`), the two channels' contents, a validation-failure drill (an upstream check result missing `status` fails closed), and a legacy-client assertion for the wrapped shape where applicable.

**Acceptance criteria.**

- The design names the three consumers and maps each to a channel or field.
- The nested-list schema is asserted exactly (`$defs.CheckResult`, `items: {"$ref": ...}`).
- The token-cost question has a concrete answer (e.g. a `summary` field for the model; the full table only in `structured_content` — or an explicit decision to ship both, justified).
- The fail-closed drill reuses Exercise 3's two-channel assertion pattern.

**Hints.**

- The model-in-model case (§4.3) plus list-in-model (`$defs`) is the schema shape; the flattening rule (§4.4) applies only to a *bare* `list[...]` return, not to a list *inside* a model — predict the difference and assert it.
- For the audit story, `output_schema` from `tools/list` is a JSON Schema document — validate a stored result against it offline with `jsonschema` (your Season 02 tooling).

---

## Exercise 6 (advanced) — Era-split integration proof

**Statement.** Prove the SEP-2106 era behavior end to end: the same `RootModel` tool, two clients, two different `structuredContent` shapes — and document the client-side handling each era requires.

**Requirements.**

1. A `top_offenders(n)` tool returning `RootModel[list[Offender]]` (a model with `name`, `score`).
2. Client A: in-process `Client(mcp)` (modern era) — assert `structured_content` is the **bare list**.
3. Client B: `Client(mcp, mode="legacy")` — assert the **wrapped** `{"result": [...]}` shape.
4. `INTEGRATION.md`: the guidance for a client team that must support both eras (detect via `protocol_version`; normalize by unwrapping `result` when present; validate against the era's `output_schema`), plus one paragraph on why the SDK — not your handler — owns the branch.

**Acceptance criteria.**

- Both assertions pass against the *same* running server object — no server-side change between tests.
- The bare-list and wrapped shapes are asserted field-for-field.
- `INTEGRATION.md` cites the lesson's §4.5 rule verbatim ("Legacy clients only accept an object there…") and names the mechanism (dispatcher-era wrapping, per lesson 03-01 §7).

**Hints.**

- `client.protocol_version` distinguishes the eras (`2026-07-28` vs `2025-11-25`) — lesson 03-01 §9.3.
- The wrapped shape's key is exactly `result`, matching the scalar wrapper from §4.1.
