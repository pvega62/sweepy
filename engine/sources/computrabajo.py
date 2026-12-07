"""Computrabajo: the board a Dominican, Mexican, or Argentine search really reads.

One site per Latin American country, all on the same markup and the same
``/trabajo-de-<words>`` search shape, so a single reader covers eighteen markets
that no other free source in Sweepy reaches. A listing page carries twenty cards;
a posting page carries a schema.org ``JobPosting`` with the full body, which is
exactly the field a LinkedIn rate limit leaves empty.

The site answers 403 to a bare product token while its ``robots.txt`` allows every
search and posting path. The request below still names Sweepy: the leading
``Mozilla/5.0 (compatible; ...)`` token is the declared form, not a browser
impersonation, and no disallowed path is requested.

Each country's site prints the amounts in that country's currency, so a
``15,000.00 $ (Mensual)`` card in Santo Domingo is 15,000 DOP, not 15,000 USD.
"""

from __future__ import annotations

import json
import logging
import re
import time
import unicodedata
from datetime import date, timedelta
from typing import List, Optional
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup

from engine.sources._common import USER_AGENT, html_to_text, title_matches

log = logging.getLogger("sweepy.engine.sources.computrabajo")

# The country sites Computrabajo's own chooser links to, keyed by ISO code.
# Spain, Brazil, and Portugal are absent on purpose: their subdomains redirect
# to the chooser, so there is no local site to read.
SUBDOMAIN_BY_COUNTRY = {
    "AR": "ar",
    "BO": "bo",
    "CL": "cl",
    "CO": "co",
    "CR": "cr",
    "DO": "do",
    "EC": "ec",
    "GT": "gt",
    "HN": "hn",
    "MX": "mx",
    "NI": "ni",
    "PA": "pa",
    "PE": "pe",
    "PR": "pr",
    "PY": "py",
    "SV": "sv",
    "UY": "uy",
    "VE": "ve",
}

# ``Mozilla/5.0 (compatible; ...)`` is the crawler declaration Computrabajo
# accepts; the bare ``Sweepy/2.4`` token draws a 403 with no explanation.
_HEADERS = {
    "User-Agent": f"Mozilla/5.0 (compatible; {USER_AGENT})",
    "Accept-Language": "es,en;q=0.8",
}

_DETAIL_DELAY = 0.4
_REQUEST_DELAY = 0.2

_PERIODS = (
    ("anual", "year"),
    ("mensual", "month"),
    ("quincenal", "month"),
    ("catorcenal", "month"),
    ("semanal", "week"),
    ("diaria", "day"),
    ("diario", "day"),
    ("hora", "hour"),
)

_EMPLOYMENT = {
    "FULL_TIME": "Full-time",
    "PART_TIME": "Part-time",
    "CONTRACTOR": "Contract",
    "TEMPORARY": "Temporary",
    "INTERN": "Internship",
    "VOLUNTEER": "Volunteer",
    "PER_DIEM": "Per diem",
    "OTHER": "Other",
}

_MONTHS = {
    "enero": 1,
    "febrero": 2,
    "marzo": 3,
    "abril": 4,
    "mayo": 5,
    "junio": 6,
    "julio": 7,
    "agosto": 8,
    "septiembre": 9,
    "setiembre": 9,
    "octubre": 10,
    "noviembre": 11,
    "diciembre": 12,
}

_NUMBER_RE = re.compile(r"\d[\d.,]*")


def subdomain(country: object) -> str:
    """The Computrabajo subdomain for a country, or ``""`` when it has no site."""
    return SUBDOMAIN_BY_COUNTRY.get(str(country or "").strip().upper(), "")


def base_url(country: object) -> str:
    """The country's site root, or ``""`` when Computrabajo does not serve it."""
    sub = subdomain(country)
    return f"https://{sub}.computrabajo.com" if sub else ""


