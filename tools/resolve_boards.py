"""Resolve company names to confirmed ATS boards.

Probes public ATS endpoints in parallel, strips legal suffixes and industry
descriptors to generate slug candidates, and caches negative results for 24
hours under ``.cache/resolve/`` so dead slugs are not probed repeatedly.

A candidate counts as confirmed only when the endpoint parses cleanly and
returns at least one live posting. A 200 response with zero postings is marked
``empty`` and never written to a seed file. Personio boards also verify that
the first posting's ``job/{id}`` page returns 200, filtering out dormant feeds.

Usage:
    python tools/resolve_boards.py "Stripe" "Flexport" --platforms greenhouse,ashby
    python tools/resolve_boards.py --file companies.txt --write
    python tools/resolve_boards.py --hn --limit 50 --write
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import re
import sys
import threading
import time
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

_REPO_ROOT = Path(__file__).resolve().parent.parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "Sweepy/3.1 (+https://github.com/pvega62/sweepy)"
)
DEFAULT_CACHE_DIR = Path(
    os.environ.get("SWEEPY_RESOLVE_CACHE_DIR") or (_REPO_ROOT / ".cache" / "resolve")
)
CACHE_TTL_SECONDS = 24 * 60 * 60
DEFAULT_TIMEOUT = 10.0
DEFAULT_WORKERS = 8

PROBES: Dict[str, str] = {
    "greenhouse": "https://boards-api.greenhouse.io/v1/boards/{s}/jobs",
    "ashby": "https://api.ashbyhq.com/posting-api/job-board/{s}",
    "lever": "https://api.lever.co/v0/postings/{s}?mode=json",
    "workable": "https://apply.workable.com/api/v1/widget/accounts/{s}",
    "smartrecruiters": "https://api.smartrecruiters.com/v1/companies/{s}/postings?limit=1",
    "rippling": "https://api.rippling.com/platform/api/ats/v1/board/{s}/jobs",
    "recruitee": "https://{s}.recruitee.com/api/offers/",
    "personio": "https://{s}.jobs.personio.de/xml?language=en",
}

ACTIVE_SWEEPY_PLATFORMS: Tuple[str, ...] = (
    "greenhouse",
    "ashby",
    "lever",
    "workable",
    "smartrecruiters",
)

_SUFFIXES = re.compile(
    r"\b(inc|llc|ltd|corp|corporation|co|gmbh|the|company|group|ag|lp|llp|plc|sa)\b",
    re.IGNORECASE,
)
# Descriptor stripping lifts resolution on multi-word names (e.g.
# "Clearwater Analytics" -> "clearwater", "Cantina Labs" -> "cantina").
_DESCRIPTORS = re.compile(
    r"\b(consulting|services|technologies|technology|solutions|systems|"
    r"labs|group|analytics|software|digital|media|studios|partners|"
    r"international|holdings|logistics|freight|supply)\b",
    re.IGNORECASE,
)


def slug_candidates(name: str) -> List[str]:
    """Generate plausible board slugs from a company name, cheapest first."""
    out: List[str] = []
    raw = (name or "").strip()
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


class NegativeCache:
    """Thread-safe 24-hour disk cache for dead/empty ``(platform, slug)`` probes."""

    def __init__(self, cache_dir: Optional[Path] = None, ttl: int = CACHE_TTL_SECONDS):
        self.cache_dir = Path(cache_dir) if cache_dir is not None else DEFAULT_CACHE_DIR
        self.ttl = ttl
        self._lock = threading.Lock()
        self._data: Dict[str, float] = {}
        self._path = self.cache_dir / "negative.json"
        self._load()

    def _load(self) -> None:
        if not self._path.exists():
            return
        try:
            raw = json.loads(self._path.read_text(encoding="utf-8"))
            now = time.time()
            self._data = {
                k: float(v) for k, v in raw.items() if now - float(v) < self.ttl
            }
        except Exception:  # noqa: BLE001
            self._data = {}

    def is_negative(self, platform: str, slug: str) -> bool:
        key = f"{platform}:{slug}"
        with self._lock:
            ts = self._data.get(key)
            if ts is None:
                return False
            if time.time() - ts >= self.ttl:
                self._data.pop(key, None)
                return False
            return True

    def mark_negative(self, platform: str, slug: str) -> None:
        key = f"{platform}:{slug}"
        with self._lock:
            self._data[key] = time.time()

    def save(self) -> None:
        with self._lock:
            self.cache_dir.mkdir(parents=True, exist_ok=True)
            tmp = self._path.with_suffix(".tmp.json")
            tmp.write_text(json.dumps(self._data, indent=2), encoding="utf-8")
            os.replace(tmp, self._path)


def _http_get(url: str, timeout: float = DEFAULT_TIMEOUT) -> Tuple[int, bytes]:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return int(resp.status), resp.read()
    except urllib.error.HTTPError as exc:
        return int(exc.code), b""
    except Exception:  # noqa: BLE001
        return 0, b""


def _parse_count(platform: str, body: bytes, slug: str, timeout: float) -> Tuple[str, int]:
    """Return ``(status, count)`` where status is ``confirmed``, ``empty``, or ``miss``."""
    if not body:
        return "miss", 0

    if platform == "personio":
        try:
            root = ET.fromstring(body)
        except ET.ParseError:
            return "miss", 0
        positions = root.findall(".//position")
        if not positions:
            return "empty", 0
        first_id = (positions[0].findtext("id") or "").strip()
        if not first_id:
            return "miss", 0
        job_url = f"https://{slug}.jobs.personio.de/job/{first_id}?language=en"
        code, _ = _http_get(job_url, timeout=timeout)
        if code != 200:
            return "miss", 0
        return "confirmed", len(positions)

    try:
        data = json.loads(body.decode("utf-8"))
    except Exception:  # noqa: BLE001
        return "miss", 0

    if platform in ("greenhouse", "ashby", "workable"):
        jobs = data.get("jobs") if isinstance(data, dict) else None
        if not isinstance(jobs, list):
            return "miss", 0
        return ("confirmed", len(jobs)) if jobs else ("empty", 0)

    if platform == "lever":
        if not isinstance(data, list):
            return "miss", 0
        return ("confirmed", len(data)) if data else ("empty", 0)

    if platform == "smartrecruiters":
        if not isinstance(data, dict):
            return "miss", 0
        total = int(data.get("totalFound") or 0)
        return ("confirmed", total) if total > 0 else ("empty", 0)

    if platform == "rippling":
        jobs = data if isinstance(data, list) else (data.get("jobs") if isinstance(data, dict) else None)
        if not isinstance(jobs, list):
            return "miss", 0
        return ("confirmed", len(jobs)) if jobs else ("empty", 0)

    if platform == "recruitee":
        offers = data.get("offers") if isinstance(data, dict) else None
        if not isinstance(offers, list):
            return "miss", 0
        return ("confirmed", len(offers)) if offers else ("empty", 0)

    return "miss", 0


def probe_board(
    platform: str,
    slug: str,
    *,
    timeout: float = DEFAULT_TIMEOUT,
    cache: Optional[NegativeCache] = None,
) -> Dict[str, object]:
    """Probe one ``(platform, slug)`` pair and return a structured result dict."""
    if cache is not None and cache.is_negative(platform, slug):
        return {"platform": platform, "slug": slug, "status": "cached_miss", "count": 0}

    template = PROBES.get(platform)
    if not template:
        raise ValueError(f"Unknown platform: {platform}")

    url = template.format(s=slug)
    code, body = _http_get(url, timeout=timeout)
    if code != 200:
        if cache is not None and code in (404, 410):
            cache.mark_negative(platform, slug)
        return {"platform": platform, "slug": slug, "status": "miss", "count": 0, "http": code}

    status, count = _parse_count(platform, body, slug, timeout)
    if status != "confirmed" and cache is not None:
        cache.mark_negative(platform, slug)
    return {"platform": platform, "slug": slug, "status": status, "count": count, "http": code}


def resolve_company(
    company: str,
    platforms: Sequence[str] = ACTIVE_SWEEPY_PLATFORMS,
    *,
    timeout: float = DEFAULT_TIMEOUT,
    cache: Optional[NegativeCache] = None,
) -> List[dict]:
    """Return confirmed boards for one company name across ``platforms``."""
    candidates = slug_candidates(company)
    if not candidates:
        return []
    found: List[dict] = []
    for platform in platforms:
        for slug in candidates:
            res = probe_board(platform, slug, timeout=timeout, cache=cache)
            if res["status"] == "confirmed":
                found.append({"company": company, **res})
                break
    return found


def resolve_companies(
    companies: Iterable[str],
    platforms: Sequence[str] = ACTIVE_SWEEPY_PLATFORMS,
    *,
    workers: int = DEFAULT_WORKERS,
    timeout: float = DEFAULT_TIMEOUT,
    cache: Optional[NegativeCache] = None,
) -> List[dict]:
    """Resolve a sequence of company names in parallel."""
    names = [str(c).strip() for c in companies if str(c).strip()]
    if not names:
        return []
    own_cache = cache is None
    if own_cache:
        cache = NegativeCache()

    results: List[dict] = []
    with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
        futures = {
            pool.submit(resolve_company, name, platforms, timeout=timeout, cache=cache): name
            for name in names
        }
        for future in as_completed(futures):
            try:
                results.extend(future.result())
            except Exception:  # noqa: BLE001
                continue

    if own_cache and cache is not None:
        cache.save()
    return sorted(results, key=lambda r: (str(r["platform"]), str(r["slug"])))


def fetch_hn_hiring_companies(limit: int = 100, timeout: float = 15.0) -> List[str]:
    """Pull company names from the latest Hacker News 'Who is hiring' thread."""
    search_url = (
        "https://hn.algolia.com/api/v1/search_by_date"
        "?query=%22Who%20is%20hiring%22&tags=story,author_whoishiring&hitsPerPage=1"
    )
    code, body = _http_get(search_url, timeout=timeout)
    if code != 200 or not body:
        return []
    hits = (json.loads(body.decode("utf-8")) or {}).get("hits") or []
    if not hits:
        return []
    story_id = hits[0].get("objectID")
    if not story_id:
        return []

    item_url = f"https://hn.algolia.com/api/v1/items/{story_id}"
    code, body = _http_get(item_url, timeout=timeout)
    if code != 200 or not body:
        return []
    children = (json.loads(body.decode("utf-8")) or {}).get("children") or []
    companies: List[str] = []
    for child in children:
        text = str(child.get("text") or "")
        if not text:
            continue
        # Top-level HN Who is Hiring comments begin with "Company Name | Role | ..."
        first_line = re.sub(r"<[^>]+>", "", text.split("<p>", 1)[0]).strip()
        head = first_line.split("|", 1)[0].strip()
        if head and 2 <= len(head) <= 60 and "http" not in head.lower():
            companies.append(head)
        if len(companies) >= limit:
            break
    return list(dict.fromkeys(companies))


def load_company_file(path: str) -> List[str]:
    """Read company names from a plain text file or a CSV with a company/name column."""
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"Company list not found: {path}")
    if p.suffix.lower() == ".csv":
        names: List[str] = []
        with p.open("r", encoding="utf-8", newline="") as handle:
            reader = csv.DictReader(handle)
            for row in reader:
                val = (
                    row.get("company")
                    or row.get("name")
                    or row.get("Company")
                    or row.get("Name")
                    or ""
                ).strip()
                if val:
                    names.append(val)
        return list(dict.fromkeys(names))

    names = []
    for line in p.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            names.append(line)
    return list(dict.fromkeys(names))


def write_harvested(results: Sequence[dict]) -> Dict[str, int]:
    """Append confirmed boards into ``data/sources/<platform>_harvested.txt``."""
    from engine.harvest import append_harvested

    grouped: Dict[str, List[str]] = {}
    for item in results:
        if item.get("status") != "confirmed":
            continue
        grouped.setdefault(str(item["platform"]), []).append(str(item["slug"]))
    return append_harvested(grouped)


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Resolve company names to confirmed ATS boards.")
    parser.add_argument("companies", nargs="*", help="Company names to resolve")
    parser.add_argument("--file", help="Text or CSV file of company names")
    parser.add_argument(
        "--hn",
        action="store_true",
        help="Pull company names from the latest HN 'Who is hiring' thread",
    )
    parser.add_argument("--limit", type=int, default=80, help="Max companies to pull from --hn")
    parser.add_argument(
        "--platforms",
        default=",".join(ACTIVE_SWEEPY_PLATFORMS),
        help="Comma-separated platforms, or 'all' for all 8",
    )
    parser.add_argument("--workers", type=int, default=DEFAULT_WORKERS, help="Parallel workers")
    parser.add_argument("--write", action="store_true", help="Write confirmed slugs to *_harvested.txt")
    parser.add_argument("--json", action="store_true", help="Print JSON instead of a table")
    args = parser.parse_args(argv)

    companies = list(args.companies)
    if args.file:
        companies.extend(load_company_file(args.file))
    if args.hn:
        companies.extend(fetch_hn_hiring_companies(limit=args.limit))
    companies = list(dict.fromkeys(c.strip() for c in companies if c.strip()))
    if not companies:
        parser.error("Provide company names, --file, or --hn")

    if args.platforms.strip().lower() == "all":
        platforms = list(PROBES.keys())
    else:
        platforms = [p.strip().lower() for p in args.platforms.split(",") if p.strip()]

    results = resolve_companies(companies, platforms, workers=args.workers)
    if args.write and results:
        added = write_harvested(results)
    else:
        added = {}

    if args.json:
        print(json.dumps({"results": results, "added": added}, indent=2))
    else:
        for item in results:
            print(f"{item['platform']:16} {item['slug']:28} {item['count']:>5}  ({item['company']})")
        print(f"\nConfirmed {len(results)} boards across {len(companies)} companies.")
        if added:
            print("Harvested:", ", ".join(f"{k}=+{v}" for k, v in sorted(added.items())))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
