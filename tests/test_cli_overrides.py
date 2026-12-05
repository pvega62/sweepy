"""The sweep-time flags must reach the pipeline, not stop at the argument parser."""
import argparse
import types

import pytest

import swee
from engine.discovery import build_cache
from engine.sectors import plan_search
from engine.sweep_config import normalize_sources


def _args(**overrides):
    base = dict(
        sources=None,
        jobspy_sites=None,
        hirehunt_sources=None,
        jobdrop_sites=None,
        openroles_companies=None,
        timeout=None,
        cache_ttl=None,
        no_cache=False,
        history_days=None,
        no_history=False,
    )
    base.update(overrides)
    return argparse.Namespace(**base)


def test_no_cache_disables_the_discovery_cache():
    # Regression: --no-cache was parsed, then dropped before the pipeline ran,
    # so a sweep replayed a stale frame and logged "Cache hit".
    profile = {"orchestrator": {}, "cache": {}}
    out = swee._apply_runtime_overrides(profile, _args(no_cache=True))
    assert build_cache(normalize_sources(out)) is None


def test_cache_stays_on_without_the_flag():
    profile = {"orchestrator": {}, "cache": {}}
    out = swee._apply_runtime_overrides(profile, _args())
    assert build_cache(normalize_sources(out)) is not None


def test_timeout_flag_overrides_the_profile():
    profile = {"orchestrator": {"timeout_per_source_seconds": 1500}, "cache": {}}
    out = swee._apply_runtime_overrides(profile, _args(timeout=180))
    assert out["orchestrator"]["timeout_per_source_seconds"] == 180


def test_jobspy_sites_flag_narrows_the_boards():
    profile = {"sources": {"jobspy": {"sites": ["linkedin"]}}, "orchestrator": {}, "cache": {}}
    out = swee._apply_runtime_overrides(profile, _args(jobspy_sites="naukri,bdjobs"))
    assert out["sources"]["jobspy"]["sites"] == ["naukri", "bdjobs"]


def test_sources_flag_replaces_the_enabled_engines():
    profile = {"sources": {"enabled": ["jobspy", "ats"]}, "orchestrator": {}, "cache": {}}
    out = swee._apply_runtime_overrides(profile, _args(sources="jobspy,jobdrop"))
    assert out["sources"]["enabled"] == ["jobspy", "jobdrop"]


def test_no_history_flag_disables_history():
    profile = {"orchestrator": {}, "cache": {}, "history": {"enabled": True}}
    out = swee._apply_runtime_overrides(profile, _args(no_history=True))
    assert out["history"]["enabled"] is False


def test_cli_run_passes_the_overridden_config_to_the_pipeline(monkeypatch, tmp_path):
    """A --no-cache run must hand a disabled cache to the pipeline."""
    profile_file = tmp_path / "profile.yaml"
    profile_file.write_text(
        "name: Tester\n"
        "search:\n"
        "  titles: [Technical Writer]\n"
        "  location: New York, NY\n"
        "sources:\n"
        "  enabled: [jobspy]\n"
        "  jobspy:\n"
        "    sites: [linkedin]\n"
        "orchestrator:\n"
        "  timeout_per_source_seconds: 1500\n",
        encoding="utf-8",
    )

    captured = {}

    def fake_pipeline(**kwargs):
        captured.update(kwargs)
        return {}

    monkeypatch.setattr(swee, "run_sweep_pipeline", fake_pipeline)
    monkeypatch.setattr(swee, "record_last_profile", lambda *_: None)

    swee._run_from_cli(
        str(profile_file),
        use_last=False,
        args=_args(no_cache=True, timeout=180),
    )

    config = captured["profile_dict"]
    assert captured["profile_path"] == str(profile_file)
    assert build_cache(normalize_sources(config)) is None
    assert config["orchestrator"]["timeout_per_source_seconds"] == 180


def test_titles_and_location_flags_reach_a_loaded_profile():
    # Regression: both flags applied only to headless setup, so passing them
    # next to --profile silently kept the profile's own values.
    profile = {"search": {"titles": ["Old Title"], "location": "Boston, MA"}}
    out = swee._apply_runtime_overrides(
        profile, _args(titles="Paralegal, Legal Assistant", location="New York, NY")
    )
    assert out["search"]["titles"] == ["Paralegal", "Legal Assistant"]
    assert out["search"]["location"] == "New York, NY"


def test_area_flags_override_a_loaded_profile():
    profile = {"search": {"location": "Boston, MA"}}
    out = swee._apply_runtime_overrides(
        profile,
        _args(locations="New York, NY; Newark, NJ", zip="11101", radius=25.0, nationwide=False),
    )
    # A comma belongs inside a place name; `;` separates places.
    assert out["search"]["locations"] == ["New York, NY", "Newark, NJ"]
    assert out["search"]["zip"] == "11101"
    assert out["search"]["radius_miles"] == 25.0
    assert out["search"]["nationwide"] is False


def test_missing_area_flags_leave_the_profile_search_alone():
    profile = {"search": {"location": "Boston, MA"}}
    out = swee._apply_runtime_overrides(profile, _args())
    assert out["search"] == {"location": "Boston, MA"}


def test_sector_flag_fills_the_title_list():
    # A profile with no titles still runs when a sector names the field.
    profile = {"search": {"location": "New York, NY"}}
    out = swee._apply_runtime_overrides(profile, _args(sector="53"))
    planned = plan_search(out["search"])
    assert out["search"]["sectors"] == ["53"]
    assert len(planned["queries"]) == 7
    assert len(planned["titles"]) == 37


def test_sector_flag_accepts_a_stack_and_all():
    stacked = swee._apply_runtime_overrides({"search": {}}, _args(sector="53,43"))
    assert stacked["search"]["sectors"] == ["53", "43"]

    everything = swee._apply_runtime_overrides({"search": {}}, _args(sector="all"))
    assert len(plan_search(everything["search"])["sectors"]) == 23


def test_sector_flag_adds_to_a_manual_title_list():
    profile = {"search": {"titles": ["dock lead"]}}
    out = swee._apply_runtime_overrides(profile, _args(sector="53"))
    planned = plan_search(out["search"])
    assert "dock lead" in planned["queries"]
    assert len(planned["queries"]) == 8


def test_bad_sector_fails_before_the_sweep():
    out = swee._apply_runtime_overrides({"search": {}}, _args(sector="99"))
    with pytest.raises(ValueError) as err:
        plan_search(out["search"])
    assert "99" in str(err.value)
