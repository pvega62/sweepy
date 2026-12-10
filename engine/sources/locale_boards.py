"""Locale boards: the national job site a market actually reads.

Computrabajo proved the pattern for Latin America. This module carries the other
national boards, one backend per market, so a profile installs only the board its
own country reads:

* ``mcf`` — MyCareersFuture, Singapore's national portal. Open, no key, and
  salary is mandatory by law, so the pay range is structured rather than guessed.
* ``ba`` — the German Federal Employment Agency's Jobsuche. It answers with the
  client key its own web app sends, and holds the vacancies German employers
  report to the agency.

``engine.sources.africa_boards`` adds the four African markets that answered —
MyJobMag for Nigeria, Kenya, and South Africa, CareerJunction for South Africa,
and Tanitjobs for Tunisia — and merges into the same registry, so one config key
serves every market. ``engine.sources.world_boards`` adds ten more: Sweden,
Britain, Canada twice, Colombia, Brazil, the United Arab Emirates, Ghana,
Nigeria, Kenya, and Western Australia.

Each backend returns the same source-job dict the other readers return, so the
orchestrator, the filters, and the report treat these boards like any other.

The list is deliberately short. A board belongs here only after it answered a
real request with real postings; the ones that refused are named in the docs
instead of being guessed at. Every backend is off unless a profile turns it on,
because a Singapore profile should not pay for German requests.
"""

from __future__ import annotations

import base64
import logging
import re
from typing import List, Optional
from urllib.parse import quote

import requests

from engine.countries import city_candidates, resolve_region
from engine.locations import normalize_location
from engine.sources._common import USER_AGENT, html_to_text, title_matches
from engine.sources.africa_boards import AFRICA_SITES
from engine.sources.world_boards import WORLD_SITES

log = logging.getLogger("sweepy.engine.sources.locale_boards")

# A declared crawler, not a browser impersonation: the ``compatible`` form is
# the one these endpoints answer. hh.ru refused every declared agent outright,
# which is why it is absent — a 403 is an answer, not a parsing problem.
_HEADERS = {
    "User-Agent": f"Mozilla/5.0 (compatible; {USER_AGENT})",
    "Accept": "application/json",
}

BA_SEARCH = "https://rest.arbeitsagentur.de/jobboerse/jobsuche-service/pc/v6/jobs"
BA_DETAIL = "https://rest.arbeitsagentur.de/jobboerse/jobsuche-service/pc/v4/jobdetails"
BA_KEY = "jobboerse-jobsuche"  # the identifier the agency's own web app sends
MCF_SEARCH = "https://api.mycareersfuture.gov.sg/v2/jobs"
MCF_JOB = "https://www.mycareersfuture.gov.sg/job"

_PERIODS = {
    "monthly": "month",
    "annual": "year",
    "yearly": "year",
    "hourly": "hour",
    "daily": "day",
    "weekly": "week",
}

_BA_PERIODS = (
    ("std", "hour"),
    ("stunde", "hour"),
    ("monat", "month"),
    ("jahr", "year"),
    ("tag", "day"),
    ("woche", "week"),
)


def _amounts(text: str) -> tuple:
    """Read the two euro figures a German pay string carries, if any."""
    raw = str(text or "")
    figures = [float(value.replace(".", "").replace(",", ".")) for value in re.findall(r"\d[\d.,]*", raw)]
    figures = [value for value in figures if value > 0]
    if not figures:
        return 0.0, 0.0
    if len(figures) == 1:
        return figures[0], figures[0]
    return min(figures[:2]), max(figures[:2])


def _ba_period(text: str) -> str:
    lowered = str(text or "").lower()
    for token, period in _BA_PERIODS:
        if token in lowered:
            return period
    return ""


def _clean_district(label: str) -> str:
    """``D22 Jurong, Jurong Island, Tuas`` prints its district code first."""
    text = str(label or "").strip()
    return re.sub(r"^D\d+\s+", "", text)


