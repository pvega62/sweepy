from __future__ import annotations

import argparse
import copy
import datetime
import functools
import logging
import os
import re
import shutil
import sys
from concurrent.futures import ThreadPoolExecutor
from importlib.metadata import PackageNotFoundError
from importlib.metadata import version as _dist_version
from typing import Callable, List, Optional

# OpenBLAS reads this once at load time, so it must be set before the engine
# imports below pull in numpy through pandas.
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

from engine import countries as _registry
from engine import locales as _locales
from engine import timefmt
from engine.backfill import backfill_descriptions
from engine.config import (
    DOCS_URL,
    last_profile_path,
    load_config,
    record_last_profile,
    run_wizard,
    save_profile,
)
from engine.discovery import (
    _record_skips,
    build_cache,
    build_circuit,
    dedupe_jobs,
    discover_engines,
    discover_jobs,
    discover_sources,
    top_up_board,
)
from engine.documents import convert_to_pdf
from engine.docx import convert_docx_to_pdf
from engine.engines import install_engines, status_table
from engine.enrich import enrich_jobs, get_tracks
from engine.exporter import export_to_csv, export_to_json, export_to_png
from engine.filters import describe as describe_filters
from engine.filters import filter_jobs
from engine.handoff import console_lines as handoff_lines
from engine.handoff import search_links
from engine.harvest import harvest_from_jobs
from engine.history import SweepHistory, build_history, history_scope
from engine.locations import (
    LocationFilter,
    country_for_search,
    expand_city_radius,
    expand_radius,
    filter_by_location,
    radius_in_miles,
)
from engine.logging import (
    count_issues,
    enable_debug_logging,
    issue_summary,
    log_hint_for_user,
    recent_log_lines,
    set_console_mode,
)
from engine.pdf_builder import build_pdf
from engine.portfolio import PORTFOLIO_SUFFIXES, looks_like_url, normalize_portfolio
from engine.report import build_report, report_limit
from engine.scorer import normalize_synonyms, resume_signals, score_jobs, score_jobs_by_track
from engine.sectors import describe as describe_sectors
from engine.sectors import plan_search
from engine.sectors import thin as thin_sectors
from engine.sources._common import title_excluded
from engine.sweep_config import normalize_sources, validate_sources
from engine.tracking import carried_count, load_previous, tracking_enabled
from engine.updater import check_for_updates, update_sweepy
from engine.validator import filter_valid_jobs

log = logging.getLogger("sweepy")


def _read_version() -> str:
    version_file = os.path.join(os.path.dirname(os.path.realpath(__file__)), "VERSION")
    try:
        with open(version_file) as f:
            return f.read().strip()
    except FileNotFoundError:
        return "unknown"


VERSION = _read_version()

_DEFAULT_PROFILE_CANDIDATES = (
    "profiles/custom_profile.yaml",
    "profiles/paralegal_nyc.yaml",
    "config.sample.yaml",
)


def result_stamp(timezone_name: Optional[str] = None) -> str:
    """The ``YYYY-MM-DD-HHMMSS`` stamp Sweepy writes into report filenames."""
    return timefmt.stamp(timezone_name)


def result_stem(
    profile_stem: str,
    execution_method: str = "direct",
    timezone_name: Optional[str] = None,
    timestamp: Optional[str] = None,
) -> str:
    """Build a report stem, marking an MCP-driven run with ``mcp``.

    ``timestamp`` wins when a caller supplies one, which lets an assistant stamp a
    report with the user's own clock instead of the server's.
    """
    marker = "mcp_" if execution_method == "mcp" else ""
    stamp = timefmt.normalize_stamp(timestamp) or timefmt.stamp(timezone_name)
    return f"{profile_stem}_{marker}{stamp}"


def get_dependency_versions() -> str:
    parts = [f"Python {sys.version.split()[0]}"]
    for pkg in ("pymupdf", "reportlab"):
        try:
            parts.append(f"{pkg} {_dist_version(pkg)}")
        except PackageNotFoundError:
            parts.append(f"{pkg} MISSING")
    return " | ".join(parts)


CONSOLE_MODES = ("grouped", "verbose", "quiet")
DEFAULT_CONSOLE_MODE = "grouped"

# What the console handler shows per mode. The file handler always stays at DEBUG,
# so the log on disk is identical whichever mode a run used: verbosity only moves
# the stream, never the record.
_CONSOLE_LEVELS = {
    "grouped": logging.INFO,
    "verbose": logging.DEBUG,
    "quiet": logging.WARNING,
}


def resolve_console_mode(args=None, profile: Optional[dict] = None) -> str:
    """Pick the console mode: CLI flag beats the profile key, which beats the default."""
    if args is not None:
        if getattr(args, "quiet", False):
            return "quiet"
        if getattr(args, "verbose_sources", False):
            return "verbose"
    chosen = str(((profile or {}).get("log") or {}).get("console") or "").strip().lower()
    return chosen if chosen in CONSOLE_MODES else DEFAULT_CONSOLE_MODE


class _CalmConsoleFilter(logging.Filter):
    """Keep console output calm when the user did not ask for verbose logs."""

    def __init__(self, mode: str) -> None:
        super().__init__()
        self.mode = mode

    def filter(self, record: logging.LogRecord) -> bool:
        if self.mode == "quiet":
            return record.levelno < logging.WARNING
        if self.mode == "grouped":
            return record.levelno < logging.ERROR
        return True


def _apply_console_filter(handler: logging.Handler, mode: str) -> None:
    handler.filters = [f for f in handler.filters if not isinstance(f, _CalmConsoleFilter)]
    handler.addFilter(_CalmConsoleFilter(mode))


def _configure_logging(mode: str = DEFAULT_CONSOLE_MODE) -> Optional[logging.Handler]:
    """Attach the console handler at the level ``mode`` asks for.

    Returns the handler so a later call can raise it, because the mode depends on
    the profile, which is not loaded when the CLI starts.
    """
    root = logging.getLogger("sweepy")
    level = _CONSOLE_LEVELS.get(mode, logging.INFO)
    set_console_mode(mode)
    for handler in root.handlers:
        if isinstance(handler, logging.StreamHandler) and not isinstance(
            handler, logging.FileHandler
        ):
            handler.setLevel(level)
            _apply_console_filter(handler, mode)
            return handler
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(logging.Formatter("%(message)s"))
    handler.setLevel(level)
    _apply_console_filter(handler, mode)
    root.addHandler(handler)
    root.setLevel(logging.DEBUG)
    root.propagate = False
    return handler


def apply_console_mode(mode: str) -> None:
    """Apply a mode chosen after the profile loaded."""
    root = logging.getLogger("sweepy")
    level = _CONSOLE_LEVELS.get(mode, logging.INFO)
    set_console_mode(mode)
    for handler in root.handlers:
        if isinstance(handler, logging.StreamHandler) and not isinstance(
            handler, logging.FileHandler
        ):
            handler.setLevel(level)
            _apply_console_filter(handler, mode)
            return
    _configure_logging(mode)


def _split_list(value: Optional[str]) -> list:
    return [part.strip() for part in str(value or "").split(",") if part.strip()]


def _split_places(value: Optional[str]) -> list:
    """Split a ``--locations`` value without breaking ``New York, NY`` apart.

    Commas belong inside a place name, so this accepts ``;`` or ``|`` between
    places and treats a value with neither as one place.
    """
    text = str(value or "").strip()
    if not text:
        return []
    parts = re.split(r"[;|]", text) if re.search(r"[;|]", text) else [text]
    return [part.strip() for part in parts if part.strip()]


def _nationwide(search: dict, target_locations=None) -> bool:
    """Decide whether the sweep covers the whole country.

    An explicit ``nationwide`` in the profile wins. Otherwise the sweep is
    nationwide only when it names no place at all, which keeps every existing
    profile behaving exactly as it did before the location filter existed.
    """
    explicit = search.get("nationwide")
    if explicit is not None:
        return bool(explicit)
    return not (list(target_locations or []) or list(search.get("locations") or []))


def _portfolio_sources(
    values, track_names, default_track: str = ""
) -> list:
    """Turn ``--portfolio`` values into portfolio entries.

    A value may carry a ``TRACK=`` prefix that names the resume track it serves.
    Values without a prefix use ``--portfolio-track``, then fall back to every track.
    """
    entries = []
    track_lookup = {name.lower(): name for name in track_names if name}
    if default_track and default_track.lower() not in track_lookup:
        raise ValueError(
            f"--portfolio-track {default_track!r} matches no resume track "
            + (
                f"({', '.join(track_names)})"
                if track_names
                else "(this profile defines none)"
            )
        )
    for raw in values:
        text = str(raw or "").strip().strip('"')
        if not text:
            continue
        track = ""
        for name in track_lookup.values():
            prefix = f"{name}="
            if text.lower().startswith(prefix.lower()):
                track, text = name, text[len(prefix):].strip().strip('"')
                break
        if not text:
            raise ValueError(f"--portfolio {raw!r} names no URL or file")
        if "=" in text and not looks_like_url(text) and not os.path.exists(text):
            prefix = text.partition("=")[0]
            if re.fullmatch(r"[A-Za-z][A-Za-z0-9 _-]*", prefix or ""):
                valid = ", ".join(track_lookup.values()) or "(none)"
                raise ValueError(
                    f"--portfolio {raw!r} names track {prefix!r}, which this profile does "
                    f"not define. Valid tracks: {valid}"
                )

        if looks_like_url(text):
            entry = {"url": text}
        else:
            resolved = os.path.abspath(os.path.expanduser(text))
            if not os.path.exists(resolved):
                raise ValueError(f"--portfolio file not found: {text!r}")
            if os.path.splitext(resolved)[1].lower() not in PORTFOLIO_SUFFIXES:
                raise ValueError(
                    f"--portfolio must be a URL or one of: {', '.join(PORTFOLIO_SUFFIXES)}"
                )
            entry = {"path": resolved}

        if track or default_track:
            entry["track"] = track or default_track
        entries.append(entry)
    return entries


def _primary_location(search: dict) -> str:
    """Return the one place the query engines search.

    ``search.primary_location`` wins, then ``search.location``, then the first
    city in ``search.locations``, then the ZIP. The area filter still covers
    every named city; only the query engines need a single answer.
    """
    for key in ("primary_location", "location"):
        value = str(search.get(key) or "").strip()
        if value:
            return value
    named = [str(place).strip() for place in (search.get("locations") or []) if str(place).strip()]
    if named:
        return named[0]
    if search.get("zip"):
        return str(search["zip"])
    return ""


def _radius_request(search: dict, country: str = "") -> tuple:
    """Read the profile's radius as ``(value, unit)``.

    A profile may write ``radius_km``, ``radius_miles``, or either with an
    explicit ``radius_unit``. When the profile names no unit, the country
    decides: miles in the United States, kilometres everywhere else. Returns
    ``(0.0, "")`` when the profile asks for no radius, so the caller skips the
    whole expansion.
    """
    unit = str(search.get("radius_unit") or "").strip().lower()
    kilometres = search.get("radius_km")
    miles = search.get("radius_miles")
    try:
        if kilometres is not None:
            value = float(kilometres)
            unit = unit or "km"
        elif miles is not None:
            value = float(miles)
            unit = unit or "mi"
        else:
            return 0.0, ""
    except (TypeError, ValueError):
        return 0.0, ""
    if value <= 0:
        return 0.0, ""
    if not unit.startswith(("k", "m")):
        unit = "mi" if _registry.uses_imperial_distance(country) else "km"
    if not unit.startswith(("k", "m")):
        unit = "km"
    return value, ("km" if unit.startswith("k") else "mi")


