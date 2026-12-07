"""Tests for the six keyless job feeds behind the free_api engine."""

from __future__ import annotations

import pytest

from engine.adapters import ADAPTERS, get_adapter
from engine.adapters import free_api_adapter as free_api
from engine.adapters.free_api_adapter import (
    FreeApiAdapter,
    clear_feed_cache,
    fetch_provider,
)
from engine.engine_defaults import ENGINE_ORDER
from engine.sweep_config import normalize_sources


@pytest.fixture(autouse=True)
def _clean_cache():
    clear_feed_cache()
    yield
    clear_feed_cache()


def _fetcher(payload, calls=None):
    """Return a fetch callable that records its calls and answers with ``payload``."""

    def fetch(url, params, timeout):
        if calls is not None:
            calls.append({"url": url, "params": dict(params or {})})
        return payload

    return fetch


# ---------------------------------------------------------------------------
# Readers
# ---------------------------------------------------------------------------


def test_remotive_row_carries_body_company_and_location():
    payload = {
        "jobs": [
            {
                "id": "2091165",
                "title": "Technical Writer",
                "company_name": "Fluence",
                "url": "https://remotive.com/job/2091165",
                "description": "<p>Write the docs.</p>",
                "candidate_required_location": "Worldwide",
                "publication_date": "2026-11-29T18:56:57",
                "job_type": "contract",
                "tags": ["docs", "api"],
            }
        ]
    }
    rows = fetch_provider("remotive", titles=["technical writer"], fetch=_fetcher(payload))

    assert len(rows) == 1
    row = rows[0]
    assert row["platform"] == "Remotive"
    assert row["company"] == "Fluence"
    assert row["location"] == "Worldwide"
    assert row["description"] == "Write the docs."
    assert row["employment_type"] == "contract"
    assert row["skills"] == "docs, api"
    assert row["remote"] is True
    assert row["workplace_type"] == "remote"
    assert row["posted_at"].startswith("2026-11-29")


def test_remoteok_skips_the_terms_notice_and_maps_position():
    payload = [
        {"last_updated": "1796122180", "legal": "Link back, please."},
        {
            "id": "1138361",
            "position": "Senior Product Designer",
            "company": "Vonage",
            "url": "https://remoteOK.com/remote-jobs/1",
            "apply_url": "https://remoteOK.com/remote-jobs/1",
            "description": "<p>Design things.</p>",
            "location": "Europe",
            "date": "2026-11-30T11:20:42+00:00",
            "salary_min": "90000",
            "salary_max": "120000",
            "tags": ["design"],
        },
    ]
    rows = fetch_provider("remoteok", titles=["designer"], fetch=_fetcher(payload))

    assert len(rows) == 1
    assert rows[0]["title"] == "Senior Product Designer"
    assert rows[0]["salary_min"] == 90000
    assert rows[0]["salary_max"] == 120000


def test_arbeitnow_turns_epoch_stamps_into_iso_dates():
    payload = {
        "data": [
            {
                "slug": "x-1",
                "title": "Senior Group Accountant",
                "company_name": "Isar Aerospace",
                "url": "https://arbeitnow.com/jobs/x-1",
                "description": "<p>Close the books.</p>",
                "location": "Parsdorf",
                "created_at": "1796119255",
                "job_types": ["full-time"],
                "tags": ["finance"],
            }
        ]
    }
    rows = fetch_provider("arbeitnow", titles=["accountant"], fetch=_fetcher(payload))

    assert rows[0]["posted_at"] == "2026-12-01"
    assert rows[0]["employment_type"] == "full-time"


def test_jobicy_maps_salary_and_sends_the_title_as_a_tag():
    calls = []
    payload = {
        "jobs": [
            {
                "id": "165187",
                "jobTitle": "Product Marketing Lead",
                "companyName": "Vesta",
                "url": "https://jobicy.com/jobs/165187",
                "jobDescription": "<p>Own the launch.</p>",
                "jobGeo": "USA",
                "pubDate": "2026-12-01T08:31:58+00:00",
                "salaryMin": "185000",
                "salaryMax": "225000",
                "salaryCurrency": "USD",
                "salaryPeriod": "yearly",
                "jobType": ["Full-Time"],
            }
        ]
    }
    rows = fetch_provider(
        "jobicy", keywords="marketing lead", titles=["marketing"], fetch=_fetcher(payload, calls)
    )

    assert calls[0]["params"]["tag"] == "marketing lead"
    assert calls[0]["params"]["count"] == 50
    assert rows[0]["salary_min"] == 185000
    assert rows[0]["salary_period"] == "yearly"
    assert rows[0]["employment_type"] == "Full-Time"


