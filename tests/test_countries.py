"""The country registry, the gazetteer, and the query routing it feeds.

Sweepy used to assume every user was American. These tests pin the pieces that
make a London, Hong Kong, or Santo Domingo profile behave like a New York one,
and they pin the two honest limits: some countries have no Indeed site, and a
place name that could belong to two countries must never be guessed.
"""

from __future__ import annotations

import pandas as pd
import pytest

from engine import countries, discovery
from engine.locations import (
    LocationFilter,
    country_for_search,
    expand_city_radius,
    normalize_location,
    radius_in_miles,
)

# ``data/geo/countries.json`` and ``data/geo/cities.csv`` both ship in the repo,
# so the registry and the radius answer on a fresh clone. The tests that read
# the city bundle skip when it is gone instead of failing: a red suite on a
# fresh checkout teaches a contributor to ignore the suite.
needs_world_bundle = pytest.mark.skipif(
    not countries.CITIES_PATH.exists(),
    reason="the city bundle is missing; run `python tools/fetch_geo_data.py --global` to restore it",
)


# ---------------------------------------------------------------------------
# The registry
# ---------------------------------------------------------------------------


def test_the_bundle_ships_with_the_checkout():
    """Countries and cities come from files, so a fresh clone works offline."""
    assert countries.has_countries()
    assert countries.country_name("GB") == "United Kingdom"
    assert countries.currency("GB") == "GBP"
    assert countries.continent("GB") == "EU"
    assert countries.subdivisions("US")["NY"] == "New York"


def test_a_country_name_and_a_code_resolve_alike():
    assert countries.country_code("United Kingdom") == "GB"
    assert countries.country_code("uk") == "GB"
    assert countries.country_code("britain") == "GB"
    assert countries.country_code("Hong Kong") == "HK"
    assert countries.country_code("nowhere at all") == ""


def test_only_the_united_states_measures_in_miles():
    assert countries.uses_imperial_distance("US") is True
    assert countries.uses_imperial_distance("GB") is False
    assert countries.uses_imperial_distance("HK") is False


@needs_world_bundle
@pytest.mark.parametrize(
    "place, code",
    [
        ("Munich", "DE"),
        ("München", "DE"),
        ("Wien", "AT"),
        ("Praha", "CZ"),
        ("Vientiane", "LA"),
        ("Timbuktu", "ML"),
        ("Kowloon", "HK"),
        ("São Paulo", "BR"),
        ("New York", "US"),
    ],
)
def test_a_city_finds_its_country(place, code):
    """A local spelling must resolve as well as the English name."""
    assert normalize_location(place)["country"] == code


@needs_world_bundle
def test_an_ambiguous_city_name_names_no_country():
    """London is in Britain and in Ontario, so the registry refuses to guess."""
    assert countries.sole_city_country("London") == ""
    assert {code for code, *_ in countries.city_candidates("London")} == {"GB", "CA"}


def test_a_country_name_is_never_read_as_a_region():
    """ISO 3166-2:CN carries Hong Kong and Macau, so the guard matters."""
    assert countries.resolve_region("Hong Kong", "GB", set()) == ("", "")
    assert countries.resolve_region("England", "GB", set()) == ("ENG", "GB")


def test_a_region_resolves_inside_its_own_country_only():
    assert countries.resolve_region("Bavaria", "DE", set()) == ("BY", "DE")
    assert countries.resolve_region("Bavaria", "GB", set()) == ("", "")


# ---------------------------------------------------------------------------
# Parsing
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "place, country, regions",
    [
        ("London, UK", "GB", []),
        ("Manchester, England", "GB", ["ENG"]),
        ("Hong Kong", "HK", []),
        ("Kowloon, Hong Kong", "HK", []),
        ("Santo Domingo, Dominican Republic", "DO", []),
        ("Moscow, Russia", "RU", []),
        ("Timbuktu, Mali", "ML", []),
        ("Vientiane, Laos", "LA", []),
        ("Berlin, Germany", "DE", []),
        ("Toronto, Canada", "CA", []),
        ("New York, NY", "US", ["NY"]),
        ("Remote", "", []),
    ],
)
def test_a_place_reads_its_country(place, country, regions):
    parsed = normalize_location(place)
    assert parsed["country"] == country
    assert parsed["regions"] == regions


