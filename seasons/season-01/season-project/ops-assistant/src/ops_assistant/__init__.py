"""Ops Assistant — the Season 01 project of the MCP & Agentic AI Engineering Academy.

A local, read-only CLI ops assistant: Ollama for the model, pydantic v2
for schemas and validation, httpx for transport, and a hand-rolled
tool-calling loop. No agent frameworks and no MCP SDKs — those arrive in
Season 02+.

The public surface used by the CLI and the tests is re-exported here for
convenience::

    from ops_assistant import Config, FakeOllamaClient, IncidentReport, ...
"""

from __future__ import annotations

from ops_assistant.config import Config
from ops_assistant.schemas import (
    HostMetric,
    IncidentReport,
    LogEntry,
    ServiceStatus,
    ToolError,
)
from ops_assistant.ollama_client import (
    FakeOllamaClient,
    OllamaClient,
    OllamaClientProtocol,
)
from ops_assistant.tools import (
    Tool,
    ToolInputError,
    ToolRegistry,
    make_builtin_tools,
)
from ops_assistant.agent import AgentLoopError, OpsAssistantAgent

__version__ = "0.1.0"

__all__ = [
    "AgentLoopError",
    "Config",
    "FakeOllamaClient",
    "HostMetric",
    "IncidentReport",
    "LogEntry",
    "OpsAssistantAgent",
    "OllamaClient",
    "OllamaClientProtocol",
    "ServiceStatus",
    "Tool",
    "ToolError",
    "ToolInputError",
    "ToolRegistry",
    "make_builtin_tools",
]
