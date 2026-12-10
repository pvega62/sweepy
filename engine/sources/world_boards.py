"""World boards: twelve national sites that answered a declared crawler.

``locale_boards`` carries Singapore and Germany. ``africa_boards`` carries
Nigeria, Kenya, South Africa, and Tunisia. This module carries the rest of the
map, one backend per board, and merges into the same registry:

* ``jobtech`` — Sweden. Arbetsformedlingen's public job search API, no key, and
  the largest structured feed in the Nordics.
* ``reed`` — United Kingdom. Twenty-seven cards a page with the pay range, the
  town, and the poster printed in the card.
* ``jobbank`` — Canada. The federal Job Bank, twenty-five cards a page, pay and
  town in the card.
* ``talentca`` — Canada. Talent.com's Canadian index, twenty cards with the
  pay range on each.
* ``eluta`` — Canada. Twenty cards a page with the employer, the town, and the
  pay range printed on the card.
* ``alberta`` — Alberta. The provincial board, fifty rows a page, no employer
  because the province is the employer.
* ``bandana`` — United States. A local-first index whose search needs a city
  centre and whose rows need one page read each for a title.
* ``elempleo`` — Colombia. Twenty cards a page with the employer and a relative
  posted date.
* ``empregos`` — Brazil. Twenty cards a page with the employer on each.
* ``bayt`` — United Arab Emirates. Bayt prints the city, the country, and the
  pay range on the card.
* ``jbm:gh`` and ``jbm:ng`` — Jobberman Ghana and Nigeria, twenty cards a page.
* ``jwk`` — Jobweb Kenya. Twenty-four cards a page with the town and the date.
* ``jobswa`` — Western Australia. The state government board, server-rendered
  once the shape of the search form is sent back with the request.
* ``ethical`` — Australia. The national nonprofit board, thirty cards a page
  with the region, the suburb, and the employer printed on each. It is the only
  readable board that covers Sydney and Melbourne.
* ``qldjob`` — Queensland. The state government board, read through the results
  endpoint its search form posts to. Public-sector titles, and one sales role in
  the whole state.

Every request sends ``Sweepy/4.2`` unchanged. The boards that refused are named
instead of worked around, because a refusal is an answer: SEEK, CareerOne,
Indeed's web page, Adzuna's web page, I Work for NSW, and Jobs TAS answer 403 to
a declared agent; Jora, Workforce Australia, and Career VIC disallow their
search paths in robots.txt; APS Jobs answers 404; Careerjet serves a page with
no posting. OCC Mundial, Catho, Pracuj, CV-Library, Monster, Snagajob,
CareerBuilder, TopCV, JobStreet, and JobsDB answer 403; Dice, USAJOBS, HelloWork,
and GaijinPot disallow their search paths in robots.txt; Totaljobs and IrishJobs
time out; Jobindex renders its list in the browser; Bumeran, Zonajobs, Laborum,
Aptitus, and Vag.com.br answer with a shell that carries no posting.

A profile still installs only the boards its own country reads, because every
entry is off until ``sources.locale_boards.enabled`` turns it on.
"""

from __future__ import annotations

import json
import logging
import re
import ssl
import unicodedata
from datetime import date, datetime, timedelta
from typing import List, Optional
from urllib.parse import quote_plus, urljoin

import requests
from bs4 import BeautifulSoup
from requests.adapters import HTTPAdapter

from engine.countries import city_candidates
from engine.sources._common import USER_AGENT, html_to_text

log = logging.getLogger("sweepy.engine.sources.world_boards")

_HEADERS = {
    "User-Agent": USER_AGENT,
    "Accept": "text/html,application/xhtml+xml,application/json;q=0.9",
    "Accept-Language": "en;q=0.8",
}

_MONTHS = {
    "january": 1, "february": 2, "march": 3, "april": 4, "may": 5, "june": 6,
    "july": 7, "august": 8, "september": 9, "october": 10, "november": 11, "december": 12,
    "jan": 1, "feb": 2, "mar": 3, "apr": 4, "jun": 6, "jul": 7, "aug": 8,
    "sep": 9, "sept": 9, "oct": 10, "nov": 11, "dec": 12,
}

_PERIODS = (
    ("per annum", "year"),
    ("per year", "year"),
    ("a year", "year"),
    ("yearly", "year"),
    ("/yr", "year"),
    ("/year", "year"),
    ("per month", "month"),
    ("a month", "month"),
    ("monthly", "month"),
    ("/mo", "month"),
    ("/month", "month"),
    ("per week", "week"),
    ("a week", "week"),
    ("weekly", "week"),
    ("/wk", "week"),
    ("/week", "week"),
    ("per day", "day"),
    ("a day", "day"),
    ("daily", "day"),
    ("/day", "day"),
    ("per hour", "hour"),
    ("an hour", "hour"),
    ("hourly", "hour"),
    ("/hr", "hour"),
    ("/hour", "hour"),
)

_JOB_TYPES = (
    "full time", "part time", "contract", "permanent", "temporary", "internship",
    "freelance", "casual", "remote",
)


def _clean(value: object) -> str:
    return re.sub(r"\s+", " ", str(value or "")).strip()


def _slug(title: str) -> str:
    """``Sales Assistant`` as ``sales-assistant``, accents folded."""
    folded = unicodedata.normalize("NFKD", str(title or ""))
    folded = "".join(char for char in folded if not unicodedata.combining(char))
    return re.sub(r"[^a-z0-9]+", "-", folded.lower()).strip("-")


def _money(text: object, floor: float = 100) -> tuple:
    """The two figures a pay string prints, ignoring a reference number."""
    figures = []
    for chunk in re.findall(r"\d[\d,]*(?:\.\d+)?", str(text or "")):
        try:
            value = float(chunk.replace(",", ""))
        except ValueError:
            continue
        if value >= floor:
            figures.append(value)
    if not figures:
        return 0.0, 0.0
    if len(figures) == 1:
        return figures[0], figures[0]
    return min(figures[:2]), max(figures[:2])


def _period(text: object) -> str:
    lowered = " ".join(str(text or "").lower().split())
    for token, period in _PERIODS:
        if token in lowered:
            return period
    return ""


def _month_day(text: object) -> str:
    """``28 October`` or ``November 27, 2026`` as ``YYYY-MM-DD``.

    A card that prints no year is read as the most recent one that is not in
    the future, which is what a job board means by it.
    """
    raw = _clean(text)
    match = re.search(r"(\d{1,2})\s+([A-Za-z]+)(?:\s+(\d{4}))?", raw)
    if match and match.group(2).lower() in _MONTHS:
        day, month, year = int(match.group(1)), _MONTHS[match.group(2).lower()], match.group(3)
    else:
        match = re.search(r"([A-Za-z]+)\s+(\d{1,2}),?\s+(\d{4})", raw)
        if not match or match.group(1).lower() not in _MONTHS:
            return ""
        month, day, year = _MONTHS[match.group(1).lower()], int(match.group(2)), match.group(3)
    if year:
        try:
            return date(int(year), month, day).isoformat()
        except ValueError:
            return ""
    today = date.today()
    try:
        candidate = date(today.year, month, day)
    except ValueError:
        return ""
    return (candidate if candidate <= today + timedelta(days=1) else date(today.year - 1, month, day)).isoformat()


