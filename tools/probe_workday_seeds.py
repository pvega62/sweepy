"""Probe many Workday employers and keep only the boards that answer.

Workday publishes no directory. A board exists as far as Sweepy can tell only
because ``{tenant}.{host}/{site}`` answered the keyless CXS endpoint with a
posting count, so this tool guesses and then verifies. Roughly one guess in ten
answers; the rest are 404s or empty boards and never reach the seed file.

Usage:
    python tools/probe_workday_seeds.py                  # probe unseeded candidates
    python tools/probe_workday_seeds.py --merge          # write the verified lines
    python tools/probe_workday_seeds.py --sector retail
    python tools/probe_workday_seeds.py --refresh --prune  # re-count, drop dead boards
    python tools/probe_workday_seeds.py --refresh --dry-run
    python tools/probe_workday_seeds.py --country ALL --merge   # a board that hires abroad

``--refresh`` re-reads every board already in the seed file: a count changes as
an employer hires, and a tenant that moved to another host (``wd5`` to ``wd1``)
stops answering. ``--prune`` removes those lines; without it they keep their old
note so a temporary outage never costs a verified board.

This tool only reads the public JSON the careers page itself reads. No key, no
account, no browser.
"""

from __future__ import annotations

import argparse
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Sequence

import requests

_REPO_ROOT = Path(__file__).resolve().parent.parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from engine.sources.workday import (  # noqa: E402
    SEED_FILE,
    _list_body,
    _request_json,
    list_url,
    parse_board,
)

CANDIDATE_FILE = _REPO_ROOT / "data" / "sources" / "workday_candidates.txt"
SEED_PATH = _REPO_ROOT / "data" / "sources" / SEED_FILE

HOSTS = ("wd5", "wd1", "wd3", "wd12")
# A seed note ends in a two-letter code, or ``ALL`` for a board that hires in
# several countries. Anything else in that slot belongs to the employer label.
COUNTRY_TAG = re.compile(r"^(?:ALL|[A-Z]{2})$")
SITE_TEMPLATES = (
    "External",
    "External_Career_Site",
    "Careers",
    "{token}careers",
    "{Token}Careers",
    "{token}_Careers",
    "Global_External_Site",
    "External_Careers",
    "{Token}ExternalCareerSite",
)


@dataclass
class Candidate:
    token: str
    label: str
    sector: str
    site: str = ""


def load_candidates(path: Path = CANDIDATE_FILE) -> List[Candidate]:
    """Read ``token | label | sector | site`` lines, skipping comments and blanks."""
    if not path.exists():
        return []
    found: List[Candidate] = []
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        parts = [part.strip() for part in line.split("|")]
        token = parts[0].lower()
        if not token:
            continue
        label = parts[1] if len(parts) > 1 and parts[1] else token.replace("-", " ").title()
        sector = parts[2] if len(parts) > 2 and parts[2] else "other"
        site = parts[3] if len(parts) > 3 else ""
        found.append(Candidate(token=token, label=label, sector=sector, site=site))
    return found


def load_seed(path: Path = SEED_PATH) -> List[dict]:
    """Read the seed file into ``{"board", "count", "sector", "label", "country", "raw"}``.

    The note carries four fields at most: ``{n} postings, {sector}, {label}`` and,
    when the board answers outside the United States, a two-letter code or ``ALL``.
    An employer label may hold a comma of its own (``Skadden, Arps``), so the
    country is read from the end and the label takes everything that is left.
    """
    if not path.exists():
        return []
    rows: List[dict] = []
    for raw in path.read_text(encoding="utf-8").splitlines():
        body = raw.split("#", 1)[0].strip()
        if not body or not parse_board(body):
            continue
        note = raw.split("#", 1)[1].strip() if "#" in raw else ""
        parts = [part.strip() for part in note.split(",")]
        count = 0
        for part in parts:
            digits = "".join(char for char in part.split(" ")[0] if char.isdigit())
            if digits:
                count = int(digits)
                break
        country = ""
        if len(parts) > 3 and COUNTRY_TAG.match(parts[-1]):
            country = parts.pop().upper()
        sector = parts[1] if len(parts) > 1 else ""
        label = ", ".join(parts[2:]) if len(parts) > 2 else ""
        rows.append(
            {
                "board": body,
                "count": count,
                "sector": sector,
                "label": label,
                "country": country,
                "raw": raw,
            }
        )
    return rows


