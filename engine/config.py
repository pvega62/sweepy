from __future__ import annotations

import copy
import logging
import math
import os
import re
import shutil
import sys
from typing import Any, Callable, Dict, List, Optional, Tuple

import questionary
import yaml
from prompt_toolkit.application import Application
from prompt_toolkit.key_binding import KeyBindings, merge_key_bindings
from prompt_toolkit.key_binding.key_processor import KeyPress
from prompt_toolkit.keys import Keys
from prompt_toolkit.layout import Layout
from prompt_toolkit.layout.containers import Window
from prompt_toolkit.layout.controls import FormattedTextControl
from prompt_toolkit.styles import Style as PromptStyle

from engine.adapters import ADAPTERS
from engine.documents import CONVERTIBLE_SUFFIXES, SUPPORTED_SUFFIXES, convert_to_pdf
from engine.engine_defaults import (
    DEFAULT_HIREHUNT_SOURCES,
    DEFAULT_JOBDROP_SITES,
    DEFAULT_JOBSPY_SITES,
    DEFAULT_OPENROLES_ATS,
)
from engine.engines import (
    BOARD_CATALOG,
    ENGINE_CATALOG,
    board_summary,
    conflict_warnings,
    engine_status,
    install_command,
    install_engines,
    missing_engines,
    scrapes_table,
    status_table,
)
from engine.locations import country_for_search, normalize_location
from engine.logging import recent_log_lines
from engine.portfolio import (
    DEFAULT_PIECES_PER_CARD,
    MAX_PIECES_PER_CARD,
    PORTFOLIO_SUFFIXES,
    looks_like_url,
    normalize_portfolio,
    portfolio_errors,
)
from engine.portfolio import (
    SUPPORTED_LABEL as PORTFOLIO_LABEL,
)
from engine.sweep_config import legacy_profile_notice, normalize_sources, validate_sources
from engine.timefmt import DEFAULT_TIMEZONE as DEFAULT_FILENAME_TIMEZONE
from engine.timefmt import resolve_timezone
from engine.tracking import tracking_enabled
from engine.updater import update_sweepy

log = logging.getLogger("sweepy.engine.config")

DOCS_URL = "https://pvega62.github.io/software/docs/category/sweepy"
README_URL = "https://github.com/pvega62/sweepy/blob/main/README.md"

_MENU_WIDTH = 62
_LAST_PROFILE_FILE = os.path.join("profiles", ".last_profile")


def _console_supports(text: str) -> bool:
    """Report whether the active console encoding can render ``text``."""
    encoding = getattr(sys.stdout, "encoding", None) or "utf-8"
    try:
        text.encode(encoding)
        return True
    except (LookupError, UnicodeEncodeError):
        return False


BACK_LABEL = "← Back" if _console_supports("←") else "< Back"


class _GoBack(KeyboardInterrupt):
    """Esc pressed: leave this level and return to the menu above it.

    Subclasses ``KeyboardInterrupt`` so callers that only know the old cancel
    semantics still treat it as a cancelled prompt.
    """


_MENU_STYLE = questionary.Style(
    [
        ("qmark", "fg:#fbbf24 bold"),
        ("question", "fg:#e0f2fe bold"),
        ("answer", "fg:#34d399 bold"),
        ("pointer", "fg:#fbbf24 bold"),
        ("highlighted", "fg:#38bdf8 bold"),
        ("instruction", "fg:#94a3b8 italic"),
        ("text", "fg:#e2e8f0"),
        ("disabled", "fg:#64748b italic"),
    ]
)
_NO_COLOR_STYLE = questionary.Style(
    [
        (name, "")
        for name in (
            "qmark",
            "question",
            "answer",
            "pointer",
            "highlighted",
            "instruction",
            "text",
            "disabled",
        )
    ]
)
_COMMAND_HELP = [
    ("python swee.py", "Open this wizard's main menu"),
    ("python swee.py --run", "Sweep with your last saved profile"),
    ("python swee.py --profile FILE", "Sweep with one profile"),
    ("python swee.py --setup", "Open the wizard directly"),
    ("python swee.py --docx FILE", "Convert a DOCX resume to PDF"),
    ("python swee.py --convert FILE", "Convert any supported document to PDF"),
    ("python swee.py --version", "Show the engine and its dependencies"),
    ("python swee.py --debug", "Write a detailed log under logs/"),
    ("python swee.py --logs", "Print the newest log entries"),
    ("python swee.py --update", "Pull the latest code and dependencies"),
    ("python swee.py --check-update", "Report whether a newer version exists"),
    ("python swee.py --list-engines", "Show every engine and its install status"),
    ("python swee.py --install-engines X", "Download optional engines (all or a list)"),
]


def _hyperlink(label: str, url: str) -> str:
    """Emit an OSC 8 terminal hyperlink, or plain text when the terminal lacks support."""
    if not sys.stdout.isatty():
        return f"{label} ({url})"
    return f"\x1b]8;;{url}\x1b\\{label}\x1b]8;;\x1b\\"


def _boxed(lines: List[str], width: int = _MENU_WIDTH) -> List[str]:
    """Wrap text lines in a Unicode box with a fixed inner width."""
    body = [f"│{('  ' + line).ljust(width)[:width]}│" for line in lines]
    return ["┌" + "─" * width + "┐", *body, "└" + "─" * width + "┘"]


def _color(text: str, ansi_code: str) -> str:
    """Add terminal color when the output supports it and the user has not disabled it."""
    if not sys.stdout.isatty() or os.environ.get("NO_COLOR") is not None:
        return text
    return f"\x1b[{ansi_code}m{text}\x1b[0m"


def _centered_box(lines: List[str], width: int = _MENU_WIDTH) -> List[str]:
    """Center text inside a double-line welcome panel."""
    return [
        "╔" + "═" * width + "╗",
        *(f"║{line.center(width)}║" for line in lines),
        "╚" + "═" * width + "╝",
    ]


def _print_welcome_banner() -> None:
    """Show Sweepy's colorful welcome panel before opening the main menu."""
    _out(_color("       ✦          ·          ✧          ·          ✦", "38;5;220;1"))
    letters = [
        ["████", "█   ", "████", "   █", "████"],
        ["█   █", "█   █", "█ █ █", "██ ██", "█   █"],
        ["████", "█   ", "███ ", "█   ", "████"],
        ["████", "█   ", "███ ", "█   ", "████"],
        ["████", "█  █", "████", "█   ", "█   "],
        ["█   █", "█   █", " █ █ ", "  █  ", "  █  "],
    ]
    logo = ["  ".join(letter[row] for letter in letters) for row in range(5)]
    banner = _centered_box(
        [
            *logo,
            "S W E E P Y",
            "Search smarter, better, faster, stronger.",
            "Modern job hunting requires modern solutions.",
        ]
    )
    for index, line in enumerate(banner):
        if index in (0, len(banner) - 1):
            color = "38;5;220;1"
        elif 1 <= index <= 5:
            color = ("38;5;45;1", "38;5;81;1", "38;5;39;1", "38;5;75;1", "38;5;45;1")[index - 1]
        elif index == 6:
            color = "38;5;220;1"
        elif index == 7:
            color = "38;5;129;1"
        else:
            color = "38;5;81"
        _out(_color(line, color))
    slogan = "KNICKS IN FIVE"
    centered_slogan = slogan.center(_MENU_WIDTH + 2)
    slogan_start = centered_slogan.index(slogan)
    _out(
        _color(centered_slogan[:slogan_start], "38;5;81")
        + _color("KNICKS ", "38;5;208;1")
        + _color("IN FIVE", "38;5;33;1")
        + _color(centered_slogan[slogan_start + len(slogan):], "38;5;81")
    )
    print()


def _button_choices(choices: List[str]) -> List[questionary.Choice]:
    """Keep each selectable action in a consistent square-bracket button."""
    button_width = max((len(choice) for choice in choices), default=0)
    return [
        questionary.Choice(title=f"[ {choice:<{button_width}} ]", value=choice)
        for choice in choices
    ]


class _WizardMenuQuestion:
    """Adapt a prompt_toolkit application to the wizard's existing ask helper."""

    def __init__(self, application: Application):
        self.application = application

    def unsafe_ask(self):
        return self.application.run()


