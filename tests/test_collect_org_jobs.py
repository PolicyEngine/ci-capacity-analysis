"""Offline checks for fetching and resuming collections."""

import json
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
import collect_org_jobs as collector
import org_concurrency as concurrency


def test_missing_jobs_page_does_not_finish_collection(monkeypatch):
    responses = iter([{"jobs": [{"id": i} for i in range(100)], "total_count": 101}, None])
    monkeypatch.setattr(collector, "rest", lambda path: next(responses))
    with pytest.raises(RuntimeError, match="page 2"):
        collector.jobs_of("example", 1)


def test_short_jobs_response_is_rejected(monkeypatch):
    monkeypatch.setattr(collector, "rest", lambda path: {"jobs": [], "total_count": 1})
    with pytest.raises(RuntimeError, match="Incomplete jobs response"):
        collector.jobs_of("example", 1)


def test_truncated_run_search_is_rejected(monkeypatch):
    monkeypatch.setattr(collector, "rest", lambda path: {"workflow_runs": [], "total_count": 1000})
    with pytest.raises(RuntimeError, match="caps this search"):
        collector.runs_on("example", "2026-10-09")


def test_short_run_search_is_rejected(monkeypatch):
    monkeypatch.setattr(collector, "rest", lambda path: {"workflow_runs": [], "total_count": 1})
    with pytest.raises(RuntimeError, match="Incomplete workflow-run response"):
        collector.runs_on("example", "2026-10-09")


def test_empty_saved_run_is_retried(tmp_path):
    path = tmp_path / "saved.jsonl"
    records = [{"id": 1, "jobs": [{"status": "completed"}]}, {"id": 2, "jobs": []}]
    path.write_text("".join(json.dumps(record) + "\n" for record in records))
    assert collector.saved_ids(path) == {1}


def test_partial_raw_collection_cannot_overwrite_saved_snapshot(tmp_path, monkeypatch):
    (tmp_path / "jobs-policyengine-us.jsonl").write_text("{}\n")
    monkeypatch.setattr(concurrency, "RAW", str(tmp_path))
    monkeypatch.setattr(sys, "argv", ["org_concurrency.py", "--from-raw"])
    with pytest.raises(SystemExit, match="2"):
        concurrency.main()
