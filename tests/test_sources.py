import os

import pandas as pd
import pytest
import requests

import engine.discovery as discovery
import engine.sources as sources
import engine.sources.ashby as ashby
from engine.sources.ashby import fetch_ashby_org
from engine.sources.ashby import normalize as normalize_ashby
from engine.sources.builtinnyc import apply_detail, parse_detail, parse_jobs
from engine.sources.greenhouse import normalize as normalize_greenhouse
from engine.sources.lever import normalize as normalize_lever
from engine.sources.workable import normalize as normalize_workable


def _ashby_job(**overrides):
    job = {
        "id": "9b33ebe7",
        "title": "Technical Writer",
        "department": "Engineering",
        "employmentType": "FullTime",
        "location": "New York",
        "isRemote": False,
        "workplaceType": "OnSite",
        "publishedAt": "2024-10-23T20:10:46Z",
        "jobUrl": "https://jobs.ashbyhq.com/modal/9b33ebe7",
        "applyUrl": "https://jobs.ashbyhq.com/modal/9b33ebe7/application",
        "descriptionPlain": "About us.",
        "compensation": {
            "compensationTiers": [
                {"components": [
                    {"compensationType": "Salary", "currencyCode": "USD", "minValue": 100000, "maxValue": 120000},
                ]}
            ]
        },
    }
    job.update(overrides)
    return job


def test_ashby_normalize_fields():
    job = normalize_ashby(_ashby_job(), "modal")
    assert job["platform"] == "Ashby"
    assert job["title"] == "Technical Writer"
    assert job["company"] == "Modal"
    assert job["department"] == "Engineering"
    assert job["url"] == "https://jobs.ashbyhq.com/modal/9b33ebe7"
    assert job["min_amount"] == 100000.0
    assert job["max_amount"] == 120000.0
    assert job["currency"] == "USD"
    assert job["remote"] is False


def test_ashby_normalize_remote():
    job = normalize_ashby(_ashby_job(isRemote=True, workplaceType="Remote"), "modal")
    assert job["remote"] is True
    assert "(Remote)" in job["location"]


def test_ashby_normalize_skips_missing_url():
    assert normalize_ashby(_ashby_job(jobUrl=""), "modal") is None


def test_ashby_fetch_404_returns_empty(monkeypatch):
    class _Resp:
        status_code = 404

        def raise_for_status(self):
            raise requests.HTTPError("404 Not Found")

    monkeypatch.setattr(ashby.requests, "get", lambda *a, **k: _Resp())
    assert fetch_ashby_org("stale-org") == []


def test_ashby_seed_orgs_are_clean_and_drop_stale_slugs():
    path = os.path.join(sources.DATA_DIR, "ashby_orgs.txt")
    with open(path, "r", encoding="utf-8") as f:
        raw_lines = f.read().splitlines()

    assert raw_lines[0].startswith("#")
    tokens = [
        line.split("#", 1)[0].strip()
        for line in raw_lines
        if line.split("#", 1)[0].strip()
    ]
    assert tokens == sources.load_ashby_orgs()
    assert all(" " not in token for token in tokens)
    assert not {"stripe", "google-deepmind", "braze"} & set(tokens)


def _workable_job(**overrides):
    job = {
        "title": "UX Writer",
        "shortcode": "ABC123",
        "telecommuting": True,
        "department": "Design",
        "url": "https://apply.workable.com/j/ABC123",
        "application_url": "https://apply.workable.com/j/ABC123/apply",
        "published_on": "2026-08-27",
        "city": "New York",
        "state": "New York",
        "description": "<p>We are hiring.</p>",
    }
    job.update(overrides)
    return job


def test_workable_normalize_fields():
    job = normalize_workable(_workable_job(), "Acme")
    assert job["platform"] == "Workable"
    assert job["company"] == "Acme"
    assert job["department"] == "Design"
    assert job["url"] == "https://apply.workable.com/j/ABC123"
    assert job["remote"] is True
    assert "We are hiring." in job["description"]


def test_workable_normalize_skips_missing_url():
    assert normalize_workable(_workable_job(url="", shortcode=""), "Acme") is None


