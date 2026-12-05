"""Tests for the keyed aggregator engine: Adzuna, Jooble, USAJobs, and Findwork."""

from __future__ import annotations

import pytest
import requests

from engine.adapters import ADAPTERS, get_adapter
from engine.adapters import keyed_api_adapter as keyed
from engine.adapters.keyed_api_adapter import (
    KeyedApiAdapter,
    available_providers,
    describe,
)
from engine.engine_defaults import ENGINE_ORDER, DEFAULT_KEYED_API_PROVIDERS
from engine.sweep_config import normalize_sources


@pytest.fixture(autouse=True)
def _clear_keys(monkeypatch):
    """No ambient key may make a test pass."""
    for spec in keyed.PROVIDERS.values():
        for name in spec["keys"]:
            monkeypatch.delenv(name, raising=False)
    yield


def _set(monkeypatch, **values):
    for name, value in values.items():
        monkeypatch.setenv(name, value)


def _payload_jooble():
    return {
        "jobs": [
            {
                "id": "jr1",
                "title": "Warehouse Supervisor",
                "company": "Acme Logistics",
                "link": "https://jooble.org/jdp/1",
                "snippet": "<b>Second shift</b> inventory work",
                "salary": "$28 per hour",
                "location": "Newark, NJ",
                "updated": "2026-11-28T10:00:00.0000000",
                "type": "Full-time",
            }
        ]
    }


def _payload_usajobs():
    return {
        "SearchResult": {
            "SearchResultItems": [
                {
                    "MatchedObjectDescriptor": {
                        "PositionID": "ABC-123",
                        "PositionTitle": "Supply Technician",
                        "OrganizationName": "Department of Veterans Affairs",
                        "DepartmentName": "Veterans Affairs",
                        "PositionURI": "https://www.usajobs.gov/job/123",
                        "ApplyURI": ["https://apply.usajobs.gov/123"],
                        "PositionLocationDisplay": "New York, New York",
                        "QualificationSummary": "Track inventory.",
                        "PublicationStartDate": "2026-11-20",
                        "PositionRemuneration": [
                            {
                                "MinimumRange": "52000",
                                "MaximumRange": "68000",
                                "RateIntervalCode": "Per Year",
                            }
                        ],
                        "PositionSchedule": [{"Name": "Full-time"}],
                        "UserArea": {"Details": {"JobSummary": "Federal supply role."}},
                    }
                }
            ]
        }
    }


# ---------------------------------------------------------------------------
# Provider resolution
# ---------------------------------------------------------------------------


def test_every_provider_ships_off_by_default():
    assert DEFAULT_KEYED_API_PROVIDERS == []
    assert "keyed_api" in ENGINE_ORDER


def test_engine_registers_under_its_own_name():
    assert get_adapter("keyed_api").name == "keyed_api"
    assert set(ADAPTERS) >= {"keyed_api"}


def test_no_key_in_the_environment_reports_no_provider(monkeypatch):
    assert available_providers() == []


def test_describe_names_the_missing_variable_and_signup():
    lines = describe()
    adzuna = next(line for line in lines if line.startswith("Adzuna"))
    assert "ADZUNA_APP_ID" in adzuna
    assert "developer.adzuna.com" in adzuna


def test_describe_reports_a_ready_service_without_printing_the_key(monkeypatch):
    _set(monkeypatch, JOOBLE_API_KEY="abc-secret")
    jooble = next(line for line in describe() if line.startswith("Jooble"))
    assert jooble.startswith("Jooble: ready")
    assert "JOOBLE_API_KEY" in jooble
    assert "abc-secret" not in jooble


def test_preflight_keeps_only_services_with_a_key(monkeypatch):
    _set(monkeypatch, JOOBLE_API_KEY="abc")
    cfg = KeyedApiAdapter().preflight({"providers": ["jooble", "adzuna"]})
    assert cfg["providers"] == ["jooble"]


def test_preflight_accepts_a_comma_separated_string(monkeypatch):
    _set(monkeypatch, JOOBLE_API_KEY="abc")
    cfg = KeyedApiAdapter().preflight({"providers": "jooble"})
    assert cfg["providers"] == ["jooble"]


