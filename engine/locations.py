"""Location parsing and filtering.

Tonight's New York run surfaced 68 distinct location strings for 225 postings,
including ``In-Office``, ``Mid level``, and ``HQ - Sunnyvale (Office)`` sitting
in the location field. Others packed several cities into one string:
``San Francisco, CA • New York, NY``. Nothing compared any of it to the place
the user asked for, so 102 of 225 postings arrived from outside the metro.

This module turns those strings into comparable parts, then decides whether a
posting belongs in the requested area. It never guesses: anything it cannot
parse is marked ``unknown`` and reported, not silently dropped.
"""

from __future__ import annotations

import csv
import math
import re
import unicodedata
from functools import lru_cache
from pathlib import Path
from typing import Dict, Iterable, List, Optional

from engine import countries as _registry

GEO_DIR = Path(__file__).resolve().parent.parent / "data" / "geo"
POSTAL_DIR = GEO_DIR / "postal"

# Workplace markers that occupy the location field on some boards.
_REMOTE_RE = re.compile(r"\b(remote|work\s*from\s*home|wfh|anywhere)\b", re.I)
_HYBRID_RE = re.compile(r"\bhybrid\b", re.I)
_ONSITE_RE = re.compile(
    r"\b(in[\s-]*office|on[\s-]*site|onsite|in[\s-]*person|office[\s-]*based|office)\b", re.I
)

# Board vendor prefixes that sit in front of the real city.
_HQ_PREFIX_RE = re.compile(r"^(?:hq|headquarters|h\.q\.)\s*[-–—:]\s*", re.I)

# Seniority words that boards put in the location slot. They are not places.
_SENIORITY_RE = re.compile(
    r"^(?:mid|junior|senior|entry|lead|principal|staff|intern|graduate)[\s-]*"
    r"(?:level|seniority)?$",
    re.I,
)

# Visual separators used to pack several cities into one field. A bare
# hyphen is deliberately absent: ``HQ - Sunnyvale`` and
# ``San Francisco, CA - New York, NY`` need different treatment.
_SPLIT_RE = re.compile(r"\s*(?:[\u2022\u00b7|;]|(?i:\s+or\s+)|\n)\s*")

# ``San Francisco, CA - New York, NY``: a hyphen between two ``City, ST`` halves.
_DASH_CITY_SPLIT_RE = re.compile(r"\s+[-\u2013\u2014]\s+")

# ``City, ST`` or ``City, State``. Deliberately greedy on the city so
# ``San Francisco`` survives.
_CITY_REGION_RE = re.compile(r"^(?P<city>[^,]+?)\s*,\s*(?P<region>[A-Za-z .]+?)\s*$")

_US_STATES = {
    "alabama": "AL", "alaska": "AK", "arizona": "AZ", "arkansas": "AR",
    "california": "CA", "colorado": "CO", "connecticut": "CT", "delaware": "DE",
    "florida": "FL", "georgia": "GA", "hawaii": "HI", "idaho": "ID",
    "illinois": "IL", "indiana": "IN", "iowa": "IA", "kansas": "KS",
    "kentucky": "KY", "louisiana": "LA", "maine": "ME", "maryland": "MD",
    "massachusetts": "MA", "michigan": "MI", "minnesota": "MN", "mississippi": "MS",
    "missouri": "MO", "montana": "MT", "nebraska": "NE", "nevada": "NV",
    "new hampshire": "NH", "new jersey": "NJ", "new mexico": "NM", "new york": "NY",
    "north carolina": "NC", "north dakota": "ND", "ohio": "OH", "oklahoma": "OK",
    "oregon": "OR", "pennsylvania": "PA", "rhode island": "RI",
    "south carolina": "SC", "south dakota": "SD", "tennessee": "TN", "texas": "TX",
    "utah": "UT", "vermont": "VT", "virginia": "VA", "washington": "WA",
    "west virginia": "WV", "wisconsin": "WI", "wyoming": "WY",
    "district of columbia": "DC",
}
_STATE_CODES = {code: code for code in _US_STATES.values()}

