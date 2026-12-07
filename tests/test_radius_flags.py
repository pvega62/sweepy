"""Radius flags and place routing, checked at the point the CLI hands off."""

import argparse

import swee
from engine.locations import country_for_search


def _args(**overrides):
    base = dict(
        sources=None,
        jobspy_sites=None,
        hirehunt_sources=None,
        jobdrop_sites=None,
        openroles_companies=None,
        timeout=None,
        cache_ttl=None,
        no_cache=False,
        history_days=None,
        no_history=False,
    )
    base.update(overrides)
    return argparse.Namespace(**base)


def test_radius_unit_km_writes_radius_km_and_clears_miles():
    """A London user typing ``--radius 40 --radius-unit km`` must get 40 km.

    Regression: the flag always wrote ``radius_miles``, so the value became
    40 miles and the search reached twice as far as asked.
    """
    profile = {"search": {"radius_miles": 25.0}}
    out = swee._apply_runtime_overrides(profile, _args(radius=40.0, radius_unit="km"))
    assert out["search"]["radius_km"] == 40.0
    assert out["search"]["radius_unit"] == "km"
    assert "radius_miles" not in out["search"]


def test_a_bare_radius_is_miles_when_nothing_names_a_unit():
    """The flag's own default is miles, and the help says so."""
    out = swee._apply_runtime_overrides({"search": {}}, _args(radius=25.0))
    assert out["search"]["radius_miles"] == 25.0
    assert swee._radius_request(out["search"], "US") == (25.0, "mi")
    assert swee._radius_request(out["search"], "GB") == (25.0, "mi")


def test_a_bare_radius_keeps_the_unit_the_profile_chose():
    """A London profile that says ``km`` must not be read as miles."""
    profile = {"search": {"radius_km": 40.0, "radius_unit": "km"}}
    out = swee._apply_runtime_overrides(profile, _args(radius=25.0))
    assert out["search"]["radius_km"] == 25.0
    assert "radius_miles" not in out["search"]
    assert swee._radius_request(out["search"], "GB") == (25.0, "km")


def test_a_bare_radius_forgets_a_stale_km_unit_from_the_profile():
    """Regression: ``radius_miles`` plus a leftover ``km`` read as kilometres."""
    profile = {"search": {"radius_km": 40.0, "radius_unit": "km"}}
    out = swee._apply_runtime_overrides(profile, _args(radius=25.0, radius_unit="mi"))
    assert "radius_km" not in out["search"]
    assert out["search"]["radius_unit"] == "mi"
    assert swee._radius_request(out["search"], "US") == (25.0, "mi")


def test_a_bare_city_leaves_the_country_blank_on_purpose():
    """Guessing sent ``London`` to the American Indeed site without a word.

    The blank is deliberate: ``swee.py`` logs the fix instead of inventing a
    country, so this test fails if someone later defaults to ``usa``.
    """
    assert country_for_search("London", "") == ""
    assert country_for_search("London", "GB") == "GB"
    assert country_for_search("London, UK", "") == "GB"
    assert country_for_search("New York, NY", "") == "US"