def _mcf_location(record: dict) -> str:
    """Name the district and the country.

    The portal prints a planning district, not a city: ``Jurong, Jurong Island,
    Tuas``. Without the country on the end, the area filter reads a Singapore
    posting as somewhere else and drops it, which is how 27 of 48 vanished.
    """
    address = record.get("address") or {}
    districts = address.get("districts") or []
    if isinstance(districts, list) and districts:
        name = _clean_district((districts[0] or {}).get("location"))
        if name:
            return f"{name}, Singapore"
    return "Singapore"


def _mcf_row(record: dict) -> Optional[dict]:
    uuid = str(record.get("uuid") or "").strip()
    title = str(record.get("title") or "").strip()
    if not uuid or not title:
        return None
    salary = record.get("salary") or {}
    period = _PERIODS.get(str((salary.get("type") or {}).get("salaryType") or "").lower(), "")
    company = record.get("postedCompany") or record.get("hiringCompany") or {}
    categories = record.get("categories") or []
    employment = [
        str((item or {}).get("employmentType") or "")
        for item in record.get("employmentTypes") or []
        if (item or {}).get("employmentType")
    ]
    metadata = record.get("metadata") or {}
    return {
        "id": uuid,
        "platform": "MyCareersFuture",
        "url": f"{MCF_JOB}/{uuid}",
        "apply_url": "",
        "title": title,
        "company": str(company.get("name") or ""),
        "location": _mcf_location(record),
        "job_type": ", ".join(employment),
        "date_posted": str(metadata.get("newPostingDate") or metadata.get("originalPostingDate") or ""),
        "description": html_to_text(str(record.get("description") or "")),
        "min_amount": float(salary.get("minimum") or 0),
        "max_amount": float(salary.get("maximum") or 0),
        "currency": "SGD",
        "salary_period": period,
        "department": str((categories[0] or {}).get("category") or "") if categories else "",
        "remote": False,
        "workplace_type": "",
    }


def _ba_location(record: dict) -> str:
    places = record.get("stellenlokationen") or []
    if not places:
        return ""
    address = (places[0] or {}).get("adresse") or {}
    town = str(address.get("ort") or "").strip()
    return town


def _ba_row(record: dict) -> Optional[dict]:
    reference = str(record.get("referenznummer") or "").strip()
    title = str(record.get("stellenangebotsTitel") or "").strip()
    if not reference or not title:
        return None
    pay_text = str(record.get("verguetungsangabe") or "")
    minimum, maximum = _amounts(pay_text) if pay_text.upper() != "KEINE_ANGABEN" else (0.0, 0.0)
    period = _ba_period(pay_text) if minimum else ""
    if minimum and not period:
        period = "month"
    full_time = bool(record.get("arbeitszeitVollzeit"))
    return {
        "id": reference,
        "platform": "Arbeitsagentur",
        "url": f"https://www.arbeitsagentur.de/jobsuche/jobdetail/{quote(reference, safe='')}",
        "apply_url": "",
        "title": title,
        "company": str(record.get("firma") or ""),
        "location": _ba_location(record),
        "job_type": "Full-time" if full_time else "",
        "date_posted": str(record.get("datumErsteVeroeffentlichung") or ""),
        "description": "",
        "min_amount": minimum,
        "max_amount": maximum,
        "currency": "EUR",
        "salary_period": period,
        "department": "",
        "remote": False,
        "workplace_type": "",
    }


def _mcf_search(title: str, location: str, limit: int, timeout: float) -> List[dict]:
    params = {"search": title, "limit": max(1, min(int(limit or 20), 100)), "page": 0}
    resp = requests.get(MCF_SEARCH, params=params, headers=_HEADERS, timeout=timeout)
    resp.raise_for_status()
    payload = resp.json()
    rows = [_mcf_row(item) for item in payload.get("results") or [] if isinstance(item, dict)]
    return [row for row in rows if row]


