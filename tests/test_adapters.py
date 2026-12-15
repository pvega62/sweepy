import logging
import sys
import time
import types

import pandas as pd
import pytest

from engine.adapters import ADAPTERS
from engine.adapters.base import ScraperAdapter, supported_kwargs
from engine.adapters.hirehunt_adapter import HireHuntAdapter
from engine.adapters.jobdrop_adapter import JobDropAdapter
from engine.adapters.jobspy_adapter import JobSpyAdapter
from engine.adapters.openroles_adapter import OpenRolesAdapter


@pytest.fixture(autouse=True)
def _no_sleep(monkeypatch):
    """Keep the title pacing and the 429 backoff out of the test runtime."""
    monkeypatch.setattr(time, "sleep", lambda *_args, **_kwargs: None)


class _Dummy(ScraperAdapter):
    name = "dummy"

    def scrape(self, query, config):
        return pd.DataFrame([{"title": query["keywords"]}])


def test_openroles_probes_a_dead_board_once_across_titles():
    # A sweep sends many titles through the same boards; a board that answered
    # "not found" must not be asked again in the same run. Measured cost in the
    # reference sweep: 144 requests and about seven minutes.
    adapter = OpenRolesAdapter()
    config = {"companies": ["stripe"], "ats": ["greenhouse", "lever"]}
    calls = []
    fake = types.ModuleType("openroles")

    def fetch(board, **kwargs):
        calls.append(board)
        raise RuntimeError("lever:stripe: not a posting list (HTTP 404)")

    fake.fetch = fetch
    sys.modules["openroles"] = fake
    try:
        adapter.scrape({"keywords": "writer"}, config)
        adapter.scrape({"keywords": "editor"}, config)
    finally:
        sys.modules.pop("openroles", None)

    assert calls == ["greenhouse:stripe", "lever:stripe"]


def test_openroles_skips_a_malformed_workday_target():
    assert OpenRolesAdapter()._plan(["stripe"], ["greenhouse", "workday"]) == [
        "greenhouse:stripe"
    ]


def test_openroles_success_narrows_later_titles_to_the_working_ats():
    adapter = OpenRolesAdapter()
    adapter._note_success("ashby:acme")
    assert adapter._plan(["acme"], ["greenhouse", "lever", "ashby"]) == ["ashby:acme"]


def test_jobspy_drops_a_board_after_two_refusals():
    adapter = JobSpyAdapter()
    records = [("LinkedIn", "linkedin: 429 Too Many Requests")]

    adapter._track_refusals(["linkedin"], records)
    assert "linkedin" not in adapter._dropped

    adapter._track_refusals(["linkedin"], records)
    assert "linkedin" in adapter._dropped
    issues = adapter.drain_issues()
    assert any("rate limited (429)" in issue["reason"] for issue in issues)


def test_jobspy_records_one_skip_not_one_per_title():
    adapter = JobSpyAdapter()
    for _ in range(5):
        adapter._track_refusals(["linkedin"], [("LinkedIn", "429")])

    issues = [i for i in adapter.drain_issues() if i["target"] == "linkedin"]
    assert len(issues) == 1


def test_jobspy_a_success_resets_the_streak():
    adapter = JobSpyAdapter()
    adapter._track_refusals(["indeed"], [("Indeed", "429")])
    adapter._track_refusals(["indeed"], [])
    assert adapter._refusals.get("indeed") is None


def test_registry_exposes_every_engine():
    assert list(ADAPTERS) == [
        "jobspy",
        "ats",
        "free_api",
        "keyed_api",
        "hirehunt",
        "openroles",
        "jobdrop",
    ]
    assert all(isinstance(adapter, ScraperAdapter) for adapter in ADAPTERS.values())


def test_base_preflight_drops_unsupported_proxies():
    cfg = _Dummy().preflight({"proxies": ["host:1"], "user_agent": "UA"})
    assert cfg["proxies"] == []
    assert "user_agent" not in cfg


def test_jobspy_preflight_rejects_non_list_proxies():
    with pytest.raises(ValueError):
        JobSpyAdapter().preflight({"proxies": "host:1"})


def test_jobspy_preflight_defaults_descriptions_on():
    cfg = JobSpyAdapter().preflight({})
    assert cfg["fetch_descriptions"] is True
    assert cfg["sites"] == ["linkedin", "indeed", "glassdoor", "zip_recruiter"]