# Country hints. Only the ones that actually appeared in tonight's data, plus
# the common remote-hub markets.
_COUNTRY_HINTS = {
    "usa": "US", "us": "US", "united states": "US", "u.s.": "US", "u.s.a.": "US",
    "canada": "CA", "india": "IN", "apac": "APAC", "emea": "EMEA",
    "united kingdom": "GB", "uk": "GB", "ireland": "IE", "germany": "DE",
    "france": "FR", "netherlands": "NL", "spain": "ES", "poland": "PL",
    "australia": "AU", "singapore": "SG", "japan": "JP", "brazil": "BR",
    # German regional words, which is how Personio tenants name a home office.
    "deutschland": "DE", "norddeutschland": "DE", "süddeutschland": "DE",
    "suddeutschland": "DE", "bayern": "DE", "baden-württemberg": "DE",
    "baden-wurttemberg": "DE", "nordrhein-westfalen": "DE", "hessen": "DE",
    "sachsen": "DE", "niedersachsen": "DE", "rheinland-pfalz": "DE",
    "thüringen": "DE", "thuringen": "DE", "brandenburg": "DE",
    "schleswig-holstein": "DE", "saarland": "DE", "mecklenburg-vorpommern": "DE",
}

# A posting that names only a foreign city — ``Remote, Hamburg, Berlin,
# München`` — carries no country word, so the gate had nothing to compare and a
# New York profile kept a Munich job. These are the cities boards write bare and
# mean abroad. The guard is the US state: a string that also names a state never
# consults this table, so ``Berlin, CT`` and ``Toronto, OH`` stay American. A
# city the table does not know still passes, because guessing costs a real job.
_FOREIGN_CITIES = {
    # Germany
    "berlin": "DE", "hamburg": "DE", "munchen": "DE", "koln": "DE",
    "frankfurt": "DE", "stuttgart": "DE", "dusseldorf": "DE", "leipzig": "DE",
    "dresden": "DE", "hannover": "DE", "nurnberg": "DE", "bremen": "DE",
    "bonn": "DE", "dortmund": "DE", "essen": "DE", "munster": "DE",
    # Netherlands, Belgium, Austria, Switzerland
    "amsterdam": "NL", "rotterdam": "NL", "utrecht": "NL", "eindhoven": "NL",
    "thehague": "NL", "brussels": "BE", "antwerp": "BE", "vienna": "AT",
    "wien": "AT", "zurich": "CH", "geneva": "CH", "basel": "CH",
    # France, Spain, Italy, Portugal
    "paris": "FR", "lyon": "FR", "marseille": "FR", "toulouse": "FR",
    "bordeaux": "FR", "lille": "FR", "madrid": "ES", "barcelona": "ES",
    "valencia": "ES", "sevilla": "ES", "bilbao": "ES", "milano": "IT",
    "torino": "IT", "bologna": "IT", "lisbon": "PT", "lisboa": "PT", "porto": "PT",
    # United Kingdom
    "london": "GB", "edinburgh": "GB", "glasgow": "GB", "leeds": "GB",
    "belfast": "GB", "cardiff": "GB",
    # Local spellings of well-known cities. GeoNames names them in English, and
    # a local name that did not survive the alternate-name cap lands here.
    "praha": "CZ", "brno": "CZ", "warszawa": "PL", "krakow": "PL", "gdansk": "PL",
    "roma": "IT", "firenze": "IT", "venezia": "IT", "napoli": "IT", "genova": "IT",
    "bruxelles": "BE", "brussel": "BE", "kobenhavn": "DK", "stockholm": "SE",
    "oslo": "NO", "helsinki": "FI", "reykjavik": "IS", "dublin": "IE",
    "bucuresti": "RO", "beograd": "RS", "sofia": "BG",
    # Canada
    "toronto": "CA", "vancouver": "CA", "montreal": "CA", "ottawa": "CA",
    "calgary": "CA", "edmonton": "CA", "winnipeg": "CA", "quebec": "CA",
    # India, Singapore, Australia, Japan, Brazil, Mexico
    "bangalore": "IN", "bengaluru": "IN", "hyderabad": "IN", "pune": "IN",
    "mumbai": "IN", "chennai": "IN", "noida": "IN", "gurgaon": "IN",
    "kolkata": "IN", "newdelhi": "IN", "singapore": "SG", "sydney": "AU",
    "melbourne": "AU", "brisbane": "AU", "perth": "AU", "tokyo": "JP",
    "osaka": "JP", "saopaulo": "BR", "riodejaneiro": "BR", "mexicocity": "MX",
    "cdmx": "MX", "guadalajara": "MX", "monterrey": "MX",
}

EMPTY = {
    "raw": "",
    "cities": [],
    "regions": [],
    "country": "",
    "workplace": "",
    "unknown": True,
}

