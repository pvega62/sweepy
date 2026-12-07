"""Keyless public job APIs: six readers behind one engine.

Every endpoint here answers with public JSON and asks for no key, no account,
and no proxy. Two measured rules keep the adapter honest:

* One request per feed per query. These feeds publish a fixed window of recent
  jobs, so a second page buys duplicates rather than coverage. Arbeitnow answers
  a paged burst with HTTP 429, which is why it is read once.
* Filter titles locally. Remotive ignores ``search`` and returns the same 16
  jobs for every term, so the adapter asks once and never pretends the server
  narrowed anything. Jobicy does honor ``tag``.

A feed that fails records an issue and never fails the sweep, the same contract
every other engine follows.
"""

from __future__ import annotations

import json
import logging
import threading
import time
from datetime import datetime, timezone
from typing import Callable, Dict, List, Optional

import pandas as pd
import requests

from engine.adapters.base import ScraperAdapter
from engine.engine_defaults import DEFAULT_FREE_API_PROVIDERS
from engine.sources._common import USER_AGENT, html_to_text, title_matches

log = logging.getLogger("sweepy.engine.adapters.free_api")

_HEADERS = {"User-Agent": USER_AGENT, "Accept": "application/json"}

# One feed snapshot serves every title in a sweep. Measured: a full sweep asks
# each of the five non-searchable feeds once, so a 16-title profile costs five
# requests, not eighty.
FEED_TTL_SECONDS = 600.0

Feed = Callable[[str, Optional[dict], float], object]
Rows = List[dict]

_FEED_CACHE: Dict[str, tuple] = {}
_FEED_LOCK = threading.Lock()


def clear_feed_cache() -> None:
    """Forget every cached feed. Tests and a forced refresh call this."""
    with _FEED_LOCK:
        _FEED_CACHE.clear()


# ---------------------------------------------------------------------------
# Field helpers
# ---------------------------------------------------------------------------


def _date(value) -> str:
    """Return an ISO date for an ISO string or an epoch stamp, else an empty string."""
    text = str(value or "").strip()
    if not text:
        return ""
    try:
        stamp = float(text)
    except ValueError:
        return text
    try:
        return datetime.fromtimestamp(stamp, tz=timezone.utc).date().isoformat()
    except (OverflowError, OSError, ValueError):
        return ""


def _amount(value) -> float:
    try:
        return float(value or 0)
    except (TypeError, ValueError):
        return 0.0


def _joined(value) -> str:
    """Flatten a string, a list, or a JSON-encoded list into one comma line."""
    if isinstance(value, str):
        text = value.strip()
        if text.startswith("["):
            try:
                value = json.loads(text)
            except ValueError:
                return ", ".join(part.strip() for part in text.strip("[]").split(",") if part.strip())
        else:
            return ", ".join(part.strip() for part in text.split(",") if part.strip())
    if isinstance(value, (list, tuple)):
        return ", ".join(str(item).strip() for item in value if str(item).strip())
    return ""


def _records(payload, key: str) -> Rows:
    if isinstance(payload, list):
        return [item for item in payload if isinstance(item, dict)]
    if isinstance(payload, dict):
        return [item for item in payload.get(key) or [] if isinstance(item, dict)]
    return []


def _row(
    *,
    platform: str,
    title,
    company,
    url,
    description="",
    location="",
    posted_at="",
    salary_min=0,
    salary_max=0,
    currency="USD",
    salary_period="yearly",
    employment_type="",
    apply_url="",
    job_id="",
    skills=None,
) -> Optional[dict]:
    """Build one row in the common schema, or ``None`` without a title and a link."""
    title = str(title or "").strip()
    url = str(url or "").strip()
    if not title or not url:
        return None
    return {
        "id": str(job_id or ""),
        "platform": platform,
        "url": url,
        "apply_url": str(apply_url or url).strip(),
        "title": title,
        "company": str(company or "").strip(),
        "location": str(location or "").strip() or "Remote",
        "employment_type": _joined(employment_type),
        "posted_at": _date(posted_at),
        "description": html_to_text(description),
        "salary_min": _amount(salary_min),
        "salary_max": _amount(salary_max),
        "salary_currency": str(currency or "USD").strip() or "USD",
        "salary_period": str(salary_period or "yearly").strip() or "yearly",
        "remote": True,
        "workplace_type": "remote",
        "source": platform,
        "skills": _joined(skills),
    }


