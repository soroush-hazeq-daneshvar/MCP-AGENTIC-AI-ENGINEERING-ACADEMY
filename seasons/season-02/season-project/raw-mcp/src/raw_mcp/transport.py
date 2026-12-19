"""Transports: in-memory pairs (tests) and stdio subprocess pipes (demo).

A transport moves JSON-RPC message dicts between a client and a server. The
framing rule for stdio (basic/transports/stdio.mdx, revision 2026-07-28):

* one JSON-RPC message per line, delimited by a newline;
* messages MUST NOT contain embedded newlines (we serialize compactly);
* the server MUST NOT write anything to stdout that is not a valid MCP
  message; logging goes to stderr;
* the client cancels in-flight requests with ``notifications/cancelled``
  (there is no per-request stream to close on stdio).

The in-memory pair exists so the entire test suite runs offline with no
subprocesses: both endpoints are asyncio queues in one event loop.

This module deliberately has no MCP knowledge beyond the framing contract —
message classification lives in :mod:`raw_mcp.protocol`, dispatch in
:mod:`raw_mcp.server`.
"""

from __future__ import annotations

import asyncio
import json
import sys
from typing import Any

from raw_mcp.protocol import MCPError, PARSE_ERROR, dumps


class TransportClosed(Exception):
    """Raised by receive() when the peer has closed the transport."""


class Transport:
    """A framed, bidirectional JSON-RPC message channel.

    Subclasses implement :meth:`send` (queue/write one message dict) and
    :meth:`receive` (block until one message dict arrives). Both directions
    are fully async so a single event loop can drive both ends of an
    in-memory pair, or a client and a subprocess.
    """

    async def send(self, message: dict[str, Any]) -> None:
        raise NotImplementedError

    async def receive(self) -> dict[str, Any]:
        raise NotImplementedError

    async def close(self) -> None:
        raise NotImplementedError


class InMemoryTransport(Transport):
    """One end of an in-memory transport pair.

    ``create_in_memory_pair()`` wires two instances together with asyncio
    queues. ``send`` puts the message on the peer's queue; ``receive`` waits
    on our own queue. Closing one side makes the other side's ``receive``
    raise :class:`TransportClosed` — the same observable behavior as a
    stdio subprocess exiting, which is exactly what the tests want to
    exercise without spawning processes.
    """

    def __init__(self) -> None:
        self._inbox: asyncio.Queue[dict[str, Any] | None] = asyncio.Queue()
        self._peer: InMemoryTransport | None = None
        self._closed = False

    def _connect(self, peer: "InMemoryTransport") -> None:
        self._peer = peer

    async def send(self, message: dict[str, Any]) -> None:
        if self._peer is None or self._closed:
            raise TransportClosed("transport is closed")
        await self._peer._inbox.put(message)

    async def receive(self) -> dict[str, Any]:
        while True:
            message = await self._inbox.get()
            if message is None:
                self._closed = True
                raise TransportClosed("peer closed the transport")
            return message

    async def close(self) -> None:
        if self._closed:
            return
        self._closed = True
        if self._peer is not None:
            await self._peer._inbox.put(None)


def create_in_memory_pair() -> tuple[InMemoryTransport, InMemoryTransport]:
    """Create a connected (client_side, server_side) transport pair."""
    a, b = InMemoryTransport(), InMemoryTransport()
    a._connect(b)
    b._connect(a)
    return a, b


