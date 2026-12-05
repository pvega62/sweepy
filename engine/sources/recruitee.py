"""Recruitee public job board reader.

Every Recruitee tenant publishes its whole board at
``https://{tenant}.recruitee.com/api/offers/`` with no key and no account. The
payload carries the description and the requirements inline, so a Recruitee
posting arrives ready to score.
"""

from __future__ import annotations

import logging
from typing import List, Optional

import requests

from engine.sources._common import USER_AGENT, html_to_text, title_matches

log = logging.getLogger("sweepy.engine.sources.recruitee")

_API = "https://{tenant}.recruitee.com/api/offers/"
_HEADERS = {"User-Agent": USER_AGENT, "Accept": "application/json"}


def _location(offer: dict) -> str:
    city = str(offer.get("city") or "").strip()
    state = str(offer.get("state_name") or "").strip()
    country = str(offer.get("country") or "").strip()
    parts = [part for part in (city, state) if part]
    location = ", ".join(dict.fromkeys(parts))
    if not location:
        location = country
    elif country and country.lower() not in location.lower():
        location = f"{location}, {country}"
    if offer.get("remote"):
        location = f"{location} (Remote)" if location else "Remote"
    return location


def _salary(offer: dict) -> tuple:
    salary = offer.get("salary")
    if not isinstance(salary, dict):
        return 0.0, 0.0, "USD"
    try:
        minimum = float(salary.get("min") or 0)
        maximum = float(salary.get("max") or 0)
    except (TypeError, ValueError):
        minimum, maximum = 0.0, 0.0
    return minimum, maximum, str(salary.get("currency") or "USD")


def _workplace(offer: dict) -> str:
    if offer.get("remote"):
        return "remote"
    if offer.get("hybrid"):
        return "hybrid"
    if offer.get("on_site"):
        return "on-site"
    return ""


def normalize(offer: dict, tenant: str) -> Optional[dict]:
    """Normalize one Recruitee offer into the shared source job dict."""
    url = str(offer.get("careers_url") or offer.get("careers_apply_url") or "").strip()
    title = str(offer.get("title") or "").strip()
    if not url or not title:
        return None
    body = "\n\n".join(
        part
        for part in (
            html_to_text(offer.get("description") or ""),
            html_to_text(offer.get("requirements") or ""),
        )
        if part.strip()
    )
    company = str(offer.get("company_name") or tenant).strip()
    minimum, maximum, currency = _salary(offer)
    return {
        "id": str(offer.get("id") or ""),
        "platform": "Recruitee",
        "url": url,
        "apply_url": str(offer.get("careers_apply_url") or url),
        "title": title,
        "company": company,
        "location": _location(offer),
        "job_type": str(offer.get("employment_type_code") or ""),
        "date_posted": str(offer.get("published_at") or offer.get("created_at") or ""),
        "description": body,
        "min_amount": minimum,
        "max_amount": maximum,
        "currency": currency,
        "department": str(offer.get("department") or ""),
        "remote": bool(offer.get("remote")),
        "workplace_type": _workplace(offer),
    }


def fetch_recruitee_tenant(
    tenant: str, titles: Optional[List[str]] = None, timeout: float = 20
) -> List[dict]:
    """Fetch and normalize every listed offer for one Recruitee tenant."""
    response = requests.get(_API.format(tenant=tenant), headers=_HEADERS, timeout=timeout)
    response.raise_for_status()
    payload = response.json() or {}
    jobs = []
    for raw in payload.get("offers") or []:
        if not isinstance(raw, dict):
            continue
        if not title_matches(str(raw.get("title") or ""), list(titles or [])):
            continue
        job = normalize(raw, tenant)
        if job:
            jobs.append(job)
    return jobs
