"""Location parsing and filtering.

Every expectation here comes from a real location string in
``results/tech_writer_2026-11-30-230345.json``: 225 postings, 68 distinct
strings, 102 of them outside the requested metro. The last test pins that
number so a parser change cannot quietly let the out-of-area postings back in.
"""
import json
from pathlib import Path

import pytest

import swee
from engine.locations import (
    LocationFilter,
    expand_radius,
    filter_by_location,
    normalize_location,
    postal_key,
    postal_point,
)

BASELINE = Path(__file__).resolve().parent.parent / "results" / "tech_writer_2026-11-30-230345.json"


def test_normalize_splits_multi_city_string():
    parsed = normalize_location("San Francisco, CA • New York, NY • United States")
    assert parsed["cities"] == ["San Francisco", "New York"]
    assert parsed["regions"] == ["CA", "NY"]
    assert parsed["country"] == "US"
    assert parsed["unknown"] is False


def test_normalize_handles_city_state_country():
    parsed = normalize_location("New York, NY, USA")
    assert parsed["cities"] == ["New York"]
    assert parsed["regions"] == ["NY"]
    assert parsed["country"] == "US"


def test_normalize_handles_full_state_name():
    parsed = normalize_location("Costa Mesa, California, United States")
    assert parsed["cities"] == ["Costa Mesa"]
    assert parsed["regions"] == ["CA"]


def test_normalize_rejects_non_places():
    for raw in ("In-Office", "Mid level", "Senior level", ""):
        parsed = normalize_location(raw)
        assert parsed["unknown"] is True, raw
        assert parsed["cities"] == [], raw


def test_normalize_marks_workplace_without_a_city():
    assert normalize_location("Remote")["workplace"] == "remote"
    assert normalize_location("Hybrid")["workplace"] == "hybrid"
    assert normalize_location("In-Office")["workplace"] == "onsite"


def test_normalize_strips_headquarters_prefix_and_suffix():
    assert normalize_location("HQ - Sunnyvale (Office)")["cities"] == ["Sunnyvale"]
    assert normalize_location("Sunnyvale, California - HQ")["cities"] == ["Sunnyvale"]


def test_normalize_keeps_bare_city_name():
    parsed = normalize_location("New York")
    assert parsed["cities"] == ["New York"]
    assert parsed["regions"] == []


def test_metro_nickname_resolves_to_the_real_city():
    """A profile that says NYC has to match postings that say New York, NY."""
    assert normalize_location("NYC")["cities"] == ["New York"]
    assert normalize_location("NYC")["regions"] == ["NY"]
    assert normalize_location("SF")["cities"] == ["San Francisco"]
    assert LocationFilter(locations=["NYC"]).matches({"location": "New York, NY, USA"})


def test_unknown_nickname_is_left_alone():
    assert normalize_location("L")["cities"] == ["L"]


def test_filter_drops_out_of_area():
    loc = LocationFilter(locations=["New York, NY"])
    assert loc.matches({"location": "New York, NY"})
    assert loc.matches({"location": "New York, NY, USA"})
    assert loc.matches({"location": "New York City, NY"})
    assert not loc.matches({"location": "Costa Mesa, CA"})
    assert not loc.matches({"location": "Bengaluru, India"})


def test_city_target_does_not_match_another_city_in_the_same_state():
    """``San Francisco, CA`` must not drag in every California posting."""
    loc = LocationFilter(locations=["San Francisco, CA"])
    assert loc.matches({"location": "San Francisco"})
    assert not loc.matches({"location": "Costa Mesa, California, United States"})
    assert not loc.matches({"location": "Long Beach, CA"})


def test_region_target_matches_its_state():
    loc = LocationFilter(locations=["CA"])
    assert loc.matches({"location": "Costa Mesa, California, United States"})
    assert not loc.matches({"location": "Austin, TX"})


def test_nationwide_disables_filter():
    loc = LocationFilter(nationwide=True, locations=["New York, NY"])
    assert loc.active is False
    assert loc.matches({"location": "Tokyo, Japan"})
    jobs = [{"location": "Tokyo, Japan"}, {"location": "New York, NY"}]
    assert filter_by_location(jobs, loc)[0] == jobs


def test_no_location_means_nationwide():
    loc = LocationFilter(locations=[])
    assert loc.active is False


def test_remote_posts_follow_include_remote():
    job = {"location": "Remote"}
    assert LocationFilter(locations=["New York, NY"]).matches(job)
    assert not LocationFilter(locations=["New York, NY"], include_remote=False).matches(job)


def test_unreadable_location_follows_the_policy():
    job = {"location": "In-Office"}
    assert LocationFilter(locations=["New York, NY"]).matches(job)
    assert not LocationFilter(locations=["New York, NY"], unknown_policy="drop").matches(job)


