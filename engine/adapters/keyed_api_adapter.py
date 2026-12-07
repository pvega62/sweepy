"""Licensed aggregator APIs, read with a free key the user supplies.

Adzuna, Jooble, USAJobs, and Findwork answer JSON under a free developer key.
They are the licensed route to postings Sweepy cannot scrape, and USAJobs is the
only route to federal hiring at all.

The engine ships off. A key never lands in a profile: the profile names the
service and the environment variable that holds its key, and the sweep reads the
variable. `sweepy --check-keys` reports which variables are set. A profile that
asks for a service without its key fails before the scrape starts, with the
variable name and the signup page in the message.
"""

from __future__ import annotations

import logging
import os
from typing import Dict, List, Optional, Tuple

import pandas as pd
import requests

from engine.adapters.base import ScraperAdapter
from engine.adapters.free_api_adapter import _amount, _date, _joined
from engine.countries import adzuna_route
from engine.sources._common import USER_AGENT, html_to_text

log = logging.getLogger("sweepy.engine.adapters.keyed_api")

Rows = List[dict]

_HEADERS = {
    # One declared identity for every outbound request. The native readers send
    # the same token, so a provider's log shows one Sweepy at one version.
    "User-Agent": USER_AGENT,
    "Accept": "application/json",
}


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
    remote=False,
) -> Optional[dict]:
    """Build one row in the common schema, or ``None`` without a title and a link.

    This mirrors the row the free feeds build, with one deliberate difference:
    an aggregator returns local postings, so ``remote`` stays false unless the
    service says otherwise. Claiming every row is remote would put an onsite job
    in a remote-only sweep.
    """
    title = str(title or "").strip()
    url = str(url or "").strip()
    if not title or not url:
        return None
    place = str(location or "").strip()
    hybrid = "hybrid" in place.lower()
    return {
        "id": str(job_id or ""),
        "platform": platform,
        "url": url,
        "apply_url": str(apply_url or url).strip(),
        "title": title,
        "company": str(company or "").strip(),
        "location": place,
        "employment_type": _joined(employment_type),
        "posted_at": _date(posted_at),
        "description": html_to_text(description),
        "salary_min": _amount(salary_min),
        "salary_max": _amount(salary_max),
        "salary_currency": str(currency or "USD").strip() or "USD",
        "salary_period": str(salary_period or "yearly").strip() or "yearly",
        "remote": bool(remote),
        "workplace_type": "remote" if remote else ("hybrid" if hybrid else ""),
        "source": platform,
        "skills": _joined(skills) if skills else "",
    }

# Each entry names the environment variables it needs, where a person gets a
# key, and the request shape. A provider with no keys in the environment is
# never called.
PROVIDERS: Dict[str, dict] = {
    "adzuna": {
        "label": "Adzuna",
        "keys": ("ADZUNA_APP_ID", "ADZUNA_APP_KEY"),
        "signup": "https://developer.adzuna.com/",
        "note": "free developer key with a daily call limit",
    },
    "jooble": {
        "label": "Jooble",
        "keys": ("JOOBLE_API_KEY",),
        "signup": "https://jooble.org/api/about",
        "note": "free key on request",
    },
    "usajobs": {
        "label": "USAJobs",
        "keys": ("USAJOBS_API_KEY", "USAJOBS_EMAIL"),
        "signup": "https://developer.usajobs.gov/apirequest/",
        "note": "free federal key; the email is the registered address",
    },
    "findwork": {
        "label": "Findwork",
        "keys": ("FINDWORK_API_TOKEN",),
        "signup": "https://findwork.dev/developers/",
        "note": "free token",
    },
}

DEFAULT_KEYED_API_PROVIDERS: List[str] = []


def _keys_for(provider: str) -> Tuple[dict, List[str]]:
    """Return the values present in the environment and the names still missing."""
    spec = PROVIDERS.get(provider) or {}
    values, missing = {}, []
    for name in spec.get("keys") or ():
        value = os.environ.get(name, "").strip()
        if value:
            values[name] = value
        else:
            missing.append(name)
    return values, missing


def available_providers() -> List[str]:
    """Providers whose every environment variable is set, in catalogue order."""
    return [name for name in PROVIDERS if not _keys_for(name)[1]]


def describe() -> List[str]:
    """Return one line per service, so a user sees what is ready and what is not."""
    lines = []
    for name, spec in PROVIDERS.items():
        values, missing = _keys_for(name)
        if not missing:
            lines.append(f"{spec['label']}: ready ({', '.join(values)})")
        else:
            lines.append(
                f"{spec['label']}: needs {', '.join(missing)} - free key at {spec['signup']}"
            )
    return lines


