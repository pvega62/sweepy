"""Tests for the shared dead-tenant registry."""

from datetime import datetime, timedelta

import engine.board_health as health


def _today() -> str:
    return datetime.now().strftime("%Y-%m-%d")


def _days_ago(days: int) -> str:
    return (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d")


def test_mark_then_load_round_trip(tmp_path):
    assert health.mark_dead("greenhouse", "1password", "404", tmp_path) is True
    assert health.load_dead("greenhouse", tmp_path) == {"1password"}


def test_an_entry_inside_the_ttl_is_skipped(tmp_path):
    (tmp_path / "greenhouse_dead.txt").write_text(
        f"stale  # 404 {_days_ago(2)}\n", encoding="utf-8"
    )
    assert health.load_dead("greenhouse", tmp_path, ttl_days=7) == {"stale"}


def test_an_entry_past_the_ttl_is_probed_again(tmp_path):
    (tmp_path / "greenhouse_dead.txt").write_text(
        f"old  # 404 {_days_ago(8)}\n", encoding="utf-8"
    )
    assert health.load_dead("greenhouse", tmp_path, ttl_days=7) == set()


def test_recheck_ignores_the_registry(tmp_path):
    (tmp_path / "greenhouse_dead.txt").write_text(
        f"stale  # 404 {_today()}\n", encoding="utf-8"
    )
    assert health.load_dead("greenhouse", tmp_path, recheck=True) == set()


def test_a_refusal_is_not_recorded_as_dead(tmp_path):
    # A 403 or a timeout proves nothing about whether the board exists; recording
    # it would hide a live employer for a week.
    assert health.mark_dead("greenhouse", "acme", "403 Forbidden", tmp_path) is False
    assert health.mark_dead("greenhouse", "acme", "timed out", tmp_path) is False
    assert not (tmp_path / "greenhouse_dead.txt").exists()


def test_a_not_found_is_recorded(tmp_path):
    assert health.mark_dead("lever", "oldco", "board not found (404)", tmp_path) is True
    assert health.mark_dead("lever", "gone", "410 Gone", tmp_path) is True
    assert health.load_dead("lever", tmp_path) == {"oldco", "gone"}


def test_a_second_mark_for_the_same_tenant_changes_nothing(tmp_path):
    health.mark_dead("ashby", "modal", "404", tmp_path)
    before = (tmp_path / "ashby_dead.txt").read_text(encoding="utf-8")
    assert health.mark_dead("ashby", "modal", "404", tmp_path) is False
    assert (tmp_path / "ashby_dead.txt").read_text(encoding="utf-8") == before


def test_the_file_stays_human_readable(tmp_path):
    health.mark_dead("greenhouse", "1password", "404", tmp_path)
    text = (tmp_path / "greenhouse_dead.txt").read_text(encoding="utf-8")
    assert text.startswith("# Auto-recorded greenhouse")
    assert "1password  # 404" in text


def test_an_unreadable_registry_behaves_as_empty(tmp_path, monkeypatch):
    path = tmp_path / "greenhouse_dead.txt"
    path.write_text(f"stale  # 404 {_today()}\n", encoding="utf-8")

    def _boom(self, encoding=None, errors=None):
        raise OSError("locked")

    monkeypatch.setattr(type(path), "read_text", _boom)
    assert health.load_dead("greenhouse", tmp_path) == set()


def test_an_entry_without_a_date_is_stale(tmp_path):
    (tmp_path / "greenhouse_dead.txt").write_text("nodate  # 404\n", encoding="utf-8")
    assert health.load_dead("greenhouse", tmp_path) == set()


def test_prune_expired_drops_only_old_lines(tmp_path):
    path = tmp_path / "lever_dead.txt"
    path.write_text(
        f"# header\nfresh  # 404 {_days_ago(1)}\nold  # 404 {_days_ago(30)}\n",
        encoding="utf-8",
    )

    removed = health.prune_expired("lever", tmp_path, ttl_days=7)

    assert removed == 1
    text = path.read_text(encoding="utf-8")
    assert "fresh" in text
    assert "old" not in text
    assert "# header" in text


def test_describe_reports_only_non_empty_platforms(tmp_path):
    health.mark_dead("greenhouse", "one", "404", tmp_path)
    lines = health.describe(["greenhouse", "lever"], tmp_path)
    assert len(lines) == 1
    assert "greenhouse" in lines[0]
