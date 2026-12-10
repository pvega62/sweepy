"""Workday boards read through the JSON their own careers page fetches.

A Workday tenant answers two keyless endpoints:

* ``POST /wday/cxs/{tenant}/{site}/jobs`` returns 20 postings per page plus a
  facet map. ``limit`` caps at 20, so a board is read a few pages at a time.
* ``GET /wday/cxs/{tenant}/{site}{externalPath}`` returns one posting with the
  full HTML description, which is what scoring needs.

Two measured quirks shape this module. ``total`` is only trustworthy on the
first page, so paging stops on an empty batch rather than on a count. And
``searchText`` is fuzzy ("nurse" returned two unrelated postings), so titles are
matched in memory instead of being trusted to the server.

A board is one line in ``data/sources/workday_boards.txt``:

    nvidia.wd5/NVIDIAExternalCareerSite   # 2000 postings, tech, NVIDIA
"""

from __future__ import annotations

import logging
import os
import re
import time
from typing import Dict, List, Optional

import requests

from engine.locations import state_name
from engine.sources._common import USER_AGENT, html_to_text, title_matches

log = logging.getLogger("sweepy.engine.sources.workday")

_DATA_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
    "data",
    "sources",
)
SEED_FILE = "workday_boards.txt"

PAGE_SIZE = 20
DEFAULT_PAGES = 3
DEFAULT_DETAILS = 15
DEFAULT_SEARCHES = 6

_HEADERS = {
    "User-Agent": USER_AGENT,
    "Accept": "application/json",
    "Content-Type": "application/json",
}

_BOARD_RE = re.compile(r"^(?P<tenant>[A-Za-z0-9_-]+)\.(?P<host>wd\d+)$")

# Where a city is present, Workday writes a street address and a state/ZIP tail:
# "18275 Kenrick Ave, Lakeville,MN 55044-7306". Where it is absent, the same
# field carries a site name instead: "NYP/Queens Medical Group". Those are two
# different things and the area filter must not read the second as a city.
_ADDRESS_RE = re.compile(r"([A-Z]{2})\s+(\d{5}(?:-\d{4})?)\s*$")

# Facet ids are tenant-specific, so the first read of a board teaches the map and
# later reads of the same board reuse it.
_STATE_FACET_CACHE: Dict[str, Dict[str, str]] = {}
_STATE_FACET_KEY = "Location_Region_State_Province"


def parse_board(value: str) -> Optional[Dict[str, str]]:
    """Split ``tenant.wd5/Site`` into its three parts, or ``None`` when malformed."""
    text = str(value or "").strip()
    if not text or "/" not in text:
        return None
    host_part, site = text.split("/", 1)
    match = _BOARD_RE.match(host_part)
    if not match or not site.strip() or "/" in site:
        return None
    return {
        "tenant": match.group("tenant"),
        "host": match.group("host"),
        "site": site.strip(),
        "board": f"{host_part}/{site.strip()}",
    }


def load_workday_boards(base_dir: Optional[str] = None, country: str = "") -> List[dict]:
    """Read the verified seed file, keeping the count, sector, and employer label.

    Each entry proves itself: ``tools/probe_workday.py`` writes a line only
    after the board answered with a posting count.

    A line ends with an optional country: a two-letter code (``# 1054 postings,
    education, Ohio State, US``) or ``ALL`` for a board that carries postings in
    many countries. Older lines carry neither and read as American, which is
    what every one of them was probed against. Pass ``country`` to keep only
    that country's boards plus the global ones: a London sweep must not spend
    its requests on Ohio, and a profile that finds no seed for its country gets
    told so instead of a silent zero.
    """
    path = os.path.join(base_dir or _DATA_DIR, SEED_FILE)
    if not os.path.exists(path):
        return []
    rows: List[dict] = []
    with open(path, "r", encoding="utf-8") as handle:
        for line in handle:
            raw = line.strip()
            if not raw or raw.startswith("#"):
                continue
            value, _, note = raw.partition("#")
            board = value.strip()
            if not board:
                continue
            fields = [part.strip() for part in note.split(",")]
            count = 0
            if fields and fields[0].lower().endswith("postings"):
                try:
                    count = int(fields[0].split()[0])
                except (IndexError, ValueError):
                    count = 0
            tail = fields[-1].upper() if fields else ""
            if tail == "ALL":
                board_country = "ALL"
            else:
                board_country = tail if len(tail) == 2 and tail.isalpha() else "US"
            rows.append(
                {
                    "board": board,
                    "count": count,
                    "sector": fields[1] if len(fields) > 1 else "",
                    "label": fields[2] if len(fields) > 2 else "",
                    "country": board_country,
                }
            )
    wanted = str(country or "").strip().upper()
    if wanted:
        rows = [row for row in rows if row["country"] in (wanted, "ALL")]
    return rows


