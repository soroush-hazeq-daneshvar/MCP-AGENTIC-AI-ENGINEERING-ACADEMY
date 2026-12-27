"""The reasoner: the agent's only channel to a language model.

Two classes implement one tiny interface (:class:`Reasoner`):

* :class:`ScriptedReasoner` — the Season 01 ``FakeOllamaClient`` pattern,
  promoted to the agent runtime. It pops canned responses from a script
  and records every request it receives. This is the offline test
  substrate of the whole season: every lab and every test in Season 05
  is driven by it, so the assertions are on the *controls* (what
  executed, what was blocked, what was audited) and never on model
  behavior.
* :class:`OllamaReasoner` — the real client: ``POST /api/chat`` over
  ``httpx``. It is the only class in the package that performs network
  I/O, and it is exercised only by the optional live demo.

The verified Ollama shapes (Season 01, re-verified 2026-12-26) this
module speaks:

* Request: ``{model, messages: [{role, content, tool_calls?,
  tool_name?}], tools?: [{type: "function", function: {name,
  description, parameters}}], stream: false, format?: "json" | schema,
  options?: {temperature, seed, num_ctx, num_predict}}``.
* Response: ``{message: {role: "assistant", content, tool_calls?:
  [{function: {name, arguments}}]}, done: true, prompt_eval_count,
  eval_count, eval_duration}``.
* Tool results re-enter the history as
  ``{"role": "tool", "content": "<result>", "tool_name": "<name>"}``.

Like Season 01, the interface is deliberately the *raw payload dict*:
the reasoner is a transport, and the runtime (``runtime.py``) owns the
loop policy. Keeping the protocol explicit means any future backend
slots in behind :class:`Reasoner` without touching the loop.
"""

from __future__ import annotations

import copy
from collections.abc import Mapping, Sequence
from typing import Any, Callable, Protocol, runtime_checkable

import httpx

DEFAULT_TIMEOUT_S = 120.0
"""Wall-clock budget for one HTTP request to Ollama (generous: local
models can take tens of seconds on CPU-only machines)."""


@runtime_checkable
class Reasoner(Protocol):
    """The minimal interface the agent runtime needs from a model backend.

    ``payload`` is the exact JSON body for ``POST /api/chat``; the return
    value is the exact JSON body of the response. Both
    :class:`ScriptedReasoner` and :class:`OllamaReasoner` satisfy it.
    """

    async def chat(self, payload: Mapping[str, Any]) -> dict[str, Any]: ...


class ScriptedReasoner:
    """The offline model: pops canned responses, records every request.

    This is the ``FakeOllamaClient`` pattern of the Season 01 project,
    promoted to the Season 05 runtime. Construct it with the list of
    responses you want ``chat()`` to return, in order. Every call:

    1. records a deep copy of the received payload in :attr:`requests`
       (so tests can assert on the exact request shapes, and later
       mutation of the caller's dict cannot rewrite history), and
    2. pops and returns the next canned response.

    When the script runs out, the next call raises ``AssertionError`` —
    a deliberately loud failure meaning "the code under test made more
    model calls than the test scripted", which is almost always a bug
    in the loop, not in the test.

    Attributes:
        requests: Deep copies of every payload received so far, in order.
    """

    def __init__(
        self,
        script: Sequence[Mapping[str, Any]] | None = None,
        *,
        after_response: Callable[[int, dict[str, Any]], None] | None = None,
    ) -> None:
        """Args:
        script: The canned responses, in call order.
        after_response: Optional hook invoked as ``after_response(index,
            response)`` after each pop (0-based). Tests use it to fire
            side effects mid-run — e.g. requesting a human stop after
            the first model turn — without subclassing.
        """
        self._script: list[dict[str, Any]] = [
            copy.deepcopy(dict(response)) for response in (script or [])
        ]
        self._after_response = after_response
        self.requests: list[dict[str, Any]] = []

    async def chat(self, payload: Mapping[str, Any]) -> dict[str, Any]:
        """Record ``payload`` and return the next scripted response.

        Raises:
            AssertionError: If the script is exhausted (more calls than
                scripted responses).
        """
        self.requests.append(copy.deepcopy(dict(payload)))
        if not self._script:
            raise AssertionError("ScriptedReasoner script exhausted")
        response = copy.deepcopy(self._script.pop(0))
        if self._after_response is not None:
            self._after_response(len(self.requests) - 1, response)
        return response

    # ------------------------------------------------------------------
    # Canned-response builders — the verified response shapes of
    # POST /api/chat, as builder helpers so tests stay realistic.
    # ------------------------------------------------------------------

    @staticmethod
    def tool_call_response(
        tool_name: str,
        arguments: Mapping[str, Any],
        content: str = "",
    ) -> dict[str, Any]:
        """Build a canned response that requests one tool call.

        Matches the verified shape::

            {"message": {"role": "assistant", "content": "...",
                         "tool_calls": [{"function": {"name": ...,
                                                       "arguments": {...}}}]},
             "done": true}
        """
        return {
            "model": "scripted",
            "created_at": "2026-12-26T00:00:00Z",
            "message": {
                "role": "assistant",
                "content": content,
                "tool_calls": [
                    {"function": {"name": tool_name, "arguments": dict(arguments)}}
                ],
            },
            "done": True,
        }

    @staticmethod
    def text_response(content: str) -> dict[str, Any]:
        """Build a canned response of plain text with no tool calls.

        Use this both for intermediate "thinking out loud" turns and for
        the final structured-output turn (pass the report JSON string
        as ``content``).
        """
        return {
            "model": "scripted",
            "created_at": "2026-12-26T00:00:00Z",
            "message": {"role": "assistant", "content": content},
            "done": True,
        }


