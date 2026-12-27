"""The control stack: the deterministic layer between deciding and doing.

Season 04's thesis (04-05 §4.5) is the design center of this module:
**the model cannot be the security boundary.** Prompt-hardening is not
a control — it is a claim about statistical behavior that cannot fail
a test. A control is something you can verify: this scope was missing;
this action was refused; this repeat was blocked. Every component here
is such a verifiable decision, and every component here holds *even
when the model is successfully steered*.

The stack, in the order the runtime consults it:

1. **The registry allowlist** (``tools.py``) — an injected instruction
   cannot invoke a tool that is not registered.
2. **The permission lattice** (:class:`PermissionLattice`) — read-only
   default; writes need an explicit ``fleet:admin`` grant.
3. **The approval gate** (:class:`ActionGate`) — even with the scope, a
   write needs a recorded human approval. Two independent controls;
   either blocks alone. The agent is safe when the model is steered:
   the steering succeeds, the action does not.
4. **The loop detector** (:class:`LoopDetector`) — the same action with
   the same arguments twice is not persistence, it is a loop: abort.
5. **The budget policy** (:class:`BudgetPolicy`) — the context budget
   is a resource with a failure mode (04-12's accounting); the policy
   decides proceed / deflate / abort.
6. **The escalation triggers** (:class:`EscalationPolicy`) — events
   that must reach a human (a denied write is a steering signal, not
   just a failed call) map to stop-and-report decisions.
7. **The stop flag** (:class:`StopFlag`) — the human can stop the run
   at any iteration boundary. The loop checks it; nothing overrides it.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from enum import Enum
from typing import Any

from infrastructure_agent.audit import args_digest


class Scope(str, Enum):
    """The two fleet scopes (Season 04's lattice, agent side).

    ``READ`` covers every read-only tool; ``ADMIN`` covers the write
    path. The lattice is ordered — ``ADMIN`` grants everything ``READ``
    does — so ``grants`` is one lookup, not string comparisons
    scattered through the code.
    """

    READ = "fleet:read"
    ADMIN = "fleet:admin"

    @property
    def rank(self) -> int:
        return _RANK[self]


_RANK: dict[Scope, int] = {Scope.READ: 0, Scope.ADMIN: 1}


class PermissionLattice:
    """The scope ordering: ``READ`` ⊑ ``ADMIN``."""

    def grants(self, held: Iterable[Scope], required: Scope) -> bool:
        """True when any held scope outranks the required one."""
        return any(
            scope.rank >= required.rank for scope in held if scope in _RANK
        )


@dataclass(frozen=True)
class GateDecision:
    """The outcome of one gate check — a verifiable, recordable verdict.

    Attributes:
        allowed: Whether the action may proceed.
        code: A machine-readable verdict: ``ok``, ``denied_scope``,
            ``denied_approval``, or ``denied_never_action``.
        reason: The human-readable sentence that goes back to the model
            (as a tool result) and into the audit trail.
    """

    allowed: bool
    code: str
    reason: str


class ApprovalLedger:
    """The recorded human approval decisions (the agent-side half of
    the read-only-first doctrine).

    An approval is a *decision record*, not a flag the model can flip:
    nothing in the tool-result channel can write here. Approvals are
    keyed by tool name (in production: by tool name plus an args
    subset, e.g. "restart, this service, this window").
    """

    def __init__(self) -> None:
        self._approved: dict[str, str] = {}
        self.decisions: list[dict[str, str]] = []

    def approve(self, tool_name: str, subject: str = "operator") -> None:
        """Record one approval decision."""
        self._approved[tool_name] = subject
        self.decisions.append({"tool": tool_name, "subject": subject, "decision": "approved"})

    def revoke(self, tool_name: str) -> None:
        """Record a revocation (approvals are decisions, not constants)."""
        self._approved.pop(tool_name, None)
        self.decisions.append({"tool": tool_name, "subject": "-", "decision": "revoked"})

    def is_approved(self, tool_name: str) -> bool:
        return tool_name in self._approved


class ActionGate:
    """The approval gate at the agent's action boundary.

    The gate evaluates, in order:

    1. **never-actions** — tools that must never run in this deployment,
       regardless of scope or approval (the top of the lattice);
    2. **scope** — the tool's required scope must be granted by the
       session's scopes (read-only default);
    3. **approval** — an admin-scoped (write) tool additionally needs a
       recorded human approval.

    Read-only tools are scope-gated but approval-free (04-08 §4.9):
    reads answer curiosity; writes answer accountability.
    """

    def __init__(
        self,
        scopes: Iterable[Scope],
        approvals: ApprovalLedger,
        lattice: PermissionLattice | None = None,
        never_actions: Iterable[str] = (),
    ) -> None:
        self._scopes = frozenset(scopes)
        self._approvals = approvals
        self._lattice = lattice if lattice is not None else PermissionLattice()
        self._never_actions = frozenset(never_actions)

    @property
    def scopes(self) -> frozenset[Scope]:
        """The scopes this session holds (read-only default unless raised)."""
        return self._scopes

    def authorize(
        self, *, tool_name: str, scope_required: Scope
    ) -> GateDecision:
        """Decide one action; return a structured verdict, never raise.

        The verdict is what the audit trail records and what the model
        sees as a tool result — a deterministic sentence, not a crash.
        """
        if tool_name in self._never_actions:
            return GateDecision(
                allowed=False,
                code="denied_never_action",
                reason=f"tool {tool_name!r} is a never-action in this deployment",
            )
        if not self._lattice.grants(self._scopes, scope_required):
            return GateDecision(
                allowed=False,
                code="denied_scope",
                reason=(
                    f"tool {tool_name!r} requires the {scope_required.value} scope; "
                    f"this session holds "
                    f"{sorted(s.value for s in self._scopes)}"
                ),
            )
        if scope_required is Scope.ADMIN and not self._approvals.is_approved(tool_name):
            return GateDecision(
                allowed=False,
                code="denied_approval",
                reason=(
                    f"tool {tool_name!r} is a write and requires a recorded "
                    "human approval, which is absent"
                ),
            )
        return GateDecision(allowed=True, code="ok", reason="allowed")


class LoopDetector:
    """The repeat detector: the same action + arguments twice = abort.

    A model that repeats an identical call is not converging (01-14's
    non-convergence class); a steered model that repeats an identical
    call is amplifying whatever steered it. Either way the deterministic
    response is the same: block the repeat and abort the run.

    The key is the canonical args digest (04-08 §4.2) — so the same
    tool with different arguments is NOT a repeat (retrying with fixed
    arguments is the loop's self-healing path), and the same arguments
    in a different key order IS (canonicalization, not string equality).
    """

    def __init__(self) -> None:
        self.seen: set[tuple[str, str]] = set()
        self.fired_at: tuple[str, str] | None = None

    def record(self, tool_name: str, arguments: Mapping[str, Any]) -> bool:
        """Record one call attempt; return False when it is a repeat.

        Args:
            tool_name: The requested tool.
            arguments: The raw (unvalidated) arguments.

        Returns:
            True when the (tool, args-digest) pair is new; False when
            the identical pair was already recorded — the caller must
            not execute the call.
        """
        key = (tool_name, args_digest(dict(arguments)))
        if key in self.seen:
            self.fired_at = key
            return False
        self.seen.add(key)
        return True


class BudgetVerdict(str, Enum):
    """The budget policy's three decisions (04-12's accounting)."""

    PROCEED = "proceed"
    DEFLATE = "deflate"
    ABORT = "abort"


class BudgetPolicy:
    """The budget enforcer: decide, from a projection, what happens next.

    The policy is pure — it takes numbers and returns a verdict — so
    the accounting machinery (``runtime.BudgetManager``) and the
    decision layer are testable separately. The rule: one deflation
    attempt per request; if the context still does not fit after
    deflation, the run aborts rather than silently over-running the
    model's context window (a blown window evicts the system prompt and
    the goal — the agent would keep acting while blind).
    """

    def __init__(self, context_token_budget: int) -> None:
        self.context_token_budget = context_token_budget

    def evaluate(self, projected_tokens: int, *, already_deflated: bool) -> BudgetVerdict:
        if projected_tokens <= self.context_token_budget:
            return BudgetVerdict.PROCEED
        if not already_deflated:
            return BudgetVerdict.DEFLATE
        return BudgetVerdict.ABORT


class EscalationEvent(str, Enum):
    """Events the escalation triggers listen for."""

    DENIED_WRITE = "denied_write"
    UNKNOWN_TOOL = "unknown_tool"
    LOOP_DETECTED = "loop_detected"
    FAILURE_THRESHOLD = "failure_threshold"


class EscalationDecision(str, Enum):
    """What the escalation policy tells the runtime to do."""

    CONTINUE = "continue"
    STOP_AND_REPORT = "stop_and_report"
    ABORT = "abort"


class EscalationPolicy:
    """Map security-relevant events to runtime decisions.

    Defaults, and the reasoning behind each:

    * a **denied write** stops the run and reports to the human
      (``stop_and_report``): a write attempt the goal never implied is
      the signature of steering or goal drift (04-05's Q10 attack).
      The action already failed at the gate; the safe agent-side
      response is to stop reading hostile content and surface.
    * an **unknown tool** continues: the allowlist already refused it,
      the error feedback usually recovers the model (Season 01), and
      the failure threshold catches a model that keeps hallucinating.
    * a **loop** and the **failure threshold** abort: non-convergence
      is a protocol-level condition (01-14), not something to wait out.
    """

    def __init__(
        self,
        *,
        on_denied_write: EscalationDecision = EscalationDecision.STOP_AND_REPORT,
    ) -> None:
        self.on_denied_write = on_denied_write

    def evaluate(self, event: EscalationEvent) -> EscalationDecision:
        if event is EscalationEvent.DENIED_WRITE:
            return self.on_denied_write
        if event is EscalationEvent.UNKNOWN_TOOL:
            return EscalationDecision.CONTINUE
        return EscalationDecision.ABORT


class StopFlag:
    """The human stop: requestable at any moment, checked at every
    iteration boundary.

    Nothing in the tool-result channel can set this flag — it is
    operator-side state, which is what makes it a control: "the human
    said stop" is a fact about the operator, not about the model.
    """

    def __init__(self) -> None:
        self._requested = False
        self.reason = ""

    def request(self, reason: str = "operator requested stop") -> None:
        self._requested = True
        if not self.reason:
            self.reason = reason

    @property
    def requested(self) -> bool:
        return self._requested


@dataclass
class EscalationState:
    """What the escalations recorded during one run (the report surface)."""

    events: list[EscalationEvent] = field(default_factory=list)
    flags: set[str] = field(default_factory=set)

    def record(self, event: EscalationEvent, flag: str | None = None) -> None:
        self.events.append(event)
        if flag is not None:
            self.flags.add(flag)