def list_url(parts: Dict[str, str]) -> str:    return (
        f"https://{parts['tenant']}.{parts['host']}.myworkdayjobs.com"
        f"/wday/cxs/{parts['tenant']}/{parts['site']}/jobs"
    )


def public_url(parts: Dict[str, str], external_path: str) -> str:
    """The URL a person opens. Workday answers both the long and the short form."""
    path = str(external_path or "")
    if not path.startswith("/"):
        path = "/" + path
    return (
        f"https://{parts['tenant']}.{parts['host']}.myworkdayjobs.com"
        f"/en-US/{parts['site']}{path}"
    )


def _company_label(parts: Dict[str, str], label: str = "") -> str:
    """Prefer the employer name from the seed comment, else title-case the tenant."""
    clean = str(label or "").strip()
    if clean:
        return clean
    return parts["tenant"].replace("-", " ").replace("_", " ").title()


def _place(text: str) -> str:
    """Turn ``18275 Kenrick Ave, Lakeville,MN 55044-7306`` into ``Lakeville, MN``.

    Workday publishes a street address where every other source publishes a
    city. The area filter reads the city, so a raw address silently reads as
    out-of-area. The last non-street segment before the state wins; when no city
    can be recovered the raw text stays, and the filter treats it as unknown
    rather than guessing.
    """
    raw = str(text or "").strip()
    if not raw:
        return ""
    match = _ADDRESS_RE.search(raw)
    if not match:
        return raw
    region = match.group(1)
    head = raw[: match.start()].rstrip(" ,")
    segments = [part.strip() for part in head.split(",") if part.strip()]
    skip = ("ste", "suite", "unit", "bldg", "building", "floor", "fl", "room")
    city = ""
    for segment in reversed(segments):
        lowered = segment.lower()
        if segment[:1].isdigit() or lowered.startswith(skip):
            continue
        city = segment
        break
    if not city:
        return raw
    return f"{city}, {region}"


def normalize(posting: dict, parts: Dict[str, str], label: str = "") -> Optional[dict]:
    """Normalize one listed posting. The description arrives with the detail read."""
    external_path = str((posting or {}).get("externalPath") or "")
    title = str((posting or {}).get("title") or "").strip()
    if not external_path or not title:
        return None
    location = str(posting.get("locationsText") or "").strip()
    place = _place(location)
    bullets = posting.get("bulletFields") or []
    job_id = ""
    if isinstance(bullets, list) and bullets:
        job_id = str(bullets[0] or "")
    if not job_id:
        job_id = external_path.rsplit("_", 1)[-1]
    # The list says "Posted Today"; only the detail endpoint dates a posting, so
    # a human phrase is dropped here and filled from ``startDate`` later.
    posted = str(posting.get("postedOn") or "").strip()
    if not posted[:4].isdigit():
        posted = ""
    return {
        "id": job_id,
        "platform": "Workday",
        "url": public_url(parts, external_path),
        "apply_url": "",
        "title": title,
        "company": _company_label(parts, label),
        "location": place,
        "job_type": str(posting.get("timeType") or ""),
        "date_posted": posted,
        "description": "",
        "min_amount": 0.0,
        "max_amount": 0.0,
        "currency": "USD",
        "department": "",
        "remote": "remote" in location.lower(),
        "workplace_type": "Remote" if "remote" in location.lower() else "",
        "external_path": external_path,
    }


def states_for_location(location: str) -> List[str]:
    """Turn ``New York, NY`` (or ``New York``) into ``["New York"]``.

    Returns an empty list when the text names no US state, so a profile written
    for another country reads the board unfiltered rather than empty.
    """
    text = str(location or "").strip()
    if not text:
        return []
    candidates = [text]
    if "," in text:
        candidates.insert(0, text.split(",")[-1].strip())
    parts = text.replace(",", " ").split()
    candidates.extend(reversed(parts[-2:]))
    for candidate in candidates:
        name = state_name(candidate)
        if name:
            return [name]
    return []


class RateLimited(RuntimeError):
    """A board refused with 429 and one short retry was not enough.

    Raising a distinct error lets the board reader stop paging instead of paying
    three sleeps per request against a host that has already said no. Measured
    2026-12-08: three refused list calls and four refused detail calls cost about
    eighty seconds of silent sleeping.
    """