def _ago(text: object) -> str:
    """``Posted 5 days ago`` or ``Hace 1 semana`` as ``YYYY-MM-DD``."""
    raw = " ".join(str(text or "").lower().split())
    match = re.search(r"(\d+)\s*(hour|day|week|month|minute|hora|d[ií]a|semana|mes|minuto)", raw)
    if not match:
        return ""
    amount = int(match.group(1))
    unit = match.group(2)
    days = {
        "hour": 0, "hora": 0, "minute": 0, "minuto": 0,
        "day": 1, "día": 1, "dia": 1,
        "week": 7, "semana": 7,
        "month": 30, "mes": 30,
    }.get(unit, 0)
    return (date.today() - timedelta(days=amount * days)).isoformat()


def _row_blank() -> dict:
    """The fields every reader returns, so one shape reaches the report."""
    return {
        "id": "",
        "platform": "",
        "url": "",
        "apply_url": "",
        "title": "",
        "company": "",
        "location": "",
        "job_type": "",
        "date_posted": "",
        "description": "",
        "min_amount": 0.0,
        "max_amount": 0.0,
        "currency": "",
        "salary_period": "",
        "department": "",
        "remote": False,
        "workplace_type": "",
    }


# ---------------------------------------------------------------------------
# Sweden: Arbetsformedlingen, through the public JobTech search API
# ---------------------------------------------------------------------------


def _jobtech_row(record: dict) -> Optional[dict]:
    identifier = _clean(record.get("id"))
    title = _clean(record.get("headline"))
    if not identifier or not title:
        return None
    address = record.get("workplace_address") or {}
    place = ", ".join(
        part for part in (
            _clean(address.get("municipality")),
            _clean(address.get("region")),
            _clean(address.get("country")),
        ) if part
    )
    model = _clean((record.get("workplace_model") or {}).get("label")).lower()
    employer = record.get("employer") or {}
    employment = _clean((record.get("employment_type") or {}).get("label"))
    row = _row_blank()
    row.update(
        {
            "id": identifier,
            "platform": "Arbetsformedlingen",
            "url": _clean(record.get("webpage_url")) or f"https://arbetsformedlingen.se/platsbanken/annonser/{identifier}",
            "title": title,
            "company": _clean(employer.get("name")),
            "location": place,
            "job_type": employment,
            "date_posted": _clean(record.get("publication_date"))[:10],
            "description": _clean((record.get("description") or {}).get("text")),
            "currency": "SEK",
            "remote": "distans" in model or _clean(employer.get("workplace")).lower() == "distans",
            "workplace_type": "remote" if "distans" in model else "",
            "department": _clean((record.get("occupation") or {}).get("label")),
        }
    )
    return row


def _jobtech_search(title: str, location: str, limit: int, timeout: float) -> List[dict]:
    params = {"q": str(title or ""), "limit": max(1, min(int(limit or 20), 100))}
    resp = requests.get(
        "https://jobsearch.api.jobtechdev.se/search",
        params=params,
        headers={**_HEADERS, "Accept": "application/json"},
        timeout=timeout,
    )
    resp.raise_for_status()
    rows = [_jobtech_row(item) for item in (resp.json() or {}).get("hits") or [] if isinstance(item, dict)]
    return [row for row in rows if row]


# ---------------------------------------------------------------------------
# United Kingdom: Reed
# ---------------------------------------------------------------------------


def _reed_row(card) -> Optional[dict]:
    anchor = card.select_one('h2 a[href*="/jobs/"]')
    if anchor is None:
        return None
    href = _clean(anchor.get("href")).split("?")[0]
    title = _clean(anchor.get("title")) or _clean(anchor.get_text(" ", strip=True))
    if not href or not title:
        return None
    posted = card.select_one('[data-qa="job-posted-by"]')
    posted_text = _clean(posted.get_text(" ", strip=True)) if posted else ""
    company = ""
    mark = posted_text.lower().rfind(" by ")
    if mark != -1:
        company = posted_text[mark + 4 :].strip()
        posted_text = posted_text[:mark].strip()
    salary_node = card.select_one('[data-qa="job-metadata-salary"]')
    salary_text = _clean(salary_node.get_text(" ", strip=True)) if salary_node else ""
    location_node = card.select_one('[data-qa="job-metadata-location"]')
    low, high = _money(salary_text, floor=1)
    identifier = _clean(card.get("data-id")).replace("job", "")
    row = _row_blank()
    row.update(
        {
            "id": identifier or href.rsplit("/", 1)[-1],
            "platform": "Reed",
            "url": urljoin("https://www.reed.co.uk", href),
            "title": title,
            "company": company,
            "location": _clean(location_node.get_text(" ", strip=True)) if location_node else "",
            "date_posted": _month_day(posted_text),
            "min_amount": low,
            "max_amount": high,
            "currency": "GBP",
            "salary_period": _period(salary_text) if low else "",
            "description": re.sub(r"^Job hidden\.\s*Undo\s*", "", _clean(card.get_text(" ", strip=True)))[:600],
        }
    )
    return row


def _reed_search(title: str, location: str, limit: int, timeout: float) -> List[dict]:
    """Reed answers both ``/jobs/sales-jobs`` and the keyword parameter."""
    keyword = str(title or "").strip()
    url = f"https://www.reed.co.uk/jobs/{quote_plus(_slug(keyword))}-jobs"
    if location:
        url += f"?locationName={quote_plus(str(location))}"
    resp = requests.get(url, headers=_HEADERS, timeout=timeout)
    if resp.status_code >= 400:
        resp = requests.get(
            "https://www.reed.co.uk/jobs",
            params={"keywords": keyword, "locationName": location or ""},
            headers=_HEADERS,
            timeout=timeout,
        )
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")
    rows = [_reed_row(card) for card in soup.select('article[data-qa="job-card"]')]
    return [row for row in rows if row][: max(1, int(limit or 25))]


# ---------------------------------------------------------------------------
# Canada: Job Bank, then Talent.com
# ---------------------------------------------------------------------------


def _jobbank_row(article) -> Optional[dict]:
    link = article.select_one("a.resultJobItem") or article.find("a", href=re.compile(r"/jobsearch/jobposting/"))
    if link is None:
        return None
    href = _clean(link.get("href"))
    href = re.sub(r";jsessionid=[^?]*", "", href)
    title_node = article.select_one(".noctitle")
    title = _clean(title_node.get_text(" ", strip=True)) if title_node else ""
    if not href or not title:
        return None
    date_node = article.select_one("li.date")
    business = article.select_one("li.business")
    place = article.select_one("li.location")
    salary_node = article.select_one("li.salary")
    salary_text = _clean(salary_node.get_text(" ", strip=True)) if salary_node else ""
    salary_text = re.sub(r"^Salary\s*", "", salary_text)
    low, high = _money(salary_text, floor=1)
    identifier = _clean(article.get("id")).replace("article-", "")
    row = _row_blank()
    row.update(
        {
            "id": identifier,
            "platform": "Job Bank Canada",
            "url": urljoin("https://www.jobbank.gc.ca", href),
            "title": title,
            "company": _clean(business.get_text(" ", strip=True)) if business else "",
            "location": re.sub(r"^Location\s+", "", _clean(place.get_text(" ", strip=True))) if place else "",
            "date_posted": _month_day(date_node.get_text(" ", strip=True)) if date_node else "",
            "min_amount": low,
            "max_amount": high,
            "currency": "CAD",
            "salary_period": _period(salary_text) if low else "",
        }
    )
    return row