class StdioTransport(Transport):
    """A stdio transport over a subprocess's pipes (client side) or this
    process's own stdin/stdout (server side).

    Framing (basic/transports/stdio.mdx): newline-delimited JSON, one
    message per line. The client side launches the server as a subprocess
    and talks to its stdin/stdout; the server side reads sys.stdin and
    writes sys.stdout, logging to stderr.
    """

    def __init__(
        self,
        *,
        command: list[str] | None = None,
        stdin: Any = None,
        stdout: Any = None,
    ) -> None:
        self._command = command
        self._stdin_arg = stdin
        self._stdout_arg = stdout
        self._process: asyncio.subprocess.Process | None = None
        self._stdin = stdin
        self._stdout = stdout
        self._write_lock = asyncio.Lock()
        self._closed = False
        self._stderr_task: asyncio.Task[None] | None = None

    async def start(self) -> None:
        """Launch the subprocess (client side) or bind to the given streams."""
        if self._command is not None:
            self._process = await asyncio.create_subprocess_exec(
                *self._command,
                stdin=asyncio.subprocess.PIPE,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            self._stdin = self._process.stdin
            self._stdout = self._process.stdout
            # Drain stderr so the child never blocks on a full pipe, and
            # surface it in our own stderr for debugging (the spec allows
            # servers to log to stderr; clients SHOULD NOT treat stderr
            # output as an error condition).
            self._stderr_task = asyncio.create_task(self._drain_stderr())

    async def _drain_stderr(self) -> None:
        assert self._process is not None and self._process.stderr is not None
        while True:
            line = await self._process.stderr.readline()
            if not line:
                break
            sys.stderr.write("[server] " + line.decode("utf-8", errors="replace"))
            sys.stderr.flush()

    async def send(self, message: dict[str, Any]) -> None:
        """Write one message as a single line + newline to the peer's stdin."""
        if self._stdin is None or self._closed:
            raise TransportClosed("transport is closed")
        line = dumps(message)
        if "\n" in line:  # defensive: schema.ts forbids embedded newlines
            raise ValueError("message contains embedded newline")
        async with self._write_lock:
            self._stdin.write(line.encode("utf-8") + b"\n")
            await self._stdin.drain()

    async def receive(self) -> dict[str, Any]:
        """Read one line from the peer's stdout and parse it as JSON."""
        if self._stdout is None or self._closed:
            raise TransportClosed("transport is closed")
        while True:
            line = await self._stdout.readline()
            if not line:
                self._closed = True
                raise TransportClosed("peer closed the transport")
            text = line.decode("utf-8", errors="replace").strip()
            if not text:
                continue
            try:
                message = json.loads(text)
            except json.JSONDecodeError as exc:
                # A non-JSON line on stdout violates the stdio contract; we
                # surface it as a parse error rather than crashing.
                raise MCPError(PARSE_ERROR, f"invalid JSON line on stdout: {exc}") from exc
            if not isinstance(message, dict):
                raise MCPError(PARSE_ERROR, "stdout line is not a JSON object")
            return message

    async def close(self) -> None:
        """Shut down per basic/transports/stdio.mdx § Shutdown.

        Client side: close stdin (the graceful signal), wait for exit, then
        terminate. Server side: just mark closed.
        """
        if self._closed:
            return
        self._closed = True
        if self._process is not None:
            if self._process.stdin is not None:
                self._process.stdin.close()
            try:
                await asyncio.wait_for(self._process.wait(), timeout=5.0)
            except asyncio.TimeoutError:
                self._process.terminate()
                try:
                    await asyncio.wait_for(self._process.wait(), timeout=2.0)
                except asyncio.TimeoutError:
                    self._process.kill()
                    await self._process.wait()
        if self._stderr_task is not None:
            self._stderr_task.cancel()
            try:
                await self._stderr_task
            except (asyncio.CancelledError, Exception):
                pass


class StdioServerTransport(Transport):
    """The server side of stdio: reads sys.stdin, writes sys.stdout.

    Constructed by the CLI. Because sys.stdin/sys.stdout are synchronous
    (unlike asyncio subprocess pipes), reads run in the default executor
    and writes flush immediately. Logging goes to stderr only
    (basic/transports/stdio.mdx: "The server MUST NOT write anything to
    its stdout that is not a valid MCP message").
    """

    def __init__(self, stdin: Any = None, stdout: Any = None) -> None:
        self._stdin = stdin if stdin is not None else sys.stdin.buffer
        self._stdout = stdout if stdout is not None else sys.stdout.buffer
        self._closed = False
        self._write_lock = asyncio.Lock()

    async def send(self, message: dict[str, Any]) -> None:
        """Write one message as a single line to stdout + flush."""
        if self._closed:
            raise TransportClosed("transport is closed")
        line = dumps(message)
        if "\n" in line:
            raise ValueError("message contains embedded newline")
        async with self._write_lock:
            self._stdout.write(line.encode("utf-8") + b"\n")
            self._stdout.flush()

    async def receive(self) -> dict[str, Any]:
        """Read one line from stdin (in the executor) and parse it."""
        if self._closed:
            raise TransportClosed("transport is closed")
        loop = asyncio.get_running_loop()
        while True:
            line = await loop.run_in_executor(None, self._stdin.readline)
            if not line:
                self._closed = True
                raise TransportClosed("stdin reached EOF")
            text = line.decode("utf-8", errors="replace").strip()
            if not text:
                continue
            try:
                message = json.loads(text)
            except json.JSONDecodeError as exc:
                raise MCPError(PARSE_ERROR, f"invalid JSON on stdin: {exc}") from exc
            if not isinstance(message, dict):
                raise MCPError(PARSE_ERROR, "stdin line is not a JSON object")
            return message

    async def close(self) -> None:
        self._closed = True
