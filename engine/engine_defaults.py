"""Shared engine defaults.

Kept free of imports from :mod:`engine.adapters` so adapters and the config
resolver can both read these values without a circular import.
"""

from __future__ import annotations

DEFAULT_JOBSPY_SITES = ["linkedin", "indeed", "glassdoor", "zip_recruiter"]
DEFAULT_HIREHUNT_SOURCES = ["linkedin", "indeed", "naukri", "internshala", "shine"]
DEFAULT_JOBDROP_SITES = ["linkedin", "indeed", "google", "glassdoor"]
DEFAULT_OPENROLES_ATS = ["greenhouse", "lever", "ashby", "workday"]
DEFAULT_SEED_LISTS_ENABLED = False
DEFAULT_USER_AGENT = None

# The free keyless feeds ship off. Measured 2026-12-01: a full sweep of all six
# returned 542 postings and none matched a technical-writer or warehouse title.
# A profile turns them on by naming the feeds it wants.
DEFAULT_FREE_API_PROVIDERS = []

# Keyed aggregators (Adzuna, Jooble, USAJobs, Findwork) stay off too. Each one
# reads its key from an environment variable, never from a profile, so a shared
# profile never carries a secret. No key set means the engine never starts.
DEFAULT_KEYED_API_PROVIDERS = []

DEFAULT_CACHE = {"enabled": True, "ttl_seconds": 3600, "path": None}
DEFAULT_HISTORY = {
    "enabled": True,
    "retention_days": 4,
    "match": "url+role",
    "path": None,
}
DEFAULT_ORCHESTRATOR = {
    "timeout_per_source_seconds": 180,
    "circuit_breaker": {"failure_threshold": 5, "cooldown_seconds": 30},
}

# No paid engine belongs in this list. Apify used to sit at the end and only
# read LinkedIn, which JobSpy already reads without a key or an account.
ENGINE_ORDER = ["jobspy", "ats", "free_api", "keyed_api", "hirehunt", "openroles", "jobdrop"]
NATIVE_SOURCES = (
    "greenhouse",
    "ashby",
    "lever",
    "workable",
    "smartrecruiters",
    "recruitee",
    "personio",
    "rippling",
    "workday",
)


def jobspy_sites(config) -> list:
    """Accept both the legacy board booleans and the newer ``sites`` list."""
    cfg = config or {}
    if cfg.get("sites"):
        return [str(site).strip().lower() for site in cfg["sites"] if str(site).strip()]
    return [site for site in DEFAULT_JOBSPY_SITES if cfg.get(site, True)]