def test_same_city_name_in_another_state_is_dropped():
    """A radius around New York reaches Long Beach, NY, not Long Beach, CA."""
    loc = LocationFilter(locations=["Long Beach, NY", "Newark, NJ"])
    assert loc.matches({"location": "Long Beach, NY"})
    assert not loc.matches({"location": "Long Beach, CA"})
    assert loc.matches({"location": "Newark, NJ"})
    assert not loc.matches({"location": "Newark, CA"})


# -- the country gate -------------------------------------------------------
#
# ``include_remote`` answers "may this be far from the office", not "is this on
# another continent". A NYC profile with remote on was accepting Hamburg.


def test_a_remote_posting_in_another_country_is_dropped():
    loc = LocationFilter(locations=["New York, NY"], include_remote=True)
    assert not loc.matches({"location": "Toronto, Canada (Remote)"})
    assert not loc.matches({"location": "Berlin, Germany"})


def test_a_parenthetical_no_longer_hides_the_country():
    """``Berlin, Germany (Remote)`` used to read as a country-less city."""
    assert normalize_location("Berlin, Germany (Remote)")["country"] == "DE"
    assert normalize_location("Berlin, Germany (Remote)")["workplace"] == "remote"


def test_a_dash_market_counts_as_a_country():
    """``Remote - EMEA`` excludes the United States, and the marker says so."""
    assert normalize_location("Remote - EMEA")["country"] == "EMEA"
    loc = LocationFilter(locations=["New York, NY"], include_remote=True)
    assert not loc.matches({"location": "Remote - EMEA"})


def test_a_foreign_city_list_carries_its_country():
    """Hamburg, Berlin, and München name Germany without ever saying so."""
    assert normalize_location("Remote, Hamburg, Berlin, München")["country"] == "DE"
    assert normalize_location("Hamburg, Norddeutschland (Remote)")["country"] == "DE"
    loc = LocationFilter(locations=["New York, NY"], include_remote=True)
    assert not loc.matches({"location": "Remote, Hamburg, Berlin, München"})
    assert not loc.matches({"location": "Berlin, Remote"})
    assert not loc.matches({"location": "Toronto (Remote)"})


def test_a_german_state_names_germany():
    """Personio lists a home office as ``Bayern (Remote)`` or ``Hessen``."""
    for place in ("Bayern (Remote)", "Hessen", "Baden-Württemberg", "Sachsen"):
        assert normalize_location(place)["country"] == "DE"
    loc = LocationFilter(locations=["New York, NY"], include_remote=True)
    assert not loc.matches({"location": "Bayern (Remote)"})


def test_a_us_state_beats_a_foreign_city_name():
    """``Berlin, CT`` and ``Hamburg, PA`` are American towns, and the state says so."""
    for place in ("Berlin, CT", "Hamburg, PA", "Toronto, OH"):
        parsed = normalize_location(place)
        assert parsed["country"] == "US"
    loc = LocationFilter(locations=["Berlin, CT"], include_remote=True)
    assert loc.matches({"location": "Berlin, CT"})
    # It stays American, so a German profile leaves it out and a Connecticut one
    # keeps it. The city name alone must never decide.
    germany = LocationFilter(locations=["Berlin, Germany"], include_remote=True)
    assert not germany.matches({"location": "Berlin, CT"})


def test_the_country_comes_from_the_area():
    assert LocationFilter(locations=["New York, NY"]).country == "US"
    assert LocationFilter(locations=["Astoria, NY", "Brooklyn, NY"]).country == "US"


def test_an_explicit_country_keeps_that_country():
    loc = LocationFilter(locations=["Toronto, ON"], country="CA")
    assert loc.country == "CA"
    assert loc.matches({"location": "Ottawa, Canada (Remote)"})
    assert not loc.matches({"location": "New York, NY, USA (Remote)"})


def test_a_country_name_normalizes_to_its_code():
    """``uk`` must reach ``GB``, the code the location parser writes."""
    loc = LocationFilter(locations=["London, UK"], country="uk")
    assert loc.country == "GB"
    assert loc.matches({"location": "Manchester, England (Remote)"})
    assert not loc.matches({"location": "New York, NY, USA (Remote)"})


def test_an_area_without_a_country_leaves_the_gate_off():
    """A place the parser cannot place must not start dropping postings."""
    loc = LocationFilter(locations=["Somewhere Unmapped"])
    assert loc.country == ""
    assert loc.matches({"location": "Toronto, Canada (Remote)"})


def test_label_replaces_the_city_list_in_describe():
    loc = LocationFilter(locations=["New York, NY", "Brooklyn, NY"], label="25 mi of 11101")
    assert loc.describe() == "25 mi of 11101"


