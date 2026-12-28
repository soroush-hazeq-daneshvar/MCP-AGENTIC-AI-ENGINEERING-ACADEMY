"""The Fleet Incident Response Team v2 — Distributed.

Season 07's project: the Season 06 team redeployed across processes and
a simulated trust boundary — the supervisor, the specialists, the board
server in their own processes; the vendor (our own process playing
another owner, honestly stated) over loopback HTTP. Raw Python, stdlib
transports, offline and deterministic.
"""
from fleet_team_distributed.substrate import NEVER_MINTED, Token, mint_vendor_token
__version__ = "0.1.0"