def slug(text: object) -> str:
    """Turn a title or a city into the words Computrabajo puts in its URLs.

    ``Encargado/a de tienda`` becomes ``encargadoa-de-tienda``: the site drops
    punctuation instead of turning it into a hyphen, and it strips the accents,
    so the same function serves a search title and a place name.
    """
    raw = unicodedata.normalize("NFKD", str(text or ""))
    ascii_text = "".join(char for char in raw if not unicodedata.combining(char))
    ascii_text = ascii_text.lower().replace(" ", "-")
    ascii_text = re.sub(r"[^a-z0-9-]", "", ascii_text)
    return re.sub(r"-{2,}", "-", ascii_text).strip("-")


def city_from(location: object, country: object = "") -> str:
    """The city part of a profile location, ready for a search URL.

    A profile writes ``Santo Domingo, Dominican Republic``, so the text before
    the first comma is the place. A location that is nothing but the country
    stays out: ``dominican-republic`` is not a city and would return nothing.
    """
    text = str(location or "").split(",")[0].strip()
    if not text:
        return ""
    label = ""
    try:
        from engine import countries as _registry

        label = str(_registry.country_name(str(country or "").strip().upper()) or "")
    except Exception:  # noqa: BLE001 - a missing registry is not a crawl error
        label = ""
    if label and text.casefold() == label.casefold():
        return ""
    return text


def search_path(title: object, city: object = "") -> str:
    """The search URL path for one title, scoped to a city when one is known."""
    words = slug(title)
    if not words:
        return ""
    path = f"/trabajo-de-{words}"
    place = slug(city)
    if place:
        path += f"-en-{place}"
    return path


def _number(raw: str) -> float:
    """Read a printed amount, whichever way the country writes its separators.

    ``15,000.00`` is fifteen thousand and ``1.500.000`` is a million and a half.
    The last separator present is the decimal one; the other groups thousands.
    """
    text = str(raw or "").strip().rstrip(".,")
    if not text:
        return 0.0
    if "," in text and "." in text:
        decimal = "," if text.rfind(",") > text.rfind(".") else "."
        thousands = "." if decimal == "," else ","
        text = text.replace(thousands, "").replace(decimal, ".")
    elif "," in text:
        head, _, tail = text.rpartition(",")
        text = f"{head}.{tail}" if len(tail) != 3 else text.replace(",", "")
    elif text.count(".") > 1:
        text = text.replace(".", "")
    try:
        return float(text)
    except ValueError:
        return 0.0


def _currency_for(text: str, country_code: str) -> str:
    """Read the currency a card prints, falling back to the country's own."""
    lowered = str(text or "").casefold()
    if "us$" in lowered or "usd" in lowered:
        return "USD"
    if "rd$" in lowered:
        return "DOP"
    if "€" in lowered or "eur" in lowered:
        return "EUR"
    if "r$" in lowered:
        return "BRL"
    return country_code


def _parse_salary(text: str, country_code: str = "") -> tuple:
    """Read a pay label such as ``15,000.00 $ (Mensual) + Comisiones``."""
    label = str(text or "").strip()
    if not label:
        return 0.0, 0.0, "year", ""
    amount = 0.0
    for match in _NUMBER_RE.finditer(label):
        candidate = _number(match.group(0))
        if candidate > amount:
            amount = candidate
    if amount <= 0:
        return 0.0, 0.0, "year", ""
    lowered = label.casefold()
    period = "year"
    for word, unit in _PERIODS:
        if word in lowered:
            period = unit
            break
    return amount, amount, period, _currency_for(label, country_code)


