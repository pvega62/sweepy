"""Tests for the SmartRecruiters source and its wiring into ATS discovery."""

from unittest.mock import MagicMock

from engine import discovery
from engine.sources import load_smartrecruiters_slugs
from engine.sources import smartrecruiters as sr


def _list_row(**overrides):
    row = {
        "id": "744000163305142",
        "name": "Warehouse Supervisor",
        "company": {"identifier": "SGS", "name": "SGS"},
        "releasedDate": "12/01/2026 06:31:50",
        "location": {
            "city": "Newark",
            "region": "NJ",
            "country": "us",
            "remote": False,
            "hybrid": False,
            "fullLocation": "Newark, NJ, United States",
        },
        "department": "",
        "function": {"id": "logistics", "label": "Logistics"},
        "typeOfEmployment": {"id": "permanent", "label": "Full-time"},
    }
    row.update(overrides)
    return row


def _detail_payload(**overrides):
    payload = {
        "id": "744000163305142",
        "name": "Warehouse Supervisor",
        "releasedDate": "12/01/2026 06:31:50",
        "applyUrl": "https://jobs.smartrecruiters.com/SGS/744000163305142-warehouse-supervisor?oga=true",
        "postingUrl": "https://jobs.smartrecruiters.com/SGS/744000163305142-warehouse-supervisor",
        "location": {
            "city": "Newark",
            "region": "NJ",
            "country": "us",
            "remote": False,
            "hybrid": True,
            "fullLocation": "Newark, NJ, United States",
        },
        "jobAd": {
            "sections": {
                "jobDescription": {"text": "Lead the outbound shipping shift."},
                "qualifications": {"text": "Forklift certification and 3 years in WMS."},
            }
        },
    }
    payload.update(overrides)
    return payload


def _resp(payload):
    r = MagicMock()
    r.json.return_value = payload
    r.raise_for_status.return_value = None
    return r


def test_normalize_reads_list_row_fields():
    job = sr.normalize(_list_row(), "SGS")
    assert job["platform"] == "SmartRecruiters"
    assert job["company"] == "SGS"
    assert job["title"] == "Warehouse Supervisor"
    assert job["location"] == "Newark, NJ, United States"
    assert job["currency"] == "USD"
    assert job["job_type"] == "Full-time"
    assert job["url"] == "https://jobs.smartrecruiters.com/SGS/744000163305142"


def test_normalize_skips_row_with_no_id():
    assert sr.normalize(_list_row(id=""), "SGS") is None


def test_normalize_marks_remote():
    job = sr.normalize(
        _list_row(location={"city": "Austin", "region": "TX", "remote": True, "fullLocation": "Austin, TX"}),
        "SGS",
    )
    assert job["remote"] is True
    assert job["location"] == "Austin, TX (Remote)"
    assert job["workplace_type"] == "remote"


def test_fetch_matches_titles_before_fetching_descriptions(monkeypatch):
    calls = []

    def fake_get(url, params=None, headers=None, timeout=None):
        calls.append((url, params))
        if url.endswith("/postings"):
            return _resp({
                "totalFound": 2,
                "content": [
                    _list_row(id="1", name="Licensed Chemist"),
                    _list_row(id="2", name="Warehouse Supervisor"),
                ],
            })
        return _resp(_detail_payload(id="2"))

    monkeypatch.setattr(sr.requests, "get", fake_get)
    jobs = sr.fetch_smartrecruiters_slug("SGS", titles=["warehouse supervisor"], country="us")

    assert len(jobs) == 1
    assert jobs[0]["title"] == "Warehouse Supervisor"
    assert "outbound shipping" in jobs[0]["description"]
    assert "WMS" in jobs[0]["description"]
    assert jobs[0]["apply_url"].endswith("?oga=true")
    # Only the matching posting received a detail request, never the chemist.
    detail_urls = [url for url, _ in calls if not url.endswith("/postings")]
    assert detail_urls == ["https://api.smartrecruiters.com/v1/companies/SGS/postings/2"]
    list_params = [params for url, params in calls if url.endswith("/postings")][0]
    assert list_params["country"] == "us"


def test_fetch_paginates_and_caps_detail_fetches(monkeypatch):
    page_one = [_list_row(id=f"p1-{i}", name="Warehouse Supervisor") for i in range(100)]
    page_two = [_list_row(id="p2-0", name="Warehouse Supervisor")]

    def fake_get(url, params=None, headers=None, timeout=None):
        if url.endswith("/postings"):
            return _resp({"totalFound": 101, "content": page_one if params["offset"] == 0 else page_two})
        return _resp(_detail_payload(id=url.rsplit("/", 1)[-1]))

    monkeypatch.setattr(sr.requests, "get", fake_get)
    jobs = sr.fetch_smartrecruiters_slug("SGS", titles=["warehouse supervisor"], max_details=3)

    assert len(jobs) == 101
    enriched = [j for j in jobs if j["description"]]
    assert len(enriched) == 3


