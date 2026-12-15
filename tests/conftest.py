import os
import socket
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)


@pytest.fixture(autouse=True)
def isolated_state(tmp_path, monkeypatch):
    """Keep every test off the real cache and away from the user's last-profile pointer."""
    monkeypatch.setenv("SWEEPY_CACHE_PATH", str(tmp_path / "sweepy-cache.db"))
    monkeypatch.setenv("SWEEPY_HISTORY_PATH", str(tmp_path / "sweepy-history.db"))
    monkeypatch.setenv("SWEEPY_LOG_DIR", str(tmp_path / "logs"))
    monkeypatch.setenv("SWEEPY_RESOLVE_CACHE_DIR", str(tmp_path / "resolve-cache"))

    import engine.board_health as board_health
    import engine.config as config
    import engine.harvest as harvest
    import engine.sources as sources
    import tools.resolve_boards as resolve_boards

    monkeypatch.setattr(
        config, "_LAST_PROFILE_FILE", str(tmp_path / "profiles" / ".last_profile")
    )
    monkeypatch.setattr(board_health, "DEFAULT_DATA_DIR", tmp_path / "board-health")
    monkeypatch.setattr(harvest, "DEFAULT_DATA_DIR", tmp_path / "sources")
    monkeypatch.setattr(sources, "HARVESTED_DIR", str(tmp_path / "sources"))
    monkeypatch.setattr(resolve_boards, "DEFAULT_CACHE_DIR", tmp_path / "resolve-cache")


class LiveNetworkBlocked(BaseException):
    """Raised when a test reaches for the real web.

    Subclasses BaseException on purpose: the readers retry on ``Exception``, so a
    catchable guard would still cost three attempts per board instead of failing
    the test immediately.
    """


@pytest.fixture(autouse=True)
def no_live_network(monkeypatch):
    """Stop a missed stub from reading the real web.

    A reader that defaults on and falls back to a seed file turns an unstubbed
    test into minutes of socket time. This fails the test in milliseconds and
    names the host instead.
    """
    local = {"127.0.0.1", "::1", "localhost", "0.0.0.0", ""}
    real_connect = socket.socket.connect

    def guarded_connect(self, address, *args, **kwargs):
        host = address[0] if isinstance(address, tuple) else str(address)
        if host not in local:
            raise LiveNetworkBlocked(
                f"test opened a live connection to {host!r}; stub that reader"
            )
        return real_connect(self, address, *args, **kwargs)

    monkeypatch.setattr(socket.socket, "connect", guarded_connect)


@pytest.fixture(autouse=True)
def no_seeded_boards(monkeypatch):
    """Empty every seed list so discovery only reads what a test names.

    Each reader falls back to its harvested seed file when the profile names no
    tenants, so a test that stubs one reader would still scan the live boards of
    every other. An empty seed makes them inert; a test that wants a board
    stubs the loader itself, which wins over this fixture.
    """
    import engine.discovery as discovery

    empty = lambda *args, **kwargs: []  # noqa: E731
    for name in (
        "load_ashby_orgs",
        "load_builtin_categories",
        "load_greenhouse_boards",
        "load_lever_companies",
        "load_personio_tenants",
        "load_recruitee_tenants",
        "load_rippling_slugs",
        "load_smartrecruiters_slugs",
        "load_workable_slugs",
        "load_workday_boards",
    ):
        monkeypatch.setattr(discovery, name, empty)


def _repo_log_files():
    logs = os.path.join(ROOT, "logs")
    if not os.path.isdir(logs):
        return set()
    return {name for name in os.listdir(logs) if name.endswith(".log")}


def pytest_sessionstart(session):
    session._repo_logs = _repo_log_files()


def pytest_sessionfinish(session, exitstatus):
    leaked = sorted(_repo_log_files() - getattr(session, "_repo_logs", set()))
    if leaked:
        print("\nTESTS WROTE INTO THE REPO'S logs/: " + ", ".join(leaked))
        session.exitstatus = 1
