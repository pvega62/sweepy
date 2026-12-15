"""Tests for selective posting-body backfill."""

import time

import engine.backfill as backfill


def _page(text="Requirement text. " * 40):
    return f"<html><body><h1>Role</h1><p>{text}</p></body></html>"


def _job(url="https://boards.example/jobs/1", score=50, description=""):
    return {"title": "T", "url": url, "match_score": score, "description": description}


def test_find_ats_anchors_returns_the_employer_link():
    # Measured 2026-12-08: a Dice page for Astronomer carried this link verbatim.
    html = (
        '<html><body><a href="https://www.dice.com/apply">Apply</a>'
        '<a href="https://jobs.ashbyhq.com/astronomer/9f8188b1-b8f6-4110-86d4-998f9bebdc08">'
        "Employer site</a></body></html>"
    )

    anchors = backfill.find_ats_anchors(html)

    assert anchors == ["https://jobs.ashbyhq.com/astronomer/9f8188b1-b8f6-4110-86d4-998f9bebdc08"]


def test_find_ats_anchors_covers_every_supported_ats():
    html = (
        'href="https://boards.greenhouse.io/gitlab/jobs/1" '
        'href="https://jobs.lever.co/cologix/dbc08869" '
        'href="https://apply.workable.com/acme/j/ABC" '
        'href="https://jobs.smartrecruiters.com/SGS/744" '
        'href="https://ats.rippling.com/en-US/acme/jobs/1" '
        'href="https://bunq.recruitee.com/o/writer" '
        'href="https://westwing.jobs.personio.de/job/1" '
        'href="https://nvidia.wd5.myworkdayjobs.com/en-US/Site/job/X_JR1"'
    )

    anchors = backfill.find_ats_anchors(html)

    assert len(anchors) == 8
    assert any("greenhouse.io" in link for link in anchors)
    assert any("myworkdayjobs.com" in link for link in anchors)
    assert any("personio.de" in link for link in anchors)


def test_find_ats_anchors_ignores_a_page_with_none():
    assert backfill.find_ats_anchors("<html><a href='https://www.dice.com/x'>x</a></html>") == []
    assert backfill.find_ats_anchors("") == []


def test_backfill_collects_anchors_without_extra_requests(monkeypatch):
    calls = []

    def fake_fetch(url, timeout):
        calls.append(url)
        return (
            '<html><body><p>' + "Requirement text. " * 40 + "</p>"
            '<a href="https://jobs.ashbyhq.com/astronomer/abc">site</a></body></html>'
        )

    anchors = {}
    jobs = [_job("https://www.dice.com/job-detail/1", score=90)]

    filled = backfill.backfill_descriptions(jobs, limit=5, fetch=fake_fetch, anchors=anchors)

    assert filled == 1
    assert len(calls) == 1
    assert anchors == {
        "https://www.dice.com/job-detail/1": ["https://jobs.ashbyhq.com/astronomer/abc"]
    }


def test_backfill_without_anchors_keeps_the_old_contract(monkeypatch):
    monkeypatch.setattr(backfill, "_default_fetch", lambda url, timeout: _page())
    jobs = [_job("https://a/1")]

    filled = backfill.backfill_descriptions(jobs, limit=1)

    assert filled == 1
    assert jobs[0]["description_backfilled"] is True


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


def test_backfill_treats_a_flagged_card_as_missing_its_body():
    """A search snippet is not a posting, so the card asks for one real fetch."""
    jobs = [_job("https://a/1", description="s" * 200)]
    jobs[0]["needs_description"] = True
    seen = []

    def fake_fetch(url, timeout):
        seen.append(url)
        return _page()

    assert backfill.backfill_descriptions(jobs, fetch=fake_fetch) == 1
    assert seen == ["https://a/1"]
    assert jobs[0]["needs_description"] is False
    assert jobs[0]["description"] != "s" * 200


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


