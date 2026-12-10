"""African boards: the sites a Nigerian, Kenyan, South African, or Tunisian search lands on.

Africa has four Indeed sites for fifty-eight countries, so a profile outside
Egypt, Morocco, Nigeria, or South Africa reaches no country board at all. Three
boards answered a declared crawler with real postings, and one of them carries
three markets:

* ``mjm`` — MyJobMag. One markup, three sites: ``myjobmag.com`` (Nigeria),
  ``myjobmag.co.ke`` (Kenya), ``myjobmag.co.za`` (South Africa). A search page
  lists twenty cards, and each posting page carries a schema.org ``JobPosting``
  with the employer, the city, the region, the country, and the date.
* ``cj`` — CareerJunction, South Africa. Twenty-five cards a page with the pay
  range, the city, and the posted date printed in the card itself.
* ``tnj`` — Tanitjobs, Tunisia. Twenty-three cards a page, each naming the
  employer and the city.

Every request sends ``Sweepy/4.2`` unchanged. These three boards answer that
agent, so nothing here pretends to be a browser. The boards that refused are
named in the docs rather than worked around: Wuzzuf and Emploi.ma answer a
Cloudflare "Just a moment" page, Rekrute answers ``access denied``, and PNet
resets the connection. BrighterMonday renders its list in JavaScript with no
embedded postings, and BrighterMonday Tanzania now redirects to a recruitment
agency.

Jobberman used to be listed here as JavaScript-only. It is not: both the Ghana
and Nigeria sites answer a declared crawler with twenty cards a page, so the
reader lives in ``engine.sources.world_boards`` beside the other national
boards.

The rows land in the same shape the other readers return, so the orchestrator,
the filters, and the report treat these boards like any other source. They stay
off until a profile turns them on, which is the ``locale_boards`` contract.
"""

from __future__ import annotations

import logging
import re
from datetime import date, datetime, timedelta
from typing import List, Optional
from urllib.parse import quote_plus, urljoin

import requests
from bs4 import BeautifulSoup

from engine.sources._common import USER_AGENT, html_to_text

log = logging.getLogger("sweepy.engine.sources.africa_boards")

# The declared crawler the rest of the engine sends. Each of these three
# answered it with postings, so there is no reason to dress it up as a browser.
_HEADERS = {
    "User-Agent": USER_AGENT,
    "Accept": "text/html,application/xhtml+xml",
    "Accept-Language": "en,fr;q=0.8",
}

_MONTHS = {
    "january": 1, "february": 2, "march": 3, "april": 4, "may": 5, "june": 6,
    "july": 7, "august": 8, "september": 9, "october": 10, "november": 11, "december": 12,
    "jan": 1, "feb": 2, "mar": 3, "apr": 4, "jun": 6, "jul": 7, "aug": 8,
    "sep": 9, "sept": 9, "oct": 10, "nov": 11, "dec": 12,
}

# One markup, three hosts. The columns after the host are what the row needs to
# carry a currency and a country when the card itself names neither.
_MJM_HOSTS = {
    "NG": ("https://www.myjobmag.com", "NGN", "Nigeria"),
    "KE": ("https://www.myjobmag.co.ke", "KES", "Kenya"),
    "ZA": ("https://www.myjobmag.co.za", "ZAR", "South Africa"),
}

_CJ_HOME = "https://www.careerjunction.co.za"
_TNJ_HOME = "https://www.tanitjobs.com"

_PERIODS = {
    "per month": "month", "per hour": "hour", "per year": "year", "per annum": "year",
    "a month": "month", "an hour": "hour", "a year": "year",
}


def _iso(value: object) -> str:
    """A ``YYYY-MM-DD`` date from an ISO stamp, else ``""``."""
    text = str(value or "").strip()
    if not text:
        return ""
    try:
        return datetime.fromisoformat(text.replace("Z", "+00:00")).date().isoformat()
    except ValueError:
        return text[:10] if re.match(r"\d{4}-\d{2}-\d{2}", text) else ""


