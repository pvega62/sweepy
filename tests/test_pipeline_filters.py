"""Pipeline wiring for the shift, credential, and handoff settings."""

from __future__ import annotations

import swee
from tests.test_swee import _mock_engine, _profile


def _warehouse_jobs():
    return [
        {
            "title": "Warehouse Supervisor",
            "company": "Night Owl Logistics",
            "location": "New York, NY",
            "match_score": 80,
            "url": "https://example.com/1",
            "description": "3rd shift, Sunday to Thursday. Forklift a plus.",
        },
        {
            "title": "Warehouse Supervisor",
            "company": "Harbor Freight Co",
            "location": "New York, NY",
            "match_score": 70,
            "url": "https://example.com/2",
            "description": "1st shift, Monday to Friday.",
        },
    ]


def _mock(monkeypatch, jobs):
    """Mock the engines, then score whatever list the pipeline hands over.

    ``test_swee._mock_engine`` returns its captured list whatever it is given,
    which hides a re-score after filtering.
    """
    _mock_engine(monkeypatch, jobs)
    monkeypatch.setattr(swee, "score_jobs", lambda rows, *a, **k: (rows, ["python"]))


def test_pipeline_drops_a_posting_that_names_an_unwanted_shift(tmp_path, monkeypatch):
    _mock(monkeypatch, _warehouse_jobs())
    profile = _profile(str(tmp_path))
    profile["search"]["shifts"] = ["first"]

    result = swee.run_sweep_pipeline(profile_dict=profile, include_roles=True)

    assert result["active_count"] == 1
    assert result["filtered"]["shift_dropped"] == 1
    assert result["roles"][0]["company"] == "Harbor Freight Co"


def test_pipeline_reports_the_shift_drop_as_a_filter_not_a_coverage_gap(
    tmp_path, monkeypatch
):
    _mock(monkeypatch, _warehouse_jobs())
    profile = _profile(str(tmp_path))
    profile["search"]["shifts"] = ["first"]

    result = swee.run_sweep_pipeline(profile_dict=profile)
    entries = [entry for entry in result["skipped_sources"] if entry.get("name") == "shift"]

    assert entries
    assert entries[0]["kind"] == "filter"


def test_pipeline_drops_a_posting_that_demands_an_excluded_credential(tmp_path, monkeypatch):
    jobs = _warehouse_jobs()
    jobs[1]["description"] = "1st shift. CDL-A required."
    _mock(monkeypatch, jobs)
    profile = _profile(str(tmp_path))
    profile["search"]["credentials_excluded"] = ["CDL-A"]

    result = swee.run_sweep_pipeline(profile_dict=profile)

    assert result["active_count"] == 1
    assert result["filtered"]["credentials_dropped"] == 1


def test_pipeline_leaves_every_posting_when_the_filter_matches_none(tmp_path, monkeypatch):
    _mock(monkeypatch, _warehouse_jobs())
    profile = _profile(str(tmp_path))
    profile["search"]["shifts"] = ["second"]

    result = swee.run_sweep_pipeline(profile_dict=profile)

    assert result["active_count"] == 2
    assert result["filtered"]["shift_guard"] is True


def test_pipeline_reports_a_schedule_drop_under_its_own_name(tmp_path, monkeypatch):
    jobs = _warehouse_jobs()
    jobs[1]["description"] = "Part-time, 1st shift."
    _mock(monkeypatch, jobs)
    profile = _profile(str(tmp_path))
    profile["search"]["schedules"] = ["full-time"]

    result = swee.run_sweep_pipeline(profile_dict=profile)
    entries = [
        entry for entry in result["skipped_sources"] if entry.get("name") == "schedule"
    ]

    assert result["active_count"] == 1
    assert result["filtered"]["schedule_dropped"] == 1
    assert entries and entries[0]["kind"] == "filter"


def test_pipeline_emits_handoff_links_for_the_blocked_channels(tmp_path, monkeypatch):
    _mock(monkeypatch, _warehouse_jobs())

    result = swee.run_sweep_pipeline(profile_dict=_profile(str(tmp_path)))

    assert result["handoff"]
    assert {link["source"] for link in result["handoff"]} >= {"Indeed", "ZipRecruiter"}
    assert all("Writer" in link["title"] for link in result["handoff"])


def test_pipeline_can_turn_the_handoff_block_off(tmp_path, monkeypatch):
    _mock(monkeypatch, _warehouse_jobs())
    profile = _profile(str(tmp_path))
    profile["report"] = {"handoff": False}

    result = swee.run_sweep_pipeline(profile_dict=profile)

    assert result["handoff"] == []


def test_pipeline_honors_the_handoff_title_cap(tmp_path, monkeypatch):
    _mock(monkeypatch, _warehouse_jobs())
    profile = _profile(str(tmp_path))
    profile["search"]["titles"] = ["Writer", "Editor", "Indexer"]
    profile["report"] = {"handoff": True, "handoff_titles": 1}

    result = swee.run_sweep_pipeline(profile_dict=profile)

    assert {link["title"] for link in result["handoff"]} == {"Writer"}