@pytest.mark.parametrize("place", ["Berlin, CT", "Hamburg, PA", "Toronto, OH", "London, KY"])
def test_an_american_town_beats_the_famous_foreign_city(place):
    """The state is evidence, and the evidence runs both ways."""
    assert normalize_location(place)["country"] == "US"


def test_a_country_for_search_takes_the_profile_first():
    assert country_for_search("London, UK", "") == "GB"
    assert country_for_search("London, UK", "GB") == "GB"
    assert country_for_search("Remote", "HK") == "HK"
    assert country_for_search("Remote", "") == ""


# ---------------------------------------------------------------------------
# Filtering
# ---------------------------------------------------------------------------


def test_a_country_wide_profile_keeps_that_country_only():
    gate = LocationFilter(locations=["Hong Kong"])
    assert gate.matches({"location": "Hong Kong"})
    assert gate.matches({"location": "Kowloon, Hong Kong"})
    assert not gate.matches({"location": "London, England"})
    assert not gate.matches({"location": "New York, NY"})


def test_a_german_profile_drops_its_american_namesake():
    gate = LocationFilter(locations=["Berlin, Germany"])
    assert gate.matches({"location": "Berlin, Germany"})
    assert not gate.matches({"location": "Berlin, CT"})


def test_a_remote_posting_survives_a_foreign_gate():
    gate = LocationFilter(locations=["London, UK"], include_remote=True)
    assert gate.matches({"location": "Remote", "workplace_type": "remote"})


# ---------------------------------------------------------------------------
# Radius
# ---------------------------------------------------------------------------


@needs_world_bundle
def test_a_kilometre_radius_reaches_neighbouring_towns():
    places = expand_city_radius("London", 40, "km", "GB")
    assert places, "the world city bundle should reach Watford, Croydon, and the rest"
    names = {place.split(",")[0] for place in places}
    assert "London" in names
    assert len(names) > 5
    assert "Nyc" not in names


def test_a_radius_converts_between_units():
    assert radius_in_miles(25, "km") == pytest.approx(15.534, abs=1e-3)
    assert radius_in_miles(25, "mi") == 25
    assert radius_in_miles("nonsense", "km") == 0


# ---------------------------------------------------------------------------
# Query routing
# ---------------------------------------------------------------------------


def test_every_route_names_a_country_jobspy_accepts():
    """A JobSpy upgrade that adds or renames a country shows up here."""
    from jobspy.model import Country

    bad = {
        code: route
        for code, route in countries.JOBSPY_ROUTES.items()
        if Country.from_string(route) is None
    }
    assert not bad, bad


def test_a_country_without_an_indeed_site_reports_the_gap():
    for code in ("DO", "LA", "ML", "RU"):
        assert countries.has_indeed_route(code) is False, code
    for code in ("GB", "US", "DE", "HK", "CA"):
        assert countries.has_indeed_route(code) is True, code


def _frame(rows: list) -> pd.DataFrame:
    columns = [
        "title",
        "company",
        "location",
        "url",
        "source",
        "site",
        "salary_min",
        "salary_max",
        "salary_currency",
        "salary_period",
    ]
    return pd.DataFrame(rows, columns=columns)


def test_a_london_query_asks_the_british_indeed(monkeypatch):
    """The defect that started this: ``country_indeed`` was nailed to ``usa``."""
    seen = []

    def fake_scrape(query, names, configs, **kwargs):
        seen.append(query)
        return pd.DataFrame(), []

    monkeypatch.setattr(discovery, "scrape_all_sync", fake_scrape)
    runtime = {"enabled": ["jobspy"], "engines": {"jobspy": {"sites": ["linkedin", "indeed", "zip_recruiter", "glassdoor"]}}, "orchestrator": {}}
    discovery.discover_jobs(
        ["Account Executive"],
        "London, UK",
        runtime=runtime,
        country="GB",
    )
    assert seen, "one query per title"
    assert seen[0]["country_indeed"] == "united kingdom"
    assert "zip_recruiter" not in seen[0]["sites"]
    assert "glassdoor" not in seen[0]["sites"]
    assert "indeed" in seen[0]["sites"]