def _dmy(text: object) -> str:
    """``30 Nov 2026`` or ``27 November`` as ``YYYY-MM-DD``.

    A card that prints no year (``27 November``) is read as the most recent one
    that is not in the future, which is what a job board means by it.
    """
    match = re.search(r"(\d{1,2})\s+([A-Za-z]+)(?:\s+(\d{4}))?", str(text or ""))
    if not match or match.group(2).lower() not in _MONTHS:
        return ""
    day = int(match.group(1))
    month = _MONTHS[match.group(2).lower()]
    if match.group(3):
        year = int(match.group(3))
    else:
        today = date.today()
        year = today.year
        try:
            candidate = date(year, month, day)
        except ValueError:
            return ""
        if candidate > today + timedelta(days=1):
            year -= 1
    try:
        return date(year, month, day).isoformat()
    except ValueError:
        return ""


def _money(text: object) -> tuple:
    """The two figures a pay string prints, ignoring a reference number."""
    figures = []
    for chunk in re.findall(r"\d[\d,]*(?:\.\d+)?", str(text or "")):
        try:
            value = float(chunk.replace(",", ""))
        except ValueError:
            continue
        if value >= 100:
            figures.append(value)
    if not figures:
        return 0.0, 0.0
    if len(figures) == 1:
        return figures[0], figures[0]
    return min(figures[:2]), max(figures[:2])


def _period(text: object) -> str:
    lowered = " ".join(str(text or "").lower().split())
    for token, period in _PERIODS.items():
        if token in lowered:
            return period
    return ""


def _rand(text: object) -> float:
    """One rand figure: ``R50,000`` or ``50 000`` as a number, else ``0``."""
    digits = re.sub(r"[^\d]", "", str(text or ""))
    try:
        return float(digits) if digits else 0.0
    except ValueError:
        return 0.0


def _job_posting(soup: BeautifulSoup) -> dict:
    """The schema.org ``JobPosting`` a posting page publishes, else ``{}``."""
    import json

    for block in soup.find_all("script", {"type": "application/ld+json"}):
        raw = block.string or block.get_text() or ""
        try:
            payload = json.loads(raw)
        except ValueError:
            continue
        for item in payload if isinstance(payload, list) else [payload]:
            if isinstance(item, dict) and item.get("@type") == "JobPosting":
                return item
    return {}


def _posting_place(posting: dict, fallback_country: str) -> str:
    """``City, Region, Country`` from a posting's ``jobLocation``."""
    places = posting.get("jobLocation")
    if isinstance(places, dict):
        places = [places]
    for place in places or []:
        address = (place or {}).get("address") or {}
        parts = [
            str(address.get("addressLocality") or "").strip(),
            str(address.get("addressRegion") or "").strip(),
            str(address.get("addressCountry") or "").strip() or fallback_country,
        ]
        parts = [part for part in parts if part]
        if parts:
            return ", ".join(parts)
    return ""


def _posting_salary(posting: dict) -> tuple:
    """``(min, max, period)`` from a ``baseSalary`` block, else zeros."""
    salary = posting.get("baseSalary") or {}
    value = salary.get("value") if isinstance(salary, dict) else {}
    if not isinstance(value, dict):
        return 0.0, 0.0, ""
    try:
        low = float(value.get("minValue") or value.get("value") or 0)
    except (TypeError, ValueError):
        low = 0.0
    try:
        high = float(value.get("maxValue") or value.get("value") or 0)
    except (TypeError, ValueError):
        high = 0.0
    unit = str(value.get("unitText") or "").lower()
    period = {"hour": "hour", "day": "day", "week": "week", "month": "month", "year": "year"}.get(unit, "")
    return low, high, period


# ---------------------------------------------------------------------------
# MyJobMag: Nigeria, Kenya, South Africa
# ---------------------------------------------------------------------------