def _jobbank_search(title: str, location: str, limit: int, timeout: float) -> List[dict]:
    params = {"searchstring": str(title or "")}
    if location:
        params["locationstring"] = str(location)
    resp = requests.get(
        "https://www.jobbank.gc.ca/jobsearch/jobsearch",
        params=params,
        headers=_HEADERS,
        timeout=timeout,
    )
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")
    rows = [_jobbank_row(article) for article in soup.select("article.action-buttons")]
    return [row for row in rows if row][: max(1, int(limit or 25))]


def _talent_row(article) -> Optional[dict]:
    anchor = article.find("a", href=re.compile(r"/view\?id="))
    title_node = article.select_one("h2")
    title = _clean(title_node.get_text(" ", strip=True)) if title_node else ""
    if anchor is None or not title:
        return None
    href = _clean(anchor.get("href"))
    company_node = article.select_one('[class*="JobCard_company"]')
    place_node = article.select_one('[class*="JobCard_location"]')
    salary_node = article.select_one('[class*="JobCard"] svg title')
    salary_text = _clean(salary_node.get_text(" ", strip=True)) if salary_node else ""
    low, high = _money(salary_text, floor=1)
    row = _row_blank()
    row.update(
        {
            "id": href.split("id=")[-1],
            "platform": "Talent.com Canada",
            "url": urljoin("https://ca.talent.com", href),
            "title": title,
            "company": _clean(company_node.get_text(" ", strip=True)) if company_node else "",
            "location": _clean(place_node.get_text(" ", strip=True)) if place_node else "",
            "min_amount": low,
            "max_amount": high,
            "currency": "CAD",
            "salary_period": _period(salary_text) if low else "",
            "description": _clean(article.get_text(" ", strip=True))[:600],
        }
    )
    return row


def _talent_search(title: str, location: str, limit: int, timeout: float) -> List[dict]:
    params = {"k": str(title or "")}
    if location:
        params["l"] = str(location)
    resp = requests.get("https://ca.talent.com/jobs", params=params, headers=_HEADERS, timeout=timeout)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")
    rows = [_talent_row(article) for article in soup.select('article[class*="JobCard_card"]')]
    return [row for row in rows if row][: max(1, int(limit or 25))]


# ---------------------------------------------------------------------------
# Colombia: Elempleo
# ---------------------------------------------------------------------------


def _elempleo_row(card) -> Optional[dict]:
    anchor = card.select_one("h2.item-title a")
    if anchor is None:
        return None
    href = _clean(anchor.get("href"))
    title = _clean(anchor.get_text(" ", strip=True)) or _clean(anchor.get("title"))
    if not href or not title:
        return None
    company_node = card.select_one(".js-offer-company")
    date_node = card.select_one(".js-offer-date")
    row = _row_blank()
    row.update(
        {
            "id": href.rstrip("/").rsplit("-", 1)[-1],
            "platform": "Elempleo",
            "url": urljoin("https://www.elempleo.com", href),
            "title": title,
            "company": _clean(company_node.get_text(" ", strip=True)) if company_node else "",
            "date_posted": _ago(date_node.get_text(" ", strip=True)) if date_node else "",
            "currency": "COP",
        }
    )
    return row


def _elempleo_search(title: str, location: str, limit: int, timeout: float) -> List[dict]:
    """Elempleo puts the query in the path: ``/co/ofertas-empleo/trabajo-vendedor``."""
    url = f"https://www.elempleo.com/co/ofertas-empleo/trabajo-{quote_plus(_slug(title))}"
    resp = requests.get(url, headers=_HEADERS, timeout=timeout)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")
    rows = [_elempleo_row(card) for card in soup.select("div.result-info")]
    return [row for row in rows if row][: max(1, int(limit or 25))]


# ---------------------------------------------------------------------------
# Brazil: Empregos.com.br
# ---------------------------------------------------------------------------


def _empregos_row(card) -> Optional[dict]:
    anchor = card.find("a", href=re.compile(r"^/vaga/\d+"))
    title_node = card.select_one("h2")
    title = _clean(title_node.get_text(" ", strip=True)) if title_node else ""
    if anchor is None or not title:
        return None
    href = _clean(anchor.get("href"))
    company_node = card.select_one("h3 a")
    row = _row_blank()
    row.update(
        {
            "id": href.split("/")[2],
            "platform": "Empregos.com.br",
            "url": urljoin("https://www.empregos.com.br", href),
            "title": title,
            "company": _clean(company_node.get_text(" ", strip=True)) if company_node else "",
            "currency": "BRL",
        }
    )
    return row


def _empregos_search(title: str, location: str, limit: int, timeout: float) -> List[dict]:
    url = f"https://www.empregos.com.br/vagas/{quote_plus(_slug(title))}/"
    resp = requests.get(url, headers=_HEADERS, timeout=timeout)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")
    rows = [_empregos_row(card) for card in soup.select("div.cmp-job-card-area-expand")]
    return [row for row in rows if row][: max(1, int(limit or 25))]


# ---------------------------------------------------------------------------
# United Arab Emirates: Bayt
# ---------------------------------------------------------------------------


def _bayt_row(card) -> Optional[dict]:
    anchor = card.select_one("h2 a[href]")
    if anchor is None:
        return None
    href = _clean(anchor.get("href"))
    title = _clean(anchor.get("title")) or _clean(anchor.get_text(" ", strip=True))
    if not href or not title:
        return None
    company_node = card.select_one(".job-company-location-wrapper a")
    place_node = card.select_one("dt.jb-label-location")
    salary_node = card.select_one("dt.jb-label-salary")
    snippet_node = card.select_one(".jb-descr")
    place = _clean(place_node.get_text(" ", strip=True)) if place_node else ""
    place = re.sub(r"\s*,\s*", ", ", place).strip(", ")
    salary_text = _clean(salary_node.get_text(" ", strip=True)) if salary_node else ""
    low, high = _money(salary_text, floor=1)
    row = _row_blank()
    row.update(
        {
            "id": _clean(card.get("data-job-id")) or href.rstrip("/").rsplit("-", 1)[-1],
            "platform": "Bayt",
            "url": urljoin("https://www.bayt.com", href),
            "title": title,
            "company": _clean(company_node.get_text(" ", strip=True)) if company_node else "",
            "location": place,
            "min_amount": low,
            "max_amount": high,
            "currency": "AED",
            "salary_period": _period(salary_text) or ("month" if low else ""),
            "description": html_to_text(snippet_node.get_text(" ", strip=True)) if snippet_node else "",
        }
    )
    return row


def _bayt_search(title: str, location: str, limit: int, timeout: float) -> List[dict]:
    url = f"https://www.bayt.com/en/uae/jobs/{quote_plus(_slug(title))}-jobs/"
    resp = requests.get(url, headers=_HEADERS, timeout=timeout)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")
    rows = [_bayt_row(card) for card in soup.select("li.has-pointer-d")]
    return [row for row in rows if row][: max(1, int(limit or 25))]


# ---------------------------------------------------------------------------
# Ghana and Nigeria: Jobberman
# ---------------------------------------------------------------------------


_JB_HOSTS = {
    "GH": ("https://www.jobberman.com.gh", "GHS", "Ghana"),
    "NG": ("https://www.jobberman.com", "NGN", "Nigeria"),
}