def test_preflight_raises_when_no_requested_service_has_a_key():
    with pytest.raises(ValueError) as excinfo:
        KeyedApiAdapter().preflight({"providers": ["usajobs"]})
    message = str(excinfo.value)
    assert "USAJOBS_API_KEY" in message
    assert "developer.usajobs.gov" in message


def test_preflight_names_the_known_services_when_the_list_is_empty():
    with pytest.raises(ValueError) as excinfo:
        KeyedApiAdapter().preflight({"providers": []})
    message = str(excinfo.value)
    for name in keyed.PROVIDERS:
        assert name in message


def test_preflight_drops_an_unknown_service_name(monkeypatch):
    _set(monkeypatch, JOOBLE_API_KEY="abc")
    cfg = KeyedApiAdapter().preflight({"providers": ["jooble", "monster"]})
    assert cfg["providers"] == ["jooble"]


def test_platform_gate_turns_a_service_off(monkeypatch):
    _set(monkeypatch, JOOBLE_API_KEY="abc", ADZUNA_APP_ID="id", ADZUNA_APP_KEY="key")
    adapter = KeyedApiAdapter()
    cfg = adapter.preflight({"providers": ["jooble", "adzuna"], "platforms": {"adzuna": False}})
    assert cfg["providers"] == ["jooble"]

    with pytest.raises(ValueError):
        adapter.preflight({"providers": ["jooble"], "platforms": {"jooble": False}})


def test_platform_list_narrows_the_selection(monkeypatch):
    _set(monkeypatch, JOOBLE_API_KEY="abc", ADZUNA_APP_ID="id", ADZUNA_APP_KEY="key")
    cfg = KeyedApiAdapter().preflight(
        {"providers": ["jooble", "adzuna"], "platforms": {"keyed_api": ["adzuna"]}}
    )
    assert cfg["providers"] == ["adzuna"]


def test_preflight_never_returns_the_key_in_a_readable_field(monkeypatch):
    _set(monkeypatch, JOOBLE_API_KEY="secret-value")
    cfg = KeyedApiAdapter().preflight({"providers": ["jooble"]})
    assert cfg["timeout"] == 25.0
    assert cfg["results_per_title"] == 25
    # The values live in a nested key bag the scraper passes straight to the
    # service, never in the config the log prints.
    assert cfg["keys"] == {"jooble": {"JOOBLE_API_KEY": "secret-value"}}


def test_preflight_warns_rather_than_fails_when_one_service_lacks_a_key(monkeypatch, caplog):
    _set(monkeypatch, JOOBLE_API_KEY="abc")
    with caplog.at_level("WARNING"):
        cfg = KeyedApiAdapter().preflight({"providers": ["jooble", "findwork"]})
    assert cfg["providers"] == ["jooble"]
    assert "Findwork" in caplog.text
    assert "FINDWORK_API_TOKEN" in caplog.text


# ---------------------------------------------------------------------------
# Adzuna
# ---------------------------------------------------------------------------


def test_adzuna_row_maps_company_location_and_salary():
    payload = {
        "results": [
            {
                "id": "4001",
                "title": "Logistics Manager",
                "company": {"display_name": "Acme Freight"},
                "location": {"display_name": "New York, NY"},
                "redirect_url": "https://adzuna.com/job/4001",
                "description": "<p>Own the dock schedule.</p>",
                "created": "2026-11-30T08:12:33Z",
                "salary_min": 70000,
                "salary_max": 90000,
                "contract_time": "full_time",
            }
        ]
    }
    rows = keyed._read_adzuna(payload)
    assert len(rows) == 1
    row = rows[0]
    assert row["platform"] == "Adzuna"
    assert row["company"] == "Acme Freight"
    assert row["location"] == "New York, NY"
    assert row["url"] == "https://adzuna.com/job/4001"
    assert "dock schedule" in row["description"]
    assert row["posted_at"].startswith("2026-11-30")
    assert row["salary_min"] == 70000
    assert row["salary_max"] == 90000
    assert row["employment_type"] == "full time"


def test_adzuna_skips_a_non_object_result():
    assert keyed._read_adzuna({"results": ["bad", None]}) == []


