"""Verify a Workday board and print the seed line to paste.

Workday publishes no directory, so a board is proven by its own endpoint: the
keyless JSON the careers page fetches. This tool guesses the tenant slug from an
employer name, tries the common hosts and site names, and prints a seed line
only after a 200 that carries at least one posting.

Usage:
    python tools/probe_workday.py "Mount Sinai"
    python tools/probe_workday.py "Target" --append
    python tools/probe_workday.py --board nvidia.wd5/NVIDIAExternalCareerSite

``--append`` writes the line to ``data/sources/workday_boards.txt``. Without it
the tool prints the line so you can read it first.
"""

from __future__ import annotations

import argparse
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import List, Optional, Sequence

_REPO_ROOT = Path(__file__).resolve().parent.parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from engine.sources.workday import (  # noqa: E402
    SEED_FILE,
    fetch_workday_board,
    parse_board,
)

HOSTS = ("wd5", "wd1", "wd3", "wd12")
SITE_TEMPLATES = (
    "External",
    "External_Career_Site",
    "Careers",
    "{token}careers",
    "{Token}Careers",
    "{token}_Careers",
    "Global_External_Site",
)
SEED_PATH = _REPO_ROOT / "data" / "sources" / SEED_FILE


def slug_candidates(name: str) -> List[str]:
    """Tenant guesses for an employer name, most likely first."""
    cleaned = re.sub(r"[^A-Za-z0-9 &]", " ", str(name or "")).strip()
    if not cleaned:
        return []
    words = [word for word in cleaned.split() if word]
    joined = "".join(words)
    hyphenated = "-".join(words)
    lowers = {joined.lower(), hyphenated.lower()}
    if len(words) > 1:
        lowers.add("".join(word.lower() for word in words[:2]))
        lowers.add(words[0].lower())
    return [value for value in sorted(lowers, key=len, reverse=True) if value]


def site_candidates(token: str) -> List[str]:
    values = []
    for template in SITE_TEMPLATES:
        value = template.format(token=token, Token=token.capitalize())
        if value not in values:
            values.append(value)
    return values


def probe(name: str, *, workers: int = 8, timeout: float = 10.0) -> Optional[dict]:
    """Try every host and site combination and return the first live board."""
    tokens = slug_candidates(name)
    if not tokens:
        return None

    attempts = [(token, host, site) for token in tokens for host in HOSTS for site in site_candidates(token)]

    def try_one(attempt):
        token, host, site = attempt
        board = f"{token}.{host}/{site}"
        try:
            jobs = fetch_workday_board(board, titles=None, pages=1, timeout=timeout, max_details=0)
        except Exception:  # noqa: BLE001 - a miss is the expected outcome
            return None
        if not jobs:
            return None
        return {"board": board, "sample": [job["title"] for job in jobs[:3]], "count": len(jobs)}

    with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
        for result in pool.map(try_one, attempts):
            if result:
                return result
    return None


def seed_line(board: str, label: str, sector: str = "", count: int = 0) -> str:
    """The seed line format ``engine/sources/workday.py`` reads back."""
    parts = parse_board(board)
    tenant = parts["tenant"] if parts else ""
    employer = label or tenant.replace("-", " ").title()
    note = f"{int(count or 0)} postings"
    if sector:
        note += f", {sector}"
    note += f", {employer}"
    return f"{board}   # {note}"


def append_seed(line: str) -> bool:
    """Add a line unless the file already names that board."""
    board = line.split("#", 1)[0].strip()
    existing = set()
    if SEED_PATH.exists():
        for raw in SEED_PATH.read_text(encoding="utf-8").splitlines():
            value = raw.split("#", 1)[0].strip()
            if value:
                existing.add(value)
    if board in existing:
        return False
    with SEED_PATH.open("a", encoding="utf-8") as handle:
        handle.write(line + "\n")
    return True


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Verify a Workday board and print its seed line.")
    parser.add_argument("employer", nargs="?", help="Employer name to probe")
    parser.add_argument("--board", help="Check an exact tenant.wdN/Site board instead of guessing")
    parser.add_argument("--sector", default="", help="Sector tag for the seed comment")
    parser.add_argument("--append", action="store_true", help=f"Append the line to data/sources/{SEED_FILE}")
    parser.add_argument("--workers", type=int, default=8, help="Parallel probes (default 8)")
    args = parser.parse_args(argv)

    if not args.employer and not args.board:
        parser.print_help()
        return 2

    if args.board:
        parts = parse_board(args.board)
        if not parts:
            print("Board must look like tenant.wdN/Site, such as nvidia.wd5/External.", file=sys.stderr)
            return 2
        try:
            jobs = fetch_workday_board(args.board, pages=1, max_details=0)
        except Exception as exc:  # noqa: BLE001
            print(f"{args.board}: no answer ({exc})", file=sys.stderr)
            return 1
        if not jobs:
            print(f"{args.board}: answered with no postings", file=sys.stderr)
            return 1
        label = args.employer or parts["tenant"].replace("-", " ").title()
        line = seed_line(args.board, label, args.sector, count=len(jobs))
        print(line)
        if args.append:
            print("appended" if append_seed(line) else "already in the seed file")
        return 0

    result = probe(args.employer, workers=args.workers)
    if not result:
        print(
            f"No Workday board answered for {args.employer!r}. "
            "Try the employer's slug as it appears in its careers URL, and pass it with --board.",
            file=sys.stderr,
        )
        return 1

    line = seed_line(result["board"], args.employer, args.sector, count=result["count"])
    print(f"sample: {', '.join(result['sample'])}")
    print(line)
    if args.append:
        print("appended" if append_seed(line) else "already in the seed file")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
