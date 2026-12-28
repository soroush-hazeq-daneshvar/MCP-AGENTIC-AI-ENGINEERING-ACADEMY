"""The delivery machinery — 07-03's three layers (the window, the
terminal table, the result replay), the sender's ladder, and the
write-ahead discipline (07-04's recovery). The terminal table IS the
chain (the economy: no double-write, the durability free)."""
from __future__ import annotations

import random
from typing import Any, Callable

from .substrate import Chain, Envelope, digest


class DeliveryReceipt(BaseModel := Any):  # type: ignore[misc]
    pass


# (the receipt is the Envelope's ACK act; no separate model needed)


class IdempotentReceiver:
    """The three layers: the window (retries — ephemeral, bounded),
    the terminal table (replays — persistent: the chain), the replay."""
    def __init__(self, chain: Chain, *, window_ttl_s: float = 120.0,
                 window_max: int = 256, now: float = 0.0):
        self._chain = chain                    # the terminal table IS the chain
        self._window: dict[str, float] = {}
        self._ttl = window_ttl_s
        self._max = window_max
        self._now = now
        self.dedupe_hits: list[str] = []
        self.replays: list[str] = []
        self.executions: list[str] = []

    def advance(self, now: float) -> None:
        self._now = now

    def _in_window(self, message_id: str) -> bool:
        seen = self._window.get(message_id)
        return seen is not None and (self._now - seen) <= self._ttl

    def _terminal(self, message_id: str) -> dict[str, Any] | None:
        """The terminal table's query: the chain's own records (07-03's
        economy — the effects record and the audit are one structure)."""
        for record in self._chain.records:
            if message_id in record.method and record.decision == "terminal":
                return {"method": record.method, "digest": record.args_digest}
        return None

    def record_terminal(self, message_id: str, result: dict[str, Any]) -> None:
        self._chain.append(method=f"terminal:{message_id}",
                          decision="terminal", args_digest=digest(result))

    def process(self, message_id: str, execute: Callable[[], dict[str, Any]],
                ) -> dict[str, Any]:
        """The receiver's whole: terminal first (the persistent layer is
        the outermost — the poison replay's defense), then the window
        (the concurrent duplicate: 'in-flight'), then execute-once."""
        # 1. the terminal table: the PERSISTENT defense
        terminal = self._terminal(message_id)
        if terminal is not None:
            self.replays.append(message_id)
            return {"status": "replayed", "replayed": True,
                    "result": terminal, "result_digest": terminal["digest"]}
        # 2. the dedupe window: the EPHEMERAL defense
        if self._in_window(message_id):
            self.dedupe_hits.append(message_id)
            return {"status": "in-flight", "replayed": False}
        # 3. fresh: execute exactly once, record, answer
        if len(self._window) >= self._max:            # the LRU bound: the budget line
            oldest = min(self._window, key=self._window.get)
            del self._window[oldest]
        self._window[message_id] = self._now
        result = execute()
        self.record_terminal(message_id, result)
        self.executions.append(message_id)
        return {"status": "executed", "replayed": False,
                "result": result, "result_digest": digest(result)}


class RetryLadder:
    """The sender's side: bounded retries, the seeded backoff (the
    determinism contract), the ledger's itemized cost."""
    def __init__(self, send: Callable[[Any], dict[str, Any]],
                 *, max_retries: int = 3, deadline_s: float = 5.0,
                 rng: random.Random | None = None):
        self._send = send
        self._max_retries = max_retries
        self._deadline = deadline_s
        self._rng = rng or random.Random(0)         # seeded
        self.retry_count = 0

    async def deliver(self, envelope: Envelope) -> dict[str, Any]:
        """Retry until the ACK or the deadline. The receipt terminates
        the ladder; a replayed receipt is success either way (07-03's
        symmetric honesty)."""
        import asyncio
        for attempt in range(self._max_retries + 1):
            try:
                response = await asyncio.wait_for(
                    self._send(envelope), timeout=self._deadline)
                if response.get("status") in ("executed", "replayed"):
                    return {"status": "acked", "retries": self.retry_count,
                            "replayed": response.get("replayed", False),
                            "result": response.get("result")}
                if response.get("status") == "in-flight":
                    # the concurrent duplicate: retry on the completion thread
                    continue
            except asyncio.TimeoutError:
                pass
            if attempt == self._max_retries:
                break
            self.retry_count += 1
            backoff = 0.01 * (2 ** attempt) + self._rng.random() * 0.005
            await asyncio.sleep(backoff)
        return {"status": "deadline", "retries": self.retry_count}


class WriteAhead:
    """07-04's discipline: the intent record (pre-execution, the crash's
    tombstone) + the result record; the ARBITER (the fleet's records)
    resolves the crash window."""
    def __init__(self, chain: Chain):
        self._chain = chain

    def intent(self, delegation_id: str, effect_digest: str) -> None:
        self._chain.append(method=f"wa-intent:{delegation_id}",
                          decision="executing", args_digest=effect_digest)

    def result(self, delegation_id: str, result: dict[str, Any]) -> None:
        self._chain.append(method=f"wa-result:{delegation_id}",
                          decision="completed", args_digest=digest(result))

    def has_intent(self, delegation_id: str) -> bool:
        return any(f"wa-intent:{delegation_id}" in r.method for r in self._chain.records)

    def has_result(self, delegation_id: str) -> bool:
        return any(f"wa-result:{delegation_id}" in r.method for r in self._chain.records)

    def recover(self, delegation_id: str, fleet_restart_count: int) -> str:
        """The recovery's two-source verdict (the chain + the arbiter):
        fresh / re-execute / reconstruct-and-replay."""
        if self.has_result(delegation_id):
            return "replay"
        if self.has_intent(delegation_id):
            return ("replay" if fleet_restart_count > 0 else "re-execute")
        return "fresh"
