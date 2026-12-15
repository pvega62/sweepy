"""Board ownership, the routing split, and the top-up plan.

Routing removes the duplicate board queries that Part 3 of the performance audit
measured: five boards appeared in both JobSpy and JobDrop, which cost 60
duplicate board queries per 12-title sweep and tripped LinkedIn's throttler.
The tests pin both halves: the split that removes the duplicates, and the top-up
that restores a board whose owner came back empty.
"""

from __future__ import annotations

from engine import routing
from engine.sweep_config import normalize_sources


def test_partition_gives_each_shared_board_one_owner():
    jobspy, jobdrop, moved = routing.partition(
        ["linkedin", "indeed", "glassdoor", "zip_recruiter", "google"],
        ["linkedin", "indeed", "glassdoor", "adzuna", "jooble"],
    )
    assert jobspy == ["linkedin", "glassdoor", "zip_recruiter", "google"]
    assert jobdrop == ["indeed", "adzuna", "jooble"]
    assert moved["jobspy"] == ["indeed"]
    assert moved["jobdrop"] == ["linkedin", "glassdoor"]


def test_a_board_only_one_engine_lists_stays_with_that_engine():
    """Removing it would delete coverage, because a duplicate needs two lists."""
    jobspy, jobdrop, moved = routing.partition(["google"], ["indeed"])
    assert jobspy == ["google"]
    assert jobdrop == ["indeed"]
    assert moved == {"jobspy": [], "jobdrop": []}


def test_an_owner_that_is_not_running_keeps_the_board_with_the_other_engine():
    jobspy, jobdrop, moved = routing.partition(
        ["linkedin", "careerbuilder"], ["linkedin"], active={"jobdrop"}
    )
    assert jobspy == ["linkedin", "careerbuilder"]
    assert jobdrop == ["linkedin"]
    assert moved == {"jobspy": [], "jobdrop": []}


def test_partition_leaves_a_board_outside_the_table_alone():
    jobspy, jobdrop, moved = routing.partition(["linkedin", "careerbuilder"], ["dice"])
    assert jobspy == ["linkedin", "careerbuilder"]
    assert jobdrop == ["dice"]
    assert moved == {"jobspy": [], "jobdrop": []}


def test_partition_never_empties_a_list_by_guessing():
    """A board the table does not name keeps the engine that was given it."""
    assert routing.owner("careerbuilder") == ""
    assert routing.partition(["careerbuilder"], ["careerbuilder"])[0] == ["careerbuilder"]


def _profile(sources: dict) -> dict:
    return {
        "search": {"location": "New York, NY"},
        "sources": sources,
    }


def _sources(**extra) -> dict:
    sources = {
        "enabled": ["jobspy", "jobdrop"],
        "jobspy": {"sites": ["linkedin", "indeed", "glassdoor", "zip_recruiter"]},
        "jobdrop": {"sites": ["linkedin", "indeed", "glassdoor", "builtin"]},
    }
    sources.update(extra)
    return sources


def test_routing_off_keeps_both_lists_untouched():
    runtime = normalize_sources(_profile(_sources()))
    assert runtime["engines"]["jobspy"]["sites"] == [
        "linkedin",
        "indeed",
        "glassdoor",
        "zip_recruiter",
    ]
    assert runtime["engines"]["jobdrop"]["sites"] == [
        "linkedin",
        "indeed",
        "glassdoor",
        "builtin",
    ]
    assert runtime["routing"] == {"enabled": False, "moved": {}, "before": {}}


def test_routing_on_splits_the_shared_boards():
    runtime = normalize_sources(_profile(_sources(routing={"enabled": True})))
    assert runtime["engines"]["jobspy"]["sites"] == [
        "linkedin",
        "glassdoor",
        "zip_recruiter",
    ]
    assert runtime["engines"]["jobdrop"]["sites"] == ["indeed", "builtin"]
    assert runtime["routing"]["enabled"] is True
    assert runtime["routing"]["moved"]["jobspy"] == ["indeed"]
    assert runtime["routing"]["moved"]["jobdrop"] == ["linkedin", "glassdoor"]


def test_routing_turns_off_an_engine_whose_boards_all_belong_to_the_other():
    """An enabled engine with no sites would fall back to its library defaults."""
    runtime = normalize_sources(
        _profile(
            _sources(
                jobspy={"sites": ["indeed"]},
                jobdrop={"sites": ["indeed", "builtin"]},
                routing={"enabled": True},
            )
        )
    )
    assert runtime["engines"]["jobspy"]["sites"] == []
    assert "jobspy" not in runtime["enabled"]
    assert "jobdrop" in runtime["enabled"]
    assert runtime["routing"]["before"]["jobspy"] == ["indeed"]


def test_a_zero_row_board_gets_a_top_up_plan():
    plan = routing.top_up_plan(
        {"linkedin": 0, "glassdoor": 4, "indeed": 9},
        jobspy_sites=["linkedin", "glassdoor"],
        jobdrop_sites=["linkedin", "indeed", "builtin"],
        enabled=["jobspy", "jobdrop"],
    )
    assert plan == [("linkedin", "jobdrop")]


