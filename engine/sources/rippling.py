"""Rippling public job board reader.

Every Rippling tenant publishes its board at
``https://api.rippling.com/platform/api/ats/v1/board/{slug}/jobs``. The list
carries a title, a department, a location, and the posting URL; it carries no
body, so these postings score on their titles until the backfill pass fetches
the page.
"""

from __future__ import annotations

import logging
from typing import List, Optional

import requests

from engine.sources._common import USER_AGENT, title_matches

log = logging.getLogger("sweepy.engine.sources.rippling")

_API = "https://api.rippling.com/platform/api/ats/v1/board/{slug}/jobs"
_HEADERS = {"User-Agent": USER_AGENT, "Accept": "application/json"}


def _label(value) -> str:
    if isinstance(value, dict):
        return str(value.get("label") or value.get("id") or "").strip()
    return str(value or "").strip()


def normalize(job: dict, slug: str) -> Optional[dict]:
    """Normalize one Rippling posting into the shared source job dict."""
    url = str(job.get("url") or "").strip()
    title = str(job.get("name") or job.get("title") or "").strip()
    if not url or not title:
        return None
    return {
        "id": str(job.get("uuid") or job.get("id") or ""),
        "platform": "Rippling",
        "url": url,
        "apply_url": url,
        "title": title,
        "company": str(job.get("company") or slug.replace("-", " ").title()).strip(),
        "location": _label(job.get("workLocation")),
        "job_type": _label(job.get("employmentType")),
        "date_posted": str(job.get("created_at") or job.get("createdAt") or ""),
        "description": "",
        "min_amount": 0.0,
        "max_amount": 0.0,
        "currency": "USD",
        "department": _label(job.get("department")),
        "remote": "remote" in _label(job.get("workLocation")).lower(),
        "workplace_type": "",
    }


def fetch_rippling_slug(
    slug: str, titles: Optional[List[str]] = None, timeout: float = 20
) -> List[dict]:
    """Fetch and normalize every listed posting for one Rippling board."""
    response = requests.get(_API.format(slug=slug), headers=_HEADERS, timeout=timeout)
    response.raise_for_status()
    payload = response.json() or []
    if isinstance(payload, dict):
        payload = payload.get("jobs") or payload.get("data") or []
    jobs = []
    for raw in payload:
        if not isinstance(raw, dict):
            continue
        if not title_matches(str(raw.get("name") or raw.get("title") or ""), list(titles or [])):
            continue
        job = normalize(raw, slug)
        if job:
            jobs.append(job)
    return jobs
