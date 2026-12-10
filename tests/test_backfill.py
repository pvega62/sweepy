"""Tests for selective posting-body backfill."""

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
