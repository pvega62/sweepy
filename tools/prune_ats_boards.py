"""Validate seed ATS slugs and prune the ones that stopped answering.

Probes every platform's public board endpoint and sorts each slug into one of
five states:

``live``     the endpoint answered and returned at least one posting
``empty``    the endpoint answered and returned zero postings
``dead``     the endpoint returned 404 or 410
``moved``    the endpoint redirected somewhere else
``unknown``  timeout, 5xx, or a network error

Only ``dead`` and ``moved`` are pruned. A timeout must never cost a working
board, and an empty board may simply be between hiring rounds.

The tool writes ``<name>.pruned.txt`` beside each seed file and leaves the
original untouched, so you can diff before committing.

Usage:
    python tools/prune_ats_boards.py
    python tools/prune_ats_boards.py --platforms greenhouse,lever
    python tools/prune_ats_boards.py --include-harvested --write
    python tools/prune_ats_boards.py --json report.json
"""

from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

_REPO_ROOT = Path(__file__).resolve().parent.parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from engine.sources import DATA_DIR  # noqa: E402
from tools.resolve_boards import DEFAULT_TIMEOUT, DEFAULT_WORKERS, PROBES, USER_AGENT  # noqa: E402

SEED_FILES: Dict[str, str] = {
    "greenhouse": "greenhouse_boards.txt",
    "ashby": "ashby_orgs.txt",
    "lever": "lever_companies.txt",
    "workable": "workable_slugs.txt",
    "smartrecruiters": "smartrecruiters_slugs.txt",
}

PRUNE_STATES = ("dead", "moved")


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """Surface a redirect as an HTTPError so the probe can report the move."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):  # noqa: D102
        return None


def _fetch(url: str, timeout: float) -> bytes:
    opener = urllib.request.build_opener(_NoRedirect)
    request = urllib.request.Request(
        url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"}
    )
    with opener.open(request, timeout=timeout) as response:
        return response.read()


def _posting_count(kind: str, body: bytes) -> int:
    """Count the postings in a board payload, treating odd shapes as alive."""
    try:
        payload = json.loads(body.decode("utf-8", "replace") or "null")
    except Exception:  # noqa: BLE001 - a non-JSON 200 still means the board answers
        return 1
    if isinstance(payload, list):
        return len(payload)
    if isinstance(payload, dict):
        for key in ("jobs", "content", "results", "postings"):
            value = payload.get(key)
            if isinstance(value, list):
                return len(value)
    return 1


def probe(kind: str, slug: str, timeout: float = DEFAULT_TIMEOUT) -> dict:
    """Probe one board and classify it. Never raises."""
    url = PROBES[kind].format(s=slug)
    try:
        body = _fetch(url, timeout)
    except urllib.error.HTTPError as exc:
        code = int(exc.code)
        if 300 <= code < 400:
            headers = exc.headers or {}
            location = headers.get("Location") if hasattr(headers, "get") else ""
            return {"slug": slug, "status": code, "state": "moved", "detail": location or ""}
        if code in (404, 410):
            return {"slug": slug, "status": code, "state": "dead", "detail": f"HTTP {code}"}
        return {"slug": slug, "status": code, "state": "unknown", "detail": f"HTTP {code}"}
    except Exception as exc:  # noqa: BLE001 - a probe failure must not stop the sweep
        detail = str(exc)[:120] or exc.__class__.__name__
        return {"slug": slug, "status": 0, "state": "unknown", "detail": detail}

    count = _posting_count(kind, body)
    if count == 0:
        return {"slug": slug, "status": 200, "state": "empty", "detail": "no postings"}
    return {"slug": slug, "status": 200, "state": "live", "detail": f"{count} postings"}


def read_slugs(path: Path) -> List[str]:
    """Return the slugs in a seed file, ignoring blanks and ``#`` comments."""
    if not path.exists():
        return []
    out: List[str] = []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        slug = line.split("#", 1)[0].strip()
        if slug:
            out.append(slug)
    return out


def prune_lines(lines: Sequence[str], drop: Iterable[str]) -> Tuple[List[str], List[str]]:
    """Drop lines whose slug is in ``drop``; keep comments and blank lines."""
    dropped = {slug.strip() for slug in drop}
    kept: List[str] = []
    removed: List[str] = []
    for line in lines:
        slug = line.split("#", 1)[0].strip()
        if slug and slug in dropped:
            removed.append(slug)
            continue
        kept.append(line)
    while kept and not kept[-1].strip():
        kept.pop()
    return kept, removed


def _pruned_path(path: Path) -> Path:
    return path.with_suffix(".pruned.txt")


