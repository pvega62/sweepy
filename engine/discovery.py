from __future__ import annotations

import asyncio
import logging
import os
import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from typing import Callable, Dict, List, Optional, Tuple

import pandas as pd

from engine import board_health
from engine import countries as _registry
from engine.adapters import ADAPTERS
from engine.cache import ResultCache, cache_key
from engine.circuit_breaker import CircuitBreaker
from engine.engine_defaults import DEFAULT_JOBSPY_SITES
from engine.normalize import normalize_all
from engine.resolve import is_aggregator_repost, is_search_url, resolve_posting_url
from engine.salary import annual_max_amount, extract_pay
from engine.sources import (
    LOCALE_SITES,
    computrabajo_base_url,
    fetch_ashby_org,
    fetch_builtin,
    fetch_computrabajo,
    fetch_greenhouse_board,
    fetch_lever_company,
    fetch_locale_site,
    fetch_personio_tenant,
    fetch_recruitee_tenant,
    fetch_rippling_slug,
    fetch_smartrecruiters_slug,
    fetch_workable_slug,
    fetch_workday_board,
    load_ashby_orgs,
    load_builtin_categories,
    load_greenhouse_boards,
    load_lever_companies,
    load_personio_tenants,
    load_recruitee_tenants,
    load_rippling_slugs,
    load_smartrecruiters_slugs,
    load_workable_slugs,
    load_workday_boards,
    locale_city_hint,
    locale_serves_place,
    locale_sites_for,
    merge_discovered,
    merge_harvested,
    searches_head_word,
    site_aliases,
)
from engine.sources._common import title_matches
from engine.sources.computrabajo import city_from as computrabajo_city
from engine.sweep_config import normalize_sources

log = logging.getLogger("sweepy.engine.discovery")

_HYBRID_RE = re.compile(r"\bhybrid\b", re.IGNORECASE)

# Pay intervals that aggregator feeds report alongside a numeric range.
_PERIOD_ALIASES = {
    "yearly": "year",
    "annual": "year",
    "annually": "year",
    "monthly": "month",
    "weekly": "week",
    "daily": "day",
    "hourly": "hour",
}

_REQUEST_DELAY = float(os.environ.get("SWEEPY_SOURCE_DELAY", "0.2"))

_DEFAULT_JOBSPY_SITES = list(DEFAULT_JOBSPY_SITES)

CIRCUIT = CircuitBreaker()

# The dead-board registry is one text file. Twenty Greenhouse workers write the
# names of boards that answered 404, so the read-modify-write takes one lock.
_HEALTH_LOCK = threading.Lock()


def classify_platform(url: str, default_site: str, custom_platforms: Optional[List[Dict]] = None) -> str:
    """Classify the target ATS or board platform based on URL and site name, including custom platforms."""
    url_lower = url.lower()

    if custom_platforms:
        for custom in custom_platforms:
            c_domain = str(custom.get("domain", "")).lower().strip()
            if c_domain and c_domain in url_lower:
                return str(custom.get("name", "Custom"))

    if "greenhouse.io" in url_lower:
        return "Greenhouse"
    if "ashbyhq.com" in url_lower:
        return "Ashby"
    if "lever.co" in url_lower:
        return "Lever"
    if "workable.com" in url_lower:
        return "Workable"
    if "smartrecruiters.com" in url_lower:
        return "SmartRecruiters"
    if "recruitee.com" in url_lower:
        return "Recruitee"
    if "personio." in url_lower:
        return "Personio"
    if "rippling.com" in url_lower:
        return "Rippling"

    site_clean = default_site.title() if default_site else "Aggregator"
    return site_clean


# ---------------------------------------------------------------------------
# Orchestrator
# ---------------------------------------------------------------------------


def _scrape_and_drain(
    adapter, query, config, sink: List[dict], refusal_sink: Optional[Dict[str, int]] = None
):
    """Run one engine and collect any partial failures and 429 refusals it recorded.

    Draining happens in the worker thread because adapters keep their logs per
    thread. Both sinks are shared so records survive an exception.
    """
    try:
        return adapter.scrape(query, config)
    finally:
        for issue in adapter.drain_issues():
            sink.append(issue)
        if refusal_sink is not None:
            for target, count in adapter.drain_refusals().items():
                refusal_sink[target] = int(refusal_sink.get(target, 0)) + int(count)


async def _run_one(adapter, query, config, timeout, pool, semaphore, circuit):
    if circuit.is_open(adapter.name):
        log.debug("Skipping %s: circuit open after repeated failures", adapter.name)
        return adapter.name, None, "circuit_open", [], {}

    issues: List[dict] = []
    refusal_counts: Dict[str, int] = {}
    loop = asyncio.get_running_loop()
    try:
        async with semaphore:
            future = loop.run_in_executor(
                pool, _scrape_and_drain, adapter, query, config, issues, refusal_counts
            )
            raw = await (asyncio.wait_for(future, timeout) if timeout else future)
        circuit.record_success(adapter.name)
        return adapter.name, adapter.normalize(raw, query), None, issues, refusal_counts
    except asyncio.TimeoutError:
        circuit.record_failure(adapter.name)
        log.debug("Source %s timed out after %ss", adapter.name, timeout)
        return adapter.name, None, "timeout", issues, refusal_counts
    except Exception as exc:  # failure isolation: one engine never kills the run
        circuit.record_failure(adapter.name)
        log.debug("Source %s failed: %s", adapter.name, exc)
        log.debug("Source %s traceback", adapter.name, exc_info=True)
        return adapter.name, None, str(exc), issues, refusal_counts


async def scrape_all(
    query: dict,
    enabled_sources: Optional[List[str]] = None,
    engine_configs: Optional[Dict[str, dict]] = None,
    *,
    timeout_per_source: Optional[float] = 180,
    use_cache: bool = True,
    deduplicate: bool = True,
    cache: Optional[ResultCache] = None,
    circuit: Optional[CircuitBreaker] = None,
    refusals: Optional[Dict[str, int]] = None,
) -> Tuple[pd.DataFrame, List[dict]]:
    """Run every enabled engine concurrently and return normalized, deduped results.

    Returns the merged frame and a list of ``{"name", "reason"}`` entries for
    engines that were skipped, timed out, or failed.
    """
    engine_configs = engine_configs or {}
    circuit = circuit or CIRCUIT
    names = [name for name in (enabled_sources or []) if name]
    skipped: List[dict] = []
    key = None

    if use_cache and cache is not None:
        key = cache_key({**query, "deduplicate": deduplicate}, names, engine_configs)
        cached = cache.load(key)
        if cached is not None:
            log.info("Cache hit for %s", ", ".join(names))
            return cached, skipped

    runnable = []
    for name in names:
        adapter = ADAPTERS.get(name)
        if adapter is None:
            log.warning("Unknown source %r ignored", name)
            skipped.append({"name": name, "reason": "unknown source"})
            continue
        if circuit.is_open(name):
            skipped.append({"name": name, "reason": "circuit_open"})
            continue
        runnable.append(adapter)

    if not runnable:
        return pd.DataFrame(), skipped

    pool = ThreadPoolExecutor(max_workers=max(4, len(runnable) * 2))
    semaphores = {
        adapter.name: asyncio.Semaphore(max(1, adapter.default_concurrency))
        for adapter in runnable
    }
    try:
        tasks = [
            asyncio.create_task(
                _run_one(
                    adapter,
                    query,
                    engine_configs.get(adapter.name, {}),
                    adapter.effective_timeout(timeout_per_source),
                    pool,
                    semaphores[adapter.name],
                    circuit,
                )
            )
            for adapter in runnable
        ]
        results = await asyncio.gather(*tasks, return_exceptions=True)
    finally:
        # A timed-out library call cannot be killed, so do not block the sweep
        # waiting for its thread to unwind.
        pool.shutdown(wait=False, cancel_futures=True)

    clean = []
    for result in results:
        if isinstance(result, BaseException):
            log.debug("Source task failed: %s", result)
            skipped.append({"name": "unknown", "reason": str(result)})
            continue
        name, frame, error, issues, engine_refusals = result
        if refusals is not None and engine_refusals:
            for target, count in engine_refusals.items():
                key = target if ":" in target else f"{name}:{target}"
                refusals[key] = int(refusals.get(key, 0)) + int(count)
        if error:
            skipped.append({"name": name, "reason": error})
        # A board that failed inside a multi-board engine is its own skip entry,
        # so a partly refused engine never reads as full coverage. Native sources
        # report an already-qualified target ("greenhouse:flexport"); aggregators
        # report a bare site name, which needs the engine prefix.
        for issue in issues:
            target = str(issue.get("target") or "unknown")
            skipped.append(
                {
                    "name": target if ":" in target else f"{name}:{target}",
                    "reason": issue.get("reason", "failed"),
                }
            )
        if frame is not None:
            clean.append((name, frame, error))

    frame = normalize_all(clean, deduplicate=deduplicate)
    if use_cache and cache is not None and key and clean:
        cache.save(key, frame)
    return frame, skipped


