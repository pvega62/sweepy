"""Tests for seed-board pruning and dead-board reporting."""

import urllib.error

import requests

import engine.discovery as discovery
from engine.sources.greenhouse import normalize as normalize_greenhouse
from tools import prune_ats_boards as prune_tool


def _http_error(code, location=None):
    headers = {"Location": location} if location else {}
    return urllib.error.HTTPError("https://example.test", code, "err", headers, None)


def test_probe_classifies_every_state(monkeypatch):
    responses = {
        "live": b'{"jobs": [{"id": 1}, {"id": 2}]}',
        "empty": b'{"jobs": []}',
        "list": b'[{"id": 1}]',
        "notjson": b"<html>maintenance</html>",
    }
    errors = {
        "gone": _http_error(404),
        "redirect": _http_error(302, "https://boards.greenhouse.io/newco/jobs"),
        "server": _http_error(503),
        "slow": TimeoutError("timed out"),
    }

    def fake_fetch(url, timeout):
        key = next(slug for slug in {**errors, **responses} if slug in url)
        if key in errors:
            raise errors[key]
        return responses[key]

    monkeypatch.setattr(prune_tool, "_fetch", fake_fetch)

    assert prune_tool.probe("greenhouse", "live")["state"] == "live"
    assert prune_tool.probe("greenhouse", "live")["detail"] == "2 postings"
    assert prune_tool.probe("greenhouse", "empty")["state"] == "empty"
    assert prune_tool.probe("lever", "list")["state"] == "live"
    assert prune_tool.probe("greenhouse", "notjson")["state"] == "live"
    assert prune_tool.probe("greenhouse", "gone")["state"] == "dead"
    assert prune_tool.probe("greenhouse", "redirect")["state"] == "moved"
    assert prune_tool.probe("greenhouse", "redirect")["detail"].endswith("/newco/jobs")
    assert prune_tool.probe("greenhouse", "server")["state"] == "unknown"
    assert prune_tool.probe("greenhouse", "slow")["state"] == "unknown"


def test_prune_keeps_comments_and_never_touches_the_original(tmp_path, monkeypatch):
    seed = tmp_path / "greenhouse_boards.txt"
    original = "# curated boards\n\ngitlab\nstale\nflaky\n# end\n"
    seed.write_text(original, encoding="utf-8")

    states = {
        "gitlab": ("live", "3 postings"),
        "stale": ("dead", "HTTP 404"),
        "flaky": ("unknown", "timed out"),
    }

    def fake_probe(kind, slug, timeout=None):
        state, detail = states[slug]
        return {"slug": slug, "status": 200, "state": state, "detail": detail}

    monkeypatch.setattr(prune_tool, "probe", fake_probe)

    emitted = []
    report = prune_tool.prune(
        platforms=["greenhouse"], data_dir=tmp_path, write=True, emit=emitted.append
    )

    pruned = tmp_path / "greenhouse_boards.pruned.txt"
    text = pruned.read_text(encoding="utf-8")
    assert "gitlab" in text
    assert "stale" not in text
    # A timeout must never cost a working board.
    assert "flaky" in text
    assert "# curated boards" in text
    assert seed.read_text(encoding="utf-8") == original
    assert report["written"][0]["removed"] == ["stale"]
    assert any("1 dead" in line for line in emitted)
    assert any("stale" in line for line in emitted)


def test_prune_dry_run_writes_nothing(tmp_path, monkeypatch):
    (tmp_path / "lever_companies.txt").write_text("spotify\noldco\n", encoding="utf-8")
    monkeypatch.setattr(
        prune_tool,
        "probe",
        lambda kind, slug, timeout=None: {
            "slug": slug,
            "status": 404,
            "state": "dead" if slug == "oldco" else "live",
            "detail": "HTTP 404",
        },
    )

    report = prune_tool.prune(
        platforms=["lever"], data_dir=tmp_path, write=False, emit=lambda *_: None
    )

    assert not (tmp_path / "lever_companies.pruned.txt").exists()
    assert report["written"][0]["removed"] == ["oldco"]