def test_jobspy_accepts_legacy_board_booleans():
    cfg = JobSpyAdapter().preflight({"linkedin": True, "indeed": False})
    assert cfg["sites"] == ["linkedin", "glassdoor", "zip_recruiter"]


def test_openroles_requires_companies():
    with pytest.raises(ValueError, match="companies"):
        OpenRolesAdapter().preflight({"companies": []})
    assert OpenRolesAdapter().preflight({"companies": ["figma"]})["companies"] == ["figma"]


def test_hirehunt_declares_no_proxy_support():
    adapter = HireHuntAdapter()
    assert adapter.supports_proxies is False
    assert adapter.preflight({"proxies": ["host:1"]})["proxies"] == []


def test_missing_library_raises_actionable_error(monkeypatch):
    adapter = HireHuntAdapter()
    monkeypatch.setattr("importlib.import_module", _raise_import_error)
    with pytest.raises(ValueError, match="pip install"):
        adapter.require_library()


def _raise_import_error(name):
    raise ImportError(name)


def test_supported_kwargs_filters_unknown_keys():
    def scrape(a, b=1):
        return a, b

    assert supported_kwargs(scrape, {"a": 1, "b": 2, "c": 3}) == {"a": 1, "b": 2}


def test_supported_kwargs_keeps_everything_for_var_kwargs():
    def scrape(**kwargs):
        return kwargs

    assert supported_kwargs(scrape, {"a": None, "b": 2}) == {"b": 2}


def _install_fake_module(monkeypatch, name, module):
    monkeypatch.setitem(sys.modules, name, module)


def test_hirehunt_scrape_flattens_jobs(monkeypatch):
    job = types.SimpleNamespace(
        title="Technical Writer",
        company="Acme",
        location="Remote",
        job_url="https://example.com/1",
        description="Write docs",
        date_posted="2026-10-01",
        work_mode="remote",
        salary=types.SimpleNamespace(min_amount=1, max_amount=2, currency="USD"),
        source="linkedin",
    )
    result = types.SimpleNamespace(jobs=[job], errors=[])
    fake = types.SimpleNamespace(
        scrape_jobs=lambda **kwargs: result,
    )
    _install_fake_module(monkeypatch, "hirehunt", fake)

    frame = HireHuntAdapter().scrape({"keywords": "writer", "limit": 5}, {})
    assert list(frame.columns)[:4] == ["title", "company", "location", "job_url"]
    assert bool(frame.iloc[0]["is_remote"]) is True


def test_openroles_scrape_reads_each_board(monkeypatch):
    class Job:
        def to_dict(self):
            return {"title": "Writer", "url": "https://example.com/x", "location": "NYC"}

    seen = []

    def fetch(board, **kwargs):
        seen.append(board)
        return [Job()]

    _install_fake_module(monkeypatch, "openroles", types.SimpleNamespace(fetch=fetch))
    frame = OpenRolesAdapter().scrape(
        {"keywords": "writer"}, {"ats": ["greenhouse"], "companies": ["figma"]}
    )
    assert seen == ["greenhouse:figma"]
    assert frame.iloc[0]["board"] == "greenhouse:figma"


def test_openroles_isolates_a_broken_board(monkeypatch):
    def fetch(board, **kwargs):
        raise RuntimeError("board unavailable")

    _install_fake_module(monkeypatch, "openroles", types.SimpleNamespace(fetch=fetch))
    frame = OpenRolesAdapter().scrape(
        {"keywords": "writer"}, {"ats": ["lever"], "companies": ["nope"]}
    )
    assert frame.empty


def _fake_jobspy(monkeypatch, frame, failures=()):
    """Install a JobSpy stand-in that emits per-board errors like the real one."""

    def scrape_jobs(**kwargs):
        for board, message in failures:
            logger = logging.getLogger(f"JobSpy:{board}")
            # The real package disables propagation, which is why the adapter
            # attaches its handler to the board loggers directly.
            logger.propagate = False
            logger.error(message)
        return frame

    _install_fake_module(monkeypatch, "jobspy", types.SimpleNamespace(scrape_jobs=scrape_jobs))


def test_jobspy_records_a_refused_board_with_its_reason(monkeypatch):
    frame = pd.DataFrame([{"site": "naukri", "title": "Technical Writer"}])
    _fake_jobspy(
        monkeypatch,
        frame,
        failures=[("LinkedIn", "LinkedIn response status code 429")],
    )
    adapter = JobSpyAdapter()
    adapter.scrape(
        {"keywords": "writer", "limit": 5, "sites": ["linkedin", "naukri"]},
        {"sites": ["linkedin", "naukri"], "fetch_descriptions": False},
    )

    issues = adapter.drain_issues()
    assert issues == [{"target": "linkedin", "reason": "LinkedIn response status code 429"}]


