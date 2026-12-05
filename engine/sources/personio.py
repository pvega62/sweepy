"""Personio public job board reader.

Every Personio tenant publishes its board as XML at
``https://{tenant}.jobs.personio.de/xml?language=en``. The feed holds the whole
description per position, so a Personio posting arrives ready to score. No key
and no account.
"""

from __future__ import annotations

import logging
import xml.etree.ElementTree as ET
from typing import List, Optional

import requests

from engine.sources._common import USER_AGENT, html_to_text, title_matches

log = logging.getLogger("sweepy.engine.sources.personio")

_XML_API = "https://{tenant}.jobs.personio.de/xml?language=en"
_JOB_URL = "https://{tenant}.jobs.personio.de/job/{job_id}"
_HEADERS = {"User-Agent": USER_AGENT, "Accept": "application/xml"}


def _text(node, tag: str) -> str:
    found = node.find(tag)
    if found is None:
        return ""
    return "".join(found.itertext()).strip()


def _offices(position) -> str:
    names = []
    primary = _text(position, "office")
    if primary:
        names.append(primary)
    for extra in position.findall("additionalOffices/office"):
        name = (extra.text or "").strip()
        if name and name not in names:
            names.append(name)
    return ", ".join(names)


def _description(position) -> str:
    parts = []
    for item in position.findall("jobDescriptions/jobDescription"):
        heading = _text(item, "name")
        body = html_to_text(_text(item, "value"))
        block = "\n".join(part for part in (heading, body) if part.strip())
        if block.strip():
            parts.append(block)
    return "\n\n".join(parts)


def normalize(position, tenant: str) -> Optional[dict]:
    """Normalize one Personio ``position`` element into the shared job dict."""
    job_id = _text(position, "id")
    title = _text(position, "name")
    if not job_id or not title:
        return None
    description = _description(position)
    if not description.strip():
        # Several tenants publish an empty jobDescriptions block. The keyword
        # list is the only text they give, and it names the real tools and
        # duties, so it scores better than an empty body.
        description = ", ".join(
            word.strip() for word in _text(position, "keywords").split(",") if word.strip()
        )
    return {
        "id": job_id,
        "platform": "Personio",
        "url": _JOB_URL.format(tenant=tenant, job_id=job_id),
        "apply_url": _JOB_URL.format(tenant=tenant, job_id=job_id),
        "title": title,
        "company": tenant.replace("-", " ").title(),
        "location": _offices(position),
        "job_type": _text(position, "employmentType"),
        "date_posted": _text(position, "createdAt"),
        "description": description,
        "min_amount": 0.0,
        "max_amount": 0.0,
        # Personio serves European employers. Stamping USD on a German posting
        # made a EUR board read as a US one, so leave the currency unknown until
        # a salary says otherwise.
        "currency": "",
        "department": _text(position, "department"),
        "remote": False,
        "workplace_type": "",
    }


def fetch_personio_tenant(
    tenant: str, titles: Optional[List[str]] = None, timeout: float = 25
) -> List[dict]:
    """Fetch and normalize every listed position for one Personio tenant."""
    response = requests.get(_XML_API.format(tenant=tenant), headers=_HEADERS, timeout=timeout)
    response.raise_for_status()
    root = ET.fromstring(response.content)
    jobs = []
    for position in root.findall("position"):
        if not title_matches(_text(position, "name"), list(titles or [])):
            continue
        job = normalize(position, tenant)
        if job:
            jobs.append(job)
    return jobs
