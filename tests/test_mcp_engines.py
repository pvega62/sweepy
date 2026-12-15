"""The MCP reports engine evidence and applies the agent's engine judgment."""

import json

import yaml

import server
from engine.engines import BOARD_CATALOG, ENGINE_CATALOG
from engine.sources import seed_catalog


def _pdf(tmp_path, name="resume.pdf"):
    path = tmp_path / name
    path.write_bytes(b"%PDF-1.4 fake")
    return path


def _profile(tmp_path, monkeypatch, location="London, United Kingdom"):
    monkeypatch.setattr(server, "_WORKSPACE", str(tmp_path))
    data = json.loads(
        server.create_profile(
            name="Alice",
            titles=["UX Writer"],
            location=location,
            resume_path=str(_pdf(tmp_path)),
        )
    )
    assert data["status"] == "ok", data
    return data["profile_path"]


def _saved(path):
    with open(path, encoding="utf-8") as handle:
        return yaml.safe_load(handle)


def test_engine_catalog_lists_every_engine_and_board():
    data = json.loads(server.engine_catalog())

    assert data["status"] == "ok"
    assert {row["id"] for row in data["engines"]} == set(ENGINE_CATALOG)
    for row in data["engines"]:
        assert {board["id"] for board in row["boards"]} == set(
            BOARD_CATALOG.get(row["id"]) or {}
        )


def test_engine_catalog_names_every_native_ats_reader():
    data = json.loads(server.engine_catalog())
    ats = next(row for row in data["engines"] if row["id"] == "ats")

    assert {
        "Computrabajo",
        "SmartRecruiters",
        "Personio",
        "Recruitee",
        "Rippling",
        "Locale boards",
    } <= set(ats["scrapes"])


def test_engine_catalog_lists_the_locale_boards_and_their_coverage():
    data = json.loads(server.engine_catalog())
    rows = {row["id"]: row for row in data["locale_boards"]}

    assert len(rows) == 24
    assert rows["reed"]["countries"] == ["GB"]
    assert rows["nzgovt"]["countries"] == ["NZ"]
    assert rows["jobswa"]["countries"] == ["AU"]
    assert rows["jobswa"]["regions"] == ["WA"]
    # No profile is named, so nothing serves a country yet.
    assert rows["reed"]["serves_country"] is False


def test_engine_catalog_names_each_boards_market_currency_and_scope():
    data = json.loads(server.engine_catalog())
    rows = {row["id"]: row for row in data["locale_boards"]}

    assert rows["eluta"]["market"] == "Canada"
    assert rows["eluta"]["currency"] == "CAD"
    assert rows["eluta"]["search"] is True
    # Alberta's provincial board and Bandana's US-only index both declare a
    # scope narrower than the country they sit in.
    assert rows["alberta"]["regions"] == ["AB"]
    assert rows["bandana"]["countries"] == ["US"]
    assert rows["bandana"]["market"] == "United States"


def test_engine_catalog_reports_keyed_provider_country_coverage():
    data = json.loads(server.engine_catalog(location="London, United Kingdom"))
    keyed = next(row for row in data["engines"] if row["id"] == "keyed_api")
    boards = {board["id"]: board for board in keyed["boards"]}

    assert "GB" in boards["adzuna"]["countries"]
    assert boards["adzuna"]["serves_country"] is True
    assert boards["usajobs"]["countries"] == ["US"]
    assert boards["usajobs"]["serves_country"] is False
    assert boards["jooble"]["countries"] == ["ALL"]
    assert boards["jooble"]["serves_country"] is True


def test_engine_catalog_marks_the_boards_a_profile_country_reads(tmp_path, monkeypatch):
    path = _profile(tmp_path, monkeypatch, location="London, United Kingdom")

    data = json.loads(server.engine_catalog(profile_path=path))
    rows = {row["id"]: row for row in data["locale_boards"]}

    assert data["country"] == "GB"
    assert rows["reed"]["serves_country"] is True
    assert rows["reed"]["serves_place"] is True
    assert rows["mcf"]["serves_country"] is False
    assert data["profile"]["locale_boards"]["serves_country"] == ["reed"]


def test_engine_catalog_drops_a_state_board_that_serves_another_region(
    tmp_path, monkeypatch
):
    path = _profile(tmp_path, monkeypatch, location="Sydney, Australia")

    data = json.loads(server.engine_catalog(profile_path=path))
    rows = {row["id"]: row for row in data["locale_boards"]}

    assert data["country"] == "AU"
    assert rows["jobswa"]["serves_country"] is True
    assert rows["jobswa"]["serves_place"] is False
    assert rows["ethical"]["serves_place"] is True