def test_builtin_parse_ashby_outbound_link():
    html = '<div><a href="https://jobs.ashbyhq.com/foo/123">Technical Writer</a></div>'
    jobs = parse_jobs(html)
    assert len(jobs) == 1
    assert jobs[0]["platform"] == "Ashby"
    assert jobs[0]["title"] == "Technical Writer"
    assert jobs[0]["url"] == "https://jobs.ashbyhq.com/foo/123"


def test_builtin_parse_relative_job_link():
    html = '<div><a href="/job/technical-writer">Technical Writer</a></div>'
    jobs = parse_jobs(html, "https://www.builtinnyc.com")
    assert jobs[0]["url"] == "https://www.builtinnyc.com/job/technical-writer"
    assert jobs[0]["platform"] == "Built In NYC"


_BUILTIN_CARD_HTML = """
<div class="job-bounded-responsive bg-white p-md">
  <div class="row">
    <div class="col-12 col-lg-7 left-side-tile">
      <a href="/company/sofi"><img alt="SoFi Logo"></a>
      <a data-id="company-title" href="/company/sofi"><span>SoFi</span></a>
      <h2><a data-id="job-card-title" href="/job/paralegal-service-process/11689049">Paralegal</a></h2>
    </div>
    <div class="col-12 col-lg-5 bounded-attribute-section">
      <div class="d-flex align-items-start gap-sm">
        <div><i class="fa-regular fa-house-building"></i></div>
        <span class="font-barlow text-gray-04">Remote or Hybrid</span>
      </div>
      <div class="d-flex align-items-start gap-sm">
        <div><i class="fa-regular fa-location-dot"></i></div>
        <div><span class="font-barlow text-gray-04">New York, NY</span></div>
      </div>
      <div class="d-flex align-items-start gap-sm">
        <div><i class="fa-regular fa-sack-dollar"></i></div>
        <span class="font-barlow text-gray-04">99K-186K Annually</span>
      </div>
    </div>
  </div>
</div>
"""

_BUILTIN_DETAIL_HTML = """
<script type="application/ld+json">
{"@context":"https://schema.org","@graph":[
  {"@type":"BreadcrumbList","itemListElement":[]},
  {"@type":"JobPosting","title":"Paralegal","description":"<p>Write filings.</p><ul><li>Westlaw</li></ul>",
   "datePosted":"2026-10-19","employmentType":"FULL_TIME","jobLocationType":"TELECOMMUTE",
   "hiringOrganization":{"@type":"Organization","name":"SoFi"},
   "jobLocation":{"@type":"Place","address":{"addressLocality":"New York","addressRegion":"NY"}},
   "baseSalary":{"@type":"MonetaryAmount","currency":"USD",
     "value":{"@type":"QuantitativeValue","minValue":99000,"maxValue":186000,"unitText":"YEAR"}}}
]}
</script>
"""


def test_builtin_parse_reads_company_location_and_salary():
    job = parse_jobs(_BUILTIN_CARD_HTML)[0]
    assert job["company"] == "SoFi"
    assert job["location"] == "New York, NY"
    assert job["workplace_type"] == "Remote or Hybrid"
    assert job["remote"] is True
    assert job["min_amount"] == 99000
    assert job["max_amount"] == 186000
    assert job["salary_period"] == "year"


def test_builtin_detail_reads_job_posting_json_ld():
    posting = parse_detail(_BUILTIN_DETAIL_HTML)
    assert posting["title"] == "Paralegal"


def test_builtin_apply_detail_fills_a_listing_job():
    job = parse_jobs(_BUILTIN_CARD_HTML)[0]
    enriched = apply_detail(job, _BUILTIN_DETAIL_HTML)
    assert "Write filings." in enriched["description"]
    assert "Westlaw" in enriched["description"]
    assert "<p>" not in enriched["description"]
    assert enriched["company"] == "SoFi"
    assert enriched["location"] == "New York, NY"
    assert enriched["min_amount"] == 99000
    assert enriched["max_amount"] == 186000
    assert enriched["job_type"] == "FULL_TIME"
    assert enriched["date_posted"] == "2026-10-19"


