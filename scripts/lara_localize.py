#!/usr/bin/env python3
"""Translate the sections a localized Sweepy README is missing, through Lara.

DeepL patches the Docusaurus pages; this handles the six standalone
``readme/README.<locale>.md`` files, which need whole sections that the English
README gained in 4.2 and the translations never did.

Two rules shape it, both learned from the DeepL pass:

* a fenced block is never sent. The sample card, the YAML snippets, and the
  console transcript are literal, and a translated ``Comp & Benefits:`` inside a
  ```text block is an example a reader cannot compare against their own report;
* an inline code span is never sent either. Splitting on backticks and joining
  afterwards keeps `--discover-boards` a flag instead of a translated phrase.

A content cache keyed by ``sha256(target + text)`` means a re-run after a quota
refusal spends nothing on what already arrived, and ``--dry-run`` prints the
character bill without calling the API at all: Lara's free plan is 10,000
characters a month, shared with language identification, so the bill is worth
seeing before the first request.

Usage::

    python scripts/lara_localize.py --dry-run
    python scripts/lara_localize.py --locale es
    python scripts/lara_localize.py
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from pathlib import Path

README = Path(__file__).resolve().parent.parent
CACHE_PATH = README / "readme" / ".lara_cache.json"
# Bump when the segmenting scheme changes: a cache written under an older scheme
# holds text that travelled differently, so it cannot be reused.
CACHE_VERSION = "1"

# Lara addresses a locale, not a bare language: es is es-ES, not es.
TARGET = {
    "ar": "ar-SA",
    "es": "es-ES",
    "fr": "fr-FR",
    "hi": "hi-IN",
    "ja": "ja-JP",
    "zh": "zh-CN",
}
SOURCE = "en-US"

CODE = re.compile(r"(`[^`\n]*`|\[[^\]\n]*\]\([^)\s]+\))")
FENCE = "```"

# Sections the English README carries. Every locale inserts them the same way:
# before the heading named by ``before``, with the anchor the other headings use.
SECTIONS = (
    {
        "heading": "### Paid in the currency you think in",
        "anchor": "paid-in-the-currency-you-think-in",
        "before": "outside-the-united-states",
    },
    {
        "heading": "### Searching board hosts with your own API key",
        "anchor": "searching-board-hosts-with-your-own-api-key",
        "before": "outside-the-united-states",
    },
    {
        "heading": "### Check changes before pushing",
        "anchor": "check-changes-before-pushing",
        "before": "what-you-get",
        # Only the three locales that never had this section, and only when asked
        # for: it is developer setup, not a reader-facing feature.
        "locales": ("hi", "ja", "zh"),
        "optional": True,
    },
)


def _credentials() -> tuple[str, str]:
    for id_name, secret_name in (
        ("X_LARA_ACCESS_KEY_ID", "X_LARA_ACCESS_KEY_SECRET"),
        ("LARA_ACCESS_KEY_ID", "LARA_ACCESS_KEY_SECRET"),
    ):
        key_id = os.environ.get(id_name, "").strip()
        secret = os.environ.get(secret_name, "").strip()
        if key_id and secret:
            return key_id, secret
    path = Path.home() / ".env"
    if path.exists():
        values: dict[str, str] = {}
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            if line.strip().startswith("#") or "=" not in line:
                continue
            name, value = line.split("=", 1)
            values[name.strip()] = value.strip().strip('"').strip("'")
        for id_name, secret_name in (
            ("X_LARA_ACCESS_KEY_ID", "X_LARA_ACCESS_KEY_SECRET"),
            ("LARA_ACCESS_KEY_ID", "LARA_ACCESS_KEY_SECRET"),
        ):
            if values.get(id_name) and values.get(secret_name):
                return values[id_name], values[secret_name]
    sys.exit("Set X_LARA_ACCESS_KEY_ID and X_LARA_ACCESS_KEY_SECRET, then re-run.")


def segments(text: str) -> list[tuple[bool, str]]:
    """Split a line into (is_code, text) pieces, so code never reaches Lara."""
    pieces: list[tuple[bool, str]] = []
    last = 0
    for match in CODE.finditer(text):
        if match.start() > last:
            pieces.append((False, text[last : match.start()]))
        pieces.append((True, match.group(0)))
        last = match.end()
    if last < len(text):
        pieces.append((False, text[last:]))
    return pieces or [(False, text)]


class QuotaStop(RuntimeError):
    """Lara refused a batch, so the run stops and keeps what it already has."""


class Lara:
    """A thin batch wrapper with a content cache and a character counter."""

    def __init__(self, target: str, dry_run: bool) -> None:
        self.target = target
        self.dry_run = dry_run
        self.cache: dict[str, str] = {}
        if CACHE_PATH.exists():
            try:
                self.cache = json.loads(CACHE_PATH.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                self.cache = {}
        self.billed = 0
        self.translator = None
        if not dry_run:
            from lara_sdk import AccessKey, Translator

            key_id, secret = _credentials()
            self.translator = Translator(AccessKey(key_id, secret))

    def _key(self, text: str) -> str:
        return hashlib.sha256(
            f"{CACHE_VERSION}\x00{self.target}\x00{text}".encode("utf-8")
        ).hexdigest()

    def translate(self, texts: list[str]) -> list[str]:
        wanted: list[str] = []
        for text in texts:
            if text.strip() and self._key(text) not in self.cache and text not in wanted:
                wanted.append(text)
        if wanted and not self.dry_run:
            for start in range(0, len(wanted), 50):
                self._batch(wanted[start : start + 50])
        return [self.cache.get(self._key(t), t) for t in texts]

    def _batch(self, chunk: list[str]) -> None:
        """Send one batch, and stop the whole run cleanly if the quota runs out.

        Lara's free allowance is small and shared, so a run is expected to be
        interrupted. Everything that arrived is cached before the exception
        leaves, which makes the next run resume instead of repeating.
        """
        try:
            # No use_cache: Lara's server-side memory is a paid feature and answers
            # 403 on the free plan. The local cache below is what makes a re-run cheap.
            result = self.translator.translate(chunk, source=SOURCE, target=self.target)
        except Exception as exc:  # noqa: BLE001 - a refusal must save, not traceback
            self.save()
            raise QuotaStop(str(exc)) from exc
        for source, output in zip(chunk, result.translation):
            self.cache[self._key(source)] = output
        self.billed += sum(len(text) for text in chunk)

    def save(self) -> None:
        if self.dry_run:
            return
        CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
        CACHE_PATH.write_text(json.dumps(self.cache, ensure_ascii=False, indent=1), encoding="utf-8")


def translate_block(engine: Lara, lines: list[str]) -> list[str]:
    """Translate a section's prose, copying fenced blocks and code spans verbatim."""
    out: list[str] = []
    in_fence = False
    prose_index: list[int] = []
    prose_text: list[str] = []
    plan: list[list[tuple[bool, str]] | None] = []

    for line in lines:
        if line.lstrip().startswith(FENCE):
            in_fence = not in_fence
            out.append(line)
            plan.append(None)
            continue
        if in_fence or not line.strip():
            out.append(line)
            plan.append(None)
            continue
        pieces = segments(line)
        plan.append(pieces)
        for is_code, piece in pieces:
            if not is_code and piece.strip():
                prose_index.append(len(prose_text))
                prose_text.append(piece)
        out.append(line)

    translated = iter(engine.translate(prose_text))
    rebuilt: list[str] = []
    cursor = 0
    for line, pieces in zip(out, plan):
        if pieces is None:
            rebuilt.append(line)
            continue
        parts: list[str] = []
        for is_code, piece in pieces:
            if is_code or not piece.strip():
                parts.append(piece)
            else:
                cursor += 1
                parts.append(next(translated))
        rebuilt.append("".join(parts))
    return rebuilt


