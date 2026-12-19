"""Async clients for the Ollama chat API.

Two classes implement the same tiny interface (:class:`OllamaClientProtocol`):

* :class:`OllamaClient` — talks to a real Ollama server with ``httpx``.
  It is the only class in the project that performs network I/O.
* :class:`FakeOllamaClient` — a scriptable, fully offline stand-in used
  by the test suite and by ``OPS_ASSISTANT_FAKE=1``. It pops canned
  responses in order and records every payload it receives, so tests can
  assert on the exact JSON the agent would have sent to Ollama.

This module is the ONLY place that knows Ollama's HTTP shapes. The
verified API (checked against Ollama's official ``docs/api.md``) used
here is:

* ``POST /api/chat`` with ``{"model", "messages", "tools", "stream":
  false, "format": <optional>, "options": {...}}`` returning
  ``{"message": {"role": "assistant", "content": "...", "tool_calls":
  [{"function": {"name": "...", "arguments": {...}}}]}, "done": true}``.
* Tool results are appended to ``messages`` as
  ``{"role": "tool", "content": "<result string>", "tool_name": "<tool name>"}``.
* ``GET /api/version`` returns ``{"version": "..."}`` — used by the CLI
  as a reachability check before starting the REPL.

Keeping the protocol explicit (instead of duck typing silently) means
the agent loop depends on an *interface*, and any future transport —
the MCP client of Season 02, for example — can slot in behind it.
"""

from __future__ import annotations

import copy
from typing import Any, Mapping, Protocol, Sequence, cast, runtime_checkable

import httpx

from ops_assistant.config import Config

DEFAULT_TIMEOUT_S = 60.0
"""Wall-clock budget for one HTTP request to Ollama (generous: local
models can take tens of seconds on CPU-only machines)."""


@runtime_checkable
class OllamaClientProtocol(Protocol):
    """The minimal interface the agent loop needs from a chat backend.

    Both :class:`OllamaClient` and :class:`FakeOllamaClient` satisfy it.
    ``payload`` is the exact JSON body for ``POST /api/chat``; the return
    value is the exact JSON body of the response.
    """

    async def chat(self, payload: dict[str, Any]) -> dict[str, Any]: ...


class OllamaClient:
    """Real HTTP client for Ollama's chat endpoint.

    Args:
        config: Project config; ``config.ollama_base_url`` is used as the
            HTTP base URL. Defaults to :class:`ops_assistant.config.Config`
            defaults (``http://localhost:11434``).
        transport: Optional ``httpx`` transport override. Production code
            never sets it; tests inject ``httpx.MockTransport`` to verify
            request building without a network.
        timeout: Per-request timeout in seconds (default 60).
    """

    def __init__(
        self,
        config: Config | None = None,
        *,
        transport: httpx.AsyncBaseTransport | None = None,
        timeout: float = DEFAULT_TIMEOUT_S,
    ) -> None:
        self._config = config if config is not None else Config()
        self._transport = transport
        self._timeout = timeout

    def _new_http_client(self) -> httpx.AsyncClient:
        """Create a short-lived ``httpx.AsyncClient`` for one request.

        A fresh client per request keeps the class free of event-loop
        state, so the sync CLI can safely call ``asyncio.run()`` once
        per message without leaking connections across loops.
        """
        return httpx.AsyncClient(
            base_url=self._config.ollama_base_url.rstrip("/"),
            timeout=self._timeout,
            transport=self._transport,
        )

    async def chat(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Send a chat payload to ``POST /api/chat`` and return the response.

        Args:
            payload: The exact JSON body to POST, e.g.
                ``{"model": "llama3.2", "messages": [...], "stream": False}``.

        Returns:
            The parsed response JSON (contains ``"message"`` and ``"done"``).

        Raises:
            httpx.ConnectError: If Ollama is not running at the base URL.
            httpx.HTTPStatusError: If the server answers with an HTTP error.
        """
        async with self._new_http_client() as client:
            response = await client.post("/api/chat", json=payload)
            response.raise_for_status()
            return cast(dict[str, Any], response.json())

    async def version(self) -> str:
        """Return the Ollama server version via ``GET /api/version``.

        Used by the CLI as a pre-flight reachability check. Raises the
        same connection errors as :meth:`chat` when the server is down.
        """
        async with self._new_http_client() as client:
            response = await client.get("/api/version")
            response.raise_for_status()
            data = cast(dict[str, Any], response.json())
            return str(data.get("version", "unknown"))


class FakeOllamaClient:
    """Scripted, offline stand-in for :class:`OllamaClient`.

    Construct it with the list of responses you want ``chat()`` to
    return, in order. Every call to :meth:`chat`:

    1. records a deep copy of the received payload in :attr:`requests`
       (so tests can assert on exact request shapes, and later mutation
       of the caller's dict cannot rewrite history), and
    2. pops and returns the next canned response.

    When the script runs out, the next call raises ``AssertionError`` —
    a deliberately loud failure that means "the code under test made
    more model calls than the test scripted", which is almost always a
    bug in the loop, not in the test.

    The canned-response builders (:meth:`tool_call_response`,
    :meth:`text_response`) emit the exact response shapes documented for
    ``POST /api/chat`` so tests stay realistic.

    Attributes:
        requests: Deep copies of every payload received so far, in order.
    """

    def __init__(
        self, script: Sequence[Mapping[str, Any]] | None = None
    ) -> None:
        self._script: list[dict[str, Any]] = [
            copy.deepcopy(dict(response)) for response in (script or [])
        ]
        self.requests: list[dict[str, Any]] = []

    async def chat(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Record ``payload`` and return the next scripted response.

        Raises:
            AssertionError: If the script is exhausted (more calls than
                scripted responses).
        """
        self.requests.append(copy.deepcopy(payload))
        if not self._script:
            raise AssertionError("FakeOllamaClient script exhausted")
        return copy.deepcopy(self._script.pop(0))

    @staticmethod
    def tool_call_response(
        tool_name: str,
        arguments: Mapping[str, Any],
        content: str = "",
    ) -> dict[str, Any]:
        """Build a canned chat response that requests one tool call.

        Matches the verified response shape::

            {"message": {"role": "assistant", "content": "...",
                         "tool_calls": [{"function": {"name": ...,
                                                       "arguments": {...}}}]},
             "done": true}
        """
        return {
            "model": "fake",
            "created_at": "2026-12-19T00:00:00Z",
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
        """Build a canned chat response with plain text and no tool calls.

        Use this both for intermediate "thinking out loud" turns and for
        the final structured-output turn (pass the ``IncidentReport``
        JSON string as ``content``).
        """
        return {
            "model": "fake",
            "created_at": "2026-12-19T00:00:00Z",
            "message": {"role": "assistant", "content": content},
            "done": True,
        }
