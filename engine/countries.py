"""Countries, subdivisions, and their cities.

A job board writes a place the way its own country writes it. ``ON`` is Ontario
in Toronto and California in Los Angeles; ``LA`` is Louisiana in New Orleans and
Laos beside Vientiane. Reading the token without the country is a coin flip, so
this module keeps three tables and answers with evidence:

* ``data/geo/countries.json`` — every ISO 3166-1 country with its name, aliases,
  continent, and currency, plus its ISO 3166-2 subdivisions. Committed, because
  parsing has to work on a fresh checkout with no network.
* ``data/geo/cities.csv`` — GeoNames cities of 15,000 people and up, with the
  country and region each one sits in. Optional, built by
  ``tools/fetch_geo_data.py --global``.
* A fallback for a checkout without the bundle: the US state table that lived in
  ``engine.locations`` before this module, so the American path never changes.

The rule everywhere below is that ambiguity resolves toward the profile's own
country, and a place with no evidence stays unknown rather than getting a guess.
"""

from __future__ import annotations

import csv
import json
import re
import unicodedata
from functools import lru_cache
from pathlib import Path
from typing import Dict, List, Optional, Tuple

GEO_DIR = Path(__file__).resolve().parent.parent / "data" / "geo"
COUNTRIES_PATH = GEO_DIR / "countries.json"
CITIES_PATH = GEO_DIR / "cities.csv"

# The ISO 3166-1 alpha-2 codes, used to tell a country code from a US state code
# in ``_US_STATES_ONLY`` fallbacks. A two-letter token that is a country and not
# a state needs no special case; one that is both is decided by context.
_SKIP_SUBDIVISION_CODES = {"", "NA"}


def place_key(text: object) -> str:
    """Fold a place name to a lookup key, so ``München`` reaches ``munchen``."""
    folded = unicodedata.normalize("NFKD", str(text or "").casefold())
    return re.sub(r"[^a-z]", "", folded.encode("ascii", "ignore").decode("ascii"))


def _load() -> Tuple[Dict, Dict]:
    if not COUNTRIES_PATH.exists():
        return {}, {}
    try:
        payload = json.loads(COUNTRIES_PATH.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}, {}
    countries = payload.get("countries") or {}
    subdivisions = payload.get("subdivisions") or {}
    return countries, subdivisions


COUNTRIES, SUBDIVISIONS = _load()


@lru_cache(maxsize=1)
def _country_index() -> Dict[str, str]:
    """Casefolded country name, alias, or code -> ISO alpha-2."""
    index: Dict[str, str] = {}
    for iso2, row in COUNTRIES.items():
        index.setdefault(place_key(iso2), iso2)
        index.setdefault(place_key(row.get("name")), iso2)
        for alias in row.get("aliases") or []:
            index.setdefault(place_key(alias), iso2)
    return index


@lru_cache(maxsize=1)
def _subdivision_index() -> Tuple[Dict[str, List[str]], Dict[str, Dict[str, str]]]:
    """Two lookups over ISO 3166-2.

    Returns ``(by_token, by_country)``. ``by_token`` maps a casefolded code or
    name to the countries that use it, which is how ``ON`` reaches Canada and
    ``ENG`` reaches the United Kingdom. Numeric codes are dropped: no job board
    writes ``CA.10`` in a location string, and ``10`` is a street number more
    often than a region.
    """
    by_token: Dict[str, List[str]] = {}
    by_country: Dict[str, Dict[str, str]] = {}
    for iso2, codes in SUBDIVISIONS.items():
        table: Dict[str, str] = {}
        for code, name in codes.items():
            code = str(code or "").strip().upper()
            if not code or code in _SKIP_SUBDIVISION_CODES:
                continue
            if not code.isalpha():
                continue
            table[code] = name
            for token in (code, name):
                key = place_key(token)
                if not key:
                    continue
                owners = by_token.setdefault(key, [])
                if iso2 not in owners:
                    owners.append(iso2)
        if table:
            by_country[iso2] = table
    return by_token, by_country