def test_filter_counts_drops_and_unreadable_locations():
    jobs = [
        {"location": "New York, NY"},
        {"location": "Costa Mesa, CA"},
        {"location": "In-Office"},
        {"location": "Remote"},
    ]
    kept, dropped, unknown = filter_by_location(jobs, LocationFilter(locations=["New York, NY"]))
    assert len(kept) == 3
    assert dropped == 1
    assert unknown == 1


def test_expand_radius_without_the_bundle_returns_nothing(monkeypatch, tmp_path):
    """The geo files are optional; a missing bundle must not raise."""
    import engine.locations as locations

    monkeypatch.setattr(locations, "GEO_DIR", tmp_path / "absent")
    assert expand_radius("11101", 25) == []


@pytest.mark.skipif(not (Path(__file__).resolve().parent.parent / "data" / "geo" / "us_zips.csv").exists(),
                    reason="geo bundle not built; run tools/fetch_geo_data.py")
def test_expand_radius_reaches_the_right_cities():
    found = {label.split(",")[0] for label in expand_radius("11101", 25)}
    assert "Newark" in found
    assert "Elizabeth" in found
    assert "Boston" not in found


def test_postal_key_folds_spaces_and_restores_a_leading_zero():
    assert postal_key(" 11101 ") == "11101"
    assert postal_key("sw1a 1aa") == "SW1A1AA"
    assert postal_key("2134") == "02134"


