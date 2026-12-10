"""Locale boards: one national job site per market, off until a profile asks.

The reader talks to two real endpoints. These tests pin the mapping each one
returns, the country gate that keeps a Singapore profile from paying for German
requests, and the per-sweep detail budget the Computrabajo reader already uses.
"""

import json

import requests

from engine import discovery
from engine.sources import locale_boards
from engine.sweep_config import _NATIVE_SOURCES, normalize_sources


class _Response:
    def __init__(self, payload, status=200):
        self._payload = payload
        self.status_code = status
        self.text = json.dumps(payload)

    def json(self):
        return self._payload

    def raise_for_status(self):
        if self.status_code >= 400:
            error = requests.HTTPError(str(self.status_code))
            error.response = self
            raise error


def _mcf_payload(*titles):
    return {
        "results": [
            {
                "uuid": f"uuid-{index}",
                "title": title,
                "description": "<p>Move stock and check the manifest.</p>",
                "salary": {"minimum": 3500, "maximum": 4500, "type": {"salaryType": "Monthly"}},
                "employmentTypes": [{"employmentType": "Full Time"}],
                "postedCompany": {"name": "STEELCORE ENGINEERING"},
                "categories": [{"category": "Logistics / Supply Chain"}],
                "address": {"districts": [{"location": "D22 Jurong, Jurong Island, Tuas"}]},
                "metadata": {"newPostingDate": "2026-11-20"},
            }
            for index, title in enumerate(titles)
        ],
        "total": len(titles),
    }


def _ba_payload(*titles):
    return {
        "ergebnisliste": [
            {
                "referenznummer": f"10000-{index}-S",
                "stellenangebotsTitel": title,
                "firma": "AlphaConsult Premium KG",
                "stellenlokationen": [{"adresse": {"ort": "Essen, Ruhr", "plz": "45145"}}],
                "arbeitszeitVollzeit": True,
                "datumErsteVeroeffentlichung": "2026-11-20",
                "verguetungsangabe": "15,00-20,00 €/Std.",
            }
            for index, title in enumerate(titles)
        ],
        "maxErgebnisse": len(titles),
    }


# ---------------------------------------------------------------------------
# Which board serves which country
# ---------------------------------------------------------------------------


def test_each_board_names_the_countries_it_serves():
    assert locale_boards.sites_for("SG") == ("mcf",)
    assert locale_boards.sites_for("DE") == ("ba",)
    # Bandana is the one board that answers for the United States, and it needs
    # a resolvable city centre before it answers at all.
    assert locale_boards.sites_for("US") == ("bandana",)
    assert locale_boards.serves("mcf", "sg") is True
    assert locale_boards.serves("mcf", "DE") is False
    assert locale_boards.serves("nope", "SG") is False


def test_a_city_hint_never_reads_a_postal_code_as_a_city():
    assert locale_boards.city_hint("Berlin, Germany") == "Berlin"
    assert locale_boards.city_hint("Berlin") == "Berlin"
    assert locale_boards.city_hint("10115, Germany") == ""
    assert locale_boards.city_hint("") == ""


# ---------------------------------------------------------------------------
# Singapore
# ---------------------------------------------------------------------------


def test_a_singapore_posting_maps_its_pay_place_and_url(monkeypatch):
    monkeypatch.setattr(
        locale_boards.requests, "get", lambda *a, **k: _Response(_mcf_payload("Warehouse Supervisor"))
    )

    jobs = locale_boards.fetch_locale_site("mcf", "Warehouse Supervisor", "SG", titles=["Warehouse Supervisor"])

    assert len(jobs) == 1
    job = jobs[0]
    assert job["platform"] == "MyCareersFuture"
    assert job["company"] == "STEELCORE ENGINEERING"
    assert job["location"] == "Jurong, Jurong Island, Tuas, Singapore"
    assert (job["min_amount"], job["max_amount"]) == (3500.0, 4500.0)
    assert job["currency"] == "SGD"
    assert job["salary_period"] == "month"
    assert job["date_posted"] == "2026-11-20"
    assert job["description"] == "Move stock and check the manifest."
    assert job["url"] == "https://www.mycareersfuture.gov.sg/job/uuid-0"


def test_a_singapore_search_keeps_only_the_titles_the_profile_asked_for(monkeypatch):
    monkeypatch.setattr(
        locale_boards.requests,
        "get",
        lambda *a, **k: _Response(_mcf_payload("Warehouse Supervisor", "Registered Nurse")),
    )

    jobs = locale_boards.fetch_locale_site("mcf", "Warehouse Supervisor", "SG", titles=["Warehouse Supervisor"])

    assert [job["title"] for job in jobs] == ["Warehouse Supervisor"]


