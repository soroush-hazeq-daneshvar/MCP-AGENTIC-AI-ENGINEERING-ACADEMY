"""Tests for the hand-rolled tool-calling loop in ``ops_assistant.agent``.

The loop is driven entirely by a scripted :class:`FakeOllamaClient`, so
these tests are deterministic and fully offline. They assert BOTH
sides of the contract:

* what the loop RETURNS (a pydantic-validated :class:`IncidentReport`), and
* what the loop SENDS (the exact payloads recorded in
  ``fake.requests``: tools advertised, tool results appended with the
  right ``tool_name``, final structured-output call with ``format`` and
  no tools).

Async entry points are called with ``asyncio.run`` from sync tests; the
project deliberately does not depend on pytest-asyncio.
"""

from __future__ import annotations

import asyncio
import json
from pathlib import Path

import pytest

from ops_assistant.agent import AgentLoopError, OpsAssistantAgent
from ops_assistant.config import Config
from ops_assistant.ollama_client import FakeOllamaClient
from ops_assistant.schemas import IncidentReport
from ops_assistant.tools import ToolRegistry, make_builtin_tools
from tests import HOST_7_DISK_METRIC, build_sample_data_dir

FINAL_REPORT = {
    "title": "payment-service failure with host-7 disk saturation",
    "severity": "high",
    "affected_services": ["payment-service", "api-gateway"],
    "summary": "payment-service is failed; host-7 disk is at 96.4 percent.",
    "recommended_action": "Restart payment-service; free disk on host-7.",
    "confidence": 0.8,
}

TOOL_NAMES = ["parse_log_file", "get_service_status", "host_metrics"]


@pytest.fixture()
def data_dir(tmp_path: Path) -> Path:
    return build_sample_data_dir(tmp_path)


@pytest.fixture()
def registry(data_dir: Path) -> ToolRegistry:
    registry = ToolRegistry()
    for tool in make_builtin_tools(data_dir):
        registry.register(tool)
    return registry


def make_agent(
    script: list[dict], registry: ToolRegistry, config: Config | None = None
) -> tuple[OpsAssistantAgent, FakeOllamaClient]:
    """Build an agent backed by a freshly scripted fake client."""
    fake = FakeOllamaClient(script)
    agent = OpsAssistantAgent(
        client=fake, registry=registry, config=config or Config()
    )
    return agent, fake


# --- The happy path: two tool rounds, then a structured final answer ------


def test_run_returns_validated_report_and_sends_correct_payloads(
    registry: ToolRegistry,
) -> None:
    agent, fake = make_agent(
        [
            FakeOllamaClient.tool_call_response("get_service_status", {}),
            FakeOllamaClient.tool_call_response(
                "host_metrics", {"host": "host-7", "metric": "disk"}
            ),
            FakeOllamaClient.text_response(
                "I have the facts; filing the report."
            ),
            FakeOllamaClient.text_response(json.dumps(FINAL_REPORT)),
        ],
        registry,
    )

    report = asyncio.run(agent.run("Investigate the incident on host-7."))

    # The return value is a validated model, not a raw dict.
    assert isinstance(report, IncidentReport)
    assert report.title == FINAL_REPORT["title"]
    assert report.severity == "high"
    assert report.affected_services == ["payment-service", "api-gateway"]
    assert report.confidence == 0.8
    assert any("get_service_status" in line for line in agent.trace)

    # 3 model rounds + 1 final structured round = 4 recorded requests.
    assert len(fake.requests) == 4

    # --- request 1: system + user, tools advertised ------------------
    first = fake.requests[0]
    assert first["model"] == "llama3.2"
    assert first["stream"] is False
    assert first["options"] == {"temperature": 0.2, "num_ctx": 4096}
    assert [t["function"]["name"] for t in first["tools"]] == TOOL_NAMES
    for entry in first["tools"]:
        assert set(entry) == {"type", "function"}
        assert entry["type"] == "function"
    assert [m["role"] for m in first["messages"]] == ["system", "user"]
    assert "read-only" in first["messages"][0]["content"]
    assert first["messages"][1]["content"] == "Investigate the incident on host-7."

    # --- request 2: assistant tool_call + tool result ----------------
    second = fake.requests[1]
    assert [m["role"] for m in second["messages"]] == [
        "system",
        "user",
        "assistant",
        "tool",
    ]
    assistant = second["messages"][2]
    assert assistant["tool_calls"][0]["function"]["name"] == "get_service_status"
    tool_result = second["messages"][3]
    assert tool_result["tool_name"] == "get_service_status"
    services = json.loads(tool_result["content"])
    assert {s["name"] for s in services["services"]} == {
        "api-gateway",
        "payment-service",
    }
    assert [s["name"] for s in services["services"] if s["state"] == "failed"] == [
        "payment-service"
    ]

    # --- request 3: both tool results present, in order --------------
    third = fake.requests[2]
    tool_messages = [m for m in third["messages"] if m["role"] == "tool"]
    assert [m["tool_name"] for m in tool_messages] == [
        "get_service_status",
        "host_metrics",
    ]
    metrics = json.loads(tool_messages[1]["content"])
    assert metrics["metrics"] == [HOST_7_DISK_METRIC]

    # --- request 4: structured output, schema as format, NO tools ----
    final = fake.requests[3]
    assert "tools" not in final
    assert final["format"] == IncidentReport.model_json_schema()
    assert final["stream"] is False
    assert [m["role"] for m in final["messages"]] == [
        "system",
        "user",
        "assistant",
        "tool",
        "assistant",
        "tool",
        "assistant",
    ]
    assert final["messages"][-1]["content"] == "I have the facts; filing the report."