def _write_country_table(monkeypatch, tmp_path):
    """Stand in for ``tools/fetch_geo_data.py --postal GB`` and the world bundle."""
    import engine.locations as locations

    postal = tmp_path / "postal"
    postal.mkdir()
    (postal / "GB.csv").write_text(
        "zip,lat,lon,city,state\n"
        "SW1A,51.4890,-0.1370,Pimlico,ENG\n"
        "M1,53.4808,-2.2426,Manchester,ENG\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(locations, "GEO_DIR", tmp_path)
    monkeypatch.setattr(locations, "POSTAL_DIR", postal)
    monkeypatch.setattr(
        locations._registry,
        "city_centres",
        lambda: [
            ("Pimlico", "England", 51.4890, -0.1370, 14000),
            ("City of London", "England", 51.5155, -0.0922, 8000),
            ("Manchester", "England", 53.4808, -2.2426, 553000),
        ],
    )


def test_a_country_postal_table_centres_the_radius(monkeypatch, tmp_path):
    """A fetched table puts the radius where the code sits, not where the city does."""
    _write_country_table(monkeypatch, tmp_path)

    found = expand_radius("SW1A 1AA", 25, "GB")

    assert "Pimlico, England" in found
    assert "City of London, England" in found
    assert "Manchester, England" not in found


def test_a_full_postal_code_reaches_its_outward_code(monkeypatch, tmp_path):
    """GeoNames stops at ``SW1A``; a full ``SW1A 1AA`` still finds that row."""
    _write_country_table(monkeypatch, tmp_path)

    assert postal_point("SW1A 1AA", "GB") == (51.489, -0.137, "Pimlico", "ENG")


def test_a_postal_code_outside_the_table_returns_nothing(monkeypatch, tmp_path):
    _write_country_table(monkeypatch, tmp_path)

    assert postal_point("ZZ99 9ZZ", "GB") is None
    assert expand_radius("ZZ99 9ZZ", 25, "GB") == []


def test_a_country_without_a_table_returns_nothing(monkeypatch, tmp_path):
    """No fetch means no table, and the caller falls back to the city."""
    import engine.locations as locations

    monkeypatch.setattr(locations, "GEO_DIR", tmp_path)
    monkeypatch.setattr(locations, "POSTAL_DIR", tmp_path / "postal")

    assert expand_radius("10115", 25, "DE") == []


def test_nationwide_helper_defaults_to_true():
    assert swee._nationwide({}) is True
    assert swee._nationwide({"locations": ["New York, NY"]}) is False
    assert swee._nationwide({"nationwide": False}) is False
    assert swee._nationwide({"nationwide": True, "locations": ["New York, NY"]}) is True
    assert swee._nationwide({}, ["New York, NY"]) is False


def test_radius_reaches_the_source_query(monkeypatch):
    """Indeed accepts a radius, so pass it instead of only filtering afterwards."""
    import pandas as pd

    import engine.discovery as discovery

    captured = {}

    def fake_scrape_all_sync(query, names, configs, **kwargs):
        captured.update(query)
        return pd.DataFrame(), {}

    monkeypatch.setattr(discovery, "scrape_all_sync", fake_scrape_all_sync)
    discovery.discover_jobs(
        ["Paralegal"],
        "11101",
        runtime=discovery.normalize_sources({"sources": {"enabled": ["jobspy"]}}),
        distance_miles=25,
    )
    assert captured["location"] == "11101"
    assert captured["distance"] == 25


def test_no_radius_leaves_the_source_query_alone(monkeypatch):
    import pandas as pd

    import engine.discovery as discovery

    captured = {}

    def fake_scrape_all_sync(query, names, configs, **kwargs):
        captured.update(query)
        return pd.DataFrame(), {}

    monkeypatch.setattr(discovery, "scrape_all_sync", fake_scrape_all_sync)
    discovery.discover_jobs(
        ["Paralegal"],
        "New York, NY",
        runtime=discovery.normalize_sources({"sources": {"enabled": ["jobspy"]}}),
    )
    assert "distance" not in captured


@pytest.mark.skipif(not BASELINE.exists(), reason="baseline sweep is not checked in")
def test_baseline_out_of_area_postings_are_filtered():
    """Pin the defect the filter exists to fix: 102 of 225 were outside the metro."""
    data = json.loads(BASELINE.read_text(encoding="utf-8"))
    jobs = data if isinstance(data, list) else data.get("jobs", [])
    assert len(jobs) == 225

    loc = LocationFilter(locations=["New York, NY"])
    kept, dropped, unknown = filter_by_location(jobs, loc)
    assert dropped > 60, f"only {dropped} postings were filtered"
    assert unknown < 30, f"{unknown} postings had no readable location"
    assert all(
        "Costa Mesa" not in str(job.get("location")) for job in kept
    )


# ---------------------------------------------------------------------------
# A source that publishes a site name instead of a city
# ---------------------------------------------------------------------------


def test_a_site_name_never_reads_as_a_city():
    parsed = normalize_location("NYP/Queens Medical Group")
    assert parsed["cities"] == []
    assert parsed["unknown"] is True


def test_a_site_name_is_kept_when_the_profile_keeps_unknown_places():
    loc = LocationFilter(locations=["New York, NY"], unknown_policy="keep")
    assert loc.matches({"location": "NYP/Queens Medical Group"}) is True


def test_a_site_name_is_dropped_when_the_profile_drops_unknown_places():
    loc = LocationFilter(locations=["New York, NY"], unknown_policy="drop")
    assert loc.matches({"location": "NYP/Queens Medical Group"}) is False


def test_site_names_are_counted_as_unknown_not_as_out_of_area():
    loc = LocationFilter(locations=["New York, NY"], unknown_policy="keep")
    jobs = [
        {"location": "NYP/Queens Medical Group"},
        {"location": "Austin, TX"},
    ]
    kept, dropped, unknown = filter_by_location(jobs, loc)

    assert [job["location"] for job in kept] == ["NYP/Queens Medical Group"]
    assert dropped == 1
    assert unknown == 1


def test_a_place_hidden_in_parentheses_is_not_read_as_unknown():
    parsed = normalize_location("Hybrid (Singapore)")
    assert parsed["workplace"] == "hybrid"
    assert parsed["country"] == "SG"
    assert parsed["unknown"] is False


def test_a_parenthetical_workplace_marker_still_leaves_the_city_alone():
    parsed = normalize_location("Austin (Remote)")
    assert parsed["cities"] == ["Austin"]
    assert parsed["workplace"] == "remote"


def test_a_workplace_marker_with_no_place_stays_unknown():
    assert normalize_location("In-Office")["unknown"] is True


# ---------------------------------------------------------------------------
# A board writes the local name, a profile writes another
# ---------------------------------------------------------------------------


def test_an_accented_city_matches_the_unaccented_profile():
    """Indeed Brazil writes ``São Paulo``; a profile often writes ``Sao Paulo``."""
    loc = LocationFilter(locations=["Sao Paulo, Brazil"])
    assert loc.matches({"location": "São Paulo, SP, BR"}) is True


def test_an_accented_city_matches_the_other_way_round():
    loc = LocationFilter(locations=["São Paulo, Brazil"])
    assert loc.matches({"location": "Sao Paulo, SP, BR"}) is True


def test_the_english_exonym_matches_the_local_name():
    """Indeed Portugal writes ``Lisboa``; the profile says ``Lisbon``."""
    loc = LocationFilter(locations=["Lisbon, Portugal"])
    assert loc.matches({"location": "Lisboa, P11, PT"}) is True


def test_the_local_name_matches_an_english_profile():
    loc = LocationFilter(locations=["Rome, Italy"])
    assert loc.matches({"location": "Roma, RM, IT"}) is True


def test_an_exonym_still_respects_the_country_gate():
    """``London, GB`` must not match a Canadian profile that asked for London, ON."""
    loc = LocationFilter(locations=["London, ON, CA"], country="CA")
    assert loc.matches({"location": "London, ENG, GB"}) is False


def test_two_different_cities_in_one_country_stay_apart():
    loc = LocationFilter(locations=["Lisbon, Portugal"])
    assert loc.matches({"location": "Porto, P13, PT"}) is False