def site_candidates(token: str, label: str = "", site: str = "") -> List[str]:
    """Site names to try, with any exact candidate hint first.

    ``token`` is already lowercased, so ``{Token}`` built from it alone reads
    ``Mountsinai``. The label says how the employer writes its own name.
    """
    spelled = re.sub(r"[^A-Za-z0-9]", "", label or "") or token
    camel = spelled[:1].upper() + spelled[1:] if spelled else token.capitalize()
    values: List[str] = [site.strip()] if site.strip() else []
    for template in SITE_TEMPLATES:
        value = template.format(token=token, Token=camel)
        if value not in values:
            values.append(value)
    return values


def board_count(board: str, timeout: float = 12.0) -> Optional[int]:
    """The board's own posting total, or ``None`` when it does not answer."""
    parts = parse_board(board)
    if not parts:
        return None
    try:
        payload = _request_json("POST", list_url(parts), timeout, _list_body(0))
    except Exception:  # noqa: BLE001 - a miss is the expected outcome
        return None
    try:
        total = int(payload.get("total") or 0)
    except (TypeError, ValueError):
        total = 0
    if total <= 0:
        return None
    return total


def _attempt(board: str, timeout: float = 6.0) -> tuple:
    """``(count, kind)`` where kind is ``ok``, ``http`` or ``net``.

    The distinction saves most of the work: a 404 means the host exists and the
    site name is wrong, so the other site names are worth trying. A connection
    error means the host does not carry that tenant at all, and the remaining
    site names on it cannot answer either.
    """
    parts = parse_board(board)
    if not parts:
        return None, "http"
    try:
        payload = _request_json("POST", list_url(parts), timeout, _list_body(0))
    except requests.HTTPError:
        return None, "http"
    except Exception:  # noqa: BLE001 - DNS, TLS, timeout, and the 200-with-no-body quirk
        return None, "net"
    try:
        total = int(payload.get("total") or 0)
    except (TypeError, ValueError):
        total = 0
    if total <= 0:
        return None, "http"
    return total, "ok"


def attempts_for(candidate: Candidate) -> List[str]:
    return [
        f"{candidate.token}.{host}/{site}"
        for host in HOSTS
        for site in site_candidates(candidate.token, candidate.label, candidate.site)
    ]


def seed_line(board: str, label: str, sector: str, count: int, country: str = "") -> str:
    note = f"{int(count)} postings"
    if sector:
        note += f", {sector}"
    if label:
        note += f", {label}"
    if country:
        note += f", {country.upper()}"
    return f"{board}   # {note}"


def probe_candidate(candidate: Candidate, timeout: float = 6.0) -> Optional[dict]:
    """Return the first board that answers for one employer, or ``None``."""
    for host in HOSTS:
        for site in site_candidates(candidate.token, candidate.label, candidate.site):
            board = f"{candidate.token}.{host}/{site}"
            count, kind = _attempt(board, timeout=timeout)
            if kind == "ok":
                return {
                    "board": board,
                    "count": count,
                    "label": candidate.label,
                    "sector": candidate.sector,
                }
            if kind == "net":
                break
    return None


def probe_all(
    candidates: Sequence[Candidate], *, workers: int = 8, timeout: float = 12.0
) -> tuple:
    """Probe each employer once and return ``(found, missed)``."""
    found: List[dict] = []
    missed: List[Candidate] = []
    with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
        futures = {pool.submit(probe_candidate, item, timeout): item for item in candidates}
        for future, item in futures.items():
            result = future.result()
            if result:
                found.append(result)
            else:
                missed.append(item)
    return found, missed