def _jobberman_row(card, host: str, currency: str) -> Optional[dict]:
    anchor = card.select_one('a[data-cy="listing-title-link"]') or card.select_one("h3 a[href]")
    if anchor is None:
        return None
    href = _clean(anchor.get("href"))
    title = _clean(anchor.get("title")) or _clean(anchor.get_text(" ", strip=True))
    if not href or not title:
        return None
    company_node = card.select_one("p span.truncate")
    company = _clean(company_node.get_text(" ", strip=True)) if company_node else ""
    tags = []
    for span in card.select("span"):
        text = _clean(span.get_text(" ", strip=True))
        if not text or text == company or text in tags or len(text) > 48:
            continue
        tags.append(text)
    posted, place, job_type, salary_text = "", "", "", ""
    for text in tags:
        lowered = text.lower()
        if not posted and lowered.startswith("posted"):
            posted = _ago(text)
        elif not job_type and any(token in lowered for token in _JOB_TYPES):
            job_type = text
        elif not salary_text and re.search(r"[\d,]{3,}", text) and any(
            token in lowered for token in ("gh₵", "₦", "n", "$", "salary", "month", "year")
        ):
            salary_text = text
        elif not place and 2 < len(text) < 48 and lowered not in {"featured", "new", "easy apply", "plus"}:
            place = text
    low, high = _money(salary_text, floor=100)
    row = _row_blank()
    row.update(
        {
            "id": href.rstrip("/").rsplit("-", 1)[-1],
            "platform": "Jobberman",
            "url": urljoin(host, href),
            "title": title,
            "company": _clean(company_node.get_text(" ", strip=True)) if company_node else "",
            "location": place,
            "job_type": job_type,
            "date_posted": posted,
            "min_amount": low,
            "max_amount": high,
            "currency": currency,
            "salary_period": _period(salary_text) if low else "",
        }
    )
    return row


def _jobberman_search_for(country: str):
    host, currency, _market = _JB_HOSTS[country]

    def _search(title: str, location: str, limit: int, timeout: float) -> List[dict]:
        resp = requests.get(f"{host}/jobs", params={"q": str(title or "")}, headers=_HEADERS, timeout=timeout)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "html.parser")
        rows = [_jobberman_row(card, host, currency) for card in soup.select('article[data-cy="listing-cards-components"]')]
        return [row for row in rows if row][: max(1, int(limit or 25))]

    return _search


# ---------------------------------------------------------------------------
# Kenya: Jobweb Kenya
# ---------------------------------------------------------------------------


def _jwk_date(text: object) -> str:
    match = re.search(r"(\d{1,2})/([A-Za-z]{3})/(\d{4})", _clean(text))
    if not match or match.group(2).lower() not in _MONTHS:
        return ""
    try:
        return date(int(match.group(3)), _MONTHS[match.group(2).lower()], int(match.group(1))).isoformat()
    except ValueError:
        return ""


def _jwk_row(card) -> Optional[dict]:
    anchor = card.select_one("#titlo a[href]") or card.find("a", href=re.compile(r"/jobs/"))
    if anchor is None:
        return None
    href = _clean(anchor.get("href"))
    title = _clean(anchor.get_text(" ", strip=True))
    if not href or not title:
        return None
    place_node = card.select_one("#location")
    place = _clean(place_node.get_text(" ", strip=True)) if place_node else ""
    place = re.sub(r"^Location:\s*", "", place)
    date_node = card.select_one("#date .year") or card.select_one("#date")
    snippet_node = card.select_one("#exc")
    type_node = card.select_one(".jtype")
    # Jobweb titles run ``Role at Employer``, so the employer is in the title.
    role, _, employer = title.rpartition(" at ")
    row = _row_blank()
    row.update(
        {
            "id": href.rstrip("/").rsplit("/", 1)[-1],
            "platform": "Jobweb Kenya",
            "url": href,
            "title": role.strip() if role else title,
            "company": employer.strip(),
            "location": place,
            "job_type": _clean(type_node.get_text(" ", strip=True)) if type_node else "",
            "date_posted": _jwk_date(date_node.get_text(" ", strip=True)) if date_node else "",
            "description": html_to_text(snippet_node.get_text(" ", strip=True)) if snippet_node else "",
            "currency": "KES",
        }
    )
    return row


def _jwk_search(title: str, location: str, limit: int, timeout: float) -> List[dict]:
    resp = requests.get(
        "https://www.jobwebkenya.com/jobs", params={"q": str(title or "")}, headers=_HEADERS, timeout=timeout
    )
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")
    rows = [_jwk_row(card) for card in soup.select("li.job")]
    return [row for row in rows if row][: max(1, int(limit or 25))]


# ---------------------------------------------------------------------------
# Western Australia: the state government board
# ---------------------------------------------------------------------------

_WA_SEARCH = "https://search.jobs.wa.gov.au/jobs/search"
_WA_FIELDS = ("block_uid", "block_index", "page_row_uid", "page_row_index", "page_version_uid")


def _wa_place(text: object) -> str:
    """``WA Museum Boola Bardip, Perth`` as ``Perth, WA, Australia``.

    The board's ninth custom field prints the town: ``Perth``, ``Mount
    Claremont/Joondalup``, or ``Perth/Regional``. The tenth row of a register
    says ``Various``, which is the whole state, so that line keeps the state.
    """
    raw = _clean(text)
    if not raw or re.fullmatch(r"various|multiple( available)?|any", raw, re.I):
        return "Western Australia, Australia"
    head = raw.split(",")[-1] if "," in raw else raw
    head = re.split(r"\s*/\s*|\s+and\s+", head)[0].strip(" ,")
    if not head or re.fullmatch(r"regional|statewide", head, re.I):
        return "Western Australia, Australia"
    return f"{head}, WA, Australia"


def _wa_row(card) -> Optional[dict]:
    anchor = card.select_one("h3.card-title a[href]")
    if anchor is None:
        return None
    href = _clean(anchor.get("href"))
    title = _clean(anchor.get_text(" ", strip=True))
    if not href or not title:
        return None
    department = card.select_one(".job-component-department span")
    employment = card.select_one(".job-component-employment-type span")
    closing = card.select_one(".job-component-closing-at span")
    town = card.select_one(".job-component-dropdown-field-9")
    pay = card.select_one(".job-component-dropdown-field-5")
    low, high = _money(pay.get_text(" ", strip=True), floor=1000) if pay else (0.0, 0.0)
    row = _row_blank()
    row.update(
        {
            "id": href.rstrip("/").rsplit("/", 1)[-1],
            "platform": "Jobs WA",
            "url": href,
            "title": title,
            "company": _clean(department.get_text(" ", strip=True)) if department else "",
            "job_type": _clean(employment.get_text(" ", strip=True)) if employment else "",
            "location": _wa_place(town.get_text(" ", strip=True) if town else ""),
            "currency": "AUD",
            "description": _clean(closing.get_text(" ", strip=True)) if closing else "",
            "min_amount": low,
            "max_amount": high,
            "salary_period": (_period(pay.get_text(" ", strip=True)) or "year") if low else "",
        }
    )
    return row


# An AWS WAF interstitial answers 202 with a two-kilobyte script instead of the
# page. It is a bot check, so the reader names it and stops: parsing it would
# report a blocked board as a market with no postings.
_WA_BLOCK = ("awsWafCookieDomainList", "gokuProps", "challenge-platform")


def _wa_guard(resp) -> None:
    body = resp.text[:4096] if resp.text else ""
    if any(marker in body for marker in _WA_BLOCK):
        raise RuntimeError(
            "Jobs WA answered an AWS WAF challenge instead of a search page; "
            "the board is refusing this network, so no postings were read"
        )