# How people write a metro versus how boards write it. Without this, a profile
# that says ``NYC`` matches none of the postings that say ``New York, NY`` and
# the sweep comes back empty. Keys are casefolded and stripped of punctuation.
_CITY_ALIASES = {
    "nyc": "New York, NY",
    "newyorkcity": "New York, NY",
    "manhattan": "New York, NY",
    "sf": "San Francisco, CA",
    "sfbayarea": "San Francisco, CA",
    "bayarea": "San Francisco, CA",
    "la": "Los Angeles, CA",
    "dc": "Washington, DC",
    "washingtondc": "Washington, DC",
    "philly": "Philadelphia, PA",
    "atl": "Atlanta, GA",
    "chi": "Chicago, IL",
    "bos": "Boston, MA",
    "mia": "Miami, FL",
    "hou": "Houston, TX",
    "den": "Denver, CO",
    "phx": "Phoenix, AZ",
    "pdx": "Portland, OR",
    "sac": "Sacramento, CA",
    "stl": "St. Louis, MO",
    "kc": "Kansas City, MO",
}


def _alias_key(text: str) -> str:
    return re.sub(r"[^a-z]", "", str(text or "").casefold())


_US_STATES_COMPACT = {
    re.sub(r"[^a-z]", "", name): code for name, code in _US_STATES.items()
}


def _region_code(text: str) -> str:
    """Return a US state code for a code or full name, else an empty string."""
    compact = re.sub(r"[^a-z]", "", str(text or "").casefold())
    if not compact:
        return ""
    if compact in _US_STATES_COMPACT:
        return _US_STATES_COMPACT[compact]
    upper = re.sub(r"[^A-Za-z]", "", str(text or "")).upper()
    if upper in _STATE_CODES:
        return _STATE_CODES[upper]
    return ""


def state_name(text: str) -> str:
    """Return the full US state name for a code or name, else an empty string.

    Workday's location facets are keyed by full state name, so a profile that
    names ``New York, NY`` has to reach ``New York`` before it can filter the
    board server-side.
    """
    code = _region_code(text)
    for name, candidate in _US_STATES.items():
        if candidate == code:
            return name.title()
    return ""


def _country_code(text: str) -> str:
    """An ISO alpha-2 code for a country name, alias, or code, else ``""``.

    The hand table below covers what a checkout without the geo bundle can
    still do; ``engine.countries`` covers the rest of the world and wins when it
    is present.
    """
    raw = str(text or "").strip().strip(".")
    if not raw:
        return ""
    hint = _COUNTRY_HINTS.get(raw.lower())
    if hint:
        return hint
    return _registry.country_code(raw)


def _place_key(text: str) -> str:
    """Fold a city to a lookup key, so ``München`` reaches ``munchen``."""
    return _registry.place_key(text)


def _clean_city(text: str) -> str:
    """Drop board prefixes, parentheticals, and trailing region/country noise."""
    city = _HQ_PREFIX_RE.sub("", text.strip())
    city = re.sub(r"\([^)]*\)", "", city).strip()
    city = re.sub(r"\s+", " ", city)
    for hint in _COUNTRY_HINTS:
        city = re.sub(rf"\s*\b{re.escape(hint)}\b\s*$", "", city, flags=re.I)
    city = city.strip(" ,-")
    # A place never carries a slash. Workday sites such as ``NYP/Queens Medical
    # Group`` are employer or facility names, and reading one as a city drops the
    # posting as out-of-area instead of letting the unknown-location rule decide.
    if "/" in city:
        return ""
    return city


def _strip_hq_suffix(text: str) -> str:
    """Drop a trailing ``- HQ`` marker, which is not part of a place name."""
    return re.sub(r"\s*[-–—:]\s*(?:hq|headquarters|h\.q\.)\s*$", "", text, flags=re.I)


def _is_place(city: str) -> bool:
    """False for workplace markers and seniority words that impersonate cities."""
    if not city:
        return False
    if _SENIORITY_RE.match(city) or _REMOTE_RE.match(city):
        return False
    return not (_ONSITE_RE.fullmatch(city) or _HYBRID_RE.fullmatch(city))


def _tokens(text: str) -> List[str]:
    """Comma-separated tokens with parentheses dropped, in order."""
    bare = re.sub(r"\([^()]*\)", "", _strip_hq_suffix(text))
    return [part.strip() for part in bare.split(",") if part.strip()]


def _is_state_token(token: str) -> bool:
    """True for a two-letter token that is both a country code and a US state.

    ``CA``, ``LA``, ``IN``, ``DE``, and ``CO`` all name a country and a state.
    A string that carries one needs more evidence before the gate commits.
    """
    letters = re.sub(r"[^A-Za-z]", "", str(token or "")).upper()
    return len(letters) == 2 and letters in _STATE_CODES


