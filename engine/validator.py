from __future__ import annotations

import concurrent.futures
import logging
import threading
from contextlib import contextmanager
from typing import Callable, Dict, List, Optional, Tuple
from urllib.parse import urlparse

import requests

log = logging.getLogger("sweepy.engine.validator")

# A sweep holds a few hundred links, and each check is one small request, so a
# wider pool finishes in seconds instead of a minute. The per-domain caps below
# keep one host from absorbing the whole pool.
_MAX_WORKERS = 24

# Hosts that throttle or challenge a burst keep a small slice of the pool. A cap
# is a courtesy, not a bypass: it tells these sites we send a handful of requests
# at a time.
_DOMAIN_CAPS: Dict[str, int] = {
    "linkedin.com": 4,
    "indeed.com": 4,
    "glassdoor.com": 3,
    # Measured 2026-12-08: eight workers hit Builtin inside 350 ms and 23 of 40
    # body fetches came back 429. Jooble, Dice, and ZipRecruiter answer the same
    # way under a burst.
    "builtin.com": 3,
    "jooble.org": 3,
    "dice.com": 3,
    "ziprecruiter.com": 3,
}

# A host that answered 429 is left alone for the rest of the run: a refused host
# does not recover inside one sweep, and every further request wastes a slot.
_HOST_429: set = set()

_DOMAIN_SEMAPHORES: Dict[str, threading.Semaphore] = {}
_SEMAPHORE_LOCK = threading.Lock()


def _domain_key(url: str) -> Optional[str]:
    """Return the capped host this URL belongs to, if any."""
    domain = urlparse(url).netloc.lower()
    for key in _DOMAIN_CAPS:
        if key in domain:
            return key
    return None


def _host_refused(url: str) -> bool:
    """True when this host already answered 429 during this run."""
    key = _domain_key(url) or urlparse(url).netloc.lower()
    with _SEMAPHORE_LOCK:
        return key in _HOST_429


def _note_refusal(url: str) -> None:
    """Remember a 429 so the rest of the run stops asking this host."""
    key = _domain_key(url) or urlparse(url).netloc.lower()
    if not key:
        return
    with _SEMAPHORE_LOCK:
        _HOST_429.add(key)


def _semaphore_for(key: str) -> threading.Semaphore:
    with _SEMAPHORE_LOCK:
        semaphore = _DOMAIN_SEMAPHORES.get(key)
        if semaphore is None:
            semaphore = threading.Semaphore(_DOMAIN_CAPS[key])
            _DOMAIN_SEMAPHORES[key] = semaphore
        return semaphore


@contextmanager
def domain_guard(url: str):
    """Hold the host's share of a request pool while one request runs.

    An uncapped host yields immediately. Callers that fetch many URLs at once
    share this table, so LinkedIn sees the same small burst from the validator
    and from the posting-text fetcher.
    """
    key = _domain_key(url)
    if key is None:
        yield
        return
    with _semaphore_for(key):
        yield

_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/114.0.0.0 Safari/537.36"
}

_SOFT_404_DOMAINS = ("ashbyhq.com", "greenhouse.io", "lever.co")

# Statuses that mean "cannot verify", never "dead". Rate limiting and bot protection
# answer with these codes while the posting stays live: a measured request returned
# HEAD 429 while a GET on the same URL returned 200 with the full 312 KB job page.
# LinkedIn, Indeed, and Glassdoor routinely answer HEAD with 401, 403, or 429, so
# pruning on these codes silently deletes valid postings. Indeed answers 401 for
# every job ID, including ones that never existed, so that code proves nothing.
_UNVERIFIED_STATUSES = frozenset({401, 403, 408, 425, 429, 500, 502, 503, 504})


def _has_host(url: str) -> bool:
    """True when ``url`` names a host, so a request can actually reach a page.

    A bare path such as ``/job-detail/<uuid>`` is a scraper's relative href that
    never got joined to its board. ``requests`` raises ``MissingSchema`` for it,
    which is a ``RequestException``, so without this guard the caller reads it as
    a dead posting. Measured 2026-12-08: 13 live Dice postings were deleted this
    way, and every one of them answered HTTP 200 once joined to dice.com.
    """
    parsed = urlparse(str(url or "").strip())
    return bool(parsed.netloc and parsed.scheme in ("http", "https"))


def _content_length(response: requests.Response) -> int:
    raw = response.headers.get("content-length")
    try:
        return int(raw) if raw else 0
    except (TypeError, ValueError):
        return 0


def _soft_404(domain: str, text: str) -> bool:
    if "ashbyhq.com" in domain:
        return (
            "window.__appData.posting = null;" in text
            or "window.__appData.posting: null" in text
            or "window.__appData.posting=null" in text.replace(" ", "")
        )
    if "greenhouse.io" in domain and "Sorry, this job has been filled" in text:
        return True
    if "lever.co" in domain and "This job is no longer available" in text:
        return True
    return False


