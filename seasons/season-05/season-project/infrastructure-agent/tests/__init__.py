"""The project's test suite — the controls, proven offline.

conftest provides the assembly fixtures: the ScriptedReasoner, the
in-process fleet bridge channel, and the fully wired AgentRuntime.
Every test is deterministic (the scripted reasoner; no network).
"""
