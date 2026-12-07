"""Tests for the Recruitee, Personio, and Rippling keyless readers."""

import xml.etree.ElementTree as ET
from unittest.mock import MagicMock

import pandas as pd

from engine import discovery
from engine.sources import personio, recruitee, rippling


def _resp(payload=None, content=None, status=200):
    response = MagicMock()
    response.status_code = status
    response.json.return_value = payload
    response.content = content if content is not None else b""
    response.raise_for_status.return_value = None
    return response


# -- Recruitee --------------------------------------------------------------


def _offer(**overrides):
    offer = {
        "id": 991,
        "title": "Operations Manager",
        "description": "<p>Run the Amsterdam warehouse shift.</p>",
        "requirements": "<p>Three years of WMS work.</p>",
        "careers_url": "https://bunq.recruitee.com/o/operations-manager",
        "careers_apply_url": "https://bunq.recruitee.com/o/operations-manager/apply",
        "city": "Amsterdam",
        "state_name": "Noord-Holland",
        "country": "Netherlands",
        "company_name": "bunq",
        "department": "Operations",
        "employment_type_code": "fulltime",
        "published_at": "2026-11-20T10:00:00Z",
        "remote": False,
        "hybrid": False,
        "on_site": True,
        "salary": {"min": 60000, "max": 75000, "currency": "EUR"},
    }
    offer.update(overrides)
    return offer


def test_recruitee_normalizes_an_offer_with_its_body(monkeypatch):
    monkeypatch.setattr(recruitee.requests, "get", lambda *a, **k: _resp({"offers": [_offer()]}))

    jobs = recruitee.fetch_recruitee_tenant("bunq")

    assert len(jobs) == 1
    job = jobs[0]
    assert job["platform"] == "Recruitee"
    assert job["title"] == "Operations Manager"
    assert job["location"] == "Amsterdam, Noord-Holland, Netherlands"
    assert "Run the Amsterdam warehouse shift." in job["description"]
    assert "Three years of WMS work." in job["description"]
    assert (job["min_amount"], job["max_amount"], job["currency"]) == (60000.0, 75000.0, "EUR")
    assert job["workplace_type"] == "on-site"


def test_recruitee_marks_a_remote_offer_and_filters_titles(monkeypatch):
    offers = [
        _offer(title="Operations Manager", remote=True, hybrid=False, on_site=False),
        _offer(title="Compliance Agent", id=2),
    ]
    monkeypatch.setattr(recruitee.requests, "get", lambda *a, **k: _resp({"offers": offers}))

    jobs = recruitee.fetch_recruitee_tenant("bunq", titles=["operations"])

    assert [job["title"] for job in jobs] == ["Operations Manager"]
    assert jobs[0]["location"].endswith("(Remote)")
    assert jobs[0]["workplace_type"] == "remote"


def test_recruitee_skips_an_offer_with_no_url():
    assert recruitee.normalize(_offer(careers_url="", careers_apply_url=""), "bunq") is None


def test_recruitee_falls_back_to_the_apply_url():
    job = recruitee.normalize(_offer(careers_url=""), "bunq")

    assert job["url"].endswith("/apply")


# -- Personio ---------------------------------------------------------------

_PERSONIO_XML = """<?xml version="1.0" encoding="utf-8"?>
<workzag-jobs>
  <position>
    <id>2901011</id>
    <office>Hamburg</office>
    <additionalOffices><office>Berlin</office></additionalOffices>
    <department>Logistik</department>
    <name>Warehouse Supervisor (m/w/d)</name>
    <jobDescriptions>
      <jobDescription><name>Your tasks</name><value><![CDATA[<p>Lead the night shift.</p>]]></value></jobDescription>
      <jobDescription><name>Your profile</name><value><![CDATA[<p>Forklift licence.</p>]]></value></jobDescription>
    </jobDescriptions>
    <employmentType>permanent</employmentType>
    <keywords>lager,stapler,WMS</keywords>
    <createdAt>2026-11-23T13:38:05+00:00</createdAt>
  </position>
  <position>
    <id>2901012</id>
    <office>Munich</office>
    <name>Accountant</name>
    <jobDescriptions></jobDescriptions>
    <keywords>DATEV,Buchhaltung,Monatsabschluss</keywords>
  </position>
</workzag-jobs>
"""


