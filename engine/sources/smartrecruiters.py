"""SmartRecruiters public postings API.

Verified from this machine on 2026-12-01: ``SGS`` answers 200 with 3,568
postings, ``Securitas`` with 1,298, ``Aramark`` with 654. No key, no account,
and no browser: the endpoint is open JSON, so this is a native source rather
than an optional engine.

Two request shapes matter for the runtime budget:

* the list call returns 100 postings per page and carries the title, the full
  location, the release date, and the employment type;
* the detail call returns the posting body and the employer's own apply URL.

Descriptions cost one request each, so :func:`fetch_smartrecruiters_slug` reads
the list first, drops every title the search does not recognize, and only then
pays for the bodies. That keeps an employer with thousands of postings inside
a handful of requests plus the matches.
"""

from __future__ import annotations

import logging
from typing import List, Optional

import requests

from engine.sources._common import USER_AGENT, html_to_text, title_matches

log = logging.getLogger("sweepy.engine.sources.smartrecruiters")

_API = "https://api.smartrecruiters.com/v1/companies/{slug}/postings"
_POSTING_URL = "https://jobs.smartrecruiters.com/{slug}/{posting_id}"
_HEADERS = {"User-Agent": USER_AGENT}
_PAGE_SIZE = 100
# A posting body is worth reading, but not for every match at a chain with
# hundreds of them. The cap keeps one large employer from owning the run.
_DEFAULT_MAX_DETAILS = 40


def _location(raw: dict) -> tuple:
    """Return ``(label, remote, workplace_type)`` for one list row."""
    loc = raw.get("location") or {}
    remote = bool(loc.get("remote"))
    hybrid = bool(loc.get("hybrid"))
    full = str(loc.get("fullLocation") or "").strip()
    if not full:
        parts = [
            str(loc.get("city") or "").strip(),
            str(loc.get("region") or "").strip(),
        ]
        full = ", ".join(part for part in parts if part)
    workplace = "remote" if remote else ("hybrid" if hybrid else "")
    if remote:
        return (f"{full} (Remote)" if full else "Remote"), True, workplace
    return full, False, workplace


def normalize(job: dict, slug: str) -> Optional[dict]:
    """Normalize one SmartRecruiters list row into the shared source dict."""
    posting_id = str(job.get("id") or "").strip()
    if not posting_id:
        return None
    company = (job.get("company") or {}).get("name") or slug.replace("-", " ").title()
    location, remote, workplace = _location(job)
    employment = (job.get("typeOfEmployment") or {}).get("label") or ""
    country = str((job.get("location") or {}).get("country") or "").lower()
    return {
        "id": posting_id,
        "platform": "SmartRecruiters",
        "url": _POSTING_URL.format(slug=slug, posting_id=posting_id),
        "apply_url": "",
        "title": str(job.get("name") or "").strip(),
        "company": str(company),
        "location": location,
        "job_type": str(employment),
        "date_posted": str(job.get("releasedDate") or ""),
        "description": "",
        "min_amount": 0.0,
        "max_amount": 0.0,
        "currency": "USD" if country == "us" else "",
        "department": str(job.get("department") or (job.get("function") or {}).get("label") or ""),
        "remote": remote,
        "workplace_type": workplace,
    }


def _posting_body(detail: dict) -> str:
    """Join the sections a reader needs: the summary and the requirements."""
    sections = ((detail.get("jobAd") or {}).get("sections") or {})
    chunks: List[str] = []
    for key in ("jobDescription", "qualifications"):
        block = sections.get(key) or {}
        text = block.get("text") or ""
        if not text and block.get("html"):
            text = html_to_text(block["html"])
        text = str(text).strip()
        if text:
            chunks.append(text)
    return "\n\n".join(chunks)


def enrich(job: dict, slug: str, timeout: float = 20) -> dict:
    """Fill a row's body and apply URL from the detail endpoint.

    A failed detail call leaves the row usable: the title, location, and link
    survive, and the report marks the card as carrying no description.
    """
    api = f"{_API.format(slug=slug)}/{job['id']}"
    try:
        resp = requests.get(api, headers=_HEADERS, timeout=timeout)
        resp.raise_for_status()
        detail = resp.json()
    except Exception as exc:  # noqa: BLE001 - one bad posting must not end the board
        log.debug("SmartRecruiters detail failed for %s/%s: %s", slug, job["id"], exc)
        return job

    body = _posting_body(detail)
    if body:
        job["description"] = body
        job["needs_description"] = False
    if detail.get("applyUrl"):
        job["apply_url"] = str(detail["applyUrl"])
    if detail.get("postingUrl"):
        job["url"] = str(detail["postingUrl"])
    location, remote, workplace = _location(detail)
    if location:
        job["location"] = location
        job["remote"] = remote
        job["workplace_type"] = workplace
    if detail.get("releasedDate"):
        job["date_posted"] = str(detail["releasedDate"])
    return job


def fetch_smartrecruiters_slug(
    slug: str,
    titles: Optional[List[str]] = None,
    country: str = "",
    max_postings: int = 1000,
    max_details: int = _DEFAULT_MAX_DETAILS,
    timeout: float = 20,
) -> List[dict]:
    """Fetch one employer's postings, then read bodies for the title matches.

    ``titles`` narrows what gets a detail request. Without it every row is
    kept, and only the first ``max_details`` rows get a body.
    """
    params = {"limit": _PAGE_SIZE}
    if country:
        params["country"] = country

    rows: List[dict] = []
    offset = 0
    total = None
    while offset < max_postings:
        page_params = {**params, "offset": offset}
        resp = requests.get(_API.format(slug=slug), params=page_params, headers=_HEADERS, timeout=timeout)
        resp.raise_for_status()
        data = resp.json()
        if total is None:
            total = int(data.get("totalFound") or 0)
        content = data.get("content") or []
        if not content:
            break
        for raw in content:
            job = normalize(raw, slug)
            if job:
                rows.append(job)
        offset += len(content)
        if total and offset >= total:
            break
        if len(content) < _PAGE_SIZE:
            break

    if titles:
        rows = [job for job in rows if title_matches(job.get("title", ""), titles)]

    for job in rows[: max(0, max_details)]:
        enrich(job, slug, timeout=timeout)

    if total is not None and titles:
        log.debug("SmartRecruiters %s: %s of %s postings matched", slug, len(rows), total)
    return rows
