from __future__ import annotations

import logging
from typing import Iterable, Optional, Sequence, Tuple

import pandas as pd

log = logging.getLogger("sweepy.engine.normalize")

COMMON_COLUMNS = [
    "title",
    "company",
    "location",
    "url",
    "apply_url",
    "source",
    "posted_at",
    "salary_min",
    "salary_max",
    "salary_currency",
    "description",
    "remote",
    "employment_type",
    "raw",
]

_ALIASES = {
    "title": ("title", "job_title", "name"),
    "company": ("company", "company_name", "employer"),
    "location": ("location", "city"),
    # ``job_url_direct`` is the employer's own posting, which an aggregator
    # supplies beside its own copy. It sits last so a real URL always wins, and
    # ``to_common`` promotes it to ``apply_url`` when nothing else claims that.
    "url": ("url", "job_url", "apply_url", "link", "job_url_direct"),
    "posted_at": ("posted_at", "date_posted", "posted", "published_at"),
    "salary_min": ("salary_min", "min_amount"),
    "salary_max": ("salary_max", "max_amount"),
    "salary_currency": ("salary_currency", "currency"),
    "description": ("description", "job_description"),
    "remote": ("remote", "is_remote"),
    "employment_type": ("employment_type", "job_type"),
}


def _column(frame: pd.DataFrame, names: Sequence[str]) -> pd.Series:
    for name in names:
        if name in frame.columns:
            return frame[name]
    return pd.Series([None] * len(frame), index=frame.index, dtype=object)


def _resolve_relative(url: str, host: str) -> str:
    """Join a bare path onto its board's host; leave anything else alone."""
    text = str(url or "").strip()
    if not text.startswith("/") or not host:
        return text
    return host.rstrip("/") + text


# Boards whose reader hands back a path instead of a full URL. jobdrop's Dice
# reader takes the search card's ``href`` (``/job-detail/<uuid>``) and only falls
# back to its base constant when the href is missing, so every Dice row arrives
# relative. Resolving here keeps the posting addressable for the link check and
# for the report.
_POSTING_HOSTS = {
    "dice": "https://www.dice.com",
    "careerbuilder": "https://www.careerbuilder.com",
    "builtin": "https://builtin.com",
    "jooble": "https://jooble.org",
    "adzuna": "https://www.adzuna.com",
}


def _absolutize(frame: pd.DataFrame) -> pd.Series:
    """Return the ``url`` column with relative paths joined to their board."""
    url = _column(frame, ("url", "job_url", "apply_url", "link")).fillna("").astype(str)
    site = _column(frame, ("site", "platform", "source")).fillna("").astype(str)
    resolved = []
    for raw_url, raw_site in zip(url, site):
        host = _POSTING_HOSTS.get(raw_site.strip().lower(), "")
        resolved.append(_resolve_relative(raw_url, host))
    return pd.Series(resolved, index=frame.index, dtype=object)


def _direct_apply(frame: pd.DataFrame) -> pd.Series:
    """Return the employer's own posting URL per row, or an empty string.

    jobdrop supplies ``job_url_direct`` when it read the employer link off an
    aggregator page. That link is the one worth keeping, so it fills
    ``apply_url`` whenever the frame has no explicit value for it.
    """
    direct = _column(frame, ("job_url_direct",)).fillna("").astype(str).str.strip()
    existing = _column(frame, ("apply_url",)).fillna("").astype(str).str.strip()
    return pd.Series(
        [have if have else url for have, url in zip(existing, direct)],
        index=frame.index,
        dtype=object,
    )


def to_common(frame: Optional[pd.DataFrame], source: str) -> pd.DataFrame:
    """Map one engine's frame onto the common schema, keeping its extra columns."""
    if frame is None or len(frame) == 0:
        return pd.DataFrame(columns=COMMON_COLUMNS)

    raw = frame.to_dict("records")
    out = pd.DataFrame(index=frame.index)
    for column, aliases in _ALIASES.items():
        out[column] = _column(frame, aliases)
    out["url"] = _absolutize(frame)
    out["apply_url"] = _direct_apply(frame)
    out["source"] = _column(frame, ("source",)).where(
        _column(frame, ("source",)).notna(), source
    )
    out["raw"] = raw

    extras = [c for c in frame.columns if c not in out.columns]
    return pd.concat([out[COMMON_COLUMNS], frame[extras]], axis=1)


def dedupe(frame: pd.DataFrame, *, enabled: bool = True) -> pd.DataFrame:
    """Drop repeated postings by URL and cross-board role details."""
    if frame is None or frame.empty:
        return frame if frame is not None else pd.DataFrame(columns=COMMON_COLUMNS)
    if not enabled:
        return frame.reset_index(drop=True)

    url = frame["url"].fillna("").astype(str).str.strip()
    details = (
        frame["title"].fillna("").astype(str).str.lower().str.strip()
        + "|"
        + frame["company"].fillna("").astype(str).str.lower().str.strip()
        + "|"
        + frame["location"].fillna("").astype(str).str.lower().str.strip()
    )
    seen_urls = set()
    seen_board_details = {}
    seen_unlinked_details = set()
    keep = []
    for position in range(len(frame)):
        row = frame.iloc[position]
        row_url = url.iloc[position]
        detail_key = details.iloc[position]
        if row_url and row_url in seen_urls:
            keep.append(False)
            continue
        if row_url:
            seen_urls.add(row_url)
        else:
            if detail_key in seen_unlinked_details:
                keep.append(False)
                continue
            seen_unlinked_details.add(detail_key)

        title = "" if pd.isna(row.get("title")) else str(row.get("title")).strip()
        company = "" if pd.isna(row.get("company")) else str(row.get("company")).strip()
        location = "" if pd.isna(row.get("location")) else str(row.get("location")).strip()
        if title and company and location:
            board = tuple(
                str(row.get(column)).strip().casefold()
                for column in ("platform", "site", "board", "source")
                if not pd.isna(row.get(column)) and str(row.get(column)).strip()
            )
            if row_url and board:
                matching_boards = seen_board_details.setdefault(detail_key, set())
                if matching_boards and board not in matching_boards:
                    keep.append(False)
                    continue
                matching_boards.add(board)
        keep.append(True)

    return frame.loc[keep].reset_index(drop=True)


def normalize_all(
    results: Iterable[Tuple[str, Optional[pd.DataFrame], Optional[str]]],
    *,
    deduplicate: bool = True,
) -> pd.DataFrame:
    """Merge every successful engine frame, optionally removing duplicate postings."""
    frames = [to_common(frame, name) for name, frame, _error in results if frame is not None]
    frames = [frame for frame in frames if not frame.empty]
    if not frames:
        return pd.DataFrame(columns=COMMON_COLUMNS)
    return dedupe(pd.concat(frames, ignore_index=True), enabled=deduplicate)
