"""Convert a posting's pay into the reader's currency, for display only.

A Canadian profile reads CAD from Job Bank and Talent.com and USD from LinkedIn,
so a report page shows ``CA$95K`` beside ``$70K`` with no common unit. This module
converts one into the other **for display**, and nothing else.

The boundary matters: :func:`engine.discovery._below_salary_floor` deliberately
refuses to convert, because dropping a posting over a guessed exchange rate would
lose real roles. That guarantee survives here. Conversion annotates a card and
never filters one, and every converted figure carries the rate's ``as_of`` date so
a stale table can never pass as live.

Rates come from the ECB reference feed through ``api.frankfurter.app``: no key, no
account. A committed snapshot at ``data/fx/rates.json`` covers an offline run.
"""

from __future__ import annotations

import json
import logging
import os
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional

log = logging.getLogger("sweepy.engine.currency")

FRANKFURTER = "https://api.frankfurter.app/latest"
SNAPSHOT = Path(__file__).resolve().parent.parent / "data" / "fx" / "rates.json"
DEFAULT_TTL_HOURS = 24
TIMEOUT = 15.0

# Field names annotate() adds, in the order a report reads them.
ANNOTATION_FIELDS = (
    "converted_currency",
    "converted_min_amount",
    "converted_max_amount",
    "converted_period",
    "fx_rate",
    "fx_as_of",
    "converted_comp",
)


@dataclass(frozen=True)
class Rates:
    base: str
    rates: Dict[str, float]
    as_of: str
    source: str


# One lookup per base per process: enrich runs once a sweep, but tests and the MCP
# card renderer can call it repeatedly, and a second network probe buys nothing.
_MEMO: Dict[str, Rates] = {}


def _cache_dir() -> Path:
    return Path(os.environ.get("SWEEPY_FX_CACHE_DIR") or ".cache/fx")


def _cached(base: str, ttl_hours: int) -> Optional[Rates]:
    path = _cache_dir() / f"{base.lower()}.json"
    if not path.exists():
        return None
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if time.time() - float(payload.get("ts") or 0) >= max(0, ttl_hours) * 3600:
        return None
    rates = payload.get("rates")
    if not isinstance(rates, dict):
        return None
    return Rates(
        base=str(payload.get("base") or base),
        rates={k: float(v) for k, v in rates.items()},
        as_of=str(payload.get("as_of") or ""),
        source=str(payload.get("source") or "frankfurter"),
    )


def _write_cache(rates: Rates) -> None:
    directory = _cache_dir()
    try:
        directory.mkdir(parents=True, exist_ok=True)
        (directory / f"{rates.base.lower()}.json").write_text(
            json.dumps(
                {
                    "ts": time.time(),
                    "base": rates.base,
                    "rates": rates.rates,
                    "as_of": rates.as_of,
                    "source": rates.source,
                }
            ),
            encoding="utf-8",
        )
    except OSError as exc:
        log.debug("Could not cache fx rates: %s", exc)


