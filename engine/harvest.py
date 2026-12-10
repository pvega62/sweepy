"""Harvest ATS tenant slugs from discovered posting URLs.

Every sweep touches dozens of employer URLs from JobSpy, Built In, or direct
boards. When a posting link names an ATS tenant (for example
``https://jobs.ashbyhq.com/clickhouse/...``), :func:`harvest_from_jobs`
records that slug in ``data/sources/<platform>_harvested.txt`` — kept separate
from the curated seed files so the user-curated lists stay clean.
"""

from __future__ import annotations

import logging
import os
import re
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Tuple
from urllib.parse import urlparse

log = logging.getLogger("sweepy.engine.harvest")

_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DATA_DIR = _ROOT / "data" / "sources"

# Maps platform key -> (curated seed filename, harvested filename).
HARVEST_FILES: Dict[str, Tuple[str, str]] = {
    "greenhouse": ("greenhouse_boards.txt", "greenhouse_harvested.txt"),
    "ashby": ("ashby_orgs.txt", "ashby_harvested.txt"),
    "lever": ("lever_companies.txt", "lever_harvested.txt"),
    "workable": ("workable_slugs.txt", "workable_harvested.txt"),
    "smartrecruiters": ("smartrecruiters_slugs.txt", "smartrecruiters_harvested.txt"),
    "rippling": ("", "rippling_harvested.txt"),
    "recruitee": ("", "recruitee_harvested.txt"),
    "personio": ("", "personio_harvested.txt"),
}

_RESERVED_SEGMENTS = {
    "api",
    "apply",
    "accounts",
    "board",
    "boards",
    "careers",
    "companies",
    "embed",
    "j",
    "job",
    "jobs",
    "o",
    "posting",
    "postings",
    "search",
    "v0",
    "v1",
    "widget",
}

_VALID_SLUG_RE = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9._-]{1,80}$")


def _first_segment(path: str) -> str:
    parts = [p for p in (path or "").split("/") if p]
    if not parts:
        return ""
    slug = parts[0].strip()
    if slug.lower() in _RESERVED_SEGMENTS or not _VALID_SLUG_RE.match(slug):
        return ""
    return slug


def extract_tenant(url: str) -> Optional[Tuple[str, str]]:
    """Return ``(platform, slug)`` when ``url`` names an ATS tenant, else ``None``."""
    if not url:
        return None
    try:
        parsed = urlparse(url.strip())
    except ValueError:
        return None
    host = (parsed.netloc or "").lower().split(":", 1)[0]
    path = parsed.path or ""
    if not host:
        return None

    if host in ("boards.greenhouse.io", "job-boards.greenhouse.io", "boards.eu.greenhouse.io"):
        slug = _first_segment(path)
        return ("greenhouse", slug) if slug else None

    if host == "jobs.ashbyhq.com":
        slug = _first_segment(path)
        return ("ashby", slug) if slug else None

    if host in ("jobs.lever.co", "jobs.eu.lever.co"):
        slug = _first_segment(path)
        return ("lever", slug) if slug else None

    if host == "apply.workable.com":
        slug = _first_segment(path)
        return ("workable", slug) if slug else None

    if host == "jobs.smartrecruiters.com":
        slug = _first_segment(path)
        return ("smartrecruiters", slug) if slug else None

    if host == "ats.rippling.com":
        parts = [p for p in path.split("/") if p]
        # Rippling URLs look like https://ats.rippling.com/en-US/<slug>/jobs/...
        idx = 1 if parts and re.match(r"^[a-z]{2}(-[A-Z]{2})?$", parts[0]) else 0
        if idx < len(parts):
            slug = parts[idx].strip()
            if slug.lower() not in _RESERVED_SEGMENTS and _VALID_SLUG_RE.match(slug):
                return ("rippling", slug)
        return None

    if host.endswith(".recruitee.com"):
        sub = host[: -len(".recruitee.com")]
        if sub and sub not in ("www", "app", "api") and _VALID_SLUG_RE.match(sub):
            return ("recruitee", sub)
        return None

    for suffix in (".jobs.personio.de", ".jobs.personio.com"):
        if host.endswith(suffix):
            sub = host[: -len(suffix)]
            if sub and sub not in ("www", "api") and _VALID_SLUG_RE.match(sub):
                return ("personio", sub)
            return None

    return None