def _ba_search(title: str, location: str, limit: int, timeout: float) -> List[dict]:
    params = {"was": title, "size": max(1, min(int(limit or 20), 100)), "page": 1}
    if location:
        params["wo"] = location
    resp = requests.get(
        BA_SEARCH, params=params, headers={**_HEADERS, "X-API-Key": BA_KEY}, timeout=timeout
    )
    resp.raise_for_status()
    payload = resp.json()
    rows = [_ba_row(item) for item in payload.get("ergebnisliste") or [] if isinstance(item, dict)]
    return [row for row in rows if row]


def _ba_detail(job: dict, timeout: float) -> tuple:
    """Fill the German posting body from the detail endpoint."""
    reference = str(job.get("id") or "")
    if not reference:
        return job, False
    encoded = base64.b64encode(reference.encode("utf-8")).decode("utf-8")
    try:
        resp = requests.get(
            f"{BA_DETAIL}/{encoded}",
            headers={**_HEADERS, "X-API-Key": BA_KEY},
            timeout=timeout,
        )
        resp.raise_for_status()
        body = str((resp.json() or {}).get("stellenangebotsBeschreibung") or "").strip()
    except Exception:  # noqa: BLE001 - a missing body never ends the sweep
        log.debug("Arbeitsagentur detail failed for %s", reference, exc_info=True)
        return job, True
    if body:
        job = {**job, "description": body}
    return job, False


# ``countries`` is the list each backend actually serves. The Discovery block
# reads it so a profile in another market never pays for the request. The
# African boards register themselves from their own module, so a market with
# HTML cards and a market with a JSON endpoint share one config key.
LOCALE_SITES = {
    "mcf": {
        "label": "MyCareersFuture",
        "countries": ("SG",),
        "search": _mcf_search,
        "detail": None,
        "homepage": "https://www.mycareersfuture.gov.sg",
        "currency": "SGD",
        "market": "Singapore",
        # One answer is 135 to 253 KB of JSON and lands in 8.0 to 13.2 seconds
        # from this network, so the shared 20-second default sat one slow minute
        # away from a read timeout. On 2026-12-01 all six Singapore queries
        # expired at 20 seconds, two failures in a row stopped the board for the
        # rest of the sweep, and a Singapore report read as a country with no
        # postings. The board is alive; it is just slow, so it gets the time.
        "timeout": 45,
    },
    "ba": {
        "label": "Arbeitsagentur Jobsuche",
        "countries": ("DE",),
        "search": _ba_search,
        "detail": _ba_detail,
        "homepage": "https://www.arbeitsagentur.de/jobsuche",
        "currency": "EUR",
        "market": "Germany",
    },
    **AFRICA_SITES,
    **WORLD_SITES,
}


def site_ids() -> tuple:
    return tuple(LOCALE_SITES)


def city_hint(location: object) -> str:
    """The city a ``City, Country`` or ``City, ST`` location leads with.

    A postal code is not a city, so a location that starts with one returns
    nothing and the board answers nationwide instead of guessing.
    """
    head = str(location or "").split(",", 1)[0].strip()
    if not head or head.replace(" ", "").isdigit():
        return ""
    return head


def serves(site: str, country: object) -> bool:
    """Whether one board covers a country."""
    spec = LOCALE_SITES.get(str(site or "").strip().lower())
    if not spec:
        return False
    return str(country or "").strip().upper() in spec["countries"]


def sites_for(country: object) -> tuple:
    """Every board that serves a country, in declaration order."""
    code = str(country or "").strip().upper()
    return tuple(name for name, spec in LOCALE_SITES.items() if code in spec["countries"])


def searches_head_word(site: str) -> bool:
    """Whether a board indexes single words instead of phrases.

    Jobs WA ORs the words of a query and then the row filter demands the whole
    phrase, so ``sales associate`` bought five cards about magistrates and kept
    none. A board that declares this flag gets the word that leads each profile
    title instead: ``sales`` returned twelve cards and kept two.
    """
    spec = LOCALE_SITES.get(str(site or "").strip().lower()) or {}
    return bool(spec.get("head_word"))