def prune(
    *,
    platforms: Optional[Sequence[str]] = None,
    data_dir: Optional[Path] = None,
    include_harvested: bool = False,
    write: bool = False,
    in_place: bool = False,
    workers: int = DEFAULT_WORKERS,
    timeout: float = DEFAULT_TIMEOUT,
    drop_empty: bool = False,
    emit=print,
) -> dict:
    """Probe the seed lists, report the states, and write the pruned result.

    By default the tool writes ``<name>.pruned.txt`` and leaves the seed alone, so
    a diff is reviewable. ``in_place`` overwrites the seed file itself, which is
    what a scheduled cleanup wants.
    """
    base = Path(data_dir) if data_dir is not None else Path(DATA_DIR)
    names = list(platforms or SEED_FILES.keys())
    unknown_names = [name for name in names if name not in SEED_FILES]
    if unknown_names:
        raise ValueError(f"Unknown platform(s): {', '.join(unknown_names)}")

    jobs: List[Tuple[str, str, Path]] = []
    for name in names:
        files = [base / SEED_FILES[name]]
        if include_harvested:
            files.append(base / f"{name}_harvested.txt")
        for path in files:
            for slug in read_slugs(path):
                jobs.append((name, slug, path))

    results: Dict[Tuple[str, str, Path], dict] = {}
    with ThreadPoolExecutor(max_workers=max(1, int(workers))) as executor:
        futures = {
            executor.submit(probe, name, slug, timeout): (name, slug, path)
            for name, slug, path in jobs
        }
        for index, future in enumerate(as_completed(futures)):
            key = futures[future]
            results[key] = future.result()
            if index + 1 < len(jobs):
                time.sleep(0.02)

    report: dict = {"platforms": {}, "written": []}
    by_file: Dict[Path, List[str]] = {}
    for (name, slug, path), result in results.items():
        bucket = report["platforms"].setdefault(
            name, {"live": [], "empty": [], "dead": [], "moved": [], "unknown": []}
        )
        bucket[result["state"]].append({"slug": slug, "detail": result["detail"]})
        drop_states = list(PRUNE_STATES) + (["empty"] if drop_empty else [])
        if result["state"] in drop_states:
            by_file.setdefault(path, []).append(slug)

    for path, drop in by_file.items():
        original = path.read_text(encoding="utf-8", errors="replace").splitlines()
        kept, removed = prune_lines(original, drop)
        target = path if in_place else _pruned_path(path)
        report["written"].append({"source": str(path), "target": str(target), "removed": removed})
        if write:
            target.write_text("\n".join(kept) + "\n", encoding="utf-8")

    _print_report(report, write=write, emit=emit)
    return report


def _print_report(report: dict, *, write: bool, emit=print) -> None:
    for name, buckets in report["platforms"].items():
        total = sum(len(items) for items in buckets.values())
        emit(
            f"{name}: {total} probed, {len(buckets['live'])} live, "
            f"{len(buckets['empty'])} empty, {len(buckets['dead'])} dead, "
            f"{len(buckets['moved'])} moved, {len(buckets['unknown'])} unknown"
        )
        for state in ("dead", "moved", "unknown"):
            for item in buckets[state]:
                emit(f"  {state}: {name}:{item['slug']}  {item['detail']}")
    if not report["written"]:
        emit("Nothing to prune.")
        return
    for entry in report["written"]:
        verb = "wrote" if write else "would write"
        emit(f"{verb} {entry['target']} ({len(entry['removed'])} removed)")
    if not write:
        emit("Dry run. Re-run with --write to save the pruned lists.")


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--platforms",
        default="",
        help=f"Comma-separated subset of: {', '.join(SEED_FILES)} (default: all)",
    )
    parser.add_argument("--data-dir", default=None, help="Directory holding the seed files")
    parser.add_argument(
        "--include-harvested", action="store_true", help="Also probe <platform>_harvested.txt"
    )
    parser.add_argument("--write", action="store_true", help="Save the pruned lists")
    parser.add_argument(
        "--in-place",
        action="store_true",
        help="Overwrite the seed file instead of writing <name>.pruned.txt",
    )
    parser.add_argument("--workers", type=int, default=DEFAULT_WORKERS)
    parser.add_argument("--timeout", type=float, default=DEFAULT_TIMEOUT)
    parser.add_argument(
        "--drop-empty", action="store_true", help="Also prune boards that answered with zero postings"
    )
    parser.add_argument("--json", default="", help="Write the full report to this path")
    args = parser.parse_args(argv)

    platforms = [p.strip() for p in args.platforms.split(",") if p.strip()]
    report = prune(
        platforms=platforms or None,
        data_dir=Path(args.data_dir) if args.data_dir else None,
        include_harvested=args.include_harvested,
        write=args.write,
        in_place=args.in_place,
        workers=args.workers,
        timeout=args.timeout,
        drop_empty=args.drop_empty,
    )
    if args.json:
        Path(args.json).write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(f"Report written to {args.json}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