def test_a_singapore_search_never_leaves_the_country(monkeypatch):
    """The gate runs before the request, so a German profile sends nothing."""
    calls = []
    monkeypatch.setattr(locale_boards.requests, "get", lambda *a, **k: calls.append(a) or _Response({}))

    assert locale_boards.fetch_locale_site("mcf", "Warehouse", "DE") == []
    assert calls == []


def test_a_singapore_answer_gets_the_time_the_host_needs(monkeypatch):
    """One answer is 8 to 13 seconds, so a 20-second ceiling was one slow minute
    away from a read timeout, and two of those ended the board for the sweep."""
    calls = []
    monkeypatch.setattr(
        locale_boards.requests,
        "get",
        lambda *a, **k: calls.append(k) or _Response(_mcf_payload("Warehouse Supervisor")),
    )

    locale_boards.fetch_locale_site("mcf", "Warehouse Supervisor", "SG", titles=["Warehouse Supervisor"])

    assert locale_boards.site_timeout("mcf") == 45
    assert calls[0]["timeout"] == 45


# ---------------------------------------------------------------------------
# Germany
# ---------------------------------------------------------------------------


def test_a_german_posting_reads_its_pay_period_and_office(monkeypatch):
    monkeypatch.setattr(
        locale_boards.requests, "get", lambda *a, **k: _Response(_ba_payload("Lagerlogistik (m/w/d)"))
    )

    jobs = locale_boards.fetch_locale_site(
        "ba", "Lagerlogistik", "DE", titles=["Lagerlogistik (m/w/d)"], detail_pages=False
    )

    assert len(jobs) == 1
    job = jobs[0]
    assert job["platform"] == "Arbeitsagentur"
    assert job["company"] == "AlphaConsult Premium KG"
    assert job["location"] == "Essen, Ruhr"
    assert job["job_type"] == "Full-time"
    assert (job["min_amount"], job["max_amount"]) == (15.0, 20.0)
    assert job["salary_period"] == "hour"
    assert job["currency"] == "EUR"
    assert job["url"].startswith("https://www.arbeitsagentur.de/jobsuche/jobdetail/")


def test_the_posting_body_arrives_from_the_detail_endpoint(monkeypatch):
    seen = []

    def fake_get(url, **kwargs):
        seen.append(url)
        if "/jobdetails/" in url:
            return _Response({"stellenangebotsBeschreibung": "Full German posting text."})
        return _Response(_ba_payload("Lagerlogistik"))

    monkeypatch.setattr(locale_boards.requests, "get", fake_get)

    jobs = locale_boards.fetch_locale_site(
        "ba", "Lagerlogistik", "DE", titles=["Lagerlogistik"], detail_pages=True, max_details=1
    )

    assert jobs[0]["description"] == "Full German posting text."
    assert sum(1 for url in seen if "/jobdetails/" in url) == 1


def test_a_missing_body_keeps_the_posting_and_stops_the_detail_requests(monkeypatch):
    def fake_get(url, **kwargs):
        if "/jobdetails/" in url:
            return _Response({}, status=500)
        return _Response(_ba_payload("Lagerlogistik", "Lagerlogistik Fachkraft"))

    monkeypatch.setattr(locale_boards.requests, "get", fake_get)

    jobs = locale_boards.fetch_locale_site(
        "ba", "Lagerlogistik", "DE", titles=["Lagerlogistik"], detail_pages=True, max_details=2
    )

    assert len(jobs) == 2
    assert all(job["description"] == "" for job in jobs)


def test_the_unknown_pay_marker_reads_as_no_amount(monkeypatch):
    payload = _ba_payload("Lagerlogistik")
    payload["ergebnisliste"][0]["verguetungsangabe"] = "KEINE_ANGABEN"
    monkeypatch.setattr(locale_boards.requests, "get", lambda *a, **k: _Response(payload))

    jobs = locale_boards.fetch_locale_site("ba", "Lagerlogistik", "DE", detail_pages=False)

    assert (jobs[0]["min_amount"], jobs[0]["max_amount"]) == (0.0, 0.0)


# ---------------------------------------------------------------------------
# The sweep decides whether to ask at all
# ---------------------------------------------------------------------------


