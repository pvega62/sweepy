"""Deep links for the channels worth a second look.

Sweepy builds the exact search URL a person would land on, with the profile's
titles and location already filled in.

Two cases sit under one heading, and the wording keeps them apart. JobSpy
answers for Indeed and ZipRecruiter, so a London sweep that found 72 Indeed
postings had already read that source; the link still earns its place because a
browser search applies filters Sweepy does not model — date posted, distance,
salary band, experience level. NEOGOV, Snagajob, and Craigslist have no reader
at all, and for those the link is the only route.

A line that says "Sweepy cannot read them" beside a source that just returned
postings teaches a reader to distrust the rest of the report, so that sentence
is gone.
"""

from __future__ import annotations

import logging
import re
from typing import Dict, List, Optional
from urllib.parse import quote_plus

from engine.countries import has_indeed_route

log = logging.getLogger("sweepy.engine.handoff")

# Each template takes ``q`` (title), ``l`` (location), and ``radius`` (miles).
# A template may use only the fields it needs.
SOURCES: Dict[str, str] = {
    "Indeed": "https://{domain}/jobs?q={q}&l={l}",
    "ZipRecruiter": "https://www.ziprecruiter.com/jobs-search?search={q}&location={l}",
    "GovernmentJobs": "https://www.governmentjobs.com/jobs?keyword={q}&location={l}",
    "Snagajob": "https://www.snagajob.com/search?q={q}&w={l}",
    "Craigslist": "https://{city}.craigslist.org/search/jjj?query={q}",
}

# Indeed names most of its sites after the ISO code and two after something
# else. A London user who lands on www.indeed.com sees American postings, which
# is the defect the country routing fixed for the sweep itself.
_INDEED_DOMAINS = {"US": "www.indeed.com", "GB": "uk.indeed.com"}

# The three American services below answer nothing useful outside the United
# States, and Craigslist keys its sites on North American city names, so
# ``London, UK`` becomes London, Ontario. Offering the link is worse than
# leaving it out.
_US_ONLY = {"ZipRecruiter", "GovernmentJobs", "Snagajob"}
_NORTH_AMERICA_ONLY = {"Craigslist"}

# Why each one is a link rather than a result row. Kept short: it prints in the
# report and in the terminal. The first two are sources Sweepy reads, so their
# reason names what a browser adds instead of claiming the source is closed.
REASONS: Dict[str, str] = {
    "Indeed": "Sweepy reads it; a browser adds filters",
    "ZipRecruiter": "Sweepy reads it when enabled; a browser adds filters",
    "GovernmentJobs": "NEOGOV blocks automated requests",
    "Snagajob": "blocks automated requests",
    "Craigslist": "blocks automated requests",
}


def craigslist_city(location: str) -> str:
    """Turn ``New York, NY`` into the ``newyork`` subdomain Craigslist uses.

    Craigslist keys its sites on the city name with no spaces and no state.
    """
    text = str(location or "").strip()
    if not text:
        return ""
    city = text.split(",")[0]
    city = re.sub(r"[^a-z0-9 ]", "", city.lower())
    city = re.sub(r"\s+", "", city)
    # A ZIP-shaped location cannot name a Craigslist site.
    if not city or city.isdigit():
        return ""
    return city


def indeed_domain(country: str = "") -> str:
    """The Indeed site a person in this country lands on."""
    code = str(country or "").strip().upper()
    if not code:
        return "www.indeed.com"
    if code in _INDEED_DOMAINS:
        return _INDEED_DOMAINS[code]
    return f"{code.lower()}.indeed.com"


def search_links(
    titles: Optional[List[str]] = None,
    location: str = "",
    radius_miles: Optional[float] = None,
    *,
    limit_titles: int = 2,
    country: str = "",
) -> List[dict]:
    """Build one link per title per blocked source.

    ``limit_titles`` caps how many titles appear. A profile with sixteen titles
    would otherwise produce eighty links, which is a wall of text rather than a
    handoff.

    ``country`` decides which sites to offer. Indeed gets that country's own
    domain, and the American-only services drop out, because a London user who
    clicks ``www.indeed.com`` or ``london.craigslist.org`` lands on the wrong
    continent. An empty country keeps every link, which is the old behavior.
    """
    wanted = [str(title).strip() for title in (titles or []) if str(title).strip()]
    if limit_titles > 0:
        wanted = wanted[:limit_titles]
    if not wanted:
        return []

    place = str(location or "").strip()
    city = craigslist_city(place)
    radius = int(float(radius_miles)) if radius_miles else 0
    code = str(country or "").strip().upper()
    domain = indeed_domain(code)
    overseas = bool(code) and code not in ("US", "CA")

    links: List[dict] = []
    for title in wanted:
        q = quote_plus(title)
        loc = quote_plus(place)
        for source, template in SOURCES.items():
            if source in _US_ONLY and code and code != "US":
                continue
            if source in _NORTH_AMERICA_ONLY and overseas:
                continue
            if source == "Indeed" and code and not has_indeed_route(code):
                # No site exists, so a link would open another country's jobs.
                continue
            if "{city}" in template:
                if not city:
                    continue
                url = template.format(q=q, city=city)
            else:
                url = template.format(q=q, l=loc, domain=domain)
                if radius and source == "Indeed":
                    url += f"&radius={radius}"
            links.append(
                {
                    "source": source,
                    "title": title,
                    "url": url,
                    "reason": REASONS.get(source, ""),
                }
            )
    return links


def group_by_source(links: List[dict]) -> Dict[str, List[dict]]:
    """Group links so the report can print one line per source."""
    grouped: Dict[str, List[dict]] = {}
    for link in links or []:
        grouped.setdefault(str(link.get("source") or ""), []).append(link)
    return grouped


def console_lines(links: List[dict]) -> List[str]:
    """Return the terminal block that hands the searches over."""
    if not links:
        return []
    grouped = group_by_source(links)
    lines = ["", "  Search these yourself:"]
    for source, entries in grouped.items():
        reason = entries[0].get("reason") or ""
        suffix = f" - {reason}" if reason else ""
        lines.append(f"    {source}{suffix}")
        for entry in entries:
            lines.append(f"      {entry['title']}: {entry['url']}")
    return lines