def probe(provider: str, keyword: str = "administrative", limit: int = 3, timeout: float = 20.0) -> str:
    """Ask one service for a handful of rows and report what came back.

    A key that is present is not a key that works: a mistyped value, an expired
    token, and a service that moved its endpoint all look the same in a sweep.
    This is one real request, so the answer is the answer.
    """
    spec = PROVIDERS.get(provider)
    if not spec:
        return f"unknown service {provider!r}"
    values, missing = _keys_for(provider)
    if missing:
        return f"{spec['label']}: needs {', '.join(missing)} - free key at {spec['signup']}"
    fetch = FETCHERS.get(provider)
    if fetch is None:
        return f"{spec['label']}: no reader in this build"
    try:
        rows = fetch(values, keyword, "", limit, timeout)
    except Exception as exc:  # noqa: BLE001 - the reason is the answer
        return f"{spec['label']}: {_reason(exc)}"
    if not rows:
        return f"{spec['label']}: key accepted, no rows for {keyword!r}"
    return f"{spec['label']}: key accepted, {len(rows)} rows for {keyword!r}"


def _month(value) -> str:
    """Adzuna answers an RFC 3339 timestamp; keep the date part."""
    return _date(value) or str(value or "")[:10]


def _salary_period(*texts) -> str:
    """Name the pay unit a free-text salary field states, or the annual default."""
    lowered = " ".join(str(text or "").lower() for text in texts)
    if "hour" in lowered or "/hr" in lowered or "per hr" in lowered:
        return "hourly"
    if "month" in lowered:
        return "monthly"
    if "week" in lowered:
        return "weekly"
    if "day" in lowered:
        return "daily"
    return "yearly"


# ---------------------------------------------------------------------------
# Adzuna
# ---------------------------------------------------------------------------


def _read_adzuna(payload) -> Rows:
    rows = []
    for item in (payload or {}).get("results") or []:
        if not isinstance(item, dict):
            continue
        company = item.get("company") or {}
        if isinstance(company, dict):
            company = company.get("display_name") or ""
        location = item.get("location") or {}
        if isinstance(location, dict):
            location = location.get("display_name") or ""
        description = html_to_text(str(item.get("description") or ""))
        rows.append(
            _row(
                platform="Adzuna",
                title=item.get("title"),
                company=company,
                url=item.get("redirect_url"),
                description=description,
                location=location,
                posted_at=_month(item.get("created")),
                salary_min=_amount(item.get("salary_min")),
                salary_max=_amount(item.get("salary_max")),
                currency="USD",
                salary_period=_salary_period(item.get("salary_min"), item.get("salary_max")),
                employment_type=str(
                    (item.get("contract_time") or item.get("contract_type") or "")
                ).replace("_", " "),
                job_id=item.get("id"),
            )
        )
    return [row for row in rows if row]


def _fetch_adzuna(keys: dict, keyword: str, location: str, limit: int, timeout: float, country: str = ""):
    """Ask the Adzuna index for the profile's own country.

    Adzuna runs one index per country, and the country sits in the path, not in
    a parameter. Nailing it to ``us`` sent a Berlin or Madrid search to the
    American index, which returns American postings. A profile with no country
    keeps the old behaviour, so nothing that worked before changes.
    """
    code = adzuna_route(country) or "us"
    params = {
        "app_id": keys.get("ADZUNA_APP_ID", ""),
        "app_key": keys.get("ADZUNA_APP_KEY", ""),
        "what": keyword,
        "results_per_page": max(1, min(int(limit or 20), 50)),
        "content-type": "application/json",
    }
    if location:
        params["where"] = location
    response = requests.get(
        f"https://api.adzuna.com/v1/api/jobs/{code}/search/1",
        params=params,
        headers=_HEADERS,
        timeout=timeout,
    )
    response.raise_for_status()
    return response.json()


# ---------------------------------------------------------------------------
# Jooble
# ---------------------------------------------------------------------------


def _read_jooble(payload) -> Rows:
    rows = []
    for item in (payload or {}).get("jobs") or []:
        if not isinstance(item, dict):
            continue
        salary_text = str(item.get("salary") or "")
        rows.append(
            _row(
                platform="Jooble",
                title=item.get("title"),
                company=item.get("company"),
                url=item.get("link"),
                description=html_to_text(str(item.get("snippet") or "")),
                location=item.get("location"),
                posted_at=_date(item.get("updated")),
                employment_type=str(item.get("type") or ""),
                salary_period=_salary_period(salary_text),
                job_id=item.get("id"),
            )
        )
    return [row for row in rows if row]