def test_adzuna_request_carries_the_key_and_the_location(monkeypatch):
    calls = []

    def fake_get(url, params=None, headers=None, timeout=None):
        calls.append({"url": url, "params": dict(params or {}), "headers": dict(headers or {})})

        class Response:
            @staticmethod
            def raise_for_status():
                return None

            @staticmethod
            def json():
                return {"results": []}

        return Response()

    monkeypatch.setattr(keyed.requests, "get", fake_get)
    keyed._fetch_adzuna(
        {"ADZUNA_APP_ID": "id-1", "ADZUNA_APP_KEY": "key-1"}, "warehouse", "New York, NY", 30, 10
    )
    assert calls[0]["url"].startswith("https://api.adzuna.com/v1/api/jobs/us/search/1")
    assert calls[0]["params"]["app_id"] == "id-1"
    assert calls[0]["params"]["app_key"] == "key-1"
    assert calls[0]["params"]["what"] == "warehouse"
    assert calls[0]["params"]["where"] == "New York, NY"
    assert calls[0]["params"]["results_per_page"] == 30


# ---------------------------------------------------------------------------
# Jooble
# ---------------------------------------------------------------------------


def test_jooble_row_reads_the_hourly_salary_text():
    row = keyed._read_jooble(_payload_jooble())[0]
    assert row["platform"] == "Jooble"
    assert row["salary_period"] == "hourly"
    assert row["url"] == "https://jooble.org/jdp/1"
    assert row["employment_type"] == "Full-time"
    assert "inventory work" in row["description"]


def test_jooble_posts_the_key_in_the_path(monkeypatch):
    calls = []

    def fake_post(url, json=None, headers=None, timeout=None):
        calls.append({"url": url, "json": dict(json or {})})

        class Response:
            @staticmethod
            def raise_for_status():
                return None

            @staticmethod
            def json():
                return {"jobs": []}

        return Response()

    monkeypatch.setattr(keyed.requests, "post", fake_post)
    keyed._fetch_jooble({"JOOBLE_API_KEY": "abc"}, "nurse", "Queens, NY", 25, 10)
    assert calls[0]["url"] == "https://jooble.org/api/abc"
    assert calls[0]["json"]["keywords"] == "nurse"
    assert calls[0]["json"]["location"] == "Queens, NY"


# ---------------------------------------------------------------------------
# USAJobs
# ---------------------------------------------------------------------------


def test_usajobs_row_maps_pay_schedule_and_apply_url():
    row = keyed._read_usajobs(_payload_usajobs())[0]
    assert row["platform"] == "USAJobs"
    assert row["title"] == "Supply Technician"
    assert row["company"] == "Department of Veterans Affairs"
    assert row["url"] == "https://www.usajobs.gov/job/123"
    assert row["apply_url"] == "https://apply.usajobs.gov/123"
    assert row["salary_min"] == 52000
    assert row["salary_max"] == 68000
    assert row["salary_period"] == "yearly"
    assert row["employment_type"] == "Full-time"
    assert row["location"] == "New York, New York"


def test_usajobs_location_falls_back_to_the_location_list():
    descriptor = {
        "PositionLocation": [{"LocationName": "New York, NY"}, {"LocationName": "Newark, NJ"}]
    }
    assert keyed._usajobs_location(descriptor) == "New York, NY | Newark, NJ"


def test_usajobs_pay_defaults_to_year_when_the_field_is_missing():
    assert keyed._usajobs_pay({}) == (0.0, 0.0, "yearly")


def test_usajobs_request_sets_the_required_headers(monkeypatch):
    calls = []

    def fake_get(url, params=None, headers=None, timeout=None):
        calls.append({"url": url, "params": dict(params or {}), "headers": dict(headers or {})})

        class Response:
            @staticmethod
            def raise_for_status():
                return None

            @staticmethod
            def json():
                return {"SearchResult": {"SearchResultItems": []}}

        return Response()

    monkeypatch.setattr(keyed.requests, "get", fake_get)
    keyed._fetch_usajobs(
        {"USAJOBS_API_KEY": "k", "USAJOBS_EMAIL": "me@example.com"},
        "supply technician",
        "New York, NY",
        40,
        10,
    )
    headers = calls[0]["headers"]
    assert headers["Host"] == "data.usajobs.gov"
    assert headers["Authorization-Key"] == "k"
    assert headers["User-Agent"] == "me@example.com"
    assert calls[0]["params"]["ResultsPerPage"] == 40


