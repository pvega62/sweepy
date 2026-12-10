"""Grow the ATS board lists without asking the user who is hiring.

Every ATS Sweepy reads takes a tenant slug, and no ATS publishes a directory of
its tenants. Ashby is the clearest case, checked 2026-12-08: the board root
answers 404, ``sitemap.xml`` answers 404, the posting API answers 401 without a
slug, and the tenant lives in the path (``jobs.ashbyhq.com/<org>``) rather than a
subdomain, so certificate transparency cannot list it either. The slug has to come
from somewhere, and asking a job seeker to name the employer puts the search
backwards: the sweep exists because they do not know who is hiring.

This module turns the question around. It collects employer names Sweepy already
sees and asks each ATS whether that employer has a board:

* the monthly Hacker News "Who is hiring" thread names hundreds of employers;
* the newest result file lists every employer the last sweep already found.

A name becomes a board only when the endpoint answers with at least one live
posting, so a guess never reaches a seed file. Confirmed slugs land in
``data/sources/<platform>_harvested.txt`` through :func:`engine.harvest.append_harvested`,
which keeps them apart from the curated lists.
"""

from __future__ import annotations

import json
import logging
import re
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

log = logging.getLogger("sweepy.engine.board_discovery")

USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Sweepy/4.2 (+https://github.com/pvega62/sweepy)"
TIMEOUT_SECONDS = 10.0
DEFAULT_WORKERS = 8
MAX_COMPANIES = 300

PROBES: Dict[str, str] = {
    "greenhouse": "https://boards-api.greenhouse.io/v1/boards/{s}/jobs",
    "ashby": "https://api.ashbyhq.com/posting-api/job-board/{s}",
    "lever": "https://api.lever.co/v0/postings/{s}?mode=json",
    "workable": "https://apply.workable.com/api/v1/widget/accounts/{s}",
    "smartrecruiters": "https://api.smartrecruiters.com/v1/companies/{s}/postings?limit=1",
    # Verified 2026-12-08 against real seeds: rippling answered 200 with 220 KB,
    # recruitee 200 with 470 KB, personio 200 with 1.2 MB, and a bogus tenant
    # answered 404 on both hosts, so live and dead stay distinguishable.
    "rippling": "https://api.rippling.com/platform/api/ats/v1/board/{s}/jobs",
    "recruitee": "https://{s}.recruitee.com/api/offers/",
    "personio": "https://{s}.jobs.personio.de/xml?language=en",
}

# Workday is absent on purpose: a tenant is ``tenant.wdN/Site``, three parts, so a
# company name alone cannot resolve it without guessing a pod and a site spelling
# across 21 pods. Workday tenants arrive from the harvest and the CDX walk only.

ACTIVE_PLATFORMS: Tuple[str, ...] = (
    "greenhouse",
    "ashby",
    "lever",
    "workable",
    "rippling",
    "recruitee",
    "personio",
)

_SUFFIXES = re.compile(
    r"\b(inc|llc|ltd|corp|corporation|co|gmbh|the|company|group|ag|lp|llp|plc|sa)\b",
    re.IGNORECASE,
)
_DESCRIPTORS = re.compile(
    r"\b(consulting|services|technologies|technology|solutions|systems|"
    r"labs|group|analytics|software|digital|media|studios|partners|"
    r"international|holdings|logistics|freight|supply)\b",
    re.IGNORECASE,
)
# A hiring thread writes "Shepherd (Series B)" or "Mesmer (YC P25)"; the board
# slug never carries the parenthetical.
_TRAILING_NOTE = re.compile(r"\([^)]*\)\s*$")


def slug_candidates(name: str) -> List[str]:
    """Generate plausible board slugs from a company name, cheapest first."""
    out: List[str] = []
    raw = _TRAILING_NOTE.sub("", (name or "").strip()).strip()
    if not raw:
        return out
    stripped = _DESCRIPTORS.sub("", raw)
    for source in (raw, stripped):
        cleaned = _SUFFIXES.sub("", source).strip()
        if not cleaned:
            continue
        base = re.sub(r"[^a-z0-9]+", "", cleaned.lower())
        hyphen = re.sub(r"[^a-z0-9]+", "-", cleaned.lower()).strip("-")
        for slug in (base, hyphen):
            if slug and len(slug) >= 2:
                out.extend([slug, f"{slug}-1", f"{slug}1", f"{slug}_1"])
    return list(dict.fromkeys(out))


def _http_get(url: str, timeout: float = TIMEOUT_SECONDS) -> Tuple[int, bytes]:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.status, response.read()
    except urllib.error.HTTPError as exc:
        return exc.code, b""
    except (urllib.error.URLError, TimeoutError, OSError):
        return 0, b""


def _count(platform: str, body: bytes) -> int:
    """Return the posting count an endpoint reported, or -1 when unparseable.

    Personio answers XML rather than JSON, so it counts elements instead of
    decoding a document. Rippling nests its rows under ``items``.
    """
    if platform == "personio":
        text = body.decode("utf-8", "replace")
        for tag in ("<position>", "<job>", "<item>"):
            found = text.count(tag)
            if found:
                return found
        return 0 if "<" in text else -1

    try:
        payload = json.loads(body.decode("utf-8", "replace"))
    except (ValueError, UnicodeDecodeError):
        return -1
    if isinstance(payload, list):
        return len(payload) if platform == "lever" else -1
    if not isinstance(payload, dict):
        return -1
    for key in ("jobs", "content", "results", "items", "offers"):
        rows = payload.get(key)
        if isinstance(rows, list):
            return len(rows)
    if isinstance(payload.get("totalFound"), int):
        return payload["totalFound"]
    return -1


def probe_board(platform: str, slug: str, timeout: float = TIMEOUT_SECONDS) -> Optional[int]:
    """Return the live posting count when ``slug`` is a real board, else ``None``."""
    template = PROBES.get(platform)
    if not template:
        return None
    code, body = _http_get(template.format(s=slug), timeout)
    if code != 200:
        return None
    count = _count(platform, body)
    # An endpoint that answers 200 with an unreadable body proves nothing.
    return count if count > 0 else None


def fetch_hn_companies(limit: int = 200, timeout: float = TIMEOUT_SECONDS) -> List[str]:
    """Company names from the newest Hacker News "Who is hiring" thread."""
    search = (
        "https://hn.algolia.com/api/v1/search_by_date"
        "?query=%22Who%20is%20hiring%22&tags=story,author_whoishiring&hitsPerPage=1"
    )
    code, body = _http_get(search, timeout)
    if code != 200 or not body:
        return []
    try:
        hits = (json.loads(body.decode("utf-8", "replace")) or {}).get("hits") or []
    except ValueError:
        return []
    story_id = hits[0].get("objectID") if hits else None
    if not story_id:
        return []

    code, body = _http_get(f"https://hn.algolia.com/api/v1/items/{story_id}", timeout)
    if code != 200 or not body:
        return []
    try:
        children = (json.loads(body.decode("utf-8", "replace")) or {}).get("children") or []
    except ValueError:
        return []

    names: List[str] = []
    for child in children:
        text = str(child.get("text") or "")
        if not text:
            continue
        # A top-level comment opens with "Company | Role | Location | ...".
        first_line = re.sub(r"<[^>]+>", "", text.split("<p>", 1)[0]).strip()
        head = first_line.split("|", 1)[0].strip()
        if head and 2 <= len(head) <= 60 and "http" not in head.lower():
            names.append(head)
        if len(names) >= limit:
            break
    return list(dict.fromkeys(names))


ASHBY_CUSTOMERS_URL = "https://www.ashbyhq.com/customers"
# The customers page is a Next.js build, and the logo wall carries each customer
# as a display name inside its JSON payload. Measured 2026-12-08: 161 names, and
# 89 of them resolved to a live board through the posting API.
_NEXT_DATA = re.compile(
    r'(?s)<script id="__NEXT_DATA__" type="application/json">(.*?)</script>'
)
_COMPANY_FIELD = re.compile(r'"(?:companyName|company|logoAlt)"\s*:\s*"([^"]{2,40})"')


def companies_from_ashby_customers(limit: int = 200, timeout: float = TIMEOUT_SECONDS) -> List[str]:
    """Customer names from Ashby's own customers page.

    Ashby publishes no tenant directory, but its marketing site names the
    companies it serves. Every name here is a confirmed Ashby customer, so the
    probe asks only which slug spells it. A markup change returns an empty list
    rather than an error, because this is one source among several.
    """
    code, body = _http_get(ASHBY_CUSTOMERS_URL, timeout)
    if code != 200 or not body:
        return []
    match = _NEXT_DATA.search(body.decode("utf-8", "replace"))
    if not match:
        return []
    names = [name.strip() for name in _COMPANY_FIELD.findall(match.group(1))]
    return list(dict.fromkeys(name for name in names if name))[:limit]


def companies_from_results(results_dir: str = "results", limit: int = 200) -> List[str]:
    """Employer names from the newest result file, which the last sweep produced.

    These are employers already advertising a matching title, so they are the
    likeliest to have a board worth reading.
    """
    directory = Path(results_dir)
    if not directory.is_dir():
        return []
    files = sorted(
        (p for p in directory.glob("*.json") if not p.name.endswith("_export.json")),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    names: List[str] = []
    for path in files:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        rows = data if isinstance(data, list) else (data.get("jobs") or [])
        for row in rows if isinstance(rows, list) else []:
            if not isinstance(row, dict):
                continue
            name = str(row.get("company") or "").strip()
            if name and name not in names:
                names.append(name)
        if len(names) >= limit:
            break
    return names[:limit]


def _resolve_one(company: str, platforms: Sequence[str], timeout: float) -> List[Dict]:
    """Return the confirmed boards for one company name."""
    found: List[Dict] = []
    for platform in platforms:
        for slug in slug_candidates(company)[:6]:
            count = probe_board(platform, slug, timeout)
            if count:
                log.debug("Discovered %s board %s for %r (%d postings)", platform, slug, company, count)
                found.append({"platform": platform, "slug": slug, "count": count, "company": company})
                break
    return found


# ---------------------------------------------------------------------------
# Wayback CDX: the one index that lists tenant identifiers directly
# ---------------------------------------------------------------------------
# An ATS publishes no tenant directory, but the Internet Archive has crawled the
# job-board hosts for years, so an archived URL still spells the tenant. Measured
# 2026-12-08: a 3,000-row window of boards.greenhouse.io held 44 slugs, and 1,500
# rows of jobs.personio.de held 10 tenants, with a ``resumeKey`` returned so the
# walk continues from where it stopped. The archive rate-limits (503 and 504 were
# both observed), so this runs one request at a time with backoff, behind --deep.

CDX_ENDPOINT = "https://web.archive.org/cdx/search/cdx"
CDX_PAGE_ROWS = 1500
CDX_STATE_PATH = Path(".cache/cdx/cdx_state.json")

# Host to walk, and how to read a tenant out of one archived URL.
# ``path`` reads the first path segment; ``host`` reads the <tenant>. part of the
# hostname; ``rippling`` skips an optional /en-US/ prefix before the slug.
CDX_TARGETS: Dict[str, Dict[str, str]] = {
    "greenhouse": {"host": "boards.greenhouse.io", "mode": "path"},
    "lever": {"host": "jobs.lever.co", "mode": "path"},
    "rippling": {"host": "ats.rippling.com", "mode": "rippling"},
    "recruitee": {"host": "recruitee.com", "mode": "host"},
    "personio": {"host": "jobs.personio.de", "mode": "host"},
    "ashby": {"host": "jobs.ashbyhq.com", "mode": "path"},
}

_CDX_RESERVED = {
    "api", "apply", "board", "boards", "careers", "companies", "embed", "j", "job",
    "jobs", "o", "posting", "postings", "search", "v0", "v1", "widget", "en-us",
    "www", "app", "static", "assets",
}
_CDX_RIppling_PREFIX = re.compile(r"^[a-z]{2}(-[A-Z]{2})?$")
# An archived URL can point at a query string or a template token rather than a
# board ("%22http:", "%20fields", "*"). A real tenant is a plain slug, so anything
# with an escape, a space, or a wildcard is noise.
_CLEAN_TENANT = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{1,80}$")


def _clean_tenant(candidate: str) -> str:
    """Return ``candidate`` when it looks like a board slug, else an empty string."""
    value = str(candidate or "").strip().strip("/")
    if not value or "%" in value or "*" in value or " " in value:
        return ""
    if value.lower() in _CDX_RESERVED:
        return ""
    return value if _CLEAN_TENANT.match(value) else ""



def _load_cdx_state(path: Optional[Path] = None) -> Dict[str, dict]:
    target = Path(path) if path is not None else CDX_STATE_PATH
    if not target.exists():
        return {}
    try:
        data = json.loads(target.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def _save_cdx_state(state: Dict[str, dict], path: Optional[Path] = None) -> None:
    target = Path(path) if path is not None else CDX_STATE_PATH
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        tmp = target.with_suffix(".tmp.json")
        tmp.write_text(json.dumps(state, indent=2), encoding="utf-8")
        import os as _os

        _os.replace(tmp, target)
    except OSError as exc:
        log.debug("Could not save CDX state to %s: %s", target, exc)


def _tenant_from_url(url: str, mode: str, host: str) -> str:
    """Read a tenant out of one archived job-board URL."""
    try:
        from urllib.parse import urlparse

        parsed = urlparse(url or "")
    except ValueError:
        return ""
    netloc = (parsed.netloc or "").lower()
    parts = [p for p in (parsed.path or "").split("/") if p]

    if mode == "host":
        if not netloc.endswith("." + host):
            return ""
        slug = netloc[: -len("." + host)]
        return _clean_tenant(slug)

    if mode == "path":
        if host not in netloc or not parts:
            return ""
        return _clean_tenant(parts[0])

    if mode == "rippling":
        if host not in netloc or not parts:
            return ""
        index = 1 if _CDX_RIppling_PREFIX.match(parts[0]) else 0
        if index >= len(parts):
            return ""
        return _clean_tenant(parts[index])

    return ""


def walk_cdx(
    platform: str,
    *,
    pages: int = 1,
    timeout: float = 90.0,
    retries: int = 3,
    state_path: Optional[Path] = None,
    fetch=None,
    emit=None,
) -> List[str]:
    """Walk the CDX index for one platform and return the tenants it names.

    ``pages`` bounds the work: each page is one archive request over
    ``CDX_PAGE_ROWS`` rows. The cursor is saved after every page, so a run that
    stops early resumes exactly where it left off instead of rescanning.
    """
    target = CDX_TARGETS.get(platform)
    if not target:
        return []
    say = emit or (lambda *_: None)
    host, mode = target["host"], target["mode"]
    getter = fetch or _http_get

    state = _load_cdx_state(state_path)
    entry = state.get(platform) or {}
    resume_key = str(entry.get("resume_key") or "")

    tenants: List[str] = []
    for page in range(max(1, int(pages))):
        params = (
            f"url={host}&matchType=domain&fl=original&collapse=urlkey"
            f"&limit={CDX_PAGE_ROWS}&showResumeKey=true&output=json"
        )
        if resume_key:
            params += f"&resumeKey={resume_key}"
        url = f"{CDX_ENDPOINT}?{params}"

        code, body = 0, b""
        for attempt in range(max(1, int(retries))):
            code, body = getter(url, timeout)
            if code == 200:
                break
            # The archive answers 503 and 504 under load; pacing out is the
            # courtesy, and the cursor means nothing is lost by stopping.
            wait = 4 * (attempt + 1)
            log.debug("CDX %s answered %s; retrying in %ss", host, code, wait)
            import time as _time

            _time.sleep(wait)
        if code != 200 or not body:
            say(f"  * CDX {platform}: stopped at page {page + 1} (HTTP {code or 'error'})")
            break

        try:
            rows = json.loads(body.decode("utf-8", "replace"))
        except (ValueError, UnicodeDecodeError):
            say(f"  * CDX {platform}: unreadable page {page + 1}")
            break
        if not isinstance(rows, list) or not rows:
            break

        # The last row is the resume key, not a URL.
        next_key = ""
        urls = []
        for row in rows:
            if isinstance(row, list) and row:
                value = str(row[0])
                if value.startswith("http"):
                    urls.append(value)
                else:
                    next_key = value
        for url_value in urls:
            tenant = _tenant_from_url(url_value, mode, host)
            if tenant and tenant not in tenants:
                tenants.append(tenant)

        resume_key = next_key
        entry = {
            "resume_key": resume_key,
            "pages": int(entry.get("pages") or 0) + 1,
            "tenants_seen": int(entry.get("tenants_seen") or 0) + len(tenants),
        }
        state[platform] = entry
        _save_cdx_state(state, state_path)
        if not resume_key:
            say(f"  * CDX {platform}: reached the end of the index")
            break

    say(f"  * CDX {platform}: {len(tenants)} tenant(s) from {host}")
    return tenants


# ---------------------------------------------------------------------------
# urlscan.io: a live supplement, keyless
# ---------------------------------------------------------------------------
# The archive is historical; urlscan records pages a real browser opened a day or
# two ago. Measured 2026-12-08 with no key: greenhouse 201 results, lever 14,
# ashby 69, recruitee 44 hosts, personio 10. Shallow per call, but it keeps
# scanning, so it adds tenants between archive walks.

URLSCAN_ENDPOINT = "https://urlscan.io/api/v1/search/"
URLSCAN_MODE = {
    "greenhouse": "path",
    "lever": "path",
    "rippling": "rippling",
    "recruitee": "host",
    "personio": "host",
    "ashby": "path",
}


def urlscan_tenants(
    platform: str,
    *,
    size: int = 100,
    timeout: float = 30.0,
    fetch=None,
) -> List[str]:
    """Return tenants urlscan recorded for one platform's host. No key needed."""
    target = CDX_TARGETS.get(platform)
    if not target:
        return []
    host = target["host"]
    mode = URLSCAN_MODE.get(platform, target["mode"])
    url = f"{URLSCAN_ENDPOINT}?q=domain%3A{host}&size={max(1, min(int(size), 100))}"
    getter = fetch or _http_get
    code, body = getter(url, timeout)
    if code != 200 or not body:
        log.debug("urlscan %s answered %s", host, code)
        return []
    try:
        payload = json.loads(body.decode("utf-8", "replace"))
    except (ValueError, UnicodeDecodeError):
        return []
    results = payload.get("results") if isinstance(payload, dict) else None
    tenants: List[str] = []
    for row in results or []:
        page = ((row or {}).get("page") or {}).get("url") if isinstance(row, dict) else ""
        tenant = _tenant_from_url(str(page or ""), mode, host)
        if tenant and tenant not in tenants:
            tenants.append(tenant)
    return tenants


def discover_boards(
    companies: Iterable[str],
    *,
    platforms: Sequence[str] = ACTIVE_PLATFORMS,
    workers: int = DEFAULT_WORKERS,
    timeout: float = TIMEOUT_SECONDS,
    max_companies: int = MAX_COMPANIES,
    dead: Optional[Dict[str, set]] = None,
    on_miss=None,
) -> Dict[str, List[str]]:
    """Resolve employer names to confirmed boards, grouped by platform.

    ``dead`` maps a platform to tenants already recorded dead, so a candidate the
    registry already rejected is not probed again. ``on_miss(platform, slug)`` is
    called for a slug that answered nothing, letting a caller record the miss.
    """
    names = [str(name).strip() for name in companies if str(name).strip()]
    names = names[: max(1, int(max_companies))]
    if not names:
        return {}

    known_dead = dead or {}

    def _one(name: str) -> List[Dict]:
        confirmed: List[Dict] = []
        blocked = known_dead
        for platform in platforms:
            skip = blocked.get(platform) or set()
            candidates = []
            for slug in slug_candidates(name)[:6]:
                # A registry entry for the base spelling also retires its numeric
                # variants ("acme-1", "acme1"), or the next run pays for them again.
                base = slug
                for suffix in ("_1", "-1", "1"):
                    if base.endswith(suffix) and len(base) > len(suffix):
                        base = base[: -len(suffix)]
                        break
                if slug in skip or base in skip:
                    continue
                candidates.append(slug)
            found_here = False
            for slug in candidates:
                count = probe_board(platform, slug, timeout)
                if count:
                    log.debug(
                        "Discovered %s board %s for %r (%d postings)",
                        platform,
                        slug,
                        name,
                        count,
                    )
                    confirmed.append(
                        {"platform": platform, "slug": slug, "count": count, "company": name}
                    )
                    found_here = True
                    break
            # The likeliest spelling is the one worth remembering as absent, so
            # the next run probes nothing rather than six variants again.
            if not found_here and candidates and on_miss is not None:
                on_miss(platform, candidates[0])
        return confirmed

    grouped: Dict[str, List[str]] = {}
    with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
        for found in pool.map(_one, names):
            for board in found:
                grouped.setdefault(board["platform"], []).append(board["slug"])
    return grouped



def write_boards(grouped: Dict[str, List[str]], data_dir: Optional[Path] = None) -> Dict[str, int]:
    """Persist confirmed slugs into the harvested seed files and report the additions."""
    if not grouped:
        return {}
    from engine.harvest import append_harvested

    return append_harvested(grouped, data_dir=data_dir)


DISCOVERED_DATA_DIR = Path(__file__).resolve().parent.parent / "data" / "sources"


def write_discovered(
    grouped: Dict[str, List[str]], data_dir: Optional[Path] = None
) -> Dict[str, int]:
    """Write confirmed tenants to ``<platform>_discovered.txt``.

    These are kept apart from ``*_harvested.txt`` because a sweep reads them even
    when ``sources.seed_lists.enabled`` is false: they are the user's own sweep
    output, not a bundled default, and hiding them from a seedless profile would
    strand exactly the users the discovery work exists for.
    """
    if not grouped:
        return {}
    root = Path(data_dir) if data_dir is not None else DISCOVERED_DATA_DIR
    root.mkdir(parents=True, exist_ok=True)
    added: Dict[str, int] = {}

    for platform, slugs in grouped.items():
        clean = [str(slug).strip() for slug in slugs if str(slug).strip()]
        if not clean:
            continue
        path = root / f"{platform}_discovered.txt"
        raw_lines: List[str] = []
        existing: List[str] = []
        if path.exists():
            try:
                raw_lines = path.read_text(encoding="utf-8").splitlines()
            except OSError:
                raw_lines = []
            existing = [
                line.split("#", 1)[0].strip()
                for line in raw_lines
                if line.strip() and not line.lstrip().startswith("#")
            ]
        seen = {value.casefold() for value in existing}
        fresh: List[str] = []
        for slug in clean:
            if slug.casefold() in seen:
                continue
            seen.add(slug.casefold())
            fresh.append(slug)
        if not fresh:
            continue
        # Keep any comments the file already carried, so a rewrite never drops
        # the header that explains what the file is.
        lines = raw_lines
        if not path.exists():
            lines = [
                f"# Discovered {platform} tenants (read even when seed lists are off).",
                "# Lines starting with '#' are ignored.",
            ]
        try:
            tmp = path.with_suffix(".tmp.txt")
            tmp.write_text("\n".join(lines + fresh) + "\n", encoding="utf-8")
            import os as _os

            _os.replace(tmp, path)
        except OSError as exc:
            log.warning("Could not write %s: %s", path, exc)
            continue
        added[platform] = len(fresh)
    return added



def run_discovery(
    *,
    results_dir: str = "results",
    platforms: Sequence[str] = ACTIVE_PLATFORMS,
    hn_limit: int = 150,
    results_limit: int = 150,
    customers_limit: int = 200,
    workers: int = DEFAULT_WORKERS,
    data_dir: Optional[Path] = None,
    max_companies: Optional[int] = None,
    deep: bool = False,
    cdx_pages: int = 3,
    urlscan_size: int = 100,
    state_path: Optional[Path] = None,
    probe=None,
    emit=None,
) -> Dict[str, object]:
    """Collect employer names and tenants, confirm them, and write the new slugs.

    ``deep`` adds the paced Wayback CDX walk, which is the only source that names
    tenants directly. It is off by default because one page per host is an archive
    request measured in tens of seconds, while the name path is a handful of
    parallel probes.
    """
    say = emit or (lambda *_: None)
    hn_names = fetch_hn_companies(limit=hn_limit)
    customer_names = companies_from_ashby_customers(limit=customers_limit)
    seen_names = companies_from_results(results_dir, limit=results_limit)
    say(
        f"  * Employer names: {len(hn_names)} from Hacker News, "
        f"{len(customer_names)} from the Ashby customer page, "
        f"{len(seen_names)} from the last sweep"
    )

    merged = list(dict.fromkeys(hn_names + customer_names + seen_names))
    from engine import board_health

    dead_by_platform = {
        platform: board_health.load_dead(platform, data_dir) for platform in platforms
    }
    grouped: Dict[str, List[str]] = {}
    missed: List[tuple] = []
    if merged:
        say(f"  * Probing {len(merged)} employers against {', '.join(platforms)}")
        grouped = discover_boards(
            merged,
            platforms=platforms,
            workers=workers,
            max_companies=max_companies or MAX_COMPANIES,
            dead=dead_by_platform,
            on_miss=lambda platform, slug: missed.append((platform, slug)),
        )

    # Tenants named by an index, rather than inferred from a company name. These
    # have not been probed yet, so they go through confirmation below.
    indexed: Dict[str, List[str]] = {}
    indexed_count = 0
    for platform in platforms:
        if deep:
            try:
                tenants = walk_cdx(
                    platform, pages=cdx_pages, state_path=state_path, emit=say
                )
            except Exception as exc:  # noqa: BLE001 - one host never ends discovery
                log.debug("CDX walk failed for %s: %s", platform, exc)
                tenants = []
            for tenant in tenants:
                indexed.setdefault(platform, []).append(tenant)
                indexed_count += 1
        try:
            scanned = urlscan_tenants(platform, size=urlscan_size)
        except Exception as exc:  # noqa: BLE001 - a supplement never ends discovery
            log.debug("urlscan failed for %s: %s", platform, exc)
            scanned = []
        if scanned:
            say(f"  * urlscan {platform}: {len(scanned)} tenant(s)")
            for tenant in scanned:
                indexed.setdefault(platform, []).append(tenant)
                indexed_count += 1

    if not merged and not indexed:
        say("  * No employer names or tenants found; nothing to probe")
        return {"companies": 0, "boards": {}, "added": {}, "indexed": 0}

    if indexed_count:
        say(f"  * {indexed_count} tenant(s) came from an index rather than a company name")

    # Record the name-path misses so the next run skips those spellings entirely.
    for platform, slug in missed:
        board_health.record_failure(platform, slug, "404 not found", data_dir)

    # An index only proposes a tenant; a probe decides. Skip one already recorded
    # dead inside its TTL, and record the ones that answer not-found.
    confirmed: Dict[str, List[str]] = {platform: list(slugs) for platform, slugs in grouped.items()}
    skipped_dead = 0
    checker = probe or probe_board
    for platform, tenants in indexed.items():
        dead = board_health.load_dead(platform, data_dir)
        already = {value.casefold() for value in confirmed.get(platform, [])}
        for tenant in dict.fromkeys(tenants):
            if tenant in dead or tenant.casefold() in already:
                continue
            count = checker(platform, tenant)
            if count:
                confirmed.setdefault(platform, []).append(tenant)
            else:
                skipped_dead += 1
                board_health.record_failure(platform, tenant, "404 not found", data_dir)

    added = write_boards(confirmed, data_dir=data_dir)
    if added:
        say("  * New boards: " + ", ".join(f"{p} +{n}" for p, n in sorted(added.items())))
    else:
        say("  * No new boards; every confirmed slug was already in a seed file")
    if skipped_dead:
        say(f"  * {skipped_dead} candidate(s) answered not-found and were recorded")
    return {
        "companies": len(merged),
        "boards": confirmed,
        "added": added,
        "indexed": indexed_count,
    }

