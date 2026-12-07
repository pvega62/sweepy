"""Probe employer names through OpenRoles and keep only boards that answer.

OpenRoles publishes no directory: ``detect(name)`` resolves a name to an
``ats:token`` board, and ``fetch(board)`` reads it. A name can resolve to a
board that no longer lists anything, so this tool confirms every board with a
one-posting fetch before it reaches the seed file.

Usage:
    python tools/probe_openroles_seeds.py                 # probe unseeded candidates
    python tools/probe_openroles_seeds.py --merge         # write the verified lines
    python tools/probe_openroles_seeds.py --sector retail
    python tools/probe_openroles_seeds.py --refresh --prune  # re-count, drop dead boards
    python tools/probe_openroles_seeds.py --refresh --dry-run

``--refresh`` re-reads every board already in the seed file, because a board
that stops answering still sits there until somebody asks. ``--prune`` drops
those lines; without it they keep their old note so a temporary outage never
costs a verified board.

This tool only reads the public board JSON the careers page itself reads. No
key, no account, no browser.
"""

from __future__ import annotations

import argparse
import sys
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Sequence

_REPO_ROOT = Path(__file__).resolve().parent.parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

CANDIDATE_FILE = _REPO_ROOT / "data" / "sources" / "openroles_candidates.txt"
SEED_PATH = _REPO_ROOT / "data" / "sources" / "openroles_companies.txt"

# One full board can carry hundreds of postings, and the probe only needs a
# number for the note, so the count stops at this ceiling and reads "N+".
COUNT_LIMIT = 300


@dataclass
class Candidate:
    name: str
    sector: str
    country: str


def _load_openroles():
    try:
        import openroles  # noqa: F401
    except ImportError:
        print(
            "openroles is not installed. Run: pip install \"sweepy[engines]\"",
            file=sys.stderr,
        )
        raise SystemExit(2)
    return openroles


def load_candidates(path: Path = CANDIDATE_FILE) -> List[Candidate]:
    """Read ``name | sector | country`` lines, skipping comments and blanks."""
    if not path.exists():
        return []
    found: List[Candidate] = []
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        parts = [part.strip() for part in line.split("|")]
        name = parts[0].lower()
        if not name:
            continue
        sector = parts[1] if len(parts) > 1 and parts[1] else "other"
        country = parts[2].upper() if len(parts) > 2 and parts[2] else "US"
        found.append(Candidate(name=name, sector=sector, country=country))
    return found


def load_seed(path: Path = SEED_PATH) -> List[dict]:
    """Read the seed file into ``{board, count, sector, label, country, raw}``.

    The note carries ``{n} postings, {sector}, {label}`` and, for a board that
    hires outside the United States, a two-letter code or ``ALL``.
    """
    if not path.exists():
        return []
    rows: List[dict] = []
    for raw in path.read_text(encoding="utf-8").splitlines():
        body = raw.split("#", 1)[0].strip()
        if not body or ":" not in body:
            continue
        note = raw.split("#", 1)[1].strip() if "#" in raw else ""
        parts = [part.strip() for part in note.split(",") if part.strip()]
        count = 0
        for part in parts:
            digits = "".join(char for char in part.split(" ")[0] if char.isdigit())
            if digits:
                count = int(digits)
                break
        country = ""
        if len(parts) > 3 and (parts[-1].upper() == "ALL" or (
            len(parts[-1]) == 2 and parts[-1].isalpha() and parts[-1].isupper()
        )):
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


def board_name(board) -> str:
    """``ats:token`` for a detected board, whatever shape the library returns."""
    ats = str(getattr(board, "ats", "") or "").strip()
    token = str(getattr(board, "token", "") or "").strip()
    if ats and token:
        return f"{ats}:{token}"
    return str(board).strip()


def probe_board(board: str, timeout: float = 20.0) -> Optional[int]:
    """Posting count for one board, or ``None`` when it lists nothing."""
    openroles = _load_openroles()
    try:
        jobs = openroles.fetch(board, limit=COUNT_LIMIT)
    except Exception:  # noqa: BLE001 - a miss is the expected outcome
        return None
    jobs = list(jobs or [])
    return len(jobs) or None