def scrape_all_sync(*args, **kwargs) -> Tuple[pd.DataFrame, List[dict]]:
    """Blocking wrapper for callers outside an event loop."""
    return asyncio.run(scrape_all(*args, **kwargs))


def build_cache(runtime: dict) -> Optional[ResultCache]:
    cache_cfg = runtime.get("cache") or {}
    if not cache_cfg.get("enabled", True):
        return None
    return ResultCache(path=cache_cfg.get("path"), ttl=float(cache_cfg.get("ttl_seconds", 3600)))


def build_circuit(runtime: dict) -> CircuitBreaker:
    breaker = (runtime.get("orchestrator") or {}).get("circuit_breaker") or {}
    return CircuitBreaker(
        failure_threshold=int(breaker.get("failure_threshold", 5)),
        cooldown=float(breaker.get("cooldown_seconds", 30)),
    )


def _timeout(runtime: dict) -> float:
    return float((runtime.get("orchestrator") or {}).get("timeout_per_source_seconds", 180))


# ---------------------------------------------------------------------------
# Frame conversion and filters
# ---------------------------------------------------------------------------


def _first(record: dict, *names, default=None):
    for name in names:
        if name in record:
            value = record[name]
            if value is None:
                continue
            if isinstance(value, float) and pd.isna(value):
                continue
            if isinstance(value, str) and not value.strip():
                continue
            return value
    return default


def _amount(value) -> float:
    try:
        return float(value) if value else 0.0
    except (ValueError, TypeError):
        return 0.0


def _salary_period(value) -> str:
    """Normalize a pay interval such as ``hourly`` or ``yearly`` into a unit."""
    text = str(value or "").strip().lower()
    return _PERIOD_ALIASES.get(text, text or "year")


def _as_bool(value) -> Optional[bool]:
    if isinstance(value, bool):
        return value
    if value is None:
        return None
    text = str(value).strip().lower()
    if text in ("true", "1", "yes", "remote"):
        return True
    if text in ("false", "0", "no", "onsite", "on-site"):
        return False
    return None


def _platform_disabled(platform: str, platforms: dict, custom_platforms: List[dict]) -> bool:
    key = platform.lower()
    if key in platforms and not platforms.get(key):
        return True
    for custom in custom_platforms:
        if str(custom.get("name", "")).lower() == key and not custom.get("enabled", True):
            return True
    return False


def _below_salary_floor(
    min_salary: float,
    max_amount: float,
    salary_period: str,
    currency: str,
    target_currency: str,
) -> bool:
    """True only when a posting is provably under the profile's floor.

    Sixty thousand is a different number in pounds and in dollars, and Sweepy
    ships no exchange rates: a bundled rate goes stale and then silently drops
    real jobs. So a posting in another currency always stays. The country gate
    removes a foreign posting a moment later, and the report keeps a job the
    profile cannot price instead of hiding it.
    """
    if min_salary <= 0 or max_amount <= 0:
        return False
    have = str(currency or "").strip().upper()
    want = str(target_currency or "").strip().upper()
    if want and have and have != want:
        return False
    return annual_max_amount(max_amount, salary_period) < min_salary


def _frame_to_jobs(
    frame: Optional[pd.DataFrame],
    *,
    location: str,
    platforms: Optional[dict] = None,
    custom_platforms: Optional[List[dict]] = None,
    titles: Optional[List[str]] = None,
    remote_only: bool = False,
    include_hybrid: bool = True,
    min_salary: int = 0,
    filter_titles: bool = False,
    salary_from_description: bool = True,
    currency: str = "",
) -> List[dict]:
    """Convert a normalized frame into Sweepy's job dictionaries and apply filters."""
    if frame is None or frame.empty:
        return []

    platforms = platforms or {}
    custom_platforms = custom_platforms or []
    target_currency = str(currency or "").strip().upper()
    jobs: List[dict] = []
    for record in frame.to_dict("records"):
        url = str(_first(record, "url", "job_url", "apply_url") or "").strip()
        if not url:
            continue

        title = str(_first(record, "title") or "")
        if filter_titles and not _matches_titles(title, titles or []):
            continue

        # Google Jobs stores the search query as the posting URL, so the link opens a
        # results page. Aggregators such as Dice store a copy of a job the employer
        # already lists. Both resolve to the employer's own posting before the card
        # exists, which brings the full body and the direct apply link.
        search_url = url if is_search_url(url) else ""
        if search_url or is_aggregator_repost(url):
            resolved = resolve_posting_url(title, str(_first(record, "company") or ""))
            if resolved:
                url = resolved

        source = str(_first(record, "source", "site") or "Aggregator")
        board = str(_first(record, "site", "board") or source)
        platform = str(_first(record, "platform") or "") or classify_platform(
            url, board, custom_platforms
        )
        if _platform_disabled(platform, platforms, custom_platforms):
            continue

        job_location = str(_first(record, "location") or location)
        is_hybrid = bool(_HYBRID_RE.search(title) or _HYBRID_RE.search(job_location))
        if not include_hybrid and is_hybrid:
            continue

        min_amount = _amount(_first(record, "salary_min", "min_amount"))
        max_amount = _amount(_first(record, "salary_max", "max_amount"))
        currency = str(_first(record, "salary_currency", "currency") or "USD")
        salary_period = _salary_period(_first(record, "salary_period", "period", "interval"))
        description = str(_first(record, "description") or "")
        if salary_from_description and not min_amount and not max_amount and description:
            pay = extract_pay(description)
            if pay:
                min_amount = pay["min_amount"]
                max_amount = pay["max_amount"]
                currency = pay["currency"]
                salary_period = pay["period"]
        if _below_salary_floor(min_salary, max_amount, salary_period, currency, target_currency):
            continue

        remote = _as_bool(_first(record, "remote", "is_remote"))
        if remote_only and remote is False:
            continue

        jobs.append(
            {
                "id": str(_first(record, "id") or ""),
                "platform": platform,
                "url": url,
                "url_unresolved": bool(search_url and url == search_url),
                "apply_url": str(_first(record, "apply_url") or ""),
                "title": title,
                "company": str(_first(record, "company") or ""),
                "location": job_location,
                "job_type": str(_first(record, "employment_type", "job_type") or ""),
                "date_posted": str(_first(record, "posted_at", "date_posted") or ""),
                "description": description,
                "min_amount": min_amount,
                "max_amount": max_amount,
                "currency": currency,
                "salary_period": salary_period,
                "remote": bool(remote),
                "workplace_type": str(
                    _first(record, "workplace_type") or ("remote" if remote else "")
                ),
                "source": source,
                "skills": _first(record, "skills") or [],
            }
        )
    return jobs