def _check(url: str) -> requests.Response:
    """
    HEAD-first URL check with GET fallback. Raises requests.Timeout on timeout and other
    requests.RequestException subclasses on connection errors.

    HEAD-first is safe because some CDNs return a different status for HEAD vs GET; the GET
    fallback covers those, plus platforms that only reveal a soft-404 in the response body.
    """
    response = requests.head(url, headers=_HEADERS, timeout=10, allow_redirects=True)

    domain = urlparse(url).netloc.lower()
    needs_body = any(d in domain for d in _SOFT_404_DOMAINS)
    content_len = _content_length(response)

    should_get = (
        response.status_code < 400
        and (
            response.status_code == 405
            or (response.status_code == 200 and content_len == 0)
            or needs_body
        )
    )
    if should_get:
        response = requests.get(url, headers=_HEADERS, timeout=10, allow_redirects=True)

    return response


def _classify(url: str) -> Tuple[str, str]:
    """
    One network pass that classifies a URL into a state plus a log reason.

    The state is ``"valid"``, ``"unverified"``, or ``"dead"``. ``"unverified"`` means
    the host refused to answer (rate limit, bot protection, or a transient server
    error), so the posting must be kept instead of pruned.
    """
    if not _has_host(url):
        # A relative href is a defect in the source row, not proof the posting is gone.
        return "unverified", "not an absolute url"
    if _host_refused(url):
        return "unverified", "host rate limited"
    try:
        response = _check(url)
    except requests.Timeout:
        return "unverified", "timeout"
    except requests.RequestException:
        return "dead", "connection error"

    if response.status_code == 429:
        _note_refusal(url)
    if response.status_code in _UNVERIFIED_STATUSES:
        return "unverified", f"HTTP {response.status_code}"

    if response.status_code >= 400:
        return "dead", f"HTTP {response.status_code}"

    domain = urlparse(url).netloc.lower()
    if any(d in domain for d in _SOFT_404_DOMAINS):
        if _soft_404(domain, getattr(response, "text", "")):
            return "dead", "soft 404"

    return "valid", f"HTTP {response.status_code}"


def check_url(url: str) -> str:
    """
    Classify a job URL as ``"valid"``, ``"unverified"``, or ``"dead"``.

    Callers that prune postings must treat ``"unverified"`` as alive: a timeout, a
    rate limit, or a bot-protection block tells you nothing about the posting itself.
    """
    return _classify(url)[0]


def is_valid_url(url: str) -> bool:
    """
    Validate a job URL to ensure it is still active.
    Handles standard HTTP 404s and platform-specific dead pages (e.g., Ashby).
    Returns True for unverifiable responses (timeout, 403, 429, 5xx) so a transient
    code never prunes a live posting. Only a definite dead link returns False.
    """
    return check_url(url) != "dead"


def _classify_job(job: dict) -> Tuple[dict, str, str]:
    """Return ``(job, state, reason)`` where ``state`` matches ``check_url``."""
    url = job.get("url")
    if not url:
        return job, "dead", "missing url"
    with domain_guard(url):
        state, reason = _classify(url)
    return job, state, reason


def filter_valid_jobs(
    jobs: list,
    progress: Optional[Callable[[int, int, str], None]] = None,
    removed: Optional[List[dict]] = None,
) -> Tuple[list, int]:
    """
    Take a list of job dictionaries and return only those with valid URLs,
    plus the count of expired jobs. Preserves input order.
    """
    n = len(jobs)
    # The refusal set is scoped to one validation pass, so a sweep never inherits
    # a host another sweep already gave up on.
    with _SEMAPHORE_LOCK:
        _HOST_429.clear()
    results: List[Optional[Tuple[dict, str, str]]] = [None] * n
    done = 0

    with concurrent.futures.ThreadPoolExecutor(max_workers=_MAX_WORKERS) as executor:
        future_map = {executor.submit(_classify_job, job): idx for idx, job in enumerate(jobs)}
        for future in concurrent.futures.as_completed(future_map):
            idx = future_map[future]
            results[idx] = future.result()
            done += 1
            if progress is not None and done % 10 == 0:
                progress(done, n, "Validating URLs")

    valid_jobs = []
    expired_count = 0
    unverified_count = 0
    for job, state, reason in results:
        if state == "valid":
            valid_jobs.append(job)
        elif state == "unverified":
            job["unverified"] = True
            valid_jobs.append(job)
            unverified_count += 1
            log.debug("Keeping unverified (%s): %s", reason, job.get("url"))
        else:
            expired_count += 1
            log.debug("Removed dead posting (%s): %s", reason, job.get("url"))
            if removed is not None:
                removed.append(
                    {
                        "url": job.get("url") or "",
                        "title": job.get("title") or "",
                        "company": job.get("company") or "",
                        "reason": reason,
                    }
                )

    # One rollup replaces a line per link: the console stays readable, and the
    # per-URL detail is still in the log file for anyone who wants it.
    log.info(
        "Links: %d checked, %d live, %d unverified, %d dead",
        n,
        len(valid_jobs) - unverified_count,
        unverified_count,
        expired_count,
    )
    return valid_jobs, expired_count
