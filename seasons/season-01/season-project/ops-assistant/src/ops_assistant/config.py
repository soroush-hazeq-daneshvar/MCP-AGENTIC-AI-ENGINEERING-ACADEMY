"""Runtime configuration for the Ops Assistant.

Every setting is overridable with an environment variable, so the exact
same code path runs in tests (offline, scripted), in the fake demo
(``OPS_ASSISTANT_FAKE=1``), and against a live Ollama server:

======================  ====================================  ===========================
Setting                 Environment variable                  Default
======================  ====================================  ===========================
``ollama_base_url``     ``OPS_ASSISTANT_OLLAMA_URL``          ``http://localhost:11434``
``model``               ``OPS_ASSISTANT_MODEL``               ``llama3.2``
``max_iterations``      ``OPS_ASSISTANT_MAX_ITERATIONS``      ``8``
``per_tool_timeout_s``  ``OPS_ASSISTANT_TOOL_TIMEOUT_S``      ``10.0``
``temperature``         ``OPS_ASSISTANT_TEMPERATURE``         ``0.2``
``num_ctx``             ``OPS_ASSISTANT_NUM_CTX``             ``4096``
======================  ====================================  ===========================

The config is a *frozen* dataclass: the agent loop reads it but never
mutates it, and tests can build any variant with plain keyword
arguments (``Config(max_iterations=3)``) without touching the
environment. Invalid values fail fast with a clear message instead of
producing a subtly broken run.
"""

from __future__ import annotations

import os
from dataclasses import dataclass

DEFAULT_OLLAMA_URL = "http://localhost:11434"
DEFAULT_MODEL = "llama3.2"
DEFAULT_MAX_ITERATIONS = 8
DEFAULT_TOOL_TIMEOUT_S = 10.0
DEFAULT_TEMPERATURE = 0.2
DEFAULT_NUM_CTX = 4096


@dataclass(frozen=True)
class Config:
    """Immutable runtime settings for one agent run.

    Attributes:
        ollama_base_url: Base URL of the Ollama HTTP API (no trailing
            slash needed; a trailing slash is tolerated and stripped).
        model: Ollama model tag used for every chat request. The default
            ``llama3.2`` (3B parameters) is small enough for 8-16 GB RAM
            machines and supports both tool calling and structured
            outputs.
        max_iterations: Hard cap on model rounds per ``run()`` call.
            One iteration = one model turn; each tool-call round counts.
            The cap exists so a confused model cannot loop forever.
        per_tool_timeout_s: Wall-clock budget for a single tool
            execution, enforced with ``asyncio.wait_for``.
        temperature: Sampling temperature. Low (0.2) because an ops
            assistant should be consistent, not creative.
        num_ctx: Context window size passed via Ollama ``options``.
            4096 tokens is ample for this project's histories.
    """

    ollama_base_url: str = DEFAULT_OLLAMA_URL
    model: str = DEFAULT_MODEL
    max_iterations: int = DEFAULT_MAX_ITERATIONS
    per_tool_timeout_s: float = DEFAULT_TOOL_TIMEOUT_S
    temperature: float = DEFAULT_TEMPERATURE
    num_ctx: int = DEFAULT_NUM_CTX

    def __post_init__(self) -> None:
        """Reject structurally impossible settings early."""
        if self.max_iterations < 1:
            raise ValueError(
                f"max_iterations must be >= 1, got {self.max_iterations!r}"
            )
        if self.per_tool_timeout_s <= 0:
            raise ValueError(
                f"per_tool_timeout_s must be > 0, got {self.per_tool_timeout_s!r}"
            )

    @classmethod
    def from_env(cls) -> Config:
        """Build a config from environment variables.

        Unset variables fall back to the defaults. Variables that are set
        but malformed raise ``ValueError`` immediately — a misconfigured
        timeout should stop the run, not silently use a default.

        Returns:
            A frozen :class:`Config` instance.
        """
        return cls(
            ollama_base_url=os.environ.get(
                "OPS_ASSISTANT_OLLAMA_URL", DEFAULT_OLLAMA_URL
            ).rstrip("/"),
            model=os.environ.get("OPS_ASSISTANT_MODEL", DEFAULT_MODEL),
            max_iterations=_env_int("OPS_ASSISTANT_MAX_ITERATIONS", DEFAULT_MAX_ITERATIONS),
            per_tool_timeout_s=_env_float(
                "OPS_ASSISTANT_TOOL_TIMEOUT_S", DEFAULT_TOOL_TIMEOUT_S
            ),
            temperature=_env_float(
                "OPS_ASSISTANT_TEMPERATURE", DEFAULT_TEMPERATURE
            ),
            num_ctx=_env_int("OPS_ASSISTANT_NUM_CTX", DEFAULT_NUM_CTX),
        )


def _env_int(name: str, default: int) -> int:
    """Read an integer environment variable, or return ``default``."""
    raw = os.environ.get(name)
    if raw is None or raw == "":
        return default
    try:
        return int(raw)
    except ValueError as exc:
        raise ValueError(f"{name} must be an integer, got {raw!r}") from exc


def _env_float(name: str, default: float) -> float:
    """Read a float environment variable, or return ``default``."""
    raw = os.environ.get(name)
    if raw is None or raw == "":
        return default
    try:
        return float(raw)
    except ValueError as exc:
        raise ValueError(f"{name} must be a number, got {raw!r}") from exc