def dedupe_jobs(jobs: List[dict], *, enabled: bool = True) -> List[dict]:
    """Keep one copy of URL duplicates and same-role listings from different boards."""
    if not enabled:
        return [job for job in jobs if str(job.get("url") or "").strip()]

    unique_urls = set()
    role_boards: Dict[Tuple[str, str, str], set] = {}
    unique: List[dict] = []
    for job in jobs:
        url = str(job.get("url") or "").strip()
        if not url:
            continue
        if url in unique_urls:
            continue
        unique_urls.add(url)

        title = re.sub(r"[\W_]+", "", str(job.get("title") or "").casefold())
        company = re.sub(r"[\W_]+", "", str(job.get("company") or "").casefold())
        location = re.sub(r"[\W_]+", "", str(job.get("location") or "").casefold())
        board = str(job.get("platform") or job.get("source") or "").strip().casefold()
        if title and company and location and board:
            role_key = (title, company, location)
            boards = role_boards.setdefault(role_key, set())
            if boards and board not in boards:
                continue
            boards.add(board)
        unique.append(job)
    return unique


def _board_reason(exc) -> str:
    """Turn a board failure into a stable, readable reason.

    A caller may pass a plain sentence instead of an exception when the board
    was never contacted at all, such as a country with no verified seed.
    """
    if isinstance(exc, str):
        return exc.strip()[:160]
    text = str(exc)
    if "404" in text or "not found" in text.lower():
        return "board not found (404)"
    # These two read the same to a human but mean different things: a 429 clears
    # on its own, a 403 needs a proxy. Naming them apart stops a user chasing the
    # wrong fix.
    if "429" in text:
        return "rate limited (429)"
    if "403" in text:
        return "blocked (403)"
    if "timed out" in text.lower() or "timeout" in text.lower():
        return "board timed out"
    return text[:120] or exc.__class__.__name__


def _report_board(report, target: str, exc: Exception) -> None:
    """Hand one failed board to the caller, never letting the handoff fail."""
    if report is None:
        return
    try:
        report(target, _board_reason(exc))
    except Exception:
        log.debug("Board report callback failed for %s", target, exc_info=True)


def _record_skips(skipped: Optional[List[dict]], skips: List[dict]) -> None:
    """Merge one engine pass into the sweep-wide skip list, counting repeats.

    A board refused on all sixteen title queries is one problem, not sixteen
    lines, so repeats bump ``count`` instead of appending duplicates.
    """
    if skipped is None:
        return
    index = {
        (entry.get("name"), entry.get("reason")): entry for entry in skipped
    }
    for entry in skips:
        key = (entry.get("name"), entry.get("reason"))
        existing = index.get(key)
        if existing is not None:
            existing["count"] = int(existing.get("count", 1)) + int(entry.get("count", 1))
            continue
        recorded = dict(entry)
        skipped.append(recorded)
        index[key] = recorded


def _seed_boards(board_counts: Optional[Dict[str, int]], sites: List[str]) -> None:
    """Record every board asked this sweep, so a zero means silence, not absence."""
    if board_counts is None:
        return
    for site in sites or []:
        board_counts.setdefault(str(site).strip().lower(), 0)


def _count_board_rows(board_counts: Optional[Dict[str, int]], frame) -> None:
    """Add the rows each board returned to the sweep-wide board tally."""
    if board_counts is None or frame is None:
        return
    if "site" not in getattr(frame, "columns", []):
        return
    for value, count in frame["site"].value_counts().items():
        key = str(value).strip().lower()
        if not key:
            continue
        board_counts[key] = int(board_counts.get(key, 0)) + int(count)


def _count_engine_board_rows(
    engine_board_counts: Optional[Dict[str, Dict[str, int]]],
    frame,
    default_engine: Optional[str] = None,
) -> None:
    """Add rows per ``engine -> board`` so the learned router knows who answered."""
    if engine_board_counts is None or frame is None or getattr(frame, "empty", True):
        return
    cols = getattr(frame, "columns", [])
    if "site" not in cols:
        return
    if "source" in cols:
        grouped = frame.groupby([frame["source"].fillna(default_engine or ""), frame["site"]], dropna=True).size()
        for (src, site), count in grouped.items():
            eng_key = str(src or default_engine or "").strip().lower()
            board_key = str(site or "").strip().lower()
            if eng_key and board_key:
                bucket = engine_board_counts.setdefault(eng_key, {})
                bucket[board_key] = int(bucket.get(board_key, 0)) + int(count)
    elif default_engine:
        _count_board_rows(engine_board_counts.setdefault(default_engine, {}), frame)


# ---------------------------------------------------------------------------
# JobSpy discovery
# ---------------------------------------------------------------------------

def discover_jobs(
    titles: List[str],
    location: str,
    remote_only: bool = False,
    include_hybrid: bool = True,
    min_salary: int = 0,
    platforms: Optional[Dict] = None,
    results_wanted: int = 25,
    progress: Optional[Callable[[int, int, str], None]] = None,
    sites: Optional[List[str]] = None,
    *,
    sources_config: Optional[Dict] = None,
    runtime: Optional[Dict] = None,
    deduplicate: bool = True,
    cache: Optional[ResultCache] = None,
    circuit: Optional[CircuitBreaker] = None,
    skipped: Optional[List[dict]] = None,
    salary_from_description: bool = True,
    filter_titles: bool = False,
    distance_miles: Optional[int] = None,
    query_titles: Optional[List[str]] = None,
    country: str = "",
    board_counts: Optional[Dict[str, int]] = None,
    engine_board_counts: Optional[Dict[str, Dict[str, int]]] = None,
    refusals: Optional[Dict[str, int]] = None,
) -> Tuple[List[Dict], Dict[str, int]]:
    """Scrape JobSpy boards per title through the adapter orchestrator.

    Board queries are fuzzy: a search for "Documentation Engineer" also returns plain
    software engineers. Pass ``filter_titles`` to keep only postings whose title contains
    one of the searched titles, which is what the ATS and engine readers already do.

    ``country`` routes the query to that country's Indeed site. A country with no
    Indeed route drops Indeed, Glassdoor, and ZipRecruiter instead of asking the
    American site for jobs in Laos and reporting an empty list as a result.
    """
    if platforms is None:
        platforms = {"greenhouse": True, "ashby": True, "lever": True, "workable": True, "aggregators": False}
    if isinstance(platforms, list):
        platforms = {}

    custom_platforms = platforms.get("custom", [])

    platform_counts: Dict[str, int] = {
        "Greenhouse": 0,
        "Ashby": 0,
        "Lever": 0,
        "Workable": 0,
        "SmartRecruiters": 0,
    }
    if platforms.get("aggregators", False):
        platform_counts["Aggregators"] = 0

    for custom in custom_platforms:
        if custom.get("enabled", True):
            platform_counts[custom.get("name", "Custom")] = 0

    runtime = runtime or normalize_sources(
        {"sources": sources_config or {}, "platforms": platforms}
    )
    if "jobspy" not in runtime["enabled"]:
        return [], platform_counts

    config = dict(runtime["engines"]["jobspy"])
    if sites:
        filtered = [site for site in sites if site in _DEFAULT_JOBSPY_SITES]
        config["sites"] = filtered

    cache = cache if cache is not None else build_cache(runtime)
    circuit = circuit or build_circuit(runtime)
    frames = []

    # ``titles`` is what counts as a match and can be wide, because a sector
    # carries every alias for its titles. ``query_titles`` is what actually
    # becomes a request, so it stays small: one call per title per location.
    queries = list(query_titles or titles)

    route = _registry.indeed_route(country)
    currency = _registry.currency(country)
    country_sites = _sites_for_country(config["sites"], country, route)
    excluded_sites = [site for site in config["sites"] if site not in country_sites]
    for site in excluded_sites:
        if site == "indeed" and not route and country:
            reason = (
                f"Indeed publishes no site for {_registry.country_name(country) or country}; "
                "querying it would return jobs from another country"
            )
        elif site in _registry.US_ONLY_SITES and country not in ("US", "CA"):
            reason = f"{site} serves only the United States and Canada"
        elif not _registry.board_serves(site, country):
            reason = f"{site} publishes only in {_registry.market_label(site)}"
        else:
            reason = f"{site} has no compatible route for this search"
        _record_skips(
            skipped,
            [
                {
                    "name": f"jobspy:{site}",
                    "reason": reason,
                    "count": 1,
                }
            ],
        )
    if not country_sites:
        return [], platform_counts

    _seed_boards(board_counts, country_sites)
    if engine_board_counts is not None:
        _seed_boards(engine_board_counts.setdefault("jobspy", {}), country_sites)

    for idx, title in enumerate(queries):
        query = {
            "keywords": title,
            "location": location,
            "limit": results_wanted,
            "remote_only": remote_only,
            "hours_old": 72,
            "country_indeed": route or "usa",
            "sites": country_sites,
        }
        if distance_miles:
            query["distance"] = int(distance_miles)
        try:
            frame, skips = scrape_all_sync(
                query,
                ["jobspy"],
                {"jobspy": config},
                timeout_per_source=_timeout(runtime),
                deduplicate=deduplicate,
                cache=cache,
                circuit=circuit,
                refusals=refusals,
            )
            frames.append(frame)
            _record_skips(skipped, skips)
        except Exception as exc:
            log.debug("Discovery failed for %r: %s", title, exc)
        finally:
            if progress is not None:
                progress(idx + 1, len(queries), f"Discovering roles: {title}")

    merged = pd.concat(frames, ignore_index=True) if frames else None
    _count_board_rows(board_counts, merged)
    _count_engine_board_rows(engine_board_counts, merged, default_engine="jobspy")
    jobs = dedupe_jobs(
        _frame_to_jobs(
            merged,
            location=location,
            platforms=platforms,
            custom_platforms=custom_platforms,
            remote_only=remote_only,
            include_hybrid=include_hybrid,
            min_salary=min_salary,
            salary_from_description=salary_from_description,
            filter_titles=filter_titles,
            titles=titles,
            currency=currency,
        ),
        enabled=deduplicate,
    )

    for job in jobs:
        platform = job["platform"]
        if platform in platform_counts:
            platform_counts[platform] += 1
        elif "Aggregators" in platform_counts:
            platform_counts["Aggregators"] += 1
        else:
            platform_counts[platform] = 1

    return jobs, platform_counts