def test_jobspy_records_a_silently_empty_board(monkeypatch):
    frame = pd.DataFrame([{"site": "naukri", "title": "Technical Writer"}])
    _fake_jobspy(monkeypatch, frame)
    adapter = JobSpyAdapter()
    adapter.scrape(
        {"keywords": "writer", "limit": 5, "sites": ["indeed", "naukri"]},
        {"sites": ["indeed", "naukri"], "fetch_descriptions": False},
    )

    issues = adapter.drain_issues()
    assert [issue["target"] for issue in issues] == ["indeed"]
    assert "no postings" in issues[0]["reason"]


def test_jobspy_reports_nothing_when_every_board_answers(monkeypatch):
    frame = pd.DataFrame(
        [
            {"site": "naukri", "title": "Writer"},
            {"site": "linkedin", "title": "Writer"},
        ]
    )
    _fake_jobspy(monkeypatch, frame)
    adapter = JobSpyAdapter()
    adapter.scrape(
        {"keywords": "writer", "limit": 5, "sites": ["linkedin", "naukri"]},
        {"sites": ["linkedin", "naukri"], "fetch_descriptions": False},
    )

    assert adapter.drain_issues() == []


def test_jobspy_reads_proxies_from_the_environment(monkeypatch):
    monkeypatch.setenv("SWEEPY_JOBSPY_PROXIES", "http://a:1; http://b:2")
    cfg = JobSpyAdapter().preflight({})
    assert cfg["proxies"] == ["http://a:1", "http://b:2"]


def test_jobspy_reads_proxies_from_a_file(monkeypatch, tmp_path):
    proxy_file = tmp_path / "proxies.txt"
    proxy_file.write_text("# provider export\nhttp://a:1\n\nhttp://b:2\n", encoding="utf-8")
    monkeypatch.delenv("SWEEPY_JOBSPY_PROXIES", raising=False)
    monkeypatch.setenv("SWEEPY_PROXY_FILE", str(proxy_file))
    cfg = JobSpyAdapter().preflight({})
    assert cfg["proxies"] == ["http://a:1", "http://b:2"]


def test_profile_proxies_win_over_the_environment(monkeypatch):
    monkeypatch.setenv("SWEEPY_JOBSPY_PROXIES", "http://env:1")
    cfg = JobSpyAdapter().preflight({"proxies": ["http://profile:1"]})
    assert cfg["proxies"] == ["http://profile:1"]


