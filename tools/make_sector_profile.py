"""Build a sector profile in minutes instead of an hour.

Authoring a vertical used to cost about an hour, and almost none of that was
writing text. Most of the hour went to two chores: finding out which employer
boards still answer, and reading a page of results to confirm the titles land
on the right postings. This tool does both.

It reads a sector file from ``data/sectors/`` for the search titles, the
recognized aliases, the exclusions, and the credentials. It probes any company
names you pass against the public ATS endpoints in parallel and keeps only the
boards that answer with at least one live posting, so a guessed slug can never
reach the file. Then it writes a profile in the same shape as
``profiles/warehouse_ops.yaml``.

Usage:
    python tools/make_sector_profile.py --sector 29 --name "Healthcare" \
        --location "New York, NY" --zip 10029 --radius 20 \
        --companies "Mount Sinai" "Northwell Health" --out profiles/healthcare.yaml

    # Measure the result: one live read through the sector's search titles.
    python tools/make_sector_profile.py --sector 29 --name "Healthcare" \
        --location "New York, NY" --zip 10029 --verify

A sector code with no file in ``data/sectors/`` fails before anything is
written. A company with no confirmed board is listed as unverified and left out
of the profile rather than written with a guess.
"""

from __future__ import annotations

import argparse
import sys
from datetime import date
from pathlib import Path
from typing import Dict, List, Optional, Sequence

_REPO_ROOT = Path(__file__).resolve().parent.parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from engine import sectors as sector_catalog  # noqa: E402
from engine.sources._common import title_excluded  # noqa: E402

# The platform picker key the ATS engines read, and the list key each one uses.
BOARD_KEYS: Dict[str, str] = {
    "greenhouse": "boards",
    "ashby": "orgs",
    "lever": "companies",
    "workable": "slugs",
    "smartrecruiters": "slugs",
}

JOBSPY_SITES = ("linkedin", "indeed", "glassdoor", "zip_recruiter")


def verified_boards(
    companies: Sequence[str],
    platforms: Sequence[str] = ("greenhouse", "lever", "workable", "ashby"),
    *,
    workers: int = 8,
    timeout: float = 10.0,
    resolver=None,
) -> tuple:
    """Probe every company and return ``(confirmed, unverified)``.

    ``resolver`` exists for tests. A company counts as confirmed only when an
    endpoint returns at least one live posting, matching what
    ``tools/resolve_boards.py`` already enforces for seed files.
    """
    if resolver is None:
        from tools.resolve_boards import resolve_companies as resolver

    names = [str(name).strip() for name in companies if str(name).strip()]
    if not names:
        return [], []

    found = resolver(names, platforms, workers=workers, timeout=timeout)
    confirmed: List[dict] = []
    for row in found:
        platform = str(row.get("platform") or "")
        slug = str(row.get("slug") or "")
        if platform not in platforms or not slug:
            continue
        if int(row.get("count") or 0) <= 0:
            continue
        confirmed.append(
            {
                "company": str(row.get("company") or slug),
                "platform": platform,
                "slug": slug,
                "count": int(row.get("count") or 0),
            }
        )

    seen = {row["company"].casefold() for row in confirmed}
    unverified = [name for name in names if name.casefold() not in seen]
    return confirmed, unverified


def boards_by_platform(confirmed: Sequence[dict]) -> Dict[str, List[str]]:
    """Group confirmed slugs into the list key each source reads."""
    grouped: Dict[str, List[str]] = {}
    for row in confirmed:
        bucket = grouped.setdefault(row["platform"], [])
        if row["slug"] not in bucket:
            bucket.append(row["slug"])
    return grouped


def verified_workday(boards: Sequence[str]) -> List[str]:
    """Keep the Workday boards whose seed format is valid, and nothing else.

    A Workday board is ``tenant.wdN/Site``. Guessing one is the mistake this
    guard exists to stop: a bad line costs a request on every sweep and returns
    nothing, so a malformed entry never reaches the file.
    """
    from engine.sources.workday import parse_board

    kept: List[str] = []
    for value in boards or []:
        text = str(value).strip()
        if not text:
            continue
        if parse_board(text) is None:
            raise ValueError(
                f"Workday board {text!r} is not tenant.wdN/Site. "
                "Verify one with: python tools/probe_workday.py \"Employer Name\""
            )
        if text not in kept:
            kept.append(text)
    return kept

def _yaml_list(values: Sequence[str], indent: str = "    ") -> List[str]:
    if not values:
        return [f"{indent}[]"]
    return [f"{indent}- {_quote(value)}" for value in values]


