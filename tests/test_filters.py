"""Tests for the shift, schedule, and credential filters."""

from __future__ import annotations

from engine.filters import (
    canonical_shift,
    describe,
    detect_shifts,
    filter_jobs,
    mentions_any,
    _term_pattern,
    wanted_shifts,
)


def _job(title="Warehouse Supervisor", body="", **extra):
    job = {"title": title, "description": body, "url": f"https://example.com/{abs(hash(title + body))}"}
    job.update(extra)
    return job


# ---------------------------------------------------------------------------
# Shift detection
# ---------------------------------------------------------------------------


def test_canonical_shift_folds_every_word_for_the_same_shift():
    assert canonical_shift("1st") == "first"
    assert canonical_shift("First") == "first"
    assert canonical_shift("graveyard") == "third"
    assert canonical_shift("overnight") == "third"
    assert canonical_shift("part time") == "part-time"
    assert canonical_shift("nonsense") == ""


def test_detect_reads_numbered_and_named_shifts():
    assert detect_shifts("This is a 3rd shift role") == ["third"]
    assert detect_shifts("Night shift available") == ["third"]
    assert detect_shifts("1st shift, weekends required") == ["first", "weekend"]
    assert detect_shifts("Monday to Friday, 9 to 5") == []


def test_evening_counts_as_the_second_shift():
    assert canonical_shift("evenings") == "second"
    assert detect_shifts("Evening shift, 3pm to 11pm") == ["second"]
    assert detect_shifts("Evenings and weekends") == ["second", "weekend"]


def test_rotating_needs_a_shift_word():
    assert detect_shifts("Rotating shifts, 4 on 4 off") == ["rotating"]
    assert detect_shifts("Shift rotation between three sites") == ["rotating"]
    assert detect_shifts("Rotating stock in the warehouse") == []


def test_wanted_shifts_deduplicates_and_warns(caplog):
    assert wanted_shifts(["1st", "first", "weekends", "bogus"]) == ["first", "weekend"]
    assert "bogus" in caplog.text


# ---------------------------------------------------------------------------
# Shift filter
# ---------------------------------------------------------------------------


def test_a_posting_naming_an_unwanted_shift_is_dropped():
    jobs = [
        _job("Warehouse Supervisor", "3rd shift, Sunday to Thursday"),
        _job("Warehouse Supervisor", "1st shift, Monday to Friday"),
    ]
    kept, summary = filter_jobs(jobs, shifts=["first"])

    assert len(kept) == 1
    assert kept[0]["description"].startswith("1st shift")
    assert summary["shift_dropped"] == 1
    assert summary["shift_guard"] is False


def test_a_posting_that_names_no_shift_stays():
    jobs = [_job("Inventory Control Manager", "Own cycle counts and accuracy.")]
    kept, summary = filter_jobs(jobs, shifts=["first"])

    assert len(kept) == 1
    assert summary["shift_dropped"] == 0


def test_the_body_decides_even_when_the_title_is_silent():
    jobs = [
        _job("Operations Lead", "Schedule: 2nd shift, 3pm-11pm."),
        _job("Operations Lead", "Schedule: 1st shift, 7am-3pm."),
    ]
    kept, _ = filter_jobs(jobs, shifts=["first"])

    assert len(kept) == 1
    assert "1st shift" in kept[0]["description"]


def test_a_schedule_token_lands_on_the_schedule_axis_in_either_key():
    jobs = [_job("Picker", "Seasonal weekend work.")]
    kept, summary = filter_jobs(jobs, shifts=["weekend"], schedules=["seasonal"])

    assert len(kept) == 1
    assert summary["schedules"] == ["seasonal", "weekend"]
    assert summary["shifts"] == []
    assert summary["shift_dropped"] == 0


def test_full_time_never_trips_the_shift_filter():
    jobs = [
        _job("Order Picker", "Full-time, Monday to Friday."),
        _job("Order Picker", "3rd shift, Sunday to Thursday."),
    ]
    kept, summary = filter_jobs(jobs, shifts=["first", "second"])

    assert [job["description"] for job in kept] == ["Full-time, Monday to Friday."]
    assert summary["shift_dropped"] == 1


