"""Tests for the sector catalogue and its wiring into a search plan."""

import pytest

import swee
from engine import sectors
from engine.sources._common import title_excluded, title_matches

ALL_CODES = [
    "11", "13", "15", "17", "19", "21", "23", "25", "27", "29", "31", "33",
    "35", "37", "39", "41", "43", "45", "47", "49", "51", "53", "55",
]


def test_every_sector_file_loads():
    assert sectors.available_codes() == ALL_CODES


def test_sector_field_matches_its_filename():
    for code, data in sectors._load_all().items():
        assert data["sector"] == code, code


def test_sector_file_carries_the_fields_the_loader_reads():
    for code, data in sectors._load_all().items():
        assert data["name"], code
        assert data["coverage"] in {"high", "medium", "low"}, code
        assert data["titles"], code


def test_every_alias_key_names_a_title_in_the_same_file():
    for code, data in sectors._load_all().items():
        titles = set(data["titles"])
        for canonical in (data.get("aliases") or {}):
            assert canonical in titles, f"{code}: alias for unknown title {canonical}"


def test_every_alias_value_is_a_string():
    for code, data in sectors._load_all().items():
        for canonical, aliases in (data.get("aliases") or {}).items():
            for alias in aliases:
                assert isinstance(alias, str) and alias.strip(), f"{code}: {canonical}"


def test_every_locale_block_names_a_title_in_the_same_file():
    for code, data in sectors._load_all().items():
        titles = set(data["titles"])
        for locale, block in (data.get("locales") or {}).items():
            for mode in ("search", "match"):
                for canonical in (block.get(mode) or {}):
                    assert canonical in titles, f"{code}/{locale}: unknown title {canonical}"


def test_the_canadian_blocks_carry_the_wording_the_boards_print():
    """A Canadian posting names roles in Canadian words, not in the canonicals."""
    block = sectors._load_all()["37"]["locales"]["en-CA"]
    assert "building operator" in block["search"]["custodian"]
    assert "heavy duty mechanic" in sectors._load_all()["49"]["locales"]["en-CA"]["search"][
        "diesel mechanic"
    ]
    # The Canadian layer reaches the match list a posting is filtered through,
    # and a searched local title gets a request of its own.
    planned = sectors.plan_search({"country": "CA", "titles": ["Custodian"], "sectors": ["37"]})
    assert planned["locale"] == "en-CA"
    assert "building operator" in planned["titles"]
    assert "building operator" in planned["extra_queries"]


def test_single_sector_resolves_to_queries_and_a_wider_match_list():
    result = sectors.resolve(["53"])
    assert len(result["queries"]) == 7
    assert len(result["titles"]) == 37
    assert "product manager" in result["exclude_titles"]
    assert result["sectors"][0]["code"] == "53"
    assert result["sectors"][0]["coverage"] == "high"


def test_sector_53_keeps_the_qualified_operations_titles_only():
    titles = [title.casefold() for title in sectors.resolve(["53"])["titles"]]
    assert "operations manager" not in titles
    assert "warehouse operations manager" in titles
    assert "distribution operations manager" in titles


def test_exclude_is_pruned_when_another_sector_wants_the_title():
    combined = sectors.resolve(["53", "43"])
    assert "office manager" in [t.casefold() for t in combined["titles"]]
    assert "office manager" not in [t.casefold() for t in combined["exclude_titles"]]


def test_case_manager_survives_a_53_and_21_stack():
    combined = sectors.resolve(["53", "21"])
    assert "case manager" in [t.casefold() for t in combined["titles"]]
    assert "case manager" not in [t.casefold() for t in combined["exclude_titles"]]


def test_all_expands_the_whole_catalogue():
    result = sectors.resolve("all")
    assert len(result["sectors"]) == 23
    assert len(result["queries"]) == 190
    assert len(result["titles"]) == 1005


def test_unknown_code_names_the_valid_ones():
    with pytest.raises(ValueError) as err:
        sectors.resolve(["99"])
    assert "99" in str(err.value)
    assert "53" in str(err.value)


def test_padded_code_resolves():
    assert sectors.resolve(["53-0000"])["sectors"][0]["code"] == "53"


def test_aliases_stay_scoped_to_their_sector():
    transport = sectors.resolve(["53"])["aliases"]
    healthcare = sectors.resolve(["31"])["aliases"]
    assert transport
    assert healthcare
    assert not set(transport) & set(healthcare)


def test_plan_search_combines_a_manual_alias_map():
    planned = sectors.plan_search({"titles": ["x"], "title_aliases": {"x": ["y", "z"]}})
    assert planned["titles"] == ["x", "y", "z"]
    assert planned["queries"] == ["x"]


def test_plan_search_with_a_sector_keeps_the_manual_titles():
    planned = sectors.plan_search({"titles": ["zzz not a sector title"], "sectors": ["53"]})
    assert "zzz not a sector title" in planned["queries"]
    assert "zzz not a sector title" in planned["titles"]
    assert len(planned["queries"]) == 8


def test_plan_search_reads_the_singular_sector_key():
    planned = sectors.plan_search({"sector": "53"})
    assert planned["sectors"][0]["code"] == "53"


def test_describe_labels_a_stack():
    label = sectors.describe(sectors.resolve(["53", "43"]))
    assert label.startswith("53 Transportation and Material Moving")
    assert " + " in label


def test_thin_lists_only_low_coverage_sectors():
    thin = sectors.thin(sectors.resolve("all"))
    assert [item["code"] for item in thin] == ["23", "45", "47", "55"]


def test_a_posting_matched_only_through_an_alias_is_recognized():
    planned = sectors.plan_search({"sectors": ["53"]})
    assert "warehouse team lead" not in planned["queries"]
    assert title_matches("Warehouse Team Lead - Nights", planned["titles"]) is True
    assert title_matches("Operations Manager", planned["titles"]) is False


def test_title_excluded_needs_a_real_overlap():
    assert title_excluded("Account Manager", ["account manager"]) is True
    assert title_excluded("Senior Account Manager, West", ["account manager"]) is True
    assert title_excluded("Warehouse Manager", ["account manager"]) is False
    assert title_excluded("", ["account manager"]) is False
    assert title_excluded(None, ["account manager"]) is False
    assert title_excluded("Account Manager", []) is False


def test_cap_queries_truncates_and_logs():
    lines = []
    capped = swee._cap_queries(["a", "b", "c", "d"], {"max_queries": 2}, lines.append)
    assert capped == ["a", "b"]
    assert any("Query budget: 2 of 4" in line for line in lines)


def test_cap_queries_leaves_a_short_list_alone():
    lines = []
    capped = swee._cap_queries(["a", "b"], {"max_queries": 12}, lines.append)
    assert capped == ["a", "b"]
    assert lines == []


def test_cap_queries_treats_zero_as_no_cap():
    queries = ["t%d" % i for i in range(30)]
    assert swee._cap_queries(queries, {"max_queries": 0}, lambda line: None) == queries


def test_cap_queries_defaults_to_twelve():
    queries = ["t%d" % i for i in range(30)]
    assert len(swee._cap_queries(queries, {}, lambda line: None)) == 12