def write_seed(rows: Sequence[dict], path: Path = SEED_PATH) -> None:
    """Rewrite the seed file grouped by sector, biggest board first.

    A rewrite keeps every field the reader depends on, including the country of a
    board that answered before, so a merge never demotes a global board to a
    single market.
    """
    header = [
        "# Workday boards, each verified live against the keyless CXS endpoint.",
        "# Format: {tenant}.{host}/{site}   # {postings} postings, {sector}, {label}, {country}",
        "# The country is a two-letter code, or ALL for a board that carries postings in",
        "# several countries. A board marked ALL answers a London and a Berlin search",
        "# too, and the sweep's area filter keeps the local rows.",
        "# Regenerate with tools/probe_workday_seeds.py; never guess a line.",
        "# Sweepy reads up to 20 postings a page, so a board costs one request per page.",
    ]
    ordered = sorted(
        rows, key=lambda row: (row.get("sector") or "zz", -int(row.get("count") or 0), row["board"])
    )
    lines = list(header)
    for row in ordered:
        lines.append(
            seed_line(
                row["board"],
                row.get("label", ""),
                row.get("sector", ""),
                row["count"],
                row.get("country", ""),
            )
        )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Probe Workday employers and keep the boards that answer."
    )
    parser.add_argument("--candidates", type=Path, default=CANDIDATE_FILE)
    parser.add_argument("--seed", type=Path, default=SEED_PATH)
    parser.add_argument("--sector", default="", help="Only probe candidates in this sector")
    parser.add_argument("--workers", type=int, default=8, help="Parallel probes (default 8)")
    parser.add_argument("--timeout", type=float, default=6.0, help="Seconds per attempt")
    parser.add_argument(
        "--country",
        default="",
        help="Tag with --merge for a board that hires outside the US: a two-letter code, or ALL",
    )
    parser.add_argument(
        "--refresh",
        action="store_true",
        help="Re-count the boards already in the seed file instead of hunting new ones",
    )
    parser.add_argument(
        "--prune", action="store_true", help="With --refresh, drop boards that stop answering"
    )
    parser.add_argument("--merge", action="store_true", help="Write the verified lines to the seed file")
    parser.add_argument("--dry-run", action="store_true", help="Print the result, write nothing")
    args = parser.parse_args(argv)

    if args.refresh:
        seeded = load_seed(args.seed)
        if not seeded:
            print(f"No seed file at {args.seed}", file=sys.stderr)
            return 2
        with ThreadPoolExecutor(max_workers=max(1, args.workers)) as pool:
            counts = list(pool.map(lambda row: board_count(row["board"], args.timeout), seeded))
        live: List[dict] = []
        dead: List[dict] = []
        for row, count in zip(seeded, counts):
            if count:
                live.append({**row, "count": count})
            else:
                dead.append(row)
        for row in live:
            print(f"{row['count']:>6}  {row['board']}")
        for row in dead:
            print(f"{'dead':>6}  {row['board']}", file=sys.stderr)
        print(
            f"\n{len(live)} of {len(seeded)} seeded boards answered"
            + (f"; {len(dead)} silent" if dead else "")
        )
        if args.prune and dead:
            print(f"pruning {len(dead)} silent boards")
        if args.merge and not args.dry_run:
            remaining = live + ([] if args.prune else dead)
            write_seed(remaining, args.seed)
            print(f"wrote {len(remaining)} lines to {args.seed}")
        elif args.dry_run:
            print("dry run: nothing written")
        return 0

    candidates = load_candidates(args.candidates)
    if args.sector:
        wanted = args.sector.strip().lower()
        candidates = [item for item in candidates if item.sector.lower() == wanted]
    if not candidates:
        print(f"No candidates in {args.candidates} for sector {args.sector!r}", file=sys.stderr)
        return 2

    seeded_rows = load_seed(args.seed)
    seeded = {row["board"] for row in seeded_rows}
    tenants = {row["board"].split(".", 1)[0] for row in seeded_rows}
    pending = [item for item in candidates if item.token not in tenants]
    print(f"probing {len(pending)} of {len(candidates)} candidates ({len(seeded)} boards seeded)")

    found, missed = probe_all(pending, workers=args.workers, timeout=args.timeout)
    for row in found:
        row["country"] = args.country.upper()
    for row in sorted(found, key=lambda row: -row["count"]):
        print(f"{row['count']:>6}  {row['board']}   # {row['sector']}, {row['label']}")

    tried = len(pending)
    hit = (len(found) / tried * 100) if tried else 0.0
    print(f"\n{len(found)} boards answered out of {tried} candidates ({hit:.0f}% hit rate)")
    if missed:
        print("no board answered for: " + ", ".join(item.label for item in missed))

    if args.merge and found:
        if args.dry_run:
            print("dry run: nothing written")
        else:
            rows = [*load_seed(args.seed), *found]
            seen: Dict[str, dict] = {}
            for row in rows:
                seen.setdefault(row["board"], row)
            write_seed(list(seen.values()), args.seed)
            print(f"wrote {len(seen)} lines to {args.seed}")
    elif args.merge:
        print("nothing to merge")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