def _remote_scope(values) -> str:
    """Describe a country-restriction list without printing a hundred countries."""
    if isinstance(values, str):
        return values.strip() or "Remote"
    if not isinstance(values, (list, tuple)) or not values:
        return "Remote"
    countries = [str(item).strip() for item in values if str(item).strip()]
    if not countries:
        return "Remote"
    if "United States" in countries:
        return "United States (Remote)"
    head = ", ".join(countries[:3])
    extra = f" +{len(countries) - 3} more" if len(countries) > 3 else ""
    return f"Remote ({head}{extra})"


def _fresh(posted_at: str, max_age_days: int) -> bool:
    """Judge only dated rows; an undated posting stays in the sweep."""
    if max_age_days <= 0 or not posted_at:
        return True
    try:
        stamp = datetime.fromisoformat(posted_at.replace("Z", "+00:00"))
    except ValueError:
        return True
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=timezone.utc)
    return (datetime.now(timezone.utc) - stamp).days <= max_age_days


# ---------------------------------------------------------------------------
# Readers
# ---------------------------------------------------------------------------


def _read_remotive(payload) -> Rows:
    rows = []
    for job in _records(payload, "jobs"):
        rows.append(
            _row(
                platform="Remotive",
                title=job.get("title"),
                company=job.get("company_name"),
                url=job.get("url"),
                description=job.get("description"),
                location=job.get("candidate_required_location"),
                posted_at=job.get("publication_date"),
                employment_type=job.get("job_type"),
                job_id=job.get("id"),
                skills=job.get("tags"),
            )
        )
    return [row for row in rows if row]


def _read_remoteok(payload) -> Rows:
    rows = []
    for job in _records(payload, ""):
        # The first element of this feed carries the API terms, not a posting.
        if not job.get("position"):
            continue
        rows.append(
            _row(
                platform="RemoteOK",
                title=job.get("position"),
                company=job.get("company"),
                url=job.get("url") or job.get("apply_url"),
                apply_url=job.get("apply_url"),
                description=job.get("description"),
                location=job.get("location"),
                posted_at=job.get("date"),
                salary_min=job.get("salary_min"),
                salary_max=job.get("salary_max"),
                job_id=job.get("id"),
                skills=job.get("tags"),
            )
        )
    return [row for row in rows if row]


def _read_arbeitnow(payload) -> Rows:
    rows = []
    for job in _records(payload, "data"):
        rows.append(
            _row(
                platform="Arbeitnow",
                title=job.get("title"),
                company=job.get("company_name"),
                url=job.get("url"),
                description=job.get("description"),
                location=job.get("location"),
                posted_at=job.get("created_at"),
                employment_type=job.get("job_types"),
                job_id=job.get("slug"),
                skills=job.get("tags"),
            )
        )
    return [row for row in rows if row]


def _read_jobicy(payload) -> Rows:
    rows = []
    for job in _records(payload, "jobs"):
        rows.append(
            _row(
                platform="Jobicy",
                title=job.get("jobTitle"),
                company=job.get("companyName"),
                url=job.get("url"),
                description=job.get("jobDescription"),
                location=job.get("jobGeo"),
                posted_at=job.get("pubDate"),
                salary_min=job.get("salaryMin"),
                salary_max=job.get("salaryMax"),
                currency=job.get("salaryCurrency"),
                salary_period=job.get("salaryPeriod"),
                employment_type=job.get("jobType"),
                job_id=job.get("id"),
            )
        )
    return [row for row in rows if row]