def test_builtin_apply_detail_keeps_listing_values():
    job = parse_jobs(_BUILTIN_CARD_HTML)[0]
    job["company"] = "Listing Co"
    job["location"] = "Jersey City, NJ"
    job["min_amount"] = 50000
    enriched = apply_detail(job, _BUILTIN_DETAIL_HTML)
    assert enriched["company"] == "Listing Co"
    assert enriched["location"] == "Jersey City, NJ"
    assert enriched["min_amount"] == 50000
    assert "Write filings." in enriched["description"]


def test_builtin_relative_links_resolve_to_the_site_root():
    html = '<div><a href="/job/technical-writer/123">Technical Writer</a></div>'
    jobs = parse_jobs(html, "https://www.builtinnyc.com/jobs/legal/search/paralegal")
    assert jobs[0]["url"] == "https://www.builtinnyc.com/job/technical-writer/123"


def test_builtin_apply_detail_handles_a_location_list():
    html = (
        '<script type="application/ld+json">{"@type":"JobPosting","jobLocation":'
        '[{"@type":"Place","address":{"addressLocality":"Newark","addressRegion":"NJ"}}]}</script>'
    )
    assert apply_detail({}, html)["location"] == "Newark, NJ"


def test_builtin_fetch_stops_detail_requests_after_a_block(monkeypatch):
    import engine.sources.builtinnyc as builtin

    listing = "".join(
        f'<a href="https://www.builtinnyc.com/job/paralegal-{n}/10{n}">Paralegal {n}</a>'
        for n in range(1, 4)
    )
    detail_calls = []

    class _Response:
        def __init__(self, status, text):
            self.status_code = status
            self.text = text
            self.headers = {}

        def raise_for_status(self):
            return None

    def fake_get(url, headers=None, timeout=None):
        if url.endswith("/jobs/legal"):
            return _Response(200, listing)
        detail_calls.append(url)
        return _Response(429, "Just a moment...")

    monkeypatch.setattr(builtin, "_DETAIL_DELAY", 0)
    monkeypatch.setattr(builtin.requests, "get", fake_get)

    jobs = builtin.fetch_builtin("jobs/legal", detail_pages=True)

    assert len(jobs) == 3
    assert len(detail_calls) <= 2
    assert jobs[0]["company"] == ""


def test_discover_sources_merges_and_dedupes(monkeypatch):
    monkeypatch.setattr(discovery, "_REQUEST_DELAY", 0)
    monkeypatch.setattr(discovery, "load_ashby_orgs", lambda: ["modal"])
    monkeypatch.setattr(discovery, "load_workable_slugs", lambda: [])
    monkeypatch.setattr(discovery, "load_smartrecruiters_slugs", lambda: [])
    monkeypatch.setattr(discovery, "load_recruitee_tenants", lambda **_kwargs: [])
    monkeypatch.setattr(discovery, "load_personio_tenants", lambda **_kwargs: [])
    monkeypatch.setattr(discovery, "load_rippling_slugs", lambda **_kwargs: [])
    monkeypatch.setattr(discovery, "load_greenhouse_boards", lambda **_kwargs: [])
    monkeypatch.setattr(discovery, "load_lever_companies", lambda: [])
    monkeypatch.setattr(discovery, "load_builtin_categories", lambda: [])
    monkeypatch.setattr(
        discovery, "fetch_ashby_org", lambda org: [normalize_ashby(_ashby_job(), org)]
    )

    jobs, counts = discovery.discover_sources(
        {
            "seed_lists": {"enabled": True},
            "ashby": {"orgs": []},
            "builtinnyc": {"enabled": False},
        },
        titles=["technical"],
        location="",
    )
    assert len(jobs) == 1
    assert counts.get("Ashby") == 1