def _mjm_country(url: str) -> str:
    """Which MyJobMag site a posting URL belongs to."""
    host = str(url or "").lower()
    for code, (home, _currency, _name) in _MJM_HOSTS.items():
        if home.lower().split("//", 1)[-1] in host:
            return code
    return "NG"


def _mjm_row(card, country: str) -> Optional[dict]:
    heading = card.select_one("h2 a") or card.select_one("a[href*='/job/']")
    if heading is None:
        return None
    href = str(heading.get("href") or "").strip()
    label = re.sub(r"\s+", " ", heading.get_text(" ", strip=True))
    if not href or not label:
        return None
    home, currency, _name = _MJM_HOSTS.get(country, _MJM_HOSTS["NG"])
    title, _, company = label.rpartition(" at ")
    if not title:
        title, company = label, ""
    posted = card.select_one("#job-date")
    snippet = card.select_one(".job-desc")
    salary_text = card.select_one(".job-salary")
    low, high = _money(salary_text.get_text(" ", strip=True)) if salary_text else (0.0, 0.0)
    slug = href.rstrip("/").rsplit("/", 1)[-1]
    return {
        "id": slug,
        "platform": "MyJobMag",
        "url": urljoin(home, href),
        "apply_url": "",
        "title": title.strip(),
        "company": company.strip(),
        "location": "",
        "job_type": "",
        "date_posted": _dmy(posted.get_text(" ", strip=True)) if posted else "",
        "description": html_to_text(snippet.get_text(" ", strip=True)) if snippet else "",
        "min_amount": low,
        "max_amount": high,
        "currency": currency,
        "salary_period": "month" if low else "",
        "department": "",
        "remote": False,
        "workplace_type": "",
    }


def _mjm_search(title: str, location: str, limit: int, timeout: float, country: str = "") -> List[dict]:
    """One MyJobMag site answers nationwide, so the area filter does the cutting."""
    code = str(country or "").strip().upper()
    home, _currency, _name = _MJM_HOSTS.get(code, _MJM_HOSTS["NG"])
    url = f"{home}/search?q={quote_plus(str(title or ''))}"
    resp = requests.get(url, headers=_HEADERS, timeout=timeout)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")
    rows = [_mjm_row(card, code) for card in soup.select("li.job-list-li")]
    return [row for row in rows if row][: max(1, int(limit or 25))]


def _key_info(text: str, label: str, stops: tuple) -> str:
    """Read one field out of MyJobMag's ``Job Type ... Location ... Job Field`` line.

    The Kenyan and some Nigerian posting pages publish no schema block, so the
    city arrives in this run-on line instead. Everything after ``label`` up to
    the next field name is the value.
    """
    raw = re.sub(r"\s+", " ", str(text or ""))
    match = re.search(rf"\b{label}\b\s+(.+?)(?=\s+(?:{'|'.join(stops)})\b|$)", raw, re.I)
    return match.group(1).strip() if match else ""


def _mjm_detail(job: dict, timeout: float) -> tuple:
    """Fill the city, the country, and the body from the posting page."""
    url = str(job.get("url") or "")
    if not url:
        return job, False
    try:
        resp = requests.get(url, headers=_HEADERS, timeout=timeout)
        resp.raise_for_status()
    except Exception:  # noqa: BLE001 - a missing detail page never ends the sweep
        log.debug("MyJobMag detail failed for %s", url, exc_info=True)
        return job, True
    soup = BeautifulSoup(resp.text, "html.parser")
    posting = _job_posting(soup)
    country = _mjm_country(url)
    market = _MJM_HOSTS.get(country, _MJM_HOSTS["NG"])[2]
    updated = dict(job)

    if posting:
        place = _posting_place(posting, country)
        body = html_to_text(str(posting.get("description") or ""))
        low, high, period = _posting_salary(posting)
        organization = posting.get("hiringOrganization") or {}
        employment = posting.get("employmentType") or []
        if isinstance(employment, str):
            employment = [employment]
        if place:
            updated["location"] = place
        if body:
            updated["description"] = body
        if not updated.get("company"):
            updated["company"] = str((organization or {}).get("name") or "")
        if not updated.get("date_posted"):
            updated["date_posted"] = _iso(posting.get("datePosted"))
        updated["job_type"] = ", ".join(str(item) for item in employment if item) or updated.get("job_type") or ""
        if low:
            updated.update(
                {"min_amount": low, "max_amount": high or low, "salary_period": period or "month"}
            )

    # The city a page prints without a schema block, and the body that sits in
    # the readable container on the same pages.
    if not updated.get("location"):
        key_info = soup.select_one(".job-key-info")
        if key_info is not None:
            town = _key_info(
                key_info.get_text(" ", strip=True),
                "Location",
                ("Job Field", "Job Type", "Qualification", "Experience", "Salary"),
            )
            if town:
                updated["location"] = f"{town}, {market}"
    if len(str(updated.get("description") or "")) < 400:
        body_node = soup.select_one(".job-description") or soup.select_one(".job-details")
        body = html_to_text(body_node.get_text("\n", strip=True)) if body_node else ""
        if len(body) > len(str(updated.get("description") or "")):
            updated["description"] = body
    return updated, False


