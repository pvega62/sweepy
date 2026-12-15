"""Greenhouse reads a listing, then fetches a body only for a matching role.

Measured 2026-12-10 on 18 real boards: asking the listing endpoint for content
moved 41.47 MB; the listing alone moved 3.48 MB, and the bodies of the roles that
matched cost 7 extra requests. Kept posting ids, bodies, and departments were
identical either way.
"""

from __future__ import annotations

import pytest
import requests

from engine import board_health, discovery
from engine.sources import greenhouse


class _Response:
    def __init__(self, payload):
        self._payload = payload

    def raise_for_status(self):
        return None

    def json(self):
        return self._payload


class _Session:
    """Record every request and answer from a URL map."""

    def __init__(self, answers):
        self.answers = answers
        self.calls: list = []

    def get(self, url, **kwargs):
        self.calls.append((url, kwargs))
        answer = self.answers.get(url)
        if isinstance(answer, Exception):
            raise answer
        if answer is None:
            raise AssertionError(f"unexpected request: {url}")
        return _Response(answer)


def _listing(*titles):
    return {
        "jobs": [
            {
                "id": 100 + index,
                "title": title,
                "absolute_url": f"https://boards.greenhouse.io/gitlab/jobs/{100 + index}",
                "company_name": "GitLab",
                "location": {"name": "Remote"},
                "updated_at": "2026-10-03T00:00:00-04:00",
                "departments": [{"name": "Documentation"}],
                "metadata": [],
            }
            for index, title in enumerate(titles)
        ]
    }


def test_the_listing_never_asks_for_content():
    session = _Session(
        {
            "https://boards-api.greenhouse.io/v1/boards/gitlab/jobs": _listing(
                "Technical Writer"
            ),
            "https://boards-api.greenhouse.io/v1/boards/gitlab/jobs/100": {
                "content": "<p>Write the docs.</p>"
            },
        }
    )

    greenhouse.fetch_greenhouse_board("gitlab", titles=["Technical Writer"], session=session)

    listing_url, listing_kwargs = session.calls[0]
    assert listing_url.endswith("/boards/gitlab/jobs")
    assert "params" not in listing_kwargs or "content" not in (listing_kwargs["params"] or {})


def test_only_a_matching_role_costs_a_detail_request():
    session = _Session(
        {
            "https://boards-api.greenhouse.io/v1/boards/gitlab/jobs": _listing(
                "Technical Writer", "Account Executive"
            ),
            "https://boards-api.greenhouse.io/v1/boards/gitlab/jobs/100": {
                "content": "<p>Write the docs.</p>"
            },
        }
    )

    jobs = greenhouse.fetch_greenhouse_board(
        "gitlab", titles=["Technical Writer"], session=session
    )

    assert [job["title"] for job in jobs] == ["Technical Writer"]
    assert [url for url, _ in session.calls] == [
        "https://boards-api.greenhouse.io/v1/boards/gitlab/jobs",
        "https://boards-api.greenhouse.io/v1/boards/gitlab/jobs/100",
    ]
    assert "Write the docs" in jobs[0]["description"]


def test_a_refused_body_keeps_the_posting():
    """A detail failure must not delete a role the board just reported."""
    session = _Session(
        {
            "https://boards-api.greenhouse.io/v1/boards/gitlab/jobs": _listing("Technical Writer"),
            "https://boards-api.greenhouse.io/v1/boards/gitlab/jobs/100": requests.HTTPError(
                "500 Server Error"
            ),
        }
    )

    jobs = greenhouse.fetch_greenhouse_board(
        "gitlab", titles=["Technical Writer"], session=session
    )

    assert len(jobs) == 1
    assert jobs[0]["description"] == ""
    assert jobs[0]["url"].endswith("/jobs/100")


def test_a_board_with_no_matching_role_costs_one_request():
    session = _Session(
        {
            "https://boards-api.greenhouse.io/v1/boards/gitlab/jobs": _listing(
                "Account Executive", "Recruiter"
            )
        }
    )

    jobs = greenhouse.fetch_greenhouse_board(
        "gitlab", titles=["Technical Writer"], session=session
    )

    assert jobs == []
    assert len(session.calls) == 1


# ---------------------------------------------------------------------------
# The dead-board registry
# ---------------------------------------------------------------------------


@pytest.fixture()
def registry(tmp_path, monkeypatch):
    monkeypatch.setattr(board_health, "DEFAULT_DATA_DIR", tmp_path)
    monkeypatch.setattr(discovery, "_REQUEST_DELAY", 0)
    return tmp_path


def _patch_loaders(monkeypatch, broad):
    monkeypatch.setattr(discovery, "load_greenhouse_boards", lambda **kwargs: broad)
    for name in (
        "load_ashby_orgs",
        "load_workable_slugs",
        "load_smartrecruiters_slugs",
        "load_lever_companies",
        "load_builtin_categories",
    ):
        monkeypatch.setattr(discovery, name, lambda *args, **kwargs: [])


def test_a_404_board_is_recorded_for_the_next_sweep(registry, monkeypatch):
    _patch_loaders(monkeypatch, ["gitlab", "stale"])

    def flaky(board, titles=None, **kwargs):
        if board == "stale":
            raise requests.HTTPError("404 Not Found")
        return []

    monkeypatch.setattr(discovery, "fetch_greenhouse_board", flaky)

    discovery.discover_sources(
        {"greenhouse": {"boards": ["gitlab"], "discovery": "broad"}}, titles=["technical"]
    )

    assert board_health.load_dead("greenhouse", registry) == {"stale"}


def test_a_rate_limited_board_is_not_recorded_as_dead(registry, monkeypatch):
    _patch_loaders(monkeypatch, ["busy"])

    def refused(board, titles=None, **kwargs):
        raise requests.HTTPError("429 Too Many Requests")

    monkeypatch.setattr(discovery, "fetch_greenhouse_board", refused)

    discovery.discover_sources(
        {"greenhouse": {"boards": [], "discovery": "broad"}}, titles=["technical"]
    )

    assert board_health.load_dead("greenhouse", registry) == set()


def test_broad_mode_skips_a_recorded_dead_board(registry, monkeypatch):
    board_health.mark_dead("greenhouse", "gone", "404", registry)
    _patch_loaders(monkeypatch, ["gitlab", "gone"])
    seen: list = []
    monkeypatch.setattr(
        discovery, "fetch_greenhouse_board", lambda board, titles=None, **kwargs: seen.append(board) or []
    )

    discovery.discover_sources(
        {"greenhouse": {"boards": [], "discovery": "broad"}}, titles=["technical"]
    )

    assert seen == ["gitlab"]
