import logging
import threading
import time
from unittest.mock import patch

import pytest
import requests

from engine import validator


@pytest.fixture(autouse=True)
def _clear_host_refusals():
    validator._HOST_429.clear()
    yield
    validator._HOST_429.clear()


class FakeResponse:
    def __init__(self, status_code=200, text="", headers=None):
        self.status_code = status_code
        self.text = text
        self.headers = headers or {}


def test_soft_404_ashby():
    head = FakeResponse(200, "", {})
    body = FakeResponse(200, "window.__appData.posting = null; render", {})
    with patch("requests.head", return_value=head), patch("requests.get", return_value=body):
        assert validator.is_valid_url("https://jobs.ashbyhq.com/x/123") is False


def test_dead_link_404():
    with patch("requests.head", return_value=FakeResponse(404, "", {})):
        assert validator.is_valid_url("https://example.com/job/1") is False


def test_valid_url():
    with patch("requests.head", return_value=FakeResponse(200, "", {"content-length": "4321"})):
        assert validator.is_valid_url("https://example.com/job/2") is True


def test_timeout_keeps_job_as_unverified():
    jobs = [{"url": "https://example.com/job/1", "title": "T"}]
    with patch("requests.head", side_effect=requests.Timeout("timeout")):
        valid, expired = validator.filter_valid_jobs(jobs)
    assert expired == 0
    assert valid[0]["unverified"] is True


def test_connection_error_prunes_job():
    jobs = [{"url": "https://example.com/job/1", "title": "T"}]
    with patch("requests.head", side_effect=requests.ConnectionError("boom")):
        valid, expired = validator.filter_valid_jobs(jobs)
    assert expired == 1
    assert valid == []


def test_relative_url_is_kept_instead_of_pruned():
    # A scraper's bare href is a defect in the row, not a dead posting. Measured
    # 2026-12-08: 13 live Dice postings carried /job-detail/<uuid> and every one
    # answered HTTP 200 once joined to dice.com.
    jobs = [{"url": "/job-detail/682ebbfd-0a82-4228-9624-dd8c90f553bf", "title": "T"}]
    with patch("requests.head") as head:
        valid, expired = validator.filter_valid_jobs(jobs)

    assert expired == 0
    assert len(valid) == 1
    assert valid[0].get("unverified") is True
    assert head.called is False


def test_classify_names_the_relative_url_reason():
    state, reason = validator._classify("/job-detail/abc")
    assert state == "unverified"
    assert reason == "not an absolute url"


def test_parallel_preserves_order_and_completes_quickly():
    jobs = [{"url": f"https://example.com/job/{i}", "title": str(i)} for i in range(200)]
    with patch("requests.head", return_value=FakeResponse(200, "", {"content-length": "10"})):
        valid, expired = validator.filter_valid_jobs(jobs)
    assert expired == 0
    assert [j["title"] for j in valid] == [str(i) for i in range(200)]


def test_rate_limited_head_is_kept_unverified(caplog):
    job = {"url": "https://www.linkedin.com/jobs/view/4012345", "title": "T"}
    with patch("requests.head", return_value=FakeResponse(429, "", {})):
        assert validator.check_url(job["url"]) == "unverified"
        assert validator.is_valid_url(job["url"]) is True
        with caplog.at_level(logging.DEBUG, logger="sweepy.engine.validator"):
            valid, expired = validator.filter_valid_jobs([job])
    assert expired == 0
    assert valid[0]["unverified"] is True
    # The per-URL line is DEBUG detail now, and one rollup carries the console.
    assert "HTTP 429" in caplog.text
    assert job["url"] in caplog.text
    assert "1 unverified" in caplog.text


def test_the_console_gets_a_rollup_not_a_line_per_link(caplog):
    jobs = [{"url": f"https://example.com/job/{i}", "title": str(i)} for i in range(3)]
    with patch("requests.head", return_value=FakeResponse(200, "", {"content-length": "10"})):
        with caplog.at_level(logging.INFO, logger="sweepy.engine.validator"):
            validator.filter_valid_jobs(jobs)

    info_lines = [
        record.getMessage()
        for record in caplog.records
        if record.levelno >= logging.INFO and record.name == "sweepy.engine.validator"
    ]
    assert info_lines == ["Links: 3 checked, 3 live, 0 unverified, 0 dead"]


