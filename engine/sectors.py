"""Sector catalogue: the SOC major groups as search packs.

Sweepy's engine layer is already vertical-agnostic. What made it tech-only was
the data: 619 tech company slugs and a profile written for a technical writer.
A warehouse manager needs different titles, different synonyms, and a list of
titles that must never appear.

This module turns the files in ``data/sectors/`` into the flat lists the engine
already understands. The engine never learns what a sector is.

Why the 23 SOC major groups: it is the federal taxonomy, it is public domain,
and it does not drift the way a hand-written list of "industries" does.

Two lists come out of a sector selection, and keeping them apart matters:

* ``queries`` — the small set sent to query engines. One request per title per
  location, so this has to stay small.
* ``titles`` — the larger set used to *recognize* a posting. It carries every
  alias, so a search for ``warehouse manager`` still keeps a posting titled
  ``Distribution Center Manager``. It costs nothing because it never becomes a
  request.

``exclude_titles`` keeps the widened set honest. "Manager" alone would pull in
account managers and property managers by the hundred.
"""

from __future__ import annotations

import re
from functools import lru_cache
from pathlib import Path
from typing import Dict, Iterable, List, Optional

from engine import locales as _locales

SECTOR_DIR = Path(__file__).resolve().parent.parent / "data" / "sectors"

# Canonical SOC major groups, in taxonomy order. The names and codes are from
# the Standard Occupational Classification published by the Bureau of Labor
# Statistics. ``coverage`` records how much of each group's hiring actually
# publishes machine-readable listings; a thin sector gets labeled in the run
# log rather than passed off as a dead market.
SECTOR_GROUPS: Dict[str, str] = {
    "11": "Management",
    "13": "Business and Financial Operations",
    "15": "Computer and Mathematical",
    "17": "Architecture and Engineering",
    "19": "Life, Physical, and Social Science",
    "21": "Community and Social Service",
    "23": "Legal",
    "25": "Educational Instruction and Library",
    "27": "Arts, Design, Entertainment, Sports, and Media",
    "29": "Healthcare Practitioners and Technical",
    "31": "Healthcare Support",
    "33": "Protective Service",
    "35": "Food Preparation and Serving Related",
    "37": "Building and Grounds Cleaning and Maintenance",
    "39": "Personal Care and Service",
    "41": "Sales and Related",
    "43": "Office and Administrative Support",
    "45": "Farming, Fishing, and Forestry",
    "47": "Construction and Extraction",
    "49": "Installation, Maintenance, and Repair",
    "51": "Production",
    "53": "Transportation and Material Moving",
    "55": "Military Specific",
}

# Groups whose hiring largely runs on channels that publish nothing
# machine-readable: union halls, walk-ins, state workforce offices, paper. Every
# file records its own ``coverage``; ``low`` is the signal that a short list
# means "thin market to read", not "nobody is hiring".


def _read_yaml(path: Path) -> dict:
    import yaml

    with path.open(encoding="utf-8") as handle:
        return yaml.safe_load(handle) or {}


def _dedupe(values: Iterable[str]) -> List[str]:
    """Drop repeats while keeping the first spelling and the order."""
    seen = set()
    out: List[str] = []
    for value in values:
        text = str(value or "").strip()
        if not text:
            continue
        key = text.casefold()
        if key in seen:
            continue
        seen.add(key)
        out.append(text)
    return out


@lru_cache(maxsize=8)
def _load_all(root: Optional[str] = None) -> Dict[str, dict]:
    """Read every sector file once. Keyed by the directory so tests can point elsewhere."""
    directory = Path(root) if root else SECTOR_DIR
    sectors: Dict[str, dict] = {}
    for code in SECTOR_GROUPS:
        path = directory / f"{code}.yaml"
        if not path.exists():
            continue
        data = _read_yaml(path)
        data.setdefault("sector", code)
        data.setdefault("name", SECTOR_GROUPS[code])
        data["titles"] = _dedupe(data.get("titles") or [])
        if not data["titles"]:
            continue
        sectors[code] = data
    return sectors


def available_codes(root: Optional[str] = None) -> List[str]:
    return [code for code in SECTOR_GROUPS if code in _load_all(root)]