def site_aliases(site: str) -> tuple:
    """The words a board prints for a job the profile names another way."""
    spec = LOCALE_SITES.get(str(site or "").strip().lower()) or {}
    return tuple(str(term).strip() for term in (spec.get("aliases") or ()) if str(term).strip())


def site_timeout(site: str, default: float = 20) -> float:
    """How long one board gets per request.

    Bayt answers a search page in about 23 seconds from this network, so the
    20-second default expired on every call and the two-strike guard dropped
    the board before it returned a row.
    """
    spec = LOCALE_SITES.get(str(site or "").strip().lower()) or {}
    try:
        return float(spec.get("timeout") or default)
    except (TypeError, ValueError):
        return float(default)


def place_state(location: object, country: object = "") -> str:
    """The subdivision a place sits in, when the data can prove one.

    ``Perth, Western Australia`` names the state outright. ``Sydney, Australia``
    does not, so the bundled city table supplies New South Wales. A place the
    tables cannot put anywhere returns an empty string, and a board keeps
    answering, because guessing costs a real market.
    """
    text = str(location or "").strip()
    if not text:
        return ""
    parsed = normalize_location(text)
    named = [str(item).strip().upper() for item in parsed.get("regions") or [] if str(item).strip()]
    if named:
        return named[0]
    code = str(country or parsed.get("country") or "").strip().upper()
    for city in parsed.get("cities") or []:
        for owner, region, *_rest in city_candidates(city):
            if code and owner != code:
                continue
            found, _owner = resolve_region(region, owner)
            if found:
                return found
    return ""


def serves_place(site: str, country: object, location: object = "") -> bool:
    """Whether a board covers this place, not only this country.

    Jobs WA is Western Australia's government board, and it declared only
    ``AU``. A Sydney profile read it, spent two requests, and collected three
    Perth postings labelled ``Western Australia, Australia``; the sweep's
    "show everything rather than nothing" guard then handed them back, because
    the area filter had dropped all three.
    """
    if not serves(site, country):
        return False
    spec = LOCALE_SITES.get(str(site or "").strip().lower()) or {}
    regions = tuple(str(item).strip().upper() for item in (spec.get("regions") or ()))
    if not regions:
        return True
    state = place_state(location, country)
    return not state or state in regions


def fetch_locale_site(
    site: str,
    title: str,
    country: object,
    location: str = "",
    timeout: Optional[float] = None,
    *,
    titles: Optional[List[str]] = None,
    detail_pages: bool = True,
    max_details: int = 4,
) -> List[dict]:
    """Fetch one locale board's search and return its matching postings.

    ``max_details`` counts posting pages, the way the Computrabajo reader counts
    them, so a default never turns into a per-query multiplication. A caller that
    passes no timeout gets the board's own, because a market that answers in 23
    seconds is not broken; it is just slower than the shared default.
    """
    name = str(site or "").strip().lower()
    spec = LOCALE_SITES.get(name)
    if not spec or not serves(name, country):
        return []

    span = site_timeout(name) if timeout is None else float(timeout)
    wanted = [str(term).strip() for term in (titles or []) if str(term).strip()] or [title]
    jobs = [job for job in spec["search"](title, location, 25, span) if title_matches(job["title"], wanted)]
    if not jobs or not detail_pages or max_details <= 0 or spec["detail"] is None:
        return jobs

    kept: List[dict] = []
    for index, job in enumerate(jobs):
        if index >= max_details:
            kept.append(job)
            continue
        enriched, failed = spec["detail"](job, span)
        kept.append(enriched)
        if failed:
            kept.extend(jobs[index + 1 :])
            break
    return kept


__all__ = [
    "LOCALE_SITES",
    "fetch_locale_site",
    "place_state",
    "searches_head_word",
    "serves",
    "serves_place",
    "site_aliases",
    "site_ids",
    "site_timeout",
    "sites_for",
]
