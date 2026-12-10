import pandas as pd

from engine.config import _apply_orchestrator
from engine.engine_defaults import DEFAULT_JOBDROP_SITES, DEFAULT_JOBSPY_SITES
from engine.normalize import COMMON_COLUMNS, dedupe, normalize_all, to_common
from engine.sweep_config import (
    enabled_engine_names,
    migrate_legacy_platforms,
    normalize_sources,
    validate_sources,
)


def test_legacy_profile_defaults_to_jobspy_and_ats():
    profile = {
        "sources": {"jobspy": {"linkedin": True, "indeed": False}},
        "platforms": {"greenhouse": True, "ashby": True, "lever": True, "workable": True},
    }
    runtime = normalize_sources(profile)
    assert runtime["enabled"] == ["jobspy", "ats"]
    assert runtime["legacy_platforms"] is True
    assert runtime["engines"]["jobspy"]["sites"] == ["linkedin", "glassdoor", "zip_recruiter"]


def test_legacy_sites_list_is_preserved():
    runtime = normalize_sources({"sources": {"jobspy": {"sites": ["indeed"]}}})
    assert runtime["engines"]["jobspy"]["sites"] == ["indeed"]


def test_seed_lists_are_off_for_new_profiles_but_named_boards_run():
    from engine.sweep_config import normalize_sources

    seedless = normalize_sources({"search": {"location": "London, United Kingdom"}})
    assert seedless["engines"]["ats"]["sources"]["seed_lists"]["enabled"] is False
    assert "ats" in seedless["enabled"]

    named = normalize_sources(
        {"sources": {"greenhouse": {"boards": ["example"]}}}
    )
    assert "ats" in named["enabled"]
    assert named["engines"]["ats"]["sources"]["seed_lists"]["enabled"] is False


def test_seedless_openroles_requires_explicit_companies():
    runtime = normalize_sources(
        {
            "sources": {
                "enabled": ["openroles"],
                "seed_lists": {"enabled": False},
            }
        }
    )

    assert "openroles" in runtime["enabled"]
    errors = validate_sources({"openroles": runtime["engines"]["openroles"]})
    assert errors and "companies" in errors[0]


def test_enabled_list_preserves_order():
    runtime = normalize_sources(
        {"sources": {"enabled": ["openroles", "jobspy"], "openroles": {"companies": ["figma"]}}}
    )
    assert runtime["enabled"] == ["jobspy", "openroles"]


def test_enabled_false_disables_an_engine():
    runtime = normalize_sources(
        {"sources": {"enabled": ["jobspy", "jobdrop"], "jobdrop": {"enabled": False}}}
    )
    assert runtime["enabled"] == ["jobspy"]


def test_unknown_engine_warns_and_is_dropped(caplog):
    runtime = normalize_sources({"sources": {"enabled": ["jobspy", "mystery"]}})
    assert runtime["enabled"] == ["jobspy"]
    assert "Unknown job engine" in caplog.text


def test_auto_enable_reads_the_openroles_seed_file():
    runtime = normalize_sources({"sources": {"openroles": {"enabled": True}}})
    assert "openroles" in runtime["enabled"]
    assert runtime["engines"]["openroles"]["companies"]


def test_auto_enable_declines_openroles_with_an_explicit_empty_list():
    runtime = normalize_sources(
        {"sources": {"openroles": {"enabled": True, "companies": []}}}
    )
    assert "openroles" not in runtime["enabled"]
    assert runtime["enabled"] == ["jobspy"]


def test_optional_engines_auto_enable_with_inputs():
    runtime = normalize_sources(
        {
            "sources": {
                "openroles": {"enabled": True, "companies": ["figma"]},
            }
        }
    )
    assert "openroles" in runtime["enabled"]


def test_apify_is_gone():
    """A paid engine has no place in a free tool. Its LinkedIn actor was
    redundant: JobSpy reads LinkedIn without a key."""
    from engine.adapters import ADAPTERS
    from engine.engines import ENGINE_CATALOG
    from engine.sweep_config import normalize_sources

    assert "apify" not in ADAPTERS
    assert "apify" not in ENGINE_CATALOG
    assert "apify" not in normalize_sources({})["engines"]


def test_cache_and_orchestrator_defaults():
    runtime = normalize_sources({})
    assert runtime["cache"]["enabled"] is True
    assert runtime["cache"]["ttl_seconds"] == 3600
    assert runtime["orchestrator"]["timeout_per_source_seconds"] == 180
    assert runtime["orchestrator"]["circuit_breaker"]["failure_threshold"] == 5