def test_final_answer_wrapped_in_markdown_fence_is_salvaged(
    registry: ToolRegistry,
) -> None:
    """Small models sometimes add fences; the parser tolerates them."""
    fenced = "```json\n" + json.dumps(FINAL_REPORT, indent=2) + "\n```"
    agent, _ = make_agent(
        [
            FakeOllamaClient.text_response("Here is my report."),
            FakeOllamaClient.text_response(fenced),
        ],
        registry,
    )
    report = asyncio.run(agent.run("investigate"))
    assert report.title == FINAL_REPORT["title"]


# --- Failure modes --------------------------------------------------------


def test_max_iterations_exceeded_raises_agent_loop_error(
    registry: ToolRegistry,
) -> None:
    """A model that never stops calling tools is stopped by the cap."""
    script = [
        FakeOllamaClient.tool_call_response("get_service_status", {})
        for _ in range(3)
    ]
    agent, fake = make_agent(script, registry, Config(max_iterations=3))
    with pytest.raises(AgentLoopError, match="max_iterations"):
        asyncio.run(agent.run("keep calling tools forever"))
    # exactly one request per allowed iteration, then the loop stopped
    assert len(fake.requests) == 3


def test_invalid_arguments_append_invalid_arguments_tool_result(
    registry: ToolRegistry,
) -> None:
    """Arguments that fail pydantic validation become a tool result the
    model can learn from — not an exception."""
    agent, fake = make_agent(
        [
            FakeOllamaClient.tool_call_response(
                "host_metrics", {"host": 123, "metric": "gpu-load"}
            ),
            FakeOllamaClient.text_response(
                "The arguments were rejected; proceeding with what I have."
            ),
            FakeOllamaClient.text_response(json.dumps(FINAL_REPORT)),
        ],
        registry,
    )
    report = asyncio.run(agent.run("check host-7"))
    assert report.title == FINAL_REPORT["title"]

    tool_messages = [
        m for m in fake.requests[1]["messages"] if m["role"] == "tool"
    ]
    assert len(tool_messages) == 1
    assert tool_messages[0]["tool_name"] == "host_metrics"
    error = json.loads(tool_messages[0]["content"])
    assert error["code"] == "invalid_arguments"
    assert "schema" in error["message"]


def test_unknown_tool_appends_unknown_tool_result(
    registry: ToolRegistry,
) -> None:
    agent, fake = make_agent(
        [
            FakeOllamaClient.tool_call_response("deploy_hotfix", {}),
            FakeOllamaClient.text_response(
                "No such tool; filing the report with the facts I have."
            ),
            FakeOllamaClient.text_response(json.dumps(FINAL_REPORT)),
        ],
        registry,
    )
    report = asyncio.run(agent.run("deploy a fix"))
    assert report.severity == "high"

    tool_messages = [
        m for m in fake.requests[1]["messages"] if m["role"] == "tool"
    ]
    assert tool_messages[0]["tool_name"] == "deploy_hotfix"
    error = json.loads(tool_messages[0]["content"])
    assert error["code"] == "unknown_tool"
    assert "deploy_hotfix" in error["message"]
    assert "parse_log_file" in error["message"]  # lists what IS available


def test_handler_exception_appends_tool_failed_result(tmp_path: Path) -> None:
    """A raising handler (here: missing metrics database) becomes a
    ``tool_failed`` tool result and the run still completes."""
    registry = ToolRegistry()
    for tool in make_builtin_tools(tmp_path):  # empty dir: no metrics.db
        registry.register(tool)

    agent, fake = make_agent(
        [
            FakeOllamaClient.tool_call_response(
                "host_metrics", {"host": "host-7"}
            ),
            FakeOllamaClient.text_response(
                "The metrics tool failed; filing what I have."
            ),
            FakeOllamaClient.text_response(json.dumps(FINAL_REPORT)),
        ],
        registry,
    )
    report = asyncio.run(agent.run("check host-7"))
    assert report.confidence == 0.8

    tool_messages = [
        m for m in fake.requests[1]["messages"] if m["role"] == "tool"
    ]
    error = json.loads(tool_messages[0]["content"])
    assert error["code"] == "tool_failed"
    assert "metrics database not found" in error["message"]


def test_unparseable_final_answer_raises_agent_loop_error(
    registry: ToolRegistry,
) -> None:
    agent, _ = make_agent(
        [
            FakeOllamaClient.text_response("I cannot answer yet."),
            FakeOllamaClient.text_response("definitely not json"),
        ],
        registry,
    )
    with pytest.raises(AgentLoopError, match="JSON"):
        asyncio.run(agent.run("investigate"))


def test_response_without_message_object_raises_agent_loop_error(
    registry: ToolRegistry,
) -> None:
    agent, _ = make_agent([{"done": True}], registry)
    with pytest.raises(AgentLoopError, match="message"):
        asyncio.run(agent.run("investigate"))