# ---------------------------------------------------------------------------
# Native ATS discovery
# ---------------------------------------------------------------------------


def _sites_for_country(sites: List[str], country: str, route: str) -> List[str]:
    """Drop the boards that publish nothing for the search country.

    LinkedIn carries listings worldwide, so it survives every country. Indeed
    needs a route, and ZipRecruiter and Glassdoor answer nothing outside the
    United States and Canada. The regional boards in ``BOARD_MARKETS`` answer
    only their own market: measured on a New York search, bayt returned 20
    postings with no American location, naukri 17 naming New Delhi, and bdjobs 3
    naming Dhaka. Asking anyway costs requests and raises the odds of a 429 on
    the boards that do deliver.

    An unknown country keeps every board, because the sweep has no evidence to
    drop one and losing reach is worse than one wasted request.
    """
    code = str(country or "").strip().upper()
    kept = list(sites)
    if not route:
        kept = [site for site in kept if site != "indeed"]
    if code and code not in ("US", "CA"):
        kept = [site for site in kept if site not in _registry.US_ONLY_SITES]
    return [site for site in kept if _registry.board_serves(site, code)]


def _matches_titles(title: str, titles: List[str]) -> bool:
    return title_matches(title, titles)


def _source_job_matches_filters(
    job: dict,
    titles: List[str],
    remote_only: bool,
    include_hybrid: bool,
    min_salary: int,
    target_currency: str = "",
) -> bool:
    if not _matches_titles(str(job.get("title", "") or ""), titles):
        return False
    if remote_only and not job.get("remote"):
        return False
    workplace = str(job.get("workplace_type", "") or "").lower()
    if not include_hybrid and "hybrid" in workplace:
        return False
    max_amt = job.get("max_amount") or 0
    if _below_salary_floor(
        min_salary,
        float(max_amt or 0),
        str(job.get("salary_period") or "year"),
        str(job.get("currency") or ""),
        target_currency,
    ):
        return False
    return True


def _load_country_seeds(loader, country: str, **kwargs) -> List[str]:
    """Call a seed loader with every argument it accepts, tolerating older stubs.

    The kwargs are offered widest first and dropped one step at a time, because
    a test stub written as ``lambda: []`` must keep working.
    """
    attempts = [{**kwargs, "country": country}, dict(kwargs), {}]
    for index, attempt in enumerate(attempts):
        try:
            return loader(**attempt)
        except TypeError:
            if index == len(attempts) - 1:
                raise
    return []


def _configured_or_seeded(
    configured: Optional[List[str]],
    loader,
    platform: str,
    country: str,
    seed_lists_enabled: bool,
    recheck_boards: bool = False,
    loader_kwargs: Optional[Dict] = None,
) -> List[str]:
    """Boards to read for one platform: configured, else curated, plus discovered.

    The discovered pool is appended in every branch, including the explicit-board
    and seedless ones, because it is the user's own sweep output rather than a
    bundled default. Boards recorded dead inside their TTL drop last, so neither a
    curated line nor a discovered one re-probes a 404 every sweep.
    """
    values = [str(value).strip() for value in (configured or []) if str(value).strip()]
    if values:
        boards = values
    elif not seed_lists_enabled:
        boards = []
    else:
        seeds = _load_country_seeds(loader, country, **(loader_kwargs or {}))
        boards = merge_harvested(
            seeds,
            platform,
            country,
            sectors=(loader_kwargs or {}).get("sectors"),
        )
    boards = merge_discovered(boards, platform)
    return drop_known_dead(boards, platform, recheck=recheck_boards)


def drop_known_dead(
    boards: List[str],
    platform: str,
    data_dir=None,
    *,
    recheck: bool = False,
) -> List[str]:
    """Remove tenants a previous sweep recorded as not-found and still fresh."""
    if not boards:
        return boards
    try:
        dead = board_health.load_dead(platform, data_dir, recheck=recheck)
    except Exception as exc:  # noqa: BLE001 - the registry must never stop a sweep
        log.debug("Dead-board registry unreadable for %s: %s", platform, exc)
        return boards
    if not dead:
        return boards
    return [board for board in boards if board not in dead]


def _record_dead_board(board: str, exc: Exception) -> None:
    """Name a vanished board in the registry so the next sweep does not ask.

    ``record_failure`` refuses a timeout, a 429, or any reason that does not
    prove the board is gone, so a bad minute cannot retire a live board. Twenty
    worker threads write one file, so the read-modify-write runs under a lock
    and no entry is lost to a race.
    """
    try:
        with _HEALTH_LOCK:
            board_health.record_failure("greenhouse", board, str(exc))
    except Exception as inner:  # noqa: BLE001 - the registry never aborts a sweep
        log.debug("Could not record greenhouse:%s as dead: %s", board, inner)



def _add_source_jobs(
    jobs: List[dict],
    all_jobs: List[dict],
    counts: Dict[str, int],
    titles: List[str],
    remote_only: bool,
    include_hybrid: bool,
    min_salary: int,
    target_currency: str = "",
) -> None:
    for job in jobs:
        if not _source_job_matches_filters(
            job, titles, remote_only, include_hybrid, min_salary, target_currency
        ):
            continue
        all_jobs.append(job)
        plat = job.get("platform", "Direct")
        counts[plat] = counts.get(plat, 0) + 1


