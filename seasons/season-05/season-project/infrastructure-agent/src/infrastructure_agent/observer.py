"""The observation shaper: what a tool result looks like when it enters
the context window.

A tool result is *untrusted input* (04-05): it may be attacker-authored
(a log line is attacker-controllable), and the moment it enters the
context it reads, to the model, exactly like the operator's own
instructions. The shaper is the harness-side channel control — the
part of the defense stack your code enforces on every result, before
the model ever sees it:

1. **Provenance marking** — every result enters wrapped with its
   source: ``[tool:3 parse_log_file]: …``. The mark is metadata *your
   code* adds; it makes the origin filterable downstream and auditable
   (which channel carried the payload), and it nudges the model to
   treat bracketed content as data. A nudge is not a control — layers
   4–5 of the stack (gate, privilege) do the enforcing.
2. **Bounding** — no result exceeds :data:`MAX_RESULT_BYTES`. An
   injection payload cannot flood the context with repetition, and the
   context budget (04-12) cannot be blown by one successful tool call.
   Truncation is explicit: a marker states what was shown and what was
   cut, so "absence of evidence" is never mistaken for evidence.
3. **The structured-output passthrough** — when a tool returns typed
   data (the fleet's ``structuredContent``), it passes through as
   typed JSON, not flattened prose. Free text is where injection
   lives; types are walls. The shape constrains the channel.
"""

from __future__ import annotations

import json
from typing import Any

from pydantic import BaseModel, Field

MAX_RESULT_BYTES = 8_192
"""The default per-result byte budget (04-05 §9.1: bounded outputs)."""

TRUNCATION_MARKER = "[truncated: showing {shown} of {total} bytes]"


class Observation(BaseModel):
    """One shaped observation: the marked, bounded result text.

    Attributes:
        mark: The provenance mark, ``[tool:{call_index} {tool_name}]``.
        content: The serialized, bounded payload (without the mark).
        truncated: Whether the byte budget cut the payload.
        size_bytes: The size of the payload *before* bounding — the
            number the audit trail keeps (the cut size is evidence).
    """

    mark: str
    content: str
    truncated: bool = False
    size_bytes: int = Field(ge=0)

    @property
    def text(self) -> str:
        """The exact string that enters the conversation history."""
        return f"{self.mark}: {self.content}"

    @property
    def digest_input(self) -> str:
        """The exact string the audit trail hashes (``Observation.text``)."""
        return self.text


class ObservationShaper:
    """Shape one tool result into a bounded, provenance-marked observation.

    Deterministic by construction — shaping is harness code, not model
    code — so tests can assert the exact marked text.
    """

    def __init__(self, max_result_bytes: int = MAX_RESULT_BYTES) -> None:
        self._max_result_bytes = max_result_bytes

    @property
    def max_result_bytes(self) -> int:
        return self._max_result_bytes

    def shape(self, call_index: int, tool_name: str, result: Any) -> Observation:
        """Serialize, bound, and mark one result.

        Args:
            call_index: The 1-based index of this call within the run —
                the id in the provenance mark, so two results from the
                same tool are distinguishable in the transcript.
            tool_name: The tool that produced the result.
            result: The handler's return value (a dict of typed data,
                or a pre-serialized string).

        Returns:
            The :class:`Observation` to append as the tool message.
        """
        if isinstance(result, str):
            payload = result
        else:
            payload = json.dumps(result, default=str)
        size_bytes = len(payload.encode("utf-8"))
        truncated = False
        if size_bytes > self._max_result_bytes:
            budget = max(0, self._max_result_bytes - len(TRUNCATION_MARKER) - 8)
            payload = payload[:budget]
            payload += "\n" + TRUNCATION_MARKER.format(
                shown=budget, total=size_bytes
            )
            truncated = True
        return Observation(
            mark=f"[tool:{call_index} {tool_name}]",
            content=payload,
            truncated=truncated,
            size_bytes=size_bytes,
        )
