import swee


def test_a_throttled_board_is_topped_up_even_after_it_returned_rows(monkeypatch):
    """The 2026-12-11 A/B: JobSpy kept 20 LinkedIn rows under a 429 while JobDrop
    reached 223 from the same board. Zero-row escalation ignored it and three
    roles fell out of the report."""
    calls = []
    monkeypatch.setattr(
        swee, "top_up_board", lambda *args, **kwargs: (calls.append(args[:2]) or ([], {}))
    )
    runtime = {
        "engines": {
            "jobspy": {"sites": ["linkedin", "glassdoor"]},
            "jobdrop": {"sites": ["indeed"]},
        },
        "enabled": ["jobspy", "jobdrop"],
        "routing": {
            "enabled": True,
            "before": {"jobspy": ["linkedin", "glassdoor"], "jobdrop": ["linkedin", "indeed"]},
        },
    }
    swee._top_up_short_boards(
        [],
        {},
        {"linkedin": 20, "glassdoor": 187, "indeed": 188},
        runtime,
        titles=["Technical Writer"],
        query_titles=["Technical Writer"],
        location="New York, NY",
        remote_only=False,
        include_hybrid=True,
        min_salary=0,
        country="US",
        cache=None,
        circuit=None,
        deduplicate=True,
        salary_from_description=False,
        log_fn=lambda *args, **kwargs: None,
        throttled={"linkedin"},
    )
    assert calls == [("jobdrop", "linkedin")]


def test_top_up_board_bounds_timeout_at_30_seconds(monkeypatch):
    from engine import discovery

    seen_timeouts = []

    def fake_scrape_all_sync(*args, **kwargs):
        seen_timeouts.append(kwargs.get("timeout_per_source"))
        return discovery.pd.DataFrame(), []

    monkeypatch.setattr(discovery, "scrape_all_sync", fake_scrape_all_sync)
    runtime = {
        "engines": {"jobdrop": {"sites": ["linkedin"]}},
        "orchestrator": {"timeout_per_source_seconds": 180},
        "cache": {"enabled": False},
        "routing": {"enabled": True},
    }
    discovery.top_up_board(
        "jobdrop",
        "linkedin",
        ["Technical Writer", "UX Writer"],
        runtime=runtime,
        limit_titles=2,
    )
    assert seen_timeouts == [30.0, 30.0]


def test_top_up_skips_sibling_that_already_refused_the_board(monkeypatch):
    calls = []
    monkeypatch.setattr(
        swee, "top_up_board", lambda *args, **kwargs: (calls.append(args[:2]) or ([], {}))
    )
    runtime = {
        "engines": {
            "jobspy": {"sites": ["linkedin"]},
            "jobdrop": {"sites": ["indeed"]},
        },
        "enabled": ["jobspy", "jobdrop"],
        "routing": {
            "enabled": True,
            "before": {"jobspy": ["linkedin"], "jobdrop": ["linkedin", "indeed"]},
        },
    }
    swee._top_up_short_boards(
        [],
        {},
        {"linkedin": 20, "indeed": 188},
        runtime,
        titles=["Technical Writer"],
        query_titles=["Technical Writer"],
        location="New York, NY",
        remote_only=False,
        include_hybrid=True,
        min_salary=0,
        country="US",
        cache=None,
        circuit=None,
        deduplicate=True,
        salary_from_description=False,
        log_fn=lambda *args, **kwargs: None,
        throttled={"linkedin"},
        refused_pairs={("jobdrop", "linkedin")},
    )
    assert calls == []
