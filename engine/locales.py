"""Which language a country's job titles are written in.

A Dominican profile that sends ``sales representative`` to a Spanish-language
market asks the wrong question. The sector files carry English canonicals, so a
locale is the missing half: the words a local board actually prints.

Only locales with data in ``data/sectors/*.yaml`` appear here. A country that
maps to nothing keeps the English canonicals, which is exactly what the United
States already searches, so the American path cannot move.
"""

from __future__ import annotations

from typing import Dict, Tuple

# A country only appears when its working language is settled for job titles.
# Belgium is left out on purpose: French and Dutch titles both appear, and
# picking one would hide half the market. Switzerland is German by population
# share, so a Zurich user gets German titles.
LOCALE_BY_COUNTRY: Dict[str, str] = {
    # British English titles: sales assistant, staff nurse, personal assistant.
    "GB": "en-GB",
    "IE": "en-GB",
    "AU": "en-GB",
    "NZ": "en-GB",
    # Canadian English shares most titles with the American market, so the
    # distinct ones live in their own block: registered practical nurse,
    # educational assistant, shipper receiver.
    "CA": "en-CA",
    # Spanish: ejecutivo de ventas, asesor comercial.
    "ES": "es",
    "MX": "es",
    "AR": "es",
    "CO": "es",
    "PE": "es",
    "CL": "es",
    "EC": "es",
    "VE": "es",
    "PA": "es",
    "CR": "es",
    "GT": "es",
    "DO": "es",
    "HN": "es",
    "SV": "es",
    "NI": "es",
    "BO": "es",
    "PY": "es",
    "UY": "es",
    "CU": "es",
    # French: commercial, chargé d'affaires.
    "FR": "fr",
    "LU": "fr",
    "MC": "fr",
    "SN": "fr",
    "CI": "fr",
    "CM": "fr",
    # German: Vertriebsmitarbeiter, Vertriebsleiter.
    "DE": "de",
    "AT": "de",
    "CH": "de",
    # Portuguese: representante comercial, executivo de contas.
    "PT": "pt",
    "BR": "pt",
    "AO": "pt",
    "MZ": "pt",
    "CV": "pt",
    # Italian: rappresentante commerciale, responsabile vendite.
    "IT": "it",
    "SM": "it",
    # Swedish: säljare, kundansvarig.
    "SE": "sv",
    # Dutch: verkoper, accountmanager.
    "NL": "nl",
}

LOCALE_LABELS: Dict[str, str] = {
    "en-GB": "British English",
    "en-CA": "Canadian English",
    "es": "Spanish",
    "fr": "French",
    "de": "German",
    "pt": "Portuguese",
    "it": "Italian",
    "sv": "Swedish",
    "nl": "Dutch",
}

KNOWN: Tuple[str, ...] = tuple(LOCALE_LABELS)

# Countries whose boards print job titles in English even though no locale
# block exists for them, so the English canonicals are already the local words.
# A profile here needs no warning; one in Tokyo does.
ENGLISH_MARKETS: frozenset = frozenset(
    {
        "US", "CA", "GB", "IE", "AU", "NZ", "ZA", "SG", "IN", "PH",
        "NG", "KE", "GH", "MT", "CY", "JM", "TT", "GY", "BZ", "BS",
        "BB", "FJ", "PG", "MU", "ZW", "ZM", "UG", "TZ", "RW", "MW",
        "BW", "NA", "LS", "SZ",
    }
)


def for_country(code: object) -> str:
    """The locale a country's titles are written in, or ``""`` when unknown."""
    return LOCALE_BY_COUNTRY.get(str(code or "").strip().upper(), "")


def needs_local_titles(code: object) -> bool:
    """True when a country's boards print titles in a language we have no words for.

    Empty means no country is known, and an English market already searches the
    canonicals, so both stay quiet. Everything else warns: a Polish or Japanese
    profile was asking English titles in a market that does not use them, and
    the silence read as a search that worked.
    """
    text = str(code or "").strip().upper()
    if not text:
        return False
    if text in LOCALE_BY_COUNTRY or text in ENGLISH_MARKETS:
        return False
    return True


def label(locale: object) -> str:
    """A readable name for a locale code, falling back to the code itself."""
    text = str(locale or "").strip()
    return LOCALE_LABELS.get(text, text)