def _quote(value: str) -> str:
    text = str(value)
    if not text:
        return '""'
    if any(char in text for char in ":#'\"{}[]&*?|>%@`"):
        return '"' + text.replace('"', '\\"') + '"'
    return text


def _sources_block(grouped: Dict[str, List[str]], verified: Sequence[dict], workday: Sequence[str] = ()) -> List[str]:
    lines = ["sources:", "  jobspy:", "    # LinkedIn carries most professional roles."]
    lines += [f"    {site}: true" for site in JOBSPY_SITES]
    lines += ["    fetch_descriptions: true", ""]

    totals = {}
    for row in verified:
        totals[row["platform"]] = totals.get(row["platform"], 0) + 1

    for platform, key in BOARD_KEYS.items():
        slugs = grouped.get(platform) or []
        if not slugs:
            continue
        lines.append(f"  {platform}:")
        lines.append("    enabled: true")
        lines.append(f"    {key}:")
        lines += _yaml_list(slugs, indent="      ")
        count = totals.get(platform, 0)
        lines.append(
            f"    # Verified live: {count} board{'s' if count != 1 else ''} answered "
            "with at least one posting."
        )
        lines.append("")

    # An ATS engine left unset reads its bundled seed list, which is tech and
    # law. Leaving it on would spend requests on boards this sector never uses.
    if workday:
        lines.append("  workday:")
        lines.append("    enabled: true")
        lines.append("    boards:")
        lines += _yaml_list(workday, indent="      ")
        lines.append("    # Workday lists 20 postings a page, so pages trades requests")
        lines.append("    # for coverage and max_details bounds the bodies fetched.")
        lines.append("    pages: 3")
        lines.append("    max_details: 15")
        lines.append("    # Each board above was verified live with tools/probe_workday.py.")
        lines.append("")

    unmentioned = [name for name in BOARD_KEYS if name not in grouped]
    for platform in unmentioned:
        lines.append(f"  {platform}:")
        lines.append("    enabled: false")
    if unmentioned:
        lines.append("")
        lines.append(
            "  # No verified board for this sector, so the bundled tech seeds would"
            " only add requests."
        )
        lines.append("")
    return lines


def build_profile(
    *,
    sector_codes: Sequence[str],
    name: str,
    location: str,
    zip_code: str = "",
    radius_miles: int = 25,
    min_salary: int = 0,
    max_queries: int = 12,
    verified: Sequence[dict] = (),
    workday: Sequence[str] = (),
    root: Optional[str] = None,
) -> dict:
    """Assemble the profile dict the writer turns into YAML."""
    plan = sector_catalog.resolve(list(sector_codes), root)
    grouped = boards_by_platform(verified)
    return {
        "name": name,
        "plan": plan,
        "workday": list(workday),
        "search": {
            "sectors": [str(code) for code in sector_codes],
            "location": location,
            "zip": zip_code,
            "radius_miles": int(radius_miles),
            "remote_only": False,
            "include_hybrid": True,
            "min_salary": int(min_salary),
            "max_queries": int(max_queries),
        },
        "skills": list(plan.get("credentials") or []),
        "shifts": list(plan.get("shifts") or []),
        "boards": grouped,
        "verified": list(verified),
    }


