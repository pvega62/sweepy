"""Tests for ATS tenant harvesting and company-to-board resolution."""

import json

from engine import harvest
from engine.sources import load_ashby_orgs, merge_harvested
from tools import resolve_boards


def test_extract_tenant_covers_all_eight_platforms():
    assert harvest.extract_tenant("https://boards.greenhouse.io/flexport/jobs/123") == ("greenhouse", "flexport")
    assert harvest.extract_tenant("https://job-boards.greenhouse.io/project44/jobs/1") == ("greenhouse", "project44")
    assert harvest.extract_tenant("https://jobs.ashbyhq.com/clickhouse/abc") == ("ashby", "clickhouse")
    assert harvest.extract_tenant("https://jobs.lever.co/spotify/xyz") == ("lever", "spotify")
    assert harvest.extract_tenant("https://apply.workable.com/harper-james/j/123/") == ("workable", "harper-james")
    # Workable /j/<shortcode> shortlinks carry no account slug and must not harvest "j".
    assert harvest.extract_tenant("https://apply.workable.com/j/ABC123") is None
    assert harvest.extract_tenant("https://jobs.smartrecruiters.com/SGS/744000163305142") == ("smartrecruiters", "SGS")
    assert harvest.extract_tenant("https://ats.rippling.com/en-US/rippling/jobs/123") == ("rippling", "rippling")
    assert harvest.extract_tenant("https://bunq.recruitee.com/o/engineer") == ("recruitee", "bunq")
    assert harvest.extract_tenant("https://thermondo.jobs.personio.de/job/2881433") == ("personio", "thermondo")


def test_harvest_from_jobs_reads_page_anchors(tmp_path):
    # A Dice page named the employer's own board; the harvest must learn it.
    jobs = [{"url": "https://www.dice.com/job-detail/1", "title": "Documentation Engineer"}]
    anchors = {
        "https://www.dice.com/job-detail/1": [
            "https://jobs.ashbyhq.com/astronomer/9f8188b1-b8f6-4110-86d4-998f9bebdc08"
        ]
    }

    added = harvest.harvest_from_jobs(jobs, data_dir=tmp_path, anchor_map=anchors)

    assert added == {"ashby": 1}
    assert "astronomer" in (tmp_path / "ashby_harvested.txt").read_text(encoding="utf-8")


def test_harvest_from_jobs_reads_job_url_direct(tmp_path):
    jobs = [{"url": "https://www.dice.com/job-detail/2",
             "job_url_direct": "https://jobs.lever.co/cologix/dbc08869-39ad"}]

    added = harvest.harvest_from_jobs(jobs, data_dir=tmp_path)

    assert added == {"lever": 1}
    assert "cologix" in (tmp_path / "lever_harvested.txt").read_text(encoding="utf-8")


def test_harvest_from_jobs_ignores_an_anchor_for_another_posting(tmp_path):
    jobs = [{"url": "https://www.dice.com/job-detail/3"}]
    anchors = {"https://www.dice.com/job-detail/OTHER": ["https://jobs.ashbyhq.com/x/1"]}

    assert harvest.harvest_from_jobs(jobs, data_dir=tmp_path, anchor_map=anchors) == {}


def test_harvest_from_jobs_dedupes_against_curated_and_existing(tmp_path):
    (tmp_path / "ashby_orgs.txt").write_text("modal\n", encoding="utf-8")
    (tmp_path / "ashby_harvested.txt").write_text("# comment\ncamunda\n", encoding="utf-8")

    jobs = [
        {"url": "https://jobs.ashbyhq.com/modal/1"},       # already curated
        {"url": "https://jobs.ashbyhq.com/CAMUNDA/2"},     # already harvested (case-insensitive)
        {"apply_url": "https://jobs.ashbyhq.com/clickhouse/3"},
        {"job_url": "https://boards.greenhouse.io/flexport/jobs/4"},
    ]
    added = harvest.harvest_from_jobs(jobs, data_dir=tmp_path)
    assert added == {"ashby": 1, "greenhouse": 1}
    assert "clickhouse" in (tmp_path / "ashby_harvested.txt").read_text(encoding="utf-8")
    assert "flexport" in (tmp_path / "greenhouse_harvested.txt").read_text(encoding="utf-8")


def test_merge_harvested_dedupes_against_curated(tmp_path, monkeypatch):
    import engine.sources as sources

    (tmp_path / "ashby_orgs.txt").write_text("modal\n", encoding="utf-8")
    (tmp_path / "ashby_harvested.txt").write_text("MODAL\nclickhouse\n", encoding="utf-8")
    monkeypatch.setattr(sources, "DATA_DIR", str(tmp_path))
    monkeypatch.setattr(sources, "HARVESTED_DIR", str(tmp_path))
    assert load_ashby_orgs() == ["modal"]
    assert merge_harvested(load_ashby_orgs(), "ashby") == ["modal", "clickhouse"]


def test_slug_candidates_strips_suffixes_and_descriptors():
    candidates = resolve_boards.slug_candidates("Clearwater Analytics, Inc.")
    assert "clearwateranalytics" in candidates
    assert "clearwater" in candidates
    assert candidates.index("clearwateranalytics") < candidates.index("clearwater")


def test_negative_cache_suppresses_repeat_probes(tmp_path, monkeypatch):
    cache = resolve_boards.NegativeCache(cache_dir=tmp_path, ttl=3600)
    calls = []

    def fake_get(url, timeout=10.0):
        calls.append(url)
        return 404, b""

    monkeypatch.setattr(resolve_boards, "_http_get", fake_get)
    first = resolve_boards.probe_board("greenhouse", "nope", cache=cache)
    second = resolve_boards.probe_board("greenhouse", "nope", cache=cache)
    assert first["status"] == "miss"
    assert second["status"] == "cached_miss"
    assert len(calls) == 1

    cache.save()
    reloaded = resolve_boards.NegativeCache(cache_dir=tmp_path, ttl=3600)
    assert reloaded.is_negative("greenhouse", "nope") is True


def test_probe_board_rejects_empty_200_and_dormant_personio(monkeypatch):
    # 200 with zero jobs -> "empty", never "confirmed"
    monkeypatch.setattr(
        resolve_boards,
        "_http_get",
        lambda url, timeout=10.0: (200, json.dumps({"jobs": []}).encode("utf-8")),
    )
    empty = resolve_boards.probe_board("greenhouse", "emptyco")
    assert empty["status"] == "empty"

    # Personio XML 200 with positions, but job/{id} returns 404 -> "miss" (dormant board)
    xml = b"<workzag-jobs><position><id>999</id></position></workzag-jobs>"

    def fake_personio(url, timeout=10.0):
        if "xml" in url:
            return 200, xml
        return 404, b""

    monkeypatch.setattr(resolve_boards, "_http_get", fake_personio)
    dormant = resolve_boards.probe_board("personio", "personio")
    assert dormant["status"] == "miss"
