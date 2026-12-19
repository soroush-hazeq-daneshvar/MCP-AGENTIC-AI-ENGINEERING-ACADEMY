"""Command-line interface: an interactive REPL for the Ops Assistant.

Usage::

    ops-assistant                 # interactive REPL
    ops-assistant -m "investigate the incident on host-7"
    OPS_ASSISTANT_FAKE=1 ops-assistant   # offline demo, no Ollama needed

 stdout / stderr contract: stdout carries ONLY the incident report JSON
(one JSON document per question, ``json.dumps(..., indent=2)``), so it
can be piped into ``jq``; everything else (banner, trace, errors,
prompts) goes to stderr.

Exit codes: ``0`` success, ``1`` configuration or loop error, ``2``
Ollama unreachable (with instructions printed on how to start it).
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
from pathlib import Path
from typing import Any

import httpx

from ops_assistant import __version__
from ops_assistant.agent import AgentLoopError, OpsAssistantAgent
from ops_assistant.config import Config
from ops_assistant.ollama_client import (
    FakeOllamaClient,
    OllamaClient,
    OllamaClientProtocol,
)
from ops_assistant.tools import ToolRegistry, make_builtin_tools
from ops_assistant.tools.builtin import default_data_dir

EXIT_OK = 0
EXIT_ERROR = 1
EXIT_UNREACHABLE = 2

REPL_EXIT_COMMANDS = {"exit", "quit", ":q"}


def _build_parser() -> argparse.ArgumentParser:
    """Build the argparse parser."""
    parser = argparse.ArgumentParser(
        prog="ops-assistant",
        description=(
            "A read-only infrastructure ops assistant backed by a local "
            "Ollama model, with structured outputs and a hand-rolled "
            "tool-calling loop."
        ),
    )
    parser.add_argument(
        "-m",
        "--message",
        help=(
            "One-shot mode: investigate MESSAGE and exit "
            "(skips the interactive REPL)."
        ),
    )
    parser.add_argument(
        "--data-dir",
        help=(
            "Sample data directory "
            "(default: $OPS_ASSISTANT_DATA_DIR or <project>/sample_data)."
        ),
    )
    parser.add_argument(
        "--version", action="version", version=f"%(prog)s {__version__}"
    )
    return parser


def _demo_script() -> list[dict[str, Any]]:
    """Canned responses for the offline demo (``OPS_ASSISTANT_FAKE=1``).

    The fake replaces the MODEL, not the tools: the scripted tool calls
    still execute the real read-only tools against the sample data, so
    the offline demo exercises the whole loop — request building, tool
    execution, tool-result plumbing, and structured-output validation —
    without a running Ollama.
    """
    report = {
        "title": "payment-service failure with host-7 disk saturation",
        "severity": "high",
        "affected_services": ["payment-service", "api-gateway"],
        "summary": (
            "payment-service is failed; api-gateway logs show repeated "
            "connection-refused errors; host-7 disk usage is 96.4 percent, "
            "matching the degradation window."
        ),
        "recommended_action": (
            "Restart payment-service, then free disk space on host-7 "
            "(96.4 percent used) before it fills completely."
        ),
        "confidence": 0.9,
    }
    return [
        FakeOllamaClient.tool_call_response("get_service_status", {}),
        FakeOllamaClient.tool_call_response(
            "host_metrics", {"host": "host-7", "metric": "disk"}
        ),
        FakeOllamaClient.text_response(
            "I have the service statuses and the host-7 metrics; "
            "filing the incident report."
        ),
        FakeOllamaClient.text_response(json.dumps(report, indent=2)),
    ]


def _make_client(config: Config) -> OllamaClientProtocol:
    """Return a live or fake chat backend according to the environment."""
    if os.environ.get("OPS_ASSISTANT_FAKE", "") == "1":
        return FakeOllamaClient(_demo_script())
    return OllamaClient(config)


def _check_reachable(config: Config) -> int:
    """Pre-flight: verify Ollama answers ``GET /api/version``.

    Returns:
        ``EXIT_OK`` when reachable, ``EXIT_UNREACHABLE`` after printing
        friendly instructions otherwise.
    """
    client = OllamaClient(config)
    try:
        version = asyncio.run(client.version())
    except httpx.HTTPError as exc:
        print(
            f"error: cannot reach Ollama at {config.ollama_base_url} ({exc})",
            file=sys.stderr,
        )
        print("Start Ollama, then pull the default model:", file=sys.stderr)
        print(
            "    ollama serve           # in another terminal, or start the "
            "desktop app",
            file=sys.stderr,
        )
        print(
            "    ollama pull llama3.2   # about 2 GB, one-time download",
            file=sys.stderr,
        )
        print(
            "Tip: OPS_ASSISTANT_FAKE=1 runs the offline demo without Ollama.",
            file=sys.stderr,
        )
        return EXIT_UNREACHABLE
    print(
        f"Ollama reachable (version {version}); model: {config.model}",
        file=sys.stderr,
    )
    return EXIT_OK


def _warn_if_data_missing(data_dir: Path) -> None:
    """Warn (once, on stderr) when the sample data has not been generated."""
    if not (data_dir / "services.json").is_file():
        print(
            f"warning: sample data not found in {data_dir}; "
            "run `make data` to generate it",
            file=sys.stderr,
        )


def _print_banner(
    config: Config, data_dir: Path, registry: ToolRegistry, fake_mode: bool
) -> None:
    """Print the startup banner (to stderr — stdout stays report-only)."""
    mode = (
        "offline demo (OPS_ASSISTANT_FAKE=1)"
        if fake_mode
        else f"live Ollama at {config.ollama_base_url}"
    )
    print(
        f"ops-assistant {__version__} — read-only ops assistant, "
        "local model, no agent framework",
        file=sys.stderr,
    )
    print(f"  mode:     {mode}", file=sys.stderr)
    print(f"  model:    {config.model}", file=sys.stderr)
    print(f"  data dir: {data_dir}", file=sys.stderr)
    print(f"  tools:    {', '.join(registry.names())}", file=sys.stderr)
    print(
        "stdout carries only the report JSON; the trace goes to stderr.",
        file=sys.stderr,
    )
    print(
        "Ask a question (e.g. 'investigate the incident on host-7'), "
        "or type 'exit'.",
        file=sys.stderr,
    )


def _handle_message(
    config: Config, registry: ToolRegistry, text: str
) -> int:
    """Run one investigation and print the report.

    A fresh client is built per message: the offline demo's scripted
    responses are single-shot, and the real client holds no state worth
    keeping anyway.
    """
    client = _make_client(config)
    agent = OpsAssistantAgent(client=client, registry=registry, config=config)
    try:
        report = asyncio.run(agent.run(text))
    except AgentLoopError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return EXIT_ERROR
    for line in agent.trace:
        print(f"[trace] {line}", file=sys.stderr)
    print(json.dumps(report.model_dump(mode="json"), indent=2))
    return EXIT_OK


def main(argv: list[str] | None = None) -> int:
    """CLI entry point (console script and ``python -m ops_assistant.cli``).

    Returns:
        Process exit code: 0 success, 1 error, 2 Ollama unreachable.
    """
    args = _build_parser().parse_args(argv)

    try:
        config = Config.from_env()
    except ValueError as exc:
        print(f"error: invalid configuration: {exc}", file=sys.stderr)
        return EXIT_ERROR

    if args.data_dir:
        data_dir = Path(args.data_dir).expanduser().resolve()
    else:
        data_dir = default_data_dir()

    registry = ToolRegistry()
    for tool in make_builtin_tools(data_dir):
        registry.register(tool)

    fake_mode = os.environ.get("OPS_ASSISTANT_FAKE", "") == "1"
    if not fake_mode:
        code = _check_reachable(config)
        if code != EXIT_OK:
            return code

    _warn_if_data_missing(data_dir)
    _print_banner(config, data_dir, registry, fake_mode)

    if args.message is not None:
        return _handle_message(config, registry, args.message)

    while True:
        # Prompt on stderr so stdout stays machine-readable.
        try:
            print("ops-assistant> ", end="", file=sys.stderr, flush=True)
            line = input()
        except (EOFError, KeyboardInterrupt):
            print(file=sys.stderr)
            return EXIT_OK
        text = line.strip()
        if not text:
            continue
        if text.lower() in REPL_EXIT_COMMANDS:
            return EXIT_OK
        try:
            _handle_message(config, registry, text)
        except KeyboardInterrupt:
            print("[interrupted]", file=sys.stderr)


if __name__ == "__main__":
    sys.exit(main())