@lru_cache(maxsize=1)
def _city_index() -> Dict[str, List[Tuple[str, str, float, float, int]]]:
    """Casefolded city name -> ``[(country, region, lat, lon, population)]``."""
    if not CITIES_PATH.exists():
        return {}
    rows: Dict[str, List[Tuple[str, str, float, float, int]]] = {}
    try:
        with CITIES_PATH.open(encoding="utf-8") as handle:
            for row in csv.DictReader(handle):
                try:
                    point = (
                        row["country"].strip().upper(),
                        row.get("region", "").strip(),
                        float(row["lat"]),
                        float(row["lon"]),
                        int(row.get("population") or 0),
                    )
                except (KeyError, TypeError, ValueError):
                    continue
                keys = set()
                for name in (row.get("city"), row.get("ascii")):
                    key = place_key(name)
                    if key:
                        keys.add(key)
                for alias in (row.get("alts") or "").split("|"):
                    key = place_key(alias)
                    if key:
                        keys.add(key)
                # GeoNames names the big ones "New York City" and "Mexico City".
                # People search "New York". The short form is the name with the
                # generic suffix dropped, and it costs one extra key per row.
                short = _short_city_name(row.get("city"))
                if short:
                    keys.add(place_key(short))
                for key in keys:
                    bucket = rows.setdefault(key, [])
                    if not bucket or bucket[-1] != point:
                        bucket.append(point)
    except OSError:
        return {}
    return rows


def _short_city_name(name: object) -> str:
    """``New York City`` -> ``New York``; ``Mexico City`` -> ``Mexico``.

    Only a trailing generic suffix is dropped, and only when something remains,
    so ``City of London`` keeps its name and ``Newcastle`` is untouched.
    """
    text = str(name or "").strip()
    if not text:
        return ""
    parts = text.split()
    if len(parts) > 1 and parts[-1].casefold() in {"city", "town", "municipality"}:
        return " ".join(parts[:-1])
    return ""


# Indeed publishes a country site, and JobSpy routes by name. A country missing
# here has no Indeed route at all: the Dominican Republic, Laos, Mali, and Russia
# are among them. The sweep must say so rather than query the American site and
# report nothing. A test walks this table against the installed JobSpy enum, so a
# JobSpy upgrade that adds a country shows up as a failure, not as silence.
JOBSPY_ROUTES = {
    "AE": "united arab emirates", "AR": "argentina", "AT": "austria", "AU": "australia",
    "BD": "bangladesh", "BE": "belgium", "BG": "bulgaria", "BH": "bahrain",
    "BR": "brazil", "CA": "canada", "CH": "switzerland", "CL": "chile",
    "CN": "china", "CO": "colombia", "CR": "costa rica", "CY": "cyprus",
    "CZ": "czechia", "DE": "germany", "DK": "denmark", "EC": "ecuador",
    "EE": "estonia", "EG": "egypt", "ES": "spain", "FI": "finland",
    "FR": "france", "GB": "united kingdom", "GR": "greece", "HK": "hong kong",
    "HR": "croatia", "HU": "hungary", "ID": "indonesia", "IE": "ireland",
    "IL": "israel", "IN": "india", "IT": "italy", "JP": "japan",
    "KR": "south korea", "KW": "kuwait", "LT": "lithuania", "LU": "luxembourg",
    "LV": "latvia", "MA": "morocco", "MT": "malta", "MX": "mexico",
    "MY": "malaysia", "NG": "nigeria", "NO": "norway", "NZ": "new zealand",
    "OM": "oman", "PA": "panama", "PE": "peru", "PH": "philippines",
    "PK": "pakistan", "PL": "poland", "PT": "portugal", "QA": "qatar",
    "RO": "romania", "SA": "saudi arabia", "SE": "sweden", "SG": "singapore",
    "SI": "slovenia", "SK": "slovakia", "TH": "thailand", "TR": "turkey",
    "TW": "taiwan", "UA": "ukraine", "US": "united states", "UY": "uruguay",
    "VE": "venezuela", "VN": "vietnam", "ZA": "south africa",
}

# Boards that only publish in one country. Indeed is handled through
# ``JOBSPY_ROUTES``; these two answer nothing useful anywhere else.
US_ONLY_SITES = frozenset({"zip_recruiter", "glassdoor"})

# Boards that serve a named set of markets and answer nothing outside it.
#
# Measured 2026-12-10 on a New York search, title "Technical Writer": bayt
# returned 20 rows with every location blank or Gulf, naukri returned 17 rows
# naming New Delhi, and bdjobs returned 3 naming Dhaka. None of those 40
# postings survived the location filter, so the three requests per title bought
# nothing and raised the odds of a 429 on the boards that do deliver.
#
# The table stays short on purpose: a board joins it only when a run showed it
# returns nothing for the market being searched, and the evidence lives in
# ``board_health``. Listing a board here by guesswork would silently shrink
# coverage, which is the failure this whole audit exists to prevent.
BOARD_MARKETS = {
    "bayt": frozenset({"AE", "BH", "EG", "JO", "KW", "LB", "OM", "QA", "SA"}),
    "naukri": frozenset({"IN"}),
    "bdjobs": frozenset({"BD"}),
}