def _discover_sources_core(
    sources_config: Optional[Dict] = None,
    titles: Optional[List[str]] = None,
    location: str = "",
    remote_only: bool = False,
    include_hybrid: bool = True,
    min_salary: int = 0,
    platforms: Optional[Dict] = None,
    deduplicate: bool = True,
    report=None,
    country: str = "",
    local_titles: Optional[List[str]] = None,
    recheck_boards: bool = False,
) -> Tuple[List[Dict], Dict[str, int]]:
    """Discover jobs from the deterministic (no-key) ATS sources.

    Fetches Ashby, Workable, SmartRecruiters, Recruitee, Personio, Rippling,
    Greenhouse, Lever, Built In NYC, and Computrabajo. Each org/slug/board/
    company/category is fetched independently; a failure is logged and skipped
    so one bad source never kills the sweep.

    ``report`` receives ``(target, reason)`` for every board that failed, so a
    dead board reaches the report instead of vanishing behind a healthy total.
    Without it the failures stay in the log only.

    ``local_titles`` are the words the profile's own market prints. Computrabajo
    searches them before the English canonicals, because the board writes its
    postings in Spanish and answers ``receptionist`` with nothing.

    Employer seed lists stay off unless ``sources.seed_lists.enabled`` is true.
    A source still reads boards named directly in its profile. Built In NYC,
    Computrabajo, and locale boards use their own query or country gates.
    """
    sources_config = sources_config or {}
    titles = titles or []
    platforms = platforms or {}
    seed_lists = sources_config.get("seed_lists") or {}
    seed_lists_enabled = bool(seed_lists.get("enabled", False))
    target_currency = _registry.currency(country)
    all_jobs: List[dict] = []
    counts: Dict[str, int] = {}

    ashby_cfg = sources_config.get("ashby", {}) or {}
    workable_cfg = sources_config.get("workable", {}) or {}
    smartrecruiters_cfg = sources_config.get("smartrecruiters", {}) or {}
    greenhouse_cfg = sources_config.get("greenhouse", {}) or {}
    lever_cfg = sources_config.get("lever", {}) or {}
    builtin_cfg = sources_config.get("builtinnyc", {}) or {}
    recruitee_cfg = sources_config.get("recruitee", {}) or {}
    personio_cfg = sources_config.get("personio", {}) or {}
    rippling_cfg = sources_config.get("rippling", {}) or {}
    workday_cfg = sources_config.get("workday", {}) or {}

    if ashby_cfg.get("enabled", True) and platforms.get("ashby", True):
        ashby_orgs = _configured_or_seeded(
            ashby_cfg.get("orgs"), load_ashby_orgs, "ashby", country, seed_lists_enabled,
            recheck_boards=recheck_boards,
        )
        for org in ashby_orgs:
            try:
                jobs = fetch_ashby_org(org)
            except Exception as e:
                log.debug("Ashby source %r failed: %s", org, e)
                _report_board(report, f"ashby:{org}", e)
                continue
            _add_source_jobs(jobs, all_jobs, counts, titles, remote_only, include_hybrid, min_salary, target_currency)
            if _REQUEST_DELAY:
                time.sleep(_REQUEST_DELAY)

    if workable_cfg.get("enabled", True) and platforms.get("workable", True):
        workable_slugs = _configured_or_seeded(
            workable_cfg.get("slugs"), load_workable_slugs, "workable", country, seed_lists_enabled,
            recheck_boards=recheck_boards,
        )
        for slug in workable_slugs:
            try:
                jobs = fetch_workable_slug(slug)
            except Exception as e:
                log.debug("Workable source %r failed: %s", slug, e)
                _report_board(report, f"workable:{slug}", e)
                continue
            _add_source_jobs(jobs, all_jobs, counts, titles, remote_only, include_hybrid, min_salary, target_currency)
            if _REQUEST_DELAY:
                time.sleep(_REQUEST_DELAY)

    if smartrecruiters_cfg.get("enabled", True) and platforms.get("smartrecruiters", True):
        sr_sectors = [
            str(code).strip()
            for code in (smartrecruiters_cfg.get("sectors") or [])
            if str(code).strip()
        ]
        sr_slugs = _configured_or_seeded(
            smartrecruiters_cfg.get("slugs"),
            load_smartrecruiters_slugs,
            "smartrecruiters",
            country,
            seed_lists_enabled,
            recheck_boards=recheck_boards,
            loader_kwargs={"sectors": sr_sectors},
        )
        sr_country = str(smartrecruiters_cfg.get("country") or "").strip()
        sr_max_details = int(smartrecruiters_cfg.get("max_details", 40))
        for slug in sr_slugs:
            try:
                jobs = fetch_smartrecruiters_slug(
                    slug,
                    titles=titles,
                    country=sr_country,
                    max_details=sr_max_details,
                )
            except Exception as e:
                log.debug("SmartRecruiters source %r failed: %s", slug, e)
                _report_board(report, f"smartrecruiters:{slug}", e)
                continue
            _add_source_jobs(jobs, all_jobs, counts, titles, remote_only, include_hybrid, min_salary, target_currency)
            if _REQUEST_DELAY:
                time.sleep(_REQUEST_DELAY)

    if workday_cfg.get("enabled", True) and platforms.get("workday", True):
        from engine.sources.workday import (
            DEFAULT_DETAILS,
            DEFAULT_PAGES,
            DEFAULT_SEARCHES,
            states_for_location,
        )

        # A board with thousands of postings answers with its newest 60. Filter
        # the pages to the searcher's state first so those 60 are reachable jobs,
        # not headquarters roles three time zones away.
        states = list(workday_cfg.get("states") or []) or states_for_location(location)
        seeded = load_workday_boards(country=country) if seed_lists_enabled else []
        labels = {row["board"]: row["label"] for row in seeded if row.get("label")}
        boards = [
            str(board).strip() for board in (workday_cfg.get("boards") or []) if str(board).strip()
        ]
        if not boards and country and seed_lists_enabled and not seeded:
            _report_board(
                report,
                "workday:seeds",
                f"no verified Workday board for {_registry.country_name(country) or country} yet; "
                "add one with tools/probe_workday_seeds.py",
            )
        if not boards and seeded:
            # Seed mode: read the biggest boards first, capped so a long seed
            # list never turns one sweep into a few hundred requests.
            max_boards = int(workday_cfg.get("max_boards") or 40)
            seeded = sorted(
                seeded, key=lambda row: (-int(row.get("count") or 0), row["board"])
            )
            boards = [row["board"] for row in seeded][:max_boards]
        pages = int(workday_cfg.get("pages") or DEFAULT_PAGES)
        max_details = int(workday_cfg.get("max_details") or DEFAULT_DETAILS)
        # A board bigger than the page budget answers with its newest postings.
        # Ask for each title instead, which is one request per title and reaches
        # a posting hundreds of rows down.
        search = bool(workday_cfg.get("search", True))
        max_searches = int(workday_cfg.get("max_searches") or DEFAULT_SEARCHES)
        for board in boards:
            try:
                jobs = fetch_workday_board(
                    board,
                    titles=titles,
                    pages=pages,
                    label=labels.get(board)
                    or str(board).split(".", 1)[0].replace("-", " ").title(),
                    max_details=max_details,
                    states=states,
                    search=search,
                    max_searches=max_searches,
                )
            except Exception as e:
                log.debug("Workday source %r failed: %s", board, e)
                _report_board(report, f"workday:{board}", e)
                continue
            _add_source_jobs(jobs, all_jobs, counts, titles, remote_only, include_hybrid, min_salary, target_currency)
            if _REQUEST_DELAY:
                time.sleep(_REQUEST_DELAY)

    if recruitee_cfg.get("enabled", True) and platforms.get("recruitee", True):
        tenants = _configured_or_seeded(
            recruitee_cfg.get("tenants"),
            load_recruitee_tenants,
            "recruitee",
            country,
            seed_lists_enabled,
            recheck_boards=recheck_boards,
        )
        if not tenants and country and seed_lists_enabled:
            log.info(
                "Recruitee: no verified tenant for %s yet",
                _registry.country_name(country) or country,
            )
        for tenant in tenants:
            try:
                jobs = fetch_recruitee_tenant(tenant, titles=titles)
            except Exception as e:
                log.debug("Recruitee source %r failed: %s", tenant, e)
                _report_board(report, f"recruitee:{tenant}", e)
                continue
            _add_source_jobs(jobs, all_jobs, counts, titles, remote_only, include_hybrid, min_salary, target_currency)
            if _REQUEST_DELAY:
                time.sleep(_REQUEST_DELAY)

    if personio_cfg.get("enabled", True) and platforms.get("personio", True):
        tenants = _configured_or_seeded(
            personio_cfg.get("tenants"),
            load_personio_tenants,
            "personio",
            country,
            seed_lists_enabled,
            recheck_boards=recheck_boards,
        )
        if not tenants and country and seed_lists_enabled:
            log.info(
                "Personio: no verified tenant for %s yet",
                _registry.country_name(country) or country,
            )
        for tenant in tenants:
            try:
                jobs = fetch_personio_tenant(tenant, titles=titles)
            except Exception as e:
                log.debug("Personio source %r failed: %s", tenant, e)
                _report_board(report, f"personio:{tenant}", e)
                continue
            _add_source_jobs(jobs, all_jobs, counts, titles, remote_only, include_hybrid, min_salary, target_currency)
            if _REQUEST_DELAY:
                time.sleep(_REQUEST_DELAY)

    if rippling_cfg.get("enabled", True) and platforms.get("rippling", True):
        slugs = _configured_or_seeded(
            rippling_cfg.get("boards") or rippling_cfg.get("slugs"),
            load_rippling_slugs,
            "rippling",
            country,
            seed_lists_enabled,
            recheck_boards=recheck_boards,
        )
        if not slugs and country and seed_lists_enabled:
            log.info(
                "Rippling: no verified board for %s yet",
                _registry.country_name(country) or country,
            )
        for slug in slugs:
            try:
                jobs = fetch_rippling_slug(slug, titles=titles)
            except Exception as e:
                log.debug("Rippling source %r failed: %s", slug, e)
                _report_board(report, f"rippling:{slug}", e)
                continue
            _add_source_jobs(jobs, all_jobs, counts, titles, remote_only, include_hybrid, min_salary, target_currency)
            if _REQUEST_DELAY:
                time.sleep(_REQUEST_DELAY)

    if greenhouse_cfg.get("enabled", True) and platforms.get("greenhouse", True):
        broad_mode = greenhouse_cfg.get("discovery") == "broad" or greenhouse_cfg.get(
            "broad", False
        )
        greenhouse_boards = list(greenhouse_cfg.get("boards") or [])
        if broad_mode:
            broad_slugs = load_greenhouse_boards(broad=True)
            seen_boards = set(greenhouse_boards)
            for s in broad_slugs:
                if s not in seen_boards:
                    greenhouse_boards.append(s)
                    seen_boards.add(s)
            # A 404 board answers 404 on the next sweep too. Measured 2026-12-08:
            # 120 of 620 broad boards were gone, which is 120 requests and 120
            # log lines per sweep. The registry already held that knowledge; the
            # broad branch simply never read it.
            before_dead = len(greenhouse_boards)
            greenhouse_boards = drop_known_dead(
                greenhouse_boards, "greenhouse", recheck=recheck_boards
            )
            if before_dead > len(greenhouse_boards):
                log.info(
                    "Greenhouse: skipped %d board(s) recorded as dead within the last 7 days",
                    before_dead - len(greenhouse_boards),
                )
        elif not greenhouse_boards:
            greenhouse_boards = _configured_or_seeded(
                None,
                load_greenhouse_boards,
                "greenhouse",
                country,
                seed_lists_enabled,
            recheck_boards=recheck_boards,
        )

        concurrency = int(greenhouse_cfg.get("concurrency") or (20 if broad_mode else 1))
        if concurrency > 1 and len(greenhouse_boards) > 1:
            failed: List[str] = []
            with ThreadPoolExecutor(max_workers=concurrency) as executor:
                futures = {
                    executor.submit(fetch_greenhouse_board, board, titles=titles): board
                    for board in greenhouse_boards
                }
                for future in futures:
                    board = futures[future]
                    try:
                        jobs = future.result()
                    except Exception as e:
                        # Broad mode probes hundreds of slugs, most of which 404. Keep the
                        # per-board reason at debug and surface the count once below, so a
                        # real failure still reaches the user without flooding the log.
                        log.debug("Greenhouse board %r failed/not found: %s", board, e)
                        failed.append(board)
                        _record_dead_board(board, e)
                        _report_board(report, f"greenhouse:{board}", e)
                        continue
                    _add_source_jobs(
                        jobs, all_jobs, counts, titles, remote_only, include_hybrid,
                        min_salary,
                    )
            if failed:
                shown = ", ".join(failed[:10]) + (", ..." if len(failed) > 10 else "")
                log.warning(
                    "Greenhouse: %d of %d boards failed (%s)",
                    len(failed),
                    len(greenhouse_boards),
                    shown,
                )
        else:
            for board in greenhouse_boards:
                try:
                    jobs = fetch_greenhouse_board(board, titles=titles)
                except Exception as e:
                    log.debug("Greenhouse source %r failed: %s", board, e)
                    _record_dead_board(board, e)
                    _report_board(report, f"greenhouse:{board}", e)
                    continue
                _add_source_jobs(
                    jobs, all_jobs, counts, titles, remote_only, include_hybrid,
                    min_salary,
                )
                if _REQUEST_DELAY:
                    time.sleep(_REQUEST_DELAY)

    if lever_cfg.get("enabled", True) and platforms.get("lever", True):
        lever_companies = _configured_or_seeded(
            lever_cfg.get("companies"),
            load_lever_companies,
            "lever",
            country,
            seed_lists_enabled,
            recheck_boards=recheck_boards,
        )
        for company in lever_companies:
            try:
                jobs = fetch_lever_company(company, titles=titles)
            except Exception as e:
                log.debug("Lever source %r failed: %s", company, e)
                _report_board(report, f"lever:{company}", e)
                continue
            _add_source_jobs(jobs, all_jobs, counts, titles, remote_only, include_hybrid, min_salary, target_currency)
            if _REQUEST_DELAY:
                time.sleep(_REQUEST_DELAY)

    # Built In NYC reads New York. A profile outside the United States pays for
    # those requests and can never keep what comes back.
    if builtin_cfg.get("enabled", False) and str(country or "").strip().upper() in ("", "US"):
        categories = list(builtin_cfg.get("categories") or [])
        if not categories and seed_lists_enabled:
            categories = load_builtin_categories()
        if not categories:
            log.info(
                "Built In NYC: no categories configured; add sources.builtinnyc.categories "
                "or enable sources.seed_lists.enabled."
            )
        detail_pages = bool(builtin_cfg.get("detail_pages", False))
        for category in categories:
            try:
                jobs = fetch_builtin(category, detail_pages=detail_pages)
            except Exception as e:
                log.debug("Built In NYC source %r failed: %s", category, e)
                _report_board(report, f"builtinnyc:{category}", e)
                continue
            _add_source_jobs(jobs, all_jobs, counts, titles, remote_only, include_hybrid, min_salary, target_currency)
            if _REQUEST_DELAY:
                time.sleep(_REQUEST_DELAY)

    # Computrabajo serves eighteen Latin American countries and nothing else, so
    # a profile outside those markets never pays for the request. The board
    # prints local words, which is why the locale titles go first: an English
    # canonical asks a Spanish-language site the wrong question.
    computrabajo_cfg = sources_config.get("computrabajo", {}) or {}
    if computrabajo_cfg.get("enabled", False) and computrabajo_base_url(country):
        city = str(computrabajo_cfg.get("city") or "").strip() or computrabajo_city(location, country)
        queries = [
            str(term).strip() for term in (computrabajo_cfg.get("queries") or []) if str(term).strip()
        ]
        if not queries:
            queries = [
                str(term).strip() for term in (local_titles or []) if str(term).strip()
            ] or list(titles)
        try:
            max_searches = int(computrabajo_cfg.get("max_searches", 6))
        except (TypeError, ValueError):
            max_searches = 6
        if max_searches > 0:
            queries = queries[:max_searches]
        # The posting-page budget is per sweep, not per query. Eight pages per
        # query across six queries is forty-eight requests for one board, which
        # is how a default turns into a five-minute sweep.
        try:
            max_details = int(computrabajo_cfg.get("max_details", 16))
        except (TypeError, ValueError):
            max_details = 16
        detail_pages = bool(computrabajo_cfg.get("detail_pages", True))
        remaining_details = max(0, max_details)
        for title in queries:
            allowance = remaining_details if detail_pages else 0
            try:
                jobs = fetch_computrabajo(
                    title,
                    country,
                    city,
                    titles=titles,
                    detail_pages=detail_pages,
                    max_details=allowance,
                )
            except Exception as e:
                log.debug("Computrabajo search %r failed: %s", title, e)
                _report_board(report, f"computrabajo:{title}", e)
                continue
            _add_source_jobs(jobs, all_jobs, counts, titles, remote_only, include_hybrid, min_salary, target_currency)
            # A body counts against the budget only once it arrived, so a board
            # that answers with cards alone never eats the allowance.
            remaining_details = max(
                0, remaining_details - sum(1 for job in jobs if job.get("description"))
            )
            if _REQUEST_DELAY:
                time.sleep(_REQUEST_DELAY)

    # Locale boards serve one national market each, and they are off until a
    # profile names one: a Singapore profile should not pay for German requests,
    # and a German profile should not read Singapore. The country gate decides
    # which board can answer at all; the log names the board a market has, so a
    # user learns it exists without reading this file. A state board carries a
    # second gate: Jobs WA answers for Western Australia, and a Sydney profile
    # used to read it and collect three Perth postings.
    locale_cfg = sources_config.get("locale_boards", {}) or {}
    wanted_sites = [
        str(name).strip().lower() for name in (locale_cfg.get("sites") or []) if str(name).strip()
    ]
    country_sites = [
        name for name in locale_sites_for(country) if not wanted_sites or name in wanted_sites
    ]
    available_sites = [
        name for name in country_sites if locale_serves_place(name, country, location)
    ]
    if not locale_cfg.get("enabled", False):
        if country_sites:
            log.info(
                "Locale board%s %s serve%s %s; set sources.locale_boards.enabled: true to read %s.",
                "" if len(country_sites) == 1 else "s",
                ", ".join(LOCALE_SITES[name]["label"] for name in country_sites),
                "s" if len(country_sites) == 1 else "",
                country or "this search",
                "it" if len(country_sites) == 1 else "them",
            )
    elif not country_sites:
        log.info("No locale board covers %s yet.", country or "this search")
    else:
        for name in country_sites:
            if name in available_sites:
                continue
            log.info(
                "Locale board %s covers %s only; this search is in %s, so the board is skipped.",
                LOCALE_SITES[name]["label"],
                LOCALE_SITES[name].get("market") or country,
                location or "another area",
            )
        queries = [str(term).strip() for term in (locale_cfg.get("queries") or []) if str(term).strip()]
        named_queries = bool(queries)
        if not queries:
            queries = [str(term).strip() for term in (local_titles or []) if str(term).strip()] or list(titles)
        try:
            max_searches = int(locale_cfg.get("max_searches", 6))
        except (TypeError, ValueError):
            max_searches = 6
        if max_searches > 0:
            queries = queries[:max_searches]
        try:
            max_details = int(locale_cfg.get("max_details", 8))
        except (TypeError, ValueError):
            max_details = 8
        detail_pages = bool(locale_cfg.get("detail_pages", True))
        remaining_details = max(0, max_details)
        city_hint = locale_city_hint(location)
        for site in available_sites:
            # A board that indexes one word at a time gets the word that leads
            # each title. Perth answered `sales associate` with five magistrate
            # and assistant cards, ran the phrase filter over them, and kept
            # nothing; `sales` answered with twelve cards and kept two.
            site_queries = queries
            if not named_queries and searches_head_word(site):
                site_queries = list(dict.fromkeys(term.split()[0] for term in queries if term.split()))
            # The words the profile asked in are the words that match. A German
            # profile writes `Lagerlogistik` because that is what the board
            # prints, and filtering the answer against the English canonicals
            # dropped every row it found. A board's own aliases join them, so a
            # Western Australian "Shop Supervisor" counts as sales work.
            match_titles = list(dict.fromkeys([*titles, *site_queries, *site_aliases(site)]))
            failures = 0
            for title in site_queries:
                allowance = remaining_details if detail_pages else 0
                try:
                    jobs = fetch_locale_site(
                        site,
                        title,
                        country,
                        location=city_hint,
                        titles=match_titles,
                        detail_pages=detail_pages,
                        max_details=allowance,
                    )
                except Exception as e:
                    log.debug("Locale board %r search %r failed: %s", site, title, e)
                    _report_board(report, f"locale_boards:{site}", e)
                    failures += 1
                    if failures >= 2:
                        # A board that stops answering must not spend the sweep's
                        # wall clock. Six 20-second read timeouts turned a
                        # 41-second Singapore sweep into 161 seconds, and the
                        # remaining four queries could not have answered either.
                        log.debug(
                            "Locale board %r stopped answering after %d tries; "
                            "its remaining titles are skipped.",
                            site,
                            failures,
                        )
                        break
                    continue
                failures = 0
                _add_source_jobs(
                    jobs,
                    all_jobs,
                    counts,
                    match_titles,
                    remote_only,
                    include_hybrid,
                    min_salary,
                    target_currency,
                )
                remaining_details = max(
                    0, remaining_details - sum(1 for job in jobs if job.get("description"))
                )
                if _REQUEST_DELAY:
                    time.sleep(_REQUEST_DELAY)

    if deduplicate:
        all_jobs = dedupe_jobs(all_jobs)
    return all_jobs, counts