# ---------------------------------------------------------------------------
# CareerJunction: South Africa
# ---------------------------------------------------------------------------


def _cj_row(card) -> Optional[dict]:
    heading = card.select_one(".job-result-title h2 a")
    if heading is None:
        return None
    href = str(heading.get("href") or "").strip()
    title = re.sub(r"\s+", " ", heading.get_text(" ", strip=True))
    if not href or not title:
        return None
    company_node = card.select_one(".job-result-title h3 a")
    overview_node = card.select_one(".job-result-overview")
    overview = re.sub(r"\s+", " ", overview_node.get_text(" ", strip=True)) if overview_node else ""
    # CareerJunction prints the rand range only when the employer published one.
    # A card without pay carries the posting date and the job number instead, so
    # the currency symbol decides, not a bare number: reading every digit turned
    # ``Posted 30 Nov 2026 ... Job 2647677`` into a 2-million-rand salary.
    low = high = 0.0
    pay = re.match(r"R\s*([\d\s,]+)(?:\s*-\s*R?\s*([\d\s,]+))?", overview)
    if pay:
        low = _rand(pay.group(1))
        high = _rand(pay.group(2)) or low
    period = _period(overview) if low else ""
    where = ""
    match = re.search(r"position\s+(.+?)\s+Posted", overview, re.I)
    if match:
        where = match.group(1).strip()
    posted = ""
    match = re.search(r"Posted\s+(\d{1,2}\s+[A-Za-z]+\s+\d{4})", overview, re.I)
    if match:
        posted = _dmy(match.group(1))
    reference = str(card.select_one("[jobid]").get("jobid") if card.select_one("[jobid]") else "")
    slug = href.rsplit("/", 1)[-1].replace(".aspx", "")
    return {
        "id": reference or slug,
        "platform": "CareerJunction",
        "url": urljoin(_CJ_HOME, href),
        "apply_url": "",
        "title": title,
        "company": re.sub(r"\s+", " ", company_node.get_text(" ", strip=True)) if company_node else "",
        "location": f"{where}, South Africa" if where else "",
        "job_type": "Permanent" if "permanent" in overview.lower() else "",
        "date_posted": posted,
        "description": "",
        "min_amount": low,
        "max_amount": high,
        "currency": "ZAR",
        "salary_period": period if low else "",
        "department": "",
        "remote": False,
        "workplace_type": "",
    }


def _cj_search(title: str, location: str, limit: int, timeout: float) -> List[dict]:
    url = f"{_CJ_HOME}/jobs/results?keywords={quote_plus(str(title or ''))}"
    resp = requests.get(url, headers=_HEADERS, timeout=timeout)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")
    rows = [_cj_row(card) for card in soup.select(".job-result")]
    return [row for row in rows if row][: max(1, int(limit or 25))]


# ---------------------------------------------------------------------------
# Tanitjobs: Tunisia
# ---------------------------------------------------------------------------