def _guess_country(text: str) -> str:
    """The country a string names, using every kind of evidence in order.

    1. A city beside the region it sits in — ``Atlanta, Georgia`` is American
       even though Georgia is also a country, and ``Toronto, ON`` is Canadian.
    2. A country word or alias — ``Dominican Republic``, ``United Kingdom``.
       A bare two-letter code waits, since ``LA`` is Louisiana in New Orleans
       and Laos beside Vientiane.
    3. A US state code, which is what makes ``Berlin, CT`` American.
    4. A city that exactly one country has — ``Hong Kong``, ``Vientiane``.
    """
    tokens = _tokens(text)
    for index, token in enumerate(tokens):
        if _country_code(token) and not _is_state_token(token):
            continue
        neighbours = []
        if index + 1 < len(tokens):
            neighbours.append(tokens[index + 1])
        if index:
            neighbours.append(tokens[index - 1])
        for other in neighbours:
            agreed = {candidate[0] for candidate in _registry.agrees_with_region(token, other)}
            if len(agreed) == 1:
                return agreed.pop()
    for token in tokens:
        if _is_state_token(token):
            continue
        code = _country_code(token)
        if code:
            return code
    for token in tokens:
        if _is_state_token(token):
            return "US"
    for token in tokens:
        code = _registry.sole_city_country(token)
        if code:
            return code
    return ""


def _parse_place_list(segment: str, country_hint: str = "") -> tuple:
    """Turn ``City, State, Country`` into (cities, regions, country).

    Boards write the same place three ways — ``New York, NY``, ``New York, NY,
    USA``, and ``New York, New York, United States`` — so the tail is peeled
    until only the city name is left. The hint decides what an ambiguous tail
    means: ``CA`` is California under a US profile and Canada beside ``Toronto``.
    """
    cities: List[str] = []
    regions: List[str] = []
    rest = _tokens(segment)
    if not rest:
        return cities, regions, ""

    country = ""
    hint = str(country_hint or "").strip().upper()
    while len(rest) > 1:
        tail = rest[-1]
        upper = re.sub(r"[^A-Za-z]", "", tail).upper()
        # The country the string already named, written out either way.
        if hint and upper == hint:
            country = country or hint
            rest.pop()
            continue
        code, owner = _registry.resolve_region(tail, hint or country, _US_STATES)
        if code and not (owner == upper and _country_code(tail)):
            regions.append(code)
            if owner and not country:
                country = owner
            rest.pop()
            continue
        if not _is_state_token(tail):
            word = _country_code(tail)
            if word:
                country = country or word
                rest.pop()
                continue
        break

    # ``United Kingdom, Bristol`` puts the country first.
    if len(rest) > 1:
        head_hint = _country_code(rest[0])
        if head_hint:
            country = country or head_hint
            rest = rest[1:]

    if len(rest) == 1:
        single = rest[0]
        # ``CA`` is a country code and a state code. The hint decides, the same
        # way it does in the tail loop.
        if not _is_state_token(single):
            hint = _country_code(single)
            if hint:
                return cities, regions, country or hint
        # ``Remote - EMEA`` and ``Remote - US`` name a market after the dash.
        # EMEA excludes the United States, so the marker decides the gate.
        if _DASH_CITY_SPLIT_RE.search(single):
            tail_hint = _country_code(_DASH_CITY_SPLIT_RE.split(single)[-1])
            if tail_hint:
                return cities, regions, country or tail_hint
        # Only a two-letter code is unambiguous on its own. ``New York`` and
        # ``Washington`` are cities far more often than they are states.
        if len(re.sub(r"[^A-Za-z]", "", single)) == 2:
            code, owner = _registry.resolve_region(single, country_hint, _US_STATES)
            if code:
                regions.append(code)
                return cities, regions, country or owner

    # What is left is a city, or a list of them: ``Remote, Hamburg, Berlin,
    # München`` names three offices in one string. Keeping only the first token
    # left that row with no place at all.
    for token in rest:
        city = _clean_city(token)
        if _is_place(city) and city.lower() not in {c.lower() for c in cities}:
            cities.append(city)
    return cities, regions, country