def _fetch_jooble(
    keys: dict, keyword: str, location: str, limit: int, timeout: float, country: str = ""
):
    key = keys.get("JOOBLE_API_KEY", "")
    body = {"keywords": keyword, "page": "1"}
    if location:
        body["location"] = location
    response = requests.post(
        f"https://jooble.org/api/{key}", json=body, headers=_HEADERS, timeout=timeout
    )
    response.raise_for_status()
    return response.json()


# ---------------------------------------------------------------------------
# USAJobs
# ---------------------------------------------------------------------------


def _usajobs_location(descriptor: dict) -> str:
    display = str(descriptor.get("PositionLocationDisplay") or "").strip()
    if display:
        return display
    names = [
        str(item.get("LocationName") or "").strip()
        for item in descriptor.get("PositionLocation") or []
        if isinstance(item, dict)
    ]
    return " | ".join(name for name in names if name)


def _usajobs_pay(descriptor: dict) -> Tuple[float, float, str]:
    for item in descriptor.get("PositionRemuneration") or []:
        if not isinstance(item, dict):
            continue
        minimum = _amount(item.get("MinimumRange"))
        maximum = _amount(item.get("MaximumRange"))
        period = str(item.get("RateIntervalCode") or "")
        return minimum, maximum, _salary_period(period)
    return 0.0, 0.0, "yearly"


def _read_usajobs(payload) -> Rows:
    items = ((payload or {}).get("SearchResult") or {}).get("SearchResultItems") or []
    rows = []
    for item in items:
        descriptor = (item or {}).get("MatchedObjectDescriptor") or {}
        if not isinstance(descriptor, dict):
            continue
        details = (descriptor.get("UserArea") or {}).get("Details") or {}
        summary = details.get("JobSummary") or descriptor.get("QualificationSummary") or ""
        apply_urls = descriptor.get("ApplyURI") or []
        minimum, maximum, period = _usajobs_pay(descriptor)
        schedules = [
            str(entry.get("Name") or "")
            for entry in descriptor.get("PositionSchedule") or []
            if isinstance(entry, dict)
        ]
        rows.append(
            _row(
                platform="USAJobs",
                title=descriptor.get("PositionTitle"),
                company=descriptor.get("OrganizationName") or descriptor.get("DepartmentName"),
                url=descriptor.get("PositionURI"),
                apply_url=apply_urls[0] if apply_urls else "",
                description=html_to_text(str(summary)),
                location=_usajobs_location(descriptor),
                posted_at=_date(descriptor.get("PublicationStartDate")),
                salary_min=minimum,
                salary_max=maximum,
                salary_period=period,
                employment_type=", ".join(name for name in schedules if name),
                job_id=descriptor.get("PositionID"),
            )
        )
    return [row for row in rows if row]


def _fetch_usajobs(
    keys: dict, keyword: str, location: str, limit: int, timeout: float, country: str = ""
):
    params = {
        "Keyword": keyword,
        "ResultsPerPage": max(1, min(int(limit or 25), 500)),
    }
    if location:
        params["LocationName"] = location
    headers = {
        **_HEADERS,
        "Host": "data.usajobs.gov",
        "User-Agent": keys.get("USAJOBS_EMAIL", ""),
        "Authorization-Key": keys.get("USAJOBS_API_KEY", ""),
    }
    response = requests.get(
        "https://data.usajobs.gov/api/search", params=params, headers=headers, timeout=timeout
    )
    response.raise_for_status()
    return response.json()


# ---------------------------------------------------------------------------
# Findwork
# ---------------------------------------------------------------------------


def _read_findwork(payload) -> Rows:
    rows = []
    for item in (payload or {}).get("results") or []:
        if not isinstance(item, dict):
            continue
        rows.append(
            _row(
                platform="Findwork",
                title=item.get("role"),
                company=item.get("company_name"),
                url=item.get("url"),
                description=html_to_text(str(item.get("text") or "")),
                location=item.get("location") or ("Remote" if item.get("remote") else ""),
                posted_at=_date(item.get("date_posted")),
                remote=bool(item.get("remote")),
                job_id=item.get("id"),
                skills=item.get("keywords"),
            )
        )
    return [row for row in rows if row]


