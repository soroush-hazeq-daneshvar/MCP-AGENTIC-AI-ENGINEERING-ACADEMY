"""The battery's suite — 07-09's scenarios as pytest (imported from the
battery module: one source, two runners — the pytest for CI, the CLI
for the demo's rendering)."""
from fleet_team_distributed.battery import (
    test_battery_scope_metadata, test_changed_card_pin_refusal,
    test_crash_loop_budget, test_crash_window_reconstructs,
    test_elevation_expiry_enforced, test_honest_vendor_twin,
    test_lying_vendor_full_walk, test_overclaiming_card_refused,
    test_poison_replay_past_window, test_probing_overasker_pattern,
    test_replay_honest_in_window, test_two_record_lie_joins,
    test_zombie_probe_distinguishes)