def test_personio_reads_positions_and_offices(monkeypatch):
    monkeypatch.setattr(
        personio.requests, "get", lambda *a, **k: _resp(content=_PERSONIO_XML.encode("utf-8"))
    )

    jobs = personio.fetch_personio_tenant("1komma5grad")

    assert [job["title"] for job in jobs] == [
        "Warehouse Supervisor (m/w/d)",
        "Accountant",
    ]
    first = jobs[0]
    assert first["location"] == "Hamburg, Berlin"
    assert first["url"] == "https://1komma5grad.jobs.personio.de/job/2901011"
    assert "Lead the night shift." in first["description"]
    assert "Forklift licence." in first["description"]
    assert first["department"] == "Logistik"


def test_personio_falls_back_to_keywords_when_the_feed_has_no_body(monkeypatch):
    monkeypatch.setattr(
        personio.requests, "get", lambda *a, **k: _resp(content=_PERSONIO_XML.encode("utf-8"))
    )

    jobs = personio.fetch_personio_tenant("1komma5grad")
    accountant = jobs[1]

    assert accountant["description"] == "DATEV, Buchhaltung, Monatsabschluss"


def test_personio_filters_by_title(monkeypatch):
    monkeypatch.setattr(
        personio.requests, "get", lambda *a, **k: _resp(content=_PERSONIO_XML.encode("utf-8"))
    )

    jobs = personio.fetch_personio_tenant("1komma5grad", titles=["warehouse"])

    assert [job["title"] for job in jobs] == ["Warehouse Supervisor (m/w/d)"]


def test_personio_normalize_rejects_a_position_without_an_id():
    root = ET.fromstring(_PERSONIO_XML)
    position = root.findall("position")[1]
    for node in position.findall("id"):
        position.remove(node)

    assert personio.normalize(position, "1komma5grad") is None


# -- Rippling ---------------------------------------------------------------


def _rippling_row(**overrides):
    row = {
        "uuid": "96601a74",
        "name": "Account Executive",
        "department": {"id": "Sales", "label": "Sales"},
        "url": "https://ats.rippling.com/rippling/jobs/96601a74",
        "workLocation": {"label": "New York, NY", "id": "NY"},
    }
    row.update(overrides)
    return row


def test_rippling_normalizes_a_title_only_board(monkeypatch):
    rows = [
        _rippling_row(),
        _rippling_row(uuid="2", name="Warehouse Lead", workLocation={"label": "Remote - US"}),
    ]
    monkeypatch.setattr(rippling.requests, "get", lambda *a, **k: _resp(rows))

    jobs = rippling.fetch_rippling_slug("rippling")

    assert [job["title"] for job in jobs] == ["Account Executive", "Warehouse Lead"]
    assert jobs[0]["company"] == "Rippling"
    assert jobs[0]["department"] == "Sales"
    assert jobs[0]["location"] == "New York, NY"
    assert jobs[0]["description"] == ""
    assert jobs[1]["remote"] is True


def test_rippling_filters_by_title(monkeypatch):
    rows = [_rippling_row(), _rippling_row(uuid="2", name="Warehouse Lead")]
    monkeypatch.setattr(rippling.requests, "get", lambda *a, **k: _resp(rows))

    jobs = rippling.fetch_rippling_slug("rippling", titles=["warehouse"])

    assert [job["title"] for job in jobs] == ["Warehouse Lead"]


# -- discovery wiring -------------------------------------------------------


def test_profile_config_reaches_the_three_new_sources():
    from engine.sweep_config import normalize_sources

    runtime = normalize_sources(
        {
            "sources": {
                "recruitee": {"tenants": ["bunq"]},
                "personio": {"tenants": ["westwing"]},
                "rippling": {"boards": ["rippling"]},
            }
        }
    )

    sources = runtime["engines"]["ats"]["sources"]
    assert sources["recruitee"]["tenants"] == ["bunq"]
    assert sources["personio"]["tenants"] == ["westwing"]
    assert sources["rippling"]["boards"] == ["rippling"]


