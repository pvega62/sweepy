"""Phase 10: the runtime budget at national scale."""

from __future__ import annotations

import sqlite3
import time

import swee
from engine.cache import ResultCache
from engine.discovery import dedupe_jobs

# ---------------------------------------------------------------------------
# Primary location
# ---------------------------------------------------------------------------


def test_primary_location_prefers_the_explicit_key():
    search = {"primary_location": "Newark, NJ", "location": "New York, NY"}

    assert swee._primary_location(search) == "Newark, NJ"


def test_primary_location_falls_back_to_the_first_named_city():
    search = {"locations": ["Newark, NJ", "Elizabeth, NJ", "New York, NY"]}

    assert swee._primary_location(search) == "Newark, NJ"


def test_primary_location_falls_back_to_the_zip():
    assert swee._primary_location({"zip": "11101"}) == "11101"


def test_primary_location_is_empty_without_a_place():
    assert swee._primary_location({}) == ""


# ---------------------------------------------------------------------------
# Query pair budget
# ---------------------------------------------------------------------------


def test_query_pair_cap_trims_titles():
    titles = [f"title {i}" for i in range(20)]
    said = []

    kept = swee._cap_queries(titles, {"max_query_pairs": 6}, said.append)

    assert kept == titles[:6]
    assert any("Query budget: 6 of 20" in line for line in said)


def test_query_pair_cap_holds_when_a_profile_searches_several_metros():
    titles = [f"title {i}" for i in range(20)]

    kept = swee._cap_queries(titles, {"max_query_pairs": 12, "max_queries": 12}, lambda _: None, locations=3)

    assert kept == titles[:4]


def test_max_queries_still_bounds_a_profile_with_no_pair_cap():
    titles = [f"title {i}" for i in range(20)]

    kept = swee._cap_queries(titles, {"max_queries": 3}, lambda _: None)

    assert kept == titles[:3]


def test_a_budget_larger_than_the_list_keeps_every_title():
    titles = ["warehouse supervisor", "order picker"]

    assert swee._cap_queries(titles, {"max_queries": 12}, lambda _: None) == titles


# ---------------------------------------------------------------------------
# Cache housekeeping
# ---------------------------------------------------------------------------


def _seed(path, rows):
    conn = sqlite3.connect(path)
    conn.execute("CREATE TABLE IF NOT EXISTS cache (key TEXT PRIMARY KEY, ts REAL, payload TEXT)")
    conn.executemany("INSERT OR REPLACE INTO cache VALUES (?, ?, ?)", rows)
    conn.commit()
    conn.close()


def _keys(path):
    with sqlite3.connect(path) as conn:
        return [row[0] for row in conn.execute("SELECT key FROM cache ORDER BY key")]


def test_cache_prune_removes_rows_past_the_ttl(tmp_path):
    path = str(tmp_path / "cache.db")
    _seed(path, [("old", time.time() - 7200, "{}"), ("fresh", time.time(), "{}")])

    cache = ResultCache(path=path, ttl=60)

    assert _keys(path) == ["fresh"]
    assert cache.load("old") is None


def test_cache_prune_caps_the_row_count(tmp_path):
    path = str(tmp_path / "cache.db")
    now = time.time()
    _seed(path, [(f"k{i}", now - i, "{}") for i in range(6)])
    cache = ResultCache(path=path, ttl=3600)

    removed = cache.prune(max_rows=2)

    assert removed == 4
    assert _keys(path) == ["k0", "k1"]


def test_cache_prune_leaves_a_disabled_cache_alone(tmp_path):
    path = str(tmp_path / "cache.db")
    _seed(path, [("old", time.time() - 7200, "{}")])

    ResultCache(path=path, ttl=0)

    assert _keys(path) == ["old"]


# ---------------------------------------------------------------------------
# Dedupe at national scale
# ---------------------------------------------------------------------------


def test_dedupe_handles_a_national_set():
    jobs = [
        {
            "title": f"Warehouse Supervisor {i}",
            "company": f"Employer {i}",
            "location": "Newark, NJ",
            "url": f"https://example.com/{board}/{i}",
            "platform": board,
        }
        for i in range(2000)
        for board in ("LinkedIn", "Greenhouse", "Indeed")
    ]

    kept = dedupe_jobs(jobs)

    assert len(kept) == 2000
    assert {job["platform"] for job in kept} == {"LinkedIn"}


# ---------------------------------------------------------------------------
# Report ceiling
# ---------------------------------------------------------------------------


