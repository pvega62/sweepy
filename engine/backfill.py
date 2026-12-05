"""Fetch posting bodies for the highest-ranked postings that lack one.

A posting with no body scores on its title alone, which flattens the top of a
report: every such card ties. Fetching every body costs minutes, so this module
spends a fixed budget on the postings that already rank highest.

Guardrails:

* ``limit`` caps the number of fetches (40 by default).
* An existing body is never overwritten.
* A response shorter than ``min_body_chars`` is rejected, because a login wall
  or a cookie banner is not a posting.
* A failed fetch costs one attempt and nothing else.
"""

from __future__ import annotations

import logging
from concurrent.futures import ThreadPoolExecutor
from typing import Callable, List, Optional

import requests

from engine.validator import domain_guard

log = logging.getLogger("sweepy.engine.backfill")

_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/131.0.0.0 Safari/537.36"
    )
}

MIN_BODY_CHARS = 200
MAX_BODY_CHARS = 20000


def _body_text(html: str) -> str:
    """Turn a posting page into the plain text a scorer can read."""
    from engine.enrich import _strip_html, _strip_md

    return _strip_md(_strip_html(html)).strip()


def _default_fetch(url: str, timeout: float) -> Optional[str]:
    try:
        response = requests.get(url, headers=_HEADERS, timeout=timeout)
    except requests.RequestException as exc:
        log.debug("Body fetch failed for %s: %s", url, exc)
        return None
    if response.status_code != 200:
        log.debug("Body fetch got HTTP %s for %s", response.status_code, url)
        return None
    return response.text


def backfill_descriptions(
    jobs: List[dict],
    *,
    limit: int = 40,
    min_chars: int = 40,
    min_body_chars: int = MIN_BODY_CHARS,
    workers: int = 8,
    timeout: float = 8.0,
    fetch: Optional[Callable[[str, float], Optional[str]]] = None,
    progress: Optional[Callable[[int, int, str], None]] = None,
) -> int:
    """Fill empty bodies for the top ``limit`` postings and return the count.

    ``jobs`` must already carry ``match_score``; the highest scores are tried
    first. The job dictionaries update in place, so the caller can re-score the
    same list.
    """
    if limit <= 0:
        return 0

    ranked = sorted(
        jobs,
        key=lambda job: float(job.get("match_score") or 0),
        reverse=True,
    )
    targets = [
        job
        for job in ranked
        if job.get("url")
        and len(str(job.get("description") or "").strip()) < min_chars
    ][:limit]
    if not targets:
        return 0

    getter = fetch or _default_fetch
    total = len(targets)
    done = 0

    def _one(job: dict) -> bool:
        url = str(job.get("url") or "")
        # A host with a cap (LinkedIn, Indeed, Glassdoor) answers a burst with
        # 429. Measured on 2026-12-01: 8 parallel fetches recovered 2 of 8
        # bodies, one at a time recovered 8 of 8, four at a time recovered 7.
        with domain_guard(url):
            html = getter(url, timeout)
        if not html:
            return False
        text = _body_text(html)
        if len(text) < min_body_chars:
            return False
        job["description"] = text[:MAX_BODY_CHARS]
        job["description_backfilled"] = True
        return True

    filled = 0
    with ThreadPoolExecutor(max_workers=max(1, int(workers))) as pool:
        for ok in pool.map(_one, targets):
            done += 1
            if ok:
                filled += 1
            if progress is not None and done % 10 == 0:
                progress(done, total, "Fetching posting text")

    log.info("Backfilled %d of %d posting bodies", filled, total)
    return filled