def _set_radius(search: dict, args) -> None:
    """Store a ``--radius`` in the unit the caller asked for.

    The profile carries two keys, ``radius_miles`` and ``radius_km``, and a
    wrong pair is read wrong: ``_radius_request`` believes an explicit
    ``radius_unit`` over the key it finds. Writing ``radius_miles`` next to a
    leftover ``radius_unit: km`` therefore turned 25 miles into 25 kilometres.
    The flag keeps the profile's unit when it names none, and always writes the
    key that matches the unit it settled on.
    """
    value = float(args.radius)
    flag_unit = str(getattr(args, "radius_unit", "") or "").strip().lower()
    unit = flag_unit or str(search.get("radius_unit") or "").strip().lower()
    search.pop("radius_unit", None)
    if unit.startswith("k"):
        search.pop("radius_miles", None)
        search["radius_km"] = value
    else:
        search.pop("radius_km", None)
        search["radius_miles"] = value
    if unit:
        search["radius_unit"] = "km" if unit.startswith("k") else "mi"


def _area_targets(search: dict, country: str = "") -> tuple:
    """Resolve the places the area filter accepts: ``(places, label, expanded)``.

    A named city is a point; a ZIP and a radius describe the area around it. A
    profile that carries both asked for the area, so the radius expands and the
    named city joins the list as one more target. Reading only the city dropped
    every posting in Brooklyn, Queens, and Jersey City from a 25-mile search.

    A postal code refines the city, wherever the profile sits. The code centres
    the radius when the bundled table holds it -- the United States ships one,
    and ``tools/fetch_geo_data.py --postal <CC>`` builds any other. When the
    table is missing or does not hold the code, the radius falls back to the
    named city through the world city bundle, so a London profile is never left
    with no area at all. ``expanded`` is 0 when neither source resolves, so the
    caller can say so.
    """
    targets = [str(place) for place in (search.get("locations") or []) if str(place).strip()]
    label = ""
    expanded: list = []
    radius, unit = _radius_request(search, country)
    if radius:
        zip_code = str(search.get("zip") or "").strip()
        city = str(search.get("location") or "").strip()
        if zip_code:
            miles = radius_in_miles(radius, unit)
            expanded = expand_radius(zip_code, miles, country)
            if expanded:
                label = f"{radius:g} {unit} of {zip_code}"
        if not expanded and city:
            expanded = expand_city_radius(city, radius, unit, country)
            if expanded:
                label = f"{radius:g} {unit} of {city}"
        for place in expanded:
            if place not in targets:
                targets.append(place)
    if not targets and search.get("location"):
        targets = [str(search["location"])]
    return targets, label, len(expanded)


def _write_empty_reports(base_output_path: str, formats: list, config: dict, log_fn) -> dict:
    """Write the requested files for a sweep that found nothing.

    A run that produces no rows used to write a PDF and skip the CSV and JSON, so
    a missing file read as breakage. Every requested format now exists whatever
    the outcome: the PDF says no role matched, the CSV carries its header row, and
    the JSON carries ``[]``.
    """
    written: dict = {}
    pdf_file = f"{base_output_path}.pdf"
    if "pdf" in formats or "png" in formats:
        pages = build_report([], pdf_file, config)
        log_fn(f"  -> Building PDF: {pages} page (0 roles)")
        log_fn(f"  * PDF saved: {pdf_file}")
        written["pdf"] = os.path.realpath(pdf_file)
    if "png" in formats:
        try:
            written["png"] = export_to_png(pdf_file, base_output_path)
        except Exception as e:
            log_fn(f"  [x] Could not build PNG: {e}")
    if "csv" in formats:
        csv_file = f"{base_output_path}.csv"
        rows, cols = export_to_csv([], csv_file)
        log_fn(f"  -> Building CSV: {rows} rows, {cols} columns")
        log_fn(f"  * CSV saved: {csv_file}")
        written["csv"] = os.path.realpath(csv_file)
    if "json" in formats:
        json_file = f"{base_output_path}.json"
        export_to_json([], json_file)
        log_fn(f"  * JSON saved: {json_file}")
        written["json"] = os.path.realpath(json_file)
    return written