def test_cache_and_orchestrator_overrides():
    runtime = normalize_sources(
        {
            "cache": {"enabled": False, "ttl_seconds": 60},
            "orchestrator": {"timeout_per_source_seconds": 30, "circuit_breaker": {"cooldown_seconds": 5}},
        }
    )
    assert runtime["cache"] == {"enabled": False, "ttl_seconds": 60, "path": None}
    assert runtime["orchestrator"]["timeout_per_source_seconds"] == 30
    assert runtime["orchestrator"]["circuit_breaker"]["failure_threshold"] == 5
    assert runtime["orchestrator"]["circuit_breaker"]["cooldown_seconds"] == 5


def test_the_overlap_switch_reaches_the_runtime():
    """`parallel_engines` and the stagger survive normalization.

    Both are read from `runtime["orchestrator"]`, so a key that normalization
    dropped would make the profile setting do nothing.
    """
    runtime = normalize_sources(
        {"orchestrator": {"parallel_engines": False, "engine_stagger_seconds": 0}}
    )

    assert runtime["orchestrator"]["parallel_engines"] is False
    assert runtime["orchestrator"]["engine_stagger_seconds"] == 0


def test_the_wizard_keeps_an_orchestrator_setting_it_does_not_ask_about():
    """The orchestrator step writes four answers, not the whole block."""
    profile = {"orchestrator": {"parallel_engines": False, "engine_stagger_seconds": 0}}

    _apply_orchestrator(
        profile,
        {"timeout_per_source_seconds": 45, "circuit_breaker": {"failure_threshold": 2}},
    )

    assert profile["orchestrator"]["parallel_engines"] is False
    assert profile["orchestrator"]["engine_stagger_seconds"] == 0
    assert profile["orchestrator"]["timeout_per_source_seconds"] == 45
    assert profile["orchestrator"]["circuit_breaker"] == {"failure_threshold": 2}


def test_history_defaults():
    history = normalize_sources({})["history"]

    assert history == {
        "enabled": True,
        "retention_days": 4,
        "match": "url+role",
        "path": None,
    }


def test_history_overrides_and_invalid_values_fall_back():
    runtime = normalize_sources(
        {"history": {"enabled": False, "retention_days": 10, "match": "url"}}
    )
    assert runtime["history"]["enabled"] is False
    assert runtime["history"]["retention_days"] == 10
    assert runtime["history"]["match"] == "url"

    invalid = normalize_sources(
        {"history": {"retention_days": "soon", "match": "title"}}
    )["history"]
    assert invalid["retention_days"] == 4
    assert invalid["match"] == "url+role"

    non_mapping = normalize_sources({"history": True})["history"]
    assert non_mapping["enabled"] is True
    assert non_mapping["retention_days"] == 4


def test_migrate_legacy_platforms_list():
    migrated = migrate_legacy_platforms(["linkedin", "indeed"])
    assert migrated == {"enabled": ["jobspy"], "jobspy": {"sites": ["linkedin", "indeed"]}}


def test_migrate_legacy_platforms_empty_falls_back():
    assert migrate_legacy_platforms([])["jobspy"]["sites"] == DEFAULT_JOBSPY_SITES


def test_validate_sources_reports_openroles_companies():
    errors = validate_sources({"openroles": {"companies": []}})
    assert errors and "companies" in errors[0]


def test_validate_sources_accepts_valid_config():
    assert validate_sources({"jobdrop": {"sites": ["linkedin"]}}) == []


def test_enabled_engine_names_helper():
    assert enabled_engine_names({"sources": {"enabled": ["jobdrop"]}}) == ["jobdrop"]
    assert enabled_engine_names({}) == ["jobspy"]


def test_jobdrop_defaults_are_documented_sites():
    runtime = normalize_sources({"sources": {"enabled": ["jobdrop"]}})
    assert runtime["engines"]["jobdrop"]["sites"] == DEFAULT_JOBDROP_SITES


def test_to_common_maps_aliases_and_keeps_extras():
    frame = pd.DataFrame(
        [{"title": "Writer", "job_url": "https://x", "company_name": "Acme", "platform": "Assay"}]
    )
    common = to_common(frame, "jobspy")
    assert list(common.columns)[: len(COMMON_COLUMNS)] == COMMON_COLUMNS
    assert common.iloc[0]["url"] == "https://x"
    assert common.iloc[0]["company"] == "Acme"
    assert common.iloc[0]["platform"] == "Assay"
    assert common.iloc[0]["source"] == "jobspy"
    assert common.iloc[0]["raw"]["title"] == "Writer"


