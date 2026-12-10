"""Tests for growing the ATS board lists without a hand-written seed file."""

import json

import engine.board_discovery as bd


def test_slug_candidates_strips_a_hiring_thread_note_and_legal_suffix():
    # A "Who is hiring" comment writes the round in parentheses; a board never does.
    assert bd.slug_candidates("Shepherd (Series B)")[0] == "shepherd"
    assert bd.slug_candidates("Acme Labs, Inc.")[0] == "acmelabs"
    assert "acme" in bd.slug_candidates("Acme Labs, Inc.")


def test_personio_count_reads_xml():
    body = b"<positions><position>1</position><position>2</position></positions>"
    assert bd._count("personio", body) == 2


def test_personio_count_handles_an_empty_feed():
    assert bd._count("personio", b"<positions></positions>") == 0
    assert bd._count("personio", b"not xml") == -1


def test_rippling_count_reads_items():
    assert bd._count("rippling", b'{"items":[{"id":1},{"id":2},{"id":3}]}') == 3


def test_recruitee_count_reads_offers():
    assert bd._count("recruitee", b'{"offers":[{"id":1}]}') == 1


def test_every_active_platform_has_a_probe():
    for platform in bd.ACTIVE_PLATFORMS:
        assert platform in bd.PROBES


def test_tenant_extraction_per_platform():
    cases = [
        ("https://boards.greenhouse.io/gitlab/jobs/1", "greenhouse", "gitlab"),
        ("https://jobs.lever.co/cologix/dbc08869", "lever", "cologix"),
        ("https://jobs.ashbyhq.com/astronomer/abc", "ashby", "astronomer"),
        ("https://ats.rippling.com/en-US/rippling/jobs/1", "rippling", "rippling"),
        ("https://bunq.recruitee.com/o/engineer", "recruitee", "bunq"),
        ("https://westwing.jobs.personio.de/job/1", "personio", "westwing"),
    ]
    for url, platform, expected in cases:
        target = bd.CDX_TARGETS[platform]
        assert bd._tenant_from_url(url, target["mode"], target["host"]) == expected


def test_tenant_extraction_skips_reserved_paths():
    assert bd._tenant_from_url("https://boards.greenhouse.io/jobs", "path", "boards.greenhouse.io") == ""
    assert bd._tenant_from_url("https://jobs.lever.co/", "path", "jobs.lever.co") == ""


def test_cdx_walk_collects_tenants_and_saves_the_cursor(tmp_path):
    page = json.dumps(
        [
            ["https://boards.greenhouse.io/gitlab/jobs/1"],
            ["https://boards.greenhouse.io/stripe/jobs/2"],
            ["resume-key-abc"],
        ]
    ).encode()

    seen_urls = []

    def fake_fetch(url, timeout=0):
        seen_urls.append(url)
        return 200, page

    state_path = tmp_path / "cdx.json"
    tenants = bd.walk_cdx(
        "greenhouse", pages=1, fetch=fake_fetch, state_path=state_path, emit=lambda *_: None
    )

    assert tenants == ["gitlab", "stripe"]
    assert "showResumeKey=true" in seen_urls[0]
    state = json.loads(state_path.read_text(encoding="utf-8"))
    assert state["greenhouse"]["resume_key"] == "resume-key-abc"


def test_cdx_walk_resumes_from_the_saved_cursor(tmp_path):
    state_path = tmp_path / "cdx.json"
    state_path.write_text(json.dumps({"greenhouse": {"resume_key": "saved-key"}}), encoding="utf-8")
    seen_urls = []

    def fake_fetch(url, timeout=0):
        seen_urls.append(url)
        return 200, json.dumps([["https://boards.greenhouse.io/acme/jobs/1"]]).encode()

    bd.walk_cdx("greenhouse", pages=1, fetch=fake_fetch, state_path=state_path, emit=lambda *_: None)

    assert "resumeKey=saved-key" in seen_urls[0]


def test_cdx_walk_stops_cleanly_when_the_archive_refuses(tmp_path, monkeypatch):
    # 503 and 504 were both observed; the walk must not raise or invent tenants.
    monkeypatch.setattr(bd, "_http_get", lambda url, timeout=0: (504, b""))
    monkeypatch.setattr("time.sleep", lambda *_: None)

    tenants = bd.walk_cdx(
        "greenhouse", pages=2, fetch=bd._http_get, state_path=tmp_path / "c.json",
        emit=lambda *_: None,
    )

    assert tenants == []


def test_cdx_walk_reaches_the_end_without_a_resume_key(tmp_path):
    page = json.dumps([["https://boards.greenhouse.io/acme/jobs/1"]]).encode()
    tenants = bd.walk_cdx(
        "greenhouse", pages=3, fetch=lambda url, timeout=0: (200, page),
        state_path=tmp_path / "c.json", emit=lambda *_: None,
    )
    assert tenants == ["acme"]