# ---------------------------------------------------------------------------
# Findwork
# ---------------------------------------------------------------------------


def test_findwork_row_keeps_the_remote_flag_and_keywords():
    payload = {
        "results": [
            {
                "id": 9,
                "role": "Warehouse Lead",
                "company_name": "Acme",
                "url": "https://findwork.dev/9",
                "text": "<p>Lead a crew.</p>",
                "date_posted": "2026-11-27",
                "remote": True,
                "keywords": ["logistics", "inventory"],
            }
        ]
    }
    row = keyed._read_findwork(payload)[0]
    assert row["platform"] == "Findwork"
    assert row["title"] == "Warehouse Lead"
    assert row["remote"] is True
    assert row["workplace_type"] == "remote"
    assert row["location"] == "Remote"
    assert row["skills"] == "logistics, inventory"


def test_findwork_request_uses_a_token_header(monkeypatch):
    calls = []

    def fake_get(url, params=None, headers=None, timeout=None):
        calls.append({"url": url, "params": dict(params or {}), "headers": dict(headers or {})})

        class Response:
            @staticmethod
            def raise_for_status():
                return None

            @staticmethod
            def json():
                return {"results": []}

        return Response()

    monkeypatch.setattr(keyed.requests, "get", fake_get)
    keyed._fetch_findwork({"FINDWORK_API_TOKEN": "tok"}, "writer", "", 25, 10)
    assert calls[0]["headers"]["Authorization"] == "Token tok"
    assert calls[0]["params"] == {"search": "writer"}


# ---------------------------------------------------------------------------
# Salary period
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "text,expected",
    [
        ("$28 per hour", "hourly"),
        ("28/hr", "hourly"),
        ("$4,800 per month", "monthly"),
        ("$1,200 per week", "weekly"),
        ("$220 per day", "daily"),
        ("$70,000 a year", "yearly"),
        ("", "yearly"),
        ("Per Year", "yearly"),
    ],
)
def test_salary_period_reads_the_unit(text, expected):
    assert keyed._salary_period(text) == expected


# ---------------------------------------------------------------------------
# Scrape behavior
# ---------------------------------------------------------------------------


def _adapter_with(monkeypatch, providers, payloads):
    _set(monkeypatch, **{name: "value" for provider in providers for name in keyed.PROVIDERS[provider]["keys"]})
    calls = []

    def make(provider):
        def fetch(keys, keyword, location, limit, timeout, **kwargs):
            calls.append({"provider": provider, "keyword": keyword, **kwargs})
            value = payloads[provider]
            if isinstance(value, Exception):
                raise value
            return value

        return fetch

    for provider in providers:
        monkeypatch.setitem(keyed.FETCHERS, provider, make(provider))
    return calls


def test_scrape_reads_every_ready_service(monkeypatch):
    calls = _adapter_with(
        monkeypatch,
        ["jooble", "findwork"],
        {
            "jooble": _payload_jooble(),
            "findwork": {"results": []},
        },
    )
    frame = KeyedApiAdapter().scrape(
        {"keywords": "warehouse supervisor", "location": "New York, NY"},
        {"providers": ["jooble", "findwork"], "keys": {}},
    )
    assert len(frame) == 1
    assert {call["provider"] for call in calls} == {"jooble", "findwork"}
    assert frame.iloc[0]["platform"] == "Jooble"


def test_one_refused_key_never_stops_the_other_service(monkeypatch):
    import requests

    class Response:
        status_code = 401

    error = requests.HTTPError("401")
    error.response = Response()
    _adapter_with(
        monkeypatch,
        ["jooble", "findwork"],
        {
            "jooble": error,
            "findwork": {"results": [{"id": 1, "role": "Lead", "company_name": "Acme", "url": "u"}]},
        },
    )
    adapter = KeyedApiAdapter()
    frame = adapter.scrape(
        {"keywords": "lead"},
        {"providers": ["jooble", "findwork"], "keys": {}},
    )
    assert len(frame) == 1
    assert frame.iloc[0]["platform"] == "Findwork"
    assert any("key rejected" in str(issue) for issue in adapter.drain_issues())