def test_discovered_tenants_are_read_when_seed_lists_are_off(tmp_path, monkeypatch):
    # A discovered line is the user's own sweep output, so a seedless profile
    # must still read it; the seed-list gate only governs the bundled files.
    import engine.sources as sources

    (tmp_path / "greenhouse_discovered.txt").write_text("gitlab\n", encoding="utf-8")
    monkeypatch.setattr(sources, "DATA_DIR", str(tmp_path))
    monkeypatch.setattr(sources, "HARVESTED_DIR", str(tmp_path))

    assert sources.load_discovered("greenhouse") == ["gitlab"]
    assert sources.merge_discovered(["stripe"], "greenhouse") == ["stripe", "gitlab"]


def test_merge_discovered_dedupes_case_insensitively(tmp_path, monkeypatch):
    import engine.sources as sources

    (tmp_path / "ashby_discovered.txt").write_text("Modal\ncamunda\n", encoding="utf-8")
    monkeypatch.setattr(sources, "DATA_DIR", str(tmp_path))
    monkeypatch.setattr(sources, "HARVESTED_DIR", str(tmp_path))

    assert sources.merge_discovered(["modal"], "ashby") == ["modal", "camunda"]


def test_configured_or_seeded_adds_discovered_boards(tmp_path, monkeypatch):
    import engine.discovery as discovery
    import engine.sources as sources

    (tmp_path / "greenhouse_discovered.txt").write_text("gitlab\n", encoding="utf-8")
    monkeypatch.setattr(sources, "HARVESTED_DIR", str(tmp_path))
    monkeypatch.setattr(discovery, "merge_discovered", sources.merge_discovered)

    boards = discovery._configured_or_seeded(
        ["stripe"], lambda **_: [], "greenhouse", "", seed_lists_enabled=False
    )

    assert boards == ["stripe", "gitlab"]


def test_configured_or_seeded_drops_a_board_recorded_dead(tmp_path, monkeypatch):
    import engine.discovery as discovery
    import engine.sources as sources
    from engine import board_health

    (tmp_path / "greenhouse_discovered.txt").write_text("gitlab\n", encoding="utf-8")
    monkeypatch.setattr(sources, "HARVESTED_DIR", str(tmp_path))
    monkeypatch.setattr(discovery, "merge_discovered", sources.merge_discovered)
    monkeypatch.setattr(board_health, "DEFAULT_DATA_DIR", tmp_path)
    board_health.mark_dead("greenhouse", "gitlab", "404 not found", tmp_path)

    boards = discovery._configured_or_seeded(
        ["stripe"], lambda **_: [], "greenhouse", "", seed_lists_enabled=False
    )

    assert boards == ["stripe"]


def test_recheck_boards_restores_a_recorded_dead_board(tmp_path, monkeypatch):
    import engine.discovery as discovery
    import engine.sources as sources
    from engine import board_health

    (tmp_path / "greenhouse_discovered.txt").write_text("gitlab\n", encoding="utf-8")
    monkeypatch.setattr(sources, "HARVESTED_DIR", str(tmp_path))
    monkeypatch.setattr(discovery, "merge_discovered", sources.merge_discovered)
    board_health.mark_dead("greenhouse", "gitlab", "404 not found", tmp_path)

    boards = discovery._configured_or_seeded(
        ["stripe"], lambda **_: [], "greenhouse", "", seed_lists_enabled=False,
        recheck_boards=True,
    )

    assert boards == ["stripe", "gitlab"]


def test_to_common_maps_job_url_direct_to_apply_url():
    # jobdrop parses the employer link off an aggregator page into job_url_direct;
    # Sweepy used to drop it, so the employer's own posting never reached the harvest.
    frame = pd.DataFrame(
        [{"title": "Writer", "job_url": "https://www.dice.com/job-detail/1",
          "job_url_direct": "https://jobs.ashbyhq.com/astronomer/abc"}]
    )
    common = to_common(frame, "jobdrop")

    assert common.iloc[0]["url"] == "https://www.dice.com/job-detail/1"
    assert common.iloc[0]["apply_url"] == "https://jobs.ashbyhq.com/astronomer/abc"