def english_section(heading: str) -> list[str]:
    """The heading and body of one section, up to the next heading of equal rank."""
    lines = (README / "README.md").read_text(encoding="utf-8").splitlines()
    start = next(i for i, line in enumerate(lines) if line.startswith(heading))
    depth = len(heading.split(" ")[0])
    end = len(lines)
    for index in range(start + 1, len(lines)):
        match = re.match(r"^(#{2,4}) ", lines[index])
        if match and len(match.group(1)) <= depth:
            end = index
            break
    return lines[start:end]


def insert(localized: Path, section: dict, block: list[str]) -> bool:
    """Splice a translated section in before its anchor heading."""
    lines = localized.read_text(encoding="utf-8").splitlines()
    if any(f'name="{section["anchor"]}"' in line for line in lines):
        return False
    marker = next(i for i, line in enumerate(lines) if f'name="{section["before"]}"' in line)
    lines[marker:marker] = block + [""]
    localized.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    return True


def heading_line(engine: Lara, section: dict) -> str:
    """The heading, translated, carrying the anchor every other heading uses."""
    depth, title = section["heading"].split(" ", 1)
    translated = engine.translate([title])[0]
    return f'{"#" * len(depth)} <a name="{section["anchor"]}"></a>{translated.strip()}'


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--locale", action="append", choices=sorted(TARGET))
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--page", action="append", help="restrict to one section anchor")
    parser.add_argument("--include-dev", action="store_true",
                        help="also translate the developer setup section")
    args = parser.parse_args()

    locales = args.locale or sorted(TARGET)
    sections = [
        s for s in SECTIONS
        if (args.include_dev or not s.get("optional"))
        and (not args.page or s["anchor"] in args.page)
    ]
    total = 0
    stopped = ""

    for locale in locales:
        engine = Lara(TARGET[locale], args.dry_run)
        for section in sections:
            if section.get("locales") and locale not in section["locales"]:
                continue
            body = english_section(section["heading"])
            path = README / "readme" / f"README.{locale}.md"
            if not args.dry_run and f'name="{section["anchor"]}"' in path.read_text(encoding="utf-8"):
                print(f"{locale} {section['anchor']}: already present")
                continue
            try:
                block = [heading_line(engine, section)] + translate_block(engine, body[1:])
            except QuotaStop as exc:
                stopped = str(exc)
                engine.save()
                break
            if args.dry_run:
                chars = sum(len(piece) for line in body for is_code, piece in segments(line) if not is_code)
                total += chars
                print(f"{locale} {section['anchor']}: ~{chars} chars")
                continue
            print(f"{locale} {section['anchor']}: {'inserted' if insert(path, section, block) else 'already present'}")
        if stopped:
            print(f"  {locale}: stopped after {engine.billed} char(s) billed")
            break
        if not args.dry_run:
            print(f"  {locale}: {engine.billed} char(s) billed in this run")

    if args.dry_run:
        print(f"\nTotal to send: ~{total:,} characters")
    elif stopped:
        if "quota" in stopped.lower():
            print("\nLara's monthly character allowance is spent, so nothing more can be sent.")
            print("The allowance resets monthly; a Pro key or a different provider clears it sooner.")
        else:
            print(f"\nLara refused a batch: {stopped}")
        print("Everything that arrived is cached, so the next run resumes where this one stopped.")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