def board_markets(board: object) -> frozenset:
    """The markets one board publishes in, or an empty set when it is global."""
    return BOARD_MARKETS.get(str(board or "").strip().lower(), frozenset())


def board_serves(board: object, iso2: object) -> bool:
    """True when ``board`` can answer a search in ``iso2``.

    A board missing from ``BOARD_MARKETS`` is treated as global, and so is a
    search whose country the sweep could not resolve: dropping a board on an
    unknown country would lose reach for no measured reason.
    """
    markets = board_markets(board)
    if not markets:
        return True
    code = str(iso2 or "").strip().upper()
    if not code:
        return True
    return code in markets


def market_label(board: object) -> str:
    """A readable list of the markets one board serves, for a skip message."""
    markets = board_markets(board)
    if not markets:
        return ""
    names = [country_name(code) or code for code in sorted(markets)]
    if len(names) == 1:
        return names[0]
    return ", ".join(names[:-1]) + f" and {names[-1]}"


def indeed_route(iso2: object) -> str:
    """The country name JobSpy's Indeed scraper accepts, or ``""``."""
    return JOBSPY_ROUTES.get(str(iso2 or "").strip().upper(), "")


def has_indeed_route(iso2: object) -> bool:
    return bool(indeed_route(iso2))


# Adzuna publishes one job index per country on the path
# ``/v1/api/jobs/{code}/search/{page}``. The code is the ISO alpha-2 in lower
# case. A country outside this list has no Adzuna site, and the adapter says so
# rather than asking the American index for a Berlin search.
ADZUNA_ROUTES = frozenset(
    {
        "at", "au", "be", "br", "ca", "ch", "de", "es", "fr", "gb",
        "in", "it", "mx", "nl", "nz", "pl", "sg", "us", "za",
    }
)


def adzuna_route(iso2: object) -> str:
    """The country segment Adzuna's API takes, or ``""`` when it has no site."""
    code = str(iso2 or "").strip().lower()
    return code if code in ADZUNA_ROUTES else ""


def has_adzuna_route(iso2: object) -> bool:
    return bool(adzuna_route(iso2))


def has_countries() -> bool:
    """True when the committed country table is present."""
    return bool(COUNTRIES)


def country_code(text: object) -> str:
    """Return the ISO alpha-2 code for a country name, alias, or code."""
    return _country_index().get(place_key(text), "")


def country_name(iso2: object) -> str:
    row = COUNTRIES.get(str(iso2 or "").strip().upper()) or {}
    return str(row.get("name") or "")


def currency(iso2: object) -> str:
    row = COUNTRIES.get(str(iso2 or "").strip().upper()) or {}
    return str(row.get("currency") or "")


def continent(iso2: object) -> str:
    row = COUNTRIES.get(str(iso2 or "").strip().upper()) or {}
    return str(row.get("continent") or "")


def uses_imperial_distance(iso2: object) -> bool:
    """The United States is the only country whose job boards post miles."""
    return str(iso2 or "").strip().upper() == "US"


def subdivisions(iso2: object) -> Dict[str, str]:
    """ISO 3166-2 codes and names for one country, empty when unknown."""
    return dict(SUBDIVISIONS.get(str(iso2 or "").strip().upper()) or {})


def subdivision_country(token: object) -> str:
    """The single country that owns this subdivision token, else ``""``."""
    owners = _subdivision_index()[0].get(place_key(token), [])
    return owners[0] if len(owners) == 1 else ""


def subdivision_candidates(token: object) -> List[str]:
    """Every country that uses this token as a subdivision."""
    return list(_subdivision_index()[0].get(place_key(token), []))


def resolve_region(token: object, country_hint: str = "", us_states: Optional[Dict[str, str]] = None) -> Tuple[str, str]:
    """Read a region token as ``(code, country)``.

    Priority, highest first:

    1. A subdivision of the profile's own country. ``ON`` under a Canadian
       profile is Ontario, and ``ENG`` under a British one is England.
    2. A US state when the profile is American or names no country. This keeps
       ``Los Angeles, CA`` and ``New York, NY`` reading as they always have.
    3. A subdivision that exactly one country uses, when nothing else is known.

    A token that belongs to a different country than the profile's own returns
    nothing. ``PA`` under a German hint is neither Pennsylvania nor Panama; it
    is a word the German string does not need.
    """
    key = place_key(token)
    if not key:
        return "", ""
    hint = str(country_hint or "").strip().upper()
    upper = re.sub(r"[^A-Za-z]", "", str(token or "")).upper()

    codes = SUBDIVISIONS.get(hint) or {}
    if codes:
        if upper in codes:
            return upper, hint
        for code, name in codes.items():
            if place_key(name) == key:
                return code, hint
        return "", ""

    if upper and us_states and hint in ("", "US") and upper in us_states:
        return upper, "US"

    # A country name is never a region. ISO 3166-2:CN carries Hong Kong and
    # Macau as subdivisions, so without this guard ``Kowloon, Hong Kong`` reads
    # as a Chinese region instead of a Hong Kong address.
    if country_code(token):
        return "", ""

    owners = _subdivision_index()[0].get(key, [])
    if len(owners) == 1:
        for code, name in SUBDIVISIONS.get(owners[0], {}).items():
            if code == upper or place_key(name) == key:
                return code, owners[0]
    return "", ""