def test_discovery_runs_the_three_new_readers(monkeypatch):
    monkeypatch.setattr(discovery, "_REQUEST_DELAY", 0)
    monkeypatch.setattr(discovery, "load_ashby_orgs", lambda: [])
    monkeypatch.setattr(discovery, "load_workable_slugs", lambda: [])
    monkeypatch.setattr(discovery, "load_smartrecruiters_slugs", lambda: [])
    monkeypatch.setattr(discovery, "load_greenhouse_boards", lambda broad=False: [])
    monkeypatch.setattr(discovery, "load_lever_companies", lambda: [])
    monkeypatch.setattr(discovery, "load_builtin_categories", lambda: [])
    monkeypatch.setattr(discovery, "merge_harvested", lambda curated, platform, country="": list(curated))

    seen = []

    def fake_recruitee(tenant, titles=None):
        seen.append(("recruitee", tenant))
        return [{"title": "Operations Manager", "url": "https://x/1", "platform": "Recruitee"}]

    def fake_personio(tenant, titles=None):
        seen.append(("personio", tenant))
        return [{"title": "Warehouse Supervisor", "url": "https://x/2", "platform": "Personio"}]

    def fake_rippling(slug, titles=None):
        seen.append(("rippling", slug))
        return [{"title": "Account Executive", "url": "https://x/3", "platform": "Rippling"}]

    monkeypatch.setattr(discovery, "fetch_recruitee_tenant", fake_recruitee)
    monkeypatch.setattr(discovery, "fetch_personio_tenant", fake_personio)
    monkeypatch.setattr(discovery, "fetch_rippling_slug", fake_rippling)

    jobs, counts = discovery._discover_sources_core(
        {
            "recruitee": {"tenants": ["bunq"]},
            "personio": {"tenants": ["westwing"]},
            "rippling": {"boards": ["rippling"]},
            "builtinnyc": {"enabled": False},
        },
        titles=["manager", "warehouse", "account"],
    )

    assert seen == [
        ("recruitee", "bunq"),
        ("personio", "westwing"),
        ("rippling", "rippling"),
    ]
    assert counts == {"Recruitee": 1, "Personio": 1, "Rippling": 1}
    assert len(jobs) == 3


def test_discovery_reports_a_refused_new_board(monkeypatch):
    monkeypatch.setattr(discovery, "_REQUEST_DELAY", 0)
    for name in (
        "load_ashby_orgs",
        "load_workable_slugs",
        "load_smartrecruiters_slugs",
        "load_lever_companies",
        "load_builtin_categories",
    ):
        monkeypatch.setattr(discovery, name, lambda: [])
    monkeypatch.setattr(discovery, "load_greenhouse_boards", lambda broad=False: [])
    monkeypatch.setattr(discovery, "merge_harvested", lambda curated, platform, country="": list(curated))

    def boom(tenant, titles=None):
        raise RuntimeError("HTTP 404 board not found")

    monkeypatch.setattr(discovery, "fetch_rippling_slug", boom)
    reported = []

    discovery._discover_sources_core(
        {
            "recruitee": {"tenants": []},
            "personio": {"tenants": []},
            "rippling": {"boards": ["goneco"]},
            "builtinnyc": {"enabled": False},
        },
        titles=["manager"],
        report=lambda target, reason: reported.append((target, reason)),
    )

    assert reported == [("rippling:goneco", "board not found (404)")]


def test_discovery_counts_a_platform_it_cannot_place(monkeypatch):
    # A platform with no counts entry lands in Aggregators only when that key
    # already exists; otherwise it starts its own tally.
    monkeypatch.setattr(discovery, "_REQUEST_DELAY", 0)
    jobs = [{"title": "Operations Manager", "url": "https://x/1", "platform": "Rippling"}]
    counts = {}
    discovery._add_source_jobs(jobs, [], counts, [], False, True, 0)
    assert counts == {"Rippling": 1}
    assert pd.DataFrame(jobs).shape == (1, 3)