def catalog(root: Optional[str] = None) -> List[dict]:
    """Every sector this checkout ships, for the wizard and the docs."""
    sectors = _load_all(root)
    rows = []
    for code, name in SECTOR_GROUPS.items():
        data = sectors.get(code)
        if not data:
            continue
        rows.append(
            {
                "code": code,
                "name": data.get("name") or name,
                "coverage": data.get("coverage", "medium"),
                "titles": list(data["titles"]),
                "queries": len(data["titles"]),
                "aliases": sum(len(v or []) for v in (data.get("aliases") or {}).values()),
            }
        )
    return rows


def _expand_spec(codes, root: Optional[str]) -> List[str]:
    """Turn ``"all"``, ``"53,43"``, or a list into sector codes."""
    if codes in (None, "", []):
        return []
    if isinstance(codes, str):
        text = codes.strip()
        if text.casefold() in {"all", "*", "every"}:
            return available_codes(root)
        parts = [part.strip() for part in re.split(r"[,;]", text)]
    else:
        parts = [str(part).strip() for part in codes]

    resolved: List[str] = []
    for part in parts:
        if not part:
            continue
        key = part.split("-")[0].zfill(2) if part.split("-")[0].isdigit() else part
        if key.casefold() in {"all", "*", "every"}:
            resolved.extend(available_codes(root))
            continue
        if key not in SECTOR_GROUPS:
            raise ValueError(
                f"Unknown sector {part!r}. Choose one of: {', '.join(SECTOR_GROUPS)}."
            )
        resolved.append(key)
    return _dedupe(resolved)


def _prune_excludes(excludes: Iterable[str], titles: Iterable[str]) -> List[str]:
    """Drop an exclude that another selected sector actually asked for.

    Sector 53 excludes ``case manager`` because it is a different job. Sector 21
    wants it. Selecting both must keep social-work case managers, so an exclude
    only survives when no wanted title overlaps it.
    """
    wanted = [str(title).casefold() for title in titles if str(title).strip()]
    kept: List[str] = []
    for term in _dedupe(excludes):
        needle = term.casefold()
        if any(needle in title or title in needle for title in wanted):
            continue
        kept.append(term)
    return kept


def resolve(codes, root: Optional[str] = None) -> dict:
    """Merge one or more sectors into the lists the engine consumes.

    Returns ``queries`` (small, sent to query engines), ``titles`` (large, used
    to recognize a posting), ``exclude_titles``, and the metadata the log and
    the report need.
    """
    selected = _expand_spec(codes, root)
    sectors = _load_all(root)
    missing = [code for code in selected if code not in sectors]
    if missing:
        names = ", ".join(f"{code} ({SECTOR_GROUPS.get(code, '?')})" for code in missing)
        raise ValueError(
            f"No sector file for {names}. Run from a full checkout, or pick a sector from: "
            f"{', '.join(available_codes(root))}."
        )

    queries: List[str] = []
    match_titles: List[str] = []
    excludes: List[str] = []
    credentials: List[str] = []
    shifts: List[str] = []
    aliases: Dict[str, List[str]] = {}
    labels: List[dict] = []
    locale_blocks: Dict[str, Dict[str, Dict[str, List[str]]]] = {}

    for code in selected:
        data = sectors[code]
        titles = list(data["titles"])
        queries.extend(titles)

        # Local titles stay scoped like aliases: a German sales word can only
        # enter through the canonical title it belongs to.
        for locale, block in (data.get("locales") or {}).items():
            merged = locale_blocks.setdefault(str(locale), {"search": {}, "match": {}})
            for mode in ("search", "match"):
                for canonical, terms in (block.get(mode) or {}).items():
                    bucket = merged[mode].setdefault(str(canonical), [])
                    bucket.extend(str(term) for term in (terms or []) if str(term).strip())

        # Aliases stay scoped to the title they belong to, so a warehouse alias
        # can never widen a nursing search.
        sector_aliases = data.get("aliases") or {}
        for canonical in titles:
            match_titles.append(canonical)
            scoped = _dedupe(sector_aliases.get(canonical) or [])
            if scoped:
                aliases[canonical] = scoped
                match_titles.extend(scoped)

        excludes.extend(data.get("exclude_titles") or [])
        group_credentials = data.get("credentials") or {}
        credentials.extend(group_credentials.get("common") or [])
        shifts.extend(data.get("shifts") or [])
        labels.append(
            {
                "code": code,
                "name": data.get("name") or SECTOR_GROUPS[code],
                "coverage": data.get("coverage", "medium"),
                "notes": data.get("notes", ""),
            }
        )

    match_titles = _dedupe(match_titles)
    return {
        "sectors": labels,
        "queries": _dedupe(queries),
        "titles": match_titles,
        "exclude_titles": _prune_excludes(excludes, match_titles),
        "aliases": aliases,
        "credentials": _dedupe(credentials),
        "shifts": _dedupe(shifts),
        "locales": locale_blocks,
    }