def city_candidates(name: object) -> List[Tuple[str, str, float, float, int]]:
    """Every country and region where a city of this name sits."""
    return list(_city_index().get(place_key(name), []))


def city_points() -> Dict[str, List[Tuple[str, str, float, float, int]]]:
    """The whole city index, for a radius expansion that needs every city."""
    return _city_index()


@lru_cache(maxsize=1)
def city_centres() -> Tuple[Tuple[str, str, float, float, int], ...]:
    """Every city once, under its own name, for a radius expansion.

    The search index carries aliases and ASCII spellings, which are right for
    reading a place name and wrong for listing places: ``nyc`` would appear as
    ``Nyc, New York``. This reads the primary name column only.
    """
    if not CITIES_PATH.exists():
        return ()
    centres: List[Tuple[str, str, float, float, int]] = []
    try:
        with CITIES_PATH.open(encoding="utf-8") as handle:
            for row in csv.DictReader(handle):
                name = str(row.get("city") or "").strip()
                if not name:
                    continue
                try:
                    centres.append(
                        (
                            name,
                            row.get("region", "").strip(),
                            float(row["lat"]),
                            float(row["lon"]),
                            int(row.get("population") or 0),
                        )
                    )
                except (KeyError, TypeError, ValueError):
                    continue
    except OSError:
        return ()
    return tuple(centres)


def agrees_with_region(name: object, region_token: object) -> List[Tuple[str, str, float, float, int]]:
    """Candidates for ``name`` whose own region the string also names.

    ``Berlin, CT`` carries ``CT``; among the Berlins only an American one in
    Connecticut agrees, which is the evidence that keeps a US town from reading
    as a German city. The region token may be a subdivision code, a subdivision
    name, or the country's own code.
    """
    candidates = city_candidates(name)
    token = str(region_token or "").strip()
    if not candidates or not token:
        return []
    key = place_key(token)
    matched: List[Tuple[str, str, float, float, int]] = []
    for candidate in candidates:
        country, region = candidate[0], candidate[1]
        codes = SUBDIVISIONS.get(country) or {}
        region_key = place_key(region)
        if key and key == place_key(country):
            matched.append(candidate)
            continue
        code, owner = resolve_region(token, country)
        if not code or owner != country:
            continue
        name_key = place_key(codes.get(code, ""))
        if name_key and region_key and (name_key == region_key or region_key.startswith(name_key)):
            matched.append(candidate)
    return matched


def country_of_city(name: object, region_token: object = "") -> str:
    """The country a city name points at, or ``""`` when the data cannot say.

    A region the string already named picks among several candidates, then the
    one country that owns the name, otherwise nothing. Never the most populous
    guess.
    """
    matched = agrees_with_region(name, region_token)
    if matched:
        countries = {candidate[0] for candidate in matched}
        return countries.pop() if len(countries) == 1 else ""
    return sole_city_country(name)


def sole_city_country(name: object) -> str:
    """The one country a bare city name belongs to, else ``""``.

    ``Berlin`` is German, ``Vientiane`` is Laotian, and ``London`` is not one
    country at all, so London answers nothing.
    """
    countries = {candidate[0] for candidate in city_candidates(name)}
    return countries.pop() if len(countries) == 1 else ""


def foreign_city_country(name: object, target: str) -> str:
    """The country a bare city name points at, when it points away from ``target``.

    A city the table cannot place returns ``""``, so the posting stays. A city
    that sits in the target country or in several countries including it also
    returns ``""``.
    """
    target = str(target or "").strip().upper()
    if not target:
        return ""
    candidates = city_candidates(name)
    if not candidates:
        return ""
    countries = {candidate[0] for candidate in candidates}
    if target in countries or len(countries) != 1:
        return ""
    return countries.pop()
