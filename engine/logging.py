from __future__ import annotations

import contextlib
import logging
import logging.handlers
import os
import threading
from datetime import datetime
from typing import Optional

# The application directory is the repo root (one level above engine/).
_DEFAULT_LOG_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "logs")
_LOG_FILE_PREFIX = "sweepy_"
_THIRD_PARTY_PREFIXES = ("JobSpy:", "Jobdrop:", "jobdrop")
_SUPPRESSED_LEVEL = logging.CRITICAL + 1
_CONSOLE_MODE = "grouped"

LOG_FORMAT = "%(asctime)s %(levelname)s %(name)s: %(message)s"


def set_console_mode(mode: str) -> None:
    """Remember the active console mode and sync third-party library loggers."""
    global _CONSOLE_MODE
    _CONSOLE_MODE = mode
    sync_third_party_console_handlers(mode)


def sync_third_party_console_handlers(mode: Optional[str] = None) -> None:
    """Silence JobSpy/JobDrop stderr stream handlers unless console mode is verbose.

    Those libraries attach their own ``StreamHandler(<stderr>)`` with
    ``propagate=False``, so changing ``sweepy``'s logger never quieted them.
    Custom non-stream handlers (used to detect 429 refusals) are left untouched,
    and so are handlers shared with the root logger (such as pytest's capture
    handler).
    """
    active = mode or _CONSOLE_MODE
    target_level = logging.INFO if active == "verbose" else _SUPPRESSED_LEVEL
    root_handler_ids = {id(handler) for handler in logging.root.handlers}
    for name, logger in list(logging.root.manager.loggerDict.items()):
        if not isinstance(logger, logging.Logger):
            continue
        if not name.startswith(_THIRD_PARTY_PREFIXES):
            continue
        for handler in logger.handlers:
            if id(handler) in root_handler_ids:
                continue
            if isinstance(handler, logging.StreamHandler) and not isinstance(
                handler, logging.FileHandler
            ):
                handler.setLevel(target_level)


def default_log_dir() -> str:
    return os.environ.get("SWEEPY_LOG_DIR") or _DEFAULT_LOG_DIR


def get_log_file(log_dir: Optional[str] = None) -> str:
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    return os.path.join(log_dir or default_log_dir(), f"{_LOG_FILE_PREFIX}{timestamp}.log")


def enable_debug_logging(log_dir: Optional[str] = None) -> str:
    """Attach a rotating file handler to the ``sweepy`` logger at DEBUG level.

    Idempotent for each log directory. Returns the resolved log file path.
    """
    root = logging.getLogger("sweepy")
    log_directory = os.path.abspath(log_dir or default_log_dir())

    for handler in list(root.handlers):
        if not isinstance(handler, logging.FileHandler):
            continue
        handler_path = os.path.abspath(getattr(handler, "baseFilename", ""))
        handler_name = os.path.basename(handler_path)
        if not (handler_name.startswith(_LOG_FILE_PREFIX) and handler_name.endswith(".log")):
            continue
        if os.path.dirname(handler_path) == log_directory:
            root.setLevel(logging.DEBUG)
            return handler_path
        # A stale sweepy handler from another directory would keep collecting
        # this process's log lines. Keep exactly one.
        root.removeHandler(handler)
        handler.close()

    log_file = os.path.abspath(get_log_file(log_directory))
    os.makedirs(os.path.dirname(log_file), exist_ok=True)
    handler = logging.handlers.RotatingFileHandler(
        log_file, maxBytes=1_000_000, backupCount=3, encoding="utf-8"
    )
    handler.setFormatter(logging.Formatter(LOG_FORMAT))
    root.addHandler(handler)
    root.setLevel(logging.DEBUG)
    return log_file


def recent_log_lines(log_dir: Optional[str] = None, lines: int = 50) -> list:
    """Return trailing entries from the newest debug log ([] when absent)."""
    directory = log_dir or default_log_dir()
    if not os.path.isdir(directory):
        return []
    paths = [
        os.path.join(directory, name)
        for name in os.listdir(directory)
        if name == "sweepy.log" or (name.startswith(_LOG_FILE_PREFIX) and name.endswith(".log"))
    ]
    if not paths:
        return []
    # Log names embed a sortable timestamp, which breaks the ties Windows
    # file times produce when two handlers are created within one clock tick.
    path = max(paths, key=lambda p: (os.path.getmtime(p), os.path.basename(p)))
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        return f.readlines()[-lines:]


def prune_logs(keep: int = 40, log_dir: Optional[str] = None) -> int:
    """Delete the oldest ``sweepy_*.log`` files beyond ``keep``."""
    directory = log_dir or default_log_dir()
    if not os.path.isdir(directory):
        return 0
    paths = [
        os.path.join(directory, name)
        for name in os.listdir(directory)
        if name.startswith(_LOG_FILE_PREFIX) and name.endswith(".log")
    ]
    if len(paths) <= keep:
        return 0
    paths.sort(key=lambda p: (os.path.getmtime(p), os.path.basename(p)))
    removed = 0
    for path in paths[: len(paths) - keep]:
        try:
            os.remove(path)
            removed += 1
        except OSError:
            continue
    return removed


def current_log_path() -> Optional[str]:
    """Path of the debug file this process is writing, or ``None`` when logging is off."""
    for handler in logging.getLogger("sweepy").handlers:
        if not isinstance(handler, logging.FileHandler):
            continue
        path = os.path.abspath(getattr(handler, "baseFilename", ""))
        name = os.path.basename(path)
        if name.startswith(_LOG_FILE_PREFIX) and name.endswith(".log"):
            return path
    return None


def log_hint_for_user() -> str:
    """One closing line telling the user where the detail lives."""
    path = current_log_path()
    if path:
        return f"Log: {path} (DEBUG detail)"
    return (
        "No sweep log was written. Run again with --debug "
        "(or set SWEEPY_DEBUG=1) to capture per-source detail."
    )


class IssueCounter(logging.Handler):
    """Counts WARNING and ERROR records for the closing summary."""

    def __init__(self) -> None:
        super().__init__(level=logging.WARNING)
        self.warnings = 0
        self.errors = 0

    def emit(self, record: logging.LogRecord) -> None:
        if record.levelno >= logging.ERROR:
            self.errors += 1
        else:
            self.warnings += 1


_issues = threading.local()


@contextlib.contextmanager
def count_issues():
    """Collect a warning/error tally for the sweep running in this thread."""
    counter = IssueCounter()
    logger = logging.getLogger("sweepy")
    logger.addHandler(counter)
    previous = getattr(_issues, "counter", None)
    _issues.counter = counter
    try:
        yield counter
    finally:
        logger.removeHandler(counter)
        _issues.counter = previous


def issue_summary() -> str:
    """Describe the warnings and errors the current sweep logged, or ``""``."""
    counter = getattr(_issues, "counter", None)
    if counter is None or not (counter.warnings or counter.errors):
        return ""
    parts = []
    if counter.warnings:
        plural = "s" if counter.warnings != 1 else ""
        parts.append(f"{counter.warnings} warning{plural}")
    if counter.errors:
        plural = "s" if counter.errors != 1 else ""
        parts.append(f"{counter.errors} error{plural}")
    tail = "the sweep finished" if not counter.errors else "see the log for the traceback"
    return f"{' and '.join(parts)} logged; {tail}"
