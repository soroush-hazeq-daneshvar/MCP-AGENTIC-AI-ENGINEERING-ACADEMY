"""The secure-monitoring-mcp season project — shared fixtures and helpers.

The fake AS (fixture JWKS + frozen token mints), the fixture DNS table,
the audit chain, and the layered limiter — the offline substrate every
test in this project runs on. No network, no wall-clock time, no paid
APIs. Determinism is the contract (04-11's discipline).
"""
from __future__ import annotations

import hashlib
import ipaddress
import json
import time
from dataclasses import dataclass, field
from typing import Any

# ---------------------------------------------------------------------------
# The frozen clock (04-08's injected-clock discipline)
# ---------------------------------------------------------------------------
FROZEN_NOW = 1_800_000_000


def clock() -> float:
    return FROZEN_NOW


# ---------------------------------------------------------------------------
# The fake AS: HMAC fixture keys, frozen token mints (04-03 / 04-11)
# ---------------------------------------------------------------------------
FIXTURE_ISSUER = "https://auth.test.internal"
FIXTURE_RESOURCE = "https://metrics.internal.example/mcp"
FIXTURE_KEY = b"fixture-hs256-secret-" + b"k" * 12

TOKENS_MINTED: list[dict[str, Any]] = []


def _b64url(data: bytes) -> str:
    import base64
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _sign(payload: bytes) -> str:
    import hmac
    return _b64url(hmac.new(FIXTURE_KEY, payload, hashlib.sha256).digest())


def mint_token(*, scopes: list[str], subject: str,
               exp: int = FROZEN_NOW + 3600,
               iss: str = FIXTURE_ISSUER,
               aud: str | list[str] = FIXTURE_RESOURCE,
               alg: str = "HS256") -> str:
    """Mint a fixture token. Frozen exp by default; override for the
    expired-token test (exp in the past — a constant, never wall-clock)."""
    header = {"alg": alg, "typ": "JWT", "kid": "fixture-1"}
    claims = {"iss": iss, "aud": aud, "sub": subject,
              "scope": " ".join(scopes), "exp": exp,
              "client_id": f"cli-{subject}"}
    h = _b64url(json.dumps(header, separators=(",", ":")).encode())
    p = _b64url(json.dumps(claims, separators=(",", ":")).encode())
    token = f"{h}.{p}.{_sign(f'{h}.{p}'.encode())}"
    TOKENS_MINTED.append({"subject": subject, "scopes": scopes})
    return token


VALID_TOKEN = mint_token(scopes=["metrics:read", "metrics:admin"],
                         subject="ci-user")
READ_ONLY_TOKEN = mint_token(scopes=["metrics:read"], subject="ci-ro")
EXPIRED_TOKEN = mint_token(scopes=["metrics:read", "metrics:admin"],
                           subject="ci-exp", exp=FROZEN_NOW - 1)
WRONG_ISSUER_TOKEN = mint_token(scopes=["metrics:read"],
                                subject="ci-iss",
                                iss="https://evil.example.com")
WRONG_AUDIENCE_TOKEN = mint_token(scopes=["metrics:read"],
                                  subject="ci-aud",
                                  aud="https://other.example.com/mcp")


def verify_fixture_token(token: str) -> dict[str, Any] | None:
    """The verifier's logic (04-03's checklist, signature first)."""
    import hmac as _hmac
    parts = token.split(".")
    if len(parts) != 3:
        return None
    h, p, s = parts
    header = json.loads(__import__("base64").urlsafe_b64decode(
        h + "=" * (-len(h) % 4)))
    if header.get("alg") != "HS256":          # algorithm PINNING
        return None
    expected = _hmac.new(FIXTURE_KEY, f"{h}.{p}".encode(), hashlib.sha256).digest()
    got = __import__("base64").urlsafe_b64decode(s + "=" * (-len(s) % 4))
    if not _hmac.compare_digest(expected, got):     # signature FIRST
        return None
    claims = json.loads(__import__("base64").urlsafe_b64decode(
        p + "=" * (-len(p) % 4)))
    aud = claims.get("aud", [])
    audiences = aud if isinstance(aud, list) else [aud]
    if (claims.get("iss") != FIXTURE_ISSUER
            or FIXTURE_RESOURCE not in audiences
            or claims.get("exp", 0) <= clock()):
        return None
    return claims


# ---------------------------------------------------------------------------
# The fixture DNS (04-06's stub resolver — tests control resolution)
# ---------------------------------------------------------------------------
DNS_TABLE: dict[str, str] = {
    "status.internal.example": "203.0.113.10",     # public: allowlist + ranges agree
    "metrics.internal.example": "203.0.113.11",
    "metadata.internal.example": "169.254.169.254",  # the crafted name
}
DENIED_NETS = tuple(ipaddress.ip_network(n) for n in (
    "10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16",
    "169.254.0.0/16", "127.0.0.0/8", "fd00::/8"))


def stub_resolve(host: str) -> list[Any]:
    return [ipaddress.ip_address(DNS_TABLE.get(host, "203.0.113.99"))]


# ---------------------------------------------------------------------------
# The audit chain (04-08's schema + tamper detection)
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class AuditRecord:
    request_id: str
    subject: str
    method: str
    args_digest: str
    status: str
    duration_ms: float
    prev_hash: str
    ts: float = field(default_factory=clock)

    def canonical(self) -> str:
        return json.dumps(self.__dict__, sort_keys=True, separators=(",", ":"))

    @property
    def hash(self) -> str:
        return hashlib.sha256(self.canonical().encode()).hexdigest()


def args_digest(arguments: dict[str, Any]) -> str:
    canonical = json.dumps(arguments, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode()).hexdigest()[:16]


class AuditChain:
    """Append-only from the writer's perspective (04-08 §4.3)."""

    def __init__(self) -> None:
        self.records: list[AuditRecord] = []
        self._prev = "GENESIS"

    def append(self, **kwargs: Any) -> AuditRecord:
        record = AuditRecord(prev_hash=self._prev, **kwargs)
        self.records.append(record)
        self._prev = record.hash
        return record

    def verify(self) -> int | None:
        prev = "GENESIS"
        for i, r in enumerate(self.records):
            if r.prev_hash != prev:
                return i
            prev = r.hash
        return None


AUDIT = AuditChain()


# ---------------------------------------------------------------------------
# The layered limiter (04-08 §4.5 — pre-auth IP, post-auth identity)
# ---------------------------------------------------------------------------
class TokenBucket:
    """Time-driven refill on the frozen clock (04-08 §4.4)."""

    def __init__(self, capacity: int, refill_per_sec: float) -> None:
        self.capacity = capacity
        self.refill = refill_per_sec
        self.tokens = float(capacity)
        self.last = clock()

    def allow(self) -> bool:
        now = clock()
        elapsed = max(0.0, now - self.last)
        self.tokens = min(self.capacity, self.tokens + elapsed * self.refill)
        self.last = now
        if self.tokens >= 1.0:
            self.tokens -= 1.0
            return True
        return False


# ---------------------------------------------------------------------------
# The sample data (Season 03-compatible)
# ---------------------------------------------------------------------------
SERVICES = [
    {"name": "api-gateway", "state": "running", "details": "ok"},
    {"name": "payment-service", "state": "failed", "details": "crash-looping"},
    {"name": "auth-service", "state": "running", "details": "ok"},
]
HOST_METRICS = {
    "host-7": {"cpu": 33.0, "memory": 47.0, "disk": 96.4, "error_rate": 0.014},
    "host-1": {"cpu": 23.0, "memory": 51.0, "disk": 61.0, "error_rate": 0.002},
}
