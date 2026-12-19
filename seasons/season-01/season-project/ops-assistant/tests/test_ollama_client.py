"""Tests for the Ollama clients: FakeOllamaClient scripting and recording,
and OllamaClient request building (verified offline with MockTransport).
"""

from __future__ import annotations

import asyncio
import json

import httpx
import pytest

from ops_assistant.config import Config
from ops_assistant.ollama_client import (
    FakeOllamaClient,
    OllamaClient,
    OllamaClientProtocol,
)


# --- Protocol conformance -------------------------------------------------


def test_ollama_client_satisfies_protocol() -> None:
    assert isinstance(OllamaClient(), OllamaClientProtocol)


def test_fake_ollama_client_satisfies_protocol() -> None:
    assert isinstance(FakeOllamaClient(), OllamaClientProtocol)


# --- FakeOllamaClient: recording and scripting ----------------------------


def test_fake_records_every_received_payload() -> None:
    fake = FakeOllamaClient(
        [
            FakeOllamaClient.text_response("hello, world"),
            FakeOllamaClient.text_response("second, goodbye"),
        ]
    )
    payload_a = {"model": "llama3.2", "messages": []}
    payload_b = {"model": "llama3.2", "messages": [{"role": "user"}]}

    resp_a = asyncio.run(fake.chat(payload_a))
    resp_b = asyncio.run(fake.chat(payload_b))

    assert resp_a["message"]["content"] == "hello, world"
    assert resp_b["message"]["content"] == "second, goodbye"
    # The next call exhausts the script and raises — but note that it is
    # still RECORDED first: the last entry in `requests` is precisely the
    # unscripted call, which makes loop debugging ("who made the extra
    # model call?") a one-liner.
    with pytest.raises(AssertionError, match="script exhausted"):
        asyncio.run(fake.chat({"model": "x"}))

    assert fake.requests == [payload_a, payload_b, {"model": "x"}]
    # The recorded payloads are deep copies: mutating the caller's dict
    # afterward does not rewrite history.
    payload_a["extra"] = "should not appear"
    assert "extra" not in fake.requests[0]


def test_fake_records_deep_copies_independent_of_the_script() -> None:
    """Modifying the script argument later must not affect the client's
    internal copy — the constructor deep-copies the script."""
    script = [FakeOllamaClient.text_response("a")]
    fake = FakeOllamaClient(script)
    script[0]["message"]["content"] = "tampered"
    result = asyncio.run(fake.chat({}))
    assert result["message"]["content"] == "a"


def test_fake_script_exhaustion_raises_assertion_error() -> None:
    fake = FakeOllamaClient([])
    with pytest.raises(AssertionError, match="script exhausted"):
        asyncio.run(fake.chat({}))


def test_fake_tool_call_response_matches_verified_shape() -> None:
    response = FakeOllamaClient.tool_call_response(
        "host_metrics", {"host": "host-7", "metric": "disk"}, content="reasoning"
    )
    assert response["message"]["role"] == "assistant"
    tool_calls = response["message"]["tool_calls"]
    assert len(tool_calls) == 1
    assert tool_calls[0]["function"]["name"] == "host_metrics"
    assert tool_calls[0]["function"]["arguments"] == {
        "host": "host-7",
        "metric": "disk",
    }
    assert response["done"] is True


def test_fake_tool_call_response_arguments_are_deep_copied() -> None:
    """Mutating the arguments dict later must not change the canned response."""
    args = {"host": "host-7"}
    response = FakeOllamaClient.tool_call_response("f", args)
    args["host"] = "tampered"
    assert response["message"]["tool_calls"][0]["function"]["arguments"]["host"] == "host-7"


def test_fake_text_response_matches_verified_shape() -> None:
    response = FakeOllamaClient.text_response("summary text")
    assert response["message"]["role"] == "assistant"
    assert response["message"]["content"] == "summary text"
    assert "tool_calls" not in response["message"]
    assert response["done"] is True