def _parse_date(text: str, today: Optional[date] = None) -> str:
    """Read a Spanish posting date into an ISO date, or return ``""``.

    The cards print ``Ayer``, ``Hace 5 días``, or ``8 de noviembre``. The month
    and day form carries no year, so it takes the current one and rolls back a
    year whenever that would put the posting in the future.
    """
    raw = re.sub(r"\s+", " ", str(text or "").strip().casefold())
    if not raw:
        return ""
    today = today or date.today()
    if raw.startswith("hoy"):
        return today.isoformat()
    if raw.startswith("ayer"):
        return (today - timedelta(days=1)).isoformat()
    match = re.search(r"hace\s+(\d+)\s*(?:d[íi]as?|d\b)", raw)
    if match:
        return (today - timedelta(days=int(match.group(1)))).isoformat()
    match = re.search(r"(\d{1,2})\s+de\s+([a-záéíóú]+)", raw)
    if match:
        month = _MONTHS.get(match.group(2))
        if month:
            try:
                found = date(today.year, month, int(match.group(1)))
            except ValueError:
                return ""
            if found > today:
                try:
                    found = date(today.year - 1, month, int(match.group(1)))
                except ValueError:
                    return ""
            return found.isoformat()
    return ""


def _company_from(card) -> str:
    """The employer a card names, which is sometimes hidden behind a label."""
    link = card.find("a", href=lambda href: bool(href) and "/empresas/" in href)
    if link is not None:
        name = link.get_text(" ", strip=True)
        if name:
            return name
    block = card.find("p", class_=lambda value: value and "dFlex" in value)
    if block is not None:
        return block.get_text(" ", strip=True)
    return ""


def _location_from(card) -> str:
    """The city line a card prints, which sits beside the company line.

    Both lines carry ``fs16 mt5``; the company line also carries ``dFlex`` and
    holds the employer link, so the city line is the one without it.
    """
    for block in card.find_all(
        "p", class_=lambda value: value and "fs16" in value and "mt5" in value
    ):
        if "dFlex" in " ".join(block.get("class") or []):
            continue
        text = block.get_text(" ", strip=True)
        if text:
            return text
    return ""


def _extras_from(card) -> tuple:
    """The salary text and the workplace label a card prints, if any.

    Both live in the same ``div.fs13.mt15`` block and are told apart by their
    icon: ``i_salary`` for pay, ``i_home`` for remote, ``i_home_office`` for a
    mixed arrangement.
    """
    salary = ""
    workplace = ""
    for span in card.find_all("span", class_=lambda value: value and "dIB" in value):
        icon = span.find("span", class_=lambda value: value and "icon" in value)
        icon_class = " ".join(icon.get("class") or []) if icon is not None else ""
        label = span.get_text(" ", strip=True)
        if "i_salary" in icon_class:
            salary = label
        elif "i_home_office" in icon_class:
            workplace = "Hybrid"
        elif "i_home" in icon_class:
            workplace = "Remote"
        elif "remoto" in label.casefold() or "teletrabajo" in label.casefold():
            workplace = "Remote"
    return salary, workplace


def _text_from(card, classes: tuple) -> str:
    block = card.find("p", class_=lambda value: value and all(item in value for item in classes))
    return block.get_text(" ", strip=True) if block is not None else ""


def parse_jobs(html: str, base_url: str = "", country: str = "") -> List[dict]:
    """Parse one Computrabajo listing page into the shared source job dicts.

    The parser is defensive on purpose: Computrabajo changes its markup without
    notice, so an unexpected card is skipped instead of failing the sweep.
    """
    soup = BeautifulSoup(html, "html.parser")
    parsed = urlparse(str(base_url or ""))
    root = f"{parsed.scheme}://{parsed.netloc}" if parsed.netloc else str(base_url or "").rstrip("/")
    currency = ""
    try:
        from engine import countries as _registry

        currency = str(_registry.currency(str(country or "").strip().upper()) or "")
    except Exception:  # noqa: BLE001 - a missing registry leaves the amount unpriced
        currency = ""

    jobs: List[dict] = []
    seen = set()
    for card in soup.find_all("article", class_="box_offer"):
        link = card.find("a", class_="js-o-link", href=True)
        if link is None:
            continue
        href = str(link.get("href") or "").split("#", 1)[0]
        if not href:
            continue
        if href.startswith("//"):
            href = "https:" + href
        elif href.startswith("/"):
            href = root + href
        if href in seen:
            continue
        title = link.get_text(" ", strip=True)
        if not title:
            continue
        seen.add(href)

        salary_text, workplace = _extras_from(card)
        min_amount, max_amount, period, pay_currency = _parse_salary(salary_text, currency)
        jobs.append(
            {
                "id": str(card.get("data-id") or ""),
                "platform": "Computrabajo",
                "url": href,
                "apply_url": "",
                "title": title,
                "company": _company_from(card),
                "location": _location_from(card),
                "job_type": "",
                "date_posted": _parse_date(_text_from(card, ("fs13", "fc_aux"))),
                "description": "",
                "min_amount": min_amount,
                "max_amount": max_amount,
                "currency": pay_currency or currency,
                "salary_period": period,
                "department": "",
                "remote": workplace in ("Remote", "Hybrid"),
                "workplace_type": workplace,
            }
        )
    return jobs