def _read_himalayas(payload) -> Rows:
    rows = []
    for job in _records(payload, "jobs"):
        rows.append(
            _row(
                platform="Himalayas",
                title=job.get("title"),
                company=job.get("companyName"),
                url=job.get("applicationLink") or job.get("guid"),
                description=job.get("description"),
                location=_remote_scope(job.get("locationRestrictions")),
                posted_at=job.get("pubDate"),
                salary_min=job.get("minSalary"),
                salary_max=job.get("maxSalary"),
                currency=job.get("currency"),
                salary_period=job.get("salaryPeriod"),
                employment_type=job.get("employmentType"),
                job_id=job.get("guid"),
                skills=job.get("categories"),
            )
        )
    return [row for row in rows if row]


def _read_working_nomads(payload) -> Rows:
    rows = []
    for job in _records(payload, ""):
        rows.append(
            _row(
                platform="Working Nomads",
                title=job.get("title"),
                company=job.get("company_name"),
                url=job.get("url"),
                description=job.get("description"),
                location=job.get("location"),
                posted_at=job.get("pub_date"),
                employment_type=job.get("category_name"),
                skills=job.get("tags"),
            )
        )
    return [row for row in rows if row]


# ---------------------------------------------------------------------------
# Request parameters
# ---------------------------------------------------------------------------


def _no_params(keywords: str) -> dict:
    """These feeds publish a fixed recent window and accept no search term."""
    return {}


def _jobicy_params(keywords: str) -> dict:
    """Jobicy narrows on ``tag``; a phrase still returns a wider set."""
    params = {"count": 50}
    term = str(keywords or "").strip()
    if term:
        params["tag"] = term
    return params


def _himalayas_params(keywords: str) -> dict:
    """The API caps a page at 20 records and accepts no search term."""
    return {"limit": 20}


FEEDS: Dict[str, dict] = {
    "remotive": {
        "url": "https://remotive.com/api/remote-jobs",
        "params": _no_params,
        "read": _read_remotive,
    },
    "remoteok": {
        "url": "https://remoteok.com/api",
        "params": _no_params,
        "read": _read_remoteok,
    },
    "arbeitnow": {
        "url": "https://arbeitnow.com/api/job-board-api",
        "params": _no_params,
        "read": _read_arbeitnow,
    },
    "jobicy": {
        "url": "https://jobicy.com/api/v2/remote-jobs",
        "params": _jobicy_params,
        "read": _read_jobicy,
    },
    "himalayas": {
        "url": "https://himalayas.app/jobs/api",
        "params": _himalayas_params,
        "read": _read_himalayas,
    },
    "working_nomads": {
        "url": "https://www.workingnomads.com/api/exposed_jobs/",
        "params": _no_params,
        "read": _read_working_nomads,
    },
}

PROVIDERS = tuple(FEEDS)


def _default_fetch(url: str, params: Optional[dict], timeout: float):
    response = requests.get(url, params=params or None, headers=_HEADERS, timeout=timeout)
    response.raise_for_status()
    return response.json()


def _cache_key(provider: str, url: str, params: dict) -> str:
    return f"{provider}|{url}|{json.dumps(params, sort_keys=True)}"


def _cached(key: str, ttl: float) -> Optional[Rows]:
    with _FEED_LOCK:
        entry = _FEED_CACHE.get(key)
        if entry is None:
            return None
        stamp, rows = entry
        if time.monotonic() - stamp > ttl:
            _FEED_CACHE.pop(key, None)
            return None
        return list(rows)


def _remember(key: str, rows: Rows) -> None:
    with _FEED_LOCK:
        _FEED_CACHE[key] = (time.monotonic(), list(rows))