def _wizard_menu_select(
    profile_data: Optional[Dict] = None,
    *,
    input=None,
    output=None,
):
    """Build the two-column action dashboard with arrow-key tile navigation."""
    actions = _MENU_TILES
    selected = [0]
    terminal_width = shutil.get_terminal_size(fallback=(80, 24)).columns
    width = max(32, min(92, terminal_width - 2))
    card_width = (width - 9) // 2
    columns = 2
    if terminal_width < 70:
        columns = 1
        card_width = width - 6

    def render():
        fragments = []

        def line(text="", style="class:muted"):
            fragments.append((style, text + "\n"))

        line("╭" + "─" * (width - 2) + "╮", "class:frame")
        line("│  " + "SWEEPY  /  SEARCH LAUNCHPAD"[: width - 5].ljust(width - 4) + "│", "class:heading")
        line("├" + "─" * (width - 2) + "┤", "class:frame")
        for row in range(0, len(actions), columns):
            row_actions = actions[row : row + columns]
            row_indices = list(range(row, row + len(row_actions)))
            # Center a lone trailing tile so an odd tile count still looks balanced.
            lead = 0
            if len(row_actions) == 1 and columns > 1:
                lead = max(0, (width - 4 - card_width) // 2)
            rendered_cards = []
            for index, action in zip(row_indices, row_actions):
                card_fragments = []

                def card_line(text, style):
                    card_fragments.append((style, text))

                number, title, description, _ = action
                is_selected = index == selected[0]
                style = "class:tile.selected" if is_selected else "class:tile"
                inner_width = card_width - 2
                card_line("╭" + "─" * inner_width + "╮", style)
                card_line(
                    "│" + f" {number}  {title}"[: inner_width - 1].ljust(inner_width) + "│",
                    style,
                )
                card_line(
                    "│" + f" {description}"[: inner_width - 1].ljust(inner_width) + "│",
                    style,
                )
                card_line("╰" + "─" * inner_width + "╯", style)
                rendered_cards.append(card_fragments)

            for line_number in range(4):
                fragments.append(("class:frame", "│  "))
                if lead:
                    fragments.append(("class:frame", " " * lead))
                for column, card_fragments in enumerate(rendered_cards):
                    style, text = card_fragments[line_number]
                    fragments.append((style, text))
                    if column == 0 and len(rendered_cards) > 1:
                        fragments.append(("class:frame", "   "))
                padding = width - 4 - lead - (
                    card_width * len(rendered_cards)
                    + (3 if len(rendered_cards) > 1 else 0)
                )
                fragments.append(("class:frame", " " * max(0, padding) + "│\n"))

        if profile_data:
            name = profile_data.get("name") or "(unnamed)"
            titles = (profile_data.get("search") or {}).get("titles") or []
            resume_path = (profile_data.get("resume") or {}).get("path")
            status = (
                f"Current profile: {name}  /  {len(titles)} "
                f"{'title' if len(titles) == 1 else 'titles'}  /  "
                f"{'Ready' if resume_path else 'Resume missing'}"
            )
        else:
            status = "Current profile: none loaded  /  build one to start"
        line("├" + "─" * (width - 2) + "┤", "class:frame")
        line("│  " + status[: width - 5].ljust(width - 4) + "│", "class:status")
        line(
            "│  "
            + "↑ ↓ ← → navigate   Enter select   Esc exit"[: width - 5].ljust(width - 4)
            + "│",
            "class:muted",
        )
        line("╰" + "─" * (width - 2) + "╯", "class:frame")
        return fragments

    bindings = KeyBindings()

    def move_selection(event, direction):
        row, column = divmod(selected[0], columns)
        if direction == "left":
            column = max(0, column - 1)
        elif direction == "right":
            column = min(columns - 1, column + 1)
        elif direction == "up":
            row = max(0, row - 1)
        elif direction == "down":
            row = min((len(actions) - 1) // columns, row + 1)
        selected[0] = min(row * columns + column, len(actions) - 1)
        event.app.invalidate()

    for key, direction in (
        (Keys.Left, "left"),
        (Keys.Right, "right"),
        (Keys.Up, "up"),
        (Keys.Down, "down"),
    ):
        bindings.add(key)(lambda event, direction=direction: move_selection(event, direction))

    @bindings.add(Keys.Enter)
    @bindings.add(Keys.ControlM)
    def select_action(event):
        event.app.exit(result=actions[selected[0]][3])

    style = PromptStyle.from_dict(
        {}
        if os.environ.get("NO_COLOR") is not None
        else {
            "frame": "fg:#38bdf8",
            "heading": "fg:#e879f9 bold",
            "muted": "fg:#94a3b8",
            "status": "fg:#34d399 bold",
            "tile": "fg:#38bdf8",
            "tile.selected": "fg:#111827 bg:#fbbf24 bold",
        }
    )
    application = Application(
        layout=Layout(Window(FormattedTextControl(render), wrap_lines=False)),
        key_bindings=bindings,
        style=style,
        full_screen=False,
        erase_when_done=False,
        input=input,
        output=output,
    )
    return _WizardMenuQuestion(application)


def _select(message: str, choices: List[str], **kwargs):
    """Create a consistently colored, button-style selection prompt."""
    return questionary.select(
        message,
        choices=_button_choices(choices),
        style=_NO_COLOR_STYLE if os.environ.get("NO_COLOR") is not None else _MENU_STYLE,
        **kwargs,
    )


def _out(text: str) -> None:
    """Print one line, degrading to the console encoding instead of raising."""
    try:
        print(text)
    except UnicodeEncodeError:
        encoding = sys.stdout.encoding or "utf-8"
        print(text.encode(encoding, "replace").decode(encoding, "replace"))


def _print_nav_help() -> None:
    """Print the wizard controls, the command flags, and the documentation links."""
    for line in _boxed(["Sweepy help"]):
        _out(line)
    print("Controls")
    print("  Esc             Go back one level")
    print("  Ctrl+C          Quit Sweepy")
    print("  Enter or Tab    Accept the current value and advance")
    print("  Arrow keys      Move between tiles and choices")
    print("")
    print("Commands")
    for flag, description in _COMMAND_HELP:
        print(f"  {flag:<32}{description}")
    print("")
    print("Bonus tools")
    print("  Convert a document to PDF from this menu, with or without a profile.")
    print(f"  Accepts: {', '.join(SUPPORTED_SUFFIXES)}")
    print("")
    print("Documentation")
    print(f"  {_hyperlink('Sweepy documentation', DOCS_URL)}")
    print(f"  {_hyperlink('Sweepy README', README_URL)}")


_HELP_SUBMENU_CHOICES = [
    "Command flags",
    "Job engines",
    "Keyboard controls",
    "Documentation & links",
    "Bonus tools",
    "Recent logs",
]


def _print_keyboard_help() -> None:
    print("\nKeyboard controls")
    print("  Esc             Go back one level")
    print("  Ctrl+C          Quit Sweepy")
    print("  Enter or Tab    Accept the current value and advance")
    print("  Arrow keys      Move between tiles and choices")


def _show_help_menu() -> None:
    """Open a dedicated help submenu while preserving the direct help output fallback."""
    _print_nav_help()
    while True:
        action = _menu("Which help section do you want to view?", _HELP_SUBMENU_CHOICES)
        if action is None:
            return
        if action == "Command flags":
            print("\nCommand flags")
            for flag, description in _COMMAND_HELP:
                print(f"  {flag:<32}{description}")
            continue
        if action == "Keyboard controls":
            _print_keyboard_help()
            continue
        if action == "Job engines":
            print("\nJob engines")
            print(status_table())
            print("\nWhat each engine scrapes")
            print(scrapes_table())
            print("\n  Sweepy downloads an engine only after you confirm.")
            print("  Choose 'Download job engines' in Sweepy's Toolbox to install or inspect one.")
            print("  openroles needs company slugs; hirehunt has no proxies.")
            print("  A failing engine is skipped after 5 consecutive failures for 30 seconds.")
            continue
        if action == "Documentation & links":
            print("\nDocumentation")
            print(f"  {_hyperlink('Sweepy documentation', DOCS_URL)}")
            print(f"  {_hyperlink('Sweepy README', README_URL)}")
            continue
        if action == "Bonus tools":
            print("\nBonus tools")
            print("  Convert a document to PDF from this menu, with or without a profile.")
            print(f"  Accepts: {', '.join(SUPPORTED_SUFFIXES)}")
            continue
        if action == "Recent logs":
            _show_recent_logs()


def _ask(question):
    """Add consistent wizard-level navigation keys to a questionary prompt."""
    bindings = KeyBindings()

    @bindings.add(Keys.Escape)
    def go_back(event):
        event.app.exit(exception=_GoBack())

    @bindings.add(Keys.Tab, eager=True)
    def advance_field(event):
        event.app.key_processor.feed(KeyPress(Keys.ControlM))

    question.application.key_bindings = merge_key_bindings(
        [question.application.key_bindings, bindings]
    )
    return question.unsafe_ask()


def _menu(message: str, choices: List[str]) -> Optional[str]:
    """Show a submenu whose first entry goes back one level.

    Returns ``None`` when the user picks Back or presses Esc, so every caller can
    treat "go up" the same way.
    """
    try:
        choice = _ask(_select(message, [BACK_LABEL, *choices]))
    except _GoBack:
        return None
    return None if choice == BACK_LABEL else choice


def _run_action(action: Callable[[], None]) -> None:
    """Run a menu action whose internal prompts may be backed out of with Esc."""
    try:
        action()
    except _GoBack:
        return


def _edit_with_back(editor, profile_data: Dict) -> bool:
    """Run a profile editor and report whether the profile actually changed.

    Esc inside an editor returns to the menu that launched it. Values already
    accepted before the Esc still count, so the exit prompt can offer to save.
    """
    before = copy.deepcopy(profile_data)
    try:
        changed = editor(profile_data)
    except _GoBack:
        changed = False
    return bool(changed) or profile_data != before


def _show_recent_logs() -> None:
    """Print the most recent debug-log lines so users can inspect an in-progress sweep."""
    lines = recent_log_lines(None, lines=50)
    if not lines:
        log.info("No debug logs found. Run Sweepy with --debug to enable logging.")
        return
    print("".join(lines), end="")


try:
    from reportlab.lib.colors import getAllNamedColors as _named_colors

    _COLOR_NAMES = set(_named_colors())
except Exception:  # pragma: no cover - reportlab is a core dependency
    _COLOR_NAMES = {
        "black", "white", "red", "green", "blue", "navy", "gray", "grey",
        "purple", "orange", "yellow", "teal", "maroon", "olive", "silver",
        "aqua", "fuchsia", "lime", "brown", "cyan", "magenta", "gold",
    }

_HEX_COLOR_RE = re.compile(r"^#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6})$")


def _parse_salary(text: str) -> Optional[int]:
    """Parse a salary string like '65000', '65,000', '$65,000', or '65k'. Returns None on failure."""
    s = text.strip().lower().replace("$", "").replace(",", "")
    if not s:
        return 0
    multiplier = 1
    if s.endswith("k"):
        s = s[:-1].strip()
        multiplier = 1000
    try:
        value = int(float(s) * multiplier)
    except (OverflowError, ValueError):
        return None
    if value < 0:
        return None
    return value


def is_valid_color(value: str) -> bool:
    """Return True when ``value`` is a #RGB/#RRGGBB hex code or a known color name."""
    v = (value or "").strip()
    if not v:
        return False
    if _HEX_COLOR_RE.match(v):
        return True
    return v.lower() in _COLOR_NAMES


def _ask_color(track_name: str) -> str:
    while True:
        value = (
            _ask(
                questionary.text(
                    f"Track color (hex code or color name, e.g. #1D4ED8 or navy) for {track_name}:"
                )
            )
            or "#1D4ED8"
        ).strip()
        if is_valid_color(value):
            return value
        log.warning(
            "Invalid color %r. Enter a valid hex code (#RGB or #RRGGBB) or a color name.",
            value,
        )


class _Step:
    """One wizard question: a stable key, a human label, and the ask callable."""

    def __init__(self, key: str, label: str, ask: Callable, context: bool = False):
        self.key = key
        self.label = label
        self.ask = ask
        # Steps that need earlier answers, such as a portfolio per resume track.
        self.context = context


def _text_default(current: Any) -> str:
    """Seed a text prompt with the value already on the profile."""
    return "" if current is None else str(current)


def _confirm_default(current: Any) -> bool:
    """Seed a confirm prompt with the value already on the profile."""
    return bool(current) if current is not None else False


def _resume_path_hint() -> str:
    """Return an OS-specific shortcut for copying a file's full path."""
    if sys.platform.startswith("win"):
        return (
            "  Hint: In File Explorer, select the file and press Ctrl+Shift+C "
            "(Windows 11); on older Windows, Shift+right-click and pick Copy as path."
        )
    if sys.platform == "darwin":
        return (
            "  Hint: In Finder, select the file and press Option+Command+C to copy its path."
        )
    return (
        "  Hint: In your file manager, select the file and copy its path "
        "(Ctrl+Shift+C in most file managers)."
    )


def _ask_name(current=None):
    return _ask(questionary.text("What is your name?", default=_text_default(current)))


def _ask_titles(current=None):
    raw = _ask(
        questionary.text(
            "What job titles are you looking for?\n  (Separate multiple titles with a comma)",
            default=", ".join(current) if current else "",
        )
    )
    return [t.strip() for t in (raw or "").split(",") if t.strip()]


def _ask_location(current=None):
    # "City, State" told every user outside the United States to write the
    # wrong thing, and a bare city cannot be routed to a country's job site.
    return _ask(
        questionary.text(
            "Where do you want to work? (City, Country, or City, State):",
            default=_text_default(current),
        )
    )


def _ask_zip(current=None, answers=None):
    # A postal code alone filters nothing: the sweep expands the area only when
    # the profile also names a radius. The next step asks for that distance. The
    # code is optional everywhere, so a profile that names only a city still
    # sweeps that city.
    return (
        _ask(
            questionary.text(
                "ZIP or postal code for your search area? (Leave blank to skip):",
                default=_text_default(current),
            )
        )
        or ""
    ).strip().strip('"')


def _ask_radius(current=None, answers=None):
    """Ask how far around the named area to search.

    The city is the area, so this distance stays optional and widens the sweep
    to the surrounding towns. A postal code, when the user gives one, moves the
    centre to that point; blank keeps the sweep on the city alone.
    """
    answers = answers or {}
    zip_code = str(answers.get("zip") or "").strip()
    location = str(answers.get("location") or "").strip()
    if not zip_code and not location and not str(current or "").strip():
        return ""
    saved, unit = _parse_radius_answer(current)
    unit = unit or _default_radius_unit(location)
    word = "miles" if unit == "mi" else "kilometres"
    anchor = zip_code or location or "the city"
    default = f"{saved:g}" if saved else ""
    while True:
        raw = _ask(
            questionary.text(
                f"How far from {anchor} should the search reach, in {word}? "
                "(Leave blank to search the city alone):",
                default=default,
            )
        )
        text = str(raw or "").strip()
        if not text:
            return ""
        try:
            value = float(text)
        except ValueError:
            log.warning("Enter a distance in %s, such as 25.", word)
            continue
        if value <= 0:
            return ""
        return f"{value:g} {unit}"


def _ask_remote_only(current=None):
    return _ask(
        questionary.confirm(
            "Do you want to see remote-only roles?", default=_confirm_default(current)
        )
    )


def _ask_include_hybrid(current=None):
    return _ask(
        questionary.confirm(
            "Do you want to include hybrid roles?", default=_confirm_default(current)
        )
    )


def _ask_resume_path(current=None):
    path = _ask(
        questionary.text(
            f"What is the path to your resume PDF?\n{_resume_path_hint()}",
            default=_text_default(current),
        )
    )
    suffix = os.path.splitext((path or "").strip().strip('"'))[1].lower()
    if suffix in CONVERTIBLE_SUFFIXES:
        convert = _ask(questionary.confirm("Convert this file to PDF?"))
        if convert:
            out = _ask(
                questionary.text(
                    "Output PDF path (leave blank to save next to the file):"
                )
            )
            try:
                return convert_to_pdf(path, out or None)
            except (FileNotFoundError, ValueError, RuntimeError) as exc:
                log.warning("Could not convert the file: %s", exc)
    return path


def _ask_convert_document() -> None:
    """Convert any supported document to PDF, retrying until it works or the user cancels."""
    supported = ", ".join(SUPPORTED_SUFFIXES)
    while True:
        source = (
            _ask(
                questionary.text(
                    f"File to convert ({supported}; leave blank to cancel):"
                )
            )
            or ""
        ).strip().strip('"')
        if not source:
            log.warning("No file provided.")
            return
        out = (
            _ask(
                questionary.text(
                    "Output PDF path (leave blank to save next to the file):"
                )
            )
            or ""
        ).strip().strip('"') or None
        try:
            pdf = convert_to_pdf(source, out)
        except (FileNotFoundError, ValueError, RuntimeError) as exc:
            log.warning("Could not convert the file: %s", exc)
            continue
        print(f"PDF saved: {pdf}")
        return


def _ask_min_salary(current=None):
    default = str(current) if current else ""
    while True:
        raw = _ask(
            questionary.text(
                "What is your minimum target salary? (Leave blank to skip):", default=default
            )
        )
        parsed = _parse_salary(raw or "")
        if parsed is not None:
            return parsed
        log.warning("Could not parse salary %r. Enter a number like 65000, 65,000, or 65k.", raw)


def _board_choice_label(engine: str, label: str) -> str:
    status = board_summary(engine).split(" · ", 1)[0]
    return f"{label}  [{engine} · {status}]"


def _locale_board_map() -> Dict[str, str]:
    """The national boards the picker adds, keyed by the id a profile stores."""
    from engine.sources.locale_boards import LOCALE_SITES

    return {site: spec.get("label") or site for site, spec in LOCALE_SITES.items()}


def _locale_choice_label(site: str, spec: dict) -> str:
    region = "/".join(str(code) for code in spec.get("regions") or ())
    codes = "/".join(str(code) for code in spec.get("countries") or ())
    scope = f"{codes}/{region}" if region else codes
    return f"{spec.get('label') or site}  [national · {scope}]"


def _locale_board_choices(selected: set, country: str, location: str = "") -> list:
    """One row per national board that serves the profile's country.

    A state board is listed for its whole country, because the board exists and
    a user should see it. The label says when the search place sits in another
    state, so the picker does not promise a run that the region gate will skip.
    """
    from engine.sources.locale_boards import LOCALE_SITES, serves_place, sites_for

    served = sites_for(country)
    if not served:
        return []
    choices = [questionary.Separator("── locale_boards · national boards ──")]
    for site in served:
        spec = LOCALE_SITES[site]
        value = f"locale_boards:{site}"
        label = _locale_choice_label(site, spec)
        if location and not serves_place(site, country, location):
            # The region tag already sits in the label, so the note stays short:
            # the console wraps a long title mid-word.
            label += "  · skipped here"
        choices.append(questionary.Choice(label, value=value, checked=value in selected))
    return choices


def _board_choices(selected: set, country: str = "", location: str = "") -> list:
    """Group every searchable board by engine, tagging each with what it needs."""
    choices = []
    for engine, boards in BOARD_CATALOG.items():
        choices.append(
            questionary.Separator(f"── {engine} · {board_summary(engine)} ──")
        )
        for key, label in boards.items():
            value = f"{engine}:{key}"
            choices.append(
                questionary.Choice(
                    _board_choice_label(engine, label), value=value, checked=value in selected
                )
            )
    choices.extend(_locale_board_choices(selected, country, location))
    return choices


def _selected_boards(current) -> set:
    """Read the per-engine dict, an old platform list, or a new profile's defaults."""
    if isinstance(current, dict):
        selected = set()
        for engine, boards in current.items():
            if engine == "aggregators":
                for board in boards or []:
                    selected.add(f"jobspy:{board}")
                continue
            for board in boards or []:
                selected.add(f"{engine}:{board}")
        return selected
    if isinstance(current, list):
        return {f"ats:{board}" for board in current if board in BOARD_CATALOG["ats"]}
    # A new profile searches the defaults below, so the picker starts checked
    # on the boards a sweep would actually read.
    return {
        f"{engine}:{board}"
        for engine, boards in _FRESH_BOARDS.items()
        for board in boards
    }


def _group_boards(values) -> dict:
    grouped: dict = {}
    locale_boards = _locale_board_map()
    for value in values or []:
        engine, _, board = str(value).partition(":")
        if engine == "locale_boards":
            if board in locale_boards:
                grouped.setdefault(engine, []).append(board)
            continue
        if engine not in BOARD_CATALOG or board not in BOARD_CATALOG[engine]:
            continue
        grouped.setdefault(engine, []).append(board)
    return grouped


def _ask_platforms(current=None, answers=None):
    """Let the user pick any board Sweepy can search, grouped by the engine behind it."""
    answers = answers or {}
    location = str(answers.get("location") or "").strip()
    country = country_for_search(location) if location else ""
    if location and country:
        from engine.sources.locale_boards import sites_for

        served = sites_for(country)
        log.info(
            "National boards for %s: %s",
            country,
            ", ".join(served) if served else "none shipped yet",
        )
    elif location:
        log.info(
            "National boards follow the location's country; %r names none, so none are listed.",
            location,
        )
    selected = _selected_boards(current)
    if current is None and country:
        from engine.sources.locale_boards import sites_for

        selected.update(f"locale_boards:{site}" for site in sites_for(country))
    values = _ask(
        questionary.checkbox(
            "Which boards do you want to search? Employer boards, national boards, "
            "and downloaded engines are grouped.",
            choices=_board_choices(selected, country, location),
        )
    )
    grouped = _group_boards(values)
    for engine, boards in grouped.items():
        if engine in ("jobspy", "ats", "locale_boards") or engine_status(engine)["installed"]:
            continue
        log.info(
            "%s boards need the %s engine. Install it with: %s",
            len(boards),
            engine,
            install_command([engine]),
        )
    return grouped


def _ask_custom_platforms(current=None):
    existing = list(current or [])
    if existing:
        keep = _ask(
            questionary.confirm(
                f"Keep your {len(existing)} custom platform(s)?", default=True
            )
        )
        if keep:
            return existing
    add_custom = _ask(
        questionary.confirm(
            "Do you want to add custom platforms or ATS domains?",
            default=_confirm_default(current),
        )
    )
    custom_platforms = []
    if add_custom:
        custom_input = _ask(
            questionary.text(
                "Enter custom platform names and domains (format: Name:domain.com, comma-separated):\n  e.g. SmartRecruiters:smartrecruiters.com, Breezy HR:breezy.hr"
            )
        )
        if custom_input:
            for item in custom_input.split(","):
                item = item.strip()
                if ":" in item:
                    c_name, c_domain = item.split(":", 1)
                    custom_platforms.append({
                        "name": c_name.strip(),
                        "domain": c_domain.strip().lower(),
                        "enabled": True,
                    })
    return custom_platforms


def _ask_skills(current=None):
    raw = _ask(
        questionary.text(
            "Enter must-have skills or keywords to prioritize (comma-separated, leave blank to extract from resume):",
            default=", ".join(current) if current else "",
        )
    )
    return [s.strip() for s in (raw or "").split(",") if s.strip()]


def _ask_formats(current=None):
    selected = set(current) if current is not None else {"pdf", "csv"}
    while True:
        formats = _ask(
            questionary.checkbox(
                "What export formats do you want?",
                choices=[
                    questionary.Choice("PDF Report", value="pdf", checked="pdf" in selected),
                    questionary.Choice("CSV Spreadsheet", value="csv", checked="csv" in selected),
                    questionary.Choice("JSON Data", value="json", checked="json" in selected),
                ],
            )
        )
        if formats:
            return formats
        log.warning("Select at least one export format.")


def _ask_job_tracking(current=None):
    default = True if current is None else bool(current)
    return _ask(
        questionary.confirm(
            "Add job-tracking columns to the CSV? (date applied, status, interview stage, "
            "offer, follow-up date, contact, notes)",
            default=default,
        )
    )


_TIMEZONE_CHOICES = [
    ("System local time", "local"),
    ("UTC", "UTC"),
    ("US Eastern (America/New_York)", "America/New_York"),
    ("US Central (America/Chicago)", "America/Chicago"),
    ("US Mountain (America/Denver)", "America/Denver"),
    ("US Pacific (America/Los_Angeles)", "America/Los_Angeles"),
    ("Another zone (IANA name or ±HH:MM offset)", "__custom__"),
]


def _ask_timezone(current=None):
    """Choose the clock behind report filenames, with a free-form fallback."""
    stored = str(current or DEFAULT_FILENAME_TIMEZONE)
    options = dict(_TIMEZONE_CHOICES)
    picked = _ask(_select("Which clock should name your report files?", list(options)))
    if picked is None:
        return stored
    value = options.get(picked, "__custom__")
    if value != "__custom__":
        return value
    while True:
        raw = _ask(
            questionary.text(
                "Timezone for report filenames (IANA name or ±HH:MM offset):",
                default="" if stored in options.values() else stored,
            )
        )
        if raw is None:
            return stored
        candidate = raw.strip() or DEFAULT_FILENAME_TIMEZONE
        try:
            resolve_timezone(candidate)
        except ValueError as exc:
            log.warning("%s", exc)
            continue
        return candidate


def _ask_tracks(current=None):
    existing = list(current or [])
    if existing:
        keep = _ask(
            questionary.confirm(f"Keep your {len(existing)} resume track(s)?", default=True)
        )
        if keep:
            return existing
    tracks = []
    add_tracks = _ask(
        questionary.confirm(
            "Do you want to configure multiple resume tracks (e.g. Tech Writer vs UX Writer)?",
            default=_confirm_default(current),
        )
    )
    if add_tracks:
        while True:
            track_name = _ask(questionary.text("Track name (leave blank to finish):"))
            if not track_name or not track_name.strip():
                break
            track_color = _ask_color(track_name.strip())
            resume_path = _ask(
                questionary.text(
                    "Resume PDF path for this track (leave blank to use the main resume):\n"
                    f"{_resume_path_hint()}"
                )
            )
            keywords_str = _ask(
                questionary.text(
                    f"Routing keywords for {track_name.strip()} (comma-separated):"
                )
            )
            tracks.append({
                "name": track_name.strip(),
                "color": track_color,
                "path": (resume_path or "").strip(),
                "route_keywords": [k.strip() for k in (keywords_str or "").split(",") if k.strip()],
            })
    return tracks


def _pieces_setting(block: dict) -> int:
    value = (block or {}).get("pieces_per_card")
    if type(value) is int and 1 <= value <= MAX_PIECES_PER_CARD:
        return value
    return DEFAULT_PIECES_PER_CARD


def _ask_portfolio_entry(value: str) -> Optional[dict]:
    """Turn one wizard answer into a portfolio entry, or warn and return None."""
    cleaned = (value or "").strip().strip('"')
    if not cleaned:
        return None
    if looks_like_url(cleaned):
        return {"url": cleaned}
    candidate = os.path.abspath(os.path.expanduser(cleaned))
    if not os.path.exists(candidate):
        log.warning("No file at %s. Enter a full path or an http(s) URL.", cleaned)
        return None
    if os.path.splitext(candidate)[1].lower() not in PORTFOLIO_SUFFIXES:
        log.warning("Portfolio files must be one of: %s", PORTFOLIO_LABEL)
        return None
    return {"path": candidate}


def _ask_pieces_per_card(current: dict) -> int:
    default = current.get("pieces_per_card") or DEFAULT_PIECES_PER_CARD
    while True:
        raw = _ask(
            questionary.text(
                "How many portfolio pieces should each card list?",
                default=str(default),
            )
        )
        text = (raw or "").strip()
        if not text:
            return DEFAULT_PIECES_PER_CARD
        try:
            value = int(text)
        except ValueError:
            log.warning("Enter a whole number from 1 to %d.", MAX_PIECES_PER_CARD)
            continue
        if 1 <= value <= MAX_PIECES_PER_CARD:
            return value
        log.warning("Enter a number from 1 to %d.", MAX_PIECES_PER_CARD)


def _ask_portfolio(current=None, answers=None):
    """Collect one portfolio per resume track: an online URL or a local file."""
    existing = current if isinstance(current, dict) else {}
    sources = [dict(source) for source in (existing.get("sources") or [])]
    if sources:
        keep = _ask(
            questionary.confirm(
                f"Keep your {len(sources)} portfolio source(s)?", default=True
            )
        )
        if keep:
            return {"sources": sources, "pieces_per_card": _pieces_setting(existing)}

    wants_portfolio = _ask(
        questionary.confirm(
            "Do you have a portfolio, writing samples, or case studies to submit with "
            "applications?",
            default=bool(sources),
        )
    )
    if not wants_portfolio:
        return {}

    track_names = [
        str(track.get("name") or "").strip()
        for track in (answers or {}).get("tracks") or []
        if str(track.get("name") or "").strip()
    ]
    collected: List[dict] = []
    while True:
        raw = _ask(
            questionary.text(
                "Portfolio URL or local file path (leave blank to finish):"
            )
        )
        if not (raw or "").strip():
            break
        entry = _ask_portfolio_entry(raw)
        if entry is None:
            continue
        if track_names:
            options = ["All tracks (default)", *track_names]
            choice = _ask(_select("Which resume track does this portfolio serve?", options))
            if choice and choice != options[0]:
                entry["track"] = choice
        collected.append(entry)
    if not collected:
        return {}
    return {"sources": collected, "pieces_per_card": _ask_pieces_per_card(existing)}


def _ask_debug(current=None):
    return _ask(
        questionary.confirm(
            "Enable debug logging? (Logs are saved under logs/ in the application directory):",
            default=_confirm_default(current),
        )
    )


_JOBDROP_BOARDS = [
    "linkedin",
    "indeed",
    "glassdoor",
    "google",
    "zip_recruiter",
    "wellfound",
    "hiring_cafe",
    "trueup",
    "remoteok",
    "weworkremotely",
    "builtin",
    "dice",
]


def _engine_status_label(name: str) -> str:
    status = engine_status(name)
    if status["core"]:
        return "built in"
    return "installed" if status["installed"] else "download"


def _engine_choice_label(name: str) -> str:
    info = ENGINE_CATALOG[name]
    adapter = ADAPTERS[name]
    caps = [
        label
        for flag, label in (
            ("supports_proxies", "proxies"),
            ("supports_user_agent", "User-Agent"),
            ("supports_description_toggle", "descriptions"),
        )
        if getattr(adapter, flag)
    ]
    capability_text = ", ".join(caps) or "basic"
    return f"{name:<9} [{_engine_status_label(name):<9}] {info.blurb} ({capability_text})"


def _engine_details(name: str) -> str:
    info = ENGINE_CATALOG[name]
    status = engine_status(name)
    lines = [
        f"{name} - {info.blurb}",
        f"  Status:     {'installed' if status['installed'] else 'not installed'}",
        f"  Package:    {info.package or 'built in'}",
        f"  Region:     {info.regions or 'global'}",
        f"  Scrapes:    {', '.join(info.scrapes)}",
    ]
    if info.needs:
        lines.append(f"  Requires:   {', '.join(info.needs)}")
    if info.notes:
        lines.append(f"  Note:       {info.notes}")
    return "\n".join(lines)


def _ensure_engine_available(name: str) -> bool:
    """Offer to install a missing engine before its prompts run."""
    if engine_status(name)["installed"]:
        for warning in conflict_warnings([name]):
            log.warning(warning)
        return True

    warnings = conflict_warnings([name])
    for warning in warnings:
        log.warning(warning)
    if warnings and not _ask(
        questionary.confirm(
            f"Install {name} without its stale pin, keeping JobSpy's curl_cffi?", default=True
        )
    ):
        log.info("Skipped %s. Its library stays out of this environment.", name)
        return False

    download = _ask(
        questionary.confirm(
            f"{name} is not installed. Download it now with pip?", default=True
        )
    )
    if not download:
        log.info("Skipped %s. Install it later with: %s", name, install_command([name]))
        return False

    result = install_engines([name], echo=print, allow_conflicts=bool(warnings)).get(name, {})
    if not result.get("installed"):
        log.info(
            "Optional engine %s was not installed: %s. Sweepy continues without it.",
            name,
            result.get("detail") or "unknown error",
        )
        log.info("Retry with: %s", result.get("command") or install_command([name]))
        return False
    log.info("%s installed.", name)
    return True


def _ask_proxies(current=None) -> List[str]:
    """Collect proxies from a file or an inline entry without echoing credentials."""
    existing = list(current or [])
    if existing and _ask(
        questionary.confirm(f"Keep your {len(existing)} configured proxy target(s)?", default=True)
    ):
        return existing
    if not _ask(questionary.confirm("Route requests through proxies?", default=False)):
        return []

    if _ask(questionary.confirm("Load proxies from a file?", default=True)):
        path = (_ask(questionary.text("Proxy file path:", default="./proxies.txt")) or "").strip()
        if not path:
            return []
        try:
            with open(os.path.expanduser(path), encoding="utf-8") as handle:
                proxies = [line.strip() for line in handle if line.strip()]
        except OSError as exc:
            log.warning("Could not read the proxy file: %s", exc)
            return []
        log.info("Loaded %d proxy target(s). Contents stay hidden.", len(proxies))
        return proxies

    host = (_ask(questionary.text("Proxy host:port:")) or "").strip()
    if not host:
        return []
    if "@" not in host:
        user = (_ask(questionary.text("Proxy username (leave blank if none):")) or "").strip()
        if user:
            password = _ask(questionary.password("Proxy password:")) or ""
            host = f"{user}:{password}@{host}"
    return [host]


def _ask_board_set(engine: str, prompt: str, current, defaults) -> List[str]:
    """Checkbox over one engine's boards, labeled with what the engine needs."""
    boards = BOARD_CATALOG[engine]
    selected = set(current or defaults)
    chosen = _ask(
        questionary.checkbox(
            prompt,
            choices=[
                questionary.Choice(
                    _board_choice_label(engine, label), value=key, checked=key in selected
                )
                for key, label in boards.items()
            ],
        )
    )
    return list(chosen) if chosen else list(defaults)


def _ask_jobspy(current=None) -> dict:
    current = current or {}
    sites = _ask_board_set(
        "jobspy", "JobSpy boards:", current.get("sites"), DEFAULT_JOBSPY_SITES
    )
    descriptions = _ask(
        questionary.confirm(
            "Fetch full descriptions? (Slower, but scores need the posting text)",
            default=bool(current.get("fetch_descriptions", True)),
        )
    )
    user_agent = (
        _ask(
            questionary.text(
                "User-Agent override (leave blank for the built-in Chrome string):",
                default=str(current.get("user_agent") or ""),
            )
        )
        or ""
    ).strip()
    return {
        "sites": sites,
        "fetch_descriptions": bool(descriptions),
        "proxies": _ask_proxies(current.get("proxies")),
        "user_agent": user_agent or None,
        "results_per_title": current.get("results_per_title", 25),
    }


def _ask_hirehunt(current=None) -> dict:
    current = current or {}
    sources = _ask_board_set(
        "hirehunt", "HireHunt sources:", current.get("sources"), DEFAULT_HIREHUNT_SOURCES
    )
    log.info("HireHunt has no proxy hook, so proxy settings stay disabled.")
    return {"sources": sources}


def _ask_jobdrop(current=None) -> dict:
    current = current or {}
    sites = _ask_board_set(
        "jobdrop", "jobdrop boards:", current.get("sites"), DEFAULT_JOBDROP_SITES
    )
    headless = _ask(
        questionary.confirm("Run browser-backed boards headless?", default=bool(current.get("headless", True)))
    )
    descriptions = _ask(
        questionary.confirm(
            "Fetch full descriptions?",
            default=bool(current.get("fetch_descriptions", True)),
        )
    )
    return {
        "sites": sites,
        "headless": bool(headless),
        "fetch_descriptions": bool(descriptions),
        "proxies": _ask_proxies(current.get("proxies")),
    }


def _ask_openroles(current=None) -> Optional[dict]:
    from engine.sources import load_openroles_companies

    current = current or {}
    use_seed_lists = bool(current.get("seed_lists", {}).get("enabled", False))
    use_seed_lists = bool(
        _ask(
            questionary.confirm(
                "Use curated employer lists when you do not name companies?",
                default=use_seed_lists,
            )
        )
    )
    seeded = load_openroles_companies() if use_seed_lists else []
    hint = f"leave blank to use {len(seeded)} curated boards" if seeded else "enter companies to continue"
    raw = _ask(
        questionary.text(
            "Company slugs, comma-separated (example: figma, stripe, notion; "
            f"{hint}; type none to skip):",
            default=", ".join(current.get("companies") or []),
        )
    ) or ""
    if raw.strip().lower() == "none" or (not raw.strip() and not (seeded and use_seed_lists)):
        log.info("OpenRoles skipped.")
        return None
    companies = [company.strip() for company in raw.split(",") if company.strip()]

    ats = _ask_board_set(
        "openroles", "ATS platforms:", current.get("ats"), DEFAULT_OPENROLES_ATS
    )
    if not companies:
        return {"ats": ats, "seed_lists": {"enabled": True}}
    return {"ats": ats, "companies": companies}


def _ask_keyed_api(current=None) -> Optional[dict]:
    """Pick the aggregators to read, showing which ones already have a key."""
    from engine.adapters.keyed_api_adapter import PROVIDERS, available_providers

    current = current or {}
    ready = set(available_providers())
    lines = []
    for name, spec in PROVIDERS.items():
        state = "ready" if name in ready else "needs " + ", ".join(spec["keys"])
        lines.append(f"{name} ({spec['label']}: {state})")
    raw = _ask(
        questionary.text(
            "Keyed services, comma-separated ("
            + "; ".join(lines)
            + "; leave blank to skip):",
            default=", ".join(current.get("providers") or []),
        )
    ) or ""
    providers = [part.strip().lower() for part in raw.split(",") if part.strip()]
    unknown = [name for name in providers if name not in PROVIDERS]
    if unknown:
        log.warning("Ignoring unknown keyed service(s): %s", ", ".join(unknown))
    providers = [name for name in providers if name in PROVIDERS]
    if not providers:
        log.info("No keyed service named; the engine stays disabled.")
        return None
    missing = [name for name in providers if name not in ready]
    if missing:
        log.warning(
            "These services have no key in the environment yet, so the sweep will stop "
            "and name the variable: %s. Set it, or run `sweepy --check-keys`.",
            ", ".join(missing),
        )
    return {"providers": providers}


def _ask_ats(current=None) -> dict:
    """Pick direct employer boards and optional national boards inside ``ats``."""
    from engine.sources.locale_boards import LOCALE_SITES

    current = current or {}
    sources = copy.deepcopy(current.get("sources") or {})
    platforms = dict(current.get("platforms") or {})

    seed_lists = dict(sources.get("seed_lists") or {})
    seed_lists_enabled = bool(seed_lists.get("enabled", False))
    current_ats = []
    for key in _ATS_PLATFORM_KEYS:
        source = sources.get(key) or {}
        selected = source.get("enabled") is True or platforms.get(key) is True
        if seed_lists_enabled and source.get("enabled", True) and platforms.get(key, True):
            selected = True
        if selected:
            current_ats.append(key)
    for key in ("builtinnyc", "computrabajo"):
        if (sources.get(key) or {}).get("enabled") is True:
            current_ats.append(key)

    direct = [key for key in BOARD_CATALOG["ats"] if key != "locale_boards"]
    selected = _ask(
        questionary.checkbox(
            "ATS readers (employer boards need named companies or the optional curated lists):",
            choices=[
                questionary.Choice(
                    _board_choice_label("ats", BOARD_CATALOG["ats"][key]),
                    value=key,
                    checked=key in current_ats,
                )
                for key in direct
            ],
        )
    )
    chosen = set(selected or [])
    for key in direct:
        block = dict(sources.get(key) or {})
        block["enabled"] = key in chosen
        sources[key] = block
        if key in ("greenhouse", "ashby", "lever", "workable"):
            platforms[key] = key in chosen

    local = dict(sources.get("locale_boards") or {})
    turn_on = _ask(
        questionary.confirm(
            "Enable national boards (locale_boards) for markets outside the US?",
            default=bool(local.get("enabled", False)),
        )
    )
    if turn_on:
        picked = _ask(
            questionary.checkbox(
                "National boards to allow (each still runs only in its own country):",
                choices=[
                    questionary.Choice(
                        _locale_choice_label(site, spec),
                        value=site,
                        checked=site in (local.get("sites") or []),
                    )
                    for site, spec in LOCALE_SITES.items()
                ],
            )
        )
        local["enabled"] = True
        if picked:
            local["sites"] = list(picked)
        else:
            local.pop("sites", None)
    else:
        local["enabled"] = False
    sources["locale_boards"] = local
    seed_lists["enabled"] = bool(
        _ask(
            questionary.confirm(
                "Use curated employer lists as a supplement to named boards?",
                default=seed_lists_enabled,
            )
        )
    )
    sources["seed_lists"] = seed_lists
    return {"sources": sources, "platforms": platforms}


def _ask_free_api(current=None) -> Optional[dict]:
    """Pick the public job feeds that run with no key."""
    current = current or {}
    defaults = list(current.get("providers") or [])
    chosen = _ask(
        questionary.checkbox(
            "Free public feeds (no key needed; leave all unchecked to keep off):",
            choices=[
                questionary.Choice(
                    _board_choice_label("free_api", label),
                    value=key,
                    checked=key in defaults,
                )
                for key, label in BOARD_CATALOG["free_api"].items()
            ],
        )
    )
    if not chosen:
        log.info("No free feed picked; free_api stays disabled.")
        return None
    return {"providers": list(chosen)}


_ENGINE_PROMPTS = {
    "jobspy": _ask_jobspy,
    "ats": _ask_ats,
    "free_api": _ask_free_api,
    "keyed_api": _ask_keyed_api,
    "hirehunt": _ask_hirehunt,
    "jobdrop": _ask_jobdrop,
    "openroles": _ask_openroles,
}


def _ask_engines(current: Optional[dict] = None) -> Optional[dict]:
    """Pick engines, download any that are missing, then collect their settings.

    Returns ``None`` when the user backs out, so the caller keeps the previous config.
    """
    current = current or {}
    try:
        enabled = list(current.get("enabled") or ["jobspy", "ats"])
        selected = _ask(
            questionary.checkbox(
                "Which job engines should Sweepy use? Missing engines download on selection.",
                choices=[
                    questionary.Choice(
                        _engine_choice_label(name), value=name, checked=name in enabled
                    )
                    for name in ENGINE_CATALOG
                ],
            )
        )
        if not selected:
            log.warning("Keep at least one engine, otherwise a sweep finds nothing.")

        keep: List[str] = []
        prior_seed_lists = (
            (current.get("ats") or {}).get("sources", {}).get("seed_lists") or {}
        )
        config: dict = {
            "enabled": keep,
            "seed_lists": {
                "enabled": bool(prior_seed_lists.get("enabled", False)),
            },
        }
        for name in selected or []:
            if not _ensure_engine_available(name):
                continue
            prompt = _ENGINE_PROMPTS.get(name)
            if prompt is None:
                keep.append(name)
                continue
            try:
                engine_current = dict(current.get(name) or {})
                if name == "openroles":
                    engine_current["seed_lists"] = dict(
                        (current.get("ats") or {}).get("sources", {}).get("seed_lists") or {}
                    )
                engine_config = prompt(engine_current)
            except ValueError as exc:
                log.info("%s settings rejected: %s", name, exc)
                continue
            if engine_config is None:
                log.info("%s is off.", name)
                continue
            if name == "openroles":
                seed_lists = engine_config.pop("seed_lists", None)
                if seed_lists:
                    config["seed_lists"] = seed_lists
            keep.append(name)
            config[name] = engine_config
    except _GoBack:
        return None

    # Validate the config a sweep would actually run, so a seeded engine such as
    # OpenRoles passes with the boards the seed file supplies.
    preview = normalize_sources({"sources": config}).get("engines") or {}
    errors = validate_sources({name: preview.get(name, {}) for name in keep})
    for error in errors:
        log.warning("Configuration needs attention: %s", error)
    return config


def _ask_orchestrator(current=None) -> Optional[dict]:
    """Collect timeout, cache, and circuit-breaker settings. Returns None on Back."""
    current = current or {}
    cache = dict(current.get("cache") or {})
    breaker = dict(current.get("circuit_breaker") or {})

    def _ask_int(prompt: str, default: int) -> int:
        raw = _ask(questionary.text(prompt, default=str(default)))
        return _parse_int(raw or "") or default

    try:
        timeout = _ask_int(
            "Per-source timeout in seconds:", int(current.get("timeout_per_source_seconds", 180))
        )
        cache_enabled = _ask(
            questionary.confirm(
                "Cache discovery results between runs?", default=bool(cache.get("enabled", True))
            )
        )
        ttl = _ask_int("Cache lifetime in seconds:", int(cache.get("ttl_seconds", 3600)))
        threshold = _ask_int(
            "Skip an engine after this many consecutive failures:",
            int(breaker.get("failure_threshold", 5)),
        )
        cooldown = _ask_int(
            "Cooldown before retrying a skipped engine (seconds):",
            int(breaker.get("cooldown_seconds", 30)),
        )
    except _GoBack:
        return None
    return {
        "timeout_per_source_seconds": max(1, timeout),
        "cache": {"enabled": bool(cache_enabled), "ttl_seconds": max(0, ttl)},
        "circuit_breaker": {
            "failure_threshold": max(1, threshold),
            "cooldown_seconds": max(1, cooldown),
        },
    }


def _manage_engines() -> None:
    """Show what each engine scrapes and install missing libraries on request."""

    def _report(results: dict) -> None:
        installed = []
        for name, result in results.items():
            if result.get("installed"):
                installed.append(name)
                log.info("%s installed.", name)
            else:
                log.info(
                    "Optional engine %s was not installed: %s. Sweepy continues without it.",
                    name,
                    result.get("detail") or "unknown error",
                )
                log.info("Retry with: %s", result.get("command") or install_command([name]))
        if installed:
            log.info(
                "Add %s to a profile from Sweepy's Toolbox > Manage job engines > "
                "Choose engines and settings.",
                ", ".join(installed),
            )

    def apply_choice(action: str) -> None:
        if action == "Install all missing engines":
            targets = missing_engines()
            skipped = [
                name
                for name in missing_engines(include_conflicting=True)
                if name not in targets
            ]
            if not targets:
                log.info("Every remaining engine is already installed.")
                for name in skipped:
                    for warning in conflict_warnings([name]):
                        log.warning(warning)
                return
            if not _ask(
                questionary.confirm(
                    f"Download {len(targets)} engine(s): {', '.join(targets)}?", default=True
                )
            ):
                return
            _report(install_engines(targets, echo=print))
            for name in skipped:
                for warning in conflict_warnings([name]):
                    log.warning(warning)
            return

        if action == "Install one engine":
            targets = missing_engines(include_conflicting=True)
            if not targets:
                log.info("Every engine is already installed.")
                return
            name = _menu("Which engine do you want to download?", targets)
            if name is None:
                return
            warnings = conflict_warnings([name])
            for warning in warnings:
                log.warning(warning)
            if warnings and not _ask(
                questionary.confirm(
                    f"Install {name} without its stale pin, keeping JobSpy's curl_cffi?",
                    default=True,
                )
            ):
                log.info("Skipped %s.", name)
                return
            if not _ask(questionary.confirm(f"Download {name} with pip now?", default=True)):
                log.info("Run this later: %s", install_command([name]))
                return
            _report(install_engines([name], echo=print, allow_conflicts=bool(warnings)))
            return

        if action == "Show engine details":
            name = _menu("Which engine?", list(ENGINE_CATALOG))
            if name is None:
                return
            print("")
            print(_engine_details(name))

    while True:
        print("\nJob engines")
        print(status_table())
        print("\nWhat each engine scrapes")
        print(scrapes_table())
        print("")
        action = _menu(
            "Engine downloads:",
            [
                "Install all missing engines",
                "Install one engine",
                "Show engine details",
            ],
        )
        if action is None:
            return
        try:
            apply_choice(action)
        except _GoBack:
            continue


def _edit_sources(profile_data: Dict) -> bool:
    """Edit engines, settings, and downloads without running the whole questionnaire."""
    changed = False
    while True:
        runtime = normalize_sources(profile_data)
        log.info("  Engines: %s", ", ".join(runtime["enabled"]) or "(none)")
        action = _menu(
            "Job engines",
            [
                "Choose engines and settings",
                "Download a job engine",
                "Show what each engine scrapes",
            ],
        )
        if action is None:
            return changed
        if action == "Download a job engine":
            _manage_engines()
            continue
        if action == "Show what each engine scrapes":
            for name in ENGINE_CATALOG:
                print(_engine_details(name))
                print("")
            continue

        current = _answers_from_profile(profile_data).get("sources") or {}
        answers = _ask_engines(current)
        if answers is None:
            continue
        _apply_sources(profile_data, answers)
        changed = True
        log.info("Engines updated: %s", ", ".join(answers.get("enabled") or []) or "(none)")


def _apply_sources(profile_data: Dict, answers: Optional[dict]) -> None:
    if not answers:
        return
    sources = dict(profile_data.get("sources") or {})
    sources["enabled"] = list(answers.get("enabled") or [])
    for name, config in answers.items():
        if name == "enabled":
            continue
        if name == "seed_lists":
            sources[name] = dict(config)
            continue
        if name == "ats" and isinstance(config, dict):
            # `_ask_ats` returns `{sources, platforms}` matching normalize_sources,
            # so unwrap each native reader into `profile["sources"]` and sync flags.
            for reader, block in (config.get("sources") or {}).items():
                sources[reader] = dict(block)
            if config.get("platforms"):
                platforms = dict(profile_data.get("platforms") or {})
                platforms.update(config["platforms"])
                profile_data["platforms"] = platforms
            continue
        sources[name] = config
    profile_data["sources"] = sources


def _apply_orchestrator(profile_data: Dict, answers: Optional[dict]) -> None:
    if not answers:
        return
    profile_data["cache"] = dict(answers.get("cache") or {})
    # A profile can carry settings the wizard never asks about. Overwriting the
    # whole block dropped them, so `parallel_engines: false` survived until the
    # next wizard run and then quietly came back on.
    existing = dict(profile_data.get("orchestrator") or {})
    existing["timeout_per_source_seconds"] = answers.get("timeout_per_source_seconds", 180)
    existing["circuit_breaker"] = dict(answers.get("circuit_breaker") or {})
    profile_data["orchestrator"] = existing


def _build_steps():
    return [
        _Step("name", "Your name", _ask_name),
        _Step("titles", "Job titles", _ask_titles),
        _Step("location", "Location", _ask_location),
        _Step("zip", "ZIP or postal code", _ask_zip, context=True),
        _Step("radius", "Search radius", _ask_radius, context=True),
        _Step("remote_only", "Remote-only roles", _ask_remote_only),
        _Step("include_hybrid", "Hybrid roles", _ask_include_hybrid),
        _Step("resume_path", "Resume path", _ask_resume_path),
        _Step("min_salary", "Minimum salary", _ask_min_salary),
        _Step("platforms", "Platforms", _ask_platforms, context=True),
        _Step("custom_platforms", "Custom platforms", _ask_custom_platforms),
        _Step("must_have_skills", "Must-have skills", _ask_skills),
        _Step("formats", "Export formats", _ask_formats),
        _Step("job_tracking", "Job tracking columns", _ask_job_tracking),
        _Step("tracks", "Resume tracks", _ask_tracks),
        _Step("portfolio", "Portfolio sources", _ask_portfolio, context=True),
        _Step("debug", "Debug logging", _ask_debug),
    ]


def _collect(steps, seed=None):
    """Ask every step in order; Esc walks back one question, then out of the flow."""
    answers = {}
    index = 0
    while index < len(steps):
        step = steps[index]
        current = (seed or {}).get(step.key)
        if current is None:
            current = answers.get(step.key)
        try:
            answers[step.key] = (
                step.ask(current, answers) if step.context else step.ask(current)
            )
        except _GoBack:
            if index == 0:
                raise
            index -= 1
            continue
        index += 1
    return answers


def _format_answer(step, value):
    if step.key == "platforms":
        if isinstance(value, dict):
            return _format_boards(value)
        return ", ".join(value) if value else "(none)"
    if step.key == "custom_platforms":
        return ", ".join(c["name"] for c in value) if value else "(none)"
    if step.key == "tracks":
        return ", ".join(t["name"] for t in value) if value else "(none)"
    if step.key == "portfolio":
        return _format_portfolio(value)
    if isinstance(value, list):
        return ", ".join(str(v) for v in value)
    if isinstance(value, bool):
        return "Yes" if value else "No"
    if value in (None, ""):
        return "(blank)"
    return str(value)


def _format_portfolio(value) -> str:
    """Summarize the portfolio answer for the review screen."""
    sources = (value or {}).get("sources") if isinstance(value, dict) else value
    if not sources:
        return "(none)"
    parts = []
    for source in sources:
        target = source.get("url") or os.path.basename(source.get("path") or "")
        parts.append(f"{source.get('track') or 'all tracks'}: {target}")
    return ", ".join(parts)


def _format_boards(boards: dict) -> str:
    parts = []
    for engine, selected in boards.items():
        if not selected:
            continue
        info = ENGINE_CATALOG.get(engine)
        note = ""
        if info is not None and not info.core:
            note = "" if engine_status(engine)["installed"] else " (needs download)"
        parts.append(f"{engine}{note}: {len(selected)}")
    return ", ".join(parts) if parts else "(none)"


def _print_summary(answers, steps):
    log.info("──────────────────────────────────────────────────")
    log.info("Review your answers before submitting:")
    for step in steps:
        log.info("  %s: %s", step.label, _format_answer(step, answers.get(step.key)))
    log.info("  Job engines: %s", _format_engines(answers.get("sources")))
    log.info("  Engine performance: %s", _format_orchestrator(answers.get("orchestrator")))
    log.info("──────────────────────────────────────────────────")


def _format_engines(value) -> str:
    enabled = (value or {}).get("enabled") or []
    return ", ".join(enabled) if enabled else "(defaults: jobspy, ats)"


def _format_orchestrator(value) -> str:
    if not value:
        return "(defaults: 180s timeout, cache on)"
    cache = value.get("cache") or {}
    state = "on" if cache.get("enabled", True) else "off"
    return (
        f"timeout {value.get('timeout_per_source_seconds', 180)}s, "
        f"cache {state} ({cache.get('ttl_seconds', 3600)}s)"
    )


_PLATFORM_KEYS = ("greenhouse", "ashby", "lever", "workable", "aggregators")

_ATS_PLATFORM_KEYS = (
    "greenhouse",
    "ashby",
    "lever",
    "workable",
    "workday",
    "smartrecruiters",
    "personio",
    "recruitee",
    "rippling",
)

_ENGINE_BOARD_FIELD = {
    "jobspy": "sites",
    "hirehunt": "sources",
    "openroles": "ats",
    "jobdrop": "sites",
}


def _boards_to_sources(boards: Optional[dict], base_sources: Optional[dict]) -> dict:
    """Turn per-engine board selections into a ``sources`` block, keeping other keys.

    ``boards`` maps an engine name to the board keys the user ticked. Anything the
    picker does not cover, such as proxies or openroles companies, survives.
    """
    sources = copy.deepcopy(base_sources or {})
    if not isinstance(boards, dict):
        return sources

    ats_boards = list(boards.get("ats") or [])

    jobspy_boards = list(boards.get("jobspy") or [])
    if jobspy_boards:
        sources["jobspy"] = {**(sources.get("jobspy") or {}), "sites": jobspy_boards}

    for key in _ATS_PLATFORM_KEYS:
        block = dict(sources.get(key) or {})
        block["enabled"] = key in ats_boards
        sources[key] = block
    builtin = dict(sources.get("builtinnyc") or {})
    builtin["enabled"] = "builtinnyc" in ats_boards
    sources["builtinnyc"] = builtin
    # Computrabajo serves Latin America only, so the picker's list decides
    # whether it runs at all; its own country gate decides where.
    regional = dict(sources.get("computrabajo") or {})
    regional["enabled"] = "computrabajo" in ats_boards
    sources["computrabajo"] = regional
    # Locale boards are off by default, so the picker is the only place a new
    # profile turns one on. Naming a national board turns the engine on too,
    # so a profile can pick `reed` without also ticking the group.
    local = dict(sources.get("locale_boards") or {})
    local["enabled"] = "locale_boards" in ats_boards
    site_boards = [
        str(site).strip().lower()
        for site in boards.get("locale_boards") or []
        if str(site).strip().lower() in _locale_board_map()
    ]
    if site_boards:
        local["enabled"] = True
        local["sites"] = site_boards
        if "locale_boards" not in ats_boards:
            ats_boards.append("locale_boards")
    sources["locale_boards"] = local

    enabled: List[str] = []
    if jobspy_boards:
        enabled.append("jobspy")
    if ats_boards:
        enabled.append("ats")

    for engine, field in _ENGINE_BOARD_FIELD.items():
        if engine in ("jobspy",):
            continue
        selected = list(boards.get(engine) or [])
        if not selected:
            continue
        sources[engine] = {**(sources.get(engine) or {}), field: selected}
        enabled.append(engine)

    # The picker lists free and keyed feeds too, and a tick there names a
    # provider rather than a board. Without this the selection saved nothing.
    for engine in ("free_api", "keyed_api"):
        selected = list(boards.get(engine) or [])
        if not selected:
            continue
        sources[engine] = {**(sources.get(engine) or {}), "providers": selected}
        enabled.append(engine)

    invalid = validate_sources(
        {engine: sources.get(engine, {}) for engine in enabled if engine not in ("jobspy", "ats")}
    )
    for error in invalid:
        log.warning("Board selection needs attention: %s", error)
    blocked = {
        error.split(":", 1)[0].strip()
        for error in invalid
        if ":" in error
    }
    enabled = [engine for engine in enabled if engine not in blocked]

    if enabled:
        sources["enabled"] = enabled
    return sources


def _implied_boards(profile_data: Dict) -> dict:
    """Board selections a profile already expresses, used to skip needless rewrites."""
    runtime = normalize_sources(profile_data)
    return _platform_answers(runtime, profile_data.get("platforms") or {})


def _normalized_boards(boards) -> dict:
    if not isinstance(boards, dict):
        return {}
    return {engine: sorted(selected or []) for engine, selected in boards.items()}


def _parse_int(text: str) -> Optional[int]:
    """Parse a whole number such as '24' or '1,024'. Returns None on failure."""
    s = (text or "").strip().replace(",", "")
    if not s:
        return None
    try:
        return int(s)
    except ValueError:
        return None


def _parse_float(text: str) -> Optional[float]:
    """Parse a decimal such as '1.5' or '2'. Returns None on failure."""
    s = (text or "").strip()
    if not s:
        return None
    try:
        value = float(s)
    except ValueError:
        return None
    return value if math.isfinite(value) else None


def _platform_answers(runtime: dict, platforms: dict) -> dict:
    """Collect the board selections shown by the platform picker, grouped by engine."""
    engines = runtime["engines"]
    boards: dict = {}

    sites = list(engines["jobspy"].get("sites") or []) if "jobspy" in runtime["enabled"] else []
    if sites:
        boards["jobspy"] = sites

    ats: list = []
    if "ats" in runtime["enabled"]:
        sources = engines["ats"].get("sources") or {}
        seed_lists_enabled = bool((sources.get("seed_lists") or {}).get("enabled", False))
        target_fields = {
            "greenhouse": ("boards",),
            "ashby": ("orgs",),
            "lever": ("companies",),
            "workable": ("slugs",),
            "smartrecruiters": ("slugs",),
            "workday": ("boards",),
            "personio": ("tenants",),
            "recruitee": ("tenants",),
            "rippling": ("boards", "slugs"),
        }
        for key in _ATS_PLATFORM_KEYS:
            block = sources.get(key) or {}
            if "enabled" in block:
                # A source block wins, because discovery reads it first.
                on = bool(block.get("enabled")) and platforms.get(key, True)
            else:
                # Legacy platform flags imply curated lists; seedless profiles
                # only select readers that name boards directly.
                on = bool(platforms.get(key, seed_lists_enabled))
            has_targets = any(block.get(field) for field in target_fields.get(key, ()))
            if on and (seed_lists_enabled or has_targets):
                ats.append(key)
        if (sources.get("builtinnyc") or {}).get("enabled", False):
            ats.append("builtinnyc")
        if (sources.get("computrabajo") or {}).get("enabled", False):
            ats.append("computrabajo")
        local = sources.get("locale_boards") or {}
        if local.get("enabled", False):
            ats.append("locale_boards")
            if local.get("sites"):
                boards["locale_boards"] = list(local["sites"])
    if ats:
        boards["ats"] = ats

    for engine in ("hirehunt", "openroles", "jobdrop"):
        if engine not in runtime["enabled"]:
            continue
        field = _ENGINE_BOARD_FIELD[engine]
        selected = list(engines[engine].get(field) or [])
        if selected:
            boards[engine] = selected

    return boards


def _radius_answer_text(search: Dict) -> str:
    """The wizard's radius answer, such as ``"25 mi"``, or blank.

    The stored key tells the wizard which unit the profile already uses, so an
    edit keeps miles as miles and kilometres as kilometres. An explicit
    ``radius_unit`` wins, the way ``swee._radius_request`` reads it.
    """
    explicit = str(search.get("radius_unit") or "").strip().lower()
    if explicit.startswith("k"):
        pairs = (("radius_km", "km"), ("radius_miles", "km"))
    elif explicit.startswith("m"):
        pairs = (("radius_miles", "mi"), ("radius_km", "mi"))
    else:
        pairs = (("radius_km", "km"), ("radius_miles", "mi"))
    for key, unit in pairs:
        value = search.get(key)
        if value in (None, ""):
            continue
        try:
            number = float(value)
        except (TypeError, ValueError):
            continue
        if number > 0:
            return f"{number:g} {unit}"
    return ""


def _answers_from_profile(profile_data: Dict) -> Dict:
    """Flatten a profile dict into the wizard's answer keys."""
    search = profile_data.get("search") or {}
    resume = profile_data.get("resume") or {}
    platforms = profile_data.get("platforms") or {}
    export = profile_data.get("export") or {}
    formats = [f.strip() for f in str(export.get("format", "pdf,csv")).split(",") if f.strip()]
    runtime = normalize_sources(profile_data)
    engine_answers = {"enabled": list(runtime["enabled"])}
    for name in ("jobspy", "ats", "free_api", "keyed_api", "hirehunt", "openroles", "jobdrop"):
        engine_answers[name] = copy.deepcopy(runtime["engines"][name])
    return {
        "name": profile_data.get("name", ""),
        "titles": list(search.get("titles") or []),
        "location": search.get("location", ""),
        "zip": search.get("zip", ""),
        "radius": _radius_answer_text(search),
        "remote_only": bool(search.get("remote_only")),
        "include_hybrid": bool(search.get("include_hybrid", True)),
        "resume_path": resume.get("path", ""),
        "min_salary": search.get("min_salary", 0),
        "platforms": _platform_answers(runtime, platforms),
        "custom_platforms": [dict(c) for c in (platforms.get("custom") or [])],
        "sources": engine_answers,
        "orchestrator": {
            "timeout_per_source_seconds": runtime["orchestrator"]["timeout_per_source_seconds"],
            "cache": dict(runtime["cache"]),
            "circuit_breaker": dict(runtime["orchestrator"]["circuit_breaker"]),
        },
        "must_have_skills": list(resume.get("must_have_skills") or []),
        "formats": formats,
        "job_tracking": tracking_enabled(export),
        "timezone": export.get("timezone") or DEFAULT_FILENAME_TIMEZONE,
        "tracks": [dict(t) for t in (resume.get("tracks") or [])],
        "portfolio": copy.deepcopy(profile_data.get("portfolio") or {}),
        "debug": bool(profile_data.get("debug")),
    }


def _merge_answers(profile_data: Dict, answers: Dict) -> Dict:
    """Write the wizard's answers back onto a profile, preserving unknown keys.

    Editing an existing profile must not drop sections the wizard has no question
    for, such as ``sources``, ``resume.synonyms``, or ``report.destinations``.
    """
    merged = copy.deepcopy(profile_data)

    merged["name"] = answers.get("name") or "Job Seeker"

    search = dict(merged.get("search") or {})
    search["titles"] = answers.get("titles") or ["Paralegal"]
    search["location"] = answers.get("location") or "New York, NY"
    if "zip" in answers:
        zip_code = str(answers.get("zip") or "").strip()
        if zip_code:
            search["zip"] = zip_code
        else:
            search.pop("zip", None)
    if "radius" in answers:
        radius, unit = _parse_radius_answer(answers.get("radius"))
        for key in ("radius_miles", "radius_km", "radius_unit"):
            search.pop(key, None)
        if radius:
            unit = unit or _default_radius_unit(search.get("location"))
            search["radius_miles" if unit == "mi" else "radius_km"] = (
                int(radius) if float(radius).is_integer() else radius
            )
    search["remote_only"] = bool(answers.get("remote_only"))
    search["include_hybrid"] = bool(answers.get("include_hybrid"))
    search["min_salary"] = answers.get("min_salary", 0)
    merged["search"] = search

    resume = dict(merged.get("resume") or {})
    resume["path"] = (answers.get("resume_path") or "").strip().strip('"').replace("\\", "/")
    resume["must_have_skills"] = answers.get("must_have_skills") or []
    resume.setdefault("keywords_weight", 1.5)
    tracks = answers.get("tracks") or []
    if tracks:
        resume["tracks"] = tracks
    elif merged.get("resume", {}).get("tracks"):
        resume.pop("tracks", None)
    merged["resume"] = resume

    portfolio = answers.get("portfolio")
    sources = (portfolio or {}).get("sources") if isinstance(portfolio, dict) else None
    if sources:
        problems = portfolio_errors(portfolio)
        if problems:
            log.warning(
                "Keeping the saved portfolio; the new answers do not validate: %s",
                "; ".join(problems),
            )
        else:
            merged["portfolio"] = normalize_portfolio(portfolio)
    elif "portfolio" in answers:
        merged.pop("portfolio", None)

    platforms = dict(merged.get("platforms") or {})
    boards = answers.get("platforms")
    if isinstance(boards, dict):
        ats_boards = list(boards.get("ats") or [])
        for key in ("greenhouse", "ashby", "lever", "workable"):
            platforms[key] = key in ats_boards
        if _normalized_boards(boards) != _normalized_boards(_implied_boards(profile_data)):
            merged["sources"] = _boards_to_sources(boards, merged.get("sources") or {})
    else:
        selected = boards or []
        for key in _PLATFORM_KEYS:
            platforms[key] = key in selected
    custom = answers.get("custom_platforms") or []
    if custom:
        platforms["custom"] = custom
    elif (merged.get("platforms") or {}).get("custom"):
        platforms.pop("custom", None)
    merged["platforms"] = platforms

    sources = dict(merged.get("sources") or {})
    if "seed_lists" not in sources and not profile_data:
        sources["seed_lists"] = {"enabled": False}
    merged["sources"] = sources

    if answers.get("sources_dirty"):
        _apply_sources(merged, answers.get("sources"))
    if answers.get("orchestrator_dirty"):
        _apply_orchestrator(merged, answers.get("orchestrator"))

    report = dict(merged.get("report") or {})
    report.setdefault("style", "cards")
    report.setdefault("cards_per_page", 6)
    report.setdefault("max_cards", 24)
    merged["report"] = report

    export = dict(merged.get("export") or {})
    export["format"] = ",".join(answers.get("formats") or ["pdf", "csv"])
    export.setdefault("output_dir", "results")
    export["tracking"] = bool(answers.get("job_tracking", True))
    export["timezone"] = answers.get("timezone") or DEFAULT_FILENAME_TIMEZONE
    merged["export"] = export

    merged["debug"] = bool(answers.get("debug"))
    return merged


def _build_profile(answers):
    return _merge_answers({}, answers)


def _profile_path(profile_data):
    titles = profile_data["search"]["titles"]
    first_title_slug = re.sub(r'[^a-zA-Z0-9]+', '_', (titles[0] if titles else "custom")).strip('_').lower()
    safe_name = re.sub(r'[^a-zA-Z0-9]+', '_', profile_data["name"]).strip('_').lower()
    return f"profiles/{safe_name}_{first_title_slug}.yaml"


# ─── Headless interviews ──────────────────────────────────────────────────────
# `_build_steps()` is the interview. The table below gives every step the shape a
# caller without a terminal needs: the profile field it writes, the JSON answer
# type, and one line of guidance. A step with no entry raises at call time, and
# tests/test_mcp_interview.py holds the two lists to each other.

_INTERVIEW_TYPES = {
    "name": ("text", "name", "Full name. It prints in the report header."),
    "titles": (
        "list",
        "search.titles",
        "One entry per target title. Each title runs as its own query.",
    ),
    "location": (
        "text",
        "search.location",
        "City, country, or city and state, such as 'London, United Kingdom'.",
    ),
    "zip": (
        "text",
        "search.zip",
        "ZIP or postal code for the radius filter. The bundled table covers the "
        "United States; other countries need one build step, and a missing code "
        "falls back to the named city. A blank answer skips it.",
    ),
    "radius": (
        "text",
        "search.radius_miles or search.radius_km",
        "Distance around the ZIP or the named city, such as '25 mi' or '40 km'. "
        "Miles in the US unless the answer names km, and blank keeps the city "
        "alone.",
    ),
    "remote_only": ("boolean", "search.remote_only", "True keeps 100% remote postings only."),
    "include_hybrid": ("boolean", "search.include_hybrid", "True keeps hybrid postings."),
    "resume_path": ("text", "resume.path", "Path to the resume PDF or DOCX."),
    "min_salary": (
        "integer",
        "search.min_salary",
        "Annual salary floor. 0 turns the filter off.",
    ),
    "platforms": (
        "boards",
        "sources",
        "Boards to search, per engine, such as {\"ats\": [\"greenhouse\"]}. A list of "
        "'engine:board' strings also works.",
    ),
    "custom_platforms": (
        "object_list",
        "platforms.custom",
        "Custom platforms, each with a name and a domain.",
    ),
    "must_have_skills": (
        "list",
        "resume.must_have_skills",
        "Keywords to prioritize. An empty list extracts them from the resume.",
    ),
    "formats": ("choice_list", "export.format", "Any of pdf, csv, and json."),
    "job_tracking": ("boolean", "export.tracking", "True adds the job-tracking CSV columns."),
    "tracks": (
        "object_list",
        "resume.tracks",
        "Resume tracks, each with a name and optional path, color, and route_keywords.",
    ),
    "portfolio": (
        "object",
        "portfolio",
        "Portfolio sources, each with a track, url, path, or pieces, plus pieces_per_card.",
    ),
    "debug": ("boolean", "debug", "True writes rotating debug logs under logs/."),
}

_INTERVIEW_CHOICES = {"formats": ["pdf", "csv", "json"]}

_INTERVIEW_REQUIRED = ("name", "titles", "location", "resume_path")

# What a new profile searches when it names no `sources` block. National boards
# for its selected country join this set when the platform picker opens.
_FRESH_BOARDS = {"jobspy": list(DEFAULT_JOBSPY_SITES)}

_TRUE_WORDS = ("1", "true", "yes", "on")
_FALSE_WORDS = ("0", "false", "no", "off", "")


def _interview_defaults(profile_data: Optional[Dict] = None) -> Dict:
    """Seed the interview from a saved profile, or with a new profile's boards."""
    defaults = _answers_from_profile(profile_data or {})
    if not profile_data:
        defaults["platforms"] = copy.deepcopy(_FRESH_BOARDS)
    return defaults


def interview_questions(profile_data: Optional[Dict] = None) -> List[Dict]:
    """Return the profile interview as JSON-ready questions, in the wizard's order.

    The answer key is the step id, so a caller collects answers and hands them
    back to :func:`profile_from_interview` unchanged. ``default`` carries the
    saved value from ``profile_data``, or the value a new profile starts with.
    """
    defaults = _interview_defaults(profile_data)
    questions = []
    for step in _build_steps():
        kind, field, hint = _INTERVIEW_TYPES[step.key]
        question = {
            "id": step.key,
            "label": step.label,
            "writes_to": field,
            "answer_type": kind,
            "hint": hint,
            "required": step.key in _INTERVIEW_REQUIRED,
            "default": copy.deepcopy(defaults.get(step.key)),
        }
        if kind == "boards":
            question["choices"] = {
                engine: sorted(boards) for engine, boards in BOARD_CATALOG.items()
            }
        elif step.key in _INTERVIEW_CHOICES:
            question["choices"] = list(_INTERVIEW_CHOICES[step.key])
        questions.append(question)
    return questions


def _answer_text(value, label: str) -> str:
    if value is None:
        return ""
    if isinstance(value, (dict, list, tuple)):
        raise ValueError(f"{label} must be a string")
    return str(value).strip().strip('"')


def _answer_list(value, label: str) -> List[str]:
    if value is None:
        return []
    if isinstance(value, str):
        return [part.strip() for part in value.split(",") if part.strip()]
    if isinstance(value, (list, tuple)):
        return [str(part).strip() for part in value if str(part).strip()]
    raise ValueError(f"{label} must be a list or a comma-separated string")


def _answer_bool(value, label: str) -> bool:
    if type(value) is bool:
        return value
    text = str(value).strip().lower()
    if text in _TRUE_WORDS:
        return True
    if text in _FALSE_WORDS:
        return False
    raise ValueError(f"{label} must be true or false: {value!r}")


def _answer_salary(value, label: str = "min_salary") -> int:
    if value in (None, ""):
        return 0
    if type(value) is int:
        parsed = value
    else:
        parsed = _parse_salary(str(value))
    if parsed is None or parsed < 0:
        raise ValueError(f"{label} must be a number such as 65000 or 65k: {value!r}")
    return parsed


_RADIUS_UNIT_WORDS = re.compile(r"\b(kilometres?|kilometers?|kms?|miles?|mi)\b")


def _parse_radius_answer(value) -> tuple:
    """Read ``25``, ``"25 mi"``, or ``"40 km"`` as ``(number, unit)``.

    The unit comes back blank when the answer names none, so the caller picks
    the country's own unit instead of guessing.
    """
    text = str(value or "").strip().lower()
    if not text:
        return 0.0, ""
    match = re.search(r"\d+(?:[.,]\d+)?", text)
    if match is None:
        raise ValueError(f"radius must be a distance such as 25 or 40 km: {value!r}")
    number = float(match.group().replace(",", "."))
    unit_match = _RADIUS_UNIT_WORDS.search(text)
    unit = ""
    if unit_match:
        unit = "km" if unit_match.group().startswith("k") else "mi"
    if number <= 0:
        return 0.0, ""
    return number, unit


def _default_radius_unit(location: object) -> str:
    """``mi`` in the United States, ``km`` everywhere else.

    The parsed place settles a city name such as ``NYC`` that carries no
    country token, and ``country_for_search`` covers the rest. The result
    matches what ``swee._radius_request`` does with a profile that names no
    unit.
    """
    parsed = normalize_location(location)
    country = parsed["country"] or country_for_search(location)
    return "mi" if country == "US" else "km"


def _answer_radius(value, label: str = "radius") -> str:
    """Validate an interview radius answer and return it as ``"25 mi"``."""
    text = _answer_text(value, label)
    if not text:
        return ""
    number, unit = _parse_radius_answer(text)
    return f"{number:g} {unit}".strip()


def _answer_formats(value, label: str = "formats") -> List[str]:
    formats = _answer_list(value, label)
    if not formats:
        raise ValueError(
            f"{label} must name at least one of: " + ", ".join(_INTERVIEW_CHOICES["formats"])
        )
    supported = _INTERVIEW_CHOICES["formats"]
    unknown = [item for item in formats if item.lower() not in supported]
    if unknown:
        raise ValueError(f"{label} has unsupported value(s): " + ", ".join(unknown))
    chosen: List[str] = []
    for item in formats:
        if item.lower() not in chosen:
            chosen.append(item.lower())
    return chosen


def normalize_boards(value, label: str = "platforms") -> Dict[str, List[str]]:
    """Read board picks as ``{engine: [board]}`` or as ``engine:board`` strings."""
    if value is None:
        return {}
    locale_boards = _locale_board_map()
    if isinstance(value, dict):
        grouped: Dict[str, List[str]] = {}
        for engine, boards in value.items():
            name = str(engine).strip().lower()
            valid = locale_boards if name == "locale_boards" else BOARD_CATALOG.get(name)
            if valid is None:
                raise ValueError(f"{label} names an unknown engine: {engine!r}")
            if isinstance(boards, str):
                boards = [boards]
            if not isinstance(boards, (list, tuple)):
                raise ValueError(f"{label}.{name} must be a list of board ids")
            canonical = {key.lower(): key for key in valid}
            chosen = []
            for board in boards:
                key = canonical.get(str(board).strip().lower())
                if key is None:
                    raise ValueError(f"{label}.{name} has an unknown board: {board!r}")
                chosen.append(key)
            grouped[name] = chosen
        return grouped
    if isinstance(value, (list, tuple)):
        grouped = {}
        for item in value:
            engine, separator, board = str(item).partition(":")
            if not separator:
                raise ValueError(f"{label} entries must look like 'engine:board': {item!r}")
            for name, chosen in normalize_boards({engine: [board]}, label).items():
                grouped.setdefault(name, []).extend(chosen)
        return grouped
    raise ValueError(
        f"{label} must be an object of board lists or a list of 'engine:board' strings"
    )


def normalize_custom_platforms(value, label: str = "custom_platforms") -> List[Dict]:
    if value is None:
        return []
    if isinstance(value, str):
        value = [part for part in value.split(",") if part.strip()]
    if not isinstance(value, (list, tuple)):
        raise ValueError(f"{label} must be a list")
    entries = []
    for index, entry in enumerate(value, start=1):
        where = f"{label}[{index}]"
        if isinstance(entry, str):
            name, separator, domain = entry.partition(":")
            if not separator:
                raise ValueError(f"{where} must look like 'Name:domain.com'")
            entry = {"name": name, "domain": domain}
        if not isinstance(entry, dict):
            raise ValueError(f"{where} must be an object with a name and a domain")
        unknown = set(entry) - {"name", "domain", "enabled"}
        if unknown:
            raise ValueError(f"{where} has unsupported field(s): " + ", ".join(sorted(unknown)))
        name = str(entry.get("name") or "").strip()
        domain = str(entry.get("domain") or "").strip().lower()
        if not name or not domain:
            raise ValueError(f"{where} needs a name and a domain")
        entries.append(
            {"name": name, "domain": domain, "enabled": bool(entry.get("enabled", True))}
        )
    return entries


def _answer_tracks(value, label: str = "tracks") -> List[Dict]:
    if value is None:
        return []
    if not isinstance(value, (list, tuple)):
        raise ValueError(f"{label} must be a list")
    tracks = []
    seen = set()
    for index, entry in enumerate(value, start=1):
        where = f"{label}[{index}]"
        if not isinstance(entry, dict):
            raise ValueError(f"{where} must be an object")
        unknown = set(entry) - {"name", "path", "color", "route_keywords"}
        if unknown:
            raise ValueError(f"{where} has unsupported field(s): " + ", ".join(sorted(unknown)))
        name = str(entry.get("name") or "").strip()
        if not name:
            raise ValueError(f"{where}.name must be a non-empty string")
        if name.lower() in seen:
            raise ValueError(f"{where}.name repeats an earlier track: {name!r}")
        seen.add(name.lower())
        color = str(entry.get("color") or "").strip() or "#1D4ED8"
        if not is_valid_color(color):
            raise ValueError(f"{where}.color must be a hex code or a color name: {color!r}")
        keywords = entry.get("route_keywords") or []
        if isinstance(keywords, str):
            keywords = keywords.split(",")
        if not isinstance(keywords, (list, tuple)):
            raise ValueError(f"{where}.route_keywords must be a list")
        tracks.append(
            {
                "name": name,
                "color": color,
                "path": _answer_text(entry.get("path"), f"{where}.path").replace("\\", "/"),
                "route_keywords": [
                    str(keyword).strip() for keyword in keywords if str(keyword).strip()
                ],
            }
        )
    return tracks


def _answer_portfolio(value, track_names, label: str = "portfolio") -> Dict:
    if value in (None, {}, [], ""):
        return {}
    try:
        return normalize_portfolio(value, track_names)
    except ValueError as exc:
        raise ValueError(f"{label}: {exc}") from exc


def answers_from_interview(answers: Dict, profile_data: Optional[Dict] = None) -> Dict:
    """Validate interview answers and return the wizard's own answer shape.

    Unknown keys fail instead of being dropped, so a misspelled id cannot cost a
    user their answer. Every optional answer keeps the wizard's default.
    """
    if not isinstance(answers, dict):
        raise ValueError("answers must be an object keyed by question id")
    unknown = sorted(set(answers) - set(_INTERVIEW_TYPES))
    if unknown:
        raise ValueError(
            "Unknown interview question id(s): "
            + ", ".join(unknown)
            + ". Call profile_interview_questions for the full list."
        )

    prepared = _interview_defaults(profile_data)
    # Tracks first: a portfolio entry may name one of them.
    if "tracks" in answers:
        prepared["tracks"] = _answer_tracks(answers["tracks"])
    if "portfolio" in answers:
        track_names = [track["name"] for track in prepared.get("tracks") or []]
        prepared["portfolio"] = _answer_portfolio(answers["portfolio"], track_names)
    if "platforms" in answers:
        prepared["platforms"] = normalize_boards(answers["platforms"])
    if "custom_platforms" in answers:
        prepared["custom_platforms"] = normalize_custom_platforms(answers["custom_platforms"])

    for key, value in answers.items():
        if key in ("tracks", "portfolio", "platforms", "custom_platforms"):
            continue
        if key in ("remote_only", "include_hybrid", "job_tracking", "debug"):
            prepared[key] = _answer_bool(value, key)
        elif key in ("titles", "must_have_skills"):
            prepared[key] = _answer_list(value, key)
        elif key == "formats":
            prepared[key] = _answer_formats(value)
        elif key == "min_salary":
            prepared[key] = _answer_salary(value)
        elif key == "radius":
            prepared[key] = _answer_radius(value)
        elif key == "resume_path":
            prepared[key] = _answer_text(value, key).replace("\\", "/")
        else:
            prepared[key] = _answer_text(value, key)

    missing = [
        key
        for key in _INTERVIEW_REQUIRED
        if not (prepared.get(key) if key == "titles" else str(prepared.get(key) or "").strip())
    ]
    if missing:
        raise ValueError("The interview needs " + ", ".join(missing))
    return prepared


def profile_from_interview(answers: Dict, profile_data: Optional[Dict] = None) -> Dict:
    """Build a profile from interview answers, shaped exactly as the wizard saves it.

    Pass ``profile_data`` to update a saved profile: answers the caller omits keep
    their saved values, and sections the interview never asks about survive.
    """
    prepared = answers_from_interview(answers, profile_data)
    if profile_data:
        return _merge_answers(profile_data, prepared)
    return _build_profile(prepared)


def boards_to_sources(boards: Optional[dict], base_sources: Optional[dict] = None) -> dict:
    """Turn a board selection into a ``sources`` block, keeping unrelated keys."""
    return _boards_to_sources(boards, base_sources)


MENU_RUN = "Run a sweep"
MENU_CREATE = "Create a new profile"
MENU_LOAD = "Load an existing profile"
MENU_EDIT = "Edit an existing profile"
MENU_DEBUG = "Toggle debug logging"
MENU_SCALING = "Adjust scoring and scaling"
MENU_AGGREGATORS = "Add or edit aggregators"
MENU_TRACKING = "Job tracking columns"
TOGGLE_TRACKING = f"Toggle {MENU_TRACKING.lower()}"
MENU_SOURCES = "Manage job engines"
MENU_ENGINES = "Download job engines"
MENU_API_SEARCH = "Set up API search"
MENU_OUTPUT_DETAIL = "Sweep output detail"
MENU_HELP = "Show help"
MENU_LOGS = "Show recent logs"
MENU_CONVERT = "Convert a document to PDF (bonus)"
MENU_UPDATE = "Update Sweepy"
MENU_EXIT = "Exit"
MENU_TOOLBOX = "Open the toolbox"

_MENU_TILES = [
    ("01", "START SWEEP", "Run your job search now", MENU_RUN),
    ("04", "BUILD PROFILE", "Set up your job search", MENU_CREATE),
    ("02", "LOAD PROFILE", "Open a search you saved", MENU_LOAD),
    ("05", "SWEEP SETTINGS", "Ranking, cards, tracking", MENU_SCALING),
    ("03", "SWEEPY'S TOOLBOX", "Edit profile, logs, help", MENU_TOOLBOX),
    ("06", "EXIT SWEEPY", "Save changes and close", MENU_EXIT),
]

_SCALING_CHOICES = [
    "Keyword weight (resume.keywords_weight)",
    "Maximum cards (report.max_cards)",
    "Cards per page (report.cards_per_page)",
    "Report style (report.style)",
    "Target currency (report.currency_conversion)",
    "Skip previously reported postings (history)",
    "History retention in days (history.retention_days)",
    f"{MENU_TRACKING} in the CSV (export.tracking)",
    "Report filename timezone (export.timezone)",
]

_AGGREGATOR_CHOICES = [
    "Toggle aggregator feeds",
    "Add a custom aggregator",
    "Edit a custom aggregator",
    "Remove a custom aggregator",
]


def _toolbox_choices() -> List[str]:
    return [
        MENU_EDIT,
        MENU_SOURCES,
        MENU_ENGINES,
        MENU_API_SEARCH,
        MENU_OUTPUT_DETAIL,
        MENU_AGGREGATORS,
        MENU_DEBUG,
        MENU_HELP,
        MENU_LOGS,
        MENU_CONVERT,
        MENU_UPDATE,
        MENU_EXIT,
    ]


def record_last_profile(profile_path: str) -> None:
    """Remember ``profile_path`` so ``python swee.py --run`` can reuse it."""
    if not profile_path:
        return
    try:
        os.makedirs(os.path.dirname(_LAST_PROFILE_FILE) or "profiles", exist_ok=True)
        with open(_LAST_PROFILE_FILE, "w", encoding="utf-8") as f:
            f.write(os.path.abspath(profile_path))
    except OSError as exc:
        log.warning("Could not record the last profile: %s", exc)


def last_profile_path() -> Optional[str]:
    """Return the last saved profile, falling back to the newest one in ``profiles/``."""
    try:
        with open(_LAST_PROFILE_FILE, encoding="utf-8") as f:
            recorded = f.read().strip()
    except OSError:
        recorded = ""

    if recorded and os.path.exists(recorded):
        return recorded

    candidates = _list_profiles()
    if not candidates:
        return None
    return max(candidates, key=os.path.getmtime)


def _list_profiles(directory: str = "profiles") -> List[str]:
    """Return the profile YAML paths under ``directory``, sorted for stable menus."""
    if not os.path.isdir(directory):
        return []
    return sorted(
        os.path.join(directory, name).replace("\\", "/")
        for name in os.listdir(directory)
        if name.lower().endswith((".yaml", ".yml"))
    )


def _custom_label(entry: Dict) -> str:
    return f"{entry.get('name', '?')} ({entry.get('domain', '?')})"


def _require_profile(profile_data: Optional[Dict]) -> bool:
    if profile_data:
        return True
    log.warning("Create or edit a profile first.")
    return False


def _run_loaded_profile(
    profile_data: Optional[Dict],
    working_path: Optional[str],
    run_sweep: Optional[Callable[[Dict, Optional[str]], None]],
) -> None:
    """Run the sweep from the menu, passing the in-memory profile so unsaved edits count."""
    if not _require_profile(profile_data):
        return
    if run_sweep is None:
        log.warning("Run the sweep from the command line: python swee.py --run")
        return
    run_sweep(profile_data, working_path)


def _review_answers(
    answers: Dict,
    steps,
    reload_answers,
    submit_label: str = "Submit profile",
    defaults: Optional[Dict] = None,
) -> None:
    """Show the answer summary and return once the user submits."""
    defaults = defaults or {}
    while True:
        _print_summary(answers, steps)
        action = _menu(
            "What would you like to do?",
            [
                submit_label,
                "Edit an answer",
                TOGGLE_TRACKING,
                MENU_SOURCES,
                "Adjust engine performance",
                MENU_ENGINES,
                MENU_CONVERT,
                "Show help",
                "Show recent logs",
                "Start over",
            ],
        )
        if action == submit_label:
            return
        if action == TOGGLE_TRACKING:
            answers["job_tracking"] = not bool(answers.get("job_tracking", True))
            log.info(
                "%s: %s", MENU_TRACKING, "on" if answers["job_tracking"] else "off"
            )
            continue
        if action is None:
            if not steps:
                return
            _reopen_last_step(answers, steps)
            continue
        if action == "Start over":
            try:
                answers.clear()
                answers.update(reload_answers())
            except _GoBack:
                return
            continue
        if action == MENU_ENGINES:
            _run_action(_manage_engines)
            continue
        if action == MENU_SOURCES:
            current = answers.get("sources")
            if not current:
                if isinstance(answers.get("platforms"), dict):
                    current = _boards_to_sources(
                        answers["platforms"], (defaults or {}).get("sources") or {}
                    )
                else:
                    current = _engine_defaults(defaults)
            edited = _ask_engines(current)
            if edited is not None:
                answers["sources"] = edited
                answers["sources_dirty"] = True
            continue
        if action == "Adjust engine performance":
            current = answers.get("orchestrator") or _orchestrator_defaults(defaults)
            edited = _ask_orchestrator(current)
            if edited is not None:
                answers["orchestrator"] = edited
                answers["orchestrator_dirty"] = True
            continue
        if action == "Show help":
            _run_action(_show_help_menu)
            continue
        if action == "Show recent logs":
            _run_action(_show_recent_logs)
            continue
        if action == MENU_CONVERT:
            _run_action(_ask_convert_document)
            continue

        label = _menu(
            "Which answer do you want to edit?",
            [step.label for step in steps],
        )
        if label is None:
            continue
        step = next(s for s in steps if s.label == label)
        try:
            answers[step.key] = step.ask(answers.get(step.key))
        except _GoBack:
            continue


def _reopen_last_step(answers: Dict, steps) -> None:
    """Back from the review screen reopens the last question instead of losing answers."""
    if not steps:
        return
    step = steps[-1]
    try:
        answers[step.key] = (
            step.ask(answers.get(step.key), answers)
            if step.context
            else step.ask(answers.get(step.key))
        )
    except _GoBack:
        return


def _engine_defaults(profile_data: Optional[Dict]) -> Dict:
    if not profile_data:
        return {}
    answers = _answers_from_profile(profile_data)
    return answers.get("sources") or {}


def _orchestrator_defaults(profile_data: Optional[Dict]) -> Dict:
    if not profile_data:
        return {}
    answers = _answers_from_profile(profile_data)
    return answers.get("orchestrator") or {}


def _save_profile_flow(profile_data: Dict, source_path: Optional[str] = None) -> Optional[str]:
    """Save the working profile, asking where an edited copy should land."""
    if not source_path:
        return save_profile(profile_data, _profile_path(profile_data))

    try:
        action = _ask(
            _select(
                "How do you want to save this profile?",
                [f"Overwrite {source_path}", "Save as a new file"],
            )
        )
        if action is None:
            return None
        if action.startswith("Overwrite"):
            return save_profile(profile_data, source_path)

        default_path = _profile_path(profile_data)
        raw = _ask(
            questionary.text(
                "Save as (leave blank for the default path):", default=default_path
            )
        )
    except _GoBack:
        return None
    return save_profile(profile_data, (raw or "").strip() or default_path)


def _create_profile_flow() -> Optional[Tuple[str, Dict]]:
    steps = _build_steps()
    try:
        answers = _collect(steps)
        _review_answers(answers, steps, lambda: _collect(steps))
    except _GoBack:
        return None
    profile_data = _build_profile(answers)
    return save_profile(profile_data, _profile_path(profile_data)), profile_data


def _load_profile_flow(profile_path: Optional[str] = None) -> Optional[Tuple[str, Dict]]:
    try:
        if profile_path is not None and not os.path.exists(profile_path):
            log.warning("Profile not found: %s", profile_path)
            profile_path = None

        if profile_path is None:
            choices = _list_profiles()
            if not choices:
                log.warning("No profiles found in profiles/. Create a new profile first.")
                return None
            profile_path = _menu("Which profile do you want to edit?", choices)
            if profile_path is None:
                return None

        profile_data = load_config(profile_path)
        notice = legacy_profile_notice(profile_data)
        if notice:
            log.info(notice)
        steps = _build_steps()
        seed = _answers_from_profile(profile_data)
        answers = dict(seed)
        _review_answers(
            answers,
            steps,
            lambda: dict(seed),
            submit_label="Submit changes",
            defaults=profile_data,
        )
        merged = _merge_answers(profile_data, answers)
    except _GoBack:
        return None
    saved_path = _save_profile_flow(merged, profile_path) or profile_path
    return saved_path, merged


def _load_saved_profile_flow() -> Optional[Tuple[str, Dict]]:
    """Select and activate a saved profile without opening the edit questionnaire."""
    choices = _list_profiles()
    if not choices:
        log.warning("No profiles found in profiles/. Create a new profile first.")
        return None

    profile_path = _menu(
        "Which profile do you want to load?", choices
    )
    if profile_path is None:
        return None

    profile_data = load_config(profile_path)
    record_last_profile(profile_path)
    notice = legacy_profile_notice(profile_data)
    if notice:
        log.info(notice)
    return profile_path, profile_data


def _edit_scaling(profile_data: Dict) -> bool:
    """Adjust the keyword weight and the report scaling options in place."""
    resume = profile_data.setdefault("resume", {})
    report = profile_data.setdefault("report", {})
    changed = False

    def apply_choice(action: str) -> None:
        nonlocal changed
        if action.startswith("Keyword weight"):
            while True:
                raw = _ask(
                    questionary.text(
                        "Keyword weight (0 or higher, e.g. 1.5):",
                        default=str(resume.get("keywords_weight", 1.5)),
                    )
                )
                value = _parse_float(raw)
                if value is not None and value >= 0:
                    resume["keywords_weight"] = value
                    changed = True
                    return
                log.warning("Enter a number 0 or higher, such as 1.5.")
        if action.startswith("Maximum cards"):
            while True:
                raw = _ask(
                    questionary.text(
                        "Maximum cards (0 for unlimited):",
                        default=str(report.get("max_cards", 24)),
                    )
                )
                value = _parse_int(raw)
                if value is not None and value >= 0:
                    report["max_cards"] = value
                    changed = True
                    return
                log.warning("Enter a whole number 0 or higher. 0 means unlimited.")
        if action.startswith("Cards per page"):
            while True:
                raw = _ask(
                    questionary.text(
                        "Cards per page (1 or higher):",
                        default=str(report.get("cards_per_page", 6)),
                    )
                )
                value = _parse_int(raw)
                if value is not None and value >= 1:
                    report["cards_per_page"] = value
                    changed = True
                    return
                log.warning("Enter a whole number 1 or higher.")
        if action.startswith("Report style"):
            style = _ask(
                _select(
                    "Report style:",
                    ["cards", "legacy"],
                    default=str(report.get("style", "cards")),
                )
            )
            if style is not None:
                report["style"] = style
                changed = True
        if action.startswith("Target currency"):
            current = dict(report.get("currency_conversion") or {})
            default = str(current.get("target") or "").strip().upper()
            raw = _ask_plain(
                "Target currency (blank follows the profile's country):",
                default=default,
            )
            code = str(raw or "").strip().upper()
            if code and not (len(code) == 3 and code.isalpha()):
                log.warning("Enter a three-letter code such as USD or CAD, or leave it blank.")
            else:
                current.update({"enabled": True, "target": code})
                report["currency_conversion"] = current
                changed = True
        if action.startswith("Skip previously"):
            current = profile_data.get("history") or {}
            enabled = _ask(
                questionary.confirm(
                    "Skip postings reported in an earlier sweep?",
                    default=bool(current.get("enabled", True)),
                )
            )
            if enabled is not None:
                history = dict(current)
                history["enabled"] = bool(enabled)
                profile_data["history"] = history
                changed = True
        if action.startswith("History retention"):
            current = profile_data.get("history") or {}
            while True:
                raw = _ask(
                    questionary.text(
                        "History retention in days (0 reports every posting again):",
                        default=str(current.get("retention_days", 4)),
                    )
                )
                value = _parse_int(raw)
                if value is not None and value >= 0:
                    history = dict(current)
                    history["retention_days"] = value
                    profile_data["history"] = history
                    changed = True
                    return
                log.warning("Enter a whole number 0 or higher.")

        if action.startswith("Job tracking"):
            export = dict(profile_data.get("export") or {})
            enabled = _ask(
                questionary.confirm(
                    "Add job-tracking columns to the CSV? (values carry over to later sweeps)",
                    default=tracking_enabled(export),
                )
            )
            if enabled is not None:
                export.setdefault("format", "pdf,csv")
                export.setdefault("output_dir", "results")
                export["tracking"] = bool(enabled)
                profile_data["export"] = export
                changed = True

        if action.startswith("Report filename timezone"):
            export = dict(profile_data.get("export") or {})
            zone = _ask_timezone(export.get("timezone") or DEFAULT_FILENAME_TIMEZONE)
            if zone:
                export.setdefault("format", "pdf,csv")
                export.setdefault("output_dir", "results")
                export["timezone"] = zone
                profile_data["export"] = export
                changed = True

    while True:
        history_cfg = profile_data.get("history") or {}
        history_state = (
            "off"
            if history_cfg.get("enabled", True) is False
            else f"on, {history_cfg.get('retention_days', 4)} days"
        )
        log.info(
            "  Keyword weight %s | Max cards %s | Cards per page %s | Report style %s | "
            "Pay in %s | History %s | Tracking %s | Filename timezone %s",
            resume.get("keywords_weight", 1.5),
            report.get("max_cards", 24),
            report.get("cards_per_page", 6),
            report.get("style", "cards"),
            ((report.get("currency_conversion") or {}).get("target") or "profile country"),
            history_state,
            "on" if tracking_enabled(profile_data.get("export") or {}) else "off",
            (profile_data.get("export") or {}).get("timezone") or DEFAULT_FILENAME_TIMEZONE,
        )
        action = _menu(
            "Which scaling setting do you want to change?", _SCALING_CHOICES
        )
        if action is None:
            return changed
        try:
            apply_choice(action)
        except _GoBack:
            continue


def _edit_aggregators(profile_data: Dict) -> bool:
    """Toggle aggregator feeds and manage the custom aggregator list in place."""
    platforms = profile_data.setdefault("platforms", {})
    changed = False

    def apply_choice(action: str) -> None:
        nonlocal changed
        custom = platforms.get("custom") or []

        if action == "Toggle aggregator feeds":
            platforms["aggregators"] = not bool(platforms.get("aggregators"))
            changed = True
            log.info(
                "Aggregator feeds turned %s.",
                "on" if platforms["aggregators"] else "off",
            )
            return

        if action == "Add a custom aggregator":
            name = (_ask(questionary.text("Aggregator name (e.g. SmartRecruiters):")) or "").strip()
            domain = (
                _ask(questionary.text("Aggregator domain (e.g. smartrecruiters.com):")) or ""
            ).strip().lower()
            if not name or not domain:
                log.warning("Both a name and a domain are required.")
                return
            updated = [c for c in custom if c.get("name") != name]
            updated.append({"name": name, "domain": domain, "enabled": True})
            platforms["custom"] = updated
            changed = True
            log.info("Added %s.", name)
            return

        if action == "Edit a custom aggregator":
            if not custom:
                log.warning("No custom aggregators yet. Add one first.")
                return
            label = _ask(
                _select(
                    "Which aggregator do you want to edit?",
                    [_custom_label(c) for c in custom],
                )
            )
            if label is None:
                return
            entry = next((c for c in custom if _custom_label(c) == label), None)
            if entry is None:
                return
            name = (
                _ask(
                    questionary.text(
                        "Aggregator name:", default=str(entry.get("name", ""))
                    )
                )
                or ""
            ).strip()
            domain = (
                _ask(
                    questionary.text(
                        "Aggregator domain:", default=str(entry.get("domain", ""))
                    )
                )
                or ""
            ).strip().lower()
            enabled = _ask(
                questionary.confirm(
                    "Keep this aggregator enabled?", default=bool(entry.get("enabled", True))
                )
            )
            if not name or not domain:
                log.warning("Both a name and a domain are required.")
                return
            entry.update({"name": name, "domain": domain, "enabled": bool(enabled)})
            changed = True
            log.info("Updated %s.", name)
            return

        if action == "Remove a custom aggregator":
            if not custom:
                log.warning("No custom aggregators to remove.")
                return
            label = _ask(
                _select(
                    "Which aggregator do you want to remove?",
                    [_custom_label(c) for c in custom],
                )
            )
            if label is None:
                return
            remaining = [c for c in custom if _custom_label(c) != label]
            if len(remaining) == len(custom):
                return
            if remaining:
                platforms["custom"] = remaining
            else:
                platforms.pop("custom", None)
            changed = True
            log.info("Removed %s.", label)

    while True:
        custom = platforms.get("custom") or []
        log.info(
            "  Aggregator feeds: %s | Custom aggregators: %s",
            "on" if platforms.get("aggregators") else "off",
            ", ".join(_custom_label(c) for c in custom) if custom else "(none)",
        )
        action = _menu(
            "Which aggregator change do you want to make?", _AGGREGATOR_CHOICES
        )
        if action is None:
            return changed
        try:
            apply_choice(action)
        except _GoBack:
            continue


def _run_toolbox(
    profile_data: Optional[Dict],
    working_path: Optional[str],
    dirty: bool,
) -> Tuple[Optional[Dict], Optional[str], bool, bool]:
    """Run the toolbox as its own menu level.

    Returns ``(profile_data, working_path, dirty, exit_requested)``. Back and Esc
    return to the launchpad; only the explicit Exit entry asks for the whole wizard
    to close.
    """
    while True:
        action = _menu("Sweepy's Toolbox:", _toolbox_choices())
        if action is None:
            return profile_data, working_path, dirty, False

        if action == MENU_EXIT:
            return profile_data, working_path, dirty, True
        if action == MENU_EDIT:
            loaded = _load_profile_flow()
            if loaded:
                working_path, profile_data = loaded
                dirty = False
            continue
        if action == MENU_SOURCES:
            if _require_profile(profile_data):
                dirty = _edit_with_back(_edit_sources, profile_data) or dirty
            continue
        if action == MENU_ENGINES:
            _run_action(_manage_engines)
            continue
        if action == MENU_AGGREGATORS:
            if _require_profile(profile_data):
                dirty = _edit_with_back(_edit_aggregators, profile_data) or dirty
            continue
        if action == MENU_DEBUG:
            if _require_profile(profile_data):
                profile_data["debug"] = not bool(profile_data.get("debug"))
                dirty = True
                log.info("Debug logging: %s", "on" if profile_data["debug"] else "off")
            continue
        if action == MENU_HELP:
            _run_action(_show_help_menu)
            continue
        if action == MENU_LOGS:
            _run_action(_show_recent_logs)
            continue
        if action == MENU_CONVERT:
            _run_action(_ask_convert_document)
            continue
        if action == MENU_UPDATE:
            _run_action(lambda: print(update_sweepy()))
            continue


def _ask_plain(message: str, default: str = "") -> str:
    return (_ask(questionary.text(message, default=default)) or "").strip()


def _ask_secret(message: str) -> str:
    """A hidden prompt, so a key is never echoed to the terminal or the scrollback."""
    return (_ask(questionary.password(message)) or "").strip()


def _edit_api_search(profile_data: Dict) -> bool:
    """Configure the opt-in `site:` search: provider, key, and cadence.

    The key is validated with one live query *before* it is stored, so a typo
    fails here and leaves no credential behind. It never enters the profile: the
    profile carries only the provider, the budget, and the cadence the user chose.
    """
    from engine import secrets, site_search

    current = dict(profile_data.get("site_search") or {})
    choice = _menu(
        "Which search API should Sweepy call?",
        [
            "Brave Search API (free monthly credit)",
            "Tavily (1000 free credits a month)",
            "My own SearXNG URL (no quota, needs a server)",
        ],
    )
    if choice is None:
        return False
    chosen = "brave"
    if choice.startswith("Tavily"):
        chosen = "tavily"
    elif choice.startswith("My own"):
        chosen = "searxng"

    if chosen == "searxng":
        secret_value = _ask_plain("SearXNG base URL (for example https://searx.example.com)")
        if not secret_value:
            print("  No URL entered; nothing changed.")
            return False
        print("  SearXNG needs no key; testing the URL.")
    else:
        secret_value = _ask_secret("Paste the API key (it will not be echoed)")
        if not secret_value:
            print("  No key entered; nothing changed.")
            return False
        print("  Validating the key with one live query...")

    try:
        rows = site_search.search(
            "technical writer",
            site_search.HOSTS["greenhouse"],
            provider=chosen,
            limit=3,
            key=secret_value,
            cache_hours=0,
        )
    except Exception as exc:  # noqa: BLE001 - a bad key must not traceback
        print(f"  [x] The provider rejected the request: {exc}")
        return False

    if rows:
        print(f"  * Key works: {len(rows)} result(s) came back")
    else:
        print("  [x] The provider answered with no results; the key may be wrong.")
        if _menu("Store it anyway?", ["No, keep my settings", "Yes, store it"]) != "Yes, store it":
            return False

    if chosen != "searxng":
        try:
            backend = secrets.store_secret(secret_value)
            print(f"  * Stored with {backend} (masked as {secrets.mask(secret_value)}).")
        except secrets.SecretStoreUnavailable as exc:
            print(f"  [x] Could not store the key: {exc}")
            print("      Set SWEEPY_BRAVE_KEY or SWEEPY_TAVILY_KEY in your environment instead.")
            return False

    # The cadence is the user's decision, and each choice shows its cost before
    # they commit, so a free tier is never a surprise.
    hosts = len(site_search.HOSTS)
    titles = len((profile_data.get("search") or {}).get("titles") or []) or 12
    cadence = _menu(
        "How often should each job board be checked?",
        [
            f"Every sweep      all {hosts} boards each run   ~{hosts * titles} queries/sweep",
            f"Weekly rotation  ~{max(1, hosts // 4)} boards each run   "
            f"~{max(1, hosts // 4) * titles} queries/sweep",
            "Custom interval  every N days",
        ],
    )
    if cadence is None:
        return False
    if cadence.startswith("Every sweep"):
        current["cadence"] = "every_sweep"
        current.pop("rotate_days", None)
    elif cadence.startswith("Weekly"):
        current["cadence"] = "weekly"
        current.pop("rotate_days", None)
    else:
        raw = _ask_plain("Check each board every how many days? (1-30)", "7")
        try:
            days = max(1, min(30, int(raw or 7)))
        except ValueError:
            days = 7
        current["cadence"] = "custom"
        current["rotate_days"] = days

    current["enabled"] = True
    current["provider"] = chosen
    current.pop("base_url", None)
    if chosen == "searxng":
        current["base_url"] = secret_value
    profile_data["site_search"] = current
    print("  * API search results will appear beside every other source.")
    return True


def _edit_output_detail(profile_data: Dict) -> bool:
    """Pick how much the console prints during a sweep."""
    current = str(((profile_data.get("log") or {}).get("console")) or "grouped")
    choice = _menu(
        f"Sweep output detail (now: {current})",
        [
            "Grouped  one line per source, rollups for links",
            "Verbose  one line per source, board, and link check",
            "Quiet    stage headers and the closing block only",
        ],
    )
    if choice is None:
        return False
    chosen = "grouped"
    if choice.startswith("Verbose"):
        chosen = "verbose"
    elif choice.startswith("Quiet"):
        chosen = "quiet"
    profile_data.setdefault("log", {})["console"] = chosen
    print(f"  * Console mode set to {chosen}. The log file always keeps full detail.")
    return True


def run_wizard(
    profile_path: Optional[str] = None,
    run_sweep: Optional[Callable[[Dict, Optional[str]], None]] = None,
) -> Optional[str]:
    """Open the menu, calling ``run_sweep(profile_data, profile_path)`` when a sweep is requested."""
    _print_welcome_banner()

    working_path: Optional[str] = None
    profile_data: Optional[Dict] = None
    dirty = False

    try:
        if profile_path:
            loaded = _load_profile_flow(profile_path)
            if loaded:
                working_path, profile_data = loaded

        while True:
            try:
                action = _ask(_wizard_menu_select(profile_data))
            except _GoBack:
                action = MENU_EXIT
            if action is None:
                action = MENU_EXIT

            if action == MENU_TOOLBOX:
                profile_data, working_path, dirty, exit_requested = _run_toolbox(
                    profile_data, working_path, dirty
                )
                if not exit_requested:
                    continue
                action = MENU_EXIT

            if action == MENU_EXIT:
                if dirty and profile_data is not None:
                    try:
                        save = _ask(
                            questionary.confirm("Save your changes before exiting?", default=True)
                        )
                    except _GoBack:
                        save = False
                    if save:
                        working_path = _save_profile_flow(profile_data, working_path) or working_path
                return working_path
            if action == MENU_RUN:
                _run_loaded_profile(profile_data, working_path, run_sweep)
                continue
            if action == MENU_CREATE:
                created = _create_profile_flow()
                if created:
                    working_path, profile_data = created
                    dirty = False
                continue
            if action == MENU_LOAD:
                loaded = _load_saved_profile_flow()
                if loaded:
                    working_path, profile_data = loaded
                    dirty = False
                continue
            if action == MENU_EDIT:
                loaded = _load_profile_flow()
                if loaded:
                    working_path, profile_data = loaded
                    dirty = False
                continue
            if action == MENU_DEBUG:
                if _require_profile(profile_data):
                    profile_data["debug"] = not bool(profile_data.get("debug"))
                    dirty = True
                    log.info(
                        "Debug logging: %s", "on" if profile_data["debug"] else "off"
                    )
                continue
            if action == MENU_SCALING:
                if _require_profile(profile_data):
                    dirty = _edit_with_back(_edit_scaling, profile_data) or dirty
                continue
            if action == MENU_AGGREGATORS:
                if _require_profile(profile_data):
                    dirty = _edit_with_back(_edit_aggregators, profile_data) or dirty
                continue
            if action == MENU_SOURCES:
                if _require_profile(profile_data):
                    dirty = _edit_with_back(_edit_sources, profile_data) or dirty
                continue
            if action == MENU_ENGINES:
                _run_action(_manage_engines)
                continue
            if action == MENU_API_SEARCH:
                if _require_profile(profile_data):
                    dirty = _edit_with_back(_edit_api_search, profile_data) or dirty
                continue
            if action == MENU_OUTPUT_DETAIL:
                if _require_profile(profile_data):
                    dirty = _edit_with_back(_edit_output_detail, profile_data) or dirty
                continue
            if action == MENU_HELP:
                _run_action(_show_help_menu)
                continue
            if action == MENU_LOGS:
                _run_action(_show_recent_logs)
                continue
            if action == MENU_CONVERT:
                _run_action(_ask_convert_document)
                continue
            if action == MENU_UPDATE:
                _run_action(lambda: print(update_sweepy()))
                continue
    except (KeyboardInterrupt, EOFError):
        print("Setup cancelled — no profile saved.")
        sys.exit(0)


def save_profile(profile_data: dict, file_path: Optional[str] = None) -> str:
    """Saves a profile configuration dict to YAML."""
    if not file_path:
        name = profile_data.get("name", "user")
        titles = profile_data.get("search", {}).get("titles", ["custom"])
        first_title = titles[0] if titles else "custom"
        safe_name = re.sub(r'[^a-zA-Z0-9]+', '_', name).strip('_').lower()
        safe_title = re.sub(r'[^a-zA-Z0-9]+', '_', first_title).strip('_').lower()
        file_path = f"profiles/{safe_name}_{safe_title}.yaml"

    os.makedirs(os.path.dirname(file_path) or "profiles", exist_ok=True)
    with open(file_path, "w", encoding="utf-8") as f:
        yaml.dump(profile_data, f, sort_keys=False, default_flow_style=False)

    log.info("Profile saved to: %s", file_path)
    record_last_profile(file_path)
    return file_path


def load_config(config_path):
    if not os.path.exists(config_path):
        raise FileNotFoundError(f"Configuration file not found: {config_path}")
    with open(config_path, "r", encoding="utf-8") as f:
        profile = yaml.safe_load(f)
    if not isinstance(profile, dict):
        raise ValueError(f"Configuration file must contain a YAML mapping: {config_path}")
    return profile