def discover_sources(
    sources_config: Optional[Dict] = None,
    titles: Optional[List[str]] = None,
    location: str = "",
    remote_only: bool = False,
    include_hybrid: bool = True,
    min_salary: int = 0,
    platforms: Optional[Dict] = None,
    progress: Optional[Callable[[int, int, str], None]] = None,
    *,
    runtime: Optional[Dict] = None,
    deduplicate: bool = True,
    cache: Optional[ResultCache] = None,
    circuit: Optional[CircuitBreaker] = None,
    skipped: Optional[List[dict]] = None,
    salary_from_description: bool = True,
    country: str = "",
    local_titles: Optional[List[str]] = None,
    recheck_boards: bool = False,
) -> Tuple[List[Dict], Dict[str, int]]:
    """Run the native ATS readers through the orchestrator.

    ``country`` supplies the currency a salary floor is written in, so a London
    profile never compares pounds against a dollar figure. ``local_titles`` are
    the words the profile's market prints, which the Computrabajo reader asks
    for ahead of the English canonicals.
    """
    platforms = platforms or {}
    runtime = runtime or normalize_sources(
        {"sources": sources_config or {}, "platforms": platforms}
    )
    if "ats" not in runtime["enabled"]:
        return [], {}

    query = {
        "titles": list(titles or []),
        "local_titles": list(local_titles or []),
        "location": location,
        "remote_only": remote_only,
        "include_hybrid": include_hybrid,
        "min_salary": min_salary,
        "deduplicate": deduplicate,
        "country": country,
        "recheck_boards": recheck_boards,
    }
    cache = cache if cache is not None else build_cache(runtime)
    circuit = circuit or build_circuit(runtime)
    frame, skips = scrape_all_sync(
        query,
        ["ats"],
        {"ats": runtime["engines"]["ats"]},
        timeout_per_source=_timeout(runtime),
        deduplicate=deduplicate,
        cache=cache,
        circuit=circuit,
    )
    _record_skips(skipped, skips)

    jobs = dedupe_jobs(
        _frame_to_jobs(
            frame,
            location=location,
            platforms=platforms,
            remote_only=remote_only,
            include_hybrid=include_hybrid,
            min_salary=min_salary,
            salary_from_description=salary_from_description,
            currency=_registry.currency(country),
        ),
        enabled=deduplicate,
    )
    counts: Dict[str, int] = {}
    for job in jobs:
        platform = job.get("platform", "Direct")
        counts[platform] = counts.get(platform, 0) + 1
    return jobs, counts



