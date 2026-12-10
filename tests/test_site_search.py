"""Tests for the opt-in site: search layer, its cadence, cache, and meter."""

import json

import pytest

import engine.secrets as secrets
import engine.site_search as site_search


@pytest.fixture(autouse=True)
def _isolated(tmp_path, monkeypatch):
    monkeypatch.setenv("APPDATA", str(tmp_path))
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.chdir(tmp_path)
    for name in secrets.ENV_VARS:
        monkeypatch.delenv(name, raising=False)
    yield tmp_path


def test_build_query_quotes_the_title_and_location():
    assert site_search.build_query("Technical Writer", "boards.greenhouse.io") == (
        'site:boards.greenhouse.io "Technical Writer"'
    )
    assert site_search.build_query("UX Writer", "jobs.lever.co", "New York, NY") == (
        'site:jobs.lever.co "UX Writer" "New York, NY"'
    )


def test_every_sweep_cadence_queries_all_hosts():
    hosts = ["a", "b", "c", "d", "e", "f", "g"]
    for index in range(3):
        assert site_search.plan_hosts(hosts, "every_sweep", 7, index) == hosts


def test_weekly_cadence_covers_every_host_in_seven_runs():
    hosts = ["a", "b", "c", "d", "e", "f", "g"]
    seen = set()
    for index in range(7):
        seen.update(site_search.plan_hosts(hosts, "weekly", 7, index))
    assert seen == set(hosts)


def test_custom_cadence_honours_the_user_interval():
    hosts = ["a", "b", "c", "d"]
    day0 = site_search.plan_hosts(hosts, "custom", 2, 0)
    day1 = site_search.plan_hosts(hosts, "custom", 2, 1)
    assert set(day0) | set(day1) == set(hosts)
    assert not set(day0) & set(day1)


def test_a_cadence_never_returns_an_empty_plan():
    assert site_search.plan_hosts(["a"], "weekly", 7, 3) == ["a"]


def test_search_returns_nothing_without_a_key():
    assert site_search.search("Technical Writer", "boards.greenhouse.io") == []


def test_search_uses_the_key_and_parses_results(monkeypatch):
    payload = json.dumps(
        {"web": {"results": [{"url": "https://boards.greenhouse.io/acme/jobs/1",
                              "title": "Technical Writer", "description": "Remote"}]}}
    ).encode()
    seen = {}

    def fake_get(url, headers, timeout, body=None):
        seen["auth"] = headers.get("X-Subscription-Token")
        seen["url"] = url
        return 200, payload

    monkeypatch.setattr(site_search, "_http_get", fake_get)
    meter = site_search.QueryMeter()

    rows = site_search.search(
        "Technical Writer", "boards.greenhouse.io", meter=meter, key="BSA_key_1234"
    )

    assert rows[0]["url"].endswith("/jobs/1")
    assert seen["auth"] == "BSA_key_1234"
    assert "site%3Aboards.greenhouse.io" in seen["url"]
    assert meter.spent == 1


def test_query_cached_second_run_spends_nothing(monkeypatch):
    calls = []

    def fake_get(url, headers, timeout, body=None):
        calls.append(url)
        return 200, json.dumps({"web": {"results": [{"url": "https://x/1", "title": "T"}]}}).encode()

    monkeypatch.setattr(site_search, "_http_get", fake_get)
    meter = site_search.QueryMeter()

    site_search.search("T", "boards.greenhouse.io", meter=meter, key="BSA_k")
    site_search.search("T", "boards.greenhouse.io", meter=meter, key="BSA_k")

    assert len(calls) == 1
    assert meter.spent == 1
    assert meter.cached == 1


def test_an_expired_cache_entry_is_refetched(monkeypatch):
    calls = []

    def fake_get(url, headers, timeout, body=None):
        calls.append(url)
        return 200, json.dumps({"web": {"results": [{"url": "https://x/1", "title": "T"}]}}).encode()

    monkeypatch.setattr(site_search, "_http_get", fake_get)

    site_search.search("T", "boards.greenhouse.io", key="k", cache_hours=0)
    site_search.search("T", "boards.greenhouse.io", key="k", cache_hours=0)

    assert len(calls) == 2


def test_a_refusal_returns_nothing_and_does_not_raise(monkeypatch):
    monkeypatch.setattr(site_search, "_http_get", lambda *a, **k: (429, b""))
    assert site_search.search("T", "boards.greenhouse.io", key="k") == []