def _snapshot(base: str) -> Optional[Rates]:
    if not SNAPSHOT.exists():
        return None
    try:
        payload = json.loads(SNAPSHOT.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    rates = payload.get("rates")
    if not isinstance(rates, dict):
        return None
    return Rates(
        base=str(payload.get("base") or base),
        rates={k: float(v) for k, v in rates.items()},
        as_of=str(payload.get("as_of") or ""),
        source=str(payload.get("source") or "snapshot"),
    )


def load_rates(base: str = "USD", *, ttl_hours: int = DEFAULT_TTL_HOURS) -> Rates:
    """Return the exchange table, from cache, the network, or the snapshot.

    A network failure falls back to the committed snapshot rather than failing a
    sweep. The returned ``as_of`` always describes where the numbers came from.
    """
    code = (base or "USD").strip().upper()
    memo = _MEMO.get(code)
    if memo is not None:
        return memo
    cached = _cached(code, ttl_hours)
    if cached is not None:
        _MEMO[code] = cached
        return cached

    try:
        import urllib.request

        with urllib.request.urlopen(f"{FRANKFURTER}?from={code}", timeout=TIMEOUT) as response:
            payload = json.loads(response.read().decode("utf-8", "replace"))
        rates = payload.get("rates") or {}
        result = Rates(
            base=str(payload.get("base") or code),
            rates={k: float(v) for k, v in rates.items()},
            as_of=str(payload.get("date") or ""),
            source="frankfurter",
        )
        _write_cache(result)
        _MEMO[code] = result
        return result
    except Exception as exc:  # noqa: BLE001 - an offline run must still render
        log.debug("Live fx rates unavailable (%s); using the snapshot", exc)
        fallback = _snapshot(code)
        if fallback is not None:
            _MEMO[code] = fallback
            return fallback
        return Rates(base=code, rates={}, as_of="", source="none")


def convert(amount: float, source: str, target: str, rates: Rates) -> Optional[float]:
    """Convert ``amount`` between two currencies, or ``None`` when the pair is unknown.

    ``None`` is deliberate: a missing rate must leave the original figure alone
    rather than show an invented one.
    """
    src = (source or "").strip().upper()
    dst = (target or "").strip().upper()
    if not src or not dst:
        return None
    if src == dst:
        return float(amount)
    if not rates or not rates.rates:
        return None
    try:
        value = float(amount)
    except (TypeError, ValueError):
        return None

    base = rates.base.upper()
    if src == base:
        factor = rates.rates.get(dst)
    elif dst == base:
        rate = rates.rates.get(src)
        factor = (1.0 / rate) if rate else None
    else:
        src_rate = rates.rates.get(src)
        dst_rate = rates.rates.get(dst)
        factor = (dst_rate / src_rate) if src_rate and dst_rate else None
    if not factor:
        return None
    return value * factor


def _format_amount(value: float) -> str:
    if value >= 1000:
        thousands = value / 1000.0
        text = f"{thousands:.0f}" if abs(thousands - round(thousands)) < 0.05 else f"{thousands:.1f}"
        return f"{text}K"
    return f"{value:,.0f}"


def describe(rates: Rates) -> str:
    """One parenthetical naming the rate and its date, for a report line."""
    if not rates or not rates.as_of:
        return ""
    return f"@ {rates.as_of}"


def annotate(
    jobs: List[dict],
    *,
    target: str,
    rates: Optional[Rates] = None,
    rates_table: Optional[Rates] = None,
) -> int:
    """Add display-only converted fields to each card. Returns how many changed.

    A card already priced in the target currency gains nothing, and a card whose
    pair has no rate keeps its original figures untouched.
    """
    table = rates or rates_table
    if table is None:
        table = load_rates((target or "USD").strip().upper())
    if not table or not table.rates:
        return 0

    changed = 0
    for job in jobs or []:
        if not isinstance(job, dict):
            continue
        currency = str(job.get("currency") or "").strip().upper()
        min_amount = job.get("min_amount") or 0
        max_amount = job.get("max_amount") or 0
        if not currency or not (min_amount or max_amount):
            continue
        if currency == (target or "").strip().upper():
            continue

        converted_min = convert(min_amount, currency, target, table) if min_amount else None
        converted_max = convert(max_amount, currency, target, table) if max_amount else None
        if converted_min is None and converted_max is None:
            continue

        period = str(job.get("salary_period") or "year")
        low = converted_min if converted_min is not None else converted_max
        high = converted_max if converted_max is not None else converted_min
        piece = f"{_format_amount(low or 0)} - {_format_amount(high or 0)} {target.upper()}"
        job["converted_currency"] = target.upper()
        job["converted_min_amount"] = converted_min
        job["converted_max_amount"] = converted_max
        job["converted_period"] = period
        job["fx_rate"] = (
            (converted_min / min_amount) if (converted_min and min_amount) else None
        )
        job["fx_as_of"] = table.as_of
        job["converted_comp"] = f"{piece} / {period}"
        changed += 1
    return changed