# ---------------------------------------------------------------------------
# Optional engines
# ---------------------------------------------------------------------------


def _filter_engine_sites(
    names: List[str],
    configs: Dict[str, dict],
    country: str,
    skipped: Optional[List[dict]] = None,
) -> List[str]:
    """Drop the engine boards that cannot answer ``country``.

    JobDrop reads the same board names as JobSpy and honours the same regional
    limits. It makes one merged call per title, so a board that cannot answer
    costs a request inside that call and returns nothing. Filtering here stops
    the ask once, before the title loop, and names the board in the skip log.

    An engine that names no boards, or a search with no resolved country, keeps
    its list untouched: there is nothing to decide and reach is the priority.
    """
    kept: List[str] = []
    for name in names:
        cfg = configs[name]
        sites = cfg.get("sites")
        if not sites:
            kept.append(name)
            continue
        served = [site for site in sites if _registry.board_serves(site, country)]
        if len(served) == len(sites):
            kept.append(name)
            continue
        for site in sites:
            if site in served:
                continue
            _record_skips(
                skipped,
                [
                    {
                        "name": f"{name}:{site}",
                        "reason": (
                            f"{site} publishes only in {_registry.market_label(site)}"
                        ),
                        "count": 1,
                    }
                ],
            )
        if not served:
            continue
        cfg["sites"] = served
        kept.append(name)
    return kept