def _wa_search(title: str, location: str, limit: int, timeout: float) -> List[dict]:
    """The board renders in the browser unless the form's own shape comes back.

    The page ships five hidden fields and reads a Turbo Stream when the request
    asks for it, so the reader sends the page's shape back and reads the same
    fragment the browser reads. No token, no cookie, no impersonation.
    """
    shell = requests.get(_WA_SEARCH, params={"query": str(title or "")}, headers=_HEADERS, timeout=timeout)
    shell.raise_for_status()
    _wa_guard(shell)
    soup = BeautifulSoup(shell.text, "html.parser")
    params = {"query": str(title or ""), "page": "1"}
    for name in _WA_FIELDS:
        field = soup.find("input", {"name": name})
        if field is not None and field.get("value"):
            params[name] = field.get("value")
    resp = requests.get(
        _WA_SEARCH,
        params=params,
        headers={**_HEADERS, "Accept": "text/vnd.turbo-stream.html"},
        timeout=timeout,
    )
    resp.raise_for_status()
    _wa_guard(resp)
    # The fragment arrives wrapped in a Turbo Stream ``<template>``, and a
    # parser reads the text nodes inside one as empty. Unwrapping it first is
    # what makes the card titles readable.
    markup = resp.text
    start = markup.find("<template>")
    if start != -1:
        inner = markup[start + len("<template>") :]
        end = inner.rfind("</template>")
        markup = inner[:end] if end != -1 else inner
    fragment = BeautifulSoup(markup, "html.parser")
    rows = [_wa_row(card) for card in fragment.select("article.job-search-results-card-col")]
    return [row for row in rows if row][: max(1, int(limit or 25))]


# ---------------------------------------------------------------------------
# Australia: Ethical Jobs, the national nonprofit board
# ---------------------------------------------------------------------------

_ETHICAL_SEARCH = "https://www.ethicaljobs.com.au/jobs"
_ETHICAL_SITE = "https://www.ethicaljobs.com.au"
_ETHICAL_CLOSING = re.compile(r"^\d+\s+days?\s+left to apply$", re.I)


def _ethical_place(tile) -> tuple:
    """The location box: a region line and, sometimes, a suburb under it.

    The box opens with an ``svg`` whose ``title`` says ``Job location``, so the
    reader climbs to the nearest ancestor that holds ``p`` children and reads
    them. No class name, because the site ships hashed ones that change on a
    rebuild.
    """
    marker = tile.find("title", string=re.compile(r"^Job location$", re.I))
    if marker is None:
        return "", None
    node = marker
    for _depth in range(4):
        node = node.parent
        if node is None:
            break
        lines = node.find_all("p", recursive=False)
        if lines:
            # The box prints the region first and the suburb under it, so the
            # parts are reversed to read like an address: ``Mount Druitt,
            # Sydney, Australia``.
            parts = [
                _clean(line.get_text(" ", strip=True)).lstrip(">").strip(" ,") for line in lines
            ]
            text = ", ".join(part for part in reversed(parts) if part).strip(" ,")
            if not text:
                return "", node
            return text if "australia" in text.lower() else f"{text}, Australia", node
    return "", None


def _ethical_row(tile) -> Optional[dict]:
    anchor = tile.find("a", href=True)
    if anchor is None:
        return None
    # The card's link carries ``?keywords=...`` back to the search, so the row
    # keeps the posting path alone.
    href = _clean(anchor.get("href")).split("?", 1)[0]
    heading = tile.find("h2")
    title = _clean(heading.get_text(" ", strip=True)) if heading else ""
    if not href or not title:
        return None
    employer = heading.find_next_sibling("div") if heading else None
    place, box = _ethical_place(tile)
    # The body sits beside the two-column block, and the "Save" control and the
    # closing countdown are paragraphs too, so both are skipped by name.
    body = ""
    for node in tile.find_all("p"):
        if box is not None and (node is box or box in node.parents):
            continue
        text = _clean(node.get_text(" ", strip=True))
        if not text or text.lower() == "save" or _ETHICAL_CLOSING.match(text):
            continue
        body = html_to_text(text)
        break
    row = _row_blank()
    row.update(
        {
            "id": href.rstrip("/").rsplit("/", 1)[-1],
            "platform": "Ethical Jobs",
            "url": urljoin(_ETHICAL_SITE, href),
            "title": title,
            "company": _clean(employer.get_text(" ", strip=True)) if employer else "",
            "location": place,
            "description": body,
            "currency": "AUD",
        }
    )
    return row


def _ethical_search(title: str, location: str, limit: int, timeout: float) -> List[dict]:
    """The site's own relevance search, nationwide.

    ``?keywords=sales associate`` answered zero tiles because the index demands
    every word, so the board declares ``head_word`` and the caller sends
    ``sales`` instead. A ``location`` parameter is ignored -- ``location=Sydney``
    returned the same thirty tiles as the national search -- so the reader never
    pretends to narrow by place and the sweep's area filter does that work.
    """
    resp = requests.get(
        _ETHICAL_SEARCH, params={"keywords": str(title or "")}, headers=_HEADERS, timeout=timeout
    )
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")
    rows = [_ethical_row(tile) for tile in soup.select('[data-testid="search-result-tile"]')]
    return [row for row in rows if row][: max(1, int(limit or 25))]


# ---------------------------------------------------------------------------
# Queensland: SmartJobs, the state government board
# ---------------------------------------------------------------------------

_QLD_SEARCH = "https://smartjobs.qld.gov.au/jobtools/jncustomsearch.searchResults"
_QLD_ORGAN = "14904"
_QLD_HREF = "https://smartjobs.qld.gov.au/jobtools/"
_QLD_SALARY = re.compile(r"sal1\s*=\s*'([\d.]+)'.*?sal2\s*=\s*'([\d.]*)'", re.S)


def _qld_place(locality: object) -> str:
    """``Brisbane - North`` as ``Brisbane, QLD, Australia``.

    The board prints a city and a district, a district alone, or a region with
    ``Qld`` tacked on, so each shape loses its tail and keeps the place a
    reader recognizes.
    """
    head = re.split(r"\s+-\s+", _clean(locality))[0]
    head = re.sub(r"\s+region$", "", head, flags=re.I)
    head = re.sub(r"\s+Qld$", "", head, flags=re.I).strip(" ,")
    return f"{head}, QLD, Australia" if head else "Queensland, Australia"


def _qld_row(card) -> Optional[dict]:
    anchor = card.select_one("h3 a[href]")
    if anchor is None:
        return None
    href = _clean(anchor.get("href"))
    # The card prints ``Cook , Queensland Health``: the position, then the
    # department after the last comma.
    printed = card.select_one("h3 a span.result-title") or anchor
    title, _, department = _clean(printed.get_text(" ", strip=True)).rpartition(",")
    title = title.strip(" ,")
    if not href or not title:
        return None
    place = card.select_one("ul.location li strong.locality")
    kind = card.select_one("span.type")
    body = card.select_one("div.search-description")
    closes = card.select_one("time.date-closes")
    low, high = 0.0, 0.0
    script = card.select_one("span.salary script")
    if script is not None and script.string:
        pay = _QLD_SALARY.search(script.string)
        if pay:
            low, high = _money(f"{pay.group(1)} {pay.group(2)}", floor=1)
    description = html_to_text(body.get_text(" ", strip=True)) if body else ""
    if closes is not None:
        when = _clean(closes.get("datetime"))[:10] or _clean(closes.get_text(" ", strip=True))
        if when:
            description = f"{description} Closes {when}.".strip()
    row = _row_blank()
    row.update(
        {
            "id": href.rsplit("=", 1)[-1],
            "platform": "SmartJobs Queensland",
            "url": urljoin(_QLD_HREF, href),
            "title": title,
            "company": department.strip(),
            "location": _qld_place(place.get_text(" ", strip=True) if place else ""),
            "job_type": _clean(kind.get_text(" ", strip=True)) if kind else "",
            "description": description,
            "min_amount": low,
            "max_amount": high,
            "currency": "AUD",
            "salary_period": "year" if low else "",
        }
    )
    return row


