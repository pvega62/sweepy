"""Tests for selective posting-body backfill."""

import engine.backfill as backfill


def _page(text="Requirement text. " * 40):
    return f"<html><body><h1>Role</h1><p>{text}</p></body></html>"


def _job(url="https://boards.example/jobs/1", score=50, description=""):
    return {"title": "T", "url": url, "match_score": score, "description": description}


def test_backfill_fills_the_highest_ranked_postings_first(monkeypatch):
    seen = []

    def fake_fetch(url, timeout):
        seen.append(url)
        return _page()

    jobs = [
        _job("https://a/1", score=10),
        _job("https://a/2", score=90),
        _job("https://a/3", score=50),
    ]

    filled = backfill.backfill_descriptions(jobs, limit=2, fetch=fake_fetch)

    assert filled == 2
    assert seen == ["https://a/2", "https://a/3"]
    assert jobs[1]["description"].startswith("Role")
    assert jobs[1]["description_backfilled"] is True
    assert jobs[0]["description"] == ""


def test_backfill_never_overwrites_an_existing_body():
    seen = []

    def fake_fetch(url, timeout):
        seen.append(url)
        return _page()

    jobs = [_job("https://a/1", description="A" * 500)]

    assert backfill.backfill_descriptions(jobs, fetch=fake_fetch) == 0
    assert seen == []
    assert jobs[0]["description"] == "A" * 500


def test_backfill_rejects_a_page_with_no_posting_text():
    jobs = [_job()]

    filled = backfill.backfill_descriptions(
        jobs, fetch=lambda url, timeout: "<html><body>Sign in to view</body></html>"
    )

    assert filled == 0
    assert jobs[0]["description"] == ""


def test_backfill_survives_a_failed_fetch():
    jobs = [_job()]
    filled = backfill.backfill_descriptions(jobs, fetch=lambda url, timeout: None)

    assert filled == 0
    assert "description_backfilled" not in jobs[0]


def test_backfill_drops_inline_script_from_a_page():
    page = (
        "<html><head><script>var tracking = 1;</script></head><body><p>"
        + "Requirement text. " * 40
        + "</p></body></html>"
    )
    jobs = [_job()]

    assert backfill.backfill_descriptions(jobs, fetch=lambda url, timeout: page) == 1
    assert "var tracking" not in jobs[0]["description"]
    assert jobs[0]["description"].startswith("Requirement text.")


def test_backfill_zero_limit_does_no_work():
    seen = []
    jobs = [_job()]
    filled = backfill.backfill_descriptions(
        jobs, limit=0, fetch=lambda url, timeout: seen.append(url) or _page()
    )

    assert filled == 0
    assert seen == []


def test_backfill_ignores_a_job_with_no_url():
    jobs = [{"title": "T", "match_score": 90, "description": ""}]

    assert backfill.backfill_descriptions(jobs, fetch=lambda url, timeout: _page()) == 0


def test_backfill_default_fetch_keeps_http_failures_quiet(monkeypatch):
    class Response:
        status_code = 403
        text = "blocked"

    monkeypatch.setattr(backfill.requests, "get", lambda *a, **k: Response())
    jobs = [_job()]

    assert backfill.backfill_descriptions(jobs) == 0
    assert jobs[0]["description"] == ""