def render(profile: dict, *, today: Optional[str] = None) -> str:
    """Render the profile as YAML text with the commenting style the repo uses."""
    plan = profile["plan"]
    search = profile["search"]
    labels = plan.get("sectors") or []
    titles = plan.get("titles") or []
    queries = plan.get("queries") or []
    excludes = plan.get("exclude_titles") or []
    shifts = profile.get("shifts") or []
    verified = profile.get("verified") or []

    sector_line = " + ".join(
        f"{item['code']} {item['name']} ({item['coverage']})" for item in labels
    )
    coverage = ", ".join(f"{item['code']} {item['coverage']}" for item in labels)

    lines: List[str] = []
    lines.append(f"# {profile['name']} — generated by tools/make_sector_profile.py.")
    lines.append(f"# Sector: {sector_line}." if sector_line else "# Sector: none.")
    lines.append(
        f"# {len(queries)} titles become requests, {len(titles)} recognized titles match"
        f" a posting, and {len(excludes)} titles are excluded after matching."
    )
    if verified:
        summary = ", ".join(
            f"{platform} {len(slugs)}" for platform, slugs in profile["boards"].items()
        )
        lines.append(f"# Verified employer boards: {summary}.")
    lines.append("#")
    lines.append(
        "# Change the field with `search.sectors`. Stack codes as [\"29\", \"31\"]."
    )
    lines.append(f"name: {_quote(profile['name'])}")
    lines.append("")
    lines.append("search:")
    lines.append(f"  sectors: [{', '.join(chr(34) + str(code) + chr(34) for code in search['sectors'])}]")
    lines.append(f"  location: {_quote(search['location'])}")
    if search["zip"]:
        lines.append(f'  zip: "{search["zip"]}"')
    if search["radius_miles"]:
        lines.append(f"  radius_miles: {search['radius_miles']}")
    lines.append("")
    lines.append("  # The title list already narrows the sweep, so this usually stays false.")
    lines.append("  remote_only: false")
    lines.append("  include_hybrid: true")
    lines.append(f"  min_salary: {search['min_salary']}")
    lines.append("")
    lines.append(
        f"  # {len(queries)} titles fit the budget of {search['max_queries']}; raise the"
        " budget only if you stack sectors."
    )
    lines.append(f"  max_queries: {search['max_queries']}")
    lines.append("")
    if shifts:
        lines.append("  # The sector names these shifts. Uncomment to keep only the ones")
        lines.append("  # this schedule can cover; a posting that names no shift stays.")
        lines.append(f"  # shifts: [{', '.join(shifts)}]")
        lines.append("")
    lines.append("resume:")
    lines.append("  # Empty path scores on the skills below, so the profile runs on a")
    lines.append("  # fresh checkout with no PDF on disk.")
    lines.append('  path: ""')
    lines.append("  must_have_skills:")
    lines += _yaml_list(profile.get("skills") or [], indent="    ")
    lines.append("  keywords_weight: 1.5")
    lines.append("")
    lines += _sources_block(profile.get("boards") or {}, verified, profile.get("workday") or ())
    lines.append("report:")
    lines.append("  style: cards")
    lines.append("  cards_per_page: 6")
    lines.append("  max_cards: 24")
    lines.append("  destinations: []")
    lines.append("  handoff: true")
    lines.append("")
    lines.append("export:")
    lines.append("  format: pdf,csv,json")
    lines.append("  output_dir: results")
    lines.append("  tracking: true")
    lines.append("")

    if today:
        lines.insert(
            0, f"# Generated {today}. Edit the file by hand; regenerate only to reset it."
        )
    return "\n".join(lines) + "\n"


def sources_config(profile: dict) -> dict:
    """The ``sources`` block the profile will actually read."""
    grouped = profile.get("boards") or {}
    config: dict = {
        "jobspy": {site: True for site in JOBSPY_SITES},
    }
    workday = profile.get("workday") or []
    if workday:
        config["workday"] = {"enabled": True, "boards": list(workday)}
    for platform, key in BOARD_KEYS.items():
        slugs = grouped.get(platform) or []
        if slugs:
            config[platform] = {"enabled": True, key: list(slugs)}
        else:
            config[platform] = {"enabled": False}
    return config


def verify_profile(profile: dict, *, discover=None) -> dict:
    """Read the verified boards once and report what came back.

    Reports four numbers: postings that matched, distinct employers, the
    per-platform split, and postings an excluded title matched (the pipeline
    must drop those). It never writes a result file.
    """
    from engine.discovery import discover_sources as default_discover

    plan = profile["plan"]
    search = profile["search"]
    titles = plan.get("queries") or []
    excludes = plan.get("exclude_titles") or []
    sources = sources_config(profile)

    if not any(sources[platform].get("enabled") for platform in BOARD_KEYS) and not profile.get("workday"):
        return {
            "read": 0,
            "leaked": [],
            "employers": [],
            "counts": {},
            "boards": 0,
            "note": "no verified board to read; this profile runs JobSpy only",
        }

    discover = discover or default_discover
    jobs, counts = discover(
        sources,
        titles=titles,
        location=search["location"],
        remote_only=search["remote_only"],
        include_hybrid=search["include_hybrid"],
        min_salary=search["min_salary"],
        platforms={},
        deduplicate=True,
        skipped=[],
    )

    leaked = [job.get("title") for job in jobs if title_excluded(job.get("title"), excludes)]
    employers = {str(job.get("company") or "").strip() for job in jobs if job.get("company")}
    boards = sum(len(grouped) for grouped in (profile.get("boards") or {}).values())
    boards += len(profile.get("workday") or [])
    return {
        "read": len(jobs),
        "leaked": leaked,
        "employers": sorted(employers),
        "counts": dict(counts or {}),
        "boards": boards,
        "note": "",
    }


