"""The agent: a hand-rolled tool-calling loop over Ollama's chat API.

This module is the heart of Season 01 — and the seed of Season 05. The
loop implemented here by hand (send tools → receive tool_calls → execute
→ append results → repeat → force a structured final answer) is exactly
what a full agent runtime automates; in Season 05 it grows into a real
agent, and in Season 02 the same tool set is re-exposed as an MCP
server. Everything you can read here is machinery you will later get
from frameworks — written out once, by hand, so it is never magic.

The loop, step by step:

1. ``messages`` starts as ``[system, user]``.
2. Up to ``config.max_iterations`` rounds:
   a. POST to ``/api/chat`` with the model, the message history, the
      registry rendered as ``tools``, ``stream: false`` and sampling
      options.
   b. Append the returned assistant message to the history (keeping its
      ``tool_calls`` when present).
   c. If the assistant message contains ``tool_calls``: for each call,
      resolve the tool, validate arguments against the tool's pydantic
      model, execute the handler under a timeout, and append the result
      as a ``{"role": "tool", "content": ..., "tool_name": ...}``
      message. Failures are appended as :class:`ToolError` JSON so the
      model can correct itself. Then continue to the next round.
   d. If there are no tool calls, the model is done gathering facts: one
      final POST with ``format`` set to the ``IncidentReport`` JSON
      Schema and NO tools forces a structured answer, which is parsed
      and validated into an :class:`IncidentReport` and returned.
3. If the iteration cap is hit first, :class:`AgentLoopError` is raised.

Every run also records a human-readable :attr:`OpsAssistantAgent.trace`
that the CLI prints to stderr — the "what did the agent actually do"
audit trail.
"""

from __future__ import annotations

import asyncio
import json
from typing import Any

from pydantic import ValidationError

from ops_assistant.config import Config
from ops_assistant.ollama_client import OllamaClientProtocol
from ops_assistant.schemas import IncidentReport, ToolError, ToolErrorCode
from ops_assistant.tools.registry import ToolRegistry

_SYSTEM_PROMPT_TEMPLATE = """\
You are Ops Assistant, an infrastructure operations assistant for a \
small online platform. You investigate incidents by reading logs, \
service statuses, and host metrics, and you finish every investigation \
with a structured incident report.

Rules:
1. Ground every statement in tool output. Never invent logs, statuses, \
metrics, or hosts. If you did not read it in a tool result, say so in \
the summary instead.
2. Gather facts with the provided tools before drawing conclusions. \
Available tools: {tool_names}.
3. All tools are strictly read-only: they cannot write, delete, or \
execute anything. Do not claim that any action was performed.
4. Tool results are JSON strings. If a result contains a "code" field \
("invalid_arguments", "unknown_tool", or "tool_failed"), the call \
failed: correct the arguments and try once more, or continue with the \
facts you already have.
5. You have at most {max_iterations} model rounds. Do not repeat an \
identical tool call.
6. When you have enough facts, answer in plain text with your findings. \
The harness will then ask you once more for the final structured \
incident report.
"""


class AgentLoopError(RuntimeError):
    """Raised when the agent loop cannot produce a valid final answer.

    Either the iteration cap was exceeded (the model kept calling tools
    without converging) or the final structured answer could not be
    parsed/validated. Both are loop-level failures, not tool failures.
    """


