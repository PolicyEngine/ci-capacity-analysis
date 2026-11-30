"""wait_without_cap_held drops only the capped-suite jobs in runs created after #10231 merged.

A run created before the caps keeps its Baseline and Contrib jobs; a run created after them keeps
only its other jobs; the median and share come from what stays.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
import analyze_ci


def job(name, created, started):
    return {"name": name, "status": "completed", "conclusion": "success", "run_attempt": 1,
            "created_at": created, "started_at": started, "completed_at": "2026-10-16T23:00:00Z",
            "runner_name": "yes"}


def test_only_capped_suite_jobs_in_capped_runs_drop_out():
    before_caps = {"created_at": "2026-10-15T10:00:00Z", "jobs": [
        job("Baseline tests / Full Suite - Baseline (1)", "2026-10-15T10:00:00Z", "2026-10-15T10:20:00Z"),  # 20 min
        job("Lint", "2026-10-15T10:00:00Z", "2026-10-15T10:02:00Z"),  # 2 min
    ]}
    with_caps = {"created_at": "2026-10-16T10:00:00Z", "jobs": [
        job("Contrib tests / Full Suite - Contrib (3)", "2026-10-16T10:00:00Z", "2026-10-16T11:40:00Z"),  # 100 min, dropped
        job("Lint", "2026-10-16T10:00:00Z", "2026-10-16T10:08:00Z"),  # 8 min
    ]}
    out = analyze_ci.wait_without_cap_held([before_caps, with_caps])
    assert out["runs"] == 2
    assert out["jobs"] == 3
    assert out["median"] == 8
    assert abs(out["share_over_5"] - 2 / 3) < 1e-12


def test_rest_runner_minutes_requires_every_first_attempt_shard_to_pass():
    shard = job("Python tests / Full Suite - Rest (Python shard 1)",
                "2026-10-16T20:00:00Z", "2026-10-16T22:00:00Z")
    skipped = {**shard, "name": "Full Suite - Rest (Python shard 2)",
               "runner_name": None, "conclusion": "skipped"}
    rerun = {**shard, "run_attempt": 2}
    assert analyze_ci.rest_runner_minutes(
        [{"jobs": [shard, rerun]}, {"jobs": [shard, skipped]}]
    ) == {"runs": 1, "median": 60}