def _country_locale(search: dict) -> str:
    """The locale a search should use: written, or inferred from the country.

    ``search.locale`` wins so a searcher can ask for English titles in Madrid.
    Otherwise the country decides, and a country with no settled title language
    leaves it empty, which keeps the English canonicals exactly as they are.
    """
    explicit = str(search.get("locale") or "").strip()
    if explicit:
        return explicit
    country = str(search.get("country") or "").strip().upper()
    if not country:
        # Lazy import: locations reads the country registry, and this module
        # must stay importable on its own.
        try:
            from engine.locations import country_for_search

            country = country_for_search(search.get("location"), "")
        except Exception:  # noqa: BLE001 - a place we cannot read is not an error
            country = ""
    return _locales.for_country(country)


def plan_search(search: dict, root: Optional[str] = None) -> dict:
    """Turn a profile's ``search`` block into the lists the engine consumes.

    Handles three routes to a wider title list: a sector selection, a manual
    ``title_aliases`` map, and the local titles of the profile's locale. Returns
    ``titles`` (what counts as a match), ``queries`` (what becomes a request),
    ``extra_queries`` (local titles and hand-written aliases, which get a small
    budget of their own), and ``exclude_titles``.
    """
    explicit = [str(title) for title in (search.get("titles") or []) if str(title).strip()]
    spec = search.get("sectors") or ([search["sector"]] if search.get("sector") else [])
    resolved = resolve(spec, root) if spec else {}

    match = list(explicit)
    queries = list(explicit)
    excludes = list(search.get("exclude_titles") or [])
    extra_queries: List[str] = []

    if resolved:
        match.extend(resolved.get("titles") or [])
        queries.extend(resolved.get("queries") or [])
        excludes.extend(resolved.get("exclude_titles") or [])

    # A manual alias map is scoped the same way a sector's map is: the aliases
    # widen one title, and only that title. They are also searched, because the
    # profile author chose those words; leaving them match-only meant a title a
    # posting is filtered against was never asked of any board.
    for canonical, aliases in (search.get("title_aliases") or {}).items():
        key = str(canonical or "").strip()
        if not key:
            continue
        match.append(key)
        if key.casefold() not in {query.casefold() for query in queries}:
            queries.append(key)
        for alias in aliases or []:
            term = str(alias).strip()
            if not term:
                continue
            match.append(term)
            if term.casefold() not in {query.casefold() for query in queries}:
                extra_queries.append(term)

    # Local titles: a term enters only through a canonical title the search
    # already carries, so selecting healthcare never inherits a sales word.
    locale = _country_locale(search)
    block = (resolved.get("locales") or {}).get(locale) if locale else None
    if block:
        known = {title.casefold() for title in match}
        for mode in ("search", "match"):
            for canonical, terms in (block.get(mode) or {}).items():
                if str(canonical).casefold() not in known:
                    continue
                for term in terms:
                    match.append(term)
                    if mode == "search":
                        extra_queries.append(term)

    match = _dedupe(match)
    taken = {query.casefold() for query in queries}
    extra_queries = [term for term in _dedupe(extra_queries) if term.casefold() not in taken]
    return {
        "titles": match,
        "queries": _dedupe(queries),
        "extra_queries": extra_queries,
        "locale": locale if block else "",
        "exclude_titles": _prune_excludes(excludes, match),
        "sectors": resolved.get("sectors") or [],
        "credentials": resolved.get("credentials") or [],
        "shifts": resolved.get("shifts") or [],
    }


def describe(result: dict) -> str:
    """A one-line label for the run log."""
    labels = result.get("sectors") or []
    if not labels:
        return "no sector"
    parts = [f"{item['code']} {item['name']} ({item['coverage']})" for item in labels]
    return " + ".join(parts)


def thin(result: dict) -> List[dict]:
    """Sectors whose hiring mostly happens off the open web."""
    return [item for item in (result.get("sectors") or []) if item.get("coverage") == "low"]
