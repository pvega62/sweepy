"""Fetch posting bodies for the highest-ranked postings that lack one.

A posting with no body scores on its title alone, which flattens the top of a
report: every such card ties. Fetching every body costs minutes, so this module
spends a fixed budget on the postings that already rank highest.

Guardrails:

* ``limit`` caps the number of fetches (40 by default).
* ``budget_seconds`` caps the wall clock, so a slow host cannot run the pass long.
* An existing body is never overwritten.
* A response shorter than ``min_body_chars`` is rejected, because a login wall
  or a cookie banner is not a posting.
* A refused fetch (429, 503) is retried with backoff before the card is given up.
* A failed fetch costs one attempt and nothing else.
"""

from __future__ import annotations

import json
import logging
import re
import time
from concurrent.futures import ThreadPoolExecutor
from typing import Callable, Dict, List, Optional

import requests

from engine.validator import domain_guard

log = logging.getLogger("sweepy.engine.backfill")

# Aggregator pages carry the employer's own posting link in plain HTML: a Dice
# page for Astronomer held ``https://jobs.ashbyhq.com/astronomer/...`` verbatim.
# Backfill already downloads that page, so reading the link costs no extra
# request and hands the harvest a tenant it would otherwise never learn.
_ATS_LINK = re.compile(
    r"https?://[^\"'\\\s<>()]*?"
    r"(?:boards?\.(?:eu\.)?greenhouse\.io|greenhouse\.io|jobs\.(?:eu\.)?lever\.co"
    r"|jobs\.ashbyhq\.com|myworkdayjobs\.com|apply\.workable\.com"
    r"|jobs\.smartrecruiters\.com|ats\.rippling\.com"
    r"|\.recruitee\.com|\.jobs\.personio\.(?:de|com))"
    r"[^\"'\\\s<>()]*",
    re.IGNORECASE,
)
_MAX_ANCHORS_PER_PAGE = 10

_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/131.0.0.0 Safari/537.36"
    )
}

MIN_BODY_CHARS = 200
MAX_BODY_CHARS = 20000

# A page that publishes schema.org JobPosting data hands over the employer's own
# description with no site chrome. Built In serves it as
# ``application/ld&#x2B;json``, so the character reference is part of the match.
# Measured 2026-12-10 on builtin.com/job/.../12900499: 7,612 characters of posting
# text against 11,031 from the whole page, whose first line was the site menu.
_LD_SCRIPT = re.compile(
    r'<script[^>]*type="application/ld[^"]*"[^>]*>(.*?)</script>', re.S | re.I
)
# Boards that publish a JobPosting blurb instead of the posting would otherwise
# hand back less than the page does, so structured text has to earn its place:
# either it is long enough to be a posting on its own, or it is most of the page.
_STRUCTURED_STRONG_CHARS = 1000
_STRUCTURED_MIN_SHARE = 0.5

_RETRYABLE = frozenset({429, 500, 502, 503, 504})
_MAX_ATTEMPTS = 3
_MAX_BACKOFF = 5.0


def _jobposting_body(html: str) -> str:
    """Return the schema.org JobPosting description, or an empty string."""
    if not html or "JobPosting" not in html:
        return ""
    for block in _LD_SCRIPT.findall(html):
        try:
            data = json.loads(block.strip())
        except (ValueError, TypeError):
            continue
        nodes = data.get("@graph") if isinstance(data, dict) else data
        if not isinstance(nodes, list):
            nodes = [nodes]
        for node in nodes:
            if not isinstance(node, dict):
                continue
            kind = node.get("@type")
            if kind == "JobPosting" or (isinstance(kind, list) and "JobPosting" in kind):
                description = node.get("description")
                if isinstance(description, str) and description.strip():
                    return description
    return ""


def _body_text(html: str) -> str:
    """Turn a posting page into the plain text a scorer can read."""
    from engine.enrich import _strip_html, _strip_md

    structured = _jobposting_body(html)
    if structured:
        clean = _strip_md(_strip_html(structured)).strip()
        if len(clean) >= _STRUCTURED_STRONG_CHARS:
            return clean
        if len(clean) >= MIN_BODY_CHARS:
            page = _strip_md(_strip_html(html)).strip()
            # A blurb beside a long page is a teaser, not the posting.
            if len(clean) >= len(page) * _STRUCTURED_MIN_SHARE:
                return clean
            return page
    return _strip_md(_strip_html(html)).strip()


