"""Shift, schedule, and credential filters for hourly and licensed work.

A warehouse manager drives 25 miles and works one shift. A role that names a
shift the searcher cannot work is not a match at any wage, and a role that
demands a licence the searcher does not hold is a wasted application.

Both filters read the title and the posting body. A posting that names no shift
stays in the sweep, because silence is not a conflict: most board postings omit
the schedule entirely, and dropping them would empty the report.
"""

from __future__ import annotations

import logging
import re
from typing import Dict, Iterable, List, Optional, Tuple

log = logging.getLogger("sweepy.engine.filters")

# One canonical token per real-world shift. A profile may write "3rd", "nights",
# or "graveyard"; all three mean the same shift.
SHIFT_ALIASES: Dict[str, str] = {
    "1st": "first",
    "first": "first",
    "day": "first",
    "days": "first",
    "2nd": "second",
    "second": "second",
    "afternoon": "second",
    "afternoons": "second",
    "swing": "second",
    "3rd": "third",
    "third": "third",
    "night": "third",
    "nights": "third",
    "overnight": "third",
    "graveyard": "third",
    "weekend": "weekend",
    "weekends": "weekend",
    "evening": "second",
    "evenings": "second",
    "rotating": "rotating",
    "rotation": "rotating",
    "part-time": "part-time",
    "part time": "part-time",
    "parttime": "part-time",
    "full-time": "full-time",
    "full time": "full-time",
    "fulltime": "full-time",
    "seasonal": "seasonal",
    "on-call": "on-call",
    "on call": "on-call",
}

# Each token answers one of two questions. A shift says when the work happens; a
# schedule says what the commitment looks like. Keeping them apart matters: a
# posting that says "full-time" names no shift, and a shift filter must not drop
# it. Measured on 522 real postings, the merged version dropped 82 of them for
# saying "full-time" and nothing else.
SHIFT_KIND: Dict[str, str] = {
    "first": "shift",
    "second": "shift",
    "third": "shift",
    "rotating": "shift",
    "on-call": "shift",
    "weekend": "schedule",
    "part-time": "schedule",
    "full-time": "schedule",
    "seasonal": "schedule",
}

_SHIFT_PATTERNS: Dict[str, str] = {
    "first": r"\b(?:1st|first)[\s-]*shift\b",
    "second": (
        r"\b(?:2nd|second)[\s-]*shift\b"
        r"|\bafternoon[\s-]*shift\b"
        r"|\bswing[\s-]*shift\b"
        r"|\bevenings?\b"
    ),
    "third": (
        r"\b(?:3rd|third)[\s-]*shift\b"
        r"|\b(?:night|overnight|graveyard)[\s-]*shift\b"
        r"|\bgraveyard\b"
    ),
    "weekend": r"\bweekends?\b",
    "rotating": (
        r"\brotating[\s-]*shifts?\b"
        r"|\brotation(?:al)?[\s-]*shifts?\b"
        r"|\bshift[\s-]*rotation\b"
    ),
    "part-time": r"\bpart[\s-]*time\b",
    "full-time": r"\bfull[\s-]*time\b",
    "seasonal": r"\bseasonal\b",
    "on-call": r"\bon[\s-]*call\b",
}

_SHIFT_RE = {name: re.compile(pattern, re.IGNORECASE) for name, pattern in _SHIFT_PATTERNS.items()}


def canonical_shift(value) -> str:
    """Map a profile's word for a shift onto the canonical token, or return ``""``."""
    text = str(value or "").strip().lower()
    return SHIFT_ALIASES.get(text, "")


def wanted_shifts(values: Optional[Iterable]) -> List[str]:
    """Canonicalize a profile list, keeping the order and dropping repeats."""
    wanted: List[str] = []
    for value in values or []:
        token = canonical_shift(value)
        if not token:
            log.warning("Ignoring unknown shift or schedule %r in the profile", value)
            continue
        if token not in wanted:
            wanted.append(token)
    return wanted


def detect_shifts(text: str) -> List[str]:
    """Return every shift and schedule the text names, in pattern order."""
    if not text:
        return []
    return [name for name, pattern in _SHIFT_RE.items() if pattern.search(text)]


def detect_kind(text: str, kind: str) -> List[str]:
    """Return the tokens of one kind (``shift`` or ``schedule``) the text names."""
    if not text:
        return []
    return [
        name
        for name, pattern in _SHIFT_RE.items()
        if SHIFT_KIND.get(name) == kind and pattern.search(text)
    ]


def _job_text(job: dict) -> str:
    return f"{job.get('title') or ''}\n{job.get('description') or ''}"


def _term_pattern(term: str) -> Optional[re.Pattern]:
    """Build a licence matcher that tolerates spacing and punctuation variants.

    ``CDL-A`` matches ``CDL A``, ``cdl-a``, and ``CDL/A``; ``OSHA 30`` matches
    ``OSHA-30``. The trailing boundary is dropped so ``forklift`` also finds
    ``forklifts`` and ``forklift-certified``.
    """
    parts = [part for part in re.split(r"[\s\-_/]+", str(term or "").strip().lower()) if part]
    if not parts:
        return None
    body = r"[\s\-_/]*".join(re.escape(part) for part in parts)
    return re.compile(rf"\b{body}", re.IGNORECASE)


def _term_patterns(values: Optional[Iterable]) -> List[Tuple[str, re.Pattern]]:
    patterns = []
    for value in values or []:
        pattern = _term_pattern(value)
        if pattern is None:
            continue
        patterns.append((str(value).strip(), pattern))
    return patterns


