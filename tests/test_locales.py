"""Local titles: the words a board outside the United States actually prints.

Regression: a UK profile recognized ``staff nurse`` and ``sales assistant``
through the sector aliases and never asked any board for them, because the
query budget took the first N canonicals and the aliases were never queries at
all. Every test here fails against that code.
"""

import pytest

import swee
from engine import locales
from engine.sectors import plan_search


def _sent(planned, search):
    """What actually reaches the query engines, budget included."""
    return swee._cap_queries(
        planned["queries"],
        search,
        lambda _line: None,
        extras=planned.get("extra_queries") or (),
        locale=planned.get("locale") or "",
    )


# ---------------------------------------------------------------------------
# The country map
# ---------------------------------------------------------------------------


def test_a_british_place_asks_for_british_titles():
    assert locales.for_country("GB") == "en-GB"
    assert locales.for_country("gb") == "en-GB"


def test_a_spanish_speaking_place_asks_in_spanish():
    assert locales.for_country("DO") == "es"
    assert locales.for_country("MX") == "es"


def test_the_united_states_maps_to_nothing():
    """A blank locale is what keeps the American queries exactly as they were."""
    assert locales.for_country("US") == ""
    assert locales.for_country("") == ""
    assert locales.for_country(None) == ""


def test_every_mapped_locale_has_a_label():
    for locale in set(locales.LOCALE_BY_COUNTRY.values()):
        assert locales.label(locale) != locale


# ---------------------------------------------------------------------------
# The defect
# ---------------------------------------------------------------------------


def test_a_british_staff_nurse_is_searched_not_only_recognized():
    search = {"sectors": ["29"], "titles": [], "location": "London, UK"}
    planned = plan_search(search)

    assert "staff nurse" in planned["titles"]
    assert "staff nurse" in planned["extra_queries"]
    assert "staff nurse" in _sent(planned, search)


def test_a_british_sales_assistant_is_searched_not_only_recognized():
    search = {"sectors": ["41"], "titles": [], "location": "London, UK"}
    planned = plan_search(search)

    assert "sales assistant" in planned["titles"]
    assert "sales assistant" in _sent(planned, search)


def test_a_locale_title_survives_a_tight_query_budget():
    """The cap must trim canonicals, never the local title that replaced them."""
    search = {"sectors": ["41"], "titles": [], "location": "London, UK", "max_queries": 2}
    sent = _sent(plan_search(search), search)

    assert len([term for term in sent if term in plan_search(search)["queries"]]) == 2
    assert "sales assistant" in sent


# ---------------------------------------------------------------------------
# A Spanish market
# ---------------------------------------------------------------------------


def test_a_dominican_profile_asks_for_spanish_titles():
    search = {"sectors": ["41"], "titles": ["sales representative"], "country": "DO"}
    planned = plan_search(search)

    assert planned["locale"] == "es"
    assert "ejecutivo de ventas" in planned["extra_queries"]
    assert "ejecutivo de ventas" in planned["titles"]
    assert "ejecutivo de ventas" in _sent(planned, search)


def test_local_titles_are_bounded_by_their_own_budget():
    """A Spanish sales search has seven local terms; four are worth a request."""
    search = {"sectors": ["41"], "titles": [], "country": "DO"}
    planned = plan_search(search)
    sent = _sent(planned, search)

    assert len(planned["extra_queries"]) > 4
    assert len([term for term in sent if term in planned["extra_queries"]]) == 4


def test_max_locale_queries_zero_sends_every_local_title():
    search = {"sectors": ["41"], "titles": [], "country": "DO", "max_locale_queries": 0}
    planned = plan_search(search)
    sent = _sent(planned, search)

    assert set(planned["extra_queries"]) <= set(sent)


# ---------------------------------------------------------------------------
# Scoping and overrides
# ---------------------------------------------------------------------------


def test_a_local_title_never_crosses_sectors():
    """Spanish healthcare must not inherit a Spanish sales word."""
    planned = plan_search({"sectors": ["29"], "titles": [], "country": "ES"})

    assert "enfermero" in planned["extra_queries"]
    assert "ejecutivo de ventas" not in planned["titles"]
    assert "vendedor" not in planned["titles"]


def test_every_local_title_belongs_to_a_real_canonical():
    """A typo in a sector file would leave a local title stranded and unsent.

    The runtime scoping check drops a term whose canonical is absent, so a bad
    key fails silently. This test turns that silence into a failure.
    """
    from engine import sectors

    resolved = sectors.resolve(["41", "29", "43"])
    canonicals = {title.casefold() for title in resolved["titles"]}

    assert resolved["locales"], "no sector carries locale data"
    for locale, block in resolved["locales"].items():
        for mode in ("search", "match"):
            for canonical in block.get(mode) or {}:
                assert canonical.casefold() in canonicals, f"{locale}/{mode}/{canonical}"


def test_an_explicit_locale_beats_the_country():
    """A searcher in Madrid may still want English titles."""
    planned = plan_search({"sectors": ["41"], "titles": [], "country": "ES", "locale": "en-GB"})

    assert planned["locale"] == "en-GB"
    assert "sales assistant" in planned["extra_queries"]
    assert "ejecutivo de ventas" not in planned["extra_queries"]


def test_a_country_with_no_settled_language_adds_nothing():
    planned = plan_search({"sectors": ["41"], "titles": [], "country": "JP"})
    assert planned["locale"] == ""
    assert planned["extra_queries"] == []


