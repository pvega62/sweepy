from __future__ import annotations

import logging
import threading
from typing import Any, Dict, List

import pandas as pd

from engine.adapters.base import ScraperAdapter, supported_kwargs
from engine.engine_defaults import DEFAULT_OPENROLES_ATS

log = logging.getLogger("sweepy.engine.adapters.openroles")


def _reason(exc: Exception) -> str:
    """A short, stable reason without importing discovery (that would be circular)."""
    text = str(exc)
    if "404" in text or "not found" in text.lower():
        return "board not found (404)"
    if "429" in text:
        return "rate limited (429)"
    if "403" in text:
        return "blocked (403)"
    return text[:120] or exc.__class__.__name__



def _row(job: Any) -> dict:
    if isinstance(job, dict):
        data = dict(job)
    elif hasattr(job, "to_dict"):
        data = job.to_dict()
    else:
        data = {
            "title": getattr(job, "title", ""),
            "location": getattr(job, "location", ""),
            "url": getattr(job, "url", ""),
            "description": getattr(job, "description", ""),
            "posted": getattr(job, "posted", ""),
        }
    data.setdefault("source", data.get("ats") or "openroles")
    return data


def _targets(companies: List[str], ats_list: List[str]):
    """One ``ats:token`` per board. A bare slug is tried on every named ATS."""
    for entry in companies:
        if ":" in entry:
            yield entry
        else:
            for ats in ats_list:
                yield f"{ats}:{entry}"


class OpenRolesAdapter(ScraperAdapter):
    name = "openroles"
    library = "openroles"
    library_hint = 'pip install "sweepy[engines]"'

    supports_proxies = False
    supports_user_agent = False
    supports_description_toggle = False

    default_concurrency = 5

    def __init__(self) -> None:
        super().__init__()
        # One board is probed once per process, not once per title query. A sweep
        # sends twelve titles through the same sixteen boards, and a dead board
        # fails identically every time: measured 2026-12-08, that was 144 wasted
        # requests and about seven of a seventeen-minute run.
        self._worked: Dict[str, str] = {}
        self._dead: set = set()
        self._board_lock = threading.Lock()

    def preflight(self, config: dict) -> dict:
        cfg = super().preflight(config)
        cfg.setdefault("ats", list(DEFAULT_OPENROLES_ATS))
        companies = [str(company).strip() for company in cfg.get("companies") or [] if str(company).strip()]
        cfg["companies"] = companies
        if not companies:
            raise ValueError(
                "openroles.companies must list at least one company slug, "
                "such as figma, stripe, or notion"
            )
        return cfg

    def scrape(self, query: dict, config: dict) -> pd.DataFrame:
        self.require_library()
        import openroles

        cfg = self.preflight(config)
        rows: List[dict] = []
        for board in self._plan(cfg["companies"], cfg["ats"]):
            kwargs = {
                "query": query.get("keywords"),
                "location": query.get("location") or None,
            }
            try:
                jobs = openroles.fetch(board, **supported_kwargs(openroles.fetch, kwargs))
            except Exception as exc:  # one unreadable board must not stop the rest
                log.debug("openroles board %s failed: %s", board, exc)
                self._mark_dead(board, exc)
                continue
            for job in jobs or []:
                row = _row(job)
                row.setdefault("board", board)
                rows.append(row)
            self._note_success(board)
        return pd.DataFrame(rows)

    def _plan(self, companies: List[str], ats_list: List[str]) -> List[str]:
        """Boards still worth asking, with the known-good ATS tried alone.

        ``workday`` is rejected before any request: its tenant is
        ``tenant.wdN/Site``, so a bare company slug can never resolve and the
        probe is guaranteed to fail.
        """
        planned: List[str] = []
        with self._board_lock:
            dead = set(self._dead)
            worked = dict(self._worked)
        for board in _targets(companies, ats_list):
            if board in dead:
                continue
            ats = board.split(":", 1)[0]
            # A Workday tenant is "tenant.wdN/Site", so a bare company slug can
            # never resolve; asking would guarantee a wasted request.
            if ats == "workday" and "/" not in board:
                continue
            company = board.split(":", 1)[-1]
            known = worked.get(company)
            if known and known in ats_list and board != f"{known}:{company}":
                continue
            planned.append(board)
        return planned

    def _mark_dead(self, board: str, exc: Exception) -> None:
        text = str(exc).lower()
        # Only a definitive answer retires a board. A timeout or a rate limit says
        # nothing about whether the board exists.
        if "not a workday board" in text or "404" in text or "not a posting list" in text:
            with self._board_lock:
                self._dead.add(board)
                self.record_issue(board, _reason(exc))

    def _note_success(self, board: str) -> None:
        ats, _, company = board.partition(":")
        with self._board_lock:
            if company:
                self._worked[company] = ats