def test_discover_sources_isolates_failures(monkeypatch):
    monkeypatch.setattr(discovery, "_REQUEST_DELAY", 0)
    monkeypatch.setattr(discovery, "load_ashby_orgs", lambda: ["good", "bad"])
    monkeypatch.setattr(discovery, "load_workable_slugs", lambda: [])
    monkeypatch.setattr(discovery, "load_smartrecruiters_slugs", lambda: [])
    monkeypatch.setattr(discovery, "load_recruitee_tenants", lambda **_kwargs: [])
    monkeypatch.setattr(discovery, "load_personio_tenants", lambda **_kwargs: [])
    monkeypatch.setattr(discovery, "load_rippling_slugs", lambda **_kwargs: [])
    monkeypatch.setattr(discovery, "load_greenhouse_boards", lambda **_kwargs: [])
    monkeypatch.setattr(discovery, "load_lever_companies", lambda: [])
    monkeypatch.setattr(discovery, "load_builtin_categories", lambda: [])

    def flaky(org):
        if org == "bad":
            raise RuntimeError("boom")
        return [normalize_ashby(_ashby_job(), org)]

    monkeypatch.setattr(discovery, "fetch_ashby_org", flaky)
    jobs, counts = discovery.discover_sources(
        {
            "seed_lists": {"enabled": True},
            "builtinnyc": {"enabled": False},
        },
        titles=["technical"],
        location="",
    )
    assert len(jobs) == 1


def _greenhouse_job(**overrides):
    job = {
        "id": 123,
        "title": "Technical Writer",
        "absolute_url": "https://boards.greenhouse.io/gitlab/jobs/123",
        "company_name": "GitLab",
        "location": {"name": "Remote, France"},
        "first_published": "2026-10-02T11:31:50-04:00",
        "updated_at": "2026-10-03T00:00:00-04:00",
        "departments": [{"name": "Documentation"}],
        "content": "",
        "metadata": [],
    }
    job.update(overrides)
    return job


def test_greenhouse_normalize_fields():
    job = normalize_greenhouse(_greenhouse_job(), "gitlab")
    assert job["platform"] == "Greenhouse"
    assert job["title"] == "Technical Writer"
    assert job["company"] == "GitLab"
    assert job["department"] == "Documentation"
    assert job["url"] == "https://boards.greenhouse.io/gitlab/jobs/123"
    assert job["location"] == "Remote, France"
    assert job["remote"] is True
    assert job["workplace_type"] == "Remote"
    assert job["date_posted"] == "2026-10-02T11:31:50-04:00"


def test_greenhouse_company_falls_back_to_board():
    job = normalize_greenhouse(_greenhouse_job(company_name=""), "acme-corp")
    assert job["company"] == "Acme Corp"


def test_greenhouse_unescapes_and_strips_content():
    escaped = "&lt;p&gt;Write &amp; edit &lt;strong&gt;docs&lt;/strong&gt;.&lt;/p&gt;"
    job = normalize_greenhouse(_greenhouse_job(content=escaped), "gitlab")
    assert "Write & edit" in job["description"]
    assert "docs" in job["description"]
    assert "<p>" not in job["description"]
    assert "&lt;" not in job["description"]
    assert "&amp;" not in job["description"]


def test_greenhouse_parses_metadata_pay_range():
    job = normalize_greenhouse(
        _greenhouse_job(metadata=[{"name": "Salary Range", "value": "$100,000 - $120,000"}]),
        "gitlab",
    )
    assert job["min_amount"] == 100000.0
    assert job["max_amount"] == 120000.0
    assert job["currency"] == "USD"


def test_greenhouse_normalize_skips_missing_url():
    assert normalize_greenhouse(_greenhouse_job(absolute_url=""), "gitlab") is None


def _lever_job(**overrides):
    job = {
        "id": "abc123",
        "text": "UX Writer",
        "hostedUrl": "https://jobs.lever.co/leverdemo/abc123",
        "applyUrl": "https://jobs.lever.co/leverdemo/abc123/apply",
        "categories": {
            "location": "Atlanta, Georgia",
            "commitment": "Regular Full Time (Salary)",
            "department": "Customer Success",
            "team": "Customer Success Team",
        },
        "workplaceType": "hybrid",
        "createdAt": 1788199939703,
        "description": "<p>We are hiring.</p>",
        "descriptionPlain": "We are hiring.",
        "salaryRange": {"min": 85000, "max": 175000, "currency": "USD", "interval": "per-year-salary"},
    }
    job.update(overrides)
    return job


def test_lever_normalize_fields():
    job = normalize_lever(_lever_job(), "leverdemo")
    assert job["platform"] == "Lever"
    assert job["title"] == "UX Writer"
    assert job["company"] == "Lever"
    assert job["department"] == "Customer Success"
    assert job["location"] == "Atlanta, Georgia"
    assert job["job_type"] == "Regular Full Time (Salary)"
    assert job["workplace_type"] == "hybrid"
    assert job["remote"] is False
    assert job["date_posted"].startswith("2026-")
    assert job["date_posted"].endswith("Z")