def test_the_schedule_filter_keeps_a_posting_that_fits_one_allowed_pattern():
    jobs = [
        _job("Picker", "Full-time and weekend availability."),
        _job("Picker", "Part-time evenings."),
    ]
    kept, summary = filter_jobs(jobs, schedules=["full-time"])

    assert [job["description"] for job in kept] == ["Full-time and weekend availability."]
    assert summary["schedule_dropped"] == 1
    assert summary["shift_dropped"] == 0


def test_the_schedule_filter_refuses_to_empty_the_sweep():
    jobs = [_job("Picker", "Part-time only.")]
    kept, summary = filter_jobs(jobs, schedules=["full-time"])

    assert len(kept) == 1
    assert summary["schedule_guard"] is True
    assert summary["schedule_dropped"] == 0
    assert "Schedule filter" in describe(summary)[0]


def test_the_filter_refuses_to_empty_the_sweep():
    jobs = [_job("Picker", "3rd shift only")]
    kept, summary = filter_jobs(jobs, shifts=["first"])

    assert len(kept) == 1
    assert summary["shift_guard"] is True
    assert summary["shift_dropped"] == 0
    assert "kept" in describe(summary)[0]


def test_no_configured_shift_leaves_everything_alone():
    jobs = [_job("Picker", "3rd shift only")]
    kept, summary = filter_jobs(jobs, shifts=[])

    assert len(kept) == 1
    assert summary["shifts"] == []


# ---------------------------------------------------------------------------
# Credentials
# ---------------------------------------------------------------------------


def test_cdl_matcher_accepts_the_spellings_boards_use():
    pattern = _term_pattern("CDL-A")
    for text in ("CDL-A required", "a CDL A licence", "valid cdl/a", "Class A CDL-A"):
        assert pattern.search(text), text


def test_osha_matcher_accepts_a_dash():
    pattern = _term_pattern("OSHA 30")
    assert pattern.search("OSHA-30 certified")
    assert not pattern.search("OSHA 10 certified")


def test_forklift_matches_plurals_and_compounds():
    pattern = _term_pattern("forklift")
    assert pattern.search("Forklifts and pallet jacks")
    assert pattern.search("forklift-certified")


def test_an_excluded_credential_drops_the_posting():
    jobs = [
        _job("Delivery Driver", "Must hold a CDL-A."),
        _job("Warehouse Supervisor", "Forklift experience preferred."),
    ]
    kept, summary = filter_jobs(jobs, credentials_excluded=["CDL-A"])

    assert [job["title"] for job in kept] == ["Warehouse Supervisor"]
    assert summary["credentials_dropped"] == 1


def test_a_required_credential_keeps_only_postings_that_name_it():
    jobs = [
        _job("Forklift Operator", "Forklift certification required."),
        _job("Inventory Clerk", "Count stock."),
    ]
    kept, summary = filter_jobs(jobs, credentials_required=["forklift"])

    assert [job["title"] for job in kept] == ["Forklift Operator"]
    assert summary["credentials_required"] == ["forklift"]


def test_the_credential_filter_refuses_to_empty_the_sweep():
    jobs = [_job("Picker", "No licences mentioned here.")]
    kept, summary = filter_jobs(jobs, credentials_required=["forklift"])

    assert len(kept) == 1
    assert summary["credentials_guard"] is True
    assert summary["credentials_dropped"] == 0


def test_title_and_body_both_count():
    jobs = [_job("Forklift Trainer", "")]
    kept, _ = filter_jobs(jobs, credentials_required=["forklift"])

    assert len(kept) == 1


def test_mentions_any_names_every_hit():
    patterns = [("forklift", _term_pattern("forklift")), ("OSHA 30", _term_pattern("OSHA 30"))]
    assert mentions_any("Forklift and OSHA 30", patterns) == ["forklift", "OSHA 30"]


# ---------------------------------------------------------------------------
# Reporting
# ---------------------------------------------------------------------------


def test_describe_reports_each_drop_with_its_terms():
    jobs = [
        _job("A", "3rd shift"),
        _job("B", "1st shift"),
        _job("C", "1st shift, CDL-A required"),
    ]
    _, summary = filter_jobs(jobs, shifts=["first"], credentials_excluded=["CDL-A"])
    lines = "\n".join(describe(summary))

    assert "Shift filter: removed 1 postings naming a shift you did not list (first)" in lines
    assert "Credential filter: removed 1 postings (CDL-A)" in lines


def test_describe_is_silent_when_nothing_is_configured():
    _, summary = filter_jobs([_job()])
    assert describe(summary) == []
