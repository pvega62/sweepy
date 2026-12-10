"""Run a `site:` search against a job board and return the postings it names.

A search engine with a `site:` operator answers the question a seed file cannot:
"which postings match my title, on any employer's board?" One query against
``boards.greenhouse.io`` returns live postings across every Greenhouse tenant, and
each result URL names its tenant.

Scraping an engine does not work: Bing silently ignores ``site:``, DuckDuckGo
answers 202, and public SearXNG instances answer 429. So this needs a provider
with an API, and the user supplies the key through the wizard. That is why the
cadence is their decision rather than a fixed schedule:

* ``every_sweep`` queries all seven hosts each run, about 84 queries at twelve
  titles;
* ``weekly`` spreads them over seven days, one host and about 12 queries a run;
* ``custom`` uses whatever interval the user chose.

A 24-hour cache per ``(title, host)`` means a second sweep on the same day costs
nothing. ``queries_per_sweep`` is a cap, not a target: ``0`` means one full pass
for the chosen cadence, and a cap that truncates says how many pairs it skipped.
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

from engine import secrets

log = logging.getLogger("sweepy.engine.site_search")

# Board host to search, and how to read a tenant out of a result URL.
HOSTS: Dict[str, str] = {
    "greenhouse": "boards.greenhouse.io",
    "lever": "jobs.lever.co",
    "ashby": "jobs.ashbyhq.com",
    "recruitee": "*.recruitee.com",
    "personio": "*.jobs.personio.de",
    "workday": "*.myworkdayjobs.com",
    "rippling": "ats.rippling.com",
}

CADENCES = ("every_sweep", "weekly", "custom")
DEFAULT_CADENCE = "weekly"
DEFAULT_PROVIDER = "brave"
PROVIDERS = ("brave", "tavily", "searxng")
DEFAULT_TIMEOUT = 30.0
CACHE_HOURS = 24
_METER_DIR = Path(".cache/site_search")

BRAVE_ENDPOINT = "https://api.search.brave.com/res/v1/web/search"
TAVILY_ENDPOINT = "https://api.tavily.com/search"


def build_query(title: str, host: str, location: str = "") -> str:
    """The query for one title on one board host."""
    parts = [f"site:{host}", f'"{str(title).strip()}"']
    if str(location or "").strip():
        parts.append(f'"{str(location).strip()}"')
    return " ".join(part for part in parts if part)


def plan_hosts(
    hosts: Sequence[str],
    cadence: str = DEFAULT_CADENCE,
    rotate_days: int = 7,
    sweep_index: int = 0,
) -> List[str]:
    """Which hosts this sweep queries.

    ``every_sweep`` returns all of them. ``weekly`` and ``custom`` split the list
    into ``rotate_days`` groups and return the group for ``sweep_index``, so every
    host is still checked inside the interval the user chose.
    """
    names = [str(host) for host in hosts if str(host).strip()]
    if not names:
        return []
    mode = (cadence or DEFAULT_CADENCE).strip().lower()
    if mode == "every_sweep":
        return list(names)

    groups = max(2, min(int(rotate_days or 7), len(names)))
    index = int(sweep_index) % groups
    size = (len(names) + groups - 1) // groups
    chunk = names[index * size : (index + 1) * size]
    return chunk or names[-size:]


def next_sweep_index(scope: str = "", path: Optional[Path] = None) -> int:
    """The rotation step this sweep takes, advanced once per sweep.

    The cadence rotates hosts across sweeps, so the position has to survive the
    process. It lives beside the meter, keyed by profile, and a missing or
    unreadable file starts the rotation over rather than failing a sweep.
    """
    target = Path(path) if path is not None else _METER_DIR / "rotation.json"
    key = str(scope or "default").strip() or "default"
    data: Dict[str, int] = {}
    if target.exists():
        try:
            loaded = json.loads(target.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                data = {
                    str(name): int(value)
                    for name, value in loaded.items()
                    if isinstance(value, (int, float))
                }
        except (OSError, ValueError):
            data = {}
    index = int(data.get(key, 0))
    data[key] = index + 1
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(data, indent=2), encoding="utf-8")
    except OSError as exc:
        log.debug("Could not save the rotation position: %s", exc)
    return index


class QueryMeter:
    """Count real provider calls, and report what the cadence costs per month."""
    def __init__(self, path: Optional[Path] = None) -> None:
        self.path = Path(path) if path is not None else _METER_DIR / "meter.json"
        self.spent = 0
        self.cached = 0

    def record_call(self) -> None:
        self.spent += 1

    def record_cache_hit(self) -> None:
        self.cached += 1

    def _load(self) -> dict:
        if not self.path.exists():
            return {}
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}
        return data if isinstance(data, dict) else {}

    def save(self) -> None:
        today = datetime.now().strftime("%Y-%m-%d")
        data = self._load()
        data[today] = int(data.get(today, 0)) + self.spent
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self.path.write_text(json.dumps(data, indent=2), encoding="utf-8")
        except OSError as exc:
            log.debug("Could not save the query meter: %s", exc)

    def spent_today(self) -> int:
        return int(self._load().get(datetime.now().strftime("%Y-%m-%d"), 0))

    def monthly_estimate(self, sweeps_per_month: int = 30) -> int:
        return int(self.spent * max(1, sweeps_per_month))

    def summary(self, sweeps_per_month: int = 30) -> str:
        parts = [f"{self.spent} query(ies) used"]
        if self.cached:
            parts.append(f"{self.cached} from cache")
        parts.append(f"~{self.monthly_estimate(sweeps_per_month)}/month at this cadence")
        return ", ".join(parts)


def _cache_key(provider: str, title: str, host: str, location: str) -> str:
    payload = "|".join([provider, title.strip().lower(), host.lower(), location.strip().lower()])
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _cache_path(key: str, cache_dir: Optional[Path] = None) -> Path:
    root = Path(cache_dir) if cache_dir is not None else _METER_DIR / "results"
    return root / f"{key}.json"


def _cache_read(key: str, hours: int, cache_dir: Optional[Path] = None) -> Optional[list]:
    path = _cache_path(key, cache_dir)
    if not path.exists():
        return None
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if time.time() - float(payload.get("ts") or 0) >= max(0, hours) * 3600:
        return None
    rows = payload.get("rows")
    return rows if isinstance(rows, list) else None


def _cache_write(key: str, rows: list, cache_dir: Optional[Path] = None) -> None:
    path = _cache_path(key, cache_dir)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"ts": time.time(), "rows": rows}), encoding="utf-8")
    except OSError as exc:
        log.debug("Could not cache search results: %s", exc)


def _http_get(url: str, headers: Dict[str, str], timeout: float, body: Optional[dict] = None):
    data = None
    method = "GET"
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        method = "POST"
    request = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.status, response.read()
    except urllib.error.HTTPError as exc:
        return exc.code, b""
    except (urllib.error.URLError, TimeoutError, OSError):
        return 0, b""


def _brave_search(query: str, key: str, limit: int, timeout: float) -> List[dict]:
    url = f"{BRAVE_ENDPOINT}?q={urllib.parse.quote(query)}&count={min(limit, 20)}"
    code, body = _http_get(
        url, {"X-Subscription-Token": key, "Accept": "application/json"}, timeout
    )
    if code != 200 or not body:
        log.debug("Brave answered %s for %r", code, query)
        return []
    try:
        payload = json.loads(body.decode("utf-8", "replace"))
    except ValueError:
        return []
    results = ((payload.get("web") or {}).get("results") or []) if isinstance(payload, dict) else []
    return [
        {
            "url": str(row.get("url") or ""),
            "title": str(row.get("title") or ""),
            "snippet": str(row.get("description") or ""),
        }
        for row in results
        if isinstance(row, dict) and row.get("url")
    ]


def _tavily_search(query: str, key: str, limit: int, timeout: float) -> List[dict]:
    code, body = _http_get(
        TAVILY_ENDPOINT,
        {"Content-Type": "application/json"},
        timeout,
        body={"api_key": key, "query": query, "max_results": min(limit, 20)},
    )
    if code != 200 or not body:
        log.debug("Tavily answered %s for %r", code, query)
        return []
    try:
        payload = json.loads(body.decode("utf-8", "replace"))
    except ValueError:
        return []
    rows = payload.get("results") if isinstance(payload, dict) else []
    return [
        {
            "url": str(row.get("url") or ""),
            "title": str(row.get("title") or ""),
            "snippet": str(row.get("content") or ""),
        }
        for row in rows or []
        if isinstance(row, dict) and row.get("url")
    ]


def _searxng_search(query: str, base_url: str, limit: int, timeout: float) -> List[dict]:
    url = base_url.rstrip("/") + "/search"
    code, body = _http_get(
        f"{url}?q={urllib.parse.quote(query)}&format=json",
        {"Accept": "application/json"},
        timeout,
    )
    if code != 200 or not body:
        return []
    try:
        payload = json.loads(body.decode("utf-8", "replace"))
    except ValueError:
        return []
    rows = payload.get("results") if isinstance(payload, dict) else []
    return [
        {
            "url": str(row.get("url") or ""),
            "title": str(row.get("title") or ""),
            "snippet": str(row.get("content") or ""),
        }
        for row in rows or []
        if isinstance(row, dict) and row.get("url")
    ]


def resolve_credentials(settings: Optional[dict] = None) -> Tuple[str, str]:
    """The provider to call and the credential to call it with.

    A Brave or Tavily key comes from the operating system's secret store, with an
    environment variable winning so a container needs no keychain. A SearXNG
    instance needs no key at all: the credential *is* the base URL, and the
    wizard writes it into the profile because there is nothing to encrypt.
    Resolving it here keeps one answer for the sweep, the MCP tool, and the
    catalog, so a chosen provider can never be silently swapped for Brave.
    """
    config = dict(settings or {})
    provider = str(config.get("provider") or DEFAULT_PROVIDER).strip().lower()
    if provider == "searxng":
        base_url = str(config.get("base_url") or "").strip()
        return provider, base_url or os.environ.get("SWEEPY_SEARXNG_URL", "").strip()
    return provider, secrets.load_secret() or ""


def provider_ready(settings: Optional[dict] = None) -> bool:
    """True when the profile's provider has what it needs to answer.

    With no settings, any credential counts, which is what a catalog read of an
    unconfigured install needs.
    """
    _provider, credential = resolve_credentials(settings)
    return bool(credential)


def _dispatch(provider: str, query: str, key: str, limit: int, timeout: float) -> List[dict]:
    mode = (provider or "brave").strip().lower()
    if mode == "tavily":
        return _tavily_search(query, key, limit, timeout)
    if mode == "searxng":
        return _searxng_search(query, key, limit, timeout)
    return _brave_search(query, key, limit, timeout)


def search(
    title: str,
    host: str,
    location: str = "",
    *,
    provider: str = "brave",
    limit: int = 20,
    timeout: float = DEFAULT_TIMEOUT,
    cache_hours: int = CACHE_HOURS,
    meter: Optional[QueryMeter] = None,
    cache_dir: Optional[Path] = None,
    key: Optional[str] = None,
) -> List[dict]:
    """Postings a `site:` query returns for one title and host.

    A missing key, a refusal, or a malformed response returns ``[]``: the search
    layer is an accelerator, and a sweep must finish without it.
    """
    resolved = key or secrets.load_secret() or os.environ.get("SWEEPY_SEARXNG_URL", "").strip()
    if not resolved:
        log.debug("site_search has no key; the layer stays off")
        return []

    query = build_query(title, host, location)
    cache_key = _cache_key(provider, title, host, location)
    cached = _cache_read(cache_key, cache_hours, cache_dir)
    if cached is not None:
        if meter is not None:
            meter.record_cache_hit()
        return cached

    rows = _dispatch(provider, query, resolved, limit, timeout)
    if meter is not None:
        meter.record_call()
    if rows:
        _cache_write(cache_key, rows, cache_dir)
    return rows


def run_search(
    titles: Sequence[str],
    *,
    cadence: str = DEFAULT_CADENCE,
    rotate_days: int = 7,
    sweep_index: int = 0,
    queries_per_sweep: int = 0,
    location: str = "",
    provider: Optional[str] = None,
    hosts: Optional[Sequence[str]] = None,
    limit: int = 20,
    timeout: float = DEFAULT_TIMEOUT,
    cache_hours: int = CACHE_HOURS,
    meter: Optional[QueryMeter] = None,
    cache_dir: Optional[Path] = None,
    key: Optional[str] = None,
    settings: Optional[dict] = None,
) -> Tuple[List[dict], str]:
    """Run one sweep's worth of `site:` queries and return the postings and a note.

    Pass the profile's ``site_search`` block as ``settings`` so the provider the
    user chose is the one called, and so a SearXNG base URL stored in the profile
    is used as the credential. The return note always says how many pairs ran, so
    a cap the user set can never look like a complete pass.
    """
    profile_provider, profile_key = resolve_credentials(settings)
    chosen_provider = str(provider or profile_provider or DEFAULT_PROVIDER)
    chosen_key = key or profile_key

    wanted = [str(title).strip() for title in titles if str(title).strip()]
    planned = plan_hosts(hosts or list(HOSTS.values()), cadence, rotate_days, sweep_index)
    if not wanted or not planned:
        return [], "site_search: nothing to query"
    if not chosen_key:
        return [], f"site_search: no credential for {chosen_provider}, so nothing was queried"

    requested = len(wanted) * len(planned)
    pairs = [(title, host) for host in planned for title in wanted]
    cap = int(queries_per_sweep or 0)
    skipped = 0
    if cap > 0 and requested > cap:
        skipped = requested - cap
        pairs = pairs[:cap]

    seen = set()
    postings: List[dict] = []
    for title, host in pairs:
        for row in search(
            title,
            host,
            location,
            provider=chosen_provider,
            limit=limit,
            timeout=timeout,
            cache_hours=cache_hours,
            meter=meter,
            cache_dir=cache_dir,
            key=chosen_key,
        ):
            url = str(row.get("url") or "")
            if not url or url in seen:
                continue
            seen.add(url)
            postings.append({**row, "host": host, "query_title": title})

    note = f"site_search: {len(pairs)} query pair(s), {len(postings)} posting(s)"
    if skipped:
        note += f"; capped, {skipped} pair(s) skipped"
    return postings, note