def test_lever_normalize_remote_prefers_plain_description():
    job = normalize_lever(
        _lever_job(
            workplaceType="remote",
            categories={"location": "Austin", "commitment": "Full Time", "team": "Design"},
            descriptionPlain="Plain body.",
            description="<p>HTML body.</p>",
        ),
        "leverdemo",
    )
    assert job["remote"] is True
    assert job["workplace_type"] == "remote"
    assert job["location"] == "Austin (Remote)"
    assert job["department"] == "Design"
    assert job["description"] == "Plain body."


def test_lever_normalize_falls_back_to_html_description():
    job = normalize_lever(_lever_job(descriptionPlain="", description="<p>HTML body.</p>"), "leverdemo")
    assert "HTML body." in job["description"]


def test_lever_parses_salary_range():
    job = normalize_lever(_lever_job(), "leverdemo")
    assert job["min_amount"] == 85000.0
    assert job["max_amount"] == 175000.0
    assert job["currency"] == "USD"


def test_lever_company_falls_back_to_slug():
    job = normalize_lever(_lever_job(), "acme-corp")
    assert job["company"] == "Acme Corp"


def test_lever_normalize_skips_missing_url():
    assert normalize_lever(_lever_job(hostedUrl="", applyUrl=""), "leverdemo") is None


def _patch_seed_loaders(monkeypatch, **overrides):
    values = {
        "load_ashby_orgs": [],
        "load_workable_slugs": [],
        "load_smartrecruiters_slugs": [],
        "load_recruitee_tenants": [],
        "load_personio_tenants": [],
        "load_rippling_slugs": [],
        "load_greenhouse_boards": [],
        "load_lever_companies": [],
        "load_builtin_categories": [],
    }
    values.update(overrides)
    for name, value in values.items():
        monkeypatch.setattr(discovery, name, lambda *_args, _v=value, **_kwargs: _v)


def test_discover_sources_includes_greenhouse_and_lever(monkeypatch):
    monkeypatch.setattr(discovery, "_REQUEST_DELAY", 0)
    _patch_seed_loaders(
        monkeypatch,
        load_greenhouse_boards=["gitlab"],
        load_lever_companies=["leverdemo"],
    )
    seen = {}

    def fake_greenhouse(board, titles=None):
        seen["greenhouse"] = (board, titles)
        return [normalize_greenhouse(_greenhouse_job(), board)]

    def fake_lever(company, titles=None):
        seen["lever"] = (company, titles)
        return [normalize_lever(_lever_job(), company)]

    monkeypatch.setattr(discovery, "fetch_greenhouse_board", fake_greenhouse)
    monkeypatch.setattr(discovery, "fetch_lever_company", fake_lever)

    _, counts = discovery.discover_sources(
        {"seed_lists": {"enabled": True}}, titles=["writer"], platforms={}
    )
    assert seen["greenhouse"] == ("gitlab", ["writer"])
    assert seen["lever"] == ("leverdemo", ["writer"])
    assert counts.get("Greenhouse") == 1
    assert counts.get("Lever") == 1


def test_discover_sources_empty_list_falls_back_to_seed(monkeypatch):
    monkeypatch.setattr(discovery, "_REQUEST_DELAY", 0)
    _patch_seed_loaders(monkeypatch, load_greenhouse_boards=["seedboard"])
    seen = []

    def fake_greenhouse(board, titles=None):
        seen.append(board)
        return [normalize_greenhouse(_greenhouse_job(), board)]

    monkeypatch.setattr(discovery, "fetch_greenhouse_board", fake_greenhouse)
    discovery.discover_sources(
        {"seed_lists": {"enabled": True}, "greenhouse": {"boards": []}},
        titles=["technical"],
    )
    assert seen == ["seedboard"]