def test_detail_failure_keeps_the_listing_usable(monkeypatch):
    def fake_get(url, params=None, headers=None, timeout=None):
        if url.endswith("/postings"):
            return _resp({"totalFound": 1, "content": [_list_row(id="9")]})
        raise RuntimeError("timeout")

    monkeypatch.setattr(sr.requests, "get", fake_get)
    jobs = sr.fetch_smartrecruiters_slug("SGS", titles=["warehouse supervisor"])
    assert len(jobs) == 1
    assert jobs[0]["url"] == "https://jobs.smartrecruiters.com/SGS/9"


def test_seed_list_loads_verified_employers():
    slugs = load_smartrecruiters_slugs()
    assert "SGS" in slugs
    assert "Aramark" in slugs


def test_the_seed_list_narrows_to_a_profiles_sectors():
    """An hourly-workforce list is noise for a technical-writing profile."""
    assert load_smartrecruiters_slugs(sectors=["27"]) == []
    assert "SGS" in load_smartrecruiters_slugs(sectors=["53"])
    assert "Securitas" not in load_smartrecruiters_slugs(sectors=["53"])
    # No sector selection reads the whole list, as it did before the tags existed.
    assert load_smartrecruiters_slugs() == load_smartrecruiters_slugs(sectors=[])


def test_the_harvested_pool_cannot_widen_a_sector_scoped_read(monkeypatch, tmp_path):
    """The pool is untyped, so it would have restored every employer the tags drop."""
    from engine import sources as srm_sources

    (tmp_path / "smartrecruiters_harvested.txt").write_text(
        "mayoclinic1   # harvested\n"
        "taggedco      # harvested, sect:53\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(srm_sources, "HARVESTED_DIR", str(tmp_path))

    assert srm_sources.merge_harvested([], "smartrecruiters", "") == ["mayoclinic1", "taggedco"]
    # A writer selects sector 27: the untyped tenant stays out, and the one that
    # declares sector 53 stays out too.
    assert srm_sources.merge_harvested([], "smartrecruiters", "", sectors=["27"]) == []
    assert srm_sources.merge_harvested([], "smartrecruiters", "", sectors=["53"]) == ["taggedco"]


def test_discover_sources_scopes_smartrecruiters_to_the_profiles_sectors(monkeypatch):
    """The sector codes travel from the profile into the seed loader."""
    monkeypatch.setattr(discovery, "_REQUEST_DELAY", 0)
    monkeypatch.setattr(discovery, "load_ashby_orgs", lambda **_k: [])
    monkeypatch.setattr(discovery, "load_workable_slugs", lambda **_k: [])
    monkeypatch.setattr(discovery, "load_greenhouse_boards", lambda **_k: [])
    monkeypatch.setattr(discovery, "load_lever_companies", lambda **_k: [])
    monkeypatch.setattr(discovery, "load_builtin_categories", lambda **_k: [])
    seen = {}

    def _loader(**kwargs):
        seen.update(kwargs)
        return []

    monkeypatch.setattr(discovery, "load_smartrecruiters_slugs", _loader)

    discovery.discover_sources(
        {
            "builtinnyc": {"enabled": False},
            "seed_lists": {"enabled": True},
            "smartrecruiters": {"sectors": ["27"]},
        },
        titles=["technical writer"],
    )

    assert seen["sectors"] == ["27"]


def test_discover_sources_calls_smartrecruiters(monkeypatch):
    monkeypatch.setattr(discovery, "_REQUEST_DELAY", 0)
    monkeypatch.setattr(discovery, "load_ashby_orgs", lambda: [])
    monkeypatch.setattr(discovery, "load_workable_slugs", lambda: [])
    monkeypatch.setattr(discovery, "load_greenhouse_boards", lambda **_kwargs: [])
    monkeypatch.setattr(discovery, "load_lever_companies", lambda: [])
    monkeypatch.setattr(discovery, "load_builtin_categories", lambda: [])
    monkeypatch.setattr(discovery, "load_smartrecruiters_slugs", lambda: ["SGS"])
    monkeypatch.setattr(
        discovery,
        "fetch_smartrecruiters_slug",
        lambda slug, **_kwargs: [sr.normalize(_list_row(), slug)],
    )

    jobs, counts = discovery.discover_sources(
        {
            "builtinnyc": {"enabled": False},
            "seed_lists": {"enabled": True},
        },
        titles=["warehouse supervisor"],
    )
    assert len(jobs) == 1
    assert counts["SmartRecruiters"] == 1