def test_a_throttled_service_reports_the_call_limit(monkeypatch):
    import requests

    class Response:
        status_code = 429

    error = requests.HTTPError("429")
    error.response = Response()
    _adapter_with(monkeypatch, ["jooble"], {"jooble": error})
    adapter = KeyedApiAdapter()
    adapter.scrape({"keywords": "lead"}, {"providers": ["jooble"], "keys": {}})
    assert any("429" in str(issue) for issue in adapter.drain_issues())


def test_scrape_returns_an_empty_frame_when_nothing_matches(monkeypatch):
    _adapter_with(monkeypatch, ["jooble"], {"jooble": {"jobs": []}})
    frame = KeyedApiAdapter().scrape({"keywords": "nothing"}, {"providers": ["jooble"]})
    assert frame.empty


# ---------------------------------------------------------------------------
# Profile wiring
# ---------------------------------------------------------------------------


def test_a_profile_naming_no_service_leaves_the_engine_off():
    runtime = normalize_sources({"sources": {"keyed_api": {"enabled": True}}})
    assert "keyed_api" not in runtime["enabled"]
    assert runtime["engines"]["keyed_api"]["providers"] == []


def test_an_explicit_enable_without_a_key_fails_validation_before_the_scrape(monkeypatch):
    """A profile copied from someone else names the service but holds no secret."""
    from engine.sweep_config import validate_sources

    profile = {"sources": {"keyed_api": {"enabled": True, "providers": ["jooble"]}}}
    runtime = normalize_sources(profile)
    # The profile asked for it, so the engine is named in the run.
    assert "keyed_api" in runtime["enabled"]
    # Validation is where the missing variable surfaces, before any request.
    errors = validate_sources({"keyed_api": runtime["engines"]["keyed_api"]})
    assert errors and "JOOBLE_API_KEY" in errors[0]

    _set(monkeypatch, JOOBLE_API_KEY="abc")
    runtime = normalize_sources(profile)
    assert validate_sources({"keyed_api": runtime["engines"]["keyed_api"]}) == []


def test_naming_providers_alone_never_turns_the_engine_on(monkeypatch):
    """Same contract as free_api: a provider list is a wish, not a switch."""
    profile = {"sources": {"keyed_api": {"providers": ["jooble"]}}}
    assert "keyed_api" not in normalize_sources(profile)["enabled"]

    _set(monkeypatch, JOOBLE_API_KEY="abc")
    assert "keyed_api" not in normalize_sources(profile)["enabled"]


def test_the_platform_picker_names_the_services(monkeypatch):
    _set(monkeypatch, JOOBLE_API_KEY="abc")
    profile = {
        "sources": {"keyed_api": {"enabled": True, "providers": ["jooble", "adzuna"]}},
        "platforms": {"adzuna": False},
    }
    runtime = normalize_sources(profile)
    assert runtime["engines"]["keyed_api"]["platforms"] == {"adzuna": False}
    assert "keyed_api" in runtime["enabled"]


# ---------------------------------------------------------------------------
# probe: one real request, reported plainly
# ---------------------------------------------------------------------------


def test_probe_names_the_missing_variable_before_any_request(monkeypatch):
    """No key means no request; the line is the signup instruction."""
    called = []
    monkeypatch.setitem(keyed.FETCHERS, "usajobs", lambda *a, **k: called.append(1) or [])

    line = keyed.probe("usajobs")

    assert "USAJOBS_API_KEY" in line
    assert "USAJOBS_EMAIL" in line
    assert "developer.usajobs.gov" in line
    assert called == [], "a probe without a key must not reach the network"


def test_probe_reports_the_rows_a_good_key_returned(monkeypatch):
    _set(monkeypatch, USAJOBS_API_KEY="k", USAJOBS_EMAIL="me@example.com")
    monkeypatch.setitem(keyed.FETCHERS, "usajobs", lambda *a, **k: [{"title": "a"}, {"title": "b"}, {"title": "c"}])

    line = keyed.probe("usajobs", keyword="administrative", limit=3)

    assert line == "USAJobs: key accepted, 3 rows for 'administrative'"


def test_probe_says_accepted_when_the_key_works_but_nothing_matched(monkeypatch):
    _set(monkeypatch, USAJOBS_API_KEY="k", USAJOBS_EMAIL="me@example.com")
    monkeypatch.setitem(keyed.FETCHERS, "usajobs", lambda *a, **k: [])

    assert keyed.probe("usajobs", keyword="astronaut") == "USAJobs: key accepted, no rows for 'astronaut'"