def test_discover_sources_does_not_read_seed_files_by_default(monkeypatch):
    monkeypatch.setattr(
        discovery,
        "load_greenhouse_boards",
        lambda **_kwargs: pytest.fail("seed files must remain optional"),
    )
    monkeypatch.setattr(
        discovery,
        "fetch_greenhouse_board",
        lambda *_args, **_kwargs: pytest.fail("no board should be requested"),
    )

    discovery.discover_sources({}, titles=["technical"])


def test_discover_sources_explicit_list_replaces_seed(monkeypatch):
    monkeypatch.setattr(discovery, "_REQUEST_DELAY", 0)
    _patch_seed_loaders(monkeypatch, load_greenhouse_boards=["seedboard"])
    seen = []
    monkeypatch.setattr(
        discovery, "fetch_greenhouse_board", lambda board, titles=None: seen.append(board) or []
    )
    discovery.discover_sources({"greenhouse": {"boards": ["explicit"]}}, titles=["technical"])
    assert seen == ["explicit"]


def test_discover_sources_platform_flag_disables_source(monkeypatch):
    monkeypatch.setattr(discovery, "_REQUEST_DELAY", 0)
    _patch_seed_loaders(monkeypatch, load_greenhouse_boards=["gitlab"])
    calls = []
    monkeypatch.setattr(
        discovery, "fetch_greenhouse_board", lambda board, titles=None: calls.append(board) or []
    )
    _, counts = discovery.discover_sources(
        {}, titles=["technical"], platforms={"greenhouse": False}
    )
    assert calls == []
    assert "Greenhouse" not in counts


def test_discover_sources_enabled_false_disables_source(monkeypatch):
    monkeypatch.setattr(discovery, "_REQUEST_DELAY", 0)
    _patch_seed_loaders(monkeypatch, load_greenhouse_boards=["gitlab"])
    calls = []
    monkeypatch.setattr(
        discovery, "fetch_greenhouse_board", lambda board, titles=None: calls.append(board) or []
    )
    discovery.discover_sources({"greenhouse": {"enabled": False}}, titles=["technical"])
    assert calls == []


def test_load_greenhouse_boards_broad_reads_the_broad_list(monkeypatch, tmp_path):
    monkeypatch.setattr(sources, "DATA_DIR", str(tmp_path))
    (tmp_path / "greenhouse_boards.txt").write_text("seed\n", encoding="utf-8")
    (tmp_path / "greenhouse_slugs_broad.txt").write_text("broadco\n", encoding="utf-8")

    assert sources.load_greenhouse_boards(broad=True) == ["broadco"]
    assert sources.load_greenhouse_boards() == ["seed"]


def test_seed_loader_ignores_trailing_comments(monkeypatch, tmp_path):
    monkeypatch.setattr(sources, "DATA_DIR", str(tmp_path))
    (tmp_path / "lever_companies.txt").write_text(
        "# header\nspotify   # 103 postings\n\npalantir\n", encoding="utf-8"
    )

    assert sources.load_lever_companies() == ["spotify", "palantir"]


def test_a_dead_lever_slug_never_reaches_a_sweep():
    """Every bundled Lever slug answered 404, so the list is empty by evidence."""
    assert sources.load_lever_companies() == []
    recorded = os.path.join(sources.DATA_DIR, "lever_dead.txt")
    assert os.path.exists(recorded)
    with open(recorded, encoding="utf-8") as handle:
        dead = handle.read()
    for slug in ("spotify", "palantir", "outreach", "curai"):
        assert slug in dead


def test_load_greenhouse_boards_broad_falls_back_when_broad_list_is_empty(monkeypatch, tmp_path):
    monkeypatch.setattr(sources, "DATA_DIR", str(tmp_path))
    (tmp_path / "greenhouse_boards.txt").write_text("seed\n", encoding="utf-8")

    assert sources.load_greenhouse_boards(broad=True) == ["seed"]


def test_discover_sources_broad_mode_appends_and_dedupes_boards(monkeypatch):
    monkeypatch.setattr(discovery, "_REQUEST_DELAY", 0)
    _patch_seed_loaders(monkeypatch)
    monkeypatch.setattr(
        discovery, "load_greenhouse_boards", lambda broad=False: ["gitlab", "broadco"]
    )
    seen = []
    monkeypatch.setattr(
        discovery, "fetch_greenhouse_board", lambda board, titles=None: seen.append(board) or []
    )

    discovery.discover_sources(
        {"greenhouse": {"boards": ["gitlab"], "discovery": "broad"}}, titles=["technical"]
    )

    assert set(seen) == {"gitlab", "broadco"}
    assert len(seen) == 2