def normalize_location(raw: object) -> Dict:
    """Split a posting location into comparable parts.

    Returns a dict with ``cities``, ``regions``, ``country``, ``workplace``, and
    ``unknown``. A string that names no place sets ``unknown`` so callers can
    count it rather than lose the posting.

    The country is resolved before the regions, because ``CA`` means California
    under a New York profile and Canada under a Toronto one. The hint comes from
    whatever the string states outright, then from the cities it names.
    """
    text = str(raw or "").strip()
    if not text:
        return dict(EMPTY)

    # ``NYC`` has to mean ``New York, NY`` or the filter finds nothing.
    parse_text = _CITY_ALIASES.get(_alias_key(text), text)

    workplace = ""
    if _REMOTE_RE.search(text):
        workplace = "remote"
    elif _HYBRID_RE.search(text):
        workplace = "hybrid"
    elif _ONSITE_RE.search(text):
        workplace = "onsite"

    cities: List[str] = []
    regions: List[str] = []
    country = ""

    segments: List[str] = []
    for part in _SPLIT_RE.split(parse_text):
        segment = part.strip(" ,-")
        if not segment:
            continue
        # A hyphen between two ``City, ST`` halves names two places, not one.
        halves = [half.strip() for half in _DASH_CITY_SPLIT_RE.split(segment)]
        if len(halves) == 2 and all(_CITY_REGION_RE.match(half) for half in halves):
            segments.extend(halves)
        else:
            segments.append(segment)

    for segment in segments:
        hint = _guess_country(segment) or country
        found_cities, found_regions, found_country = _parse_place_list(segment, hint)
        for city in found_cities:
            if city.lower() not in {c.lower() for c in cities}:
                cities.append(city)
        for code in found_regions:
            if code not in regions:
                regions.append(code)
        if found_country and not country:
            country = found_country

    # ``Hybrid (Singapore)`` hides its only place inside the parentheses, and the
    # cleaner strips them. Retry what they held before calling this unknown: a
    # hybrid role in another country is not an unreadable location, and reading it
    # as one puts it in a 25-mile sweep on the strength of the word "hybrid".
    if not cities and not regions and not country:
        for inner in re.findall(r"\(([^()]+)\)", text):
            found_cities, found_regions, found_country = _parse_place_list(inner)
            for city in found_cities:
                if city.lower() not in {c.lower() for c in cities}:
                    cities.append(city)
            for code in found_regions:
                if code not in regions:
                    regions.append(code)
            if found_country and not country:
                country = found_country
            if cities or regions or country:
                break

    # A string that names only cities still names a country, because the city
    # table knows where they are. The region beside a city is the guard:
    # ``Berlin, CT`` carries an American state, so the Berlin in Germany does
    # not describe it.
    if not country and not regions:
        cities = _drop_country_tokens(cities)
        for city in cities:
            code = _registry.sole_city_country(city) or _FOREIGN_CITIES.get(_place_key(city), "")
            if code:
                country = code
                break

    cities = _drop_country_tokens(cities)

    # ``unknown`` means "this string names no place". A workplace marker such
    # as ``In-Office`` is not a place, so it stays unknown and the policy
    # decides whether to keep it.
    unknown = not cities and not regions and not country
    return {
        "raw": text,
        "cities": cities,
        "regions": regions,
        "country": country,
        "workplace": workplace,
        "unknown": unknown,
    }


def _drop_country_tokens(cities: List[str]) -> List[str]:
    """Remove a token that only repeated the country other tokens already named.

    ``Santo Domingo, Dominican Republic`` parses the country from the second
    token, but a board that writes ``Austin, United States`` leaves
    ``United States`` sitting in the city list when the tail peel stops early.
    A token that is a country name and has no city behind it is noise.
    """
    kept: List[str] = []
    for city in cities:
        if _country_code(city) and not _registry.city_candidates(city):
            continue
        kept.append(city)
    return kept



def country_for_search(location: object, explicit: object = "") -> str:
    """The ISO alpha-2 country a sweep targets.

    A profile that sets ``search.country`` wins, so a searcher can correct the
    inference. Otherwise the area decides: ``London, UK`` is ``GB``, ``Toronto``
    is ``CA``, and an area with no evidence leaves it empty.
    """
    text = str(explicit or "").strip()
    if text:
        code = _country_code(text)
        if code:
            return code
        letters = re.sub(r"[^A-Za-z]", "", text).upper()
        return letters if len(letters) == 2 else ""
    return _guess_country(str(location or ""))


def normalize_place(raw: object) -> str:
    """A display label for a place, used in logs and report headers."""
    parsed = normalize_location(raw)
    parts = list(parsed["cities"]) or list(parsed["regions"])
    return ", ".join(parts) if parts else str(raw or "")