def test_prune_drop_empty_removes_empty_boards(tmp_path, monkeypatch):
    (tmp_path / "ashby_orgs.txt").write_text("modal\npausedco\n", encoding="utf-8")
    monkeypatch.setattr(
        prune_tool,
        "probe",
        lambda kind, slug, timeout=None: {
            "slug": slug,
            "status": 200,
            "state": "empty" if slug == "pausedco" else "live",
            "detail": "no postings",
        },
    )

    prune_tool.prune(
        platforms=["ashby"],
        data_dir=tmp_path,
        write=True,
        drop_empty=True,
        emit=lambda *_: None,
    )

    text = (tmp_path / "ashby_orgs.pruned.txt").read_text(encoding="utf-8")
    assert "modal" in text
    assert "pausedco" not in text


def test_prune_includes_harvested_lists(tmp_path, monkeypatch):
    (tmp_path / "ashby_orgs.txt").write_text("modal\n", encoding="utf-8")
    (tmp_path / "ashby_harvested.txt").write_text("camunda\ngoneco\n", encoding="utf-8")
    monkeypatch.setattr(
        prune_tool,
        "probe",
        lambda kind, slug, timeout=None: {
            "slug": slug,
            "status": 404,
            "state": "dead" if slug == "goneco" else "live",
            "detail": "HTTP 404",
        },
    )

    prune_tool.prune(
        platforms=["ashby"],
        data_dir=tmp_path,
        include_harvested=True,
        write=True,
        emit=lambda *_: None,
    )

    harvested = tmp_path / "ashby_harvested.pruned.txt"
    text = harvested.read_text(encoding="utf-8")
    assert "camunda" in text
    assert "goneco" not in text


def test_prune_rejects_unknown_platform(tmp_path):
    try:
        prune_tool.prune(platforms=["monster"], data_dir=tmp_path, emit=lambda *_: None)
    except ValueError as exc:
        assert "monster" in str(exc)
    else:  # pragma: no cover - the guard must raise
        raise AssertionError("unknown platform should raise")


def _greenhouse_job():
    return {
        "id": 1,
        "title": "Technical Writer",
        "absolute_url": "https://boards.greenhouse.io/gitlab/jobs/1",
        "location": {"name": "Remote"},
        "content": "<p>Write docs.</p>",
    }


def test_dead_greenhouse_board_reaches_skipped_sources(monkeypatch):
    monkeypatch.setattr(discovery, "_REQUEST_DELAY", 0)

    def flaky(board, titles=None):
        if board == "stale":
            raise requests.HTTPError("404 Not Found")
        return [normalize_greenhouse(_greenhouse_job(), board)]

    monkeypatch.setattr(discovery, "fetch_greenhouse_board", flaky)

    skipped = []
    discovery.discover_sources(
        {"greenhouse": {"boards": ["gitlab", "stale"], "concurrency": 1}},
        titles=["technical writer"],
        platforms={
            "greenhouse": True,
            "ashby": False,
            "lever": False,
            "workable": False,
            "smartrecruiters": False,
            "builtinnyc": False,
        },
        skipped=skipped,
    )

    assert {"name": "greenhouse:stale", "reason": "board not found (404)"} in skipped
    assert all(not entry["name"].startswith("ats:") for entry in skipped)


def test_prune_in_place_rewrites_the_seed_file(tmp_path, monkeypatch):
    seed = tmp_path / "lever_companies.txt"
    seed.write_text("# curated\nspotify\ndeadco\n", encoding="utf-8")
    monkeypatch.setattr(
        prune_tool,
        "probe",
        lambda kind, slug, timeout=None: {
            "slug": slug,
            "status": 200 if slug == "spotify" else 404,
            "state": "dead" if slug == "deadco" else "live",
            "detail": "HTTP 404" if slug == "deadco" else "3 postings",
        },
    )

    report = prune_tool.prune(
        platforms=["lever"], data_dir=tmp_path, write=True, in_place=True,
        emit=lambda *_: None,
    )

    text = seed.read_text(encoding="utf-8")
    assert "spotify" in text
    assert "deadco" not in text
    assert not (tmp_path / "lever_companies.pruned.txt").exists()
    assert report["written"][0]["target"] == str(seed)