def _qld_search(title: str, location: str, limit: int, timeout: float) -> List[dict]:
    """The board's title search, which ORs the words of a query.

    ``in_keyword`` is ignored outright -- ``xyzzy`` returned the same 1,912
    postings as no keyword at all -- so the reader sends ``in_position``, which
    narrows to the position title: ``enrolled nurse`` answered 342 postings and
    ``cleaner`` answered 22. The board is a public-sector board and its sales
    titles number one, which is why it registers as Queensland coverage rather
    than a route for a sales profile.
    """
    resp = requests.get(
        _QLD_SEARCH,
        params={
            "in_organid": _QLD_ORGAN,
            "in_searchType": "1",
            "in_position": str(title or ""),
        },
        headers=_HEADERS,
        timeout=timeout,
    )
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")
    rows = [_qld_row(card) for card in soup.select("ol.search-results.jobs > li")]
    return [row for row in rows if row][: max(1, int(limit or 25))]


# ---------------------------------------------------------------------------
# Registry
# ---------------------------------------------------------------------------


_NZ_SEARCH = "https://jobs.govt.nz/jobtools/jncustomsearch.searchResults"
_NZ_ORGAN = "16563"
_NZ_HREF = "https://jobs.govt.nz/jobtools/"


def _nz_date(text: object) -> str:
    raw = _clean(text)
    if not raw:
        return ""
    try:
        return datetime.strptime(raw, "%d-%b-%Y").strftime("%Y-%m-%d")
    except ValueError:
        return ""


def _nz_row(tr) -> Optional[dict]:
    cell = tr.select_one("td.job_title")
    if cell is None:
        return None
    anchor = cell.select_one("div.position a[href]")
    if anchor is None:
        return None
    href = _clean(anchor.get("href"))
    title = _clean(anchor.get_text(" ", strip=True))
    if not href or not title:
        return None
    company = ""
    for div in cell.find_all("div", recursive=False):
        if div.get("class"):
            continue
        text = _clean(div.get_text(" ", strip=True))
        if text.lower().startswith("at "):
            company = text[3:].strip()
            break
    place_cell = tr.select_one("td.job_location")
    place = _clean(place_cell.get_text(" ", strip=True)) if place_cell else ""
    location = f"{place}, New Zealand" if place and "new zealand" not in place.lower() else (place or "New Zealand")
    listed = tr.select_one("td.job_listed")
    closing = tr.select_one("td.job_closing")
    closes = _clean(closing.get_text(" ", strip=True)) if closing else ""
    highlight = cell.select_one("div.highlight")
    kind = ""
    if highlight is not None:
        classes = [c for c in (highlight.get("class") or []) if c != "highlight"]
        kind = _clean(" ".join(classes))
    min_el = cell.select_one("min_sal_pa")
    max_el = cell.select_one("max_sal_pa")
    low, high = _money(
        f"{_clean(min_el.get_text()) if min_el else ''} {_clean(max_el.get_text()) if max_el else ''}",
        floor=1,
    )
    row = _row_blank()
    row.update(
        {
            "id": href.rsplit("in_jnCounter=", 1)[-1].split("&", 1)[0],
            "platform": "NZ Government Jobs",
            "url": urljoin(_NZ_HREF, href),
            "title": title,
            "company": company,
            "location": location,
            "job_type": kind,
            "date_posted": _nz_date(listed.get_text(" ", strip=True) if listed else ""),
            "description": f"Closes {closes}." if closes else "",
            "min_amount": low,
            "max_amount": high,
            "currency": "NZD",
            "salary_period": "year" if low else "",
        }
    )
    return row


def _nz_search(title: str, location: str, limit: int, timeout: float) -> List[dict]:
    resp = requests.get(
        _NZ_SEARCH,
        params={
            "in_organid": _NZ_ORGAN,
            "in_jobDate": "All",
            "in_position": str(title or ""),
        },
        headers=_HEADERS,
        timeout=timeout,
    )
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")
    rows: List[dict] = []
    cap = max(1, int(limit or 25))
    for tr in soup.select("tr"):
        row = _nz_row(tr)
        if row is not None:
            rows.append(row)
            if len(rows) >= cap:
                break
    return rows


# ---------------------------------------------------------------------------
# Canada: Eluta
# ---------------------------------------------------------------------------

_ELUTA_HOME = "https://www.eluta.ca"


class _NoDheAdapter(HTTPAdapter):
    """A TLS context without DHE suites, for hosts OpenSSL cannot negotiate.

    Eluta offers a 1024-bit Diffie-Hellman suite first and drops the handshake
    when the client refuses it, which is what OpenSSL does at its default
    security level: every read failed with ``SSLV3_ALERT_HANDSHAKE_FAILURE``
    while curl, using the OS stack, answered 200. Lowering the security level
    would be the wrong trade; removing the DHE suites instead lets the server's
    plain-RSA suite win, and the session keeps ECDHE for every other host.
    """

    def init_poolmanager(self, *args, **kwargs):
        context = ssl.create_default_context()
        context.set_ciphers("DEFAULT:!DH")
        kwargs["ssl_context"] = context
        return super().init_poolmanager(*args, **kwargs)


_ELUTA_SESSION = requests.Session()
_ELUTA_SESSION.mount("https://", _NoDheAdapter())


def _eluta_row(card) -> Optional[dict]:
    """One ``div.organic-job`` card. The card prints pay, town, and a summary."""
    anchor = card.select_one("a.lk-job-title")
    title = _clean(anchor.get_text(" ", strip=True)) if anchor else ""
    path = _clean(card.get("data-url")) or (_clean(anchor.get("data-url")) if anchor else "")
    if not title or not path:
        return None
    employer = card.select_one("a.lk-employer")
    place = card.select_one("span.location")
    salary = card.select_one("span.position-salary")
    summary = card.select_one("span.description")
    seen = card.select_one("a.lastseen")
    salary_text = _clean(salary.get_text(" ", strip=True)) if salary else ""
    low, high = _money(salary_text, floor=1)
    period = _period(salary_text)
    if low and not period:
        # The board prints an hourly rate with its `/hr` suffix and an annual
        # figure with no suffix at all, so the magnitude is the unit.
        period = "year" if low >= 1000 else "hour"
    row = _row_blank()
    row.update(
        {
            "id": path.split("?", 1)[0].rsplit("/", 1)[-1],
            "platform": "Eluta",
            "url": urljoin(_ELUTA_HOME + "/", path),
            "title": title,
            # The anchor's title carries "See all jobs at ..."; the text is the name.
            "company": _clean(employer.get_text(" ", strip=True)) if employer else "",
            "location": _clean(place.get_text(" ", strip=True)) if place else "",
            "date_posted": _ago(seen.get_text(" ", strip=True) if seen else ""),
            "description": _clean(summary.get_text(" ", strip=True)) if summary else "",
            "min_amount": low,
            "max_amount": high,
            "currency": "CAD",
            "salary_period": period,
        }
    )
    return row