def test_discover_sources_reports_concurrent_greenhouse_failures(monkeypatch, caplog):
    monkeypatch.setattr(discovery, "_REQUEST_DELAY", 0)
    _patch_seed_loaders(monkeypatch)

    def flaky(board, titles=None):
        if board == "stale":
            raise requests.HTTPError("404 Not Found")
        return [normalize_greenhouse(_greenhouse_job(), board)]

    monkeypatch.setattr(discovery, "fetch_greenhouse_board", flaky)

    with caplog.at_level("WARNING", logger="sweepy.engine.discovery"):
        _, counts = discovery.discover_sources(
            {"greenhouse": {"boards": ["gitlab", "stale"], "concurrency": 4}},
            titles=["technical"],
        )

    assert counts.get("Greenhouse") == 1
    assert any("1 of 2 boards failed" in record.getMessage() for record in caplog.records)


def test_builtin_source_ignores_platforms_key(monkeypatch):
    monkeypatch.setattr(discovery, "_REQUEST_DELAY", 0)
    calls = []
    monkeypatch.setattr(
        discovery,
        "fetch_builtin",
        lambda category, **kwargs: calls.append(category) or [],
    )
    discovery.discover_sources(
        {
            "builtinnyc": {"enabled": True, "categories": ["jobs/legal"]},
        },
        titles=["writer"],
        platforms={"builtinnyc": False},
    )
    assert calls == ["jobs/legal"]


def test_builtin_does_not_load_categories_from_text_without_seed_opt_in(monkeypatch):
    monkeypatch.setattr(
        discovery,
        "load_builtin_categories",
        lambda: pytest.fail("seed files must remain optional"),
    )
    monkeypatch.setattr(
        discovery,
        "fetch_builtin",
        lambda *_args, **_kwargs: pytest.fail("no category should be requested"),
    )

    discovery.discover_sources(
        {"builtinnyc": {"enabled": True}},
        titles=["writer"],
        country="US",
    )


def _pay_frame(description: str, **overrides) -> pd.DataFrame:
    row = {
        "title": "Technical Writer",
        "company": "Acme",
        "location": "New York, NY",
        "url": "https://example.com/jobs/1",
        "description": description,
        "salary_min": 0,
        "salary_max": 0,
    }
    row.update(overrides)
    return pd.DataFrame([row])


def test_frame_to_jobs_reads_pay_from_description():
    jobs = discovery._frame_to_jobs(
        _pay_frame("Base salary: $90,000 - $110,000 per year."), location="New York, NY"
    )
    assert jobs[0]["min_amount"] == 90000.0
    assert jobs[0]["max_amount"] == 110000.0
    assert jobs[0]["currency"] == "USD"
    assert jobs[0]["salary_period"] == "year"


def test_frame_to_jobs_keeps_structured_pay_over_description():
    frame = _pay_frame("Pay: $20 - $25 per hour.", salary_min=100000, salary_max=120000)
    jobs = discovery._frame_to_jobs(frame, location="New York, NY")
    assert jobs[0]["min_amount"] == 100000.0
    assert jobs[0]["max_amount"] == 120000.0
    assert jobs[0]["salary_period"] == "year"


def test_frame_to_jobs_can_skip_description_pay():
    jobs = discovery._frame_to_jobs(
        _pay_frame("Base salary: $90,000 - $110,000 per year."),
        location="New York, NY",
        salary_from_description=False,
    )
    assert jobs[0]["min_amount"] == 0
    assert jobs[0]["max_amount"] == 0


def test_frame_to_jobs_maps_aggregator_interval():
    frame = _pay_frame("", salary_min=45, salary_max=55, interval="hourly")
    jobs = discovery._frame_to_jobs(frame, location="Remote", min_salary=65000)
    assert jobs[0]["salary_period"] == "hour"
    assert [job["title"] for job in jobs] == ["Technical Writer"]


