from __future__ import annotations

import logging
import os
import random
import re
import threading
import time

import pandas as pd

from engine.adapters.base import (
    DEFAULT_USER_AGENT,
    ScraperAdapter,
    shared_proxies,
    supported_kwargs,
)
from engine.engine_defaults import DEFAULT_JOBSPY_SITES, jobspy_sites
from engine.logging import sync_third_party_console_handlers

log = logging.getLogger("sweepy.engine.adapters.jobspy")

# JobSpy logs per-board failures on loggers named ``JobSpy:<Board>``. A refused
# board contributes zero rows, yet the merged frame still looks healthy, so the
# failure has to be lifted out of the log stream explicitly.
_BOARD_LOGGER_PREFIX = "JobSpy:"

# JobSpy's display label for each site, so a failure names the board a profile uses.
_BOARD_LABELS = {
    "linkedin": "LinkedIn",
    "indeed": "Indeed",
    "glassdoor": "Glassdoor",
    "zip_recruiter": "ZipRecruiter",
    "google": "Google",
    "bayt": "Bayt",
    "naukri": "Naukri",
    "bdjobs": "BDJobs",
}

ENV_PROXIES = "SWEEPY_JOBSPY_PROXIES"
ENV_PROXY_FILE = "SWEEPY_PROXY_FILE"


class _BoardFailureHandler(logging.Handler):
    """Collect JobSpy's per-board error records for the current call."""

    def __init__(self) -> None:
        super().__init__(level=logging.ERROR)
        self.records: list[tuple[str, str]] = []

    def emit(self, record: logging.LogRecord) -> None:
        try:
            name = record.name or ""
            if not name.startswith(_BOARD_LOGGER_PREFIX):
                return
            board = name[len(_BOARD_LOGGER_PREFIX):].strip()
            message = record.getMessage().strip()
            # JobSpy repeats the board name in the message; drop the duplication.
            for separator in (" - ", ": "):
                if message.lower().startswith(board.lower() + separator):
                    message = message[len(board) + len(separator):].strip()
                    break
            self.records.append((board, message))
        except Exception:  # a logging handler must never break a sweep
            return


def _board_loggers(sites: list[str]) -> list[logging.Logger]:
    """Return JobSpy's per-board loggers for the boards in this query.

    JobSpy sets ``propagate = False`` on these loggers, so a handler on the root
    logger never fires. It creates them at import time, but a board whose module
    loads lazily would miss the handler, so the requested ones are ensured here.
    """
    names = {
        name
        for name in list(logging.root.manager.loggerDict)
        if name.startswith(_BOARD_LOGGER_PREFIX)
    }
    for site in sites:
        names.add(f"{_BOARD_LOGGER_PREFIX}{_BOARD_LABELS.get(site, site)}")
    return [logging.getLogger(name) for name in sorted(names)]


def _parse_proxy_list(raw: str | None) -> list[str]:
    """Split a proxy blob on commas, semicolons, or newlines."""
    if not raw:
        return []
    text = str(raw)
    for separator in (";", "\n"):
        text = text.replace(separator, ",")
    return [item.strip() for item in text.split(",") if item.strip()]


def _read_proxy_file(path: str | None) -> list[str]:
    if not path:
        return []
    try:
        with open(path, "r", encoding="utf-8") as handle:
            lines = [line.strip() for line in handle]
    except OSError as exc:
        log.warning("Could not read proxy file %s: %s", path, exc)
        return []
    # Tolerate '#' comments and blank lines the way a proxy export would have them.
    return [line for line in lines if line and not line.startswith("#")]


def load_proxies(cfg: dict) -> list[str]:
    """Resolve proxies from the profile, an env var, or a proxy file.

    Precedence is profile, then ``SWEEPY_JOBSPY_PROXIES``, then a file named by
    ``SWEEPY_PROXY_FILE`` or ``jobspy.proxy_file``. Credentials stay out of the
    YAML when the environment supplies them.
    """
    from_profile = [str(item).strip() for item in (cfg.get("proxies") or []) if str(item).strip()]
    if from_profile:
        return from_profile

    from_env = _parse_proxy_list(os.environ.get(ENV_PROXIES))
    if from_env:
        return from_env

    proxy_file = os.environ.get(ENV_PROXY_FILE) or cfg.get("proxy_file")
    from_file = _read_proxy_file(str(proxy_file) if proxy_file else None)
    if from_file:
        return from_file

    # Last stop: the endpoint list shared with every other proxy-capable engine.
    return shared_proxies()


def _rate_limited(records: list[tuple[str, str]]) -> bool:
    """True when a board refused the call with HTTP 429."""
    return any("429" in str(message) for _board, message in records)


def _rate_limited_boards(records: list[tuple[str, str]]) -> str:
    """Name the boards that refused, so the log line is actionable."""
    names = [board for board, message in records if "429" in str(message)]
    return ", ".join(dict.fromkeys(names)) or "A board"