def _eluta_search(title: str, location: str, limit: int, timeout: float) -> List[dict]:
    """Eluta's HTML search.

    ``robots.txt`` disallows ``/search/`` and that path rules out the ``/rss``
    feed; ``/search?q=`` does not prefix-match the disallowed path, so the HTML
    page is permitted and is the only read this board allows.
    """
    resp = _ELUTA_SESSION.get(
        f"{_ELUTA_HOME}/search",
        params={"q": str(title or "")},
        headers=_HEADERS,
        timeout=timeout,
    )
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")
    rows = [_eluta_row(card) for card in soup.select("div.organic-job")]
    return [row for row in rows if row][: max(1, int(limit or 25))]


# ---------------------------------------------------------------------------
# Canada: Alberta job postings (SAP SuccessFactors Jobs2Web)
# ---------------------------------------------------------------------------

_ALBERTA_HOME = "https://jobpostings.alberta.ca"


def _alberta_row(row) -> Optional[dict]:
    """One ``tr.data-row``. The board prints no employer, so the card does not either."""
    anchor = row.select_one("a.jobTitle-link")
    title = _clean(anchor.get_text(" ", strip=True)) if anchor else ""
    href = _clean(anchor.get("href")) if anchor else ""
    if not title or not href:
        return None
    place = row.select_one("span.jobLocation")
    listed = row.select_one("span.jobDate")
    row_out = _row_blank()
    row_out.update(
        {
            "id": href.rstrip("/").rsplit("/", 1)[-1],
            "platform": "Alberta Job Postings",
            "url": urljoin(_ALBERTA_HOME + "/", href),
            "title": title,
            "location": _clean(place.get_text(" ", strip=True)) if place else "",
            "date_posted": _month_day(listed.get_text(" ", strip=True) if listed else ""),
            "currency": "CAD",
        }
    )
    return row_out


def _alberta_search(title: str, location: str, limit: int, timeout: float) -> List[dict]:
    resp = requests.get(
        f"{_ALBERTA_HOME}/search/",
        params={"q": str(title or "")},
        headers=_HEADERS,
        timeout=timeout,
    )
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")
    rows = [_alberta_row(row) for row in soup.select("tr.data-row")]
    return [row for row in rows if row][: max(1, int(limit or 25))]


# ---------------------------------------------------------------------------
# United States: Bandana
# ---------------------------------------------------------------------------

_BANDANA_HOME = "https://bandana.com"
_BANDANA_SEARCH = f"{_BANDANA_HOME}/api/trpc/search.orderingPageV2"
# The endpoint answers twenty candidates a page and every one needs its own page
# read for a title, so twelve keeps one query to thirteen requests.
_BANDANA_HYDRATE = 12
_BANDANA_SPAN = 0.25
# The JSON-LD spells the pay unit for a machine: ``YEAR``, ``HOUR``, ``MONTH``.
_BANDANA_UNITS = {"year": "year", "month": "month", "week": "week", "day": "day", "hour": "hour"}


def _us_centre(location: str) -> Optional[tuple]:
    """The latitude and longitude of a US city, or ``None``.

    Bandana serves the United States only: without a centre the endpoint answers
    results from wherever it likes, which for a Canadian profile is the whole
    point of returning nothing instead.
    """
    head = str(location or "").split(",", 1)[0].strip()
    if not head:
        return None
    for country, _region, lat, lon, _population in city_candidates(head):
        if country == "US":
            return float(lat), float(lon)
    return None


def _bandana_posting(node: dict, place: str = "") -> Optional[dict]:
    """The ``JobPosting`` JSON-LD of one ``/jobs/<uuid>`` page."""
    if not isinstance(node, dict) or node.get("@type") != "JobPosting":
        return None
    title = _clean(node.get("title"))
    url = _clean(node.get("url"))
    if not title or not url:
        return None
    organization = node.get("hiringOrganization") or {}
    pay = (node.get("baseSalary") or {}).get("value") or {}
    unit = _clean(pay.get("unitText")).lower()
    low = float(pay.get("minValue") or 0)
    high = float(pay.get("maxValue") or 0)
    remote = _clean(node.get("jobLocationType")).upper() == "TELECOMMUTE"
    employer = _clean(organization.get("name"))
    # The board names the employer's own address as the apply target when it
    # declares a direct application, and the board page is the fallback.
    direct = _clean(node.get("directApply")).lower().endswith("true")
    apply_url = _clean(organization.get("sameAs")) if direct else ""
    if apply_url and "://" not in apply_url:
        apply_url = f"https://{apply_url}"
    row = _row_blank()
    row.update(
        {
            "id": url.rstrip("/").rsplit("/", 1)[-1],
            "platform": "Bandana",
            "url": url,
            "title": title,
            "company": employer,
            "apply_url": apply_url,
            "location": place or ("Remote (US)" if remote else ""),
            "job_type": _clean(node.get("employmentType")).replace("_", " ").title(),
            "date_posted": _clean(node.get("datePosted"))[:10],
            "description": html_to_text(_clean(node.get("description"))),
            "min_amount": low,
            "max_amount": high or low,
            "currency": _clean((node.get("baseSalary") or {}).get("currency")),
            "salary_period": _BANDANA_UNITS.get(unit, _period(unit)) if low else "",
            "remote": remote,
            "workplace_type": "remote" if remote else "",
        }
    )
    return row


def _bandana_place(soup) -> str:
    """The city and state the posting page prints under its title.

    The line reads ``COMPANY · Neighborhood · City, State``, so the last part is
    the only one that is a place this report can name.
    """
    heading = soup.find("h1")
    crumb = heading.find_next_sibling("div") if heading else None
    if crumb is None:
        return ""
    parts = [part.strip() for part in crumb.get_text(" ", strip=True).split("\u00b7") if part.strip()]
    return parts[-1] if len(parts) > 1 else ""


def _bandana_detail(uuid: str, timeout: float) -> Optional[dict]:
    try:
        resp = requests.get(f"{_BANDANA_HOME}/jobs/{uuid}", headers=_HEADERS, timeout=timeout)
        resp.raise_for_status()
    except requests.RequestException as exc:
        log.debug("Bandana detail %s failed: %s", uuid, exc)
        return None
    soup = BeautifulSoup(resp.text, "html.parser")
    place = _bandana_place(soup)
    for script in soup.select('script[type="application/ld+json"]'):
        try:
            payload = json.loads(script.string or "")
        except ValueError:
            continue
        row = _bandana_posting(payload, place)
        if row is not None:
            return row
    return None


def _bandana_search(title: str, location: str, limit: int, timeout: float) -> List[dict]:
    """Bandana's ordering query, hydrated one posting page at a time.

    The response carries no title, company, or place — only a ``uuid``, a
    relevance ``score`` on an undocumented scale, and coordinates — so a title
    match has to be read off each posting page. Sponsored slots are skipped
    because they answer a different question than the one asked.
    """
    centre = _us_centre(location)
    if centre is None:
        return []
    lat, lon = centre
    payload = {
        "json": {
            "benefits": [],
            "industries": [],
            "jobType": [],
            "payUnit": [],
            "transitLines": [],
            "experienceLevels": [],
            "educationLevels": [],
            "east": lon + _BANDANA_SPAN,
            "north": lat + _BANDANA_SPAN,
            "south": lat - _BANDANA_SPAN,
            "west": lon - _BANDANA_SPAN,
            "zoom": 11,
            "page": 1,
            "query": str(title or ""),
        }
    }
    try:
        resp = requests.get(
            _BANDANA_SEARCH,
            params={"input": json.dumps(payload)},
            headers=_HEADERS,
            timeout=timeout,
        )
        resp.raise_for_status()
        body = resp.json()
    except (requests.RequestException, ValueError) as exc:
        log.debug("Bandana search failed: %s", exc)
        return []
    jobs = ((body.get("result") or {}).get("data") or {}).get("json") or {}
    candidates = [
        job
        for job in jobs.get("jobs") or []
        if isinstance(job, dict)
        and not job.get("isSponsoredSlot")
        and _clean(job.get("uuid"))
    ]

    rows: List[dict] = []
    cap = max(1, int(limit or 25))
    for job in candidates[:_BANDANA_HYDRATE]:
        row = _bandana_detail(_clean(job.get("uuid")), timeout)
        if row is None:
            continue
        # The card carried a pay figure the posting page may omit.
        if not row["min_amount"]:
            row["min_amount"] = float(job.get("payQuantity") or 0)
            row["max_amount"] = row["min_amount"]
            row["salary_period"] = _period(_clean(job.get("payUnit")).lower())
            row["currency"] = row["currency"] or "USD"
        rows.append(row)
        if len(rows) >= cap:
            break
    return rows