def fetch_provider(
    provider: str,
    *,
    keywords: str = "",
    titles: Optional[List[str]] = None,
    timeout: float = 20.0,
    max_age_days: int = 0,
    fetch: Optional[Feed] = None,
    ttl: float = FEED_TTL_SECONDS,
) -> Rows:
    """Read one feed and return the rows whose title matches ``titles``.

    The feed snapshot is cached per request URL, so a profile with sixteen
    titles sends one request to each non-searchable feed and reuses it.
    """
    key = str(provider or "").strip().lower()
    spec = FEEDS.get(key)
    if spec is None:
        raise ValueError(f"Unknown free_api provider: {provider}")

    params = spec["params"](keywords)
    cache_key = _cache_key(key, spec["url"], params)
    rows = _cached(cache_key, ttl)
    if rows is None:
        payload = (fetch or _default_fetch)(spec["url"], params, timeout)
        rows = spec["read"](payload)
        _remember(cache_key, rows)

    wanted = [str(title).strip() for title in (titles or []) if str(title).strip()]
    return [
        row
        for row in rows
        if title_matches(row.get("title", ""), wanted)
        and _fresh(row.get("posted_at", ""), max_age_days)
    ]


def _reason(exc: Exception) -> str:
    """Name why a feed returned nothing, in the same words the ATS boards use."""
    status = getattr(getattr(exc, "response", None), "status_code", None)
    if status == 404:
        return "feed moved (404)"
    if status in (401, 403):
        return "feed refused the request"
    if status == 429:
        return "feed rate limited (429)"
    if isinstance(exc, requests.Timeout):
        return "feed timed out"
    if status:
        return f"feed returned HTTP {status}"
    return f"feed failed ({type(exc).__name__})"


# ---------------------------------------------------------------------------
# Engine
# ---------------------------------------------------------------------------


class FreeApiAdapter(ScraperAdapter):
    """Six public job APIs read with no key, no account, and no proxy."""

    name = "free_api"
    library = None

    supports_proxies = False
    supports_user_agent = False
    supports_description_toggle = False

    default_concurrency = 1
    default_timeout = 240

    def preflight(self, config: dict) -> dict:
        cfg = super().preflight(config)
        providers = cfg.get("providers")
        if providers is None:
            providers = list(DEFAULT_FREE_API_PROVIDERS)
        if isinstance(providers, str):
            providers = [part.strip() for part in providers.split(",") if part.strip()]
        providers = [str(part).strip().lower() for part in providers if str(part).strip()]

        unknown = [name for name in providers if name not in FEEDS]
        if unknown:
            log.warning("free_api: ignoring unknown feed(s): %s", ", ".join(unknown))

        platforms = cfg.get("platforms") or {}
        selected = [name for name in providers if name in FEEDS]
        # The platform picker writes either {engine: [boards]} or {board: bool}.
        if isinstance(platforms, dict):
            engine_boards = platforms.get("free_api")
            if isinstance(engine_boards, list):
                selected = [name for name in selected if name in engine_boards]
            selected = [name for name in selected if platforms.get(name, True) is not False]

        if not selected:
            raise ValueError(
                "providers must name at least one feed; known feeds: " + ", ".join(PROVIDERS)
            )
        cfg["providers"] = selected
        cfg["max_age_days"] = int(cfg.get("max_age_days") or 0)
        cfg["timeout"] = float(cfg.get("timeout") or 20)
        return cfg

    def scrape(self, query: dict, config: dict) -> pd.DataFrame:
        cfg = self.preflight(config)
        keywords = str(query.get("keywords") or "").strip()
        titles = [keywords] if keywords else []

        rows: Rows = []
        for provider in cfg["providers"]:
            try:
                jobs = fetch_provider(
                    provider,
                    keywords=keywords,
                    titles=titles,
                    timeout=cfg["timeout"],
                    max_age_days=cfg["max_age_days"],
                )
            except Exception as exc:  # one dead feed never kills the sweep
                log.warning("free_api feed %r failed: %s", provider, exc)
                self.record_issue(provider, _reason(exc))
                continue
            rows.extend(jobs)

        return pd.DataFrame(rows) if rows else pd.DataFrame()


__all__ = [
    "FEEDS",
    "FreeApiAdapter",
    "PROVIDERS",
    "clear_feed_cache",
    "fetch_provider",
]
