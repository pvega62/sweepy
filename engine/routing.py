"""Which engine asks which board, and who tops up when the owner comes back empty.

JobSpy and JobDrop both ship a board called ``linkedin``, and on a New York
search the two returned the same postings: JobSpy's ten URLs were a subset of
JobDrop's twenty. Asking both therefore doubles the requests to one host for no
new posting, which is how LinkedIn's 429 limiter gets tripped.

``bayt`` and ``naukri`` are the opposite case. The libraries page and sort
differently, so their URL sets shared nothing, and giving either board a single
owner would lose postings. Those boards keep both engines, and the owning engine
gets a top-up call when it returns nothing.

The tables below come from the measurements in Part 3 of the performance audit.
A board absent from ``OWNERS`` keeps whatever the profile gave it, so any other
board is unaffected by routing.
"""

from __future__ import annotations

from typing import Dict, List, Optional, Tuple

# Rule 2 — one owner per board where the two libraries delivered the same
# postings. Evidence, from a 2026-12-10 New York search:
#   linkedin     JobSpy's 10 URLs were a subset of JobDrop's 20
#   glassdoor    the same rows, 0.5 s against 6.9 s
#   zip_recruiter both answer 403; JobSpy refuses in 0.1 s, JobDrop retries for 5.3 s
#   bdjobs       only JobSpy ships it
#   indeed       JobDrop returned 9 rows with 9 bodies at 0.5 s; JobSpy returned 0
#   google       JobDrop returned 10 rows; JobSpy returned 0 in every run
#   naukri       JobDrop 17 rows against JobSpy 1
#   bayt         JobDrop 20 rows against JobSpy 5
OWNERS: Dict[str, str] = {
    "linkedin": "jobspy",
    "glassdoor": "jobspy",
    "zip_recruiter": "jobspy",
    "bdjobs": "jobspy",
    "indeed": "jobdrop",
    "google": "jobdrop",
    "naukri": "jobdrop",
    "bayt": "jobdrop",
}

# Boards excluded from top-up escalation even when a sibling lists them.
# ``google`` stays out on purpose: JobDrop drives a headless browser against a
# page with anti-bot checks, and this sweep does not push past a challenge.
_NO_TOP_UP = frozenset({"google"})

# Rule 3 — the sibling that fetches one board when its owner returns nothing.
TOP_UP: Dict[str, str] = {
    "linkedin": "jobdrop",
    "indeed": "jobspy",
    "naukri": "jobspy",
    "bayt": "jobspy",
}


def learned_owners(
    yields: Optional[Dict[str, Dict[str, float]]] = None,
    *,
    base: Optional[Dict[str, str]] = None,
    min_ratio: float = 1.25,
) -> Dict[str, str]:
    """Return an ownership map updated from observed rows-per-title yields.

    Falls back to ``base`` (default ``OWNERS``) whenever history is missing or
    within ``min_ratio`` of the current owner, so one noisy run does not flip
    ownership back and forth.
    """
    result = dict(base or OWNERS)
    if not yields:
        return result

    for board, engines in yields.items():
        board_key = str(board or "").strip().lower()
        if not board_key or not isinstance(engines, dict):
            continue
        js = float(engines.get("jobspy", -1.0))
        jd = float(engines.get("jobdrop", -1.0))
        if js < 0 or jd < 0:
            # Need observations from both engines before overriding the seed.
            continue
        current = result.get(board_key, "")
        if current == "jobspy":
            if jd > 0 and (js == 0 or jd >= js * min_ratio):
                result[board_key] = "jobdrop"
        elif current == "jobdrop":
            if js > 0 and (jd == 0 or js >= jd * min_ratio):
                result[board_key] = "jobspy"
        else:
            if jd > js * min_ratio:
                result[board_key] = "jobdrop"
            elif js > jd * min_ratio:
                result[board_key] = "jobspy"
    return result


def owner(board: object, owners: Optional[Dict[str, str]] = None) -> str:
    """The engine that asks ``board`` first, or ``""`` when routing leaves it alone."""
    table = owners if owners is not None else OWNERS
    return table.get(str(board or "").strip().lower(), "")


def sibling(board: object, owners: Optional[Dict[str, str]] = None) -> str:
    """The engine that tops ``board`` up when its owner returns nothing."""
    key = str(board or "").strip().lower()
    if key in _NO_TOP_UP:
        return ""
    if owners is not None:
        first = owners.get(key, "")
        if first == "jobspy":
            return "jobdrop"
        if first == "jobdrop":
            return "jobspy"
        return ""
    return TOP_UP.get(key, "")


