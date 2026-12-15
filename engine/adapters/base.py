from __future__ import annotations

import importlib
import inspect
import logging
import os
import re
import threading
from abc import ABC, abstractmethod
from typing import Dict, List, Optional

import pandas as pd

log = logging.getLogger("sweepy.engine.adapters")

DEFAULT_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/131.0.0.0 Safari/537.36"
)

SHARED_PROXY_ENV = "SWEEPY_PROXIES"


def shared_proxies() -> List[str]:
    """Read one proxy list for every engine that can use a proxy.

    ``SWEEPY_PROXIES`` takes a comma-, semicolon-, or newline-separated list.
    An engine's own profile or environment setting wins over this fallback, so
    a single endpoint list still covers both engines without repeating itself.
    """
    raw = os.environ.get(SHARED_PROXY_ENV) or ""
    return [item.strip() for item in re.split(r"[,;\n]", raw) if item.strip()]


def supported_kwargs(func, kwargs: dict) -> dict:
    """Drop keys the installed library version does not accept.

    Optional engines pin version ranges, but the published APIs still drift between
    releases. Filtering by signature keeps one missing argument from killing a sweep.
    """
    try:
        params = inspect.signature(func).parameters
    except (TypeError, ValueError):
        return dict(kwargs)
    if any(param.kind is param.VAR_KEYWORD for param in params.values()):
        return {key: value for key, value in kwargs.items() if value is not None}
    return {
        key: value
        for key, value in kwargs.items()
        if key in params and value is not None
    }



class ScraperAdapter(ABC):
    """One scraper library behind a uniform contract.

    Adapters return a raw DataFrame from ``scrape``. The orchestrator maps every
    frame onto the common schema in ``engine.normalize`` before caching or scoring.
    """

    name: str = "unknown"
    library: Optional[str] = None
    library_hint: str = 'pip install "sweepy[engines]"'

    supports_proxies: bool = False
    supports_user_agent: bool = False
    supports_description_toggle: bool = False

    default_concurrency: int = 1
    default_timeout: Optional[float] = None
    expensive_boards: frozenset[str] = frozenset()

    @property
    def label(self) -> str:
        return self.name.capitalize()

    @abstractmethod
    def scrape(self, query: dict, config: dict) -> pd.DataFrame:
        """Run the scrape and return a raw DataFrame with any column names."""

    def normalize(self, raw: pd.DataFrame, query: dict) -> pd.DataFrame:
        """Map the raw frame onto the common schema. The default is a passthrough."""
        return raw

    def preflight(self, config: dict) -> dict:
        """Fill defaults, validate, and drop capabilities the engine cannot honor."""
        cfg = dict(config or {})
        if cfg.get("proxies") and not self.supports_proxies:
            log.warning(
                "%s has no proxy support: ignoring %d configured prox%s",
                self.name,
                len(cfg["proxies"]),
                "y" if len(cfg["proxies"]) == 1 else "ies",
            )
            cfg["proxies"] = []
        if cfg.get("user_agent") and not self.supports_user_agent:
            log.warning("%s cannot override the User-Agent: ignoring the value", self.name)
            cfg.pop("user_agent", None)
        if cfg.get("fetch_descriptions") and not self.supports_description_toggle:
            log.warning("%s always fetches every description it can", self.name)
            cfg.pop("fetch_descriptions", None)
        return cfg

    def require_library(self) -> None:
        """Import the backing library or raise a message a user can act on."""
        if not self.library:
            return
        try:
            importlib.import_module(self.library)
        except ImportError as exc:
            raise ValueError(
                f"The {self.name} engine needs the {self.library!r} package. "
                f"Install it with: {self.library_hint}"
            ) from exc

    def effective_timeout(self, global_timeout: Optional[float]) -> Optional[float]:
        """Prefer the adapter's own bound so long native sweeps are not cut short."""
        if self.default_timeout is not None:
            return self.default_timeout
        return global_timeout

    def split_proxies(self, proxies: Optional[List[str]]) -> List[str]:
        return [p.strip() for p in (proxies or []) if str(p).strip()]

    # -- partial-failure reporting -------------------------------------------
    # A multi-board engine can succeed overall while individual boards are refused.
    # Those boards must not vanish behind a healthy-looking total, so the adapter
    # records them here and the orchestrator lifts them into ``skipped``.
    def __init__(self) -> None:
        self._issue_store = threading.local()
        self._refusal_store = threading.local()

    def record_issue(self, target: str, reason: str) -> None:
        """Note that ``target`` (a board, site, or feed) returned nothing useful."""
        bucket = getattr(self._issue_store, "items", None)
        if bucket is None:
            bucket = []
            self._issue_store.items = bucket
        bucket.append({"target": str(target), "reason": str(reason)})

    def drain_issues(self) -> List[dict]:
        """Return and clear the issues recorded by the current thread."""
        bucket = getattr(self._issue_store, "items", None)
        if not bucket:
            return []
        self._issue_store.items = []
        return list(bucket)

    def record_refusal(self, target: str, count: int = 1) -> None:
        """Count one HTTP 429 refusal for ``target`` in the current thread."""
        key = str(target or "").strip().lower()
        if not key:
            return
        bucket = getattr(self._refusal_store, "counts", None)
        if bucket is None:
            bucket = {}
            self._refusal_store.counts = bucket
        bucket[key] = int(bucket.get(key, 0)) + int(count)

    def drain_refusals(self) -> Dict[str, int]:
        """Return and clear the per-target 429 counts recorded by the current thread."""
        bucket = getattr(self._refusal_store, "counts", None)
        if not bucket:
            return {}
        self._refusal_store.counts = {}
        return dict(bucket)
