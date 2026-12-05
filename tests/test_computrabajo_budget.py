"""The Computrabajo request budget: per sweep, never per query.

Regression: ``max_details`` bounded each search call, so six searches turned a
default of eight into forty-eight posting pages. These tests pin the sweep-wide
allowance and the defaults that ship with it.
"""

import pytest

from engine import discovery
from engine.sweep_config import _NATIVE_SOURCES

SEARCH_TITLES = ["ejecutivo de ventas", "asesor comercial", "vendedor"]


def _sources(**computrabajo):
    sources = {key: {"enabled": False} for key in _NATIVE_SOURCES}
    sources["builtinnyc"] = {"enabled": False}
    sources["computrabajo"] = {"enabled": True, **computrabajo}
    return sources


def _job(index: str, body: bool = True) -> dict:
    return {
        "id": index,
        "platform": "Computrabajo",
        "url": f"https://do.computrabajo.com/oferta/{index}",
        "title": "ejecutivo de ventas",
        "company": "Empresa",
        "location": "Santo Domingo",
        "description": "texto del puesto" if body else "",
        "min_amount": 0.0,
        "max_amount": 0.0,
        "currency": "DOP",
        "remote": False,
        "workplace_type": "",
    }


def _run(monkeypatch, body: bool = True, **computrabajo):
    """Run the reader against a fake board that answers three cards per query."""
    allowances = []

    def fake_fetch(title, country, city="", timeout=20, **kwargs):
        allowances.append(kwargs.get("max_details"))
        return [_job(f"{title}-{index}", body=body) for index in range(3)]

    monkeypatch.setattr(discovery, "fetch_computrabajo", fake_fetch)
    discovery._discover_sources_core(
        _sources(**computrabajo),
        SEARCH_TITLES,
        "Santo Domingo, Dominican Republic",
        country="DO",
        local_titles=SEARCH_TITLES,
    )
    return allowances


def test_the_posting_page_budget_is_spent_across_the_whole_sweep(monkeypatch):
    """Three bodies per query against a budget of four leaves nothing at the third."""
    assert _run(monkeypatch, max_details=4) == [4, 1, 0]


def test_the_sweep_allowance_counts_down_by_the_bodies_that_arrived(monkeypatch):
    assert _run(monkeypatch, max_details=16) == [16, 13, 10]


def test_the_shipped_default_spends_sixteen_pages_on_three_searches(monkeypatch):
    """The default is what a profile gets when it names no budget at all."""
    assert _run(monkeypatch) == [16, 13, 10]


def test_a_board_that_returns_cards_alone_never_eats_the_budget(monkeypatch):
    """A body that never arrived must not count as a page spent."""
    assert _run(monkeypatch, body=False, max_details=4) == [4, 4, 4]


def test_turning_detail_pages_off_costs_no_posting_request(monkeypatch):
    assert _run(monkeypatch, max_details=16, detail_pages=False) == [0, 0, 0]


@pytest.mark.parametrize("cap, expected", [(2, 2), (0, len(SEARCH_TITLES))])
def test_the_search_ceiling_holds_or_disappears(monkeypatch, cap, expected):
    """Zero means every local title, reading the way ``max_queries`` does."""
    calls = []

    def fake_fetch(title, country, city="", timeout=20, **kwargs):
        calls.append(title)
        return []

    monkeypatch.setattr(discovery, "fetch_computrabajo", fake_fetch)
    discovery._discover_sources_core(
        _sources(max_searches=cap, detail_pages=False),
        SEARCH_TITLES,
        "Santo Domingo",
        country="DO",
        local_titles=SEARCH_TITLES,
    )

    assert calls == SEARCH_TITLES[:expected]


def test_a_negative_budget_reads_as_no_posting_pages(monkeypatch):
    """A hand-edited profile can say -1; that must not turn into a request storm."""
    assert _run(monkeypatch, max_details=-1) == [0, 0, 0]
