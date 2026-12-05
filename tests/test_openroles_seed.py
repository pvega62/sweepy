"""The curated OpenRoles board list, and the rule that reads it.

A profile that asks for OpenRoles but names no companies reads
``data/sources/openroles_companies.txt``. An explicit list still wins, and an
explicit empty list still means "off".
"""

import pytest

from engine.adapters.openroles_adapter import _targets
from engine.sources import load_openroles_companies
from engine.sweep_config import normalize_sources


def test_seed_file_lists_qualified_boards():
    companies = load_openroles_companies()

    assert len(companies) >= 40
    assert all(":" in name for name in companies)
    assert len(set(companies)) == len(companies)


def test_a_seeded_board_is_not_prefixed_twice():
    assert list(_targets(["greenhouse:figma"], ["greenhouse"])) == ["greenhouse:figma"]


def test_a_bare_slug_fans_out_across_the_named_atses():
    assert list(_targets(["figma"], ["greenhouse", "ashby"])) == [
        "greenhouse:figma",
        "ashby:figma",
    ]


def test_enabled_true_reads_the_seed_file():
    runtime = normalize_sources({"sources": {"openroles": {"enabled": True}}})

    assert "openroles" in runtime["enabled"]
    assert runtime["engines"]["openroles"]["companies"] == load_openroles_companies()


def test_sources_enabled_reads_the_seed_file():
    runtime = normalize_sources({"sources": {"enabled": ["openroles"]}})

    assert "openroles" in runtime["enabled"]
    assert runtime["engines"]["openroles"]["companies"]


def test_explicit_companies_win_over_the_seed():
    runtime = normalize_sources(
        {"sources": {"openroles": {"enabled": True, "companies": ["figma"]}}}
    )

    assert runtime["engines"]["openroles"]["companies"] == ["figma"]


def test_an_explicit_empty_list_keeps_the_engine_off():
    runtime = normalize_sources(
        {"sources": {"openroles": {"enabled": True, "companies": []}}}
    )

    assert "openroles" not in runtime["enabled"]


def test_a_profile_without_the_block_does_not_enable_it():
    runtime = normalize_sources({"sources": {"enabled": ["jobspy"]}})

    assert "openroles" not in runtime["enabled"]
    assert runtime["engines"]["openroles"]["companies"] == []


def test_a_us_search_keeps_every_seed():
    seeded = set(load_openroles_companies())
    us_only = set(load_openroles_companies("US"))

    assert us_only
    assert us_only <= seeded


def test_validate_sources_accepts_a_seeded_engine(tmp_path, monkeypatch):
    from engine.sweep_config import validate_sources

    runtime = normalize_sources({"sources": {"openroles": {"enabled": True}}})

    assert validate_sources({"openroles": runtime["engines"]["openroles"]}) == []
