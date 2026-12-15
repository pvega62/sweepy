"""Remember ATS tenants that answered "not found", so no sweep re-probes them.

A sweep probes hundreds of boards, and most of the ones that miss are not broken:
the slug is stale, the employer moved ATS, or the guess was simply wrong. Probing
them again next sweep costs the same requests and returns the same nothing.
Measured 2026-12-08: 120 of 620 Greenhouse boards answered 404, and every one of
them was probed again on the next run.

This module is the single registry for that knowledge. Two callers share it:

* :mod:`engine.board_discovery` records a probe miss;
* :mod:`engine.discovery` subtracts the recorded tenants from a board list before
  a sweep probes it.

Almost nothing belongs here. A tenant is recorded only when the board answered
"not found", never when it timed out, answered 403, or hit a rate limit: those
tell you nothing about whether the board exists, and recording them would quietly
delete live employers for a week.
"""

from __future__ import annotations

import json
import logging
import os
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, Optional, Set

log = logging.getLogger("sweepy.engine.board_health")

DEFAULT_TTL_DAYS = 7
DEFAULT_DATA_DIR = Path(__file__).resolve().parent.parent / "data" / "sources"

# Reasons that justify a rest. A refusal is not evidence of a missing board.
_DEAD_REASONS = ("404", "not found", "gone", "410")


def _data_root(data_dir: Optional[Path] = None) -> Path:
    return Path(data_dir) if data_dir is not None else DEFAULT_DATA_DIR


def registry_path(platform: str, data_dir: Optional[Path] = None) -> Path:
    """Path of one platform's dead-tenant file."""
    return _data_root(data_dir) / f"{platform}_dead.txt"


def _parse_line(line: str) -> tuple:
    """Split ``slug  # 404 2026-12-08`` into ``(slug, reason, date)``."""
    value, _, note = line.partition("#")
    slug = value.strip()
    if not slug:
        return "", "", ""
    fields = note.split()
    reason = " ".join(field for field in fields if not _is_date(field)).strip()
    date = next((field for field in fields if _is_date(field)), "")
    return slug, reason, date


def _is_date(text: str) -> bool:
    try:
        datetime.strptime(text, "%Y-%m-%d")
        return True
    except (TypeError, ValueError):
        return False


def _fresh(date_text: str, today: datetime, ttl_days: int) -> bool:
    """True when the entry was recorded inside the TTL.

    An entry with no readable date is treated as stale, so a hand-edited line
    never hides an employer forever.
    """
    if not date_text:
        return False
    try:
        recorded = datetime.strptime(date_text, "%Y-%m-%d")
    except ValueError:
        return False
    return (today - recorded) < timedelta(days=max(0, int(ttl_days)))


def load_dead(
    platform: str,
    data_dir: Optional[Path] = None,
    *,
    ttl_days: int = DEFAULT_TTL_DAYS,
    recheck: bool = False,
) -> Set[str]:
    """Tenants still inside the TTL. ``recheck`` returns an empty set.

    An unreadable file logs at DEBUG and behaves as empty, because a registry
    problem must never stop a sweep from probing real boards.
    """
    if recheck:
        return set()
    path = registry_path(platform, data_dir)
    if not path.exists():
        return set()

    today = datetime.now()
    dead: Set[str] = set()
    try:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError as exc:
        log.debug("Could not read %s: %s", path, exc)
        return set()

    for line in lines:
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        slug, _reason, date_text = _parse_line(line)
        if slug and _fresh(date_text, today, ttl_days):
            dead.add(slug)
    return dead


def is_dead(platform: str, slug: str, *, ttl_days: int = DEFAULT_TTL_DAYS, data_dir=None) -> bool:
    """True when ``slug`` is recorded as dead for ``platform`` and still fresh."""
    return str(slug) in load_dead(platform, data_dir, ttl_days=ttl_days)


def mark_dead(
    platform: str,
    slug: str,
    reason: str = "",
    data_dir: Optional[Path] = None,
    *,
    force: bool = False,
) -> bool:
    """Record one tenant as dead. Returns True when the file changed.

    ``reason`` is only a note for the human reading the file; it does not change
    the behaviour other than through :func:`record_failure`. A refusal is never
    written unless ``force`` is set, so a timeout cannot silently retire a board.
    """
    platform = str(platform or "").strip().lower()
    clean = str(slug or "").strip()
    if not platform or not clean:
        return False
    text = str(reason or "").strip()
    if text and not force and not any(token in text.lower() for token in _DEAD_REASONS):
        log.debug("Not recording %s:%s as dead (%s)", platform, clean, text)
        return False

    path = registry_path(platform, data_dir)
    today = datetime.now().strftime("%Y-%m-%d")
    note = " ".join(part for part in (text, today) if part)
    line = f"{clean}  # {note}" if note else clean

    existing = []
    if path.exists():
        try:
            existing = path.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            existing = []

    for current in existing:
        current_slug, _r, _d = _parse_line(current.strip())
        if current_slug.casefold() == clean.casefold():
            return False

    if not existing:
        existing = [
            f"# Auto-recorded {platform} tenants that answered not-found.",
            "# One tenant per line: '<tenant>  # <reason> <YYYY-MM-DD>'.",
            "# A sweep skips these for 7 days; --recheck-boards ignores the file.",
        ]

    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".tmp.txt")
        tmp.write_text("\n".join(existing + [line]) + "\n", encoding="utf-8")
        os.replace(tmp, path)
    except OSError as exc:
        log.warning("Could not record %s:%s as dead: %s", platform, clean, exc)
        return False
    return True


