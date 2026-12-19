"""The tool registry: the bridge between the agent loop and the tools.

A :class:`Tool` bundles everything the loop needs to advertise and run
one capability:

* a ``name`` and ``description`` the model sees,
* a JSON Schema for the arguments (``parameters``), generated from the
  tool's pydantic argument model so the schema can never drift from the
  validation code,
* the async ``handler`` that executes the tool, and
* the pydantic ``model`` used to validate arguments before the handler
  ever runs.

READ-ONLY CONVENTION (enforced, not just documented)
-----------------------------------------------------
Season 01 of the academy has a hard design rule: **no tool may write,
delete, or execute anything.** The registry enforces it structurally:

* :class:`Tool` carries a ``read_only`` flag and :meth:`ToolRegistry.register`
  refuses to register a tool that does not declare itself read-only.
* The builtin tools enforce it at the OS level: files are only ever
  opened for reading, and SQLite is opened with ``mode=ro`` so the
  database cannot be modified even by accident.

Write operations arrive in a later season, behind explicit permission
gates — that is the whole point of this rule: read-only first, then
*consented* writes.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Awaitable, Callable

from pydantic import BaseModel


class ToolInputError(ValueError):
    """Raised by a tool handler when schema-valid arguments are unusable.

    Example: a ``path`` argument that parses fine as a string but points
    outside the sample data directory. The agent loop surfaces this to
    the model as a ``tool_failed`` tool result with the message attached.
    """


def _strip_titles(node: Any) -> Any:
    """Recursively remove ``title`` keys from a JSON Schema node.

    pydantic adds a human-oriented ``title`` to every object and
    property (``"title": "LogArgs"``, ``"title": "Path"``). Local models
    pay per token for the schema, and titles add no constraint
    information, so they are stripped. ``description`` keys are kept —
    they are the model-facing documentation.
    """
    if isinstance(node, dict):
        return {
            key: _strip_titles(value)
            for key, value in node.items()
            if key != "title"
        }
    if isinstance(node, list):
        return [_strip_titles(item) for item in node]
    return node


def schema_for_model(model: type[BaseModel]) -> dict[str, Any]:
    """Build the JSON Schema for a tool's argument model.

    Args:
        model: The pydantic model class describing the tool's arguments.

    Returns:
        A plain-dict JSON Schema of ``{"type": "object", ...}`` with
        pydantic's ``title`` noise removed.
    """
    return _strip_titles(model.model_json_schema())


@dataclass(frozen=True)
class Tool:
    """One registered, read-only capability.

    Attributes:
        name: The name the model calls the tool by.
        description: What the tool does, in one or two sentences. This is
            the model's primary signal for *when* to call the tool.
        parameters: JSON Schema for the arguments (an object schema),
            generated from ``model`` via :func:`schema_for_model`.
        handler: Async callable invoked with ONE positional argument: the
            validated pydantic argument model instance. It must return a
            JSON-serializable dict.
        model: The pydantic model used to validate raw arguments before
            the handler runs.
        read_only: Must be True. The registry rejects anything else.
    """

    name: str
    description: str
    parameters: dict[str, Any]
    handler: Callable[..., Awaitable[Any]]
    model: type[BaseModel]
    read_only: bool = True

    @classmethod
    def from_model(
        cls,
        name: str,
        description: str,
        handler: Callable[..., Awaitable[Any]],
        model: type[BaseModel],
    ) -> Tool:
        """Create a tool, deriving its JSON Schema from ``model``.

        Deriving (rather than hand-writing) the schema guarantees the
        advertised schema and the runtime validation can never disagree.
        """
        return cls(
            name=name,
            description=description,
            parameters=schema_for_model(model),
            handler=handler,
            model=model,
        )


class ToolRegistry:
    """Ordered collection of tools, keyed by name.

    The registry is deliberately dumb: it holds tools, hands them out,
    and renders them in Ollama's wire format. All execution, validation,
    and error handling live in the agent loop.
    """

    def __init__(self) -> None:
        self._tools: dict[str, Tool] = {}

    def register(self, tool: Tool) -> None:
        """Add a tool. Registration order is preserved.

        Raises:
            ValueError: If the tool is not read-only, or the name is
                already registered (a duplicate name would make the
                model's tool choice ambiguous).
        """
        if not tool.read_only:
            raise ValueError(
                f"tool {tool.name!r} is not read-only; Season 01 only "
                "registers read-only tools (writes come in a later "
                "season, behind permission gates)"
            )
        if tool.name in self._tools:
            raise ValueError(f"tool {tool.name!r} is already registered")
        self._tools[tool.name] = tool

    def get(self, name: str) -> Tool | None:
        """Return the tool registered under ``name``, or ``None``."""
        return self._tools.get(name)

    def names(self) -> list[str]:
        """Registered tool names, in registration order."""
        return list(self._tools)

    def __contains__(self, name: object) -> bool:
        return name in self._tools

    def __len__(self) -> int:
        return len(self._tools)

    def to_chat_api(self) -> list[dict[str, Any]]:
        """Render the registry in Ollama's exact ``tools`` payload shape.

        Returns:
            The list to send as the ``"tools"`` field of
            ``POST /api/chat``::

                [{"type": "function",
                  "function": {"name": ..., "description": ...,
                               "parameters": {JSON Schema object}}}]
        """
        return [
            {
                "type": "function",
                "function": {
                    "name": tool.name,
                    "description": tool.description,
                    "parameters": tool.parameters,
                },
            }
            for tool in self._tools.values()
        ]