def find_ats_anchors(html: str) -> List[str]:
    """Return the employer ATS links a page points at, deduped and in page order.

    A page that links to its own ATS posting is the strongest tenant signal an
    aggregator offers, so this is worth extracting even though most pages carry
    none: measured 2026-12-08, 2 of 13 Dice pages named one.
    """
    if not html:
        return []
    seen = []
    for match in _ATS_LINK.finditer(html):
        link = match.group(0).rstrip(".,;:)]}")
        if link and link not in seen:
            seen.append(link)
        if len(seen) >= _MAX_ANCHORS_PER_PAGE:
            break
    return seen


def _retry_after(response, attempt: int) -> float:
    """Seconds to wait before retrying a refused fetch.

    A host that names ``Retry-After`` is telling the truth about its own limit,
    so honor it when it is a small number of seconds.
    """
    header = ""
    try:
        header = str(response.headers.get("retry-after") or "").strip()
    except AttributeError:
        header = ""
    if header.isdigit():
        return min(float(header), _MAX_BACKOFF)
    return min(0.6 * (2 ** attempt), _MAX_BACKOFF)


def _default_fetch(url: str, timeout: float) -> Optional[str]:
    for attempt in range(_MAX_ATTEMPTS):
        try:
            response = requests.get(url, headers=_HEADERS, timeout=timeout)
        except requests.RequestException as exc:
            log.debug("Body fetch failed for %s: %s", url, exc)
            return None
        if response.status_code == 200:
            return response.text
        # Measured 2026-12-08: a burst of body fetches at builtin.com answered
        # 429 twenty-three times out of forty, and every one of those cards
        # shipped without a body. The same URLs answer 200 a day later, so a
        # refusal is a pause to wait out, not a dead posting.
        if response.status_code not in _RETRYABLE or attempt == _MAX_ATTEMPTS - 1:
            log.debug("Body fetch got HTTP %s for %s", response.status_code, url)
            return None
        delay = _retry_after(response, attempt)
        log.debug(
            "Body fetch got HTTP %s for %s; retrying in %.1fs",
            response.status_code,
            url,
            delay,
        )
        time.sleep(delay)
    return None


def backfill_descriptions(
    jobs: List[dict],
    *,
    limit: int = 40,
    min_chars: int = 40,
    min_body_chars: int = MIN_BODY_CHARS,
    workers: int = 8,
    timeout: float = 8.0,
    budget_seconds: Optional[float] = None,
    fetch: Optional[Callable[[str, float], Optional[str]]] = None,
    progress: Optional[Callable[[int, int, str], None]] = None,
    anchors: Optional[Dict[str, List[str]]] = None,
) -> int:
    """Fill empty bodies for the top ``limit`` postings and return the count.

    ``jobs`` must already carry ``match_score``; the highest scores are tried
    first. The job dictionaries update in place, so the caller can re-score the
    same list.

    Pass ``budget_seconds`` to stop starting new fetches at a wall-clock
    deadline. Cards already in flight finish, so the report never sees a
    half-written body.

    Pass ``anchors`` to also collect the employer ATS links each page points at,
    keyed by the posting URL. The HTML is already downloaded, so this costs
    nothing extra and gives :mod:`engine.harvest` tenants it cannot get from the
    aggregator URL alone.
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
        and (
            job.get("needs_description")
            or len(str(job.get("description") or "").strip()) < min_chars
        )
    ][:limit]
    if not targets:
        return 0

    getter = fetch or _default_fetch
    total = len(targets)
    done = 0
    deadline = time.monotonic() + float(budget_seconds) if budget_seconds else None

    def _one(job: dict) -> bool:
        if deadline is not None and time.monotonic() >= deadline:
            return False
        url = str(job.get("url") or "")
        # A host with a cap (LinkedIn, Indeed, Glassdoor) answers a burst with
        # 429. Measured on 2026-12-01: 8 parallel fetches recovered 2 of 8
        # bodies, one at a time recovered 8 of 8, four at a time recovered 7.
        with domain_guard(url):
            html = getter(url, timeout)
        if not html:
            return False
        if anchors is not None:
            found = find_ats_anchors(html)
            if found:
                anchors[url] = found
        text = _body_text(html)
        if len(text) < min_body_chars:
            return False
        job["description"] = text[:MAX_BODY_CHARS]
        job["description_backfilled"] = True
        job["needs_description"] = False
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