def test_urlscan_reads_tenant_hosts():
    payload = json.dumps(
        {
            "results": [
                {"page": {"url": "https://bunq.recruitee.com/o/writer"}},
                {"page": {"url": "https://bunq.recruitee.com/o/other"}},
                {"page": {"url": "https://acme.recruitee.com/o/x"}},
            ]
        }
    ).encode()

    tenants = bd.urlscan_tenants("recruitee", fetch=lambda url, timeout=0: (200, payload))

    assert tenants == ["bunq", "acme"]


def test_urlscan_returns_nothing_when_blocked():
    assert bd.urlscan_tenants("greenhouse", fetch=lambda url, timeout=0: (429, b"")) == []


def test_write_discovered_keeps_existing_lines(tmp_path):
    path = tmp_path / "greenhouse_discovered.txt"
    bd.write_discovered({"greenhouse": ["gitlab"]}, data_dir=tmp_path)
    added = bd.write_discovered({"greenhouse": ["gitlab", "stripe"]}, data_dir=tmp_path)

    assert added == {"greenhouse": 1}
    text = path.read_text(encoding="utf-8")
    assert "gitlab" in text and "stripe" in text
    assert text.startswith("# Discovered greenhouse")


def test_run_discovery_probes_before_writing(tmp_path, monkeypatch):
    monkeypatch.setattr(bd, "fetch_hn_companies", lambda limit=0: ["Astronomer", "No Such Co"])
    monkeypatch.setattr(bd, "companies_from_ashby_customers", lambda limit=0: [])
    monkeypatch.setattr(bd, "companies_from_results", lambda results_dir="", limit=0: [])
    monkeypatch.setattr(bd, "urlscan_tenants", lambda platform, size=0: [])
    monkeypatch.setattr(bd, "urlscan_tenants", lambda platform, size=0: [])
    monkeypatch.setattr(
        bd, "probe_board", lambda platform, slug, timeout=0: 21 if slug == "astronomer" else None
    )

    summary = bd.run_discovery(data_dir=tmp_path, platforms=["ashby"])

    assert summary["boards"] == {"ashby": ["astronomer"]}
    assert summary["added"] == {"ashby": 1}
    # "No Such Co" strips to "nosuch"; the miss is remembered so the next run
    # probes no slug variant for it at all.
    dead_text = (tmp_path / "ashby_dead.txt").read_text(encoding="utf-8")
    assert "nosuch" in dead_text


def test_run_discovery_does_not_report_a_tenant_from_the_registry(tmp_path, monkeypatch):
    monkeypatch.setattr(bd, "fetch_hn_companies", lambda limit=0: ["Astronomer"])
    monkeypatch.setattr(bd, "companies_from_ashby_customers", lambda limit=0: [])
    monkeypatch.setattr(bd, "companies_from_results", lambda results_dir="", limit=0: [])
    monkeypatch.setattr(bd, "urlscan_tenants", lambda platform, size=0: [])
    monkeypatch.setattr(bd, "probe_board", lambda platform, slug, timeout=0: 21)

    from engine import board_health

    board_health.mark_dead("ashby", "astronomer", "404 not found", tmp_path)
    summary = bd.run_discovery(data_dir=tmp_path, platforms=["ashby"])

    assert summary["boards"] == {}


def test_run_discovery_deep_walks_the_archive(tmp_path, monkeypatch):
    monkeypatch.setattr(bd, "fetch_hn_companies", lambda limit=0: [])
    monkeypatch.setattr(bd, "companies_from_ashby_customers", lambda limit=0: [])
    monkeypatch.setattr(bd, "companies_from_results", lambda results_dir="", limit=0: [])
    monkeypatch.setattr(bd, "urlscan_tenants", lambda platform, size=0: [])
    monkeypatch.setattr(
        bd, "walk_cdx", lambda platform, **kwargs: ["gitlab"] if platform == "greenhouse" else []
    )
    monkeypatch.setattr(bd, "probe_board", lambda platform, slug, timeout=0: 5)

    summary = bd.run_discovery(data_dir=tmp_path, platforms=["greenhouse"], deep=True)

    assert summary["indexed"] == 1
    assert summary["boards"] == {"greenhouse": ["gitlab"]}


def test_probe_board_needs_a_live_posting(monkeypatch):
    monkeypatch.setattr(bd, "_http_get", lambda url, timeout=0: (404, b""))
    assert bd.probe_board("ashby", "gone") is None

    monkeypatch.setattr(bd, "_http_get", lambda url, timeout=0: (200, b'{"jobs": []}'))
    assert bd.probe_board("ashby", "empty") is None

    monkeypatch.setattr(
        bd, "_http_get", lambda url, timeout=0: (200, b'{"jobs": [{"title": "Writer"}]}')
    )
    assert bd.probe_board("ashby", "astronomer") == 1

    # An endpoint that answers 200 with a page instead of JSON proves nothing.
    monkeypatch.setattr(bd, "_http_get", lambda url, timeout=0: (200, b"<html>maintenance</html>"))
    assert bd.probe_board("ashby", "broken") is None