def test_shared_proxy_variable_feeds_jobspy(monkeypatch):
    for name in ("SWEEPY_JOBSPY_PROXIES", "SWEEPY_PROXY_FILE"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("SWEEPY_PROXIES", "http://a:1, http://b:2;\nhttp://c:3\n")

    cfg = JobSpyAdapter().preflight({})

    assert cfg["proxies"] == ["http://a:1", "http://b:2", "http://c:3"]


def test_jobspy_own_variable_wins_over_the_shared_one(monkeypatch):
    monkeypatch.setenv("SWEEPY_PROXIES", "http://shared:1")
    monkeypatch.setenv("SWEEPY_JOBSPY_PROXIES", "http://own:1")

    assert JobSpyAdapter().preflight({})["proxies"] == ["http://own:1"]


def _fake_jobdrop(monkeypatch, seen):
    def scrape_jobs(**kwargs):
        seen.update(kwargs)
        return pd.DataFrame()

    _install_fake_module(
        monkeypatch, "jobdrop", types.SimpleNamespace(scrape_jobs=scrape_jobs)
    )


def test_jobdrop_uses_the_shared_proxy_list(monkeypatch):
    monkeypatch.setenv("SWEEPY_PROXIES", "http://shared:1")
    seen = {}
    _fake_jobdrop(monkeypatch, seen)

    JobDropAdapter().scrape({"keywords": "writer", "limit": 5}, {"sites": ["indeed"]})

    assert seen["proxies"] == ["http://shared:1"]


def test_jobdrop_profile_proxies_win_over_the_shared_list(monkeypatch):
    monkeypatch.setenv("SWEEPY_PROXIES", "http://shared:1")
    seen = {}
    _fake_jobdrop(monkeypatch, seen)

    JobDropAdapter().scrape(
        {"keywords": "writer", "limit": 5},
        {"sites": ["indeed"], "proxies": ["http://mine:1"]},
    )

    assert seen["proxies"] == ["http://mine:1"]


def _scripted_jobspy(monkeypatch, responses, calls=None):
    """Install a JobSpy stand-in that answers with each response in turn.

    The last response repeats, so a test that expects one call still works.
    """

    state = {"index": 0}

    def scrape_jobs(**kwargs):
        if calls is not None:
            calls.append(kwargs)
        index = min(state["index"], len(responses) - 1)
        state["index"] += 1
        frame, failures = responses[index]
        for board, message in failures:
            logger = logging.getLogger(f"JobSpy:{board}")
            logger.propagate = False
            logger.error(message)
        return frame

    _install_fake_module(monkeypatch, "jobspy", types.SimpleNamespace(scrape_jobs=scrape_jobs))


def test_jobspy_retries_once_after_a_rate_limit(monkeypatch):
    recovered = pd.DataFrame(
        [{"site": "linkedin", "title": "Writer", "job_url": "https://example.com/1"}]
    )
    _scripted_jobspy(
        monkeypatch,
        [
            (pd.DataFrame(), [("LinkedIn", "LinkedIn response status code 429")]),
            (recovered, []),
        ],
    )

    adapter = JobSpyAdapter()
    frame = adapter.scrape(
        {"keywords": "writer", "limit": 5, "sites": ["linkedin"]},
        {"sites": ["linkedin"], "fetch_descriptions": False},
    )

    assert list(frame["title"]) == ["Writer"]
    assert adapter.drain_issues() == []


def test_jobspy_records_one_issue_when_the_retry_is_refused_too(monkeypatch):
    refusal = ("LinkedIn", "LinkedIn response status code 429")
    _scripted_jobspy(monkeypatch, [(pd.DataFrame(), [refusal]), (pd.DataFrame(), [refusal])])

    adapter = JobSpyAdapter()
    frame = adapter.scrape(
        {"keywords": "writer", "limit": 5, "sites": ["linkedin"]},
        {"sites": ["linkedin"], "fetch_descriptions": False},
    )

    assert frame.empty
    assert adapter.drain_issues() == [
        {"target": "linkedin", "reason": "LinkedIn response status code 429"}
    ]


def test_jobspy_rate_limit_retries_zero_keeps_one_call(monkeypatch):
    calls = []
    _scripted_jobspy(
        monkeypatch,
        [(pd.DataFrame(), [("LinkedIn", "LinkedIn response status code 429")])],
        calls,
    )

    adapter = JobSpyAdapter()
    adapter.scrape(
        {"keywords": "writer", "limit": 5, "sites": ["linkedin"]},
        {"sites": ["linkedin"], "fetch_descriptions": False, "rate_limit_retries": 0},
    )

    assert len(calls) == 1
    assert adapter.drain_issues()[0]["target"] == "linkedin"


def test_jobspy_merges_retry_rows_without_duplicating_a_posting(monkeypatch):
    first = pd.DataFrame(
        [{"site": "naukri", "title": "Writer", "job_url": "https://example.com/a"}]
    )
    second = pd.DataFrame(
        [
            {"site": "naukri", "title": "Writer", "job_url": "https://example.com/a"},
            {"site": "linkedin", "title": "Writer", "job_url": "https://example.com/b"},
        ]
    )
    _scripted_jobspy(
        monkeypatch,
        [
            (first, [("LinkedIn", "LinkedIn response status code 429")]),
            (second, []),
        ],
    )

    adapter = JobSpyAdapter()
    frame = adapter.scrape(
        {"keywords": "writer", "limit": 5, "sites": ["linkedin", "naukri"]},
        {"sites": ["linkedin", "naukri"], "fetch_descriptions": False},
    )

    assert sorted(frame["job_url"]) == ["https://example.com/a", "https://example.com/b"]
    assert adapter.drain_issues() == []


def test_jobspy_does_not_retry_a_failure_that_is_not_a_rate_limit(monkeypatch):
    calls = []
    _scripted_jobspy(
        monkeypatch,
        [(pd.DataFrame(), [("Indeed", "Connection refused")])],
        calls,
    )

    adapter = JobSpyAdapter()
    adapter.scrape(
        {"keywords": "writer", "limit": 5, "sites": ["indeed"]},
        {"sites": ["indeed"], "fetch_descriptions": False},
    )

    assert len(calls) == 1
    assert adapter.drain_issues() == [{"target": "indeed", "reason": "Connection refused"}]


def test_jobspy_retries_only_the_board_that_refused(monkeypatch):
    """A board that answered is not fetched twice for a retry."""
    calls = []
    recovered = pd.DataFrame(
        [{"site": "linkedin", "title": "Writer", "job_url": "https://example.com/1"}]
    )
    _scripted_jobspy(
        monkeypatch,
        [
            (pd.DataFrame(), [("LinkedIn", "LinkedIn response status code 429")]),
            (recovered, []),
        ],
        calls,
    )

    adapter = JobSpyAdapter()
    adapter.scrape(
        {"keywords": "writer", "limit": 5, "sites": ["linkedin", "indeed"]},
        {
            "sites": ["linkedin", "indeed"],
            "fetch_descriptions": False,
            "request_delay_seconds": 0,
        },
    )

    assert list(calls[0]["site_name"]) == ["linkedin", "indeed"]
    assert list(calls[1]["site_name"]) == ["linkedin"]


def test_jobspy_waits_the_delay_a_refusal_names(monkeypatch):
    """``retry after 2`` beats the profile's eight-second backoff."""
    from engine.adapters import jobspy_adapter as module

    sleeps: list = []
    monkeypatch.setattr(module.time, "sleep", lambda seconds: sleeps.append(seconds))
    _scripted_jobspy(
        monkeypatch,
        [
            (pd.DataFrame(), [("LinkedIn", "429 Too Many Requests; retry after 2")]),
            (
                pd.DataFrame(
                    [{"site": "linkedin", "title": "Writer", "job_url": "https://example.com/1"}]
                ),
                [],
            ),
        ],
    )

    adapter = JobSpyAdapter()
    adapter.scrape(
        {"keywords": "writer", "limit": 5, "sites": ["linkedin"]},
        {
            "sites": ["linkedin"],
            "fetch_descriptions": False,
            "request_delay_seconds": 0,
            "rate_limit_backoff_seconds": 8,
        },
    )

    assert sleeps, "one wait before the retry"
    assert 1.6 <= sleeps[-1] <= 2.4


def test_jobspy_spaces_title_queries_by_a_second(monkeypatch):
    monkeypatch.delenv("SWEEPY_JOBSPY_DELAY", raising=False)

    assert JobSpyAdapter().preflight({})["request_delay_seconds"] == 1.0
    assert JobSpyAdapter().preflight({"request_delay_seconds": 2})["request_delay_seconds"] == 2


def test_jobspy_counts_429_refusals_per_attempt(monkeypatch):
    from engine.adapters import jobspy_adapter as module

    monkeypatch.setattr(module.time, "sleep", lambda _s: None)
    _scripted_jobspy(
        monkeypatch,
        [
            (pd.DataFrame(), [("LinkedIn", "429 Too Many Requests")]),
            (pd.DataFrame(), [("LinkedIn", "429 Too Many Requests")]),
        ],
    )
    adapter = JobSpyAdapter()
    adapter.scrape(
        {"keywords": "writer", "limit": 5, "sites": ["linkedin", "glassdoor"]},
        {
            "sites": ["linkedin", "glassdoor"],
            "fetch_descriptions": False,
            "request_delay_seconds": 0,
            "rate_limit_backoff_seconds": 1,
            "rate_limit_retries": 1,
        },
    )
    assert adapter.drain_refusals() == {"linkedin": 2}
    assert adapter.drain_refusals() == {}


def test_jobdrop_captures_429_refusals_and_issues(monkeypatch):
    import logging
    import sys
    import types

    from engine.adapters.jobdrop_adapter import JobDropAdapter

    def fake_scrape(**kwargs):
        logging.getLogger("Jobdrop:LinkedIn").error("too many 429 error responses")
        return pd.DataFrame()

    fake_mod = types.ModuleType("jobdrop")
    fake_mod.scrape_jobs = fake_scrape
    monkeypatch.setitem(sys.modules, "jobdrop", fake_mod)

    adapter = JobDropAdapter()
    adapter.scrape(
        {"keywords": "writer", "limit": 5, "sites": ["linkedin"]},
        {"sites": ["linkedin"], "fetch_descriptions": False},
    )
    assert adapter.drain_refusals() == {"linkedin": 1}
    issues = adapter.drain_issues()
    assert issues and issues[0]["target"] == "linkedin"
    assert "429" in issues[0]["reason"]
