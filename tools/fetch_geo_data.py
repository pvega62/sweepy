"""Build the geo bundle in ``data/geo/``.

Radius search needs two things: what a ZIP code's coordinates are, and which
cities sit near a point. One public file carries both. GeoNames publishes
``US.zip``, a tab-delimited extract with one row per postal code that also
names the place, the state, and the latitude/longitude. That is 41k rows in a
single download instead of a Census centroid file plus a second GeoNames
extract.

``--global`` builds the worldwide half instead: every country with its ISO
code, currency, and subdivisions, plus 25k cities with coordinates. The region
table is what lets a profile in Accra read ``Greater Accra`` as a region and a
profile in Toronto read ``ON`` as Ontario rather than California.

``--postal <CC>`` builds the postal table for one country outside the United
States. GeoNames publishes the same archive shape for every country it covers,
at ``https://download.geonames.org/export/zip/<CC>.zip``, so a London profile
can centre a radius on ``SW1A 1AA`` the way a New York profile centres one on
``10032``.

Licensing: GeoNames data is CC BY 4.0 and CLDR is Unicode-3.0; both ask for
attribution and nothing else. ``data/geo/cities.csv`` is deliberately not
committed, because the tool rebuilds it. ``data/geo/countries.json`` is
committed: it is small, it changes with the world rather than with a download,
and country parsing has to work on a fresh checkout with no network.

Usage::

    python tools/fetch_geo_data.py               # US ZIP radii
    python tools/fetch_geo_data.py --global      # countries and world cities
    python tools/fetch_geo_data.py --all         # both
    python tools/fetch_geo_data.py --postal GB   # postal radii in Britain

The sweep works without either bundle. Radius search and the foreign-city rule
report what is missing instead of failing.
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import re
import sys
import urllib.request
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
GEO_DIR = REPO / "data" / "geo"
POSTAL_DIR = GEO_DIR / "postal"
POSTAL_URL = "https://download.geonames.org/export/zip"
DEFAULT_URL = f"{POSTAL_URL}/US.zip"
DUMP = "https://download.geonames.org/export/dump"
COUNTRY_INFO_URL = f"{DUMP}/countryInfo.txt"
ADMIN1_URL = f"{DUMP}/admin1CodesASCII.txt"
CITIES_URL = f"{DUMP}/cities15000.zip"
SUBDIVISION_URL = "https://raw.githubusercontent.com/unicode-org/cldr/main/common/subdivisions/en.xml"
USER_AGENT = "Sweepy/1.0 (local job search; geo bundle builder)"

# Country names people type that no authority file carries. The table holds
# only what the ISO name does not already reach: short forms, former names, and
# the spellings a job board uses.
COUNTRY_ALIASES = {
    "US": ["usa", "u.s.", "u.s.a.", "us", "america", "united states of america"],
    "GB": ["uk", "u.k.", "great britain", "britain", "united kingdom of great britain"],
    "AE": ["uae", "u.a.e.", "emirates"],
    "NL": ["holland"],
    "KR": ["korea", "south korea", "republic of korea"],
    "KP": ["north korea"],
    "CZ": ["czech republic", "czechia"],
    "TR": ["turkey", "türkiye", "turkiye"],
    "CI": ["ivory coast", "cote d'ivoire"],
    "MM": ["burma", "myanmar"],
    "VN": ["viet nam", "vietnam"],
    "RU": ["russian federation", "russia"],
    "DO": ["dominican rep.", "dom. rep."],
    "HK": ["hong kong sar", "hong kong s.a.r."],
    "MO": ["macau", "macao"],
    "TW": ["taiwan", "chinese taipei"],
    "CD": ["democratic republic of the congo", "drc", "congo-kinshasa"],
    "CG": ["republic of the congo", "congo-brazzaville"],
    "IR": ["iran", "islamic republic of iran"],
    "SY": ["syria"],
    "LA": ["laos", "lao pdr", "lao people's democratic republic"],
    "BN": ["brunei darussalam"],
    "BO": ["bolivia"],
    "VE": ["venezuela"],
    "TZ": ["tanzania"],
    "MK": ["macedonia", "north macedonia"],
    "SZ": ["swaziland", "eswatini"],
    "CV": ["cape verde", "cabo verde"],
    "TL": ["east timor", "timor-leste"],
}


def download(url: str) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=120) as response:
        return response.read()


def open_extract(raw: bytes, prefix: str = "US") -> io.StringIO:
    """Return the tab-delimited member of the GeoNames archive as text.

    The archive also carries ``readme.txt``, so the member is chosen by the
    country prefix the caller names.
    """
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        members = [name for name in archive.namelist() if name.lower().endswith(".txt")]
        if not members:
            raise SystemExit(f"{archive.namelist()} holds no .txt extract")
        wanted = str(prefix or "").upper()
        member = next((name for name in members if name.upper().startswith(wanted)), None)
        payload = archive.read(member or members[0])
    return io.StringIO(payload.decode("utf-8", errors="replace"))


def build(raw: bytes) -> tuple:
    """Write both CSVs and return (zip_rows, city_rows)."""
    GEO_DIR.mkdir(parents=True, exist_ok=True)

    zips: dict = {}
    cities: dict = {}
    text = open_extract(raw)
    for row in csv.reader(text, delimiter="\t"):
        if len(row) < 11:
            continue
        # country, zip, place, state name, state code, county, county code,
        # community, community code, lat, lon, accuracy
        place = (row[2] or "").strip()
        state = (row[4] or "").strip() or (row[3] or "").strip()
        zip_code = (row[1] or "").strip()
        try:
            lat = float(row[9])
            lon = float(row[10])
        except (TypeError, ValueError):
            continue
        if not place or not zip_code:
            continue
        if len(zip_code) == 5 and zip_code.isdigit() and zip_code not in zips:
            zips[zip_code] = (zip_code, f"{lat:.5f}", f"{lon:.5f}", place, state)
        key = (place.casefold(), state)
        if key not in cities:
            cities[key] = (place, state, f"{lat:.5f}", f"{lon:.5f}")

    zip_path = GEO_DIR / "us_zips.csv"
    with zip_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["zip", "lat", "lon", "city", "state"])
        writer.writerows(sorted(zips.values()))

    city_path = GEO_DIR / "us_cities.csv"
    with city_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["city", "state", "lat", "lon"])
        writer.writerows(sorted(cities.values(), key=lambda item: (item[1], item[0])))

    return len(zips), len(cities)


def build_postal(country: str) -> tuple:
    """Write ``data/geo/postal/<CC>.csv`` and return ``(code, rows)``.

    GeoNames keys the extract the same way for every country, so the output
    matches the US file column for column and the runtime reads both with one
    loader. Codes are folded the way :func:`engine.locations.postal_key` folds a
    typed answer, and a repeated code keeps its first row.
    """
    sys.path.insert(0, str(REPO))
    from engine.locations import postal_key

    code = re.sub(r"[^A-Za-z]", "", str(country or "")).upper()
    if len(code) != 2:
        raise SystemExit(f"--postal needs a two-letter country code, not {country!r}")

    print(f"Fetching {POSTAL_URL}/{code}.zip")
    raw = download(f"{POSTAL_URL}/{code}.zip")
    print(f"  got {len(raw) / 1_000_000:.1f} MB")

    rows: dict = {}
    for row in csv.reader(open_extract(raw, code), delimiter="\t"):
        if len(row) < 11:
            continue
        key = postal_key(row[1])
        if not key or key in rows:
            continue
        try:
            lat, lon = float(row[9]), float(row[10])
        except (TypeError, ValueError):
            continue
        rows[key] = (
            key,
            f"{lat:.5f}",
            f"{lon:.5f}",
            (row[2] or "").strip(),
            (row[4] or "").strip() or (row[3] or "").strip(),
        )

    POSTAL_DIR.mkdir(parents=True, exist_ok=True)
    path = POSTAL_DIR / f"{code}.csv"
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["zip", "lat", "lon", "city", "state"])
        writer.writerows(sorted(rows.values()))
    return code, len(rows)


def build_global() -> tuple:
    """Write ``countries.json`` and ``cities.csv`` and return their row counts."""
    GEO_DIR.mkdir(parents=True, exist_ok=True)

    # Country names, ISO codes, continent, and currency.
    info = download(COUNTRY_INFO_URL).decode("utf-8", errors="replace")
    countries: dict = {}
    for line in info.splitlines():
        if not line or line.startswith("#"):
            continue
        fields = line.split("\t")
        if len(fields) < 11:
            continue
        iso2 = fields[0].strip().upper()
        name = fields[4].strip()
        if len(iso2) != 2 or not name:
            continue
        countries[iso2] = {
            "name": name,
            "iso3": fields[1].strip(),
            "continent": fields[8].strip(),
            "currency": fields[10].strip() or "",
            "aliases": COUNTRY_ALIASES.get(iso2, []),
        }

    # Region codes and their English names: ``usca`` is ``CA`` ``California``.
    xml = download(SUBDIVISION_URL).decode("utf-8", errors="replace")
    subdivisions: dict = {}
    pattern = re.compile(
        r'<subdivision type="([a-z]{2})([a-z0-9]{1,3})"[^>]*>([^<]+)</subdivision>'
    )
    for country, code, label in pattern.findall(xml):
        country = country.upper()
        if country not in countries:
            continue
        subdivisions.setdefault(country, {})[code.upper()] = label.strip()

    payload = {
        "source": (
            "GeoNames countryInfo (CC BY 4.0) for codes, names, continents and "
            "currencies; Unicode CLDR en.xml (Unicode-3.0) for subdivisions"
        ),
        "countries": {key: countries[key] for key in sorted(countries)},
        "subdivisions": {
            key: {code: subdivisions[key][code] for code in sorted(subdivisions[key])}
            for key in sorted(subdivisions)
        },
    }
    country_path = GEO_DIR / "countries.json"
    country_path.write_text(
        json.dumps(payload, ensure_ascii=False, separators=(",", ":"), sort_keys=False) + "\n",
        encoding="utf-8",
    )

    # Region names for the cities, keyed the way GeoNames keys them: ``US.NY``.
    admin = download(ADMIN1_URL).decode("utf-8", errors="replace")
    region_names: dict = {}
    for line in admin.splitlines():
        fields = line.split("\t")
        if len(fields) >= 2 and "." in fields[0]:
            region_names[fields[0].strip()] = fields[1].strip()

    cities: list = []
    with zipfile.ZipFile(io.BytesIO(download(CITIES_URL))) as archive:
        member = next(
            (name for name in archive.namelist() if name.lower().startswith("cities")), None
        )
        if member is None:
            raise SystemExit(f"{archive.namelist()} holds no cities extract")
        text = io.StringIO(archive.read(member).decode("utf-8", errors="replace"))
    for row in csv.reader(text, delimiter="\t"):
        if len(row) < 15:
            continue
        name, ascii_name = row[1].strip(), row[2].strip()
        country, admin1 = row[8].strip().upper(), row[10].strip()
        try:
            lat, lon = float(row[4]), float(row[5])
            population = int(row[14] or 0)
        except ValueError:
            continue
        if not name or country not in countries:
            continue
        region = region_names.get(f"{country}.{admin1}", "")
        cities.append(
            (
                name,
                ascii_name,
                country,
                region,
                f"{lat:.4f}",
                f"{lon:.4f}",
                population,
                "|".join(_alternates(row[3], name, ascii_name)),
            )
        )

    city_path = GEO_DIR / "cities.csv"
    with city_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["city", "ascii", "country", "region", "lat", "lon", "population", "alts"])
        writer.writerows(sorted(cities, key=lambda item: (-item[6], item[2], item[0])))

    return len(countries), sum(len(v) for v in subdivisions.values()), len(cities)


def _alternates(raw: str, name: str, ascii_name: str) -> list:
    """Local spellings worth matching, keeping the file small.

    GeoNames names a capital in English — ``Munich``, ``Vienna``, ``Prague`` —
    so a searcher who types ``München`` or ``Wien`` reaches nothing without this
    column. A spelling with an accent is the local one, so it ranks above the
    transliterations, and a name in another script stays out: the search index
    folds accents but cannot fold an alphabet. The cap keeps one well-travelled
    city from carrying a hundred rows.
    """
    seen = {name.casefold(), ascii_name.casefold()}
    accented: list = []
    plain: list = []
    for candidate in (raw or "").split(","):
        candidate = candidate.strip()
        if not candidate or candidate.casefold() in seen:
            continue
        if len(candidate) > 46 or not _is_latin(candidate):
            continue
        if not candidate.replace(" ", "").replace("-", "").replace("'", "").isalpha():
            continue
        seen.add(candidate.casefold())
        (plain if candidate.isascii() else accented).append(candidate)
    accented.sort(key=len)
    # ``PRG`` and ``prak`` sit in the same list as ``Prague``; a proper noun is
    # the spelling a searcher types, so mixed case wins the limited slots.
    plain.sort(key=lambda text: (0 if text[0].isupper() and not text.isupper() else 1, len(text)))
    return (accented + plain)[:8]


def _is_latin(text: str) -> bool:
    """True when every letter belongs to the Latin script."""
    import unicodedata

    for char in text:
        if not char.isalpha():
            continue
        if "LATIN" not in unicodedata.name(char, "LATIN"):
            return False
    return True


def verify_global() -> bool:
    """Check the three places the international path depends on."""
    sys.path.insert(0, str(REPO))
    from engine.locations import normalize_location

    checks = {
        "Toronto, ON": "CA",
        "Vientiane, LA": "LA",
        "London, ENG, GB": "GB",
        "Santo Domingo, Dominican Republic": "DO",
        "Berlin, Germany": "DE",
        "New York, NY": "US",
    }
    ok = True
    for place, expected in checks.items():
        got = normalize_location(place)["country"]
        if got != expected:
            print(f"  ! {place!r} read as {got!r}, expected {expected!r}")
            ok = False
    if ok:
        print(f"  ok {len(checks)} places resolve to the right country")
    return ok


def verify() -> bool:
    """Check one known metro: 25 miles of Long Island City."""
    sys.path.insert(0, str(REPO))
    from engine.locations import expand_radius

    found = expand_radius("11101", 25)
    names = {label.split(",")[0].strip().casefold() for label in found}
    missing = [name for name in ("newark", "elizabeth") if name not in names]
    if missing:
        print(f"  ! 25 mi of 11101 did not reach: {', '.join(missing)}")
        return False
    if "boston" in names:
        print("  ! 25 mi of 11101 reached Boston, which is 190 miles away")
        return False
    print(f"  ok 25 mi of 11101 covers {len(found)} cities, Newark and Elizabeth included")
    return True


def main() -> None:
    parser = argparse.ArgumentParser(description="Download the geo bundle")
    parser.add_argument("--url", default=DEFAULT_URL, help=f"US source archive (default {DEFAULT_URL})")
    parser.add_argument(
        "--global",
        dest="global_only",
        action="store_true",
        help="build countries.json and cities.csv for every country",
    )
    parser.add_argument("--all", action="store_true", help="build the US ZIP bundle and the global one")
    parser.add_argument(
        "--postal",
        metavar="CC",
        default="",
        help="build data/geo/postal/<CC>.csv for one country, e.g. GB",
    )
    args = parser.parse_args()

    if args.postal:
        code, rows = build_postal(args.postal)
        print(f"  wrote {rows:,} postal codes -> data/geo/postal/{code}.csv")
        print("Radius search reads the table automatically; a postal code it does not hold")
        print("falls back to the city radius.")
        return

    run_us = not args.global_only
    run_global = args.global_only or args.all

    if run_us:
        print(f"Fetching {args.url}")
        raw = download(args.url)
        print(f"  got {len(raw) / 1_000_000:.1f} MB")
        zip_rows, city_rows = build(raw)
        print(f"  wrote {zip_rows:,} ZIP codes -> data/geo/us_zips.csv")
        print(f"  wrote {city_rows:,} cities   -> data/geo/us_cities.csv")

    if run_global:
        print("Fetching country, subdivision, and city data")
        countries, subdivisions, cities = build_global()
        print(f"  wrote {countries:,} countries   -> data/geo/countries.json")
        print(f"  wrote {subdivisions:,} subdivisions -> data/geo/countries.json")
        print(f"  wrote {cities:,} cities      -> data/geo/cities.csv")

    if run_us and not verify():
        raise SystemExit("geo bundle built but failed verification")
    if run_global and not verify_global():
        raise SystemExit("global bundle built but failed verification")
    print("Radius search is ready. Sweepy finds the bundle automatically.")


if __name__ == "__main__":
    main()