def test_himalayas_names_the_country_scope():
    payload = {
        "jobs": [
            {
                "title": "Senior Accountant",
                "companyName": "Veta Virtual",
                "applicationLink": "https://himalayas.app/jobs/1",
                "description": "<p>Books.</p>",
                "pubDate": "1796119771",
                "locationRestrictions": ["United States", "Canada"],
                "minSalary": "24",
                "maxSalary": "28",
                "currency": "USD",
                "salaryPeriod": "hourly",
                "employmentType": "Contractor",
            }
        ]
    }
    rows = fetch_provider("himalayas", titles=["accountant"], fetch=_fetcher(payload))

    assert rows[0]["location"] == "United States (Remote)"
    assert rows[0]["salary_period"] == "hourly"
    assert rows[0]["posted_at"] == "2026-12-01"


def test_working_nomads_row_is_readable():
    payload = [
        {
            "title": "Senior Back-end Developer",
            "company_name": "Lemon.io",
            "url": "https://www.workingnomads.com/job/go/2054343/",
            "description": "<p>Python.</p>",
            "location": "EU, US, Canada",
            "pub_date": "2026-11-27T11:15:47-05:00",
            "category_name": "Development",
            "tags": "back-end,python",
        }
    ]
    rows = fetch_provider("working_nomads", titles=["developer"], fetch=_fetcher(payload))

    assert rows[0]["platform"] == "Working Nomads"
    assert rows[0]["company"] == "Lemon.io"
    assert rows[0]["skills"] == "back-end, python"


def test_a_row_without_a_title_or_a_link_is_dropped():
    payload = {"jobs": [{"title": "", "url": "https://example.com/1"}, {"title": "Writer"}]}

    assert fetch_provider("remotive", titles=["writer"], fetch=_fetcher(payload)) == []


def test_title_filter_keeps_only_matching_rows():
    payload = {
        "jobs": [
            {"title": "Technical Writer", "url": "https://a.example/1"},
            {"title": "Warehouse Manager", "url": "https://a.example/2"},
        ]
    }
    rows = fetch_provider("remotive", titles=["technical writer"], fetch=_fetcher(payload))

    assert [row["title"] for row in rows] == ["Technical Writer"]


def test_an_empty_title_list_keeps_every_row():
    payload = {"jobs": [{"title": "Anything", "url": "https://a.example/1"}]}

    assert len(fetch_provider("remotive", titles=[], fetch=_fetcher(payload))) == 1


def test_max_age_days_drops_only_dated_rows():
    payload = {
        "jobs": [
            {"title": "Old Writer", "url": "https://a.example/1", "publication_date": "2020-01-01T00:00:00"},
            {"title": "New Writer", "url": "https://a.example/2", "publication_date": "2026-11-30T00:00:00"},
            {"title": "Undated Writer", "url": "https://a.example/3"},
        ]
    }
    rows = fetch_provider("remotive", titles=["writer"], max_age_days=30, fetch=_fetcher(payload))

    assert sorted(row["title"] for row in rows) == ["New Writer", "Undated Writer"]


# ---------------------------------------------------------------------------
# Request budget
# ---------------------------------------------------------------------------


def test_one_feed_serves_every_title_in_a_sweep():
    calls = []
    payload = {"jobs": [{"title": "Technical Writer", "url": "https://a.example/1"}]}
    fetch = _fetcher(payload, calls)

    for title in ("technical writer", "api writer", "ux writer"):
        fetch_provider("remotive", keywords=title, titles=[title], fetch=fetch)

    assert len(calls) == 1


def test_a_searchable_feed_asks_once_per_title():
    calls = []
    payload = {"jobs": [{"title": "Writer", "url": "https://a.example/1"}]}
    fetch = _fetcher(payload, calls)

    for title in ("writer", "editor"):
        fetch_provider("jobicy", keywords=title, titles=[title], fetch=fetch)

    assert [call["params"]["tag"] for call in calls] == ["writer", "editor"]


def test_an_unknown_provider_raises_a_readable_error():
    with pytest.raises(ValueError, match="Unknown free_api provider"):
        fetch_provider("monster", fetch=_fetcher({}))


