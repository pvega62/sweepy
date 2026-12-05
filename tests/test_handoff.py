"""Tests for the assisted-handoff deep links."""

from __future__ import annotations

from engine.handoff import (
    SOURCES,
    console_lines,
    craigslist_city,
    group_by_source,
    search_links,
)


def test_craigslist_city_strips_state_and_spaces():
    assert craigslist_city("New York, NY") == "newyork"
    assert craigslist_city("Jersey City, NJ") == "jerseycity"
    assert craigslist_city("") == ""


def test_craigslist_city_refuses_a_zip():
    assert craigslist_city("11101") == ""


def test_every_link_carries_the_title_and_the_place():
    links = search_links(["warehouse manager"], "New York, NY", limit_titles=1)

    by_source = group_by_source(links)
    assert set(by_source) == set(SOURCES)
    indeed = by_source["Indeed"][0]["url"]
    assert "q=warehouse+manager" in indeed
    assert "l=New+York%2C+NY" in indeed


def test_indeed_carries_the_radius_when_the_profile_names_one():
    links = search_links(["warehouse manager"], "New York, NY", 25, limit_titles=1)
    indeed = next(link for link in links if link["source"] == "Indeed")

    assert indeed["url"].endswith("&radius=25")


def test_craigslist_uses_the_city_subdomain():
    links = search_links(["warehouse manager"], "New York, NY", limit_titles=1)
    craigslist = next(link for link in links if link["source"] == "Craigslist")

    assert craigslist["url"].startswith("https://newyork.craigslist.org/search/jjj?query=")


def test_craigslist_is_skipped_without_a_city():
    links = search_links(["warehouse manager"], "", limit_titles=1)

    assert all(link["source"] != "Craigslist" for link in links)


def test_limit_titles_caps_the_block():
    links = search_links(["one", "two", "three"], "Newark, NJ", limit_titles=2)

    assert {link["title"] for link in links} == {"one", "two"}


def test_no_titles_produce_no_links():
    assert search_links([], "New York, NY") == []


def test_every_source_names_why_it_is_a_link():
    links = search_links(["writer"], "Austin, TX", limit_titles=1)

    assert all(link["reason"] for link in links)


def test_console_lines_group_by_source():
    links = search_links(["writer"], "Austin, TX", limit_titles=1)
    lines = console_lines(links)
    text = "\n".join(lines)

    assert "Search these yourself" in text
    assert "Indeed" in text
    assert "https://www.indeed.com/jobs?q=writer" in text


def test_console_lines_are_empty_without_links():
    assert console_lines([]) == []


def test_the_block_never_claims_a_source_was_unreadable():
    """A London run listed 72 Indeed postings and then said Indeed was closed.

    The header and the Indeed line both carried that claim. A report that
    contradicts its own counts teaches a reader to distrust the rest of it.
    """
    links = search_links(["writer"], "London, UK", limit_titles=1, country="GB")
    text = "\n".join(console_lines(links))

    assert "cannot read" not in text
    assert "blocks automated" not in text
    assert "a browser adds filters" in text


def test_a_source_with_no_reader_still_says_so():
    """Craigslist has no reader at all, and that stays visible."""
    links = search_links(["writer"], "Austin, TX", limit_titles=1)
    text = "\n".join(console_lines(links))
    craigslist = next(link for link in links if link["source"] == "Craigslist")

    assert craigslist["reason"] == "blocks automated requests"
    assert "Craigslist - blocks automated requests" in text


def test_indeed_names_the_filters_a_browser_adds():
    links = search_links(["writer"], "Austin, TX", limit_titles=1)
    indeed = next(link for link in links if link["source"] == "Indeed")

    assert indeed["reason"] == "Sweepy reads it; a browser adds filters"