def test_discover_boards_groups_confirmed_slugs_by_platform(monkeypatch):
    def _probe(platform, slug, timeout=0):
        return {"ashby": 21, "greenhouse": 4}.get(platform) if slug == "astronomer" else None

    monkeypatch.setattr(bd, "probe_board", _probe)

    grouped = bd.discover_boards(["Astronomer"], platforms=["ashby", "greenhouse"])

    assert grouped == {"ashby": ["astronomer"], "greenhouse": ["astronomer"]}


def test_companies_from_results_reads_the_newest_file(tmp_path):
    old = tmp_path / "old.json"
    old.write_text(json.dumps([{"company": "Old Co"}]), encoding="utf-8")
    new = tmp_path / "new.json"
    new.write_text(
        json.dumps([{"company": "Astronomer"}, {"company": "Astronomer"}, {"company": ""}]),
        encoding="utf-8",
    )
    old.touch()

    names = bd.companies_from_results(str(tmp_path))

    assert "Astronomer" in names
    assert names.count("Astronomer") == 1
    assert "" not in names


def test_companies_from_ashby_customers_reads_the_embedded_name_list(monkeypatch):
    page = (
        '<html><script id="__NEXT_DATA__" type="application/json">'
        '{"props":{"logos":[{"companyName":"Astronomer"},{"company":"Cohere"},'
        '{"logoAlt":"Aurora Solar"},{"companyName":"Astronomer"},{"companyName":"x"}]}}'
        "</script></html>"
    ).encode("utf-8")
    monkeypatch.setattr(bd, "_http_get", lambda url, timeout=0: (200, page))

    names = bd.companies_from_ashby_customers()

    assert names == ["Astronomer", "Cohere", "Aurora Solar"]


def test_companies_from_ashby_customers_survives_a_markup_change(monkeypatch):
    monkeypatch.setattr(bd, "_http_get", lambda url, timeout=0: (200, b"<html>redesigned</html>"))
    assert bd.companies_from_ashby_customers() == []

    monkeypatch.setattr(bd, "_http_get", lambda url, timeout=0: (503, b""))
    assert bd.companies_from_ashby_customers() == []


def test_run_discovery_merges_every_name_source(tmp_path, monkeypatch):
    monkeypatch.setattr(bd, "fetch_hn_companies", lambda limit=0: ["From HN"])
    monkeypatch.setattr(bd, "companies_from_ashby_customers", lambda limit=0: ["Astronomer"])
    monkeypatch.setattr(bd, "companies_from_results", lambda results_dir="", limit=0: ["Astronomer"])
    monkeypatch.setattr(bd, "urlscan_tenants", lambda platform, size=0: [])
    seen = []

    def _probe(platform, slug, timeout=0):
        seen.append(slug)
        return 21 if slug == "astronomer" else None

    monkeypatch.setattr(bd, "probe_board", _probe)

    summary = bd.run_discovery(data_dir=tmp_path, platforms=["ashby"])

    # The customer page and the last sweep both name Astronomer; it is probed once.
    assert summary["companies"] == 2
    assert seen.count("astronomer") == 1
    assert summary["added"] == {"ashby": 1}


def test_run_discovery_writes_only_confirmed_boards(tmp_path, monkeypatch):
    monkeypatch.setattr(bd, "fetch_hn_companies", lambda limit=0: ["Astronomer", "No Such Co"])
    monkeypatch.setattr(bd, "companies_from_ashby_customers", lambda limit=0: [])
    monkeypatch.setattr(bd, "companies_from_results", lambda results_dir="", limit=0: [])
    monkeypatch.setattr(bd, "urlscan_tenants", lambda platform, size=0: [])
    monkeypatch.setattr(
        bd, "probe_board", lambda platform, slug, timeout=0: 21 if slug == "astronomer" else None
    )

    summary = bd.run_discovery(data_dir=tmp_path, platforms=["ashby"])

    assert summary["companies"] == 2
    written = (tmp_path / "ashby_harvested.txt").read_text(encoding="utf-8")
    assert "astronomer" in written
    assert "nosuchco" not in written
    assert summary["added"] == {"ashby": 1}


def test_run_discovery_survives_a_thread_that_does_not_answer(monkeypatch, tmp_path):
    monkeypatch.setattr(bd, "fetch_hn_companies", lambda limit=0: [])
    monkeypatch.setattr(bd, "companies_from_ashby_customers", lambda limit=0: [])
    monkeypatch.setattr(bd, "companies_from_results", lambda results_dir="", limit=0: [])
    monkeypatch.setattr(bd, "urlscan_tenants", lambda platform, size=0: [])

    summary = bd.run_discovery(data_dir=tmp_path)

    assert summary["companies"] == 0
    assert summary["added"] == {}