# ---------------------------------------------------------------------------
# Adapter contract
# ---------------------------------------------------------------------------


def test_scrape_returns_a_frame_with_the_common_columns(monkeypatch):
    monkeypatch.setattr(
        free_api,
        "fetch_provider",
        lambda provider, **kwargs: [
            {
                "title": "Technical Writer",
                "company": "Acme",
                "url": "https://acme.example/1",
                "platform": "Remotive",
                "description": "Docs.",
                "posted_at": "2026-11-30",
                "remote": True,
            }
        ],
    )
    adapter = FreeApiAdapter()
    frame = adapter.scrape({"keywords": "technical writer"}, {"providers": ["remotive"]})

    assert list(frame["title"]) == ["Technical Writer"]
    assert frame.iloc[0]["platform"] == "Remotive"


def test_a_dead_feed_records_an_issue_and_never_raises(monkeypatch):
    def boom(provider, **kwargs):
        raise RuntimeError("feed exploded")

    monkeypatch.setattr(free_api, "fetch_provider", boom)
    adapter = FreeApiAdapter()
    frame = adapter.scrape({"keywords": "writer"}, {"providers": ["remotive", "remoteok"]})

    assert frame.empty
    issues = adapter.drain_issues()
    assert {issue["target"] for issue in issues} == {"remotive", "remoteok"}
    assert all("failed" in issue["reason"] for issue in issues)


def test_a_rate_limited_feed_says_so():
    class _Response:
        status_code = 429

    class _Error(Exception):
        response = _Response()

    assert free_api._reason(_Error()) == "feed rate limited (429)"


def test_a_moved_feed_says_so():
    class _Response:
        status_code = 404

    class _Error(Exception):
        response = _Response()

    assert free_api._reason(_Error()) == "feed moved (404)"


def test_preflight_ignores_unknown_feeds_and_keeps_known_ones(caplog):
    adapter = FreeApiAdapter()
    cfg = adapter.preflight({"providers": ["remotive", "monster"]})

    assert cfg["providers"] == ["remotive"]
    assert "monster" in caplog.text


def test_preflight_refuses_an_empty_provider_list():
    with pytest.raises(ValueError, match="at least one feed"):
        FreeApiAdapter().preflight({"providers": []})


def test_preflight_honors_the_platform_picker():
    cfg = FreeApiAdapter().preflight(
        {"providers": ["remotive", "jobicy", "himalayas"], "platforms": {"jobicy": False}}
    )

    assert cfg["providers"] == ["remotive", "himalayas"]


def test_preflight_reads_a_platform_list_for_this_engine():
    cfg = FreeApiAdapter().preflight(
        {"providers": ["remotive", "jobicy"], "platforms": {"free_api": ["jobicy"]}}
    )

    assert cfg["providers"] == ["jobicy"]


def test_engine_is_registered_and_ordered():
    assert "free_api" in ADAPTERS
    assert get_adapter("free_api").name == "free_api"
    assert "free_api" in ENGINE_ORDER


# ---------------------------------------------------------------------------
# Profile wiring
# ---------------------------------------------------------------------------


def test_free_api_stays_off_until_a_profile_names_its_feeds():
    runtime = normalize_sources({"search": {"titles": ["Writer"]}})

    assert "free_api" not in runtime["enabled"]


def test_a_profile_that_names_feeds_enables_the_engine():
    runtime = normalize_sources(
        {
            "search": {"titles": ["Writer"]},
            "sources": {"free_api": {"enabled": True, "providers": ["remotive", "jobicy"]}},
        }
    )

    assert "free_api" in runtime["enabled"]
    assert runtime["engines"]["free_api"]["providers"] == ["remotive", "jobicy"]


def test_an_enabled_engine_without_feeds_is_not_run():
    runtime = normalize_sources(
        {"search": {"titles": ["Writer"]}, "sources": {"free_api": {"enabled": True}}}
    )

    assert "free_api" not in runtime["enabled"]


def test_the_profile_platform_gate_reaches_the_adapter():
    runtime = normalize_sources(
        {
            "search": {"titles": ["Writer"]},
            "platforms": {"jobicy": False},
            "sources": {"free_api": {"enabled": True, "providers": ["remotive", "jobicy"]}},
        }
    )
    cfg = FreeApiAdapter().preflight(runtime["engines"]["free_api"])

    assert cfg["providers"] == ["remotive"]
