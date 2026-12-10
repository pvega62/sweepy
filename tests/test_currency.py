"""Tests for display-only currency conversion."""

import json

import pytest

import engine.currency as currency
from engine.currency import Rates


@pytest.fixture(autouse=True)
def _offline(tmp_path, monkeypatch):
    """Keep the suite off the network and off the developer's fx cache."""
    monkeypatch.setenv("SWEEPY_FX_CACHE_DIR", str(tmp_path / "fx"))
    currency._MEMO.clear()
    yield
    currency._MEMO.clear()


def _rates():
    return Rates(base="USD", rates={"CAD": 1.36, "EUR": 0.92}, as_of="2026-12-08", source="test")


def test_conversion_math():
    assert currency.convert(100.0, "CAD", "USD", _rates()) == pytest.approx(73.53, rel=1e-3)
    assert currency.convert(100.0, "USD", "CAD", _rates()) == pytest.approx(136.0)
    assert currency.convert(100.0, "CAD", "EUR", _rates()) == pytest.approx(67.65, rel=1e-3)


def test_an_unknown_pair_returns_none_not_a_guess():
    assert currency.convert(100.0, "XXX", "USD", _rates()) is None
    assert currency.convert(100.0, "CAD", "ZZZ", _rates()) is None
    assert currency.convert(100.0, "CAD", "USD", Rates("USD", {}, "", "none")) is None


def test_a_matching_currency_adds_no_fields():
    jobs = [{"currency": "USD", "min_amount": 70000, "max_amount": 90000, "salary_period": "year"}]

    changed = currency.annotate(jobs, target="USD", rates=_rates())

    assert changed == 0
    assert "converted_currency" not in jobs[0]


def test_a_foreign_card_gains_the_converted_fields():
    jobs = [
        {
            "currency": "CAD",
            "min_amount": 95000,
            "max_amount": 110000,
            "salary_period": "year",
        }
    ]

    changed = currency.annotate(jobs, target="USD", rates=_rates())

    assert changed == 1
    assert jobs[0]["converted_currency"] == "USD"
    assert jobs[0]["converted_min_amount"] == pytest.approx(69852, rel=1e-3)
    assert jobs[0]["fx_as_of"] == "2026-12-08"
    assert jobs[0]["converted_comp"].endswith("/ year")


def test_a_stale_as_of_survives_into_the_annotation():
    jobs = [{"currency": "CAD", "min_amount": 100000, "max_amount": 100000}]
    stale = Rates(base="USD", rates={"CAD": 1.36}, as_of="2026-01-02", source="snapshot")

    currency.annotate(jobs, target="USD", rates=stale)

    assert jobs[0]["fx_as_of"] == "2026-01-02"


def test_a_card_without_pay_is_left_alone():
    jobs = [{"currency": "CAD", "min_amount": 0, "max_amount": 0}]

    assert currency.annotate(jobs, target="USD", rates=_rates()) == 0
    assert "converted_comp" not in jobs[0]


def test_the_snapshot_is_used_when_the_network_is_down(tmp_path, monkeypatch):
    from pathlib import Path

    snapshot_path = tmp_path / "rates.json"
    snapshot_path.write_text(
        json.dumps(
            {
                "base": "USD",
                "as_of": "2026-12-05",
                "source": "snapshot",
                "rates": {"CAD": 1.36},
            }
        ),
        encoding="utf-8",
    )
    monkeypatch.setattr(currency, "SNAPSHOT", Path(snapshot_path))

    def _boom(*args, **kwargs):
        raise OSError("offline")

    monkeypatch.setattr("urllib.request.urlopen", _boom)

    rates = currency.load_rates("USD")

    assert rates.source == "snapshot"
    assert rates.as_of == "2026-12-05"


def test_the_committed_snapshot_parses():
    from pathlib import Path

    data = json.loads(Path("data/fx/rates.json").read_text(encoding="utf-8"))
    assert data["base"] == "USD"
    assert data["as_of"]
    assert "CAD" in data["rates"]


def test_below_salary_floor_still_refuses_to_convert():
    """The boundary this module must never cross: a foreign price never drops a posting."""
    from engine import discovery

    # The same figure in a different currency is never compared, so the posting
    # stays. Conversion is presentational and cannot influence this.
    assert discovery._below_salary_floor(100000, 90000, "year", "CAD", "USD") is False
    # In the profile's own currency the floor still works.
    assert discovery._below_salary_floor(100000, 90000, "year", "USD", "USD") is True
    assert discovery._below_salary_floor(50000, 90000, "year", "USD", "USD") is False


def test_enrich_annotates_cards_from_the_profile_country(monkeypatch):
    """The report, CSV, JSON, and MCP payloads all read a card, so enrich converts."""
    from engine import enrich

    monkeypatch.setattr(
        currency, "load_rates", lambda base="USD", **kw: _rates()
    )
    profile = {
        "name": "Test",
        "search": {"country": "US"},
        "resume": {"tracks": [{"name": "Tech Writer", "color": "#1D4ED8"}]},
    }
    job = {
        "title": "Technical Writer",
        "company": "Acme",
        "platform": "Job Bank",
        "url": "https://example.com/job",
        "location": "Toronto",
        "description": "Write the docs.",
        "min_amount": 95000,
        "max_amount": 110000,
        "currency": "CAD",
        "salary_period": "year",
        "match_score": 60,
        "badge": "Slate",
    }

    card = enrich.enrich_jobs([job], profile)[0]

    assert card["currency"] == "CAD"
    assert card["min_amount"] == 95000
    assert card["converted_currency"] == "USD"
    assert card["fx_as_of"] == "2026-12-08"


def test_enrich_leaves_cards_alone_when_conversion_is_off(monkeypatch):
    from engine import enrich

    monkeypatch.setattr(currency, "load_rates", lambda base="USD", **kw: _rates())
    profile = {
        "name": "Test",
        "search": {"country": "US"},
        "report": {"currency_conversion": {"enabled": False}},
        "resume": {"tracks": [{"name": "Tech Writer", "color": "#1D4ED8"}]},
    }
    job = {
        "title": "Technical Writer",
        "company": "Acme",
        "url": "https://example.com/job",
        "description": "Write the docs.",
        "min_amount": 95000,
        "max_amount": 110000,
        "currency": "CAD",
        "match_score": 60,
        "badge": "Slate",
    }

    assert "converted_comp" not in enrich.enrich_jobs([job], profile)[0]


def test_the_card_and_the_pdf_both_show_the_converted_figure():
    from engine.pdf_builder import format_compensation
    from engine.report import _converted_line

    card = {
        "currency": "CAD",
        "min_amount": 95000,
        "max_amount": 110000,
        "salary_period": "year",
        "converted_comp": "70K - 81K USD / year",
        "fx_as_of": "2026-12-08",
    }

    assert "70K - 81K USD / year" in _converted_line(card)
    assert "2026-12-08" in _converted_line(card)
    assert "70K - 81K USD / year" in format_compensation(card)
    assert _converted_line({}) == ""