def test_a_board_that_answered_is_never_topped_up():
    plan = routing.top_up_plan(
        {"linkedin": 10},
        jobspy_sites=["linkedin"],
        jobdrop_sites=["linkedin"],
        enabled=["jobspy", "jobdrop"],
    )
    assert plan == []


def test_a_board_the_owner_never_asked_is_not_a_shortfall():
    plan = routing.top_up_plan(
        {},
        jobspy_sites=["linkedin"],
        jobdrop_sites=["linkedin"],
        enabled=["jobspy", "jobdrop"],
    )
    assert plan == []


def test_a_board_outside_the_search_market_is_not_topped_up():
    plan = routing.top_up_plan(
        {"naukri": 0},
        jobspy_sites=["naukri"],
        jobdrop_sites=["naukri"],
        enabled=["jobspy", "jobdrop"],
        serves=lambda board: False,
    )
    assert plan == []


def test_a_disabled_sibling_cannot_top_up():
    plan = routing.top_up_plan(
        {"linkedin": 0},
        jobspy_sites=["linkedin"],
        jobdrop_sites=["linkedin"],
        enabled=["jobspy"],
    )
    assert plan == []


def test_a_board_missing_from_the_sibling_list_is_not_topped_up():
    plan = routing.top_up_plan(
        {"linkedin": 0},
        jobspy_sites=["linkedin"],
        jobdrop_sites=["indeed"],
        enabled=["jobspy", "jobdrop"],
    )
    assert plan == []


def test_google_has_no_top_up_because_it_guards_its_page():
    assert routing.sibling("google") == ""


def test_a_throttled_board_is_topped_up_even_when_the_owner_returned_rows():
    """Measured 2026-12-11: JobSpy got 20 rows from a throttled LinkedIn while
    JobDrop reached 223 from the same board. Twenty is not zero, so a zero-row
    rule left three roles out of the report."""
    plan = routing.top_up_plan(
        {"linkedin": 20, "glassdoor": 187},
        jobspy_sites=["linkedin", "glassdoor"],
        jobdrop_sites=["linkedin"],
        enabled=["jobspy", "jobdrop"],
        throttled={"linkedin"},
    )
    assert plan == [("linkedin", "jobdrop")]


def test_a_throttled_board_without_a_sibling_stays_put():
    plan = routing.top_up_plan(
        {"google": 0},
        jobspy_sites=["google"],
        jobdrop_sites=["google"],
        enabled=["jobspy", "jobdrop"],
        throttled={"google"},
    )
    assert plan == []


def test_a_throttled_board_outside_the_market_is_still_not_topped_up():
    plan = routing.top_up_plan(
        {"bayt": 4},
        jobspy_sites=["bayt"],
        jobdrop_sites=["bayt"],
        enabled=["jobspy", "jobdrop"],
        serves=lambda board: False,
        throttled={"bayt"},
    )
    assert plan == []


def test_learned_owners_flips_when_sibling_delivers_more_than_ratio():
    owners = routing.learned_owners(
        {
            "linkedin": {"jobspy": 1.6, "jobdrop": 18.0},
            "glassdoor": {"jobspy": 15.0, "jobdrop": 16.0},  # within 1.25x noise band
        }
    )
    assert owners["linkedin"] == "jobdrop"
    assert owners["glassdoor"] == "jobspy"
    # Sibling automatically flips to the other engine.
    assert routing.sibling("linkedin", owners) == "jobspy"
    assert routing.sibling("google", owners) == ""


def test_refused_sibling_is_skipped_in_top_up_plan():
    plan = routing.top_up_plan(
        {"linkedin": 20},
        jobspy_sites=["linkedin"],
        jobdrop_sites=["linkedin"],
        enabled=["jobspy", "jobdrop"],
        throttled={"linkedin"},
        refused_pairs={("jobdrop", "linkedin")},
    )
    assert plan == []


def test_board_yields_round_trip_and_ttl(tmp_path):
    from engine import board_health

    board_health.record_board_yields(
        {"linkedin": {"jobspy": 2.0, "jobdrop": 18.0}},
        data_dir=tmp_path,
        max_history=2,
    )
    board_health.record_board_yields(
        {"linkedin": {"jobspy": 4.0, "jobdrop": 20.0}},
        data_dir=tmp_path,
        max_history=2,
    )
    board_health.record_board_yields(
        {"linkedin": {"jobspy": 6.0}},
        data_dir=tmp_path,
        max_history=2,
    )
    avg = board_health.load_board_yields(data_dir=tmp_path)
    # max_history=2 keeps [4.0, 6.0] -> avg 5.0 for jobspy; [18.0, 20.0] -> 19.0 for jobdrop
    assert avg["linkedin"]["jobspy"] == 5.0
    assert avg["linkedin"]["jobdrop"] == 19.0
    # ttl_days=0 treats today's entries as expired
    assert board_health.load_board_yields(data_dir=tmp_path, ttl_days=0) == {}