def _jobs(count):
    return [
        {
            "title": f"Warehouse Supervisor {index}",
            "company": f"Employer {index}",
            "location": "New York, NY",
            "match_score": 90 - index,
            "url": f"https://example.com/{index}",
            "description": "1st shift. Forklift experience preferred.",
        }
        for index in range(count)
    ]


def test_pdf_caps_the_roles_and_the_csv_keeps_every_row(tmp_path, monkeypatch):
    import csv

    import pymupdf

    from tests.test_swee import _profile

    jobs = _jobs(3)
    # Mock the sources and the scorer, leave the PDF and the CSV real.
    monkeypatch.setattr(swee, "discover_jobs", lambda *a, **k: (list(jobs), {"Greenhouse": 3}))
    monkeypatch.setattr(swee, "discover_sources", lambda *a, **k: ([], {}))
    monkeypatch.setattr(swee, "discover_engines", lambda *a, **k: ([], {}))
    monkeypatch.setattr(swee, "filter_valid_jobs", lambda *a, **k: (list(jobs), 0))
    monkeypatch.setattr(swee, "score_jobs", lambda rows, *a, **k: (rows, ["python"]))
    monkeypatch.setattr(swee, "backfill_descriptions", lambda *a, **k: 0)
    profile = _profile(str(tmp_path))
    profile["export"] = {"format": "pdf,csv", "output_dir": str(tmp_path)}
    profile["report"] = {"max_postings": 2, "max_cards": 24}

    result = swee.run_sweep_pipeline(profile_dict=profile)

    assert result["active_count"] == 3
    pdf = pymupdf.open(result["reports"]["pdf"])
    text = "\n".join(page.get_text() for page in pdf)
    pdf.close()
    assert "Employer 0" in text
    assert "Employer 1" in text
    assert "Employer 2" not in text
    with open(result["reports"]["csv"], encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    assert len(rows) == 3
    # The capped PDF states its own limit, so 24 cards never read as the whole set.
    assert "top 2 of 3 roles" in text


def test_a_zero_cap_prints_every_role(tmp_path, monkeypatch):
    """0 means no cap in both settings, and the renderer must honor it.

    The sweep handed its bare ``report`` block to ``report_limit``, which looked
    for a nested key, missed it, and fell back to 24.
    """
    jobs = _jobs(30)
    monkeypatch.setattr(swee, "discover_jobs", lambda *a, **k: (list(jobs), {"Greenhouse": 30}))
    monkeypatch.setattr(swee, "discover_sources", lambda *a, **k: ([], {}))
    monkeypatch.setattr(swee, "discover_engines", lambda *a, **k: ([], {}))
    monkeypatch.setattr(swee, "filter_valid_jobs", lambda *a, **k: (list(jobs), 0))
    monkeypatch.setattr(swee, "score_jobs", lambda rows, *a, **k: (rows, ["forklift"]))
    monkeypatch.setattr(swee, "backfill_descriptions", lambda *a, **k: 0)

    from tests.test_swee import _profile

    profile = _profile(str(tmp_path))
    profile["export"] = {"format": "pdf", "output_dir": str(tmp_path)}
    profile["report"] = {"max_postings": 0, "max_cards": 0}

    result = swee.run_sweep_pipeline(profile_dict=profile)

    import pymupdf

    pdf = pymupdf.open(result["reports"]["pdf"])
    text = "\n".join(page.get_text() for page in pdf)
    pdf.close()
    assert "Employer 29" in text
    assert "30 Live Links" in text
    assert "prints the top" not in text


def test_a_yaml_profile_from_the_cli_writes_matching_formats(tmp_path, monkeypatch):
    """The CLI loads its profile from YAML, so the shared cap must survive the file."""
    import csv
    import json

    import pymupdf

    from engine.config import save_profile
    from tests.test_swee import _profile

    jobs = _jobs(4)
    monkeypatch.setattr(swee, "discover_jobs", lambda *a, **k: (list(jobs), {"Greenhouse": 4}))
    monkeypatch.setattr(swee, "discover_sources", lambda *a, **k: ([], {}))
    monkeypatch.setattr(swee, "discover_engines", lambda *a, **k: ([], {}))
    monkeypatch.setattr(swee, "filter_valid_jobs", lambda *a, **k: (list(jobs), 0))
    monkeypatch.setattr(swee, "score_jobs", lambda rows, *a, **k: (rows, ["forklift"]))
    monkeypatch.setattr(swee, "backfill_descriptions", lambda *a, **k: 0)

    profile = _profile(str(tmp_path))
    profile["export"] = {"format": "pdf,csv,json", "output_dir": str(tmp_path)}
    profile["report"] = {"max_postings": 2, "max_cards": 24}
    profile_path = tmp_path / "cli_demo.yaml"
    save_profile(profile, str(profile_path))

    result = swee.run_sweep_pipeline(profile_path=str(profile_path))

    with open(result["reports"]["csv"], encoding="utf-8", newline="") as handle:
        csv_rows = list(csv.DictReader(handle))
    with open(result["reports"]["json"], encoding="utf-8") as handle:
        json_rows = json.load(handle)
    assert [row["title"] for row in csv_rows] == [row["title"] for row in json_rows]
    assert len(csv_rows) == 4
    pdf = pymupdf.open(result["reports"]["pdf"])
    text = "\n".join(page.get_text() for page in pdf)
    pdf.close()
    assert "Employer 1" in text
    assert "Employer 2" not in text
    assert "top 2 of 4 roles" in text


def test_every_format_carries_the_same_rows_in_the_same_order(tmp_path, monkeypatch):
    """One ranked set feeds the PDF, the CSV, and the JSON.

    The renderer used to cap at ``max_cards`` while the sweep capped at
    ``max_postings``, so a 3-role sweep could print 2 cards and export 3 rows with
    no statement tying them together. Each row must now agree on rank, score, and
    title wherever it is read.
    """
    import csv
    import json

    jobs = _jobs(4)
    monkeypatch.setattr(swee, "discover_jobs", lambda *a, **k: (list(jobs), {"Greenhouse": 4}))
    monkeypatch.setattr(swee, "discover_sources", lambda *a, **k: ([], {}))
    monkeypatch.setattr(swee, "discover_engines", lambda *a, **k: ([], {}))
    monkeypatch.setattr(swee, "filter_valid_jobs", lambda *a, **k: (list(jobs), 0))
    monkeypatch.setattr(swee, "score_jobs", lambda rows, *a, **k: (rows, ["forklift"]))
    monkeypatch.setattr(swee, "backfill_descriptions", lambda *a, **k: 0)

    from tests.test_swee import _profile

    profile = _profile(str(tmp_path))
    profile["export"] = {"format": "pdf,csv,json", "output_dir": str(tmp_path)}
    profile["report"] = {"max_postings": 2, "max_cards": 24}

    result = swee.run_sweep_pipeline(profile_dict=profile)

    with open(result["reports"]["csv"], encoding="utf-8", newline="") as handle:
        csv_rows = list(csv.DictReader(handle))
    with open(result["reports"]["json"], encoding="utf-8") as handle:
        json_rows = json.load(handle)

    assert len(csv_rows) == len(json_rows) == 4
    assert [row["rank"] for row in csv_rows] == ["1", "2", "3", "4"]
    assert [row["rank"] for row in json_rows] == [1, 2, 3, 4]
    for csv_row, json_row in zip(csv_rows, json_rows):
        assert csv_row["title"] == json_row["title"]
        assert int(csv_row["match_value"]) == int(json_row["match_value"])
        assert csv_row["url"] == json_row["url"]


def test_the_json_rows_share_one_schema_even_when_the_pdf_is_capped(tmp_path, monkeypatch):
    """The renderer wrote ``page`` onto the cards it drew, so only its first cards
    carried a key the rest did not. Layout facts stay out of the export."""
    import json

    jobs = _jobs(4)
    monkeypatch.setattr(swee, "discover_jobs", lambda *a, **k: (list(jobs), {"Greenhouse": 4}))
    monkeypatch.setattr(swee, "discover_sources", lambda *a, **k: ([], {}))
    monkeypatch.setattr(swee, "discover_engines", lambda *a, **k: ([], {}))
    monkeypatch.setattr(swee, "filter_valid_jobs", lambda *a, **k: (list(jobs), 0))
    monkeypatch.setattr(swee, "score_jobs", lambda rows, *a, **k: (rows, ["forklift"]))
    monkeypatch.setattr(swee, "backfill_descriptions", lambda *a, **k: 0)

    from tests.test_swee import _profile

    profile = _profile(str(tmp_path))
    profile["export"] = {"format": "pdf,json", "output_dir": str(tmp_path)}
    profile["report"] = {"max_postings": 2, "max_cards": 2}

    result = swee.run_sweep_pipeline(profile_dict=profile)

    with open(result["reports"]["json"], encoding="utf-8") as handle:
        rows = json.load(handle)

    assert len(rows) == 4
    assert all("page" not in row and "page_theme" not in row for row in rows)
    assert len({tuple(sorted(row)) for row in rows}) == 1


def test_a_sweep_with_no_matches_still_writes_every_format(tmp_path, monkeypatch):
    """Zero results used to produce a PDF and no CSV or JSON, which read as breakage."""
    import csv
    import json

    monkeypatch.setattr(swee, "discover_jobs", lambda *a, **k: ([], {}))
    monkeypatch.setattr(swee, "discover_sources", lambda *a, **k: ([], {}))
    monkeypatch.setattr(swee, "discover_engines", lambda *a, **k: ([], {}))
    monkeypatch.setattr(swee, "filter_valid_jobs", lambda *a, **k: ([], 0))
    monkeypatch.setattr(swee, "score_jobs", lambda rows, *a, **k: ([], []))
    monkeypatch.setattr(swee, "backfill_descriptions", lambda *a, **k: 0)

    from tests.test_swee import _profile

    profile = _profile(str(tmp_path))
    profile["export"] = {"format": "pdf,csv,json", "output_dir": str(tmp_path)}

    result = swee.run_sweep_pipeline(profile_dict=profile)

    assert set(result["reports"]) == {"pdf", "csv", "json"}
    with open(result["reports"]["csv"], encoding="utf-8", newline="") as handle:
        assert list(csv.DictReader(handle)) == []
    with open(result["reports"]["json"], encoding="utf-8") as handle:
        assert json.load(handle) == []


# ---------------------------------------------------------------------------
# The area a profile describes
# ---------------------------------------------------------------------------


def test_a_zip_and_radius_expand_even_when_a_city_is_named(monkeypatch):
    monkeypatch.setattr(
        swee,
        "expand_radius",
        lambda zip_code, miles, country="US": ["New York, NY", "Brooklyn, NY", "Jersey City, NJ"],
    )

    places, label, expanded = swee._area_targets(
        {"location": "New York, NY", "zip": "11101", "radius_miles": 25}
    )

    assert places == ["New York, NY", "Brooklyn, NY", "Jersey City, NJ"]
    assert label == "25 mi of 11101"
    assert expanded == 3


def test_the_named_cities_join_the_radius_without_duplicates(monkeypatch):
    monkeypatch.setattr(
        swee, "expand_radius", lambda zip_code, miles, country="US": ["Brooklyn, NY", "Queens, NY"]
    )

    places, _, _ = swee._area_targets({"locations": ["Brooklyn, NY"], "zip": "11201", "radius_miles": 5})

    assert places == ["Brooklyn, NY", "Queens, NY"]


def test_a_city_alone_still_activates_the_filter(monkeypatch):
    monkeypatch.setattr(swee, "expand_radius", lambda zip_code, miles, country="US": [])

    places, label, expanded = swee._area_targets({"location": "Austin, TX"})

    assert places == ["Austin, TX"]
    assert label == ""
    assert expanded == 0


def test_a_missing_geo_bundle_falls_back_to_the_named_city(monkeypatch):
    monkeypatch.setattr(swee, "expand_radius", lambda zip_code, miles, country="US": [])
    monkeypatch.setattr(
        swee, "expand_city_radius", lambda city, radius, unit="km", country="": []
    )

    places, label, expanded = swee._area_targets(
        {"location": "Austin, TX", "zip": "78701", "radius_miles": 10}
    )

    assert places == ["Austin, TX"]
    assert label == ""
    assert expanded == 0


def test_a_postal_code_the_table_misses_still_sweeps_the_city(monkeypatch):
    """A country with no postal table must not lose the area it was refining."""
    monkeypatch.setattr(swee, "expand_radius", lambda zip_code, miles, country="US": [])
    monkeypatch.setattr(
        swee,
        "expand_city_radius",
        lambda city, radius, unit="km", country="": ["Camden, England", "Croydon, England"],
    )

    places, label, expanded = swee._area_targets(
        {"location": "London", "zip": "SW1A 1AA", "radius_km": 40}, "GB"
    )

    assert places == ["Camden, England", "Croydon, England"]
    assert label == "40 km of London"
    assert expanded == 2


def test_no_place_at_all_leaves_the_sweep_nationwide():
    places, label, expanded = swee._area_targets({"location": "Remote"})

    assert places == ["Remote"]
    assert label == ""
    assert expanded == 0