def test_engine_catalog_reports_seed_counts_for_the_country(tmp_path, monkeypatch):
    path = _profile(tmp_path, monkeypatch, location="London, United Kingdom")

    data = json.loads(server.engine_catalog(profile_path=path))
    readers = {row["id"]: row for row in data["native_readers"]}
    untagged = {row["id"]: row for row in seed_catalog("")}
    country_seeds = {row["id"]: row for row in seed_catalog("GB")}

    assert readers["workday"]["country_filtered"] is True
    assert readers["workday"]["seeds"] == country_seeds["workday"]["seeds"]
    assert readers["workday"]["seeds"] < untagged["workday"]["seeds"]
    assert readers["greenhouse"]["seeds"] >= 7


def test_engine_catalog_reports_only_selected_boards_for_a_new_profile(
    tmp_path, monkeypatch
):
    path = _profile(tmp_path, monkeypatch)

    data = json.loads(server.engine_catalog(profile_path=path))

    assert _saved(path)["sources"]["seed_lists"]["enabled"] is False
    assert data["profile"]["boards_in_use"]["ats"] == ["locale_boards"]


def test_engine_catalog_reads_a_location_before_a_profile_exists():
    data = json.loads(server.engine_catalog(location="Sydney, Australia"))
    rows = {row["id"]: row for row in data["locale_boards"]}

    assert data["status"] == "ok"
    assert data["country"] == "AU"
    assert data["profile"] is None
    assert rows["jobswa"]["serves_place"] is False
    assert rows["ethical"]["serves_place"] is True


def test_engine_catalog_accepts_an_explicit_country():
    data = json.loads(server.engine_catalog(location="Perth", country="AU"))
    rows = {row["id"]: row for row in data["locale_boards"]}

    assert data["country"] == "AU"
    assert data["state"] == "WA"
    assert rows["jobswa"]["serves_place"] is True


def test_configure_engines_turns_on_the_locale_board_for_the_country(
    tmp_path, monkeypatch
):
    path = _profile(tmp_path, monkeypatch)

    data = json.loads(server.configure_engines(path, locale_sites=["reed"]))

    assert data["status"] == "ok", data
    assert data["locale_boards"]["enabled"] is True
    assert data["locale_boards"]["sites"] == ["reed"]
    assert "ats" in data["enabled_engines"]
    assert _saved(path)["sources"]["locale_boards"] == {
        "enabled": True,
        "sites": ["reed"],
    }


def test_configure_engines_dry_run_writes_nothing(tmp_path, monkeypatch):
    path = _profile(tmp_path, monkeypatch)
    before = open(path, "rb").read()

    data = json.loads(
        server.configure_engines(path, engines=["jobspy", "ats"], dry_run=True)
    )

    assert data["status"] == "ok", data
    assert data["dry_run"] is True
    assert data["saved"] is False
    assert "ats" in data["enabled_engines"]
    assert open(path, "rb").read() == before


def test_configure_engines_rejects_an_unknown_engine(tmp_path, monkeypatch):
    path = _profile(tmp_path, monkeypatch)

    data = json.loads(server.configure_engines(path, engines=["nope"]))

    assert data["status"] == "error"
    assert "Unknown job engine" in data["message"]


def test_configure_engines_rejects_a_board_that_serves_another_country(
    tmp_path, monkeypatch
):
    path = _profile(tmp_path, monkeypatch)

    data = json.loads(server.configure_engines(path, locale_sites=["mcf"]))

    assert data["status"] == "error"
    assert "mcf" in data["message"]
    assert "reed" in data["message"]


def test_configure_engines_needs_a_change(tmp_path, monkeypatch):
    path = _profile(tmp_path, monkeypatch)

    data = json.loads(server.configure_engines(path))

    assert data["status"] == "error"
    assert "at least one" in data["message"]


def test_configure_engines_applies_a_board_picker_choice(tmp_path, monkeypatch):
    path = _profile(tmp_path, monkeypatch)

    data = json.loads(
        server.configure_engines(
            path, boards={"ats": ["greenhouse", "locale_boards"], "jobspy": ["indeed"]}
        )
    )

    assert data["status"] == "ok", data
    assert data["enabled_engines"] == ["jobspy", "ats"]
    saved = _saved(path)
    assert saved["platforms"]["greenhouse"] is True
    assert saved["platforms"]["ashby"] is False
    assert saved["sources"]["jobspy"]["sites"] == ["indeed"]
    assert saved["sources"]["locale_boards"]["enabled"] is True