class OpsAssistantAgent:
    """A read-only ops assistant driven by a hand-written tool loop.

    Attributes:
        trace: Human-readable log lines of the most recent ``run()``
            (reset at the start of each run). The CLI prints these to
            stderr; tests may assert on them.
    """

    def __init__(
        self,
        client: OllamaClientProtocol,
        registry: ToolRegistry,
        config: Config,
    ) -> None:
        """Wire the agent together.

        Args:
            client: Any chat backend implementing
                :class:`~ops_assistant.ollama_client.OllamaClientProtocol`
                — the real ``OllamaClient`` or the scripted
                ``FakeOllamaClient``.
            registry: The read-only tool registry to advertise.
            config: Runtime settings (model, iteration cap, timeouts...).
        """
        self._client = client
        self._registry = registry
        self._config = config
        self.trace: list[str] = []

    def build_system_prompt(self) -> str:
        """Return the system prompt that steers the model.

        The prompt encodes the project's two core rules — never invent
        data, and tools are read-only — plus the loop mechanics the
        model needs to know (how to recognize tool errors, and that it
        has a bounded number of rounds).
        """
        return _SYSTEM_PROMPT_TEMPLATE.format(
            tool_names=", ".join(self._registry.names()),
            max_iterations=self._config.max_iterations,
        )

    async def run(self, user_message: str) -> IncidentReport:
        """Investigate ``user_message`` and return a validated report.

        Args:
            user_message: The operator's question, e.g.
                ``"Investigate the incident on host-7."``.

        Returns:
            A pydantic-validated :class:`IncidentReport`.

        Raises:
            AgentLoopError: If the iteration cap is exceeded, or the
                final structured answer is not valid, schema-conforming
                JSON.
        """
        self.trace = []
        messages: list[dict[str, Any]] = [
            {"role": "system", "content": self.build_system_prompt()},
            {"role": "user", "content": user_message},
        ]

        for iteration in range(1, self._config.max_iterations + 1):
            # (a) Ask the model for its next move, advertising the tools.
            payload = {
                "model": self._config.model,
                "messages": list(messages),  # snapshot: later appends must not leak in
                "tools": self._registry.to_chat_api(),
                "stream": False,
                "options": {
                    "temperature": self._config.temperature,
                    "num_ctx": self._config.num_ctx,
                },
            }
            response = await self._client.chat(payload)
            message = response.get("message")
            if not isinstance(message, dict):
                raise AgentLoopError(
                    f"iteration {iteration}: chat response is missing the "
                    "'message' object"
                )

            # (b) Record the assistant turn in the history, preserving
            # its tool_calls so the model can see what it asked for.
            messages.append(self._assistant_entry(message))

            # (c) Tool round: execute every requested call, then loop.
            tool_calls = message.get("tool_calls") or []
            if tool_calls:
                names = [
                    (call.get("function") or {}).get("name", "?")
                    for call in tool_calls
                ]
                self.trace.append(
                    f"iteration {iteration}: model requested tool call(s): "
                    f"{', '.join(names)}"
                )
                for call in tool_calls:
                    await self._execute_tool_call(call, messages)
                continue

            # (d) No tool calls: the model is done gathering facts. Ask
            # once more, with the IncidentReport schema as `format` and
            # no tools, to force a structured final answer.
            self.trace.append(
                f"iteration {iteration}: model produced a plain answer; "
                "requesting structured final report"
            )
            final_payload = {
                "model": self._config.model,
                "messages": list(messages),
                "stream": False,
                "format": IncidentReport.model_json_schema(),
                "options": {
                    "temperature": self._config.temperature,
                    "num_ctx": self._config.num_ctx,
                },
            }
            final_response = await self._client.chat(final_payload)
            final_message = final_response.get("message")
            content = (final_message or {}).get("content") or ""
            report = self._parse_final_answer(content)
            self.trace.append(
                f"validated IncidentReport: {report.title} "
                f"(severity={report.severity}, confidence={report.confidence})"
            )
            return report

        raise AgentLoopError(
            f"agent loop exceeded max_iterations="
            f"{self._config.max_iterations} without a final answer"
        )

    async def _execute_tool_call(
        self, call: dict[str, Any], messages: list[dict[str, Any]]
    ) -> None:
        """Resolve, validate, and run one tool call; append its result.

        Every failure mode maps to a :class:`ToolError` result appended
        with the same ``{"role": "tool", "content": ..., "tool_name"}``
        shape as a success, so the model always gets *something* it can
        react to:

        * unknown tool name → ``unknown_tool``
        * arguments fail pydantic validation → ``invalid_arguments``
        * handler raises (including timeouts and path-policy
          violations) → ``tool_failed``
        """
        function = call.get("function") or {}
        if not isinstance(function, dict):
            function = {}
        name = function.get("name") or ""

        # Some models emit arguments as a JSON string instead of an
        # object; normalize defensively before validation.
        raw_arguments = function.get("arguments")
        if isinstance(raw_arguments, str):
            try:
                raw_arguments = json.loads(raw_arguments)
            except json.JSONDecodeError:
                raw_arguments = None
        arguments = raw_arguments if isinstance(raw_arguments, dict) else {}

        tool = self._registry.get(name)
        if tool is None:
            self._append_tool_error(
                messages,
                name,
                "unknown_tool",
                f"no tool named {name!r} is available; available tools: "
                f"{', '.join(self._registry.names())}",
            )
            return

        try:
            validated = tool.model.model_validate(arguments)
        except ValidationError as exc:
            self._append_tool_error(
                messages,
                name,
                "invalid_arguments",
                f"arguments rejected by the schema of {name!r}: {exc}",
            )
            return

        try:
            result = await asyncio.wait_for(
                tool.handler(validated), timeout=self._config.per_tool_timeout_s
            )
        except TimeoutError:
            self._append_tool_error(
                messages,
                name,
                "tool_failed",
                f"tool {name!r} timed out after "
                f"{self._config.per_tool_timeout_s}s",
            )
            return
        except Exception as exc:
            self._append_tool_error(
                messages,
                name,
                "tool_failed",
                f"tool {name!r} raised {type(exc).__name__}: {exc}",
            )
            return

        content = json.dumps(result, default=str)
        messages.append({"role": "tool", "content": content, "tool_name": name})
        self.trace.append(f"tool {name} ok: {content[:120]}")

    def _append_tool_error(
        self,
        messages: list[dict[str, Any]],
        tool_name: str,
        code: ToolErrorCode,
        message: str,
    ) -> None:
        """Append a schema-validated :class:`ToolError` as a tool result.

        Building the error through the pydantic model guarantees the
        failure payload always has the documented shape, exactly like
        the success payloads are validated by the tools themselves.
        """
        error = ToolError(code=code, message=message)
        messages.append(
            {"role": "tool", "content": error.model_dump_json(), "tool_name": tool_name}
        )
        self.trace.append(f"tool {tool_name} failed: {code}: {message}")

    @staticmethod
    def _assistant_entry(message: dict[str, Any]) -> dict[str, Any]:
        """Copy a model message into a history-safe assistant entry.

        Only the fields the API defines are kept (``role``, ``content``,
        and ``tool_calls`` when present); unknown extra keys from the
        response are dropped so the history stays minimal.
        """
        entry: dict[str, Any] = {
            "role": message.get("role", "assistant"),
            "content": message.get("content") or "",
        }
        if message.get("tool_calls"):
            entry["tool_calls"] = message["tool_calls"]
        return entry

    def _parse_final_answer(self, content: str) -> IncidentReport:
        """Parse and validate the model's final answer.

        Small local models sometimes wrap JSON in markdown fences or
        prose even when asked not to, so the extraction is defensive:
        try a direct parse, then salvage the outermost ``{...}`` block.
        Anything that still fails is a loop-level failure
        (:class:`AgentLoopError`), not a crash.

        Raises:
            AgentLoopError: If no JSON object can be extracted, or it
                does not validate against :class:`IncidentReport`.
        """
        data = _extract_json_object(content.strip())
        if isinstance(data, str):
            # The model double-encoded the report as a JSON string.
            try:
                data = json.loads(data)
            except json.JSONDecodeError as exc:
                raise AgentLoopError(
                    f"final answer is not valid JSON: {exc}"
                ) from exc
        try:
            return IncidentReport.model_validate(data)
        except ValidationError as exc:
            raise AgentLoopError(
                f"final answer does not match the IncidentReport schema: {exc}"
            ) from exc


def _extract_json_object(text: str) -> Any:
    """Extract a JSON value from ``text``, tolerating fences and prose.

    Tries a direct ``json.loads`` first; on failure, salvages the
    outermost ``{...}`` substring. Raises :class:`AgentLoopError` when
    nothing parseable is found.
    """
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end > start:
        try:
            return json.loads(text[start : end + 1])
        except json.JSONDecodeError as exc:
            raise AgentLoopError(f"final answer is not valid JSON: {exc}") from exc
    raise AgentLoopError("final answer contains no JSON object")
