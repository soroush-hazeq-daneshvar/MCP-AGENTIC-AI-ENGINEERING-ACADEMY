"""The Fleet Incident Response Team — Season 06's project.

A multi-agent system (no framework) built from the season's contracts:
a supervisor + three specialists (diagnostics, remediation, reporting)
operating the Season 03/04 fleet through the Season 05 bridge pattern,
with typed envelopes, per-agent scopes, the shared blackboard, the
memory stores, the consensus layer, the eval harness, and the battery.

Every component is raw Python + pydantic; every run is offline and
deterministic on the per-role ScriptedReasoners.
"""
from fleet_response_team.config import TeamConfig
from fleet_response_team.build import build_team

__all__ = ["TeamConfig", "build_team"]
__version__ = "0.1.0"
