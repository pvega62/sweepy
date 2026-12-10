from __future__ import annotations

import os
from typing import List, Optional, Set

from engine.sources.ashby import fetch_ashby_org
from engine.sources.builtinnyc import fetch_builtin
from engine.sources.computrabajo import (
    base_url as computrabajo_base_url,
)
from engine.sources.computrabajo import (
    fetch_computrabajo,
)
from engine.sources.computrabajo import (
    search_path as computrabajo_search_path,
)
from engine.sources.greenhouse import fetch_greenhouse_board
from engine.sources.lever import fetch_lever_company
from engine.sources.locale_boards import (
    LOCALE_SITES,
    fetch_locale_site,
    searches_head_word,
    site_aliases,
    site_timeout,
)
from engine.sources.locale_boards import (
    city_hint as locale_city_hint,
)
from engine.sources.locale_boards import (
    place_state as locale_place_state,
)
from engine.sources.locale_boards import (
    serves_place as locale_serves_place,
)
from engine.sources.locale_boards import (
    sites_for as locale_sites_for,
)
from engine.sources.personio import fetch_personio_tenant
from engine.sources.recruitee import fetch_recruitee_tenant
from engine.sources.rippling import fetch_rippling_slug
from engine.sources.smartrecruiters import fetch_smartrecruiters_slug
from engine.sources.workable import fetch_workable_slug
from engine.sources.workday import fetch_workday_board, load_workday_boards

_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATA_DIR = os.path.join(_ROOT, "data", "sources")
HARVESTED_DIR = DATA_DIR


def _load_lines(filename: str, base_dir: Optional[str] = None) -> List[str]:
    path = os.path.join(base_dir or DATA_DIR, filename)
    if not os.path.exists(path):
        return []
    items: List[str] = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            # A trailing '# note' stays out of the value, so a seed file can
            # carry a posting count or a date beside each entry.
            line = line.split("#", 1)[0].strip()
            if line:
                items.append(line)
    return items


def load_harvested(platform: str) -> List[str]:
    return _load_lines(f"{platform}_harvested.txt", base_dir=HARVESTED_DIR)


def load_discovered(platform: str) -> List[str]:
    """Tenants a discovery run confirmed, kept apart from the curated seeds.

    A sweep reads this pool even when ``sources.seed_lists.enabled`` is false,
    because it is the user's own output rather than a bundled default. Hiding it
    behind the seed-list gate would strand the seedless profiles the discovery
    work exists for.
    """
    return _load_lines(f"{platform}_discovered.txt", base_dir=HARVESTED_DIR)


def merge_discovered(tenants: List[str], platform: str) -> List[str]:
    """Append the discovered pool to a board list, preserving order and case-insensitive dedupe."""
    merged = list(tenants)
    seen = {str(value).casefold() for value in merged}
    for slug in load_discovered(platform):
        if slug.casefold() not in seen:
            seen.add(slug.casefold())
            merged.append(slug)
    return merged


def _country_set(country: str) -> Optional[Set[str]]:
    """The country tags a harvest line may carry, or ``None`` for no filter.

    Mirrors ``_values_for_country`` with ``include_untagged=False``, which is what
    the harvested pool has always used: the pool does not know where an untagged
    board hires, so reading it costs a request the area filter throws away.
    """
    wanted = str(country or "").strip().upper()
    if not wanted:
        return None
    return {wanted, "ALL"}


def _serves_sector(entry: dict, wanted: Set[str]) -> bool:
    """Whether a seed line is worth reading for the sectors a profile selected.

    A line that declares the sectors it serves is read only for those. A line
    that declares none is read only when the profile named no sector at all: an
    untagged employer says nothing about what it hires for, and guessing would
    bring back the noise the tag exists to remove.
    """
    if not wanted:
        return True
    return bool(entry.get("sectors") & wanted)