def test_forbidden_is_kept_unverified():
    job = {"url": "https://www.indeed.com/viewjob?jk=abc123", "title": "T"}
    with patch("requests.head", return_value=FakeResponse(403, "", {})):
        assert validator.check_url(job["url"]) == "unverified"
        assert validator.is_valid_url(job["url"]) is True
        valid, expired = validator.filter_valid_jobs([job])
    assert expired == 0
    assert valid[0]["unverified"] is True


def test_server_error_is_kept_unverified():
    job = {"url": "https://www.glassdoor.com/job-listing/x", "title": "T"}
    with patch("requests.head", return_value=FakeResponse(503, "", {})):
        assert validator.check_url(job["url"]) == "unverified"
        assert validator.is_valid_url(job["url"]) is True
        valid, expired = validator.filter_valid_jobs([job])
    assert expired == 0
    assert valid[0]["unverified"] is True


def test_genuine_404_is_dead():
    job = {"url": "https://example.com/job/gone", "title": "T"}
    with patch("requests.head", return_value=FakeResponse(404, "", {})):
        assert validator.check_url(job["url"]) == "dead"
        assert validator.is_valid_url(job["url"]) is False
        valid, expired = validator.filter_valid_jobs([job])
    assert expired == 1
    assert valid == []


def test_transient_statuses_cover_rate_limit_and_block_codes():
    assert validator._UNVERIFIED_STATUSES == {401, 403, 408, 425, 429, 500, 502, 503, 504}
    assert 404 not in validator._UNVERIFIED_STATUSES
    assert 410 not in validator._UNVERIFIED_STATUSES


def test_indeed_login_wall_never_prunes_a_posting():
    """Indeed answers 401 for every job ID, including ones that never existed."""
    job = {"url": "https://www.indeed.com/viewjob?jk=9c043d1d91a4b7f8", "title": "T"}
    with patch("requests.head", return_value=FakeResponse(401, "", {})):
        assert validator.check_url(job["url"]) == "unverified"
        valid, expired = validator.filter_valid_jobs([job])
    assert expired == 0
    assert valid[0]["unverified"] is True


@pytest.mark.parametrize("status", sorted(validator._UNVERIFIED_STATUSES))
def test_every_unverified_status_keeps_the_posting(status):
    job = {"url": "https://boards.example.com/jobs/42", "title": "T"}
    with patch("requests.head", return_value=FakeResponse(status, "", {})):
        assert validator.check_url(job["url"]) == "unverified"
        assert validator.is_valid_url(job["url"]) is True
        valid, expired = validator.filter_valid_jobs([job])
    assert expired == 0
    assert valid[0]["unverified"] is True


@pytest.mark.parametrize("status", [404, 410, 451])
def test_definitely_gone_statuses_are_dead(status):
    job = {"url": "https://boards.example.com/jobs/43", "title": "T"}
    with patch("requests.head", return_value=FakeResponse(status, "", {})):
        assert validator.check_url(job["url"]) == "dead"
        assert validator.is_valid_url(job["url"]) is False
        valid, expired = validator.filter_valid_jobs([job])
    assert expired == 1
    assert valid == []


def _peak_concurrency(monkeypatch, url_for, count=12, delay=0.05):
    active = {"now": 0, "peak": 0}
    lock = threading.Lock()

    def slow_classify(url):
        with lock:
            active["now"] += 1
            active["peak"] = max(active["peak"], active["now"])
        time.sleep(delay)
        with lock:
            active["now"] -= 1
        return "valid", "HTTP 200"

    monkeypatch.setattr(validator, "_classify", slow_classify)
    jobs = [{"url": url_for(i), "title": "T"} for i in range(count)]
    valid, expired = validator.filter_valid_jobs(jobs)
    assert expired == 0
    assert len(valid) == count
    return active["peak"]


def test_validator_pool_is_wide_enough_for_a_national_sweep():
    assert validator._MAX_WORKERS == 24


def test_linkedin_checks_stay_under_the_domain_cap(monkeypatch):
    peak = _peak_concurrency(
        monkeypatch, lambda i: f"https://www.linkedin.com/jobs/view/{i}"
    )

    assert peak <= validator._DOMAIN_CAPS["linkedin.com"]


def test_uncapped_hosts_use_the_whole_pool(monkeypatch):
    peak = _peak_concurrency(monkeypatch, lambda i: f"https://boards.example.com/{i}")

    assert peak > validator._DOMAIN_CAPS["linkedin.com"]