def _read_lines(path: Path) -> List[str]:
    if not path.exists():
        return []
    out: List[str] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        # A trailing '# note' stays out of the value, so a harvested line can
        # carry a country tag without becoming a different slug. Without this
        # the dedupe below saw 'westwing  # harvested, DE' as a new board and
        # appended a second, untagged 'westwing' on the next harvest.
        line = line.split("#", 1)[0].strip()
        if line and not line.startswith("#"):
            out.append(line)
    return out


def append_harvested(
    grouped: Dict[str, Iterable[str]],
    data_dir: Optional[Path] = None,
) -> Dict[str, int]:
    """Append new unique slugs per platform into ``<platform>_harvested.txt``."""
    root = Path(data_dir) if data_dir is not None else DEFAULT_DATA_DIR
    root.mkdir(parents=True, exist_ok=True)
    added_counts: Dict[str, int] = {}

    for platform, raw_slugs in grouped.items():
        spec = HARVEST_FILES.get(platform)
        if not spec:
            continue
        curated_name, harvested_name = spec
        curated = {s.casefold() for s in _read_lines(root / curated_name)} if curated_name else set()
        harvested_path = root / harvested_name
        existing = _read_lines(harvested_path)
        seen = curated | {s.casefold() for s in existing}

        new_slugs: List[str] = []
        for slug in raw_slugs:
            clean = str(slug or "").strip()
            if not clean or clean.casefold() in seen:
                continue
            seen.add(clean.casefold())
            new_slugs.append(clean)

        if not new_slugs:
            continue

        if harvested_path.exists():
            lines = harvested_path.read_text(encoding="utf-8").splitlines()
        else:
            lines = [
                f"# Auto-harvested {platform} slugs (separate from curated seeds).",
                "# Lines starting with '#' are ignored.",
            ]
        lines.extend(new_slugs)
        tmp = harvested_path.with_suffix(".tmp.txt")
        tmp.write_text("\n".join(lines) + "\n", encoding="utf-8")
        os.replace(tmp, harvested_path)
        added_counts[platform] = len(new_slugs)

    return added_counts


def harvest_from_jobs(
    jobs: Iterable[dict],
    data_dir: Optional[Path] = None,
    *,
    anchor_map: Optional[Dict[str, Iterable[str]]] = None,
) -> Dict[str, int]:
    """Extract ATS tenants from job URLs, direct apply links, and page anchors.

    ``anchor_map`` maps a posting URL to the employer ATS links that posting's
    page pointed at. Those are the surest tenant signal available, because the
    aggregator page names the employer's own board rather than a copy.
    """
    grouped: Dict[str, List[str]] = {}
    anchors = anchor_map or {}
    for job in jobs or []:
        if not isinstance(job, dict):
            continue
        for field in ("url", "job_url", "apply_url", "job_url_direct"):
            found = extract_tenant(str(job.get(field) or ""))
            if found:
                platform, slug = found
                grouped.setdefault(platform, []).append(slug)
        for link in anchors.get(str(job.get("url") or ""), ()):  # type: ignore[union-attr]
            found = extract_tenant(str(link or ""))
            if found:
                platform, slug = found
                grouped.setdefault(platform, []).append(slug)
    if not grouped:
        return {}
    added = append_harvested(grouped, data_dir=data_dir)
    if added:
        log.info("Harvested new ATS slugs: %s", ", ".join(f"{k}=+{v}" for k, v in sorted(added.items())))
    return added