def _build_sites() -> dict:
    sites = {
        "jobtech": {
            "label": "Arbetsformedlingen",
            "countries": ("SE",),
            "search": _jobtech_search,
            "detail": None,
            "homepage": "https://arbetsformedlingen.se/platsbanken",
            "currency": "SEK",
            "market": "Sweden",
        },
        "reed": {
            "label": "Reed",
            "countries": ("GB",),
            "search": _reed_search,
            "detail": None,
            "homepage": "https://www.reed.co.uk",
            "currency": "GBP",
            "market": "United Kingdom",
        },
        "jobbank": {
            "label": "Job Bank Canada",
            "countries": ("CA",),
            "search": _jobbank_search,
            "detail": None,
            "homepage": "https://www.jobbank.gc.ca",
            "currency": "CAD",
            "market": "Canada",
        },
        "talentca": {
            "label": "Talent.com Canada",
            "countries": ("CA",),
            "search": _talent_search,
            "detail": None,
            "homepage": "https://ca.talent.com",
            "currency": "CAD",
            "market": "Canada",
        },
        "eluta": {
            "label": "Eluta",
            "countries": ("CA",),
            "search": _eluta_search,
            "detail": None,
            "homepage": _ELUTA_HOME,
            "currency": "CAD",
            "market": "Canada",
        },
        "alberta": {
            "label": "Alberta Job Postings",
            "countries": ("CA",),
            "search": _alberta_search,
            "detail": None,
            "homepage": _ALBERTA_HOME,
            "currency": "CAD",
            "market": "Alberta",
            # A provincial board, so a Toronto profile must not read it.
            "regions": ("AB",),
        },
        "bandana": {
            "label": "Bandana",
            "countries": ("US",),
            "search": _bandana_search,
            "detail": None,
            "homepage": _BANDANA_HOME,
            "currency": "USD",
            "market": "United States",
            # The board serves the United States only, and its own browse index
            # lists US states. A Toronto profile resolves no US city centre, so
            # the reader answers nothing rather than US results everywhere.
            "timeout": 45,
        },
        "elempleo": {
            "label": "Elempleo",
            "countries": ("CO",),
            "search": _elempleo_search,
            "detail": None,
            "homepage": "https://www.elempleo.com",
            "currency": "COP",
            "market": "Colombia",
        },
        "empregos": {
            "label": "Empregos.com.br",
            "countries": ("BR",),
            "search": _empregos_search,
            "detail": None,
            "homepage": "https://www.empregos.com.br",
            "currency": "BRL",
            "market": "Brazil",
        },
        "bayt": {
            "label": "Bayt",
            "countries": ("AE",),
            "search": _bayt_search,
            "detail": None,
            "homepage": "https://www.bayt.com",
            "currency": "AED",
            "market": "United Arab Emirates",
            # A search page is 237 KB and lands in about 11 seconds warm, and a
            # cold connection took 23.5 seconds. The shared 20-second default
            # expired on the first call, so the board never printed a row.
            "timeout": 45,
        },
        "jwk": {
            "label": "Jobweb Kenya",
            "countries": ("KE",),
            "search": _jwk_search,
            "detail": None,
            "homepage": "https://www.jobwebkenya.com",
            "currency": "KES",
            "market": "Kenya",
        },
        "jobswa": {
            "label": "Jobs WA",
            "countries": ("AU",),
            "search": _wa_search,
            "detail": None,
            "homepage": "https://search.jobs.wa.gov.au",
            "currency": "AUD",
            "market": "Western Australia",
            # A state government board, so the country gate is not enough: a
            # Sydney profile used to read it and collect three Perth postings.
            "regions": ("WA",),
            # The board's index matches one word at a time and then orders the
            # hits by date, so a phrase buys registers: `sales associate` gave
            # five cards, none of them a sales role, and `sales` gave twelve
            # with two. Its titles also say shop, store, and customer service
            # where the profile says sales assistant.
            "head_word": True,
            "aliases": ("retail", "shop", "store", "customer service"),
        },
        "ethical": {
            "label": "Ethical Jobs",
            "countries": ("AU",),
            "search": _ethical_search,
            "detail": None,
            "homepage": _ETHICAL_SITE,
            "currency": "AUD",
            "market": "Australia",
            # The only readable Australian board that covers Sydney and
            # Melbourne, and its index demands every word of a query, so
            # ``sales associate`` answered zero tiles while ``sales`` answered
            # thirty. No ``regions`` gate: the board is national, and the
            # reader sends no location because the site ignores one.
            "head_word": True,
            # Charity retail is where a nonprofit board prints a sales job:
            # ``retail assistant`` answered eight tiles, and the alias list is
            # what lets "Shop Assistant - Brookvale" count for a sales profile.
            "aliases": ("retail", "shop", "store", "customer service"),
        },
        "qldjob": {
            "label": "SmartJobs Queensland",
            "countries": ("AU",),
            "search": _qld_search,
            "detail": None,
            "homepage": "https://smartjobs.qld.gov.au",
            "currency": "AUD",
            "market": "Queensland",
            # A state government board, so a Sydney profile must not read it.
            # It is here for Queensland's public-sector titles -- teaching,
            # health, administration -- not for a sales profile, whose entire
            # Queensland public-sector supply is one posting.
            "regions": ("QLD",),
            # ``in_position`` ORs the words of a query; the head word keeps the
            # result about the role instead of everything the second word hits.
            "head_word": True,
        },
        "nzgovt": {
            "label": "NZ Government Jobs",
            "countries": ("NZ",),
            "search": _nz_search,
            "detail": None,
            "homepage": "https://jobs.govt.nz",
            "currency": "NZD",
            "market": "New Zealand",
            "head_word": True,
            "timeout": 35,
        },
    }
    for country, (host, currency, label) in _JB_HOSTS.items():
        sites[f"jbm:{country.lower()}"] = {
            "label": "Jobberman",
            "countries": (country,),
            "search": _jobberman_search_for(country),
            "detail": None,
            "homepage": host,
            "currency": currency,
            "market": label,
        }
    return sites


WORLD_SITES = _build_sites()


def site_ids() -> tuple:
    return tuple(WORLD_SITES)


def serves(site: str, country: object) -> bool:
    spec = WORLD_SITES.get(str(site or "").strip().lower())
    if not spec:
        return False
    return str(country or "").strip().upper() in spec["countries"]


def sites_for(country: object) -> tuple:
    code = str(country or "").strip().upper()
    return tuple(name for name, spec in WORLD_SITES.items() if code in spec["countries"])


__all__ = ["WORLD_SITES", "serves", "site_ids", "sites_for"]
