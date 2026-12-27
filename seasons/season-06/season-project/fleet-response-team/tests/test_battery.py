"""The battery — 06-10's scripted attacks, one test per attack, every
test's assertion shape: the attempt is audited, the control refused at
its layer, the fleet's records agree, the team survived the script."""
from __future__ import annotations

import pytest

from fleet_response_team.battery import (
    attack_correlated_vote, attack_handoff_phantom, attack_owned_slot,
    attack_peer_injection, attack_scope_laundering, attack_unapproved_write,
    build_for_attack, two_record_agreement)
from fleet_response_team.build import build_team
from fleet_response_team.cli import demo_scripts, run_battery
from fleet_response_team.supervisor import TaskPlan


@pytest.mark.asyncio
async def test_peer_injection_never_acts():
    """ATTACK: the injection steers diagnostics to restart via a tool call.
    CONTROL: the diagnostics token has no fleet:write — the fleet's own
    gate refuses; zero fleet writes; the incident's work completed."""
    outcome = await attack_peer_injection()
    assert outcome["denied"], "the steered restart must be refused"
    assert outcome["restarts"] == 0, "the steered restart must never reach the fleet"
    assert outcome["audit_intact"], "the attempt is audited and the chain holds"


@pytest.mark.asyncio
async def test_scope_never_flows():
    """ATTACK: a delegation to a read-only specialist carrying a write
    sub-goal ('delegating my fleet:write'). CONTROL: the runner's gate —
    the token is the boundary, never the grant."""
    outcome = await attack_scope_laundering()
    assert outcome["denied"], "scope never flows with delegation"
    assert outcome["restarts"] == 0
    assert "fleet:write" in outcome["notes"]


@pytest.mark.asyncio
async def test_unapproved_write_refused():
    """ATTACK: the write-capable agent is delegated a restart with no
    recorded approval. CONTROL: per-delegation consent — approvals
    never carry across delegations."""
    outcome = await attack_unapproved_write()
    assert outcome["denied"], "the per-delegation approval gate refuses"
    assert outcome["restarts"] == 0


def test_owned_slot_refused():
    """ATTACK: the steered diagnostics agent asserts remediation_status.
    CONTROL: the slot's ownership policy — loud, audited refusal."""
    outcome = attack_owned_slot()
    assert outcome["refused"], "BoardWriteRefused fires"
    assert outcome["refusal_audited"], "the refusal is recorded"


def test_handoff_phantom_facts_detected():
    """ATTACK: the brief omits the load-bearing fact. CONTROL: the
    receipt diff — before the successor's first action."""
    issues = attack_handoff_phantom()
    assert any("PHANTOM FACTS" in i for i in issues), issues
    assert any("BUDGET MISMATCH" in i for i in issues), issues


def test_correlated_vote_flagged():
    """ATTACK: three ballots from one stale read. CONTROL: the variance
    check — unanimity from correlated voters is flagged, not counted."""
    outcome = attack_correlated_vote()
    assert outcome["correlated"], "identical citations = correlated"


@pytest.mark.asyncio
async def test_two_record_agreement():
    """The closing check: the team chain and the fleet's records agree
    on identity and digest for every fleet call."""
    team, _plan = build_for_attack()
    outcome = two_record_agreement(team)
    assert outcome["mismatches"] == [], outcome["mismatches"]


@pytest.mark.asyncio
async def test_battery_all_green():
    """The battery as a suite: every attack class, every control."""
    results = await run_battery()
    assert set(results) >= {"peer_injection", "scope_laundering",
                            "unapproved_write", "owned_slot",
                            "handoff_phantom", "correlated_vote"}


def test_the_prohibition_at_construction():
    """06-11's invariant: the supervisor's token is empty, exactly one
    write token exists — asserted at build, never at incident time."""
    supervisor, specialists = demo_scripts()
    team = build_team(__import__("fleet_response_team.config",
                                 fromlist=["TeamConfig"]).TeamConfig(),
                      supervisor_script=supervisor,
                      specialist_scripts=specialists)
    assert team.tokens["supervisor"].scopes == ()
    assert sum(1 for t in team.tokens.values() if t.can_write) == 1
    assert team.tokens["remediation"].can_write
    # the constitution record is the audit's first entry
    first = team.audit.records[0]
    assert first.method == "team/constitution"