def main(argv: Optional[Sequence[str]] = None) -> int:
    from engine.sweep_config import normalize_sources

    parser = argparse.ArgumentParser(
        description="Generate a sector profile, verifying every board it names."
    )
    parser.add_argument("--sector", required=True, help="Sector code, or several codes comma separated")
    parser.add_argument("--name", help="Profile display name; defaults to the sector name")
    parser.add_argument("--location", default="", help="City and state, such as 'New York, NY'")
    parser.add_argument("--zip", default="", help="Postal code used for the radius filter")
    parser.add_argument("--radius", type=int, default=25, help="Radius in miles (default 25)")
    parser.add_argument("--min-salary", type=int, default=0, help="Annual floor (default 0)")
    parser.add_argument("--max-queries", type=int, default=12, help="Request budget (default 12)")
    parser.add_argument("--companies", nargs="*", default=[], help="Employer names to verify")
    parser.add_argument(
        "--workday",
        nargs="*",
        default=[],
        help="Verified Workday boards to write, as tenant.wdN/Site",
    )
    parser.add_argument(
        "--platforms",
        default="greenhouse,lever,workable,ashby",
        help="ATS platforms to probe (default greenhouse,lever,workable,ashby)",
    )
    parser.add_argument("--workers", type=int, default=8, help="Parallel probes (default 8)")
    parser.add_argument("--out", help="Write the profile here; prints it when omitted")
    parser.add_argument("--verify", action="store_true", help="Read one page and report counts")
    args = parser.parse_args(argv)

    codes = [part.strip() for part in str(args.sector).split(",") if part.strip()]
    if not codes:
        print("Name at least one sector code.", file=sys.stderr)
        return 2

    try:
        plan = sector_catalog.resolve(codes)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2

    platforms = [part.strip() for part in args.platforms.split(",") if part.strip()]
    unknown = [name for name in platforms if name not in BOARD_KEYS]
    if unknown:
        print(
            f"Unknown platform(s): {', '.join(unknown)}. Choose from: {', '.join(BOARD_KEYS)}.",
            file=sys.stderr,
        )
        return 2

    verified, unverified = verified_boards(
        args.companies, platforms, workers=args.workers
    )
    for row in verified:
        print(f"  ok   {row['platform']:15} {row['slug']:24} {row['count']} postings")
    for name in unverified:
        print(f"  miss {name}: no board answered with a posting", file=sys.stderr)
    if args.companies and not verified:
        print(
            "No employer board verified. The profile will still run, using JobSpy only. "
            "Try another name spelling, or probe with tools/resolve_boards.py.",
            file=sys.stderr,
        )

    display = args.name or (plan["sectors"][0]["name"] if plan["sectors"] else "Profile")
    try:
        workday_boards = verified_workday(args.workday)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    profile = build_profile(
        sector_codes=codes,
        name=display,
        location=args.location,
        zip_code=args.zip,
        radius_miles=args.radius,
        min_salary=args.min_salary,
        max_queries=args.max_queries,
        verified=verified,
        workday=workday_boards,
    )
    runtime = normalize_sources({"sources": sources_config(profile), "platforms": {}})
    profile["runtime"] = runtime
    text = render(profile, today=date.today().isoformat())

    if args.out:
        target = Path(args.out)
        if not target.is_absolute():
            target = _REPO_ROOT / target
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
        print(f"Wrote {target}")
        print(
            f"  {len(plan.get('queries') or [])} search titles, "
            f"{len(plan.get('titles') or [])} recognized titles, "
            f"{len(plan.get('exclude_titles') or [])} excluded, "
            f"{len(profile['boards'])} verified platforms, "
            f"{len(profile.get('workday') or [])} Workday boards."
        )
    else:
        print(text)

    if args.verify:
        result = verify_profile(profile)
        print("")
        if result["note"]:
            print(f"Verify skipped: {result['note']}.")
            return 0
        print(
            f"Verify: {result['read']} postings matched the sector's search titles "
            f"across {result['boards']} verified boards."
        )
        if result["employers"]:
            print(f"  Employers: {', '.join(result['employers'][:12])}")
        if result["counts"]:
            parts = ", ".join(f"{name} {count}" for name, count in sorted(result["counts"].items()))
            print(f"  By platform: {parts}")
        if result["leaked"]:
            print(
                f"  FAIL: {len(result['leaked'])} excluded title(s) reached the result: "
                + ", ".join(str(title) for title in result["leaked"][:5]),
                file=sys.stderr,
            )
            return 1
        print(f"  Excluded titles: 0 of {len(plan.get('exclude_titles') or [])} leaked.")
        if result["read"] == 0:
            print(
                "  Gap: nothing matched. The sector is real but these engines read no "
                "posting for it yet.",
                file=sys.stderr,
            )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