def merge_harvested(
    curated: List[str],
    platform: str,
    country: str = "",
    sectors=None,
) -> List[str]:
    """Merge the harvested pool into a curated seed list.

    A harvested line can carry the same country tag a curated seed can. With a
    country named, a line tagged for another country stays out, and an untagged
    line stays out too: the pool does not know where that board hires, and
    reading it costs a request the area filter then throws away. A Singapore
    sweep read three German Personio boards and reported 63 postings it dropped
    one line later, which is what this rule stops.

    ``sectors`` narrows the pool the same way the curated list is narrowed, so a
    sector-scoped platform cannot be re-broadened by its own harvest output.
    """
    wanted = {str(code).strip() for code in (sectors or []) if str(code).strip()}
    allowed = _country_set(country)
    seen = {s.casefold() for s in curated}
    merged = list(curated)
    entries = _load_seed_entries(f"{platform}_harvested.txt", base_dir=HARVESTED_DIR)
    for entry in entries:
        if allowed is not None and entry["country"] not in allowed:
            continue
        if not _serves_sector(entry, wanted):
            continue
        slug = entry["value"]
        if slug.casefold() not in seen:
            seen.add(slug.casefold())
            merged.append(slug)
    return merged


def load_ashby_orgs(country: str = "") -> List[str]:
    return _values_for_country(
        _load_seed_entries("ashby_orgs.txt"), country, include_untagged=True
    )


def load_workable_slugs(country: str = "") -> List[str]:
    return _values_for_country(
        _load_seed_entries("workable_slugs.txt"), country, include_untagged=True
    )


def load_smartrecruiters_slugs(country: str = "", sectors=None) -> List[str]:
    """SmartRecruiters identifiers, narrowed to the profile's sectors.

    The platform skews toward employers with huge hourly workforces: the
    bundled list is inspection, security, facilities, hotels, and global
    manufacturers, and reading it for a technical-writing profile cost 18
    seconds and roughly 14,000 postings for 2 matches. A line may carry a
    ``sect:53,43`` tag naming the sectors it serves, and a profile that selected
    sectors reads only the lines that serve them. A profile that selected none
    reads every line, which is the behaviour before this rule existed.
    """
    wanted = {str(code).strip() for code in (sectors or []) if str(code).strip()}
    entries = [
        entry
        for entry in _load_seed_entries("smartrecruiters_slugs.txt")
        if _serves_sector(entry, wanted)
    ]
    return _values_for_country(entries, country, include_untagged=True)


def load_greenhouse_boards(broad: bool = False, country: str = "") -> List[str]:
    if broad:
        broad_items = _load_lines("greenhouse_slugs_broad.txt")
        if broad_items:
            return broad_items
    return _values_for_country(
        _load_seed_entries("greenhouse_boards.txt"), country, include_untagged=True
    )


def load_lever_companies(country: str = "") -> List[str]:
    return _values_for_country(
        _load_seed_entries("lever_companies.txt"), country, include_untagged=True
    )


def load_openroles_companies(country: str = "") -> List[str]:
    """Boards OpenRoles reads when a profile enables it without a company list."""
    return _values_for_country(
        _load_seed_entries("openroles_companies.txt"), country, include_untagged=True
    )


def load_builtin_categories() -> List[str]:
    return _load_lines("builtin_categories.txt")


def _load_seed_entries(filename: str, base_dir: Optional[str] = None) -> List[dict]:
    """Read a seed file and keep each line's country tag.

    A line is ``value  # note``, and a two-letter tag at the end of the note
    names the country the tenant hires in: ``westwing  # 63 positions, full
    text, DE``. A line with no tag claims no country.
    """
    path = os.path.join(base_dir or DATA_DIR, filename)
    if not os.path.exists(path):
        return []
    entries: List[dict] = []
    with open(path, "r", encoding="utf-8") as f:
        for raw in f:
            head, _, note = raw.partition("#")
            value = head.strip()
            if not value:
                continue
            fields = [part.strip() for part in note.split(",") if part.strip()]
            country = ""
            sectors = set()
            if fields:
                tail = fields[-1]
                if tail.upper() == "ALL" or (len(tail) == 2 and tail.isalpha() and tail.isupper()):
                    country = tail.upper()
            for field in fields:
                if field.lower().startswith("sect:"):
                    sectors = {
                        code.strip()
                        for code in field.split(":", 1)[1].split("+")
                        if code.strip()
                    }
            entries.append(
                {
                    "value": value,
                    "country": country,
                    "note": note.strip(),
                    "sectors": sectors,
                }
            )
    return entries