def parse_detail(html: str) -> dict:
    """Return the ``JobPosting`` JSON-LD block from a posting page."""
    soup = BeautifulSoup(html, "html.parser")
    for block in soup.find_all("script", type="application/ld+json"):
        raw = block.string or block.get_text() or ""
        try:
            data = json.loads(raw)
        except (TypeError, ValueError):
            continue
        nodes = data.get("@graph") if isinstance(data, dict) else None
        for node in nodes or [data]:
            if isinstance(node, dict) and node.get("@type") == "JobPosting":
                return node
    return {}


def _posting_location(posting: dict) -> str:
    place = posting.get("jobLocation")
    if isinstance(place, list):
        place = place[0] if place else {}
    address = (place or {}).get("address") if isinstance(place, dict) else {}
    if not isinstance(address, dict):
        return ""
    parts = [
        str(address.get("addressLocality") or "").strip(),
        str(address.get("addressRegion") or "").strip(),
    ]
    return ", ".join(part for part in parts if part)


def _posting_salary(posting: dict) -> tuple:
    """Read ``baseSalary``, which reads zero when the employer names no figure."""
    base = posting.get("baseSalary")
    if isinstance(base, list):
        base = base[0] if base else {}
    if not isinstance(base, dict):
        return 0.0, 0.0, "year", ""
    currency = str(base.get("currency") or posting.get("salaryCurrency") or "").strip().upper()
    value = base.get("value")
    if isinstance(value, list):
        value = value[0] if value else {}
    if not isinstance(value, dict):
        try:
            amount = float(value or 0)
        except (TypeError, ValueError):
            return 0.0, 0.0, "year", currency
        if amount <= 0:
            return 0.0, 0.0, "year", currency
        return amount, amount, "year", currency
    try:
        low = float(value.get("minValue") or value.get("value") or 0)
        high = float(value.get("maxValue") or value.get("value") or 0)
    except (TypeError, ValueError):
        return 0.0, 0.0, "year", currency
    if low <= 0 and high <= 0:
        return 0.0, 0.0, "year", currency
    unit = str(value.get("unitText") or "").casefold()
    period = {"hour": "hour", "day": "day", "week": "week", "month": "month"}.get(unit, "year")
    return min(low, high) or max(low, high), max(low, high), period, currency