def test_a_country_with_no_indeed_route_drops_indeed_and_says_so(monkeypatch):
    seen = []

    def fake_scrape(query, names, configs, **kwargs):
        seen.append(query)
        return pd.DataFrame(), []

    monkeypatch.setattr(discovery, "scrape_all_sync", fake_scrape)
    skips: list = []
    runtime = {"enabled": ["jobspy"], "engines": {"jobspy": {"sites": ["linkedin", "indeed"]}}, "orchestrator": {}}
    discovery.discover_jobs(
        ["Program Manager"],
        "Santo Domingo, Dominican Republic",
        runtime=runtime,
        country="DO",
        skipped=skips,
    )
    assert seen[0]["country_indeed"] == "usa"
    assert "indeed" not in seen[0]["sites"]
    assert any("jobspy:indeed" == skip["name"] for skip in skips)


def test_jobspy_never_restores_boards_excluded_for_the_search_country():
    assert discovery._sites_for_country(["indeed", "glassdoor"], "DO", "") == []


def test_jobspy_does_not_replace_a_country_excluded_site_with_us_defaults(monkeypatch):
    def unexpected_scrape(*_args, **_kwargs):
        raise AssertionError("no compatible JobSpy board should be queried")

    monkeypatch.setattr(discovery, "scrape_all_sync", unexpected_scrape)
    runtime = {
        "enabled": ["jobspy"],
        "engines": {"jobspy": {"sites": ["glassdoor"]}},
        "orchestrator": {},
    }
    skipped = []

    jobs, _counts = discovery.discover_jobs(
        ["Program Manager"],
        "Santo Domingo, Dominican Republic",
        runtime=runtime,
        country="DO",
        skipped=skipped,
    )

    assert jobs == []
    assert any(item["name"] == "jobspy:glassdoor" for item in skipped)


def test_a_salary_floor_never_compares_pounds_to_dollars():
    """A £45,000 London job must not vanish behind a $60,000 floor.

    Sweepy ships no exchange rates, so it cannot price the posting. The same
    job in the same currency is comparable and does get dropped.
    """
    frame = _frame(
        [
            ["Account Executive", "Acme", "London, UK", "https://x/1", "Indeed", "indeed", 45000, 45000, "GBP", "year"],
        ]
    )
    kept = discovery._frame_to_jobs(
        frame, location="London, UK", min_salary=60000, currency="USD"
    )
    assert len(kept) == 1
    dropped = discovery._frame_to_jobs(
        frame, location="London, UK", min_salary=60000, currency="GBP"
    )
    assert dropped == []


# ---------------------------------------------------------------------------
# The handoff links
# ---------------------------------------------------------------------------


def test_a_london_handoff_opens_the_british_indeed():
    """``www.indeed.com`` shows a London user American postings."""
    from engine.handoff import search_links

    links = search_links(["sales associate"], "London, UK", 25, limit_titles=1, country="GB")
    assert [link["source"] for link in links] == ["Indeed"]
    assert links[0]["url"].startswith("https://uk.indeed.com/jobs?")
    assert "radius=25" in links[0]["url"]


def test_a_country_without_an_indeed_site_gets_no_indeed_link():
    from engine.handoff import search_links

    links = search_links(
        ["program manager"], "Santo Domingo, Dominican Republic", limit_titles=1, country="DO"
    )
    assert all(link["source"] != "Indeed" for link in links)


def test_an_american_handoff_keeps_every_channel():
    from engine.handoff import search_links

    links = search_links(["warehouse lead"], "New York, NY", 25, limit_titles=1, country="US")
    sources = {link["source"] for link in links}
    assert sources == {"Indeed", "ZipRecruiter", "GovernmentJobs", "Snagajob", "Craigslist"}
    assert links[0]["url"].startswith("https://www.indeed.com/jobs?")


# ---------------------------------------------------------------------------
# Boards that publish in one market
# ---------------------------------------------------------------------------


def test_a_regional_board_answers_only_its_own_market():
    assert countries.board_serves("bayt", "AE")
    assert countries.board_serves("Bayt", "sa")
    assert not countries.board_serves("bayt", "US")
    assert countries.board_serves("naukri", "IN")
    assert not countries.board_serves("naukri", "GB")
    assert countries.board_serves("bdjobs", "BD")
    assert not countries.board_serves("bdjobs", "US")


def test_a_board_outside_the_map_and_an_unknown_country_both_survive():
    """A guess here would shrink coverage, so only measured boards are listed."""
    assert countries.board_markets("linkedin") == frozenset()
    assert countries.board_serves("linkedin", "US")
    assert countries.board_serves("bayt", "")
    assert countries.board_serves("bayt", None)
    assert countries.board_serves("", "US")