def _sources(**locale_boards_cfg):
    sources = {key: {"enabled": False} for key in _NATIVE_SOURCES}
    sources["builtinnyc"] = {"enabled": False}
    sources["computrabajo"] = {"enabled": False}
    sources["locale_boards"] = locale_boards_cfg
    return sources


def _job(index: str, body: bool = True) -> dict:
    return {
        "id": index,
        "platform": "MyCareersFuture",
        "url": f"https://www.mycareersfuture.gov.sg/job/{index}",
        "title": "warehouse supervisor",
        "company": "Acme",
        "location": "Jurong",
        "description": "body" if body else "",
        "min_amount": 0.0,
        "max_amount": 0.0,
        "currency": "SGD",
        "remote": False,
        "workplace_type": "",
    }


def test_the_source_is_off_by_default_and_sends_nothing(monkeypatch):
    calls = []
    monkeypatch.setattr(discovery, "fetch_locale_site", lambda *a, **k: calls.append(a) or [])

    discovery._discover_sources_core(
        _sources(), ["warehouse supervisor"], "Singapore", country="SG"
    )

    assert calls == []


def test_turning_it_on_reads_the_board_that_serves_the_country(monkeypatch):
    calls = []

    def fake_fetch(site, title, country, **kwargs):
        calls.append((site, title, country))
        return [_job(f"{site}-{title}", body=True)]

    monkeypatch.setattr(discovery, "fetch_locale_site", fake_fetch)

    discovery._discover_sources_core(
        _sources(enabled=True), ["warehouse supervisor"], "Singapore", country="SG"
    )

    assert calls == [("mcf", "warehouse supervisor", "SG")]


def test_the_words_the_profile_asked_in_are_the_words_that_match(monkeypatch):
    """A German query must not be filtered away by the English canonicals."""
    seen = []

    def fake_fetch(site, title, country, **kwargs):
        seen.append(list(kwargs.get("titles") or []))
        row = dict(_job("ba-1"))
        row.update({"title": "Lagerlogistik (m/w/d)", "platform": "Arbeitsagentur"})
        return [row]

    monkeypatch.setattr(discovery, "fetch_locale_site", fake_fetch)

    jobs, _counts = discovery._discover_sources_core(
        _sources(enabled=True, max_searches=1, queries=["Lagerlogistik"]),
        ["warehouse manager"],
        "Berlin, Germany",
        country="DE",
    )

    assert len(jobs) == 1
    assert "Lagerlogistik" in seen[0]


def test_a_one_word_board_gets_the_word_that_leads_each_title(monkeypatch):
    """Perth answered `sales associate` with magistrate cards and kept none."""
    calls = []

    def fake_fetch(site, title, country, **kwargs):
        calls.append((site, title, list(kwargs.get("titles") or [])))
        return []

    monkeypatch.setattr(discovery, "fetch_locale_site", fake_fetch)

    discovery._discover_sources_core(
        _sources(enabled=True),
        ["sales associate", "sales assistant"],
        "Perth, Australia",
        country="AU",
    )

    assert [call[1] for call in calls] == ["sales", "sales"]
    assert "shop" in calls[0][2]


def test_a_profile_that_names_its_queries_keeps_them_on_a_one_word_board(monkeypatch):
    """An explicit ``queries`` list is the user's decision, not the board's."""
    calls = []

    def fake_fetch(site, title, country, **kwargs):
        calls.append((site, title))
        return []

    monkeypatch.setattr(discovery, "fetch_locale_site", fake_fetch)

    discovery._discover_sources_core(
        _sources(enabled=True, queries=["customer service officer"]),
        ["sales associate"],
        "Perth, Australia",
        country="AU",
    )

    assert [call[1] for call in calls] == ["customer service officer"] * 2


def test_a_sydney_profile_reads_the_national_board_and_not_the_state_ones(monkeypatch):
    """Jobs WA answered a Sydney search with three Perth postings, and SmartJobs
    Queensland's board is Queensland's; Ethical Jobs is the national one."""
    calls = []

    def fake_fetch(site, title, country, **kwargs):
        calls.append((site, title))
        return []

    monkeypatch.setattr(discovery, "fetch_locale_site", fake_fetch)

    discovery._discover_sources_core(
        _sources(enabled=True), ["sales associate"], "Sydney, Australia", country="AU"
    )

    assert calls == [("ethical", "sales")]