def _refused_sites(sites: list, records: list[tuple[str, str]]) -> list:
    """The boards a retry should ask again, named the way the query names them.

    A retry used to resend every board in the call, which paid the request again
    for boards that had already answered. Measured 2026-12-08: one throttled
    board turned a six-board call into six more requests, nine times per sweep.
    """
    refused = {
        str(board).strip().lower() for board, message in records if "429" in str(message)
    }
    if not refused:
        return []
    return [
        site
        for site in sites
        if site.lower() in refused or _BOARD_LABELS.get(site, "").lower() in refused
    ]


# A refused answer sometimes names its own wait: ``retry after 30``. Honouring it
# is cheaper than sleeping the fixed backoff and kinder than asking sooner.
_RETRY_AFTER_RE = re.compile(r"retry[- ]after[:\s]+(\d+(?:\.\d+)?)", re.IGNORECASE)


def _retry_wait(records: list[tuple[str, str]], backoff: float) -> float:
    """The wait a refused call asked for, or the profile's backoff."""
    for _board, message in records:
        match = _RETRY_AFTER_RE.search(str(message) or "")
        if not match:
            continue
        try:
            return max(1.0, float(match.group(1)))
        except ValueError:
            continue
    return max(1.0, backoff)


def _as_int(value, default: int) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _as_float(value, default: float) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