def _retry_after_seconds(exc: Exception, default: float) -> float:
    """Read Retry-After from a response, bounded so a sweep cannot hang."""
    response = getattr(exc, "response", None)
    raw = getattr(response, "headers", {}) or {}
    try:
        value = float(str(raw.get("Retry-After") or "").strip())
    except (TypeError, ValueError):
        return default
    return max(0.0, min(value, 30.0))


def _request_json(method: str, url: str, timeout: float, body: Optional[dict] = None) -> dict:
    """One JSON call, retried only when the answer is worth retrying.

    Measured: repeated hits on the same board inside a few seconds return 200
    with no JSON. The retry rides that out instead of losing a whole board.
    A 404 is a different thing — the tenant, host, or site does not exist — and
    three attempts with backoff turned every dead board into six wasted seconds.
    That cost is why a seed probe took minutes per employer.

    A 429 gets one short retry that honours ``Retry-After``, then raises
    :class:`RateLimited` so the caller stops paging this board.
    """
    last: Optional[Exception] = None
    rate_limited = False
    attempts = 3
    for attempt in range(attempts):
        try:
            if method == "POST":
                resp = requests.post(url, json=body or {}, headers=_HEADERS, timeout=timeout)
            else:
                resp = requests.get(url, headers=_HEADERS, timeout=timeout)
            resp.raise_for_status()
            payload = resp.json()
            if isinstance(payload, dict):
                return payload
            last = ValueError("response was not a JSON object")
        except requests.HTTPError as exc:
            status = getattr(getattr(exc, "response", None), "status_code", 0) or 0
            if 400 <= status < 500 and status != 429:
                raise
            if status == 429:
                last = exc
                if rate_limited:
                    # Second refusal: stop asking, and let the caller record one skip.
                    raise RateLimited(url) from exc
                rate_limited = True
                time.sleep(_retry_after_seconds(exc, 5.0))
                continue
            last = exc
        except Exception as exc:  # noqa: BLE001 - retried below, raised after
            last = exc
        time.sleep(2 * (attempt + 1))
    raise last if last else RuntimeError("workday request failed")


def _list_body(
    offset: int, applied: Optional[Dict[str, List[str]]] = None, search_text: str = ""
) -> dict:
    """One list request body. ``search_text`` is Workday's own fuzzy search."""
    return {
        "appliedFacets": applied or {},
        "limit": PAGE_SIZE,
        "offset": offset,
        "searchText": str(search_text or ""),
    }


def _facet_ids(
    url: str,
    states: List[str],
    timeout: float,
    cache_key: str = "",
) -> List[str]:
    """Resolve state names to this tenant's facet ids.

    ``appliedFacets`` filters pages server-side, which is the difference between
    reading the newest 60 postings of a 2,000-posting board and reading 60 of the
    postings that are actually in the state. Descriptors are the tenant's own
    labels ("New York", "New York, NY"), so the match is a prefix on the name.
    """
    wanted = [str(state or "").strip().lower() for state in states if str(state or "").strip()]
    if not wanted:
        return []
    known = _STATE_FACET_CACHE.get(cache_key) if cache_key else None
    if known is None:
        payload = _request_json("POST", url, timeout, _list_body(0))
        known = {}
        for facet in payload.get("facets") or []:
            if str(facet.get("facetParameter") or "") != _STATE_FACET_KEY:
                continue
            for value in facet.get("values") or []:
                label = str(value.get("descriptor") or "").strip().lower()
                facet_id = str(value.get("id") or "").strip()
                if label and facet_id:
                    known[label] = facet_id
        if cache_key:
            _STATE_FACET_CACHE[cache_key] = known
    ids: List[str] = []
    for state in wanted:
        for label, facet_id in known.items():
            if label == state or label.startswith(state + ","):
                if facet_id not in ids:
                    ids.append(facet_id)
                break
    return ids