def test_meter_counts_only_real_calls(monkeypatch):
    monkeypatch.setattr(
        site_search, "_http_get",
        lambda *a, **k: (200, json.dumps({"web": {"results": [{"url": "https://x/1"}]}}).encode()),
    )
    meter = site_search.QueryMeter()

    site_search.search("A", "h1", meter=meter, key="k")
    site_search.search("A", "h1", meter=meter, key="k")
    site_search.search("B", "h1", meter=meter, key="k")

    assert meter.spent == 2
    assert meter.cached == 1


def test_run_search_reports_a_capped_pass(monkeypatch):
    monkeypatch.setattr(
        site_search, "search", lambda title, host, location="", **kwargs: [
            {"url": f"https://x/{host}/{title}"}
        ]
    )

    postings, note = site_search.run_search(
        ["A", "B"], cadence="every_sweep", queries_per_sweep=3, hosts=["h1", "h2"], key="k"
    )

    assert len(postings) == 3
    assert "capped" in note
    assert "1 pair(s) skipped" in note


def test_run_search_never_calls_the_provider_without_a_cadence_target():
    postings, note = site_search.run_search([], cadence="weekly", hosts=[])
    assert postings == []
    assert "nothing to query" in note


def test_tavily_payload_is_parsed(monkeypatch):
    monkeypatch.setattr(
        site_search, "_http_get",
        lambda *a, **k: (200, json.dumps({"results": [{"url": "https://y/1", "title": "T",
                                                       "content": "snippet"}]}).encode()),
    )
    rows = site_search.search("T", "jobs.lever.co", provider="tavily", key="k")
    assert rows[0]["snippet"] == "snippet"


def test_the_rotation_position_survives_the_process(tmp_path):
    """The cadence rotates hosts across sweeps, so the step has to be remembered."""
    state = tmp_path / "rotation.json"

    assert site_search.next_sweep_index("alex", state) == 0
    assert site_search.next_sweep_index("alex", state) == 1
    assert site_search.next_sweep_index("alex", state) == 2
    # A second profile keeps its own position.
    assert site_search.next_sweep_index("sam", state) == 0


def test_a_corrupt_rotation_file_starts_over_instead_of_failing(tmp_path):
    state = tmp_path / "rotation.json"
    state.write_text("{not json", encoding="utf-8")

    assert site_search.next_sweep_index("alex", state) == 0


def test_a_searxng_profile_takes_its_credential_from_the_base_url(monkeypatch):
    """SearXNG needs no key, so the wizard writes the URL into the profile."""
    from engine import secrets

    monkeypatch.setattr(secrets, "load_secret", lambda: None)
    monkeypatch.delenv("SWEEPY_SEARXNG_URL", raising=False)

    provider, credential = site_search.resolve_credentials(
        {"provider": "searxng", "base_url": "https://searx.example.com"}
    )

    assert provider == "searxng"
    assert credential == "https://searx.example.com"
    assert site_search.provider_ready({"provider": "searxng", "base_url": "https://searx.example.com"})


def test_a_searxng_profile_with_no_url_is_not_ready(monkeypatch):
    from engine import secrets

    monkeypatch.setattr(secrets, "load_secret", lambda: None)
    monkeypatch.delenv("SWEEPY_SEARXNG_URL", raising=False)

    assert site_search.resolve_credentials({"provider": "searxng"}) == ("searxng", "")
    assert site_search.provider_ready({"provider": "searxng"}) is False


def test_a_keyed_provider_outside_searxng_reads_the_secret_store(monkeypatch):
    from engine import secrets

    monkeypatch.setattr(secrets, "load_secret", lambda: "TVLY_key")

    assert site_search.resolve_credentials({"provider": "tavily"}) == ("tavily", "TVLY_key")
    # No settings at all is a catalog read: the stored key is the answer.
    assert site_search.provider_ready() is True


def test_run_search_calls_the_provider_the_settings_name(monkeypatch):
    """The chosen provider must reach the call, or a Tavily key is spent on Brave."""
    calls = []

    def fake_search(title, host, location="", **kwargs):
        calls.append(kwargs.get("provider"))
        return []

    monkeypatch.setattr(site_search, "search", fake_search)

    site_search.run_search(
        ["Writer"], hosts=["boards.greenhouse.io"],
        settings={"provider": "searxng", "base_url": "https://searx.example.com"},
    )

    assert calls == ["searxng"]


def test_run_search_says_so_when_the_provider_has_no_credential(monkeypatch):
    from engine import secrets

    monkeypatch.setattr(secrets, "load_secret", lambda: None)

    postings, note = site_search.run_search(["Writer"], hosts=["h1"], settings={"provider": "brave"})

    assert postings == []
    assert "no credential for brave" in note