def discover_engines(
    engine_names: Optional[List[str]],
    titles: Optional[List[str]],
    location: str = "",
    remote_only: bool = False,
    include_hybrid: bool = True,
    min_salary: int = 0,
    *,
    runtime: Optional[Dict] = None,
    deduplicate: bool = True,
    cache: Optional[ResultCache] = None,
    circuit: Optional[CircuitBreaker] = None,
    progress: Optional[Callable[[int, int, str], None]] = None,
    skipped: Optional[List[dict]] = None,
    salary_from_description: bool = True,
    query_titles: Optional[List[str]] = None,
    country: str = "",
    board_counts: Optional[Dict[str, int]] = None,
    engine_board_counts: Optional[Dict[str, Dict[str, int]]] = None,
    refusals: Optional[Dict[str, int]] = None,
) -> Tuple[List[Dict], Dict[str, int]]:
    """Run the optional engines (hirehunt, openroles, jobdrop) if enabled.

    The community engines read the same query dictionary as JobSpy, and the
    Indeed-backed one needs the country route. Without it, a London user asks
    the American site and gets nothing back.
    """
    names = [name for name in (engine_names or []) if name in ADAPTERS]
    if not names or runtime is None:
        return [], {}

    configs = {name: dict(runtime["engines"].get(name) or {}) for name in names}
    # JobDrop obeys the same regional limits as JobSpy, so trim its board list
    # once rather than inside every title query.
    names = _filter_engine_sites(names, configs, country, skipped)
    if not names:
        return [], {}
    for name in names:
        sites_for_name = configs[name].get("sites") or []
        _seed_boards(board_counts, sites_for_name)
        if engine_board_counts is not None:
            _seed_boards(engine_board_counts.setdefault(name, {}), sites_for_name)
    cache = cache if cache is not None else build_cache(runtime)
    circuit = circuit or build_circuit(runtime)
    search_titles = list(titles or [])
    query_titles = list(query_titles or search_titles)
    frames = []

    route = _registry.indeed_route(country)
    currency = _registry.currency(country)

    stagger = float((runtime.get("orchestrator") or {}).get("engine_stagger_seconds", 3) or 0)
    if stagger > 0 and (runtime.get("orchestrator") or {}).get("parallel_engines", True):
        time.sleep(stagger)

    for idx, title in enumerate(query_titles or [""]):
        query = {
            "keywords": title,
            "location": location,
            "limit": 25,
            "remote_only": remote_only,
            "hours_old": 72,
            "country_indeed": route or "usa",
            # The keyed aggregators take a country segment, not a site name:
            # Adzuna runs one index per country and needs the ISO code.
            "country": country,
            "deduplicate": deduplicate,
        }
        try:
            frame, skips = scrape_all_sync(
                query,
                names,
                configs,
                timeout_per_source=_timeout(runtime),
                deduplicate=deduplicate,
                cache=cache,
                circuit=circuit,
                refusals=refusals,
            )
            frames.append(frame)
            _record_skips(skipped, skips)
        except Exception as exc:
            log.debug("Engine discovery failed for %r: %s", title, exc)
        finally:
            if progress is not None:
                progress(idx + 1, len(query_titles), f"Searching {', '.join(names)}: {title}")

    merged = pd.concat(frames, ignore_index=True) if frames else None
    _count_board_rows(board_counts, merged)
    _count_engine_board_rows(
        engine_board_counts,
        merged,
        default_engine=names[0] if len(names) == 1 else None,
    )
    jobs = dedupe_jobs(
        _frame_to_jobs(
            merged,
            location=location,
            titles=search_titles,
            remote_only=remote_only,
            include_hybrid=include_hybrid,
            min_salary=min_salary,
            filter_titles=True,
            salary_from_description=salary_from_description,
            currency=currency,
        ),
        enabled=deduplicate,
    )
    counts: Dict[str, int] = {}
    for job in jobs:
        platform = job.get("platform", "Direct")
        counts[platform] = counts.get(platform, 0) + 1
    return jobs, counts


TOP_UP_TIMEOUT_SECONDS = 30.0


def top_up_board(
    engine_name: str,
    board: str,
    titles: List[str],
    location: str = "",
    remote_only: bool = False,
    include_hybrid: bool = True,
    min_salary: int = 0,
    *,
    runtime: Dict,
    deduplicate: bool = True,
    cache: Optional[ResultCache] = None,
    circuit: Optional[CircuitBreaker] = None,
    country: str = "",
    salary_from_description: bool = True,
    limit_titles: int = 3,
    timeout_seconds: Optional[float] = None,
    refusals: Optional[Dict[str, int]] = None,
    engine_board_counts: Optional[Dict[str, Dict[str, int]]] = None,
) -> Tuple[List[Dict], Dict[str, int]]:
    """Ask one engine for one board after that board's owner returned nothing.

    Both adapters honour ``query["sites"]``, so a single-board call needs no
    config surgery. The title list is capped and the per-title timeout is
    bounded at ``TOP_UP_TIMEOUT_SECONDS`` (30 s by default) so a throttled
    sibling cannot burn the whole sweep budget.
    """
    if engine_name not in ADAPTERS or not board:
        return [], {}

    configs = {engine_name: dict(runtime["engines"].get(engine_name) or {})}
    cache = cache if cache is not None else build_cache(runtime)
    circuit = circuit or build_circuit(runtime)
    route = _registry.indeed_route(country)
    cap = (
        float(timeout_seconds)
        if timeout_seconds is not None
        else float((runtime.get("routing") or {}).get("top_up_timeout_seconds") or TOP_UP_TIMEOUT_SECONDS)
    )
    bound = min(_timeout(runtime), cap) if cap > 0 else _timeout(runtime)
    frames = []

    if engine_board_counts is not None:
        _seed_boards(engine_board_counts.setdefault(engine_name, {}), [board])

    for title in list(titles)[: max(1, int(limit_titles))]:
        query = {
            "keywords": title,
            "location": location,
            "limit": 25,
            "remote_only": remote_only,
            "hours_old": 72,
            "country_indeed": route or "usa",
            "country": country,
            "deduplicate": deduplicate,
            "sites": [board],
        }
        try:
            frame, _skips = scrape_all_sync(
                query,
                [engine_name],
                configs,
                timeout_per_source=bound,
                deduplicate=deduplicate,
                cache=cache,
                circuit=circuit,
                refusals=refusals,
            )
            frames.append(frame)
        except Exception as exc:
            log.debug(
                "Top-up for %s:%s failed for %r: %s", engine_name, board, title, exc
            )

    merged = pd.concat(frames, ignore_index=True) if frames else None
    _count_engine_board_rows(engine_board_counts, merged, default_engine=engine_name)
    jobs = dedupe_jobs(
        _frame_to_jobs(
            merged,
            location=location,
            titles=list(titles),
            remote_only=remote_only,
            include_hybrid=include_hybrid,
            min_salary=min_salary,
            filter_titles=True,
            salary_from_description=salary_from_description,
            currency=_registry.currency(country),
        ),
        enabled=deduplicate,
    )
    counts: Dict[str, int] = {}
    for job in jobs:
        platform = job.get("platform", "Direct")
        counts[platform] = counts.get(platform, 0) + 1
    return jobs, counts