def fetch_workday_board(
    board: str,
    titles: Optional[List[str]] = None,
    timeout: float = 20,
    pages: int = DEFAULT_PAGES,
    label: str = "",
    max_details: int = DEFAULT_DETAILS,
    states: Optional[List[str]] = None,
    search: bool = True,
    max_searches: int = DEFAULT_SEARCHES,
) -> List[dict]:
    """Read one board and keep the titles that match.

    A page holds 20 postings and the endpoint stops at ``total``, so paging is
    only a way to read a small board. A board bigger than the page budget would
    answer with its newest postings — the roles that opened this week, not the
    role someone can do. When ``search`` is on and the board is that large, the
    reader asks the board for each title instead: ``searchText`` is Workday's own
    server-side search, which reaches a posting 700 rows down the list. Titles
    are still filtered in memory because that search is fuzzy. ``states``
    narrows every request to the places the searcher asked for. The first
    ``max_details`` matches then get their description from the detail endpoint,
    which returns the posting body as JSON — far cheaper than parsing a Workday
    page in a browser. A malformed board line returns an empty list rather than
    raising, the same contract the other source readers follow.
    """
    parts = parse_board(board)
    if not parts:
        log.warning("Workday board %r is not 'tenant.wdN/Site'; skipping", board)
        return []

    url = list_url(parts)
    cache_key = f"{parts['tenant']}.{parts['host']}/{parts['site']}"
    facet_ids = _facet_ids(url, list(states or []), timeout, cache_key)
    applied = {_STATE_FACET_KEY: facet_ids} if facet_ids else {}
    budget = max(1, int(pages or 1))
    wanted = [str(title).strip() for title in (titles or []) if str(title).strip()]

    postings: List[dict] = []
    seen = set()

    def _take(rows) -> None:
        for raw in rows or []:
            row = raw or {}
            key = str(row.get("externalPath") or row.get("title") or "")
            if key and key in seen:
                continue
            if key:
                seen.add(key)
            postings.append(row)

    first = _request_json("POST", url, timeout, _list_body(0, applied))
    first_rows = first.get("jobPostings") or []
    _take(first_rows)
    try:
        total = int(first.get("total") or 0)
    except (TypeError, ValueError):
        total = 0

    # A refused board is not paged: pay the first request, report it once, and
    # let the sweep move on.
    try:
        if search and wanted and total > PAGE_SIZE * budget:
            # Big board: one request per title beats paging through the newest rows.
            for title in wanted[: max(1, int(max_searches or 1))]:
                payload = _request_json(
                    "POST", url, timeout, _list_body(0, applied, search_text=title)
                )
                _take(payload.get("jobPostings"))
        elif first_rows:
            for page in range(1, budget):
                payload = _request_json(
                    "POST", url, timeout, _list_body(page * PAGE_SIZE, applied)
                )
                rows = payload.get("jobPostings") or []
                if not rows:
                    break
                _take(rows)
    except RateLimited as exc:
        log.debug("Workday board %s rate limited; stopping this board: %s", board, exc)

    jobs: List[dict] = []
    for raw in postings:
        if not title_matches(str(raw.get("title") or ""), wanted):
            continue
        job = normalize(raw, parts, label)
        if job:
            jobs.append(job)

    for job in jobs[: max(0, int(max_details or 0))]:
        try:
            detail = fetch_workday_job(board, job["external_path"], timeout=timeout)
        except Exception as exc:  # noqa: BLE001 - a body never fails the board
            log.debug("Workday detail failed for %s: %s", job.get("url"), exc)
            continue
        if not detail:
            continue
        job["description"] = detail["description"] or job["description"]
        job["apply_url"] = detail["apply_url"] or job["apply_url"]
        job["date_posted"] = job["date_posted"] or detail["date_posted"]
        job["job_type"] = job["job_type"] or detail["job_type"]
        job["id"] = detail["job_id"] or job["id"]
        if detail["location"] and not job["location"]:
            job["location"] = detail["location"]
    return jobs


def fetch_workday_job(board: str, external_path: str, timeout: float = 20) -> Optional[dict]:
    """Read one posting's detail JSON. Returns the description and the dates."""
    parts = parse_board(board)
    if not parts or not external_path:
        return None
    path = str(external_path)
    if not path.startswith("/"):
        path = "/" + path
    url = (
        f"https://{parts['tenant']}.{parts['host']}.myworkdayjobs.com"
        f"/wday/cxs/{parts['tenant']}/{parts['site']}{path}"
    )
    resp = _request_json("GET", url, timeout)
    info = resp.get("jobPostingInfo") or {}
    if not isinstance(info, dict):
        return None
    return {
        "description": html_to_text(str(info.get("jobDescription") or "")),
        "apply_url": str(info.get("externalUrl") or ""),
        "location": str(info.get("location") or ""),
        "date_posted": str(info.get("startDate") or info.get("postedOn") or ""),
        "job_type": str(info.get("timeType") or ""),
        "job_id": str(info.get("jobReqId") or ""),
    }


__all__ = [
    "DEFAULT_DETAILS",
    "DEFAULT_PAGES",
    "DEFAULT_SEARCHES",
    "PAGE_SIZE",
    "fetch_workday_board",
    "fetch_workday_job",
    "list_url",
    "load_workday_boards",
    "normalize",
    "parse_board",
    "public_url",
    "states_for_location",
]