def _fetch_findwork(
    keys: dict, keyword: str, location: str, limit: int, timeout: float, country: str = ""
):
    params = {"search": keyword}
    if location:
        params["location"] = location
    headers = {
        **_HEADERS,
        "Authorization": f"Token {keys.get('FINDWORK_API_TOKEN', '')}",
    }
    response = requests.get(
        "https://findwork.dev/api/jobs/", params=params, headers=headers, timeout=timeout
    )
    response.raise_for_status()
    return response.json()


READERS = {
    "adzuna": _read_adzuna,
    "jooble": _read_jooble,
    "usajobs": _read_usajobs,
    "findwork": _read_findwork,
}

FETCHERS = {
    "adzuna": _fetch_adzuna,
    "jooble": _fetch_jooble,
    "usajobs": _fetch_usajobs,
    "findwork": _fetch_findwork,
}


def _reason(exc: Exception) -> str:
    """Name why a service returned nothing, in the words the other engines use."""
    status = getattr(getattr(exc, "response", None), "status_code", None)
    if status in (401, 403):
        return "key rejected"
    if status == 404:
        return "endpoint moved (404)"
    if status == 429:
        return "call limit reached (429)"
    if isinstance(exc, requests.Timeout):
        return "request timed out"
    return "request failed"


class KeyedApiAdapter(ScraperAdapter):
    """Four licensed aggregator APIs, each off until its key is in the environment."""

    name = "keyed_api"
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
            providers = list(DEFAULT_KEYED_API_PROVIDERS)
        if isinstance(providers, str):
            providers = [part.strip() for part in providers.split(",") if part.strip()]
        providers = [str(part).strip().lower() for part in providers if str(part).strip()]

        unknown = [name for name in providers if name not in PROVIDERS]
        if unknown:
            log.warning("keyed_api: ignoring unknown service(s): %s", ", ".join(unknown))

        platforms = cfg.get("platforms") or {}
        selected = [name for name in providers if name in PROVIDERS]
        if isinstance(platforms, dict):
            engine_boards = platforms.get("keyed_api")
            if isinstance(engine_boards, list):
                selected = [name for name in selected if name in engine_boards]
            selected = [name for name in selected if platforms.get(name, True) is not False]

        if not selected:
            raise ValueError(
                "providers must name at least one service; known services: "
                + ", ".join(PROVIDERS)
            )

        ready, unready = [], []
        for name in selected:
            keys, missing = _keys_for(name)
            if missing:
                unready.append((name, missing))
                continue
            ready.append(name)

        for name, missing in unready:
            spec = PROVIDERS[name]
            log.warning(
                "keyed_api: skipping %s because %s is unset; free key at %s",
                spec["label"],
                " and ".join(missing),
                spec["signup"],
            )

        if not ready:
            details = "; ".join(
                f"{PROVIDERS[name]['label']} needs {', '.join(missing)} ({PROVIDERS[name]['signup']})"
                for name, missing in unready
            )
            raise ValueError(
                "no key found for the requested service(s). Set the environment variable "
                "and run the sweep again: " + details
            )

        cfg["providers"] = ready
        cfg["keys"] = {name: _keys_for(name)[0] for name in ready}
        cfg["timeout"] = float(cfg.get("timeout") or 25)
        cfg["results_per_title"] = int(cfg.get("results_per_title") or 25)
        return cfg

    def scrape(self, query: dict, config: dict) -> pd.DataFrame:
        cfg = self.preflight(config)
        keyword = str(query.get("keywords") or "").strip()
        location = str(query.get("location") or "").strip()
        country = str(query.get("country") or "").strip().upper()
        limit = int(cfg.get("results_per_title") or 25)

        rows: Rows = []
        for provider in cfg["providers"]:
            keys = cfg["keys"].get(provider) or {}
            # Adzuna runs one index per country. Asking it for a country it does
            # not serve would return the American index, which reads as coverage
            # that does not exist, so the provider stands down and says why.
            if provider == "adzuna" and country and not adzuna_route(country):
                log.info("Adzuna has no site for %s; skipping it for this sweep.", country)
                self.record_issue(provider, f"no site for {country}")
                continue
            try:
                payload = FETCHERS[provider](
                    keys, keyword, location, limit, cfg["timeout"], country=country
                )
                rows.extend(READERS[provider](payload))
            except Exception as exc:  # one refused key never kills the sweep
                log.warning("keyed_api service %r failed: %s", provider, exc)
                self.record_issue(provider, _reason(exc))

        return pd.DataFrame(rows) if rows else pd.DataFrame()


__all__ = [
    "DEFAULT_KEYED_API_PROVIDERS",
    "KeyedApiAdapter",
    "PROVIDERS",
    "available_providers",
    "describe",
]