class JobSpyAdapter(ScraperAdapter):
    name = "jobspy"
    library = "jobspy"
    library_hint = 'pip install -r requirements.txt'

    supports_proxies = True
    supports_user_agent = True
    supports_description_toggle = True

    default_concurrency = 4
    expensive_boards = frozenset({"linkedin", "indeed", "glassdoor"})

    def __init__(self) -> None:
        super().__init__()
        # A board that refuses twice in a row will refuse the rest of the run.
        # Measured 2026-12-08: LinkedIn refused all twelve titles, so each sweep
        # paid a retry, an eight-second sleep, and an INFO line per title for
        # nothing.
        self._refusals: dict = {}
        self._dropped: set = set()
        self._streak_lock = threading.Lock()

    def preflight(self, config: dict) -> dict:
        cfg = super().preflight(config)
        cfg.setdefault("sites", list(DEFAULT_JOBSPY_SITES))
        cfg["sites"] = jobspy_sites(config) or list(DEFAULT_JOBSPY_SITES)
        cfg.setdefault("user_agent", DEFAULT_USER_AGENT)
        cfg.setdefault("fetch_descriptions", True)
        # One second between title queries. Measured 2026-12-01 in London: six
        # titles sent back to back tripped LinkedIn's 429 limiter, the same six
        # a second apart tripped nothing. A profile can still override this.
        if cfg.get("request_delay_seconds") is None:
            cfg["request_delay_seconds"] = 1.0
        if not isinstance(cfg.get("proxies") or [], list):
            raise ValueError("jobspy.proxies must be a list of proxy strings")
        cfg["proxies"] = load_proxies(cfg)
        return cfg

    def scrape(self, query: dict, config: dict) -> pd.DataFrame:
        self.require_library()
        from jobspy import scrape_jobs

        cfg = self.preflight(config)
        sites = list(query.get("sites") or cfg["sites"])
        # A board that already refused twice this run is not asked again, which
        # stops a sweep paying a retry and an eight-second sleep per title.
        sites = [site for site in sites if site not in self._dropped]
        if not sites:
            log.debug("jobspy: every requested board was refused earlier in this run")
            return pd.DataFrame()
        fetch_descriptions = bool(cfg.get("fetch_descriptions", True))
        proxies = self.split_proxies(cfg.get("proxies"))

        if proxies:
            # Log the count only; proxy URLs carry credentials.
            log.info(
                "JobSpy using %d rotating prox%s",
                len(proxies),
                "y" if len(proxies) == 1 else "ies",
            )

        self._pace(cfg)

        kwargs = {
            "site_name": sites,
            "search_term": query["keywords"],
            "location": query.get("location", ""),
            "results_wanted": query.get("limit", cfg.get("results_per_title", 25)),
            "hours_old": query.get("hours_old", 72),
            "is_remote": query.get("remote_only", False),
            "country_indeed": query.get("country_indeed", "usa"),
            "user_agent": cfg.get("user_agent") or DEFAULT_USER_AGENT,
            "fetch_description": fetch_descriptions,
            "linkedin_fetch_description": fetch_descriptions and "linkedin" in sites,
            "proxies": proxies,
        }
        # Indeed accepts a search radius. Sending it keeps the source from
        # returning postings the location filter would drop anyway.
        distance = query.get("distance")
        if distance:
            kwargs["distance"] = int(distance)

        handler = _BoardFailureHandler()
        targets = _board_loggers(sites)
        sync_third_party_console_handlers()
        for target in targets:
            target.addHandler(handler)
        frames: list[pd.DataFrame] = []
        try:
            frame = self._attempt(scrape_jobs, kwargs, handler)
            if frame is not None and len(frame):
                frames.append(frame)
            # A 429 is a short-lived limiter, not a dead board: the same query
            # answers a second or two later. Measured 2026-12-01: five titles
            # back to back refused the second, and six titles a second apart
            # refused none. One retry after a pause recovers the rest, which is
            # cheaper than losing a title from every sweep.
            retries = _as_int(cfg.get("rate_limit_retries", 1), 1)
            backoff = _as_float(cfg.get("rate_limit_backoff_seconds", 8), 8.0)
            attempt = 0
            while attempt < retries and _rate_limited(handler.records):
                attempt += 1
                # Retry the boards that refused, not the whole call: a board that
                # answered would be fetched twice and deduplicated, which costs a
                # request and buys nothing.
                retry_sites = _refused_sites(sites, handler.records) or sites
                wait = _retry_wait(handler.records, backoff) * random.uniform(0.8, 1.2)
                # One refusal is worth a retry; the console says so once, at
                # DEBUG, because a recovered retry is not news.
                log.debug(
                    "%s answered 429 for %r; retrying %s in %.0fs.",
                    _rate_limited_boards(handler.records),
                    kwargs.get("search_term", ""),
                    ", ".join(retry_sites),
                    wait,
                )
                time.sleep(wait)
                retry_kwargs = {**kwargs, "site_name": retry_sites}
                frame = self._attempt(scrape_jobs, retry_kwargs, handler)
                if frame is not None and len(frame):
                    frames.append(frame)
        finally:
            for target in targets:
                target.removeHandler(handler)

        self._track_refusals(sites, handler.records)

        if len(frames) > 1:
            # Drop a column that is empty in one attempt before concat: pandas
            # warns when an all-NA column decides the merged dtype.
            prepared = [item.dropna(axis=1, how="all") for item in frames]
            merged = pd.concat(prepared, ignore_index=True)
            frame = merged.drop_duplicates(subset=["job_url"]) if "job_url" in merged.columns else merged
        elif frames:
            frame = frames[0]

        self._record_board_issues(sites, frame, handler.records)
        return frame

    def _attempt(self, scrape_jobs, kwargs: dict, handler: "_BoardFailureHandler"):
        """One call to JobSpy, with the failure log reset for that attempt."""
        handler.records = []
        frame = scrape_jobs(**supported_kwargs(scrape_jobs, kwargs))
        for site in _refused_sites(list(kwargs.get("site_name") or []), handler.records):
            self.record_refusal(site)
        return frame

    def _track_refusals(self, sites: list, records: list) -> None:
        """Drop a board that has refused twice in this run.

        The second refusal is the signal: a board that says no twice in a row is
        not going to answer the remaining titles, and asking anyway costs a
        retry, an eight-second sleep, and a console line each time.
        """
        refused = {
            str(board).strip().lower()
            for board, message in records
            if "429" in str(message)
        }
        if not refused:
            for site in sites:
                self._refusals.pop(site, None)
            return

        threshold = 2
        newly_dropped = []
        with self._streak_lock:
            for site in sites:
                key = str(site).strip().lower()
                label = _BOARD_LABELS.get(site, site)
                hit = key in refused or label.lower() in refused
                if not hit:
                    self._refusals.pop(site, None)
                    continue
                count = self._refusals.get(site, 0) + 1
                self._refusals[site] = count
                if count >= threshold and site not in self._dropped:
                    self._dropped.add(site)
                    newly_dropped.append(site)

        for site in newly_dropped:
            log.debug("jobspy: dropping %s after %d refusals this run", site, threshold)
            self.record_issue(
                site, f"rate limited (429), dropped for this sweep after {threshold} refusals"
            )

    def _pace(self, cfg: dict) -> None:
        """Space out calls so one IP does not burst every title back to back."""
        delay = cfg.get("request_delay_seconds")
        if delay is None:
            delay = os.environ.get("SWEEPY_JOBSPY_DELAY")
        try:
            delay = float(delay or 0)
        except (TypeError, ValueError):
            delay = 0.0
        if delay <= 0:
            return
        # Jitter keeps a multi-title sweep from settling into a fixed cadence.
        time.sleep(delay * random.uniform(0.75, 1.25))

    def _record_board_issues(
        self,
        sites: list[str],
        frame: pd.DataFrame | None,
        records: list[tuple[str, str]],
    ) -> None:
        """Record every board that returned nothing, with the reason it failed."""
        failures: dict[str, str] = {}
        for board, message in records:
            key = board.strip().lower()
            site = next(
                (
                    name
                    for name in sites
                    if name.lower() == key or _BOARD_LABELS.get(name, "").lower() == key
                ),
                None,
            )
            name = site or key
            # Keep the first concrete reason; later repeats add nothing.
            failures.setdefault(name, message or "request failed")

        returned: set[str] = set()
        if frame is not None and len(frame) and "site" in getattr(frame, "columns", []):
            returned = {
                str(value).strip().lower() for value in frame["site"].dropna().unique()
            }

        for site in sites:
            if site.lower() in returned:
                continue
            reason = failures.get(site) or failures.get(site.lower())
            if not reason:
                label = _BOARD_LABELS.get(site, site)
                reason = f"{label} returned no postings for this query"
            self.record_issue(site, reason)