def test_the_skip_message_names_the_markets():
    assert countries.market_label("naukri") == "India"
    assert countries.market_label("linkedin") == ""
    label = countries.market_label("bayt")
    assert "United Arab Emirates" in label and "Saudi Arabia" in label


def test_a_new_york_search_keeps_the_boards_that_deliver():
    kept = discovery._sites_for_country(
        ["linkedin", "indeed", "glassdoor", "zip_recruiter", "bayt", "naukri", "bdjobs"],
        "US",
        "united states",
    )
    assert kept == ["linkedin", "indeed", "glassdoor", "zip_recruiter"]


def test_an_indian_search_keeps_naukri_and_drops_the_gulf_boards():
    kept = discovery._sites_for_country(
        ["linkedin", "indeed", "naukri", "bayt", "bdjobs"], "IN", "india"
    )
    assert kept == ["linkedin", "indeed", "naukri"]


def test_an_unresolved_country_drops_no_regional_board():
    kept = discovery._sites_for_country(["linkedin", "bayt", "naukri"], "", "")
    assert kept == ["linkedin", "bayt", "naukri"]


def test_jobdrop_never_asks_a_board_outside_the_search_market(monkeypatch):
    """JobDrop makes one merged call, so a dead board costs a request each title."""
    seen = []

    def fake_scrape(query, names, configs, **kwargs):
        seen.append((query, {name: dict(configs[name]) for name in names}))
        return pd.DataFrame(), []

    monkeypatch.setattr(discovery, "scrape_all_sync", fake_scrape)
    skips: list = []
    runtime = {
        "enabled": ["jobdrop"],
        "engines": {
            "jobdrop": {"sites": ["linkedin", "indeed", "bayt", "naukri", "bdjobs"]}
        },
        "cache": {"enabled": False},
        "orchestrator": {"engine_stagger_seconds": 0, "parallel_engines": False},
    }

    discovery.discover_engines(
        ["jobdrop"],
        ["Technical Writer"],
        "New York, NY",
        runtime=runtime,
        country="US",
        skipped=skips,
    )

    assert seen, "one call per title"
    assert seen[0][1]["jobdrop"]["sites"] == ["linkedin", "indeed"]
    names = {skip["name"] for skip in skips}
    assert {"jobdrop:bayt", "jobdrop:naukri", "jobdrop:bdjobs"} <= names
    assert any("India" in skip["reason"] for skip in skips if skip["name"] == "jobdrop:naukri")


def test_jobdrop_keeps_its_boards_when_the_country_is_unknown(monkeypatch):
    seen = []

    def fake_scrape(query, names, configs, **kwargs):
        seen.append({name: dict(configs[name]) for name in names})
        return pd.DataFrame(), []

    monkeypatch.setattr(discovery, "scrape_all_sync", fake_scrape)
    runtime = {
        "enabled": ["jobdrop"],
        "engines": {"jobdrop": {"sites": ["linkedin", "bayt"]}},
        "cache": {"enabled": False},
        "orchestrator": {"engine_stagger_seconds": 0, "parallel_engines": False},
    }

    discovery.discover_engines(
        ["jobdrop"], ["Technical Writer"], "Somewhere", runtime=runtime, country=""
    )

    assert seen[0]["jobdrop"]["sites"] == ["linkedin", "bayt"]


def test_jobdrop_asks_nothing_when_no_board_can_answer(monkeypatch):
    def unexpected_scrape(*_args, **_kwargs):
        raise AssertionError("no board can answer this market, so no call should happen")

    monkeypatch.setattr(discovery, "scrape_all_sync", unexpected_scrape)
    skips: list = []
    runtime = {
        "enabled": ["jobdrop"],
        "engines": {"jobdrop": {"sites": ["naukri"]}},
        "cache": {"enabled": False},
        "orchestrator": {"engine_stagger_seconds": 0, "parallel_engines": False},
    }

    jobs, counts = discovery.discover_engines(
        ["jobdrop"], ["Technical Writer"], "London, UK", runtime=runtime, country="GB", skipped=skips
    )

    assert jobs == [] and counts == {}
    assert [skip["name"] for skip in skips] == ["jobdrop:naukri"]

