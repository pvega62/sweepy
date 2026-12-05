"""Pick a PDF font that can actually draw the words in the report.

Reportlab's built-in Helvetica is WinAnsi, so it silently drops anything outside
Latin-1. A Moscow posting printed ``IIIIII, Russia`` for ``Москва`` and a
Beijing location vanished. Neither raised an error, which is the worst outcome:
the report looks complete and the place is wrong.

The fix reads the text first, then picks the first installed font whose glyph
table covers every character. Common files across Windows, macOS, and Linux are
tried in order; when none covers everything, the widest one wins and the caller
can report what it could not draw.
"""

from __future__ import annotations

import logging
import os
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

log = logging.getLogger("sweepy.engine.fonts")

# (family label, regular, bold, italic). A missing variant falls back to the
# regular file, so a family with one weight still works.
#
# Latin-first families come first so an English report keeps its usual
# typography; the Chinese and Japanese families follow, because a broad CJK
# font also contains Latin letters and would otherwise win every selection.
_CANDIDATES: Sequence[Tuple[str, str, str, str]] = (
    (
        "Arial Unicode",
        "/Library/Fonts/Arial Unicode.ttf",
        "/Library/Fonts/Arial Unicode.ttf",
        "/Library/Fonts/Arial Unicode.ttf",
    ),
    (
        "Segoe UI",
        r"C:\Windows\Fonts\segoeui.ttf",
        r"C:\Windows\Fonts\segoeuib.ttf",
        r"C:\Windows\Fonts\segoeuii.ttf",
    ),
    (
        "Arial",
        r"C:\Windows\Fonts\arial.ttf",
        r"C:\Windows\Fonts\arialbd.ttf",
        r"C:\Windows\Fonts\ariali.ttf",
    ),
    (
        "DejaVu Sans",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Oblique.ttf",
    ),
    (
        "Noto Sans",
        "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf",
        "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
        "/usr/share/fonts/truetype/noto/NotoSans-Italic.ttf",
    ),
    (
        "Liberation Sans",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Italic.ttf",
    ),
    (
        "PingFang SC",
        "/System/Library/Fonts/PingFang.ttc",
        "/System/Library/Fonts/PingFang.ttc",
        "/System/Library/Fonts/PingFang.ttc",
    ),
    (
        "Noto Sans CJK",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    ),
    (
        "Microsoft YaHei",
        r"C:\Windows\Fonts\msyh.ttc",
        r"C:\Windows\Fonts\msyhbd.ttc",
        r"C:\Windows\Fonts\msyh.ttc",
    ),
    (
        "Helvetica",
        "/System/Library/Fonts/Helvetica.ttc",
        "/System/Library/Fonts/Helvetica.ttc",
        "/System/Library/Fonts/Helvetica.ttc",
    ),
)

# Fonts Sweepy ships with reportlab. Latin-1 only, so they are the last resort
# before the built-in Helvetica.
_BUNDLED = (
    ("Vera", "Vera.ttf", "VeraBd.ttf", "VeraIt.ttf"),
)

_REGISTERED: Dict[str, str] = {}


def _register(family: str, regular: str, bold: str, italic: str) -> Optional[str]:
    """Register one family and return its regular face name, or ``None``."""
    if family in _REGISTERED:
        return _REGISTERED[family]
    if not regular or not os.path.exists(regular):
        return None
    names = {}
    for role, path in (("regular", regular), ("bold", bold or regular), ("italic", italic or regular)):
        face = f"Sweepy{family.replace(' ', '')}-{role}"
        source = path if os.path.exists(path) else regular
        try:
            pdfmetrics.registerFont(TTFont(face, source, subfontIndex=0))
        except Exception as exc:  # a font that will not load is not a failure
            log.debug("Font %s (%s) did not load: %s", family, source, exc)
            return None
        names[role] = face
    try:
        pdfmetrics.registerFontFamily(
            family,
            normal=names["regular"],
            bold=names["bold"],
            italic=names["italic"],
            boldItalic=names["bold"],
        )
    except Exception:  # noqa: BLE001 - registration of the family is a convenience
        pass
    _REGISTERED[family] = names["regular"]
    return names["regular"]


def _glyphs(face: str) -> set:
    """Code points the font actually draws.

    A missing character maps to glyph 0, which draws an empty box, so glyph 0
    counts as missing. Without that filter a font looked complete and the text
    still vanished from the page.
    """
    try:
        font = pdfmetrics.getFont(face)
    except Exception:
        return set()
    table = getattr(getattr(font, "face", None), "charToGlyph", None) or {}
    return {code for code, glyph in table.items() if glyph}


def _families() -> Iterable[Tuple[str, str, str, str]]:
    yield from _CANDIDATES
    bundled_dir = os.path.join(os.path.dirname(__import__("reportlab").__file__), "fonts")
    for family, regular, bold, italic in _BUNDLED:
        yield (
            family,
            os.path.join(bundled_dir, regular),
            os.path.join(bundled_dir, bold),
            os.path.join(bundled_dir, italic),
        )


def choose(texts: Iterable[object] = ()) -> Tuple[str, str, str, Optional[str]]:
    """Return ``(regular, bold, italic, family)`` for the text about to be drawn.

    Prefers a family that covers every character present. With no text, or no
    covering font, falls back to the widest family, then to Helvetica.
    """
    wanted = {ord(char) for text in texts for char in str(text or "") if not char.isspace()}
    best: Optional[Tuple[int, str, str, str, str]] = None
    for family, regular, bold, italic in _families():
        regular_name = _register(family, regular, bold, italic)
        if not regular_name:
            continue
        covered = _glyphs(regular_name)
        missing = wanted - covered
        score = len(wanted) - len(missing)
        if best is None or score > best[0]:
            best = (score, regular_name, f"Sweepy{family.replace(' ', '')}-bold",
                    f"Sweepy{family.replace(' ', '')}-italic", family)
        if not missing:
            break
    if best is None:
        return "Helvetica", "Helvetica-Bold", "Helvetica-Oblique", None
    _score, regular_name, bold_name, italic_name, family = best
    return regular_name, bold_name, italic_name, family