def record_failure(platform: str, slug: str, reason: str, data_dir=None) -> bool:
    """Record a failure only when its reason proves the board is gone."""
    return mark_dead(platform, slug, reason, data_dir)


def prune_expired(
    platform: str, data_dir: Optional[Path] = None, *, ttl_days: int = DEFAULT_TTL_DAYS
) -> int:
    """Drop entries older than the TTL and return how many were removed."""
    path = registry_path(platform, data_dir)
    if not path.exists():
        return 0
    try:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return 0

    today = datetime.now()
    kept = []
    removed = 0
    for line in lines:
        if not line.strip() or line.lstrip().startswith("#"):
            kept.append(line)
            continue
        slug, _reason, date_text = _parse_line(line)
        if slug and _fresh(date_text, today, ttl_days):
            kept.append(line)
        else:
            removed += 1
    if not removed:
        return 0
    try:
        tmp = path.with_suffix(".tmp.txt")
        tmp.write_text("\n".join(kept) + "\n", encoding="utf-8")
        os.replace(tmp, path)
    except OSError as exc:
        log.warning("Could not prune %s: %s", path, exc)
        return 0
    return removed


def describe(platforms, data_dir: Optional[Path] = None, *, ttl_days: int = DEFAULT_TTL_DAYS):
    """One line per platform with a non-empty registry, for reporting."""
    lines = []
    for platform in platforms:
        count = len(load_dead(platform, data_dir, ttl_days=ttl_days))
        if count:
            lines.append(f"{platform}: {count} tenant(s) skipped (recorded dead)")
    return lines


# ---------------------------------------------------------------------------
# Learned routing yields
# ---------------------------------------------------------------------------

MAX_YIELD_HISTORY = 5


def yields_path(data_dir: Optional[Path] = None) -> Path:
    """Path of the per-board engine yield history file."""
    return _data_root(data_dir) / "routing_yields.json"


def _read_yield_store(path: Path) -> dict:
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8", errors="replace"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError) as exc:
        log.debug("Could not read %s: %s", path, exc)
        return {}


def load_board_yields(
    data_dir: Optional[Path] = None,
    *,
    ttl_days: int = DEFAULT_TTL_DAYS,
) -> Dict[str, Dict[str, float]]:
    """Average rows per title each engine delivered per board inside the TTL."""
    raw = _read_yield_store(yields_path(data_dir))
    today = datetime.now()
    averages: Dict[str, Dict[str, float]] = {}
    for board, engines in raw.items():
        if not isinstance(engines, dict):
            continue
        board_key = str(board).strip().lower()
        if not board_key:
            continue
        board_avg: Dict[str, float] = {}
        for engine, entry in engines.items():
            if not isinstance(entry, dict):
                continue
            if not _fresh(str(entry.get("updated") or ""), today, ttl_days):
                continue
            history = [
                float(value)
                for value in (entry.get("history") or [])
                if isinstance(value, (int, float))
            ]
            if history:
                board_avg[str(engine).strip().lower()] = sum(history) / len(history)
        if board_avg:
            averages[board_key] = board_avg
    return averages


def record_board_yields(
    yields: Dict[str, Dict[str, float]],
    *,
    data_dir: Optional[Path] = None,
    max_history: int = MAX_YIELD_HISTORY,
) -> bool:
    """Append this sweep's rows-per-title observations to the yield history."""
    if not yields:
        return False
    path = yields_path(data_dir)
    store = _read_yield_store(path)
    stamp = datetime.now().strftime("%Y-%m-%d")
    changed = False

    for board, engines in yields.items():
        if not isinstance(engines, dict):
            continue
        board_key = str(board).strip().lower()
        if not board_key:
            continue
        board_entry = store.setdefault(board_key, {})
        for engine, value in engines.items():
            engine_key = str(engine).strip().lower()
            if not engine_key:
                continue
            try:
                rate = max(0.0, round(float(value), 3))
            except (TypeError, ValueError):
                continue
            rec = board_entry.get(engine_key)
            history = list(rec.get("history") or []) if isinstance(rec, dict) else []
            history.append(rate)
            board_entry[engine_key] = {
                "history": history[-max(1, int(max_history)):],
                "updated": stamp,
            }
            changed = True

    if not changed:
        return False
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".tmp.json")
        tmp.write_text(json.dumps(store, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        os.replace(tmp, path)
        return True
    except OSError as exc:
        log.warning("Could not write %s: %s", path, exc)
        return False
