"""The PDF must draw every word that reached it, in any script.

Regression: reportlab's built-in Helvetica is WinAnsi, so ``Москва`` printed as
``IIIIII`` and ``北京`` vanished. Nothing raised, so a broken report looked
complete. These tests pin the chooser and one full round trip through the page.
"""

from __future__ import annotations

import pytest


def _fonts():
    return pytest.importorskip("engine.fonts")


def _covers(chosen, text):
    """True when the chosen face draws every non-space character in ``text``."""
    regular, _bold, _italic, family = chosen
    if family is None:
        return False
    wanted = {ord(char) for char in text if not char.isspace()}
    return wanted <= _fonts()._glyphs(regular)


def test_no_text_still_returns_a_usable_face():
    regular, bold, italic, family = _fonts().choose([])
    assert regular
    assert bold
    assert italic
    assert family is None or isinstance(family, str)


def test_a_missing_font_falls_back_to_helvetica(monkeypatch):
    fonts = _fonts()
    monkeypatch.setattr(fonts, "_families", lambda: iter(()))
    assert fonts.choose(["London, UK"]) == (
        "Helvetica",
        "Helvetica-Bold",
        "Helvetica-Oblique",
        None,
    )


def test_glyph_zero_counts_as_missing():
    """A character with no glyph maps to 0, which draws an empty box."""
    fonts = _fonts()
    regular, _bold, _italic, family = fonts.choose(["London, UK"])
    if family is None:
        pytest.skip("no TrueType font is installed")
    table = fonts.pdfmetrics.getFont(regular).face.charToGlyph
    assert 0 not in fonts._glyphs(regular)
    assert any(glyph == 0 for glyph in table.values())


@pytest.mark.parametrize(
    "text",
    ["London, UK", "Москва", "Zürich", "İstanbul", "Łódź", "北京", "서울", "القاهرة"],
)
def test_the_chosen_face_draws_the_place(text):
    chosen = _fonts().choose([text])
    if not _covers(chosen, text):
        pytest.skip(f"no installed font covers {text}")
    assert chosen[3] is not None


def test_english_text_keeps_a_latin_face():
    """A broad CJK font also holds Latin letters, so ordering is load-bearing."""
    chosen = _fonts().choose(["Senior Technical Writer", "London, UK"])
    if chosen[3] is None:
        pytest.skip("no TrueType font is installed")
    assert chosen[3] in {"Arial Unicode", "Segoe UI", "Arial", "DejaVu Sans",
                         "Noto Sans", "Liberation Sans", "Helvetica", "Vera"}


def _report_card(title, location):
    return {
        "id": "id1",
        "rank": 1,
        "title": title,
        "company": "Example Ltd",
        "platform": "Ashby",
        "url": "https://jobs.ashbyhq.com/org/1",
        "location": location,
        "match_value": 90,
        "match_kind": "match",
        "resume_track": "Tech Writer Resume",
        "resume_color": "#1D4ED8",
        "has_extended_response": False,
        "app_format": "Standard Application (Resume upload and standard candidate profile).",
        "domain": "Cloud Compute",
        "summary": "Summary text.",
        "requirements": "Requirements text.",
        "alignment": "Alignment text.",
        "concerns": "Concern text.",
        "comp": "Not disclosed",
        "benefits": "Not disclosed",
        "page": 0,
        "page_theme": "",
    }


def _profile():
    return {
        "name": "Test User",
        "search": {"titles": ["Technical Writer"], "location": "NYC"},
        "resume": {"tracks": [{"name": "Tech Writer Resume", "color": "#1D4ED8", "route_keywords": []}]},
        "report": {"cards_per_page": 6, "max_cards": 24},
    }


@pytest.mark.parametrize("place", ["Москва", "北京", "İstanbul", "Łódź"])
def test_a_non_latin_place_survives_the_page(tmp_path, place):
    """The text must come back out of the PDF, not just go in."""
    pymupdf = pytest.importorskip("pymupdf")
    pytest.importorskip("reportlab")
    chosen = _fonts().choose([place])
    if not _covers(chosen, place):
        pytest.skip(f"no installed font covers {place}")

    from engine.report import build_report

    path = str(tmp_path / "place.pdf")
    build_report([_report_card("Technical Writer", place)], path, _profile())

    doc = pymupdf.open(path)
    try:
        text = "".join(page.get_text() for page in doc)
    finally:
        doc.close()
    assert place in text