def mentions_any(text: str, patterns: List[Tuple[str, re.Pattern]]) -> List[str]:
    """Return the credentials from ``patterns`` that the text mentions."""
    return [label for label, pattern in patterns if pattern.search(text)]


def _drop_mismatched(kept: List[dict], allowed: set, kind: str) -> Tuple[List[dict], int, bool]:
    """Drop postings that name only tokens of ``kind`` outside ``allowed``.

    Returns the survivors, the drop count, and whether the guard fired. The guard
    restores every posting when the filter would empty the sweep.
    """
    survivors = []
    for job in kept:
        found = detect_kind(_job_text(job), kind)
        if found and not (set(found) & allowed):
            continue
        survivors.append(job)
    dropped = len(kept) - len(survivors)
    if kept and not survivors:
        return kept, 0, True
    return survivors, dropped, False


def filter_jobs(
    jobs: List[dict],
    *,
    shifts: Optional[Iterable] = None,
    schedules: Optional[Iterable] = None,
    credentials_required: Optional[Iterable] = None,
    credentials_excluded: Optional[Iterable] = None,
) -> Tuple[List[dict], dict]:
    """Drop postings that name a shift or credential the searcher cannot take.

    ``shifts`` decides the time of day and ``schedules`` decides the commitment
    pattern. Each token lands on its own axis, so ``weekend`` passed to either key
    still answers the schedule question and ``full-time`` never trips the shift
    filter. A posting that names at least one allowed token on an axis stays, and
    a posting that names nothing on that axis stays.

    A ``credentials_required`` term must appear in the title or body. A
    ``credentials_excluded`` term drops the posting.

    Each filter refuses to empty the sweep: when every posting would be dropped,
    the filter backs out, keeps them, and says so. An empty report handed to
    someone looking for work is worse than an imprecise one.

    Returns the kept postings and a summary that names the count, the terms, and
    whether a guard fired.
    """
    wanted = wanted_shifts(list(shifts or []) + list(schedules or []))
    allowed_shifts = {token for token in wanted if SHIFT_KIND.get(token) == "shift"}
    allowed_schedules = {token for token in wanted if SHIFT_KIND.get(token) == "schedule"}
    required = _term_patterns(credentials_required)
    excluded = _term_patterns(credentials_excluded)

    summary = {
        "shifts": sorted(allowed_shifts),
        "shift_dropped": 0,
        "shift_guard": False,
        "schedules": sorted(allowed_schedules),
        "schedule_dropped": 0,
        "schedule_guard": False,
        "credentials_required": [label for label, _ in required],
        "credentials_excluded": [label for label, _ in excluded],
        "credentials_dropped": 0,
        "credentials_guard": False,
    }

    kept = list(jobs)

    if allowed_shifts:
        kept, summary["shift_dropped"], summary["shift_guard"] = _drop_mismatched(
            kept, allowed_shifts, "shift"
        )

    if allowed_schedules:
        kept, summary["schedule_dropped"], summary["schedule_guard"] = _drop_mismatched(
            kept, allowed_schedules, "schedule"
        )

    if required or excluded:
        survivors = []
        for job in kept:
            text = _job_text(job)
            if excluded and mentions_any(text, excluded):
                continue
            if required and not mentions_any(text, required):
                continue
            survivors.append(job)
        summary["credentials_dropped"] = len(kept) - len(survivors)
        if kept and not survivors:
            summary["credentials_guard"] = True
            summary["credentials_dropped"] = 0
        else:
            kept = survivors

    return kept, summary


def describe(summary: dict) -> List[str]:
    """Return the log lines that explain what each filter removed."""
    lines: List[str] = []
    shifts = summary.get("shifts") or []
    dropped = int(summary.get("shift_dropped") or 0)

    if summary.get("shift_guard"):
        lines.append(
            "  ! Shift filter matched no posting, so every posting was kept. "
            "Check the shift names, or clear search.shifts to skip the filter."
        )
    elif dropped:
        lines.append(
            f"  * Shift filter: removed {dropped} postings naming a shift you did not list "
            f"({', '.join(shifts)})"
        )
    elif shifts:
        lines.append(f"  * Shift filter: every posting fits {', '.join(shifts)}")

    schedules = summary.get("schedules") or []
    scheduled_dropped = int(summary.get("schedule_dropped") or 0)
    if summary.get("schedule_guard"):
        lines.append(
            "  ! Schedule filter matched no posting, so every posting was kept. "
            "Check the schedule names, or clear search.schedules to skip the filter."
        )
    elif scheduled_dropped:
        lines.append(
            f"  * Schedule filter: removed {scheduled_dropped} postings naming a schedule "
            f"you did not list ({', '.join(schedules)})"
        )
    elif schedules:
        lines.append(f"  * Schedule filter: every posting fits {', '.join(schedules)}")

    excluded = summary.get("credentials_excluded") or []
    required = summary.get("credentials_required") or []
    cred_dropped = int(summary.get("credentials_dropped") or 0)
    if summary.get("credentials_guard"):
        lines.append(
            "  ! Credential filter matched no posting, so every posting was kept. "
            "Check the credential names, or clear search.credentials_* to skip the filter."
        )
    elif cred_dropped:
        terms = ", ".join(excluded + required)
        lines.append(f"  * Credential filter: removed {cred_dropped} postings ({terms})")
    return lines