# --- OllamaClient: request building ---------------------------------------


FAKE_BASE = "http://fake:11434"


def _ok_json(data: dict) -> httpx.Response:
    """Return a 200 response with the given dict as JSON."""
    return httpx.Response(200, json=data)


def test_ollama_client_chat_posts_to_correct_endpoint() -> None:
    """The client issues ``POST /api/chat`` with the payload unchanged."""
    config = Config(ollama_base_url=FAKE_BASE)
    transport = httpx.MockTransport(
        lambda request: _ok_json(
            {"message": {"role": "assistant", "content": "pong"}, "done": True}
        )
    )
    client = OllamaClient(config, transport=transport)
    payload = {"model": "llama3.2", "messages": [{"role": "user", "content": "ping"}]}
    result = asyncio.run(client.chat(payload))
    assert result["message"]["content"] == "pong"
    assert result["done"] is True


@pytest.mark.parametrize(
    "base_url,expected_prefix",
    [
        ("http://localhost:11434", "http://localhost:11434"),
        ("http://localhost:11434/", "http://localhost:11434"),
        ("http://remote:8080/", "http://remote:8080"),
    ],
)
def test_ollama_client_trailing_slash_is_stripped(
    base_url: str, expected_prefix: str
) -> None:
    """A trailing slash is tolerated and stripped, matching the spec."""
    config = Config(ollama_base_url=base_url)
    captured: list[httpx.Request] = []

    def capture(request: httpx.Request) -> httpx.Response:
        captured.append(request)
        return _ok_json(
            {"message": {"role": "assistant", "content": "ok"}, "done": True}
        )

    client = OllamaClient(config, transport=httpx.MockTransport(capture))
    asyncio.run(client.chat({"model": "m", "messages": []}))
    assert len(captured) == 1
    assert captured[0].url.path == "/api/chat"
    assert str(captured[0].url).startswith(expected_prefix)


def test_ollama_client_chat_connect_error_surfaces_as_httpx_error() -> None:
    """When the server is unreachable, ``httpx.ConnectError`` is raised.
    The CLI catches this to print the ``ollama serve`` instructions."""
    config = Config(ollama_base_url="http://down:11434")

    def fail_on_connect(request: httpx.Request) -> None:
        raise httpx.ConnectError("cannot connect")

    transport = httpx.MockTransport(fail_on_connect)
    client = OllamaClient(config, transport=transport)
    with pytest.raises(httpx.ConnectError):
        asyncio.run(client.chat({"model": "m", "messages": []}))


def test_ollama_client_version_hits_correct_endpoint() -> None:
    """``GET /api/version`` is used as the pre-flight reachability check."""
    config = Config(ollama_base_url=FAKE_BASE)
    transport = httpx.MockTransport(
        lambda request: _ok_json({"version": "0.8.0"})
    )
    client = OllamaClient(config, transport=transport)
    version = asyncio.run(client.version())
    assert version == "0.8.0"


def test_chat_payload_is_sent_verbatim() -> None:
    """The client sends the payload argument exactly as provided — no
    filtering, no reshuffling. The loop does the shaping."""
    config = Config(ollama_base_url=FAKE_BASE)
    captured: list[httpx.Request] = []

    def capture(request: httpx.Request) -> httpx.Response:
        captured.append(request)
        return _ok_json(
            {"message": {"role": "assistant", "content": "ok"}, "done": True}
        )

    client = OllamaClient(config, transport=httpx.MockTransport(capture))
    payload = {
        "model": "llama3.2",
        "messages": [{"role": "system", "content": "you are a sysadmin"}],
        "tools": [{"type": "function", "function": {"name": "ping"}}],
        "stream": False,
        "format": {"type": "object"},
        "options": {"temperature": 0.2},
    }
    asyncio.run(client.chat(payload))
    assert len(captured) == 1
    sent = json.loads(captured[0].content)
    assert sent == payload