def partition(
    jobspy_sites: List[str],
    jobdrop_sites: List[str],
    active: Optional[set] = None,
    *,
    owners: Optional[Dict[str, str]] = None,
) -> Tuple[List[str], List[str], Dict[str, List[str]]]:
    """Return both site lists after each engine gives up a board the other owns.

    Only a board that **both** engines list is split. A duplicate query requires
    two lists, so a board named by one engine alone stays where it is: removing
    it would delete coverage rather than a duplicate. That is why ``google``
    stays with JobSpy on the shipped tech_writer profile, which lists it for
    JobSpy and parks it for JobDrop.

    ``active`` names the engines this sweep will run. An owner that is not
    running cannot take a board, so the other engine keeps it.
    """
    running = set(active) if active is not None else {"jobspy", "jobdrop"}
    shared = set(jobspy_sites) & set(jobdrop_sites)
    table = owners if owners is not None else OWNERS

    def keep(site: str, engine: str) -> bool:
        if site not in shared:
            return True
        first = owner(site, table)
        if not first or first not in running:
            return True
        return first == engine

    kept_jobspy = [site for site in jobspy_sites if keep(site, "jobspy")]
    kept_jobdrop = [site for site in jobdrop_sites if keep(site, "jobdrop")]
    moved = {
        "jobspy": [site for site in jobspy_sites if site not in kept_jobspy],
        "jobdrop": [site for site in jobdrop_sites if site not in kept_jobdrop],
    }
    return kept_jobspy, kept_jobdrop, moved


def top_up_plan(
    board_rows: Dict[str, int],
    *,
    jobspy_sites: List[str],
    jobdrop_sites: List[str],
    enabled: List[str],
    serves=None,
    throttled=None,
    refused_pairs=None,
    owners: Optional[Dict[str, str]] = None,
) -> List[Tuple[str, str]]:
    """Boards whose owner came back empty or throttled and whose sibling can ask.

    ``board_rows`` counts the rows each board returned from its owner this sweep.
    A board with no entry was never asked, which is not a shortfall, so only a
    board the owner asked and answered with zero qualifies.

    ``throttled`` names boards whose owner recorded a 429 this sweep. Measured
    2026-12-11: LinkedIn told JobSpy 429 on every title and JobSpy dropped the
    board after two refusals. It still returned 20 of the 333 rows the other
    engine reached, so a zero-row rule left it silent, and routing lost three
    roles. A throttle is a stated limit, not a result, so it escalates too.

    ``refused_pairs`` names ``(engine, board)`` or ``"engine:board"`` pairs that
    already hit a 429 this sweep; a sibling in that set is skipped rather than
    sent into a known limiter.

    ``serves`` is the country check: a board that publishes nowhere near the
    search is not topped up, because the region map already decided it cannot
    answer.
    """
    table = owners if owners is not None else OWNERS
    configured = {"jobspy": set(jobspy_sites or []), "jobdrop": set(jobdrop_sites or [])}
    refused = {str(board or "").strip().lower() for board in (throttled or ())}
    blocked_pairs = set()
    for item in refused_pairs or ():
        if isinstance(item, tuple) and len(item) == 2:
            blocked_pairs.add((str(item[0]).strip().lower(), str(item[1]).strip().lower()))
        elif isinstance(item, str) and ":" in item:
            eng, brd = item.split(":", 1)
            blocked_pairs.add((eng.strip().lower(), brd.strip().lower()))

    candidates = list(TOP_UP.keys()) if owners is None else [b for b in table if b not in _NO_TOP_UP]
    plan: List[Tuple[str, str]] = []
    for board in candidates:
        first = table.get(board, "")
        top = sibling(board, owners)
        if not first or not top or top not in enabled:
            continue
        if (top, board) in blocked_pairs:
            continue
        if board not in configured.get(first, set()):
            continue
        if board not in configured.get(top, set()):
            continue
        if serves is not None and not serves(board):
            continue
        if board not in refused:
            if board_rows.get(board):
                continue
            if board not in board_rows:
                # The owner never reached the board: a refusal before the search,
                # a missing library, or a disabled engine. Nothing to top up.
                continue
        plan.append((board, top))
    return plan