def _tnj_row(card) -> Optional[dict]:
    heading = card.select_one(".sj-card-title a")
    if heading is None:
        return None
    href = str(heading.get("href") or "").strip()
    label = re.sub(r"\s+", " ", heading.get_text(" ", strip=True))
    if not href or not label:
        return None
    title, _, city = label.rpartition(" | ")
    if not title:
        title, city = label, ""
    company_node = card.select_one(".sj-card-company")
    company, where = "", ""
    if company_node is not None:
        parts = [part.strip() for part in company_node.get_text(" ", strip=True).split("·")]
        company = parts[0] if parts else ""
        where = parts[1].strip() if len(parts) > 1 else ""
    snippet = card.select_one(".sj-card-desc")
    return {
        "id": str(card.get("id") or href.rstrip("/").rsplit("/", 2)[-2]),
        "platform": "Tanitjobs",
        "url": href,
        "apply_url": "",
        "title": title.strip(),
        "company": company,
        "location": where or city,
        "job_type": "",
        "date_posted": "",
        "description": html_to_text(snippet.get_text(" ", strip=True)) if snippet else "",
        "min_amount": 0.0,
        "max_amount": 0.0,
        "currency": "TND",
        "salary_period": "",
        "department": "",
        "remote": False,
        "workplace_type": "",
    }


def _tnj_search(title: str, location: str, limit: int, timeout: float) -> List[dict]:
    """Tanitjobs searches on ``keywords[all_words]``.

    ``?q=`` looks like it works and does nothing: the page answers with its own
    default list, which is how a ``logistique`` search came back holding
    accountants. The parameter below is the one the site's own form posts.
    """
    url = f"{_TNJ_HOME}/jobs/?action=search&keywords%5Ball_words%5D={quote_plus(str(title or ''))}"
    resp = requests.get(url, headers=_HEADERS, timeout=timeout)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")
    rows = [_tnj_row(card) for card in soup.select(".sj-job-card")]
    return [row for row in rows if row][: max(1, int(limit or 25))]


# ---------------------------------------------------------------------------
# Registry
# ---------------------------------------------------------------------------


def _mjm_search_for(country: str):
    """MyJobMag needs to know which of its three sites to ask."""

    def _search(title: str, location: str, limit: int, timeout: float) -> List[dict]:
        return _mjm_search(title, location, limit, timeout, country=country)

    return _search


def _build_sites() -> dict:
    sites = {}
    for country, (home, _currency, label) in _MJM_HOSTS.items():
        # One entry per market, because the gate reads one country per site and
        # each site answers only for its own.
        sites[f"mjm:{country.lower()}"] = {
            "label": "MyJobMag",
            "countries": (country,),
            "search": _mjm_search_for(country),
            "detail": _mjm_detail,
            "homepage": home,
            "currency": _currency,
            "market": label,
        }
    sites["cj"] = {
        "label": "CareerJunction",
        "countries": ("ZA",),
        "search": _cj_search,
        "detail": None,
        "homepage": _CJ_HOME,
        "currency": "ZAR",
        "market": "South Africa",
    }
    sites["tnj"] = {
        "label": "Tanitjobs",
        "countries": ("TN",),
        "search": _tnj_search,
        "detail": None,
        "homepage": _TNJ_HOME,
        "currency": "TND",
        "market": "Tunisia",
    }
    return sites


AFRICA_SITES = _build_sites()


def site_ids() -> tuple:
    return tuple(AFRICA_SITES)


def serves(site: str, country: object) -> bool:
    spec = AFRICA_SITES.get(str(site or "").strip().lower())
    if not spec:
        return False
    return str(country or "").strip().upper() in spec["countries"]


def sites_for(country: object) -> tuple:
    code = str(country or "").strip().upper()
    return tuple(name for name, spec in AFRICA_SITES.items() if code in spec["countries"])


__all__ = ["AFRICA_SITES", "serves", "site_ids", "sites_for"]