def _cap_queries(
    queries: list,
    search: dict,
    log_fn: Callable,
    *,
    locations: int = 1,
    extras: Optional[list] = None,
    locale: str = "",
) -> list:
    """Hold the number of titles sent to query engines inside a budget.

    Query engines cost one request per title per location, so a 23-sector
    selection would run for hours. The wider list still recognizes postings from
    the board readers, which cost one request per employer regardless of titles.

    ``max_queries`` bounds the titles and ``max_query_pairs`` bounds the product
    of titles and locations, so a profile that later searches several metros
    cannot multiply its requests past the same budget.

    ``extras`` are local titles and hand-written aliases. They get their own
    allowance (``max_locale_queries``, default 4) rather than competing with the
    profile's own titles, because appending them to the same list let the cap
    cut every one of them: a UK ``staff nurse`` was recognized and never asked.
    """
    try:
        per_location = int(search.get("max_queries", 12))
    except (TypeError, ValueError):
        per_location = 12
    try:
        pairs = int(search.get("max_query_pairs", 12))
    except (TypeError, ValueError):
        pairs = 12
    cap = per_location
    if pairs > 0:
        cap = min(cap, max(1, pairs // max(1, int(locations or 1))))
    kept = list(queries)
    if cap > 0 and len(queries) > cap:
        log_fn(
            f"  * Query budget: {cap} of {len(queries)} titles go to the search engines; "
            f"the other {len(queries) - cap} still recognize board postings."
        )
        log_fn(
            "    Raise `search.max_queries` or `search.max_query_pairs` to send more, "
            "or narrow the sector list."
        )
        kept = list(queries[:cap])

    extra_list = [str(term) for term in (extras or []) if str(term).strip()]
    if not extra_list:
        return kept
    try:
        extra_cap = int(search.get("max_locale_queries", 4))
    except (TypeError, ValueError):
        extra_cap = 4
    chosen = extra_list if extra_cap <= 0 else extra_list[:extra_cap]
    if locale:
        label = _locales.label(locale)
        log_fn(
            f"  * Locale {label} ({locale}): {len(chosen)} local title(s) join the queries — "
            f"{', '.join(chosen)}"
        )
    else:
        log_fn(
            f"  * Alias titles: {len(chosen)} custom title(s) join the queries — "
            f"{', '.join(chosen)}"
        )
    if extra_cap > 0 and len(extra_list) > extra_cap:
        log_fn(
            f"    {len(extra_list) - extra_cap} more local title(s) stay recognition-only. "
            "Raise `search.max_locale_queries` to send them."
        )
    return kept + chosen


def _locale_notice(search_country: str, planned: dict) -> list:
    """The log lines that say why a sweep asks for titles in English.

    Local titles arrive only through a sector that carries them, or a
    hand-written alias. Without one, the sweep sends an English question to a
    market that uses other words, and nothing in the log said so.
    """
    if not search_country or planned.get("extra_queries"):
        return []
    country_label = _registry.country_name(search_country) or search_country
    if _locales.needs_local_titles(search_country):
        return [
            f"  * Titles go to the boards in English: no local titles for "
            f"{country_label} ({search_country}) yet. Write the words you want "
            "with `search.title_aliases`."
        ]
    local = _locales.for_country(search_country)
    if not local:
        return []
    return [
        f"  * Titles go to the boards in English: no {_locales.label(local)} titles "
        "apply to this profile. Local words come from a sector that carries them; "
        "`search.title_aliases` writes your own."
    ]



def _apply_runtime_overrides(profile: dict, args) -> dict:
    """Fold the sweep-time flags into a loaded profile.

    ``--profile`` and ``--run`` used to drop every flag except dedupe and
    include-seen, so ``--no-cache`` and ``--timeout`` silently did nothing.
    Returns the same dict, edited in place, so the caller keeps its identity.
    """
    search = dict(profile.get("search") or {})
    changed_search = False
    # ``--titles`` and ``--location`` used to apply only to headless setup, so
    # passing them next to ``--profile`` quietly did nothing.
    if getattr(args, "titles", None):
        search["titles"] = _split_list(args.titles)
        changed_search = True
    if getattr(args, "sector", None):
        search["sectors"] = _split_list(args.sector)
        changed_search = True
    if getattr(args, "location", None):
        search["location"] = str(args.location).strip()
        changed_search = True
    if getattr(args, "locations", None):
        search["locations"] = _split_places(args.locations)
        changed_search = True
    if getattr(args, "zip", None):
        search["zip"] = str(args.zip).strip()
        changed_search = True
    if getattr(args, "radius", None):
        _set_radius(search, args)
        changed_search = True
    if getattr(args, "nationwide", None) is not None:
        search["nationwide"] = bool(args.nationwide)
        changed_search = True
    if changed_search:
        profile["search"] = search

    sources = dict(profile.get("sources") or {})
    changed_sources = False
    if getattr(args, "sources", None):
        sources["enabled"] = _split_list(args.sources)
        changed_sources = True
    if getattr(args, "jobspy_sites", None):
        sources["jobspy"] = {**(sources.get("jobspy") or {}), "sites": _split_list(args.jobspy_sites)}
        changed_sources = True
    if getattr(args, "hirehunt_sources", None):
        sources["hirehunt"] = {
            **(sources.get("hirehunt") or {}),
            "sources": _split_list(args.hirehunt_sources),
        }
        changed_sources = True
    if getattr(args, "jobdrop_sites", None):
        sources["jobdrop"] = {**(sources.get("jobdrop") or {}), "sites": _split_list(args.jobdrop_sites)}
        changed_sources = True
    if getattr(args, "openroles_companies", None):
        sources["openroles"] = {
            **(sources.get("openroles") or {}),
            "companies": _split_list(args.openroles_companies),
        }
        changed_sources = True
    if changed_sources:
        profile["sources"] = sources

    if args.timeout or args.cache_ttl is not None or getattr(args, "no_cache", False):
        orchestrator = dict(profile.get("orchestrator") or {})
        cache = dict(profile.get("cache") or {})
        if args.timeout:
            orchestrator["timeout_per_source_seconds"] = args.timeout
        if args.cache_ttl is not None:
            cache["ttl_seconds"] = args.cache_ttl
        if getattr(args, "no_cache", False):
            cache["enabled"] = False
        profile["orchestrator"] = orchestrator
        profile["cache"] = cache

    history_days = getattr(args, "history_days", None)
    no_history = getattr(args, "no_history", False)
    if history_days is not None or no_history:
        history = dict(profile.get("history") or {})
        if history_days is not None:
            history["retention_days"] = max(0, history_days)
        if no_history:
            history["enabled"] = False
        profile["history"] = history

    if getattr(args, "quiet", False):
        profile.setdefault("log", {})["console"] = "quiet"
    elif getattr(args, "verbose_sources", False):
        profile.setdefault("log", {})["console"] = "verbose"
    return profile


def _setup_headless(args) -> None:
    """Build or update a profile from flags without opening the wizard."""
    base: dict = {}
    if args.profile and os.path.exists(args.profile):
        base = load_config(args.profile)

    search = dict(base.get("search") or {})
    resume = dict(base.get("resume") or {})

    name = args.name or base.get("name")
    sector_codes = _split_list(getattr(args, "sector", None))
    titles = _split_list(args.titles) or list(search.get("titles") or [])
    location = args.location or search.get("location")
    resume_path = args.resume or resume.get("path")
    area_flags = bool(getattr(args, "locations", None) or getattr(args, "zip", None))

    missing = [
        label
        for label, value in (
            ("--name", name),
            ("--titles or --sector", titles or sector_codes),
            ("--location", location or area_flags),
            ("--resume", resume_path),
        )
        if not value
    ]
    if missing:
        raise ValueError(
            "Non-interactive setup needs " + ", ".join(missing) + " (or an existing --profile)"
        )

    profile = copy.deepcopy(base)
    profile["name"] = name
    search.update({"location": location or ""})
    if sector_codes:
        # A sector fills the title list on its own. Drop an inherited title list
        # so the setup does not silently search both.
        search["sectors"] = sector_codes
        if not _split_list(args.titles):
            search.pop("titles", None)
    elif titles:
        search["titles"] = titles
    if getattr(args, "locations", None):
        search["locations"] = _split_places(args.locations)
    if getattr(args, "zip", None):
        search["zip"] = str(args.zip).strip()
    if getattr(args, "radius", None):
        _set_radius(search, args)
    if getattr(args, "nationwide", None) is not None:
        search["nationwide"] = bool(args.nationwide)
    profile["search"] = search
    resume["path"] = resume_path
    profile["resume"] = resume

    sources = dict(profile.get("sources") or {})
    if not base:
        sources.setdefault("seed_lists", {"enabled": False})
    if args.sources:
        sources["enabled"] = _split_list(args.sources)
    if args.jobspy_sites:
        sources["jobspy"] = {**(sources.get("jobspy") or {}), "sites": _split_list(args.jobspy_sites)}
    if args.hirehunt_sources:
        sources["hirehunt"] = {
            **(sources.get("hirehunt") or {}),
            "sources": _split_list(args.hirehunt_sources),
        }
    if args.jobdrop_sites:
        sources["jobdrop"] = {**(sources.get("jobdrop") or {}), "sites": _split_list(args.jobdrop_sites)}
    if args.openroles_companies is not None:
        # An explicit empty value says "no companies", which cannot run. A flag
        # left off says nothing, so the curated seed list fills in.
        companies = _split_list(args.openroles_companies)
        if not companies:
            raise ValueError(
                "openroles.companies must list at least one company slug, "
                "such as figma, stripe, or notion"
            )
        sources["openroles"] = {
            **(sources.get("openroles") or {}),
            "companies": companies,
        }
    if sources:
        profile["sources"] = sources

    requested_engines = sources.get("enabled") or []
    if isinstance(requested_engines, str):
        requested_engines = [part.strip().lower() for part in requested_engines.split(",")]
    openroles_requested = (
        "openroles" in {str(name).strip().lower() for name in requested_engines}
        or (sources.get("openroles") or {}).get("enabled") is True
    )
    preview = normalize_sources(profile)
    openroles_companies = preview["engines"]["openroles"].get("companies") or []
    seed_lists_enabled = preview["engines"]["ats"]["sources"]["seed_lists"]["enabled"]
    if openroles_requested and not openroles_companies and not seed_lists_enabled:
        raise ValueError(
            "OpenRoles needs company slugs. Pass --openroles-companies or configure "
            "sources.seed_lists.enabled: true to use the curated list."
        )

    if args.timeout or args.cache_ttl is not None or args.no_cache:
        orchestrator = dict(profile.get("orchestrator") or {})
        cache = dict(profile.get("cache") or {})
        if args.timeout:
            orchestrator["timeout_per_source_seconds"] = args.timeout
        if args.cache_ttl is not None:
            cache["ttl_seconds"] = args.cache_ttl
        if args.no_cache:
            cache["enabled"] = False
        profile["orchestrator"] = orchestrator
        profile["cache"] = cache

    history_days = getattr(args, "history_days", None)
    no_history = getattr(args, "no_history", False)
    if history_days is not None or no_history:
        history = dict(profile.get("history") or {})
        if history_days is not None:
            history["retention_days"] = max(0, history_days)
        if no_history:
            history["enabled"] = False
        profile["history"] = history

    job_tracking = getattr(args, "job_tracking", None)
    if job_tracking is not None:
        export = dict(profile.get("export") or {})
        export.setdefault("format", "pdf,csv")
        export.setdefault("output_dir", "results")
        export["tracking"] = job_tracking
        profile["export"] = export

    portfolio_values = getattr(args, "portfolio", None) or []
    if portfolio_values:
        track_names = [
            str(track.get("name") or "")
            for track in (profile.get("resume") or {}).get("tracks") or []
            if str(track.get("name") or "").strip()
        ]
        sources = _portfolio_sources(
            portfolio_values,
            track_names,
            str(getattr(args, "portfolio_track", "") or "").strip(),
        )
        block = normalize_portfolio({"sources": sources}, track_names)
        profile["portfolio"] = block
        print(f"Portfolio: {len(block['sources'])} source(s)")

    runtime = normalize_sources(profile)
    errors = validate_sources(
        {engine: runtime["engines"][engine] for engine in runtime["enabled"]},
        check_installed=True,
    )
    if errors:
        raise ValueError("; ".join(errors))

    target = args.profile if args.profile else None
    save_profile(profile, target)
    print(f"Engines: {', '.join(runtime['enabled']) or '(none)'}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Sweepy - Automated Job Board Aggregator")
    parser.add_argument("--run", action="store_true", help="Run a sweep with the last saved profile")
    parser.add_argument("--version", action="store_true", help="Show engine version and dependencies")
    parser.add_argument("--setup", action="store_true", help="Run the interactive configuration wizard")
    parser.add_argument("--profile", type=str, help="Path to the YAML profile configuration to use")
    parser.add_argument("--docx", type=str, metavar="PATH", help="Convert a DOCX file to PDF and exit")
    parser.add_argument(
        "--convert",
        type=str,
        metavar="PATH",
        help="Convert a document to PDF beside the original file and exit",
    )
    parser.add_argument("--debug", action="store_true", help="Enable debug logging (saved under logs/)")
    parser.add_argument("--log-dir", type=str, metavar="DIR", help="Directory for debug logs (default: logs/)")
    parser.add_argument("--logs", action="store_true", help="Show the most recent debug log entries")
    parser.add_argument("--update", action="store_true", help="Pull the latest Sweepy code and reinstall dependencies")
    parser.add_argument("--check-update", action="store_true", help="Report whether a newer Sweepy version exists")
    parser.add_argument(
        "--check-keys",
        action="store_true",
        help="Show which keyed services have an environment variable set",
    )
    parser.add_argument(
        "--live",
        action="store_true",
        help="With --check-keys, ask every ready service for three rows to prove the key works",
    )
    parser.add_argument(
        "--list-engines",
        action="store_true",
        help="Show every job engine, what it scrapes, and whether it is installed",
    )
    parser.add_argument(
        "--install-engines",
        nargs="?",
        const="all",
        metavar="NAMES",
        help="Download optional engines: 'all' or a comma-separated list",
    )
    parser.add_argument(
        "--allow-engine-conflicts",
        action="store_true",
        help="Install an engine whose metadata conflicts, skipping the conflicting pin",
    )
    parser.add_argument(
        "--sources",
        metavar="NAMES",
        help="Enable these engines for a headless setup (comma-separated)",
    )
    parser.add_argument("--jobspy-sites", metavar="SITES", help="JobSpy boards for a headless setup")
    parser.add_argument("--hirehunt-sources", metavar="SOURCES", help="HireHunt sources for a headless setup")
    parser.add_argument("--jobdrop-sites", metavar="SITES", help="jobdrop boards for a headless setup")
    parser.add_argument(
        "--openroles-companies",
        metavar="SLUGS",
        help="Company slugs for openroles, comma-separated",
    )
    parser.add_argument("--timeout", type=int, metavar="SECONDS", help="Per-source timeout in seconds")
    parser.add_argument("--cache-ttl", type=int, metavar="SECONDS", help="Cache lifetime in seconds")
    parser.add_argument("--no-cache", action="store_true", help="Disable the discovery cache")
    parser.add_argument(
        "--no-dedupe",
        action="store_true",
        help="Keep duplicate postings from separate boards for this sweep",
    )
    parser.add_argument(
        "--no-backfill",
        action="store_true",
        help="Skip fetching posting text for the top roles that arrived without one",
    )
    parser.add_argument(
        "--include-seen",
        action="store_true",
        help="Report postings seen in an earlier sweep too",
    )
    parser.add_argument(
        "--include-dead",
        action="store_true",
        help="Re-check postings confirmed dead in the last day",
    )
    parser.add_argument(
        "--reset-history",
        action="store_true",
        help="Forget the postings already reported for this profile",
    )
    parser.add_argument(
        "--history-days",
        type=int,
        metavar="DAYS",
        help="Days before a reported posting can appear again (headless setup)",
    )
    parser.add_argument(
        "--no-history",
        action="store_true",
        help="Report every posting on every run (headless setup)",
    )
    parser.add_argument(
        "--job-tracking",
        action=argparse.BooleanOptionalAction,
        default=None,
        help="Add job-tracking columns to the CSV and carry earlier values forward (headless setup)",
    )
    parser.add_argument(
        "--non-interactive",
        action="store_true",
        help="Build or update a profile from flags without opening the wizard",
    )
    parser.add_argument("--name", help="Candidate name for a headless setup")
    parser.add_argument("--titles", metavar="TITLES", help="Target titles, comma-separated")
    parser.add_argument(
        "--sector",
        metavar="CODES",
        help=(
            "Sector codes to search, comma-separated (for example 53 or 53,43), or "
            "`all` for the whole catalogue"
        ),
    )
    parser.add_argument("--location", help="Target location for a headless setup")
    parser.add_argument(
        "--locations",
        metavar="PLACES",
        help="Several places to keep, comma-separated (a headless setup); overrides --location for filtering",
    )
    parser.add_argument(
        "--zip",
        metavar="ZIP",
        help="Postal code for a radius search; the US table ships, and --postal <CC> on tools/fetch_geo_data.py builds another country",
    )
    parser.add_argument(
        "--radius",
        type=float,
        metavar="DISTANCE",
        help="Radius around --zip or --location; miles in the US and kilometres elsewhere unless --radius-unit says otherwise",
    )
    parser.add_argument(
        "--radius-unit",
        choices=["mi", "km"],
        help="Unit for --radius: mi or km",
    )
    parser.add_argument(
        "--nationwide",
        action=argparse.BooleanOptionalAction,
        default=None,
        help="Ignore the location filter and keep every posting",
    )
    parser.add_argument("--resume", metavar="PATH", help="Resume path for a headless setup")
    parser.add_argument(
        "--portfolio",
        action="append",
        metavar="VALUE",
        help=(
            "Portfolio URL or local PDF, DOCX, Markdown, text, or HTML file for a headless "
            "setup. Repeat for more sources, and prefix a value with TRACK= to attach it to "
            "one resume track"
        ),
    )
    parser.add_argument(
        "--portfolio-track",
        metavar="TRACK",
        help="Resume track for --portfolio values that carry no TRACK= prefix",
    )
    parser.add_argument(
        "--discover-boards",
        action="store_true",
        help=(
            "Grow the ATS board lists from employer names in the newest result file and the "
            "Hacker News hiring thread, then exit. Writes confirmed slugs to data/sources/"
        ),
    )
    parser.add_argument(
        "--deep",
        action="store_true",
        help=(
            "With --discover-boards, also walk the Internet Archive index, which names tenants "
            "directly. Paced and resumable, so it takes minutes rather than seconds"
        ),
    )
    parser.add_argument(
        "--limit",
        type=int,
        metavar="N",
        help="With --discover-boards, cap how many employer names one run probes",
    )
    parser.add_argument(
        "--platforms",
        metavar="NAMES",
        help="With --discover-boards, comma-separated platforms to check (default: all seven)",
    )
    parser.add_argument(
        "--recheck-boards",
        action="store_true",
        help="Probe boards a previous sweep recorded as not-found, ignoring the 7-day registry",
    )
    parser.add_argument(
        "-q",
        "--quiet",
        action="store_true",
        help="Show stage headers and the closing block only; per-item detail goes to the log",
    )
    parser.add_argument(
        "--verbose-sources",
        action="store_true",
        help="Show one line per source, board, and link check instead of grouped rollups",
    )
    parser.add_argument(
        "--forget-search-key",
        action="store_true",
        help="Delete the stored search-provider key from the operating system's secret store",
    )

    args = parser.parse_args()

    _configure_logging(resolve_console_mode(args))
    debug_enabled = args.debug or os.environ.get("SWEEPY_DEBUG", "").strip().lower() in ("1", "true", "yes", "on")
    if debug_enabled:
        enable_debug_logging(args.log_dir)

    if args.logs:
        _print_recent_logs(args.log_dir)
        sys.exit(0)

    if args.version:
        print(f"Sweepy v{VERSION}")
        print(get_dependency_versions())
        print("Ready to sweep.")
        sys.exit(0)

    if args.update:
        print(update_sweepy())
        sys.exit(0)

    if args.check_update:
        print(check_for_updates())
        sys.exit(0)

    if args.forget_search_key:
        from engine import secrets as _secrets

        try:
            removed = _secrets.forget_secret()
        except Exception as exc:  # noqa: BLE001 - a missing store is not a crash
            print(f"Could not reach the secret store: {exc}")
            sys.exit(1)
        print(
            "Deleted the stored search key."
            if removed
            else "No stored search key to delete."
        )
        sys.exit(0)

    if args.check_keys:
        from engine import secrets as _secrets
        from engine import site_search as _site_search
        from engine.adapters import keyed_api_adapter as _keyed

        print("Keyed services read a free key from an environment variable:")
        for line in _keyed.describe():
            print(f"  {line}")

        # A SearXNG profile keeps its base URL, not a key, so the profile is the
        # only place that can say whether the chosen provider is ready.
        settings: dict = {}
        try:
            from engine.config import last_profile_path, load_config

            remembered = last_profile_path()
            if remembered:
                settings = dict((load_config(remembered) or {}).get("site_search") or {})
        except Exception as exc:  # noqa: BLE001 - a missing profile is not an error
            log.debug("Could not read the last profile's site_search block: %s", exc)
        provider, credential = _site_search.resolve_credentials(settings)
        today = _site_search.QueryMeter().spent_today()
        state = (
            f"{today}/24 used today"
            if credential
            else "no credential; run Sweepy's Toolbox, Set up API search"
        )
        print("\nBoard-scoped search:")
        shown = (
            settings.get("base_url") if provider == "searxng" else _secrets.mask(credential)
        )
        print(f"  site_search: {provider}, {shown or 'none'}, {state}")
        if args.live:
            # A key that is set is not a key that works, and a rejected key
            # otherwise surfaces as an empty sweep. One request settles it.
            print("\nAsking each ready service for three rows:")
            ready = _keyed.available_providers()
            if not ready:
                print("  Nothing to ask; every service needs a key first.")
            for provider in ready:
                print(f"  {_keyed.probe(provider)}")
        sys.exit(0)

    if args.list_engines:
        print(status_table())
        sys.exit(0)

    if args.install_engines:
        names = _split_list(args.install_engines) or ["all"]
        try:
            results = install_engines(
                names, echo=print, allow_conflicts=args.allow_engine_conflicts
            )
        except ValueError as exc:
            print(f"Error: {exc}")
            sys.exit(1)
        failed = False
        ready = []
        for engine, result in results.items():
            if result.get("installed"):
                ready.append(engine)
                print(f"{engine}: ready")
            elif result.get("blocked"):
                failed = True
                print(f"{engine}: not installed - {result.get('detail')}")
                print("  Override with: sweepy --install-engines "
                      f"{engine} --allow-engine-conflicts")
            else:
                failed = True
                print(f"{engine}: install failed - {result.get('detail')}")
                if result.get("command"):
                    print(f"  Retry with: {result['command']}")
        if ready:
            print("")
            print("Add an engine to a profile:")
            print("  sweepy                                  # Sweepy's Toolbox > Manage job engines")
            print(f"  sweepy --setup --non-interactive --profile FILE --sources {','.join(ready)}")
        sys.exit(1 if failed else 0)

    if args.convert:
        _print_banner()
        _convert_document(args.convert)
        sys.exit(0)

    if args.discover_boards:
        _print_banner()
        _run_board_discovery(args)
        sys.exit(0)

    if args.docx:
        _print_banner()
        _convert_docx(args.docx)
        sys.exit(0)

    if args.setup:
        if args.sources or args.non_interactive:
            try:
                _setup_headless(args)
            except (FileNotFoundError, ValueError) as exc:
                print(f"Error: {exc}")
                sys.exit(1)
        else:
            _open_wizard(args.profile)
        sys.exit(0)

    if args.reset_history and not (args.run or args.profile):
        _print_banner()
        _clear_history(None)
        sys.exit(0)

    if args.run or args.profile:
        _print_banner()
        _run_from_cli(
            args.profile,
            use_last=args.run,
            deduplicate=not args.no_dedupe,
            backfill=not args.no_backfill,
            include_seen=args.include_seen,
            include_dead=args.include_dead,
            recheck_boards=args.recheck_boards,
            reset_history=args.reset_history,
            args=args,
        )
        sys.exit(0)

    _open_wizard(None)
    sys.exit(0)


def _print_banner() -> None:
    print("================================================================================")
    print(f"Sweepy v{VERSION}")


def _default_profile_path() -> Optional[str]:
    """Return the last saved profile, then the first conventional profile on disk."""
    saved = last_profile_path()
    if saved:
        return saved
    for candidate in _DEFAULT_PROFILE_CANDIDATES:
        if os.path.exists(candidate):
            return candidate
    return None


def _run_wizard_sweep(profile_data: dict, profile_path: Optional[str]) -> None:
    """Run the pipeline from the menu and keep the menu alive when the sweep fails."""
    try:
        run_sweep_pipeline(
            profile_dict=profile_data,
            profile_path=profile_path,
            execution_method="wizard",
        )
    except (FileNotFoundError, ValueError, RuntimeError) as exc:
        print(f"Error: {exc}")
        return
    if profile_path:
        record_last_profile(profile_path)


def _open_wizard(profile_path: Optional[str]) -> None:
    """Open the wizard's main menu, which can also run a sweep in place."""
    saved_path = run_wizard(profile_path, run_sweep=_run_wizard_sweep)
    if not saved_path:
        return
    print("\nTo run your sweep with this profile, execute:")
    print("  python swee.py --run")
    print(f"  (or: python swee.py --profile {saved_path})")


def _history_for_profile(profile_path: str):
    """Return the history store and scope for a saved profile."""
    config = load_config(profile_path)
    runtime = normalize_sources(config)
    cfg = runtime.get("history") or {}
    store = SweepHistory(
        path=cfg.get("path"),
        retention_days=cfg.get("retention_days", 4),
        match=cfg.get("match", "url+role"),
    )
    scope = history_scope(os.path.splitext(os.path.basename(profile_path))[0])
    return store, scope


def _clear_history(profile_path: Optional[str]) -> None:
    """Delete the remembered postings for one profile."""
    if not profile_path:
        profile_path = _default_profile_path()
    if not profile_path:
        print("Error: no saved profile found. Create one with: python swee.py --setup")
        return
    try:
        store, scope = _history_for_profile(profile_path)
    except (FileNotFoundError, ValueError) as exc:
        print(f"Error: {exc}")
        return
    deleted = store.clear(scope)
    print(f"Cleared {deleted} remembered posting(s) for {scope}.")


def _run_from_cli(
    profile_path: Optional[str],
    *,
    use_last: bool,
    deduplicate: bool = True,
    backfill: bool = True,
    include_seen: bool = False,
    include_dead: bool = False,
    recheck_boards: bool = False,
    reset_history: bool = False,
    args=None,
) -> None:
    """Run the sweep pipeline, resolving the last saved profile when ``--run`` is set."""
    if not profile_path and use_last:
        profile_path = _default_profile_path()
        if not profile_path:
            print("Error: no saved profile found. Create one with: python swee.py --setup")
            print(f"Docs: {DOCS_URL}")
            sys.exit(1)
        print(f"Using the last saved profile: {profile_path}")

    if reset_history and profile_path:
        _clear_history(profile_path)

    # Load once so the sweep-time flags can be folded in; the stem still points
    # at the file so history and output names match a plain `--run`. A missing
    # file stays the pipeline's error to raise, as it was before.
    config = None
    if profile_path and os.path.exists(profile_path):
        config = load_config(profile_path)
        if args is not None:
            config = _apply_runtime_overrides(config, args)

    try:
        run_sweep_pipeline(
            profile_path=profile_path,
            profile_dict=config,
            deduplicate=deduplicate,
            backfill=backfill,
            include_seen=include_seen,
            include_dead=include_dead,
            recheck_boards=recheck_boards,
            execution_method="cli",
        )
    except FileNotFoundError as e:
        print(f"Error: {e}")
        if not profile_path:
            print("Please run: python swee.py --setup")
        sys.exit(1)

    if profile_path:
        record_last_profile(profile_path)


def _run_board_discovery(args=None) -> None:
    """Grow the ATS board lists from employers the sweep already sees.

    No ATS publishes a tenant directory, so a job seeker cannot be expected to
    name the employer before the sweep runs. This reads the employer names already
    on disk and in the monthly Hacker News hiring thread, and with ``--deep`` walks
    the Internet Archive index, which names tenants directly. Only a board that
    answers with a live posting reaches a seed file.
    """
    from engine.board_discovery import ACTIVE_PLATFORMS, run_discovery

    platforms = ACTIVE_PLATFORMS
    if args is not None and getattr(args, "platforms", None):
        wanted = [
            part.strip().lower()
            for part in str(args.platforms).replace(";", ",").split(",")
            if part.strip()
        ]
        unknown = [name for name in wanted if name not in ACTIVE_PLATFORMS]
        if unknown:
            print(f"Error: unknown platform(s): {', '.join(unknown)}")
            print(f"Choose from: {', '.join(ACTIVE_PLATFORMS)}")
            return
        platforms = tuple(wanted) or ACTIVE_PLATFORMS

    limit = None
    if args is not None and getattr(args, "limit", None):
        limit = max(1, int(args.limit))

    deep = bool(getattr(args, "deep", False)) if args is not None else False

    print("Discovering ATS boards (no seed file needed):")
    if deep:
        print("  * Deep mode: walking the Internet Archive index, which takes minutes")
    try:
        summary = run_discovery(
            platforms=platforms,
            hn_limit=limit or 150,
            results_limit=limit or 150,
            customers_limit=limit or 200,
            max_companies=limit or None,
            deep=deep,
            emit=lambda line: print(line),
        )
    except Exception as exc:  # noqa: BLE001 - a discovery run must explain itself, not traceback
        print(f"  [x] Discovery failed: {exc}")
        return

    added = summary.get("added") or {}
    if added:
        total = sum(int(value) for value in added.values())
        print(f"  * Added {total} board(s). The next sweep reads them natively.")
    print("")
    print("Re-run discovery any time; it never removes a board.")


def _print_recent_logs(log_dir: Optional[str]) -> None:
    lines = recent_log_lines(log_dir, lines=50)
    if not lines:
        print("No debug logs found. Run Sweepy with --debug to enable logging.")
        return
    print("".join(lines), end="")


def _convert_document(source_path: str) -> None:
    """Convert a supported document to PDF beside its source, with no prompts."""
    source = os.path.realpath(os.path.expanduser(source_path.strip().strip('"')))
    try:
        out_path = convert_to_pdf(source)
    except (FileNotFoundError, ValueError, RuntimeError) as exc:
        print(f"Error: {exc}")
        sys.exit(1)
    if os.path.realpath(out_path) == source:
        print(f"This file is already a PDF: {out_path}")
        return
    print(f"PDF saved: {out_path}")


def _convert_docx(docx_path: str) -> None:
    target = input("Where should the PDF go? (leave blank to save next to the DOCX): ").strip()
    try:
        out_path = convert_docx_to_pdf(docx_path, target or None)
    except (FileNotFoundError, ValueError, RuntimeError) as exc:
        print(f"Error: {exc}")
        sys.exit(1)
    print(f"PDF saved: {out_path}")


def _project_role(role: dict) -> dict:
    return {
        "title": role.get("title"),
        "company": role.get("company"),
        "location": role.get("location"),
        "match_score": role.get("match_score"),
        "url": role.get("url"),
        "playbook": role.get("playbook", ""),
    }


def _copy_to_destinations(files: list, destinations: list, label: str, log_fn: Callable) -> None:
    for dest in destinations:
        try:
            dest_dir = os.path.expanduser(dest)
            os.makedirs(dest_dir, exist_ok=True)
            for path in files:
                shutil.copyfile(path, os.path.join(dest_dir, os.path.basename(path)))
            log_fn(f"  * {label} copied to: {dest_dir}")
        except Exception as e:
            log_fn(f"  [x] Could not copy {label} to {dest!r}: {e}")


_FOOTER_RULE = "-" * 80

_SKIP_REASONS = {
    "circuit_open": "circuit open after earlier failures; retried next sweep",
    "timeout": "timed out",
    "unknown source": "not a known engine",
}


def _describe_skip(entry: dict) -> str:
    """Translate a machine skip reason into the sentence the user reads."""
    reason = str(entry.get("reason") or "failed")
    return _SKIP_REASONS.get(reason, reason)


def _group_skips(skipped_sources: List[dict], names_cap: int = 4) -> List[str]:
    """Collapse one line per board into one line per engine and reason.

    A sweep that probes 620 Greenhouse slugs produces 120 identical failures, and
    printing each one buries the five lines that matter. Grouping by engine and
    reason keeps the coverage honest at a fraction of the noise.
    """
    groups: dict = {}
    for entry in skipped_sources:
        if entry.get("kind") == "area":
            continue
        name = str(entry.get("name") or "unknown")
        engine, _, board = name.partition(":")
        key = (engine or name, _describe_skip(entry))
        bucket = groups.setdefault(key, {"boards": [], "count": 0})
        hits = int(entry.get("count", 1) or 1)
        bucket["count"] += hits
        if board:
            bucket["boards"].append(board)

    lines = []
    for (engine, reason), bucket in sorted(groups.items(), key=lambda kv: (-kv[1]["count"], kv[0])):
        total = bucket["count"]
        boards = bucket["boards"]
        if len(boards) < 2:
            times = f" x{total}" if total > 1 else ""
            lines.append(f"{engine}: {reason}{times}")
            continue
        shown = ", ".join(boards[:names_cap])
        more = f" (+{len(boards) - names_cap} more)" if len(boards) > names_cap else ""
        if boards:
            lines.append(f"{engine}: {len(boards)} board(s) {reason} — {shown}{more}")
        else:
            lines.append(f"{engine}: {total} attempt(s) {reason}")
    return lines


def _print_sweep_footer(result: dict, log_fn: Callable) -> list:
    """Close the sweep with what needs action and where the detail lives."""
    notes = []
    dead = result.get("removed") or []
    if dead:
        shown = ", ".join(str(job.get("url", "?")) for job in dead[:3])
        more = f" (+{len(dead) - 3} more)" if len(dead) > 3 else ""
        notes.append(f"{len(dead)} new posting(s) had dead links: {shown}{more}")
    gaps = [
        entry for entry in (result.get("skipped_sources") or [])
        if entry.get("kind") != "area"
    ]
    if gaps:
        shown = ", ".join(str(entry.get("name", "unknown")) for entry in gaps[:5])
        more = f" (+{len(gaps) - 5} more)" if len(gaps) > 5 else ""
        notes.append(f"{len(gaps)} source(s) returned nothing: {shown}{more}")
    seen = result.get("previously_seen_count") or 0
    if seen and not result.get("active_count"):
        notes.append(f"{seen} postings came from earlier sweeps; --include-seen shows them")
    summary = issue_summary()
    if summary:
        notes.append(summary)
    if not notes and not result.get("active_count"):
        notes.append("No postings matched; widen the radius, titles, or location.")

    log_fn("")
    log_fn(_FOOTER_RULE)
    if notes:
        log_fn("Things to know:")
        for note in notes:
            log_fn(f"  - {note}")
    else:
        log_fn("Nothing needs your attention.")
    log_fn(log_hint_for_user())
    log_fn(_FOOTER_RULE)
    return notes


def _finish(result: dict, log_fn: Callable) -> dict:
    """Attach the closing block and its structured twin to a result dict."""
    result["notes"] = _print_sweep_footer(result, log_fn)
    result["log_hint"] = log_hint_for_user()
    return result


def _counts_issues(fn: Callable) -> Callable:
    """Tally WARNING and ERROR records for the sweep running in this thread."""

    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        with count_issues():
            return fn(*args, **kwargs)

    return wrapper


def _top_up_short_boards(
    jobs: List[dict],
    counts: dict,
    board_counts: dict,
    runtime: dict,
    *,
    titles: List[str],
    query_titles: List[str],
    location: str,
    remote_only: bool,
    include_hybrid: bool,
    min_salary: int,
    country: str,
    cache,
    circuit,
    deduplicate: bool,
    salary_from_description: bool,
    log_fn: Callable,
    limit_titles: int = 3,
    throttled=None,
    refused_pairs=None,
    refusals: Optional[dict] = None,
    engine_board_counts: Optional[dict] = None,
):
    """Give a routed board one call on the sibling engine when its owner fails.

    Routing gives each shared board one owner, which is what removes the duplicate
    requests. The cost is that a throttled owner drops the board from the report:
    LinkedIn answered JobSpy with 429 on every title of the 12-08 run. This pass
    reads the per-board row counts and the throttle log, and where an owner came
    back empty or refused it asks the sibling for that board alone. A board that
    answered cleanly pays nothing.

    The top-up is capped at ``limit_titles`` calls because a silent board costs one
    call per title, and the sweep orders titles by query value.
    """
    from engine.countries import board_serves
    from engine.routing import top_up_plan

    routing_cfg = runtime.get("routing") or {}
    before = routing_cfg.get("before") or {}
    owners = routing_cfg.get("owners") or None
    jobspy_sites = before.get("jobspy") or runtime["engines"].get("jobspy", {}).get("sites") or []
    jobdrop_sites = before.get("jobdrop") or runtime["engines"].get("jobdrop", {}).get("sites") or []
    plan = top_up_plan(
        board_counts,
        jobspy_sites=jobspy_sites,
        jobdrop_sites=jobdrop_sites,
        enabled=runtime.get("enabled") or [],
        serves=lambda board: board_serves(board, country),
        throttled=throttled,
        refused_pairs=refused_pairs,
        owners=owners,
    )
    for board, engine in plan:
        extra_jobs, extra_counts = top_up_board(
            engine,
            board,
            query_titles or titles,
            location,
            remote_only,
            include_hybrid,
            min_salary,
            runtime=runtime,
            deduplicate=deduplicate,
            cache=cache,
            circuit=circuit,
            country=country,
            salary_from_description=salary_from_description,
            limit_titles=limit_titles,
            refusals=refusals,
            engine_board_counts=engine_board_counts,
        )
        log_fn(
            f"  * {board}: {engine} topped up {len(extra_jobs)} posting(s) "
            f"over {min(len(query_titles or titles), limit_titles)} title(s) "
            "after the owner returned none"
        )
        if not extra_jobs:
            continue
        jobs.extend(extra_jobs)
        for name, amount in extra_counts.items():
            counts[name] = counts.get(name, 0) + amount
    return jobs, counts


@_counts_issues
def run_sweep_pipeline(
    profile_path: Optional[str] = None,
    profile_dict: Optional[dict] = None,
    *,
    verbose: bool = True,
    progress: Optional[Callable[[int, int, str], None]] = None,
    include_roles: bool = False,
    deduplicate: bool = True,
    backfill: bool = True,
    include_seen: bool = False,
    include_dead: bool = False,
    recheck_boards: bool = False,
    execution_method: str = "direct",
    timestamp: Optional[str] = None,
) -> dict:
    """
    Executes the Sweepy 5-stage pipeline.
    Accepts either a path to a profile YAML or a pre-loaded/in-memory configuration dictionary.
    ``timestamp`` overrides the filename stamp, and ``export.timezone`` sets the clock behind
    it. Returns a dictionary summarizing the sweep results, output paths, and top roles.
    """
    log_fn = log.info if verbose else (lambda *_: None)

    def _progress(step: int, total: int, label: str) -> None:
        if progress is not None:
            progress(step, total, label)

    if profile_dict is not None:
        config = profile_dict
        if profile_path:
            # An in-memory edit still belongs to the file it came from, so its
            # history bucket matches a later `sweepy --run` of that profile.
            profile_stem = os.path.splitext(os.path.basename(profile_path))[0]
        else:
            profile_stem = re.sub(
                r'[^a-zA-Z0-9]+', '_', config.get("name", "profile")
            ).strip('_').lower()
    else:
        if not profile_path:
            profile_path = _default_profile_path()
            if not profile_path:
                raise FileNotFoundError("No profile provided and default configuration not found.")
            if profile_path == "config.sample.yaml":
                log_fn("Notice: No profile specified. Using config.sample.yaml by default.")

        config = load_config(profile_path)
        profile_stem = os.path.splitext(os.path.basename(profile_path))[0]

    debug_enabled = os.environ.get("SWEEPY_DEBUG", "").strip().lower() in ("1", "true", "yes", "on")
    if config.get("debug") or debug_enabled:
        enable_debug_logging()

    # The profile is loaded now, so the console mode it asks for can take effect.
    apply_console_mode(resolve_console_mode(profile=config))

    name = config.get("name", "Job Seeker")
    search = config.get("search", {})
    location = search.get("location", "")

    # Query engines cost one request per title per location, so they get one
    # metro and the board readers carry the rest of the area. A profile that
    # names only `locations` still needs a query location, or JobSpy searches
    # the whole country and the area filter throws most of it away.
    named_places = [str(place).strip() for place in (search.get("locations") or []) if str(place).strip()]
    location = _primary_location(search)

    # The country routes the query engines, and a profile that names one wins
    # over the inference. Without this a London sweep asks the American Indeed
    # site and comes back with nothing.
    search_country = country_for_search(location, search.get("country"))

    # A sector selection, or a manual alias map, decides which titles count as a
    # match. Resolve both here so everything downstream sees plain lists. Local
    # titles arrive in the same call, scoped to the profile's own canonicals.
    planned = plan_search(search)
    titles = planned["titles"]
    query_titles = _cap_queries(
        planned["queries"],
        search,
        log_fn,
        extras=planned.get("extra_queries") or (),
        locale=planned.get("locale") or "",
    )
    exclude_titles = planned["exclude_titles"]
    sector_labels = planned["sectors"]
    if not titles:
        raise ValueError("No search titles. Set search.titles, or search.sectors such as [\"53\"].")

    remote_only = search.get("remote_only", False)
    include_hybrid = search.get("include_hybrid", True)
    min_salary = search.get("min_salary", 0)
    salary_from_description = bool(search.get("salary_from_description", True))
    # A sector's match list is already wide, so filtering on it is safe and is
    # what keeps a board's whole catalog out of the report.
    filter_titles = bool(search.get("filter_titles", bool(sector_labels)))

    resume = config.get("resume", {})
    resume_path = resume.get("path", "")
    must_have_skills = resume.get("must_have_skills", [])
    keywords_weight = resume.get("keywords_weight", 1.0)
    synonyms = normalize_synonyms(resume.get("synonyms"))

    platforms = config.get("platforms", {
        "greenhouse": True,
        "ashby": True,
        "lever": True,
        "workable": True,
        "aggregators": False,
    })

    sources = config.get("sources", {}) or {}
    # A sector selection narrows the SmartRecruiters seed list, whose bundled
    # employers are hourly-workforce companies: a technical-writing profile read
    # 14,000 of their postings for 2 matches. The codes travel as a config value
    # so an explicit `sources.smartrecruiters.slugs` still wins.
    sector_codes = [
        str(label.get("code") or "").strip()
        for label in sector_labels
        if str(label.get("code") or "").strip()
    ]
    if sector_codes:
        sources = dict(sources)
        sr_config = dict(sources.get("smartrecruiters") or {})
        sr_config.setdefault("sectors", sector_codes)
        sources["smartrecruiters"] = sr_config
    runtime = normalize_sources(config)
    # Bodies come from the backfill pass, which fetches eight at a time over the
    # resolved posting URL. Asking the board search for them costs 500 s of a
    # 1,050 s sweep (measured 2026-12-08) and returns the same nine bodies, so
    # the search stops carrying them whenever a backfill will run. A profile
    # that turned the backfill off keeps the library's own fetch.
    if search.get("backfill", backfill) and "jobspy" in runtime["enabled"]:
        runtime["engines"]["jobspy"]["fetch_descriptions"] = False
    extra_engines = [e for e in runtime["enabled"] if e not in ("jobspy", "ats")]
    cache = build_cache(runtime)
    circuit = build_circuit(runtime)
    history = build_history(runtime)
    history_scope_key = history_scope(profile_stem)
    skipped_sources: list = []

    report = config.get("report", {}) or {}
    report_style = report.get("style", "cards")
    report_destinations = list(report.get("destinations", []) or [])

    export = config.get("export", {})
    formats = [f.strip().lower() for f in export.get("format", "pdf,csv").split(",") if f.strip()]
    output_dir = export.get("output_dir", "results")
    filename_timezone = export.get("timezone") or timefmt.DEFAULT_TIMEZONE
    # Resolve now: a typo should fail before a five-minute scrape, not after it.
    timefmt.resolve_timezone(filename_timezone)
    job_tracking = tracking_enabled(export)

    titles_display = ", ".join(query_titles) if query_titles else "All Titles"
    location_suffix = []
    if remote_only:
        location_suffix.append("remote only")
    else:
        location_suffix.append("including remote")
    if not include_hybrid:
        location_suffix.append("no hybrid")
    location_display = f"{location} ({', '.join(location_suffix)})"
    log_fn(f"Profile: {name} — {titles_display} ({location})")
    log_fn(f"Execution method: {execution_method}")
    log_fn("================================================================================")

    # [1/5] Loading profile
    _progress(1, 5, "Loading profile")
    log_fn("[1/5] Loading profile...")
    if profile_path:
        log_fn(f"  * Profile loaded: {profile_path}")
    else:
        log_fn("  * Profile loaded from in-memory configuration")
    log_fn(f"  * Search titles: {titles_display}")
    log_fn(f"  * Location: {location_display}")
    if search_country:
        route = _registry.indeed_route(search_country)
        country_label = _registry.country_name(search_country) or search_country
        route_note = f"Indeed: {route}" if route else "Indeed has no site here, so it stays out"
        log_fn(f"  * Country: {country_label} ({search_country}); {route_note}")
        for line in _locale_notice(search_country, planned):
            log_fn(line)
    else:
        # A bare city can belong to two countries, so the parser refuses to
        # guess: "London" is Britain and Ontario, "Santa Fe" is New Mexico and
        # Argentina. Refusing is right, but the fallback is the American Indeed
        # site, so say that out loud and name the one-line fix.
        log_fn(
            "  * Country: undetermined, so Indeed is asked for the United States. "
            "Write the country with the place (\"London, UK\") or set search.country."
        )
    if sector_labels:
        log_fn(f"  * Sector: {describe_sectors({'sectors': sector_labels})}")
        log_fn(
            f"    {len(query_titles)} searched, {len(titles)} recognized as a match"
            + (f", {len(exclude_titles)} excluded titles" if exclude_titles else "")
        )
        thin_here = thin_sectors({"sectors": sector_labels})
        if thin_here:
            names = ", ".join(f"{item['code']} {item['name']}" for item in thin_here)
            log_fn(f"    Thin coverage: {names} hire mostly where no board publishes a listing.")

    # [2/5] Discovering roles
    _progress(2, 5, "Discovering roles")
    log_fn("\n[2/5] Discovering roles...")
    log_fn(f"  * Cross-board duplicate checking: {'enabled' if deduplicate else 'disabled'}")
    if len(named_places) > 1:
        log_fn(
            f"  * Query engines search {location}; the area filter covers "
            f"{len(named_places)} cities"
        )
    # A ZIP-only profile still needs a query location, and Indeed accepts the
    # radius in miles, so convert a kilometre profile before handing it over.
    radius_value, radius_unit = _radius_request(search, search_country)
    distance_miles = int(round(radius_in_miles(radius_value, radius_unit))) if radius_value else None
    if distance_miles:
        distance_miles = max(1, distance_miles)
    if not location and search.get("zip"):
        location = str(search["zip"])
    # Native ATS and the optional engines hit different hosts, so overlap them.
    # Skips land in separate buckets and merge below so _record_skips never
    # races on read-modify-write.
    native_skips: list = []
    engine_skips: list = []
    # Rows each board returned from its owner. A routed board that answers zero
    # gets one top-up call from its sibling, so a throttle does not silently
    # delete a board from the report.
    board_counts: dict = {}
    engine_board_counts: dict = {}
    refusal_counts: dict = {}

    def _native_phase():
        native_jobs, native_counts = discover_jobs(
            titles, location, remote_only, include_hybrid, min_salary, platforms,
            sources_config=sources, runtime=runtime, cache=cache, circuit=circuit,
            skipped=native_skips, progress=progress, deduplicate=deduplicate,
            salary_from_description=salary_from_description, filter_titles=filter_titles,
            distance_miles=distance_miles, query_titles=query_titles,
            country=search_country,
            board_counts=board_counts,
            engine_board_counts=engine_board_counts,
            refusals=refusal_counts,
        )
        source_jobs, source_counts = discover_sources(
            sources, titles, location, remote_only, include_hybrid, min_salary,
            platforms=platforms, runtime=runtime, cache=cache, circuit=circuit,
            skipped=native_skips, progress=progress, deduplicate=deduplicate,
            salary_from_description=salary_from_description,
            country=search_country,
            local_titles=planned.get("extra_queries") or [],
            recheck_boards=recheck_boards,
        )
        for plat_name, count in source_counts.items():
            native_counts[plat_name] = native_counts.get(plat_name, 0) + count
        search_jobs, search_counts = _site_search_phase()
        for plat_name, count in search_counts.items():
            native_counts[plat_name] = native_counts.get(plat_name, 0) + count
        return native_jobs + source_jobs + search_jobs, native_counts

    def _site_search_phase():
        """Board-hosted postings from the user's own search key, if one is stored.

        This is an accelerator, never a dependency: a missing key, a refusal, or
        a malformed answer returns no rows and one log line, and the sweep
        finishes without it.
        """
        settings = config.get("site_search") or {}
        if not settings.get("enabled", True):
            return [], {}
        from engine import site_search as search_layer

        meter = search_layer.QueryMeter()
        postings, note = search_layer.run_search(
            query_titles or titles,
            cadence=str(settings.get("cadence") or search_layer.DEFAULT_CADENCE),
            rotate_days=int(settings.get("rotate_days") or 7),
            sweep_index=search_layer.next_sweep_index(profile_stem),
            queries_per_sweep=int(settings.get("queries_per_sweep") or 0),
            location=location,
            limit=int(settings.get("limit") or 20),
            cache_hours=int(settings.get("cache_hours") or search_layer.CACHE_HOURS),
            meter=meter,
            settings=settings,
        )
        meter.save()
        if not postings:
            log.debug(note)
            return [], {}
        log_fn(f"  * {note} ({meter.summary()})")
        rows = []
        for item in postings:
            url = str(item.get("url") or "").strip()
            if not url:
                continue
            rows.append(
                {
                    "id": url,
                    "platform": "Board search",
                    "url": url,
                    "title": str(item.get("title") or item.get("query_title") or ""),
                    "company": "",
                    "location": "",
                    "description": str(item.get("snippet") or ""),
                    "min_amount": 0.0,
                    "max_amount": 0.0,
                    "currency": "",
                    "needs_description": not item.get("snippet"),
                }
            )
        return rows, {"Board search": len(rows)}

    overlap = bool((runtime.get("orchestrator") or {}).get("parallel_engines", True))
    if extra_engines and overlap:
        with ThreadPoolExecutor(max_workers=2) as pool:
            native_future = pool.submit(_native_phase)
            engine_future = pool.submit(
                discover_engines,
                extra_engines, titles, location, remote_only, include_hybrid, min_salary,
                runtime=runtime, cache=cache, circuit=circuit,
                skipped=engine_skips, progress=progress, deduplicate=deduplicate,
                salary_from_description=salary_from_description,
                query_titles=query_titles,
                country=search_country,
                board_counts=board_counts,
                engine_board_counts=engine_board_counts,
                refusals=refusal_counts,
            )
            jobs, platform_counts = native_future.result()
            extra_jobs, extra_counts = engine_future.result()
    else:
        jobs, platform_counts = _native_phase()
        extra_jobs, extra_counts = (
            discover_engines(
                extra_engines, titles, location, remote_only, include_hybrid, min_salary,
                runtime=runtime, cache=cache, circuit=circuit,
                skipped=engine_skips, progress=progress, deduplicate=deduplicate,
                salary_from_description=salary_from_description,
                query_titles=query_titles,
                country=search_country,
                board_counts=board_counts,
                engine_board_counts=engine_board_counts,
                refusals=refusal_counts,
            )
            if extra_engines
            else ([], {})
        )

    _record_skips(skipped_sources, native_skips + engine_skips)
    jobs = jobs + extra_jobs
    top_up_counts: dict = {}
    if (runtime.get("routing") or {}).get("enabled"):
        # A board refused with 429 is a stated limit, not a result. It escalates
        # to the sibling even when the owner returned a few rows: measured
        # 2026-12-11, LinkedIn gave JobSpy 20 of the 333 rows the other engine
        # reached, and a zero-row rule left three roles missing from the report.
        refused_pairs = {
            str(entry.get("name"))
            for entry in skipped_sources
            if ":" in str(entry.get("name") or "")
            and "429" in str(entry.get("reason") or "")
        } | {key for key, n in refusal_counts.items() if n > 0 and ":" in str(key)}
        throttled = {pair.split(":", 1)[1] for pair in refused_pairs}
        jobs, platform_counts = _top_up_short_boards(
            jobs,
            platform_counts,
            board_counts,
            runtime,
            titles=titles,
            query_titles=query_titles or titles,
            location=location,
            remote_only=remote_only,
            include_hybrid=include_hybrid,
            min_salary=min_salary,
            country=search_country,
            cache=cache,
            circuit=circuit,
            deduplicate=deduplicate,
            salary_from_description=salary_from_description,
            log_fn=log_fn,
            throttled=throttled,
            refused_pairs=refused_pairs,
            refusals=refusal_counts,
            engine_board_counts=top_up_counts,
        )
    if engine_board_counts or top_up_counts:
        try:
            from engine.board_health import record_board_yields

            planned_n = max(1, len(query_titles or titles or [""]))
            top_up_n = max(1, min(planned_n, 3))
            yields: dict = {}
            for eng, boards in engine_board_counts.items():
                for brd, rows in (boards or {}).items():
                    yields.setdefault(brd, {})[eng] = float(rows) / planned_n
            for eng, boards in top_up_counts.items():
                for brd, rows in (boards or {}).items():
                    yields.setdefault(brd, {})[eng] = float(rows) / top_up_n
            record_board_yields(yields)
        except Exception as exc:  # noqa: BLE001 - yield history must never abort a sweep
            log.debug("Yield recording skipped: %s", exc)
    if refusal_counts:
        log.debug("Request-level 429 refusals this sweep: %s", refusal_counts)
    if config.get("harvest", True):
        try:
            harvested = harvest_from_jobs(jobs)
            if harvested:
                summary = ", ".join(f"{k} +{v}" for k, v in sorted(harvested.items()))
                log_fn(f"  * Harvested new ATS boards from result links: {summary}")
        except Exception as exc:  # noqa: BLE001 - harvesting must never abort a sweep
            log.debug("Tenant harvest skipped: %s", exc)
    # A widened match list (sector aliases) pulls in titles the sector does not
    # want. Drop those before the counts are reported so the numbers stay honest.
    if exclude_titles:
        before_exclude = len(jobs)
        jobs = [job for job in jobs if not title_excluded(job.get("title"), exclude_titles)]
        removed_excludes = before_exclude - len(jobs)
        if removed_excludes:
            log_fn(f"  * Removed {removed_excludes} postings with an excluded title")
    for plat_name, count in extra_counts.items():
        platform_counts[plat_name] = platform_counts.get(plat_name, 0) + count
    before_dedupe = len(jobs)
    jobs = dedupe_jobs(jobs, enabled=deduplicate)
    removed_duplicates = before_dedupe - len(jobs)
    if deduplicate and removed_duplicates:
        log_fn(f"  * Removed {removed_duplicates} redundant postings from other boards")

    # Location filter. Nationwide is the default: a profile that names no place
    # gets no geographic filter, so an existing run keeps its current behavior.
    # ``search.location`` is the older single-value field; it only activates the
    # filter when it parses to a real place, so "Remote" and "United States"
    # still fall through to nationwide.
    target_locations, radius_label, radius_count = _area_targets(search, search_country)
    radius_value, radius_unit = _radius_request(search, search_country)
    if radius_count:
        log_fn(f"  * {radius_label} covers {radius_count} cities")
    elif radius_value:
        # Without a warning this reads as a working 25 km search that silently
        # covers one city. Three cases land here: the city bundle is gone, the
        # named place is not in it, and the postal code's country has no table.
        log_fn("  * Radius search could not expand: no city data for this area.")
        log_fn("    Run `python tools/fetch_geo_data.py --all` once for the city bundle.")
        log_fn("    Run `--postal <CC>` for the postal code's country, then sweep again.")
        if target_locations:
            log_fn(f"    Until then the search covers {location or 'the named place'} only.")
        else:
            log_fn("    Until then the search covers the whole country.")
    loc_filter = LocationFilter(
        nationwide=_nationwide(search, target_locations),
        locations=target_locations,
        include_remote=bool(search.get("include_remote", True)),
        unknown_policy=str(search.get("unknown_location") or "keep"),
        label=radius_label,
        country=search_country or str(search.get("country") or ""),
    )
    if loc_filter.active:
        before_location = len(jobs)
        kept_by_location, dropped_by_location, unknown_locations = filter_by_location(jobs, loc_filter)
        # An empty result means the area name and the boards disagree, not that
        # no jobs exist. Hand back everything and say so rather than deliver an
        # empty report to someone looking for work.
        guard_fired = bool(before_location and not kept_by_location)
        if guard_fired:
            log_fn(
                f"  ! Location filter matched none of {before_location} postings in "
                f"{loc_filter.describe()}; showing all of them."
            )
            log_fn("    Check the spelling, or set nationwide: true to skip the filter.")
            kept_by_location = list(jobs)
            dropped_by_location = 0
            unknown_locations = 0
        jobs = kept_by_location
        # Never describe an out-of-area posting as if it were inside the area.
        if guard_fired:
            log_fn(
                f"  * Location filter: overridden, all {before_location} postings kept "
                f"because none matched {loc_filter.describe()}"
            )
        else:
            log_fn(
                f"  * Location filter: {len(jobs)} of {before_location} postings in {loc_filter.describe()}"
            )
        if unknown_locations:
            log_fn(
                f"    {unknown_locations} had no readable location and were "
                f"{'kept' if loc_filter.unknown_policy == 'keep' else 'dropped'}"
            )
        if dropped_by_location:
            skipped_sources.append({
                "name": "area",
                "reason": f"{dropped_by_location} postings outside {loc_filter.describe()}",
                "kind": "area",
            })
    else:
        reason = "nationwide" if loc_filter.nationwide else "no place named"
        log_fn(f"  * Location filter: off ({reason})")

    for plat_name, count in platform_counts.items():
        dots = "." * max(3, 25 - len(plat_name))
        log_fn(f"  -> Searching {plat_name}{dots} Found {count} postings")
    # Name every source that returned nothing, but group them: 131 lines of one
    # board each told a user less than five lines of "greenhouse: 120 boards".
    if skipped_sources:
        log_fn("  Coverage gaps (excluded from the counts above):")
        for line in _group_skips(skipped_sources):
            log_fn(f"    [x] {line}")
    log_fn(f"  * Total discovered: {len(jobs)} postings")
    discovered_total = len(jobs)
    previously_seen_count = 0
    known_dead_count = 0

    if history is not None and jobs:
        history_mode = (runtime.get("history") or {}).get("match", "url+role")
        if history.reporting and not include_seen:
            jobs, seen_jobs = history.filter_new(
                jobs, history_scope_key, match=history_mode
            )
            previously_seen_count = len(seen_jobs)
            if previously_seen_count:
                log_fn(
                    f"  * Skipped {previously_seen_count} postings reported in an earlier sweep"
                )
        if not include_dead:
            jobs, known_dead = history.filter_known_dead(
                jobs, history_scope_key, match=history_mode
            )
            known_dead_count = len(known_dead)
            if known_dead_count:
                log_fn(f"  * Skipped {known_dead_count} postings already confirmed dead")
        log_fn(f"  * New postings: {len(jobs)}")

    if not jobs:
        # The report stage still runs, so an empty sweep hands back the same set of
        # files a full one does.
        empty_base = os.path.join(
            output_dir,
            result_stem(profile_stem, execution_method, filename_timezone, timestamp),
        )
        os.makedirs(output_dir, exist_ok=True)
        empty_reports = _write_empty_reports(empty_base, formats, config, log_fn)
        if previously_seen_count:
            message = (
                f"No new postings since your last sweep ({previously_seen_count} already "
                "reported). Run with --include-seen to review them."
            )
            log_fn(message)
            return _finish({
                "status": "completed",
                "message": message,
                "discovered_count": discovered_total,
                "new_count": 0,
                "previously_seen_count": previously_seen_count,
                "history_scope": history_scope_key,
                "active_count": 0,
                "top_match": None,
                "roles": [],
                "top_roles": [],
                "reports": empty_reports,
                "skipped_sources": skipped_sources,
                "refusals": dict(refusal_counts),
                "routing": runtime.get("routing") or {},
            }, log_fn)
        log_fn("No jobs found matching your criteria. Try expanding your search.")
        return _finish({
            "status": "completed",
            "discovered_count": 0,
            "new_count": 0,
            "previously_seen_count": 0,
            "history_scope": history_scope_key,
            "active_count": 0,
            "top_match": None,
            "roles": [],
            "top_roles": [],
            "reports": empty_reports,
            "skipped_sources": skipped_sources,
            "refusals": dict(refusal_counts),
            "routing": runtime.get("routing") or {},
        }, log_fn)

    # [3/5] Validating URLs
    _progress(3, 5, "Validating URLs")
    log_fn("\n[3/5] Validating URLs...")
    log_fn(f"  -> Checking all {len(jobs)} links for active status...")
    removed_jobs: List[dict] = []
    valid_jobs, expired_count = filter_valid_jobs(
        jobs, progress=progress, removed=removed_jobs
    )
    if expired_count > 0:
        log_fn(
            f"  [x] Removed {expired_count} expired postings "
            "(returned dead links or soft-404 redirects)"
        )
        for entry in removed_jobs[:5]:
            log_fn(f"      - {entry['url']} ({entry['reason']})")
        if len(removed_jobs) > 5:
            log_fn(f"      ... and {len(removed_jobs) - 5} more")
    unverified_count = sum(1 for job in valid_jobs if job.get("unverified"))
    if unverified_count:
        log_fn(f"  * {len(valid_jobs)} active postings remain ({unverified_count} unverified)")
    else:
        log_fn(f"  * {len(valid_jobs)} verified active postings remain")

    if history is not None:
        sweep_id = (
            f"{profile_stem}-"
            f"{datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')}"
        )
        if history.reporting:
            history.record(valid_jobs, history_scope_key, sweep_id=sweep_id)
            history.prune()
        history.record_dead(removed_jobs, history_scope_key)
        history.prune_dead()

    if not valid_jobs:
        if previously_seen_count:
            message = (
                f"Found {len(jobs)} new posting(s), and every link was dead. "
                f"{previously_seen_count} postings from earlier sweeps are still on file; "
                "run with --include-seen to review them."
            )
        else:
            message = (
                f"Found {len(jobs)} posting(s), and every link was dead. "
                "Try widening the radius or running again later."
            )
        log_fn(message)
        return _finish({
            "status": "completed",
            "message": message,
            "discovered_count": discovered_total,
            "new_count": len(jobs),
            "previously_seen_count": previously_seen_count,
            "expired_count": expired_count,
            "removed": removed_jobs,
            "history_scope": history_scope_key,
            "active_count": 0,
            "top_match": None,
            "roles": [],
            "top_roles": [],
            "reports": {},
            "skipped_sources": skipped_sources,
            "refusals": dict(refusal_counts),
            "routing": runtime.get("routing") or {},
        }, log_fn)

    # [4/5] Scoring against resume
    _progress(4, 5, "Scoring against resume")
    log_fn("\n[4/5] Scoring against resume...")

    # The résumé is read once per sweep. A backfill re-score reuses its keywords
    # and coverage text instead of parsing the PDF again: measured 17 s per
    # scoring pass on 128 jobs, and the parse sat inside both.
    signals_cache: dict = {}

    def _signals():
        if "value" not in signals_cache:
            signals_cache["value"] = resume_signals(resume_path, must_have_skills)
        return signals_cache["value"]

    def _score(jobs_to_score):
        if resume.get("tracks"):
            return score_jobs_by_track(
                jobs_to_score,
                get_tracks(config),
                resume_path,
                must_have_skills,
                keywords_weight,
                progress=progress,
                synonyms=synonyms,
            )
        return score_jobs(
            jobs_to_score,
            resume_path,
            must_have_skills,
            keywords_weight,
            progress=progress,
            synonyms=synonyms,
            signals=_signals(),
        )

    def _rescore(jobs_to_score, changed):
        """Score the postings that gained a body, then re-rank the whole list.

        A track profile routes by the body, so it keeps the full pass. Without
        tracks the score depends only on the posting's own text, and the cards
        that already carried one keep the score they earned.
        """
        if resume.get("tracks") or not changed:
            return _score(jobs_to_score)
        _, keywords = _score(changed)
        ranked = sorted(
            jobs_to_score, key=lambda job: job.get("match_score", 0), reverse=True
        )
        return ranked, keywords

    scored_jobs, extracted_keywords = _score(valid_jobs)
    sample_keywords = ", ".join(extracted_keywords[:8])
    if len(extracted_keywords) > 8:
        sample_keywords += "..."
    if resume_path:
        log_fn(f"  -> Parsing resume: {resume_path}")
    elif must_have_skills:
        log_fn("  -> No resume path; scoring from the profile's must-have skills")
    else:
        log_fn("  -> No resume path and no skills; scoring by title overlap")
    log_fn(f"  -> Extracted {len(extracted_keywords)} keywords: {sample_keywords}")
    log_fn(f"  -> Scoring {len(scored_jobs)} roles against keywords...")

    # A posting with no body scores on its title alone, so a run full of them
    # ties at the top. Spend a bounded budget on the highest-ranked ones, then
    # score again with the text they returned.
    #
    # The budget is time, not a card count. Measured 2026-12-10: a body costs
    # 0.08 s at builtin.com and 0.20 s at an ATS board, so 55 cards take about
    # 3 s. A count of 40 left 15 cards empty for no reason, while a host that
    # stalls is what actually needs a ceiling.
    backfill_enabled = bool(search.get("backfill", backfill))
    backfill_budget = float(search.get("backfill_budget_seconds") or 45)
    configured_limit = search.get("backfill_limit")
    page_anchors = {}
    if backfill_enabled:
        missing_bodies = sum(
            1 for job in valid_jobs if len(str(job.get("description") or "").strip()) < 40
        )
        empty_ids = {
            id(job)
            for job in valid_jobs
            if len(str(job.get("description") or "").strip()) < 40
        }
        attempts = missing_bodies
        if configured_limit is not None:
            attempts = max(0, int(configured_limit))
        if attempts:
            log_fn(
                f"  -> Fetching posting text for up to {min(attempts, missing_bodies)} "
                f"of {missing_bodies} roles that arrived without one "
                f"(up to {backfill_budget:.0f}s)..."
            )
            filled = backfill_descriptions(
                valid_jobs,
                limit=attempts,
                budget_seconds=backfill_budget,
                progress=progress,
                anchors=page_anchors,
            )
            if filled:
                changed = [
                    job
                    for job in valid_jobs
                    if id(job) in empty_ids
                    and len(str(job.get("description") or "").strip()) >= 40
                ]
                log_fn(
                    f"  * Recovered {filled} posting bodies; "
                    f"scored {len(changed)} again and re-ranked {len(valid_jobs)}"
                )
                scored_jobs, extracted_keywords = _rescore(valid_jobs, changed)
            else:
                log_fn("  * No posting text recovered; scores stay on titles alone")
            # The pages just downloaded name the employer's own ATS board, which a
            # sweep otherwise never learns. Harvesting here is a dict scan over
            # HTML already in memory, and it feeds the next sweep's board lists.
            if page_anchors:
                try:
                    anchored = harvest_from_jobs(valid_jobs, anchor_map=page_anchors)
                except Exception as exc:  # noqa: BLE001 - harvesting never aborts a sweep
                    log.debug("Anchor harvest skipped: %s", exc)
                    anchored = {}
                if anchored:
                    summary = ", ".join(f"{k} +{v}" for k, v in sorted(anchored.items()))
                    log_fn(f"  * Employer links named {summary} board(s) for next time")

    # Hourly work filters on the schedule first: a role that names a shift the
    # searcher cannot work is not a match at any wage. Both filters read the
    # body, so they run after the backfill pass, and each refuses to empty the
    # sweep rather than hand back a blank report.
    filter_summary = {}
    shift_terms = list(search.get("shifts") or [])
    schedule_terms = list(search.get("schedules") or [])
    required_credentials = list(search.get("credentials_required") or [])
    excluded_credentials = list(search.get("credentials_excluded") or [])
    if shift_terms or schedule_terms or required_credentials or excluded_credentials:
        valid_jobs, filter_summary = filter_jobs(
            valid_jobs,
            shifts=shift_terms,
            schedules=schedule_terms,
            credentials_required=required_credentials,
            credentials_excluded=excluded_credentials,
        )
        for line in describe_filters(filter_summary):
            log_fn(line)
        if (
            filter_summary.get("shift_dropped")
            or filter_summary.get("schedule_dropped")
            or filter_summary.get("credentials_dropped")
        ):
            scored_jobs, extracted_keywords = _score(valid_jobs)
        if filter_summary.get("shift_dropped"):
            skipped_sources.append(
                {
                    "name": "shift",
                    "reason": (
                        f"{filter_summary['shift_dropped']} postings named a shift "
                        f"you did not list ({', '.join(filter_summary['shifts'])})"
                    ),
                    "kind": "filter",
                }
            )
        if filter_summary.get("schedule_dropped"):
            skipped_sources.append(
                {
                    "name": "schedule",
                    "reason": (
                        f"{filter_summary['schedule_dropped']} postings named a schedule "
                        f"you did not list ({', '.join(filter_summary['schedules'])})"
                    ),
                    "kind": "filter",
                }
            )
        if filter_summary.get("credentials_dropped"):
            skipped_sources.append(
                {
                    "name": "credentials",
                    "reason": (
                        f"{filter_summary['credentials_dropped']} postings named a "
                        "credential you ruled out"
                    ),
                    "kind": "filter",
                }
            )

    scores = [j.get("match_score", 0) for j in scored_jobs]
    min_score, max_score = min(scores) if scores else 0, max(scores) if scores else 0
    log_fn(f"  * Scored all {len(scored_jobs)} roles (range: {min_score}% — {max_score}%)")
    if scored_jobs and max_score == 0 and not resume_path:
        # A resume-less profile scores on `must_have_skills` alone. If none of
        # those terms appears in any posting, every card ties at zero and the
        # report looks broken rather than empty. Say which knob fixes it.
        log_fn(
            "  ! No profile skill appears in any posting, so every score is 0. "
            "Set resume.path to a resume, or add this field's own terms to must_have_skills."
        )

    # [5/5] Generating reports
    _progress(5, 5, "Generating reports")
    log_fn("\n[5/5] Generating reports...")
    base_output_path = os.path.join(
        output_dir,
        result_stem(profile_stem, execution_method, filename_timezone, timestamp),
    )
    os.makedirs(output_dir, exist_ok=True)

    pdf_file = f"{base_output_path}.pdf"
    csv_file = f"{base_output_path}.csv"
    json_file = f"{base_output_path}.json"

    generated_reports = {}

    # The blocked channels still deserve a route. Build the exact search URL a
    # person would land on, with the profile's titles and place already applied.
    handoff = []
    if report.get("handoff", True):
        handoff = search_links(
            query_titles or titles,
            location,
            int(round(radius_in_miles(radius_value, radius_unit))) if radius_value else search.get("radius_miles"),
            limit_titles=int(report.get("handoff_titles") or 2),
            country=search_country,
        )

    cards = enrich_jobs(scored_jobs, config)

    if "pdf" in formats or "png" in formats:
        # A national sweep returns thousands of postings. The PDF carries the
        # strongest ones and the CSV and JSON keep every row, so the report stays
        # readable without losing a posting. ``report_limit`` is the one number
        # that decides the cap, and the PDF repeats it on its own page.
        limit = report_limit(config)
        pdf_cards, pdf_jobs = cards, scored_jobs
        if limit > 0 and len(cards) > limit:
            pdf_cards, pdf_jobs = cards[:limit], scored_jobs[:limit]
            log_fn(
                f"  * PDF shows the top {limit} of {len(cards)} roles; "
                "the CSV and JSON list all of them."
            )
        if report_style == "legacy":
            total_pages = build_pdf(pdf_jobs, pdf_file, name, total=len(cards))
        else:
            total_pages = build_report(
                pdf_cards,
                pdf_file,
                config,
                skipped=skipped_sources,
                handoff=handoff,
                total=len(cards),
            )
        log_fn(f"  -> Building PDF: {total_pages} pages ({len(pdf_cards)} roles)")
        log_fn(f"  * PDF saved: {pdf_file}")
        generated_reports["pdf"] = os.path.realpath(pdf_file)
        _copy_to_destinations([pdf_file], report_destinations, "PDF", log_fn)

    if "png" in formats:
        try:
            png_files = export_to_png(pdf_file, base_output_path)
            log_fn(f"  -> Building PNG: {len(png_files)} image(s)")
            for png_file in png_files:
                log_fn(f"  * PNG saved: {png_file}")
            generated_reports["png"] = png_files
            _copy_to_destinations(png_files, report_destinations, "PNG", log_fn)
        except Exception as e:
            log_fn(f"  [x] Could not build PNG: {e}")

    if "csv" in formats:
        # Every format reads the same ranked cards, so a row says the same thing
        # whether it is opened in Excel or read by the MCP server.
        export_rows = cards
        previous = load_previous(output_dir, profile_stem, exclude=csv_file) if job_tracking else None
        num_rows, num_cols = export_to_csv(
            export_rows, csv_file, tracking=job_tracking, previous=previous
        )
        log_fn(f"  -> Building CSV: {num_rows} rows, {num_cols} columns")
        if job_tracking:
            carried_rows = carried_count(export_rows, previous)
            if carried_rows:
                log_fn(f"  * Tracking: carried earlier values into {carried_rows} row(s)")
            else:
                log_fn("  * Tracking: ready to fill in Excel, Sheets, or Notion")
        log_fn(f"  * CSV saved: {csv_file}")
        generated_reports["csv"] = os.path.realpath(csv_file)

    if "json" in formats:
        export_to_json(cards, json_file)
        log_fn(f"  * JSON saved: {json_file}")
        generated_reports["json"] = os.path.realpath(json_file)

    for line in handoff_lines(handoff):
        log_fn(line)

    top_role = scored_jobs[0] if scored_jobs else {}
    top_title = top_role.get("title", "Role")
    top_company = top_role.get("company", "Company")
    top_score = top_role.get("match_score", 0)

    log_fn("\n================================================================================")
    log_fn("Sweep Complete!")
    log_fn(
        f"  {discovered_total} discovered · {len(jobs)} new · "
        f"{len(scored_jobs)} active · {expired_count} dead · "
        f"{len(skipped_sources)} gaps"
    )
    log_fn(f"  Active roles found: {len(scored_jobs)}")
    log_fn(f"  Top match: {top_title} at {top_company} ({top_score}%)")
    log_fn(f"  Reports saved to: {output_dir}")
    log_fn("================================================================================")

    return _finish({
        "status": "completed",
        "discovered_count": discovered_total,
        "new_count": len(jobs),
        "previously_seen_count": previously_seen_count,
        "expired_count": expired_count,
        "removed": removed_jobs,
        "history_scope": history_scope_key,
        "active_count": len(scored_jobs),
        "top_match": {
            "title": top_title,
            "company": top_company,
            "match_score": top_score,
            "url": top_role.get("url", ""),
        } if scored_jobs else None,
        "roles": scored_jobs if include_roles else [],
        "top_roles": [_project_role(r) for r in scored_jobs[:25]],
        "cards": cards,
        "output_dir": os.path.realpath(output_dir),
        "profile": config,
        "profile_stem": profile_stem,
        "reports": generated_reports,
        "skipped_sources": skipped_sources,
        "refusals": dict(refusal_counts),
        "routing": runtime.get("routing") or {},
        "handoff": handoff,
        "filtered": filter_summary,
    }, log_fn)


if __name__ == "__main__":
    main()