def apply_detail(job: dict, html: str) -> dict:
    """Merge a posting page's ``JobPosting`` block into a listing card."""
    posting = parse_detail(html)
    if not posting:
        return job

    enriched = dict(job)
    body = html_to_text(posting.get("description") or "")
    if body.strip():
        enriched["description"] = body

    organization = posting.get("hiringOrganization") or {}
    if isinstance(organization, list):
        organization = organization[0] if organization else {}
    if not enriched.get("company") and isinstance(organization, dict):
        enriched["company"] = str(organization.get("name") or "").strip()

    location = _posting_location(posting)
    if not enriched.get("location") and location:
        enriched["location"] = location

    low, high, period, currency = _posting_salary(posting)
    if not enriched.get("min_amount") and not enriched.get("max_amount") and (low or high):
        enriched["min_amount"] = low
        enriched["max_amount"] = high
        enriched["salary_period"] = period
        if currency:
            enriched["currency"] = currency

    if not enriched.get("date_posted"):
        enriched["date_posted"] = str(posting.get("datePosted") or "")

    if not enriched.get("job_type"):
        employment = posting.get("employmentType") or ""
        if isinstance(employment, list):
            employment = employment[0] if employment else ""
        key = str(employment).strip().upper()
        enriched["job_type"] = _EMPLOYMENT.get(key, "")

    if str(posting.get("jobLocationType") or "").upper() == "TELECOMMUTE":
        enriched["remote"] = True
        if not enriched.get("workplace_type"):
            enriched["workplace_type"] = "Remote"

    return enriched


def _enrich(job: dict, timeout: float) -> tuple:
    """Fill one posting's body from its own page.

    Returns the job plus whether the site answered with a block, so the caller
    stops asking instead of spending a minute on refused requests.
    """
    url = job.get("url", "")
    if not url:
        return job, False
    if _DETAIL_DELAY:
        time.sleep(_DETAIL_DELAY)
    try:
        resp = requests.get(url, headers=_HEADERS, timeout=timeout)
    except requests.RequestException as exc:
        log.debug("Computrabajo detail fetch failed for %s: %s", url, exc)
        return job, False
    if resp.status_code in (403, 429, 503):
        log.debug("Computrabajo answered %s for %s", resp.status_code, url)
        return job, True
    try:
        resp.raise_for_status()
    except requests.RequestException as exc:
        log.debug("Computrabajo detail fetch failed for %s: %s", url, exc)
        return job, False
    try:
        return apply_detail(job, resp.text), False
    except Exception:  # noqa: BLE001 - one odd page must not end the sweep
        log.debug("Computrabajo detail parse failed for %s", url, exc_info=True)
        return job, False


def fetch_computrabajo(
    title: str,
    country: str,
    city: str = "",
    timeout: float = 20,
    *,
    titles: Optional[List[str]] = None,
    detail_pages: bool = True,
    max_details: int = 8,
) -> List[dict]:
    """Fetch one Computrabajo search and return its matching postings.

    ``max_details`` bounds this call only. ``discovery`` holds the sweep-wide
    allowance and passes down whatever is left, so six searches cannot multiply
    into six times the posting pages.

    A city-scoped search that finds nothing falls back to the whole country
    once: a profile writes ``Mexico City`` while the site indexes
    ``ciudad-de-mexico``, and a silent empty page would look like no hiring.
    """
    root = base_url(country)
    if not root:
        return []
    path = search_path(title, city)
    if not path:
        return []

    wanted = list(titles or []) or [title]
    url = root + path
    resp = requests.get(url, headers=_HEADERS, timeout=timeout)
    resp.raise_for_status()
    jobs = [job for job in parse_jobs(resp.text, url, country) if title_matches(job["title"], wanted)]

    if not jobs and city:
        wide_url = root + search_path(title)
        log.info("Computrabajo found nothing for %r in %s; asking the whole country.", title, city)
        if _REQUEST_DELAY:
            time.sleep(_REQUEST_DELAY)
        wide = requests.get(wide_url, headers=_HEADERS, timeout=timeout)
        wide.raise_for_status()
        jobs = [
            job for job in parse_jobs(wide.text, wide_url, country) if title_matches(job["title"], wanted)
        ]

    if not jobs or not detail_pages or max_details <= 0:
        return jobs

    kept: List[dict] = []
    for index, job in enumerate(jobs):
        if index >= max_details:
            kept.append(job)
            continue
        enriched, blocked = _enrich(job, timeout)
        kept.append(enriched)
        if blocked:
            log.info(
                "Computrabajo stopped answering posting pages; keeping listing data for %d postings.",
                len(jobs),
            )
            kept.extend(jobs[index + 1 :])
            break
    return kept