def test_frame_to_jobs_filters_hourly_pay_by_annual_floor():
    kept = discovery._frame_to_jobs(
        _pay_frame("Hourly rate: $45 - $55 per hour."), location="Remote", min_salary=65000
    )
    dropped = discovery._frame_to_jobs(
        _pay_frame("Hourly rate: $20 - $25 per hour."), location="Remote", min_salary=65000
    )
    assert [job["title"] for job in kept] == ["Technical Writer"]
    assert dropped == []


def test_frame_to_jobs_can_require_a_title_match():
    titles = ["Technical Writer", "Content Designer"]
    writer = _pay_frame("", title="Senior Technical Writer")
    engineer = _pay_frame("", title="Senior Software Engineer", url="https://example.com/eng")
    frame = pd.concat([writer, engineer], ignore_index=True)

    kept = discovery._frame_to_jobs(frame, location="Remote", titles=titles, filter_titles=True)
    unfiltered = discovery._frame_to_jobs(frame, location="Remote", titles=titles)

    assert [job["title"] for job in kept] == ["Senior Technical Writer"]
    assert len(unfiltered) == 2



# ---------------------------------------------------------------------------
# Tenant seeds carry a country
# ---------------------------------------------------------------------------


def test_a_tenant_seed_carries_its_country():
    """A Lagos sweep used to spend three requests on German Personio boards."""
    assert sources.load_personio_tenants(country="DE") == [
        "westwing",
        "1komma5grad",
        "thermondo",
        "clark",
        "personio",
        "wandelbots",
    ]
    assert sources.load_personio_tenants(country="GB") == []
    assert sources.load_recruitee_tenants(country="NL") == [
        "bunq",
        "channable",
        "vandebron",
    ]
    assert sources.load_recruitee_tenants(country="US") == []
    assert sources.load_rippling_slugs(country="US") == ["rippling"]
    assert sources.load_rippling_slugs(country="GB") == []


def test_no_country_keeps_every_seed():
    """A profile with no determined country must not lose boards it can use."""
    assert len(sources.load_personio_tenants()) == 6
    assert sources.load_rippling_slugs() == ["rippling"]


def test_the_harvested_pool_answers_for_its_own_country_only(tmp_path, monkeypatch):
    """A Singapore sweep read three German Personio boards through this pool.

    The curated seeds were tagged and the harvested file was not, so the country
    filter undid itself one line after the load. Measured live on 2026-12-01:
    Singapore reported 63 Personio postings, all of them in Germany.
    """
    (tmp_path / "personio_harvested.txt").write_text(
        "westwing  # harvested, DE\n"
        "acme      # harvested, GB\n"
        "mystery\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(sources, "HARVESTED_DIR", str(tmp_path))

    assert sources.merge_harvested([], "personio", country="SG") == []
    assert sources.merge_harvested([], "personio", country="DE") == ["westwing"]
    # No country named keeps every board, including the one with no tag.
    assert sources.merge_harvested([], "personio") == ["westwing", "acme", "mystery"]


def test_a_seed_line_without_a_tag_claims_no_country(tmp_path):
    (tmp_path / "tenants.txt").write_text(
        "# a comment\n"
        "tagged     # 12 positions, full text, DE\n"
        "untagged   # 4 positions\n",
        encoding="utf-8",
    )
    entries = sources._load_seed_entries("tenants.txt", base_dir=str(tmp_path))

    assert [entry["country"] for entry in entries] == ["DE", ""]
    assert sources._values_for_country(entries, "DE") == ["tagged"]
    assert sources._values_for_country(entries, "GB") == []
    assert sources._values_for_country(entries, "") == ["tagged", "untagged"]


def test_global_seed_loaders_keep_untagged_and_all_and_filter_other_countries(
    monkeypatch, tmp_path
):
    (tmp_path / "greenhouse_boards.txt").write_text(
        "gitlab\n"
        "cultureamp     # AU only, AU\n"
        "wise           # global, ALL\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(sources, "DATA_DIR", str(tmp_path))

    assert sources.load_greenhouse_boards(country="AU") == ["gitlab", "cultureamp", "wise"]
    assert sources.load_greenhouse_boards(country="DE") == ["gitlab", "wise"]
    assert sources.load_greenhouse_boards() == ["gitlab", "cultureamp", "wise"]