class OllamaError(RuntimeError):
    """Raised when Ollama answers with an HTTP error status.

    A 404 means the model is not pulled; a 500 is a server fault. The
    runtime maps any of these to a protocol-level failure — it is never
    fed to the model as a tool result (the 01-14 failure classes).
    """


class OllamaReasoner:
    """Real HTTP client for Ollama's chat endpoint.

    Args:
        base_url: The Ollama base URL (default the well-known local
            address ``http://localhost:11434``).
        transport: Optional ``httpx`` transport override. Production
            code never sets it; the offline test for this class injects
            ``httpx.MockTransport`` so the request *building* is
            verified without a network.
        timeout: Per-request timeout in seconds (default 120).
    """

    def __init__(
        self,
        *,
        base_url: str = "http://localhost:11434",
        transport: httpx.AsyncBaseTransport | None = None,
        timeout: float = DEFAULT_TIMEOUT_S,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._transport = transport
        self._timeout = timeout

    def _new_http_client(self) -> httpx.AsyncClient:
        """Create a short-lived ``httpx.AsyncClient`` for one request.

        A fresh client per request keeps the class free of event-loop
        state, so the sync CLI can safely call ``asyncio.run()`` once
        per run without leaking connections across loops.
        """
        return httpx.AsyncClient(
            base_url=self._base_url,
            timeout=self._timeout,
            transport=self._transport,
        )

    async def chat(self, payload: Mapping[str, Any]) -> dict[str, Any]:
        """POST ``payload`` to ``/api/chat`` and return the response JSON.

        Args:
            payload: The exact JSON body to POST — the runtime builds it
                (``model``, ``messages``, ``tools``, ``stream: false``,
                optionally ``format`` and ``options``).

        Returns:
            The parsed response JSON (``message``, ``done``, stats).

        Raises:
            OllamaError: If Ollama answers with an HTTP error status.
            httpx.ConnectError: If Ollama is not running at the base URL.
        """
        async with self._new_http_client() as client:
            response = await client.post("/api/chat", json=dict(payload))
            if response.status_code >= 400:
                raise OllamaError(
                    f"Ollama answered {response.status_code} for /api/chat: "
                    f"{response.text[:200]}"
                )
            return dict(response.json())

    async def version(self) -> str:
        """Return the Ollama server version via ``GET /api/version``.

        Used by the CLI as a pre-flight reachability check before a live
        run (the Season 01 discipline: fail fast, with a readable
        error, before the loop starts).
        """
        async with self._new_http_client() as client:
            response = await client.get("/api/version")
            if response.status_code >= 400:
                raise OllamaError(
                    f"Ollama answered {response.status_code} for /api/version"
                )
            data = response.json()
            return str(data.get("version", "unknown"))