def test_a_brisbane_profile_reads_the_national_board_and_the_queensland_one(monkeypatch):
    calls = []

    def fake_fetch(site, title, country, **kwargs):
        calls.append((site, title))
        return []

    monkeypatch.setattr(discovery, "fetch_locale_site", fake_fetch)

    discovery._discover_sources_core(
        _sources(enabled=True), ["sales associate"], "Brisbane, Australia", country="AU"
    )

    assert calls == [("ethical", "sales"), ("qldjob", "sales")]


def test_a_perth_profile_still_reads_the_western_australian_board(monkeypatch):
    calls = []

    def fake_fetch(site, title, country, **kwargs):
        calls.append((site, title))
        return []

    monkeypatch.setattr(discovery, "fetch_locale_site", fake_fetch)

    discovery._discover_sources_core(
        _sources(enabled=True), ["sales associate"], "Perth, Australia", country="AU"
    )

    assert calls == [("jobswa", "sales"), ("ethical", "sales")]


def test_a_board_that_stops_answering_is_asked_twice_not_six_times(monkeypatch):
    """One dead board must not spend the sweep's wall clock.

    Measured 2026-12-01: mycareersfuture.gov.sg read-timed-out on all six
    queries, so a Singapore sweep took 161 seconds where its boards answered in
    41.
    """
    calls = []

    def dead_board(site, title, country, **kwargs):
        calls.append(title)
        raise requests.exceptions.ReadTimeout("read timeout=20")

    monkeypatch.setattr(discovery, "fetch_locale_site", dead_board)

    discovery._discover_sources_core(
        _sources(enabled=True, queries=[f"title {n}" for n in range(6)]),
        ["warehouse supervisor"],
        "Singapore",
        country="SG",
    )

    assert len(calls) == 2


def test_a_working_board_keeps_reading_every_query(monkeypatch):
    """The guard counts consecutive failures, not failures in total."""
    calls = []

    def flaky(site, title, country, **kwargs):
        calls.append(title)
        if title == "breaks once":
            raise requests.exceptions.ReadTimeout("read timeout=20")
        return []

    monkeypatch.setattr(discovery, "fetch_locale_site", flaky)

    discovery._discover_sources_core(
        _sources(enabled=True, queries=["ok 1", "breaks once", "ok 2", "ok 3"]),
        ["warehouse supervisor"],
        "Singapore",
        country="SG",
    )

    assert calls == ["ok 1", "breaks once", "ok 2", "ok 3"]


def test_a_country_with_no_board_asks_nothing(monkeypatch):
    """Mali has no Indeed site, no Adzuna index, and no national reader."""
    calls = []
    monkeypatch.setattr(discovery, "fetch_locale_site", lambda *a, **k: calls.append(a) or [])

    discovery._discover_sources_core(
        _sources(enabled=True), ["warehouse supervisor"], "Bamako, Mali", country="ML"
    )

    assert calls == []


def test_nigeria_reaches_both_of_its_country_boards(monkeypatch):
    """MyJobMag and Jobberman both answer for Nigeria, in that order."""
    calls = []
    monkeypatch.setattr(discovery, "fetch_locale_site", lambda *a, **k: calls.append(a) or [])

    discovery._discover_sources_core(
        _sources(enabled=True), ["warehouse supervisor"], "Lagos, Nigeria", country="NG"
    )

    assert [call[0] for call in calls] == ["mjm:ng", "jbm:ng"]


def test_the_posting_page_budget_is_spent_across_the_whole_sweep(monkeypatch):
    allowances = []

    def fake_fetch(site, title, country, **kwargs):
        allowances.append(kwargs.get("max_details"))
        return [_job(f"{site}-{title}-{index}") for index in range(3)]

    monkeypatch.setattr(discovery, "fetch_locale_site", fake_fetch)

    discovery._discover_sources_core(
        _sources(enabled=True, max_details=4, max_searches=3),
        ["one", "two", "three"],
        "Singapore",
        country="SG",
    )

    assert allowances == [4, 1, 0]


def test_the_boards_a_market_has_are_named_in_the_log(monkeypatch, caplog):
    monkeypatch.setattr(discovery, "fetch_locale_site", lambda *a, **k: [])

    with caplog.at_level("INFO"):
        discovery._discover_sources_core(
            _sources(), ["warehouse supervisor"], "Singapore", country="SG"
        )

    assert any("MyCareersFuture" in record.message for record in caplog.records)


def test_enabling_the_source_is_what_switches_the_engine_on():
    assert "ats" not in normalize_sources({"sources": _sources()})["enabled"]
    assert "ats" in normalize_sources({"sources": _sources(enabled=True)})["enabled"]