@pytest.mark.parametrize("status, expected", [(401, "key rejected"), (403, "key rejected"), (429, "call limit reached (429)")])
def test_probe_translates_a_refusal_to_plain_words(monkeypatch, status, expected):
    _set(monkeypatch, USAJOBS_API_KEY="k", USAJOBS_EMAIL="me@example.com")

    def refuse(*_a, **_k):
        response = requests.Response()
        response.status_code = status
        raise requests.HTTPError(f"{status}", response=response)

    monkeypatch.setitem(keyed.FETCHERS, "usajobs", refuse)

    assert keyed.probe("usajobs") == f"USAJobs: {expected}"


def test_probe_never_prints_the_key(monkeypatch):
    _set(monkeypatch, USAJOBS_API_KEY="super-secret-value", USAJOBS_EMAIL="me@example.com")
    monkeypatch.setitem(keyed.FETCHERS, "usajobs", lambda *a, **k: [{"title": "a"}])

    assert "super-secret-value" not in keyed.probe("usajobs")


def test_probe_names_an_unknown_service_instead_of_raising():
    assert keyed.probe("monster") == "unknown service 'monster'"


# ---------------------------------------------------------------------------
# Adzuna asks the profile's own country
# ---------------------------------------------------------------------------


def test_adzuna_routes_a_country_to_its_own_index():
    from engine.countries import adzuna_route, has_adzuna_route

    assert adzuna_route("DE") == "de"
    assert adzuna_route("gb") == "gb"
    assert adzuna_route("NG") == ""
    assert has_adzuna_route("ES") is True
    assert has_adzuna_route("JP") is False


def test_adzuna_asks_the_german_index_for_a_german_profile(monkeypatch):
    seen = {}

    class Response:
        status_code = 200

        def raise_for_status(self):
            return None

        def json(self):
            return {"results": []}

    def fake_get(url, **kwargs):
        seen["url"] = url
        return Response()

    monkeypatch.setattr(keyed.requests, "get", fake_get)

    keyed._fetch_adzuna({"ADZUNA_APP_ID": "i", "ADZUNA_APP_KEY": "k"}, "lager", "Berlin", 10, 5, country="DE")

    assert seen["url"] == "https://api.adzuna.com/v1/api/jobs/de/search/1"


def test_adzuna_keeps_the_american_index_when_the_profile_names_no_country(monkeypatch):
    seen = {}

    class Response:
        status_code = 200

        def raise_for_status(self):
            return None

        def json(self):
            return {"results": []}

    monkeypatch.setattr(keyed.requests, "get", lambda url, **k: seen.update(url=url) or Response())

    keyed._fetch_adzuna({"ADZUNA_APP_ID": "i", "ADZUNA_APP_KEY": "k"}, "warehouse", "", 10, 5)

    assert seen["url"] == "https://api.adzuna.com/v1/api/jobs/us/search/1"


def test_adzuna_stands_down_for_a_country_it_does_not_serve(monkeypatch):
    """A Lagos profile must not read the American index and call it coverage."""
    _set(monkeypatch, ADZUNA_APP_ID="i", ADZUNA_APP_KEY="k")
    calls = []
    monkeypatch.setitem(keyed.FETCHERS, "adzuna", lambda *a, **k: calls.append(a) or {"results": []})

    adapter = KeyedApiAdapter()
    adapter.scrape(
        {"keywords": "warehouse", "country": "NG"},
        {"providers": ["adzuna"], "keys": {}},
    )

    assert calls == []
    assert any("no site for NG" in str(issue) for issue in adapter.drain_issues())


def test_scrape_hands_the_profile_country_to_the_service(monkeypatch):
    _set(monkeypatch, ADZUNA_APP_ID="i", ADZUNA_APP_KEY="k")
    calls = []
    monkeypatch.setitem(keyed.FETCHERS, "adzuna", lambda *a, **k: calls.append(k) or {"results": []})

    KeyedApiAdapter().scrape(
        {"keywords": "lager", "country": "de"},
        {"providers": ["adzuna"], "keys": {}},
    )

    assert calls and calls[0]["country"] == "DE"