def test_create_profile_accepts_the_agents_engine_choice(tmp_path, monkeypatch):
    monkeypatch.setattr(server, "_WORKSPACE", str(tmp_path))

    data = json.loads(
        server.create_profile(
            name="Alice",
            titles=["UX Writer"],
            location="London, United Kingdom",
            resume_path=str(_pdf(tmp_path)),
            engines=["jobspy", "ats"],
            locale_sites=["reed"],
        )
    )

    assert data["status"] == "ok", data
    assert data["enabled_engines"] == ["jobspy", "ats"]
    saved = _saved(data["profile_path"])
    assert saved["sources"]["enabled"] == ["jobspy", "ats"]
    assert saved["sources"]["locale_boards"]["sites"] == ["reed"]


def test_create_profile_rejects_a_locale_board_outside_the_country(
    tmp_path, monkeypatch
):
    monkeypatch.setattr(server, "_WORKSPACE", str(tmp_path))

    data = json.loads(
        server.create_profile(
            name="Alice",
            titles=["UX Writer"],
            location="London, United Kingdom",
            resume_path=str(_pdf(tmp_path)),
            locale_sites=["mcf"],
        )
    )

    assert data["status"] == "error"
    assert "mcf" in data["message"]


def test_engine_catalog_reports_the_openroles_seed_list():
    data = json.loads(server.engine_catalog())
    row = next(row for row in data["engines"] if row["id"] == "openroles")

    assert row["preflight_errors"] == []
    assert row["needs"] == []
    seeded = row["seeded_boards"]
    assert seeded["count"] >= 40
    assert seeded["source"] == "data/sources/openroles_companies.txt"
    assert seeded["country"] == ""
    assert all(":" in board for board in seeded["sample"])


def test_engine_catalog_reports_the_openroles_boards_a_profile_requests(
    tmp_path, monkeypatch
):
    monkeypatch.setattr(server, "_WORKSPACE", str(tmp_path))
    created = json.loads(
        server.create_profile(
            name="Alice",
            titles=["UX Writer"],
            location="London, United Kingdom",
            resume_path=str(_pdf(tmp_path)),
            sources_config={
                "enabled": ["openroles"],
                "openroles": {"companies": ["figma", "greenhouse:stripe"]},
            },
        )
    )
    assert created["status"] == "ok", created

    data = json.loads(server.engine_catalog(profile_path=created["profile_path"]))

    assert data["profile"]["boards_in_use"]["openroles"] == [
        "greenhouse:figma",
        "lever:figma",
        "ashby:figma",
        "workday:figma",
        "greenhouse:stripe",
    ]


def test_create_profile_leaves_openroles_off_until_it_is_asked(tmp_path, monkeypatch):
    monkeypatch.setattr(server, "_WORKSPACE", str(tmp_path))

    data = json.loads(
        server.create_profile(
            name="Alice",
            titles=["UX Writer"],
            location="London, United Kingdom",
            resume_path=str(_pdf(tmp_path)),
        )
    )

    assert data["status"] == "ok", data
    assert "openroles" not in data["enabled_engines"]
    assert "curated seed lists" in data["engines_not_enabled"]["openroles"]


def test_create_profile_enables_routing_and_parallel_orchestrator(tmp_path, monkeypatch):
    import yaml

    monkeypatch.setattr(server, "_WORKSPACE", str(tmp_path))
    created = json.loads(
        server.create_profile(
            name="Alice",
            titles=["UX Writer"],
            location="New York, NY",
            resume_path=str(_pdf(tmp_path)),
            orchestrator_config={
                "timeout_per_source_seconds": 120,
                "parallel_engines": True,
                "engine_stagger_seconds": 1.5,
            },
        )
    )
    assert created["status"] == "ok", created
    saved = yaml.safe_load(open(created["profile_path"], encoding="utf-8"))
    assert saved["sources"]["routing"] == {"enabled": True}
    assert saved["orchestrator"]["parallel_engines"] is True
    assert saved["orchestrator"]["engine_stagger_seconds"] == 1.5


def test_sweep_payload_surfaces_refusals_and_routing():
    job = server._SweepJob(None, True, False, None)
    job.status = "completed"
    job.result = {
        "discovered_count": 10,
        "new_count": 5,
        "previously_seen_count": 0,
        "active_count": 5,
        "top_roles": [],
        "cards": [],
        "skipped_sources": [],
        "refusals": {"jobspy:linkedin": 2},
        "routing": {"enabled": True, "moved": {"jobdrop": ["linkedin"]}},
    }
    payload = json.loads(server._sweep_payload(job))
    assert payload["refusals"] == {"jobspy:linkedin": 2}
    assert payload["routing"]["enabled"] is True
    assert payload["routing"]["moved"] == {"jobdrop": ["linkedin"]}