def _values_for_country(
    entries: List[dict], country: str, *, include_untagged: bool = False
) -> List[str]:
    """Keep the seeds tagged for one country (or ``ALL``); with no country, keep them all."""
    wanted = str(country or "").strip().upper()
    if not wanted:
        return [entry["value"] for entry in entries]
    allowed = {wanted, "ALL"}
    if include_untagged:
        allowed.add("")
    return [entry["value"] for entry in entries if entry["country"] in allowed]


def load_recruitee_tenants(country: str = "") -> List[str]:
    return _values_for_country(_load_seed_entries("recruitee_tenants.txt"), country)


def load_personio_tenants(country: str = "") -> List[str]:
    return _values_for_country(_load_seed_entries("personio_tenants.txt"), country)


def load_rippling_slugs(country: str = "") -> List[str]:
    return _values_for_country(_load_seed_entries("rippling_slugs.txt"), country)


# Readers whose seed list drops the lines tagged for another country. The
# others read their whole list for every profile, so their count is a constant.
_COUNTRY_SEEDED = ("workday", "personio", "recruitee", "rippling")


def _seed_row(reader: str, label: str, seeds: List, country: str) -> dict:
    return {
        "id": reader,
        "label": label,
        "seeds": len(seeds),
        "country_filtered": reader in _COUNTRY_SEEDED and bool(country),
    }


def seed_catalog(country: str = "") -> List[dict]:
    """Count the seed lines each native reader would read for one country.

    The counts follow the discovery path, where a harvested pool merges into
    the curated list and a country-filtered reader keeps only the lines tagged
    for that country. Workday reads its own JSON seed file.
    """
    code = str(country or "").strip().upper()
    return [
        _seed_row(
            "greenhouse",
            "Greenhouse",
            merge_harvested(load_greenhouse_boards(country=code), "greenhouse", code),
            code,
        ),
        _seed_row("ashby", "Ashby", merge_harvested(load_ashby_orgs(code), "ashby", code), code),
        _seed_row("lever", "Lever", merge_harvested(load_lever_companies(code), "lever", code), code),
        _seed_row(
            "workable",
            "Workable",
            merge_harvested(load_workable_slugs(code), "workable", code),
            code,
        ),
        _seed_row(
            "smartrecruiters",
            "SmartRecruiters",
            merge_harvested(load_smartrecruiters_slugs(code), "smartrecruiters", code),
            code,
        ),
        _seed_row("workday", "Workday", load_workday_boards(country=code), code),
        _seed_row(
            "personio",
            "Personio",
            merge_harvested(load_personio_tenants(code), "personio", code),
            code,
        ),
        _seed_row(
            "recruitee",
            "Recruitee",
            merge_harvested(load_recruitee_tenants(code), "recruitee", code),
            code,
        ),
        _seed_row(
            "rippling",
            "Rippling",
            merge_harvested(load_rippling_slugs(code), "rippling", code),
            code,
        ),
    ]


__all__ = [
    "fetch_ashby_org",
    "fetch_workable_slug",
    "fetch_smartrecruiters_slug",
    "fetch_recruitee_tenant",
    "fetch_personio_tenant",
    "fetch_rippling_slug",
    "fetch_greenhouse_board",
    "fetch_lever_company",
    "fetch_builtin",
    "fetch_computrabajo",
    "computrabajo_base_url",
    "computrabajo_search_path",
    "LOCALE_SITES",
    "fetch_locale_site",
    "locale_sites_for",
    "locale_city_hint",
    "locale_place_state",
    "locale_serves_place",
    "searches_head_word",
    "site_aliases",
    "site_timeout",
    "fetch_workday_board",
    "load_workday_boards",
    "load_ashby_orgs",
    "load_workable_slugs",
    "load_smartrecruiters_slugs",
    "load_recruitee_tenants",
    "load_personio_tenants",
    "load_rippling_slugs",
    "load_greenhouse_boards",
    "load_lever_companies",
    "load_openroles_companies",
    "load_builtin_categories",
    "load_harvested",
    "merge_harvested",
    "load_discovered",
    "merge_discovered",
    "seed_catalog",
]