def haversine_miles(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Great-circle distance in miles."""
    radius = 3958.7613
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    d_phi = phi2 - phi1
    d_lambda = math.radians(lon2 - lon1)
    a = (
        math.sin(d_phi / 2) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2) ** 2
    )
    return 2 * radius * math.asin(math.sqrt(a))


def _norm(text: str) -> str:
    """Fold a place name for comparison, accents included.

    A board writes ``São Paulo`` and a profile often writes ``Sao Paulo``. The
    accent used to survive folding as a separator, so the two never compared
    equal and every posting in the market dropped. Fold here and the display
    name stays as the board wrote it.
    """
    folded = unicodedata.normalize("NFKD", str(text or "").casefold())
    folded = folded.encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^a-z0-9]+", " ", folded).strip()


def _city_points(name: str) -> set:
    """The gazetteer points a place name reaches, as ``(country, lat, lon)``.

    ``Lisbon`` and ``Lisboa`` land on one point, which is the evidence that two
    names mean one city. An unknown name returns an empty set.
    """
    return {
        (country, round(lat, 3), round(lon, 3))
        for country, _region, lat, lon, _population in _registry.city_candidates(name)
    }


def _same_place(left: str, right: str) -> bool:
    """True when two normalized names point at the same city.

    Compares whole words, so ``New York`` matches ``New York City`` while
    ``York`` never matches ``Newark``.
    """
    if left == right:
        return True
    left_tokens = left.split()
    right_tokens = right.split()
    if not left_tokens or not right_tokens:
        return False
    if len(left_tokens) > len(right_tokens):
        left_tokens, right_tokens = right_tokens, left_tokens
    return right_tokens[: len(left_tokens)] == left_tokens


def postal_key(code: object) -> str:
    """Fold a postal code to a lookup key.

    ``SW1A 1AA`` reaches ``SW1A1AA``, and a US ZIP that lost its leading zero
    on the way through a spreadsheet still finds its row.
    """
    text = re.sub(r"\s+", "", str(code or "")).upper()
    if text.isdigit() and len(text) <= 5:
        text = text.zfill(5)
    return text


def _postal_path(code: str) -> Path:
    """The table for a country, preferring a fetched extract over the US bundle."""
    fetched = POSTAL_DIR / f"{code}.csv"
    if fetched.exists():
        return fetched
    if code == "US":
        return GEO_DIR / "us_zips.csv"
    return fetched


@lru_cache(maxsize=None)
def _read_postal_table(path: str):
    """Parse a postal extract keyed by ``postal_key``.

    Columns come from ``tools/fetch_geo_data.py``: ``zip,lat,lon,city,state``.
    A duplicate code keeps its first row, which is the most accurate one in the
    GeoNames extracts.
    """
    table: Dict[str, tuple] = {}
    with Path(path).open(encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle):
            key = postal_key(row.get("zip") or row.get("postal") or row.get("postal_code"))
            if not key:
                continue
            try:
                point = (
                    float(row["lat"]),
                    float(row["lon"]),
                    (row.get("city") or row.get("place") or "").strip(),
                    (row.get("state") or row.get("region") or "").strip(),
                )
            except (KeyError, TypeError, ValueError):
                continue
            table.setdefault(key, point)
    return table


def postal_table(country: object = "US") -> Dict[str, tuple]:
    """Postal centroids for a country, as ``{key: (lat, lon, city, region)}``.

    The United States ships ``data/geo/us_zips.csv``. Every other country needs
    a table built once with ``tools/fetch_geo_data.py --postal <CC>``. A country
    with no table returns an empty dict, which lets the caller fall back to the
    named city instead of losing the area.
    """
    code = re.sub(r"[^A-Za-z]", "", str(country or "US")).upper() or "US"
    path = _postal_path(code)
    if not path.exists():
        return {}
    return dict(_read_postal_table(str(path)))


def postal_point(zip_code: object, country: object = "US") -> Optional[tuple]:
    """The centroid for a postal code, or ``None`` when its table misses it.

    Some national extracts stop at the outward code: the GeoNames British table
    holds ``SW1A`` and not ``SW1A 1AA``. A longer code therefore falls back to
    its longest prefix that carries a digit, which is the area the radius needs
    and never a bare letter group such as ``SW``.
    """
    table = postal_table(country)
    key = postal_key(zip_code)
    if not key or not table:
        return None
    point = table.get(key)
    if point is not None:
        return point
    for size in range(len(key) - 1, 1, -1):
        prefix = key[:size]
        if any(char.isdigit() for char in prefix):
            point = table.get(prefix)
            if point is not None:
                return point
    return None


def _read_geo():
    """Load bundled centroids. Returns ({zip: (lat, lon, city, state)}, {city: [...]}).

    Both files are public domain: US Census ZCTA centroids and a GeoNames US
    extract. They are optional, so a checkout without them still runs; radius
    search simply reports that the bundle is missing.
    """
    zips: Dict[str, tuple] = {}
    cities: Dict[str, List[tuple]] = {}

    zips.update(postal_table("US"))
    city_path = GEO_DIR / "us_cities.csv"
    if city_path.exists():
        with city_path.open(encoding="utf-8") as handle:
            for row in csv.DictReader(handle):
                name = (row.get("city") or "").strip()
                if not name:
                    continue
                try:
                    point = (float(row["lat"]), float(row["lon"]), (row.get("state") or "").strip())
                except (KeyError, TypeError, ValueError):
                    continue
                cities.setdefault(name.casefold(), []).append(point)

    return zips, cities


def expand_radius(zip_code: str, radius_miles: float, country: str = "US") -> List[str]:
    """Return every bundled city within ``radius_miles`` of a postal centroid.

    The United States reads its ZIP table; any other country reads the postal
    table built for it by ``tools/fetch_geo_data.py --postal <CC>``, and its
    cities come from the world bundle. An absent table, or a code the table
    does not hold, returns an empty list so the caller can fall back to the
    named city instead of dropping the whole area.
    """
    code = str(country or "US").strip().upper() or "US"
    origin = postal_point(zip_code, code)
    if origin is None:
        return []

    lat0, lon0 = origin[0], origin[1]
    found: List[str] = []
    if code == "US":
        _, cities = _read_geo()
        for name, points in cities.items():
            for lat, lon, state in points:
                if haversine_miles(lat0, lon0, lat, lon) <= float(radius_miles) + 1e-9:
                    label = f"{name.title()}, {state}" if state else name.title()
                    if label not in found:
                        found.append(label)
                    break
        return sorted(found)

    for name, region, lat, lon, _population in _registry.city_centres():
        if haversine_miles(lat0, lon0, lat, lon) > float(radius_miles) + 1e-9:
            continue
        place = f"{name}, {region}" if region else name
        if place not in found:
            found.append(place)
    return sorted(found)


def expand_city_radius(city: str, radius: float, unit: str = "km", country: str = "") -> List[str]:
    """Return every city in the world bundle within ``radius`` of ``city``.

    This is the radius search that works outside the United States, where a ZIP
    means nothing. The origin is the most populous match for the name, preferring
    the profile's own country so ``London`` centres on Britain rather than
    Ontario. Returns an empty list when the world city bundle is absent.
    """
    parsed = normalize_location(city)
    name = parsed["cities"][0] if parsed["cities"] else str(city or "").strip()
    candidates = _registry.city_candidates(name)
    if not candidates:
        return []
    code = str(country or "").strip().upper()
    owned = [item for item in candidates if item[0] == code] or candidates
    origin = max(owned, key=lambda item: item[4])
    limit = float(radius) / _KM_PER_MILE if str(unit).lower().startswith("k") else float(radius)
    lat0, lon0 = origin[2], origin[3]

    found: List[str] = []
    for label, region, lat, lon, _population in _registry.city_centres():
        if haversine_miles(lat0, lon0, lat, lon) > limit + 1e-9:
            continue
        place = f"{label}, {region}" if region else label
        if place not in found:
            found.append(place)
    return sorted(found)


_KM_PER_MILE = 1.609344


def radius_in_miles(value: object, unit: object = "mi") -> float:
    """Convert a radius to miles, since the distance maths works in miles."""
    try:
        amount = float(value)
    except (TypeError, ValueError):
        return 0.0
    if str(unit or "mi").strip().lower().startswith("k"):
        return amount / _KM_PER_MILE
    return amount


class LocationFilter:
    """Decide whether a posting belongs in the requested area.

    Three modes, matching the profile schema:

    * ``nationwide`` — no geographic filter at all. This is the default when a
      profile names no place.
    * ``locations`` — an explicit list of place names.
    * ``zip`` + ``radius_miles`` — a point and a distance, expanded into a city
      list by :func:`expand_radius` before the filter is built.

    A posting matches when any of its cities matches any requested city, or when
    it is remote and ``include_remote`` is on. Postings whose location does not
    parse pass when ``unknown_policy`` is ``keep``. A posting that names a
    country other than the target one never matches, whatever its workplace.
    """

    def __init__(
        self,
        *,
        nationwide: bool = False,
        locations: Optional[Iterable[str]] = None,
        include_remote: bool = True,
        unknown_policy: str = "keep",
        label: str = "",
        country: str = "",
    ) -> None:
        self.nationwide = bool(nationwide)
        self.include_remote = bool(include_remote)
        self.unknown_policy = str(unknown_policy or "keep").lower()
        self.label = str(label or "")
        self.targets = [str(item) for item in (locations or []) if str(item).strip()]
        # City name -> the states it was requested in. ``Long Beach`` exists in
        # both New York and California, so the state decides.
        self._city_regions: Dict[str, set] = {}
        self._region_targets: set = set()
        # A profile that names only a country — ``United Kingdom``, ``Hong
        # Kong``, ``Laos`` — asks for the whole country, not the whole world.
        self._country_targets: set = set()
        for item in self.targets:
            parsed = normalize_location(item)
            if not parsed["cities"] and not parsed["regions"] and parsed["country"]:
                self._country_targets.add(parsed["country"])
                continue
            if not parsed["cities"]:
                self._region_targets |= set(parsed["regions"])
                continue
            # A named city is the whole target. Matching it by state would pull
            # in every other city in that state.
            for city in parsed["cities"]:
                token = _norm(city)
                if token:
                    self._city_regions.setdefault(token, set()).update(parsed["regions"])
        # ``include_remote`` alone used to accept a posting from anywhere on
        # earth. The country comes from the profile, or from the states the
        # area names, and an empty value leaves the gate off.
        self.country = self._normalize_country(country) or self._infer_country()

    @staticmethod
    def _normalize_country(country: object) -> str:
        """``uk`` reaches ``GB``, because the parser maps names to codes."""
        text = str(country or "").strip()
        if not text:
            return ""
        return _country_code(text) or text.upper()

    def _infer_country(self) -> str:
        """US when the requested area names a US state, otherwise unknown."""
        for item in self.targets:
            parsed = normalize_location(item)
            if parsed["country"]:
                return parsed["country"]
            if set(parsed["regions"]) & set(_STATE_CODES):
                return "US"
        return ""

    @property
    def active(self) -> bool:
        return not self.nationwide and bool(
            self._city_regions or self._region_targets or self._country_targets
        )

    def describe(self) -> str:
        """A short phrase for the log and the report."""
        if self.nationwide:
            return "nationwide"
        if self.label:
            return self.label
        if not self.targets:
            return "nationwide (no place matched)"
        if len(self.targets) <= 3:
            return " / ".join(self.targets)
        return f"{' / '.join(self.targets[:3])} and {len(self.targets) - 3} more"

    @staticmethod
    def _state_agrees(target_regions: set, posting_regions: list) -> bool:
        """A known state on both sides must be the same state."""
        if not target_regions or not posting_regions:
            return True
        return bool(target_regions & set(posting_regions))

    def _matches_city(self, needle: str, posting_regions: list) -> bool:
        exact = self._city_regions.get(needle)
        if exact is not None:
            return self._state_agrees(exact, posting_regions)
        for target, target_regions in self._city_regions.items():
            if _same_place(needle, target) and self._state_agrees(target_regions, posting_regions):
                return True
            # A board writes the local name and a profile often writes the
            # English one: Lisboa against Lisbon, Roma against Rome. The city
            # table settles it when both names reach one point in one country,
            # which is evidence rather than a guess.
            if _city_points(needle) & _city_points(target) and self._state_agrees(
                target_regions, posting_regions
            ):
                return True
        return False

    def _elsewhere(self, parsed: Dict) -> bool:
        """True when the posting sits in a country other than the target one.

        Two kinds of evidence count. A country the string names outright, and a
        city the world city table places somewhere else — ``Vientiane`` is in
        Laos even when the board writes only ``Vientiane (Remote)``.
        """
        if not self.country:
            return False
        code = str(parsed.get("country") or "").strip().upper()
        if code:
            return code != self.country
        for city in parsed.get("cities") or []:
            other = _registry.foreign_city_country(city, self.country)
            if other:
                return True
        return False

    def matches(self, job: Dict) -> bool:
        if not self.active:
            return True
        parsed = normalize_location(job.get("location"))
        # A named foreign country settles it, remote or not. ``include_remote``
        # answers "may this be far from the office", not "is this on another
        # continent".
        if self._elsewhere(parsed):
            return False
        if parsed["workplace"] == "remote":
            return self.include_remote
        if parsed["unknown"]:
            return self.unknown_policy == "keep"
        if self._country_targets and str(parsed.get("country") or "").strip().upper() in self._country_targets:
            return True
        if self._region_targets and set(parsed["regions"]) & self._region_targets:
            return True
        for city in parsed["cities"]:
            needle = _norm(city)
            if needle and self._matches_city(needle, parsed["regions"]):
                return True
        return False


def filter_by_location(jobs: List[Dict], loc_filter: Optional[LocationFilter]) -> tuple:
    """Split jobs into (kept, dropped_count, unknown_count)."""
    if loc_filter is None or not loc_filter.active:
        return list(jobs), 0, 0
    kept = []
    dropped = 0
    unknown = 0
    for job in jobs:
        parsed = normalize_location(job.get("location"))
        # Remote postings carry no geography by design, so they are not a gap.
        if parsed["unknown"] and parsed["workplace"] != "remote":
            unknown += 1
        if loc_filter.matches(job):
            kept.append(job)
        else:
            dropped += 1
    return kept, dropped, unknown