def test_backfill_prefers_the_schema_jobposting_body():
    """Built In publishes the posting as ld+json, escaped as ld&#x2B;json.

    The whole page opens with the site menu, so reading the structured text is
    the difference between a posting and a page dump. Measured 2026-12-10:
    7,612 characters of posting text against 11,031 of page, same URL.
    """
    body = "Requirement text. " * 40
    page = (
        "<html><body><nav>Companies Jobs Articles Can't find your company</nav>"
        "<script type=\"application/ld&#x2B;json\">"
        '{"@context":"https://schema.org","@graph":[{"@type":"JobPosting",'
        '"title":"Technical Writer","description":"<p>' + body + "</p>\"}]}"
        "</script>"
        "<div>Post a Job</div></body></html>"
    )
    jobs = [_job()]

    assert backfill.backfill_descriptions(jobs, fetch=lambda url, timeout: page) == 1
    assert jobs[0]["description"].startswith("Requirement text.")
    assert "Can't find your company" not in jobs[0]["description"]


def test_backfill_ignores_a_jobposting_blurb():
    """A teaser that is much shorter than the page is not the posting."""
    page = (
        "<html><body><p>" + "Requirement text. " * 60 + "</p>"
        "<script type=\"application/ld+json\">"
        '{"@type":"JobPosting","description":"Apply now."}</script>'
        "<p>" + "More requirements. " * 40 + "</p>"
        "</body></html>"
    )
    jobs = [_job()]

    assert backfill.backfill_descriptions(jobs, fetch=lambda url, timeout: page) == 1
    assert "Apply now." not in jobs[0]["description"]
    assert len(jobs[0]["description"]) > 500


def test_backfill_retries_a_refused_fetch(monkeypatch):
    """Measured 2026-12-08: builtin.com answered 429 to 23 of 40 body fetches,
    and every one of those cards shipped with no body."""
    calls = []

    class Response:
        def __init__(self, status, text=""):
            self.status_code = status
            self.text = text
            self.headers = {}

    def fake_get(url, **kwargs):
        calls.append(url)
        if len(calls) == 1:
            return Response(429)
        return Response(200, _page())

    monkeypatch.setattr(backfill.requests, "get", fake_get)
    monkeypatch.setattr(backfill.time, "sleep", lambda seconds: None)
    jobs = [_job()]

    assert backfill.backfill_descriptions(jobs) == 1
    assert len(calls) == 2
    assert jobs[0]["description_backfilled"] is True


def test_backfill_gives_up_after_three_refusals(monkeypatch):
    calls = []

    class Response:
        status_code = 429
        text = ""
        headers = {}

    def fake_get(url, **kwargs):
        calls.append(url)
        return Response()

    monkeypatch.setattr(backfill.requests, "get", fake_get)
    monkeypatch.setattr(backfill.time, "sleep", lambda seconds: None)
    jobs = [_job()]

    assert backfill.backfill_descriptions(jobs) == 0
    assert len(calls) == backfill._MAX_ATTEMPTS
    assert jobs[0]["description"] == ""


def test_backfill_honors_a_retry_after_header(monkeypatch):
    waits = []

    class Response:
        status_code = 429
        text = ""
        headers = {"retry-after": "2"}

    monkeypatch.setattr(backfill.requests, "get", lambda *a, **k: Response())
    monkeypatch.setattr(backfill.time, "sleep", waits.append)

    assert backfill._default_fetch("https://builtin.com/job/x/1", 5) is None
    assert waits == [2.0, 2.0]


def test_backfill_stops_at_its_time_budget():
    """A stall must not hold the report: the pass returns what it has."""
    seen = []

    def slow_fetch(url, timeout):
        seen.append(url)
        time.sleep(0.02)
        return _page()

    jobs = [_job(f"https://a/{index}") for index in range(30)]

    filled = backfill.backfill_descriptions(
        jobs, limit=30, workers=1, budget_seconds=0.05, fetch=slow_fetch
    )

    assert filled < 30
    assert len(seen) < 30
    assert filled == sum(1 for job in jobs if job.get("description_backfilled"))