def test_to_common_prefers_an_existing_apply_url_over_job_url_direct():
    frame = pd.DataFrame(
        [{"title": "Writer", "job_url": "https://www.dice.com/job-detail/1",
          "apply_url": "https://employer.example/apply",
          "job_url_direct": "https://jobs.ashbyhq.com/astronomer/abc"}]
    )
    common = to_common(frame, "jobdrop")

    assert common.iloc[0]["apply_url"] == "https://employer.example/apply"


def test_to_common_leaves_apply_url_empty_without_a_direct_link():
    frame = pd.DataFrame([{"title": "Writer", "job_url": "https://x"}])
    common = to_common(frame, "jobspy")

    assert common.iloc[0]["apply_url"] == ""


def test_to_common_joins_a_relative_dice_url_to_its_board():
    # jobdrop's Dice reader returns the search card's href, which is a bare path.
    frame = pd.DataFrame(
        [{"title": "Writer", "job_url": "/job-detail/abc-123", "company": "Acme", "site": "dice"}]
    )
    common = to_common(frame, "jobdrop")
    assert common.iloc[0]["url"] == "https://www.dice.com/job-detail/abc-123"


def test_to_common_leaves_a_relative_url_with_no_known_board_alone():
    frame = pd.DataFrame([{"title": "Writer", "job_url": "/job-detail/abc", "site": "mystery"}])
    common = to_common(frame, "jobdrop")
    assert common.iloc[0]["url"] == "/job-detail/abc"


def test_normalize_all_merges_and_dedupes():
    a = pd.DataFrame(
        [{"title": "Writer", "company": "Acme", "url": "https://x", "location": "NYC"}]
    )
    b = pd.DataFrame(
        [{"title": "Writer", "company": "Acme", "url": "https://x", "location": "NYC", "salary_min": 1}]
    )
    c = pd.DataFrame([{"title": "Editor", "company": "Beta", "url": "https://y"}])
    merged = normalize_all([("jobspy", a, None), ("jobdrop", b, None), ("openroles", c, None)])
    assert len(merged) == 2
    assert set(merged["source"]) == {"jobspy", "openroles"}


def test_normalize_all_dedupes_same_role_from_different_boards():
    first = pd.DataFrame(
        [{
            "title": "Technical Writer",
            "company": "Acme",
            "location": "NYC",
            "url": "https://linkedin.example/jobs/1",
            "platform": "LinkedIn",
        }]
    )
    second = pd.DataFrame(
        [{
            "title": "Technical Writer",
            "company": "Acme",
            "location": "NYC",
            "url": "https://jobs.example.com/technical-writer",
            "platform": "Greenhouse",
        }]
    )

    merged = normalize_all([("jobspy", first, None), ("ats", second, None)])

    assert len(merged) == 1


def test_normalize_all_can_keep_cross_board_duplicates():
    first = pd.DataFrame(
        [{
            "title": "Technical Writer",
            "company": "Acme",
            "location": "NYC",
            "url": "https://linkedin.example/jobs/1",
            "platform": "LinkedIn",
        }]
    )
    second = pd.DataFrame(
        [{
            "title": "Technical Writer",
            "company": "Acme",
            "location": "NYC",
            "url": "https://jobs.example.com/technical-writer",
            "platform": "Greenhouse",
        }]
    )

    merged = normalize_all(
        [("jobspy", first, None), ("ats", second, None)],
        deduplicate=False,
    )

    assert len(merged) == 2


def test_normalize_all_skips_failures():
    merged = normalize_all([("jobspy", None, "timeout")])
    assert merged.empty
    assert list(merged.columns) == COMMON_COLUMNS


def test_dedupe_matches_repeated_urls():
    frame = pd.DataFrame(
        [
            {"title": "Writer", "company": "Acme", "location": "NYC", "url": "https://x"},
            {"title": "Writer", "company": "Acme", "location": "NYC", "url": "https://x"},
        ]
    )
    assert len(dedupe(frame)) == 1


def test_dedupe_matches_details_when_url_is_empty():
    frame = pd.DataFrame(
        [
            {"title": "Writer", "company": "Acme", "location": "NYC", "url": ""},
            {"title": "writer", "company": "acme", "location": "nyc", "url": ""},
            {"title": "Writer", "company": "Acme", "location": "NYC", "url": "https://x"},
            {"title": "Writer", "company": "Acme", "location": "NYC", "url": "https://y"},
        ]
    )
    assert len(dedupe(frame)) == 3