def probe_candidate(candidate: Candidate, timeout: float = 20.0) -> List[dict]:
    """Every board a name resolves to that still lists a posting."""
    openroles = _load_openroles()
    try:
        boards = openroles.detect(candidate.name) or []
    except Exception:  # noqa: BLE001 - an unresolvable name is normal
        return []
    found: List[dict] = []
    for board in boards:
        target = board_name(board)
        count = probe_board(target, timeout=timeout)
        if not count:
            continue
        found.append(
            {
                "board": target,
                "count": count,
                "label": candidate.name.title(),
                "sector": candidate.sector,
                "country": candidate.country,
                "candidate": candidate.name,
            }
        )
    return found


def probe_all(
    candidates: Sequence[Candidate], *, workers: int = 6, timeout: float = 20.0
) -> tuple:
    """Probe each name once and return ``(found, missed)``."""
    found: List[dict] = []
    missed: List[Candidate] = []
    with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
        futures = {pool.submit(probe_candidate, item, timeout): item for item in candidates}
        for future, item in futures.items():
            result = future.result()
            if result:
                found.extend(result)
            else:
                missed.append(item)
    return found, missed


def seed_line(board: str, label: str, sector: str, count: int, country: str = "") -> str:
    note = f"{int(count)}+ postings" if count >= COUNT_LIMIT else f"{int(count)} postings"
    if sector:
        note += f", {sector}"
    if label:
        note += f", {label}"
    if country:
        note += f", {country.upper()}"
    return f"{board:<28} # {note}"


def write_seed(rows: Sequence[dict], path: Path = SEED_PATH) -> None:
    """Rewrite the seed file grouped by sector, biggest board first."""
    header = [
        "# OpenRoles boards, each verified live with openroles.detect() and a board fetch.",
        "# Format: {ats}:{token}   # {postings} postings, {sector}, {label}, {country}",
        "# token is the board's name on that ATS: acme for Greenhouse, Lever and Ashby;",
        "# tenant.wdN/Site for Workday. Regenerate with tools/probe_openroles_seeds.py;",
        "# never guess a line.",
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
                row.get("count", 0),
                row.get("country", ""),
            )
        )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Probe employer names through OpenRoles and keep the boards that answer."
    )
    parser.add_argument("--candidates", type=Path, default=CANDIDATE_FILE)
    parser.add_argument("--seed", type=Path, default=SEED_PATH)
    parser.add_argument("--sector", default="", help="Only probe candidates in this sector")
    parser.add_argument("--workers", type=int, default=6, help="Parallel probes (default 6)")
    parser.add_argument("--timeout", type=float, default=20.0, help="Seconds per fetch")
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
            counts = list(pool.map(lambda row: probe_board(row["board"], args.timeout), seeded))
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
    pending = [item for item in candidates if item.name not in {r["label"].casefold() for r in seeded_rows}]
    print(f"probing {len(pending)} of {len(candidates)} candidates ({len(seeded)} boards seeded)")

    found, missed = probe_all(pending, workers=args.workers, timeout=args.timeout)
    for row in sorted(found, key=lambda row: -row["count"]):
        print(f"{row['count']:>6}  {row['board']}   # {row['sector']}, {row['label']}")

    tried = len(pending)
    hit = (len(found) / tried * 100) if tried else 0.0
    print(f"\n{len(found)} boards answered out of {tried} candidates ({hit:.0f}% hit rate)")
    if missed:
        print("no board answered for: " + ", ".join(item.name for item in missed))

    if args.merge and found:
        if args.dry_run:
            print("dry run: nothing written")
        else:
            rows = [*seeded_rows, *found]
            # One board per employer: a name can resolve on two ATSs, and the
            # bigger board is the one that carries the postings.
            best: Dict[str, dict] = {}
            for row in rows:
                key = (row.get("label") or row["board"]).casefold()
                if key not in best or int(row.get("count") or 0) > int(best[key].get("count") or 0):
                    best[key] = row
            write_seed(list(best.values()), args.seed)
            print(f"wrote {len(best)} lines to {args.seed}")
    elif args.merge:
        print("nothing to merge")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
