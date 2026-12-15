"""What a sweep writes to the log, and what the closing block tells the user.

The rules: a refused request stays at INFO, a breaker trip stays at DEBUG and
shows up only inside Coverage gaps, and every sweep names the file that holds
the detail.
"""

import asyncio
import json
import logging
import os
import re
from pathlib import Path

import server
from engine.logging import (
    IssueCounter,
    count_issues,
    current_log_path,
    enable_debug_logging,
    get_log_file,
    issue_summary,
    log_hint_for_user,
    prune_logs,
    recent_log_lines,
)


def _cleanup_file_handlers():
    root = logging.getLogger("sweepy")
    for handler in list(root.handlers):
        if isinstance(handler, logging.FileHandler):
            root.removeHandler(handler)
            handler.close()


def test_get_log_file_defaults_to_logs_dir():
    path = get_log_file()
    assert re.fullmatch(r"sweepy_\d{8}_\d{6}_\d{6}\.log", os.path.basename(path))


def test_sync_silences_package_stream_handler_but_not_root_capture():
    from engine.logging import sync_third_party_console_handlers

    root = logging.getLogger()
    capture = logging.StreamHandler()
    capture.setLevel(logging.NOTSET)
    unique = logging.StreamHandler()
    unique.setLevel(logging.INFO)
    root.addHandler(capture)
    board = logging.getLogger("JobSpy:SharedBoard")
    board.addHandler(capture)
    board.addHandler(unique)
    try:
        sync_third_party_console_handlers("grouped")

        assert capture.level == logging.NOTSET
        assert unique.level > logging.CRITICAL
    finally:
        board.removeHandler(capture)
        board.removeHandler(unique)
        root.removeHandler(capture)


def test_enable_debug_logging_writes_and_reads(tmp_path):
    try:
        log_file = enable_debug_logging(str(tmp_path))
        assert enable_debug_logging(str(tmp_path)) == log_file
        assert os.path.exists(log_file)

        logging.getLogger("sweepy").debug("debug marker")
        lines = recent_log_lines(str(tmp_path))
        assert any("debug marker" in line for line in lines)
    finally:
        _cleanup_file_handlers()


def test_enable_debug_logging_uses_separate_files_across_runs(tmp_path):
    try:
        first_log = enable_debug_logging(str(tmp_path))
        logging.getLogger("sweepy").debug("first run marker")
        _cleanup_file_handlers()

        second_log = enable_debug_logging(str(tmp_path))
        logging.getLogger("sweepy").debug("second run marker")

        assert first_log != second_log
        assert "first run marker" in Path(first_log).read_text(encoding="utf-8")
        assert "second run marker" in Path(second_log).read_text(encoding="utf-8")
        assert any("second run marker" in line for line in recent_log_lines(str(tmp_path)))
    finally:
        _cleanup_file_handlers()


def test_recent_log_lines_prefers_the_newest_name_on_equal_mtimes(tmp_path):
    older = tmp_path / "sweepy_20260101_000000_000000.log"
    newer = tmp_path / "sweepy_20260101_000001_000000.log"
    older.write_text("old\n", encoding="utf-8")
    newer.write_text("new\n", encoding="utf-8")
    stamp = 1_800_000_000
    os.utime(older, (stamp, stamp))
    os.utime(newer, (stamp, stamp))

    assert recent_log_lines(str(tmp_path)) == ["new\n"]


def test_recent_log_lines_missing_file_returns_empty(tmp_path):
    assert recent_log_lines(str(tmp_path)) == []


def test_enable_debug_logging_replaces_a_handler_from_another_directory(tmp_path):
    first = tmp_path / "first"
    second = tmp_path / "second"
    try:
        enable_debug_logging(str(first))
        enable_debug_logging(str(second))

        path = current_log_path()
        assert os.path.dirname(path) == os.path.abspath(str(second))
    finally:
        _cleanup_file_handlers()


def test_log_hint_names_the_active_file(tmp_path):
    try:
        path = enable_debug_logging(str(tmp_path))

        assert current_log_path() == os.path.abspath(path)
        assert log_hint_for_user() == f"Log: {os.path.abspath(path)} (DEBUG detail)"
    finally:
        _cleanup_file_handlers()


def test_log_hint_asks_for_debug_when_logging_is_off():
    _cleanup_file_handlers()

    assert current_log_path() is None
    assert "Run again with --debug" in log_hint_for_user()


def test_prune_logs_keeps_the_newest_files(tmp_path):
    for index in range(6):
        (tmp_path / f"sweepy_2026120{index}_000000_000000.log").write_text(
            "x", encoding="utf-8"
        )

    removed = prune_logs(keep=4, log_dir=str(tmp_path))

    remaining = sorted(name for name in os.listdir(tmp_path) if name.endswith(".log"))
    assert removed == 2
    assert len(remaining) == 4
    assert remaining[0].startswith("sweepy_20261202")


def test_rejection_helper_logs_at_info(caplog):
    caplog.set_level(logging.DEBUG, logger="sweepy")

    server._note_rejection(FileNotFoundError("profile is gone"))

    levels = [record.levelno for record in caplog.records]
    assert levels == [logging.INFO]
    assert "profile is gone" in caplog.text


def test_a_missing_profile_is_not_a_warning(tmp_path, caplog):
    caplog.set_level(logging.DEBUG, logger="sweepy")
    missing = tmp_path / "gone.yaml"

    data = json.loads(asyncio.run(server.run_sweep(profile_path=str(missing))))

    assert data["status"] == "error"
    assert not [r for r in caplog.records if r.levelno >= logging.WARNING]


def test_issue_counter_separates_warnings_from_errors():
    counter = IssueCounter()
    log = logging.getLogger("sweepy.test.counter")
    for level in (logging.WARNING, logging.WARNING, logging.ERROR):
        counter.emit(log.makeRecord("sweepy", level, __file__, 1, "trouble", None, None))

    assert counter.warnings == 2
    assert counter.errors == 1


def test_issue_summary_reads_back_the_tally():
    log = logging.getLogger("sweepy")
    with count_issues() as counter:
        log.warning("one")
        log.warning("two")
        assert issue_summary() == "2 warnings logged; the sweep finished"
    assert counter.warnings == 2
    assert issue_summary() == ""


def test_issue_summary_says_where_the_traceback_lives():
    log = logging.getLogger("sweepy")
    with count_issues():
        log.error("it broke")
        assert issue_summary() == "1 error logged; see the log for the traceback"


def test_issue_summary_is_quiet_without_a_sweep():
    assert issue_summary() == ""