# ---------------------------------------------------------------------------
# The unbuilt half of the old behaviour
# ---------------------------------------------------------------------------


def test_a_hand_written_alias_is_now_searched():
    planned = plan_search(
        {
            "titles": ["sales representative"],
            "title_aliases": {"sales representative": ["ejecutivo de ventas"]},
        }
    )

    assert planned["queries"] == ["sales representative"]
    assert planned["extra_queries"] == ["ejecutivo de ventas"]
    assert "ejecutivo de ventas" in _sent(planned, {})


# ---------------------------------------------------------------------------
# The American path must not move
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "search",
    [
        {"sectors": ["41"], "titles": [], "location": "New York, NY"},
        {"sectors": ["41"], "titles": [], "country": "US"},
        {"sectors": ["53"], "titles": ["warehouse manager"], "location": "Newark, NJ"},
    ],
)
def test_the_united_states_adds_no_local_titles(search):
    planned = plan_search(search)

    assert planned["locale"] == ""
    assert planned["extra_queries"] == []
    assert _sent(planned, search) == planned["queries"]


def test_an_american_sector_still_carries_eight_queries():
    assert len(plan_search({"sectors": ["41"], "location": "New York, NY"})["queries"]) == 8


# ---------------------------------------------------------------------------
# The warning for a market with no local words
# ---------------------------------------------------------------------------


def test_a_japanese_profile_is_told_its_titles_go_out_in_english():
    assert locales.needs_local_titles("JP") is True
    assert locales.needs_local_titles("PL") is True


@pytest.mark.parametrize("code", ["US", "IN", "ZA", "PH", "JM", "TT"])
def test_an_english_market_gets_no_warning(code):
    """These boards print the canonicals, so a warning would be noise."""
    assert locales.for_country(code) == ""
    assert locales.needs_local_titles(code) is False


@pytest.mark.parametrize("code", ["GB", "ES", "DO", "FR", "DE", "BR", "IT", "CA"])
def test_a_covered_locale_gets_no_warning(code):
    assert locales.for_country(code) != ""
    assert locales.needs_local_titles(code) is False


def test_canada_carries_its_own_words():
    """Canadian English is close to the American list, but not identical."""
    planned = plan_search({"sectors": ["31"], "titles": [], "country": "CA"})
    assert planned["locale"] == "en-CA"
    assert "registered practical nurse" in planned["extra_queries"]
    assert "registered practical nurse" not in planned["queries"]


def test_no_country_means_no_warning():
    """An undetermined country already logs its own line; two would confuse."""
    assert locales.needs_local_titles("") is False
    assert locales.needs_local_titles(None) is False


def test_the_run_log_names_the_missing_titles():
    """A Tokyo sweep said nothing about searching for English titles."""
    planned = plan_search({"sectors": ["41"], "titles": [], "country": "JP"})
    text = "\n".join(swee._locale_notice("JP", planned))

    assert "no local titles for" in text
    assert "Japan" in text
    assert "search.title_aliases" in text


def test_the_run_log_names_the_sector_gap_when_the_language_is_covered():
    """A Spanish profile with no sector carries no Spanish words at all."""
    planned = plan_search({"titles": ["receptionist"], "country": "ES"})
    text = "\n".join(swee._locale_notice("ES", planned))

    assert planned["locale"] == ""
    assert "no Spanish titles apply" in text
    assert "search.title_aliases" in text


@pytest.mark.parametrize(
    "search, country",
    [
        ({"sectors": ["41"], "titles": [], "country": "US"}, "US"),
        ({"sectors": ["41"], "titles": [], "country": "IN"}, "IN"),
        ({"sectors": ["41"], "titles": [], "country": "GB"}, "GB"),
        ({"sectors": ["41"], "titles": [], "country": "DO"}, "DO"),
    ],
)
def test_a_search_that_already_carries_local_words_says_nothing(search, country):
    assert swee._locale_notice(country, plan_search(search)) == []


def test_an_undetermined_country_keeps_its_own_single_line():
    assert swee._locale_notice("", plan_search({"sectors": ["41"]})) == []


def test_a_london_warehouse_profile_asks_for_british_titles():
    """A London advert says "warehouse operative" and "transport manager"."""
    planned = plan_search({"sectors": ["53"], "titles": [], "country": "GB"})

    assert planned["locale"] == "en-GB"
    assert "transport manager" in planned["extra_queries"]
    assert "distribution centre manager" in planned["extra_queries"]
    # Recognition terms cost no request, so the posting title is matched even
    # when the searcher never typed it.
    assert "warehouse operative" in planned["titles"]


def test_an_american_warehouse_profile_gets_no_british_words():
    planned = plan_search({"sectors": ["53"], "titles": [], "country": "US"})

    assert planned["extra_queries"] == []
    assert "warehouse operative" not in planned["titles"]


def test_swedish_and_dutch_locales_map_and_plan_local_titles():
    assert locales.for_country("SE") == "sv"
    assert locales.for_country("NL") == "nl"

    se_plan = plan_search({"sectors": ["41"], "titles": ["sales representative"], "country": "SE"})
    assert se_plan["locale"] == "sv"
    assert "säljare" in se_plan["extra_queries"]

    nl_plan = plan_search({"sectors": ["41"], "titles": ["account executive"], "country": "NL"})
    assert nl_plan["locale"] == "nl"
    assert "accountmanager" in nl_plan["extra_queries"]

