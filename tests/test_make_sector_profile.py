"""Tests for the sector profile generator."""

from __future__ import annotations

import pytest
import yaml

from engine import sectors
from tools import make_sector_profile as gen


def _resolver(rows):
    """A stand-in for ``resolve_companies`` that answers a fixed set of rows."""

    def resolve(names, platforms, *, workers=8, timeout=10.0):
        found = []
        for name in names:
            for row in rows:
                if row["company"].casefold() == str(name).casefold() and row["platform"] in platforms:
                    found.append(row)
                    break
        return found

    return resolve


def _confirmed(**overrides):
    row = {"company": "Acme", "platform": "greenhouse", "slug": "acme", "count": 12}
    row.update(overrides)
    return row


# ---------------------------------------------------------------------------
# Board verification
# ---------------------------------------------------------------------------


def test_a_board_with_postings_is_kept():
    confirmed, unverified = gen.verified_boards(["Acme"], resolver=_resolver([_confirmed()]))
    assert [row["slug"] for row in confirmed] == ["acme"]
    assert unverified == []


def test_an_empty_board_is_dropped_and_the_company_is_named():
    confirmed, unverified = gen.verified_boards(
        ["Acme"], resolver=_resolver([_confirmed(count=0)])
    )
    assert confirmed == []
    assert unverified == ["Acme"]


def test_a_company_with_no_board_is_named_not_guessed():
    confirmed, unverified = gen.verified_boards(["Nowhere Inc"], resolver=_resolver([]))
    assert confirmed == []
    assert unverified == ["Nowhere Inc"]


def test_a_board_from_an_unrequested_platform_is_ignored():
    rows = [_confirmed(platform="lever", slug="acme-lever")]
    confirmed, _unverified = gen.verified_boards(
        ["Acme"], ["greenhouse"], resolver=_resolver(rows)
    )
    assert confirmed == []


def test_boards_group_under_the_list_key_each_source_reads():
    rows = [
        _confirmed(platform="greenhouse", slug="alpha"),
        _confirmed(platform="greenhouse", slug="beta"),
        _confirmed(platform="lever", slug="gamma"),
    ]
    grouped = gen.boards_by_platform(rows)
    assert grouped["greenhouse"] == ["alpha", "beta"]
    assert grouped["lever"] == ["gamma"]


def test_no_companies_means_no_probe():
    confirmed, unverified = gen.verified_boards([], resolver=_resolver([_confirmed()]))
    assert confirmed == [] and unverified == []


# ---------------------------------------------------------------------------
# Rendering
# ---------------------------------------------------------------------------


def _profile(verified=()):
    return gen.build_profile(
        sector_codes=["53"],
        name="Warehouse Operations",
        location="New York, NY",
        zip_code="11101",
        radius_miles=25,
        min_salary=55000,
        verified=list(verified),
    )


def test_rendered_profile_parses_and_carries_the_sector():
    data = yaml.safe_load(gen.render(_profile(), today="2026-12-01"))
    assert data["name"] == "Warehouse Operations"
    assert data["search"]["sectors"] == ["53"]
    assert data["search"]["zip"] == "11101"
    assert data["search"]["radius_miles"] == 25
    assert data["search"]["min_salary"] == 55000


def test_rendered_profile_lists_the_sector_credentials_as_skills():
    data = yaml.safe_load(gen.render(_profile()))
    assert "CDL-A" in data["resume"]["must_have_skills"]
    assert data["resume"]["path"] == ""


def test_rendered_profile_disables_every_platform_without_a_verified_board():
    data = yaml.safe_load(gen.render(_profile()))
    for platform in gen.BOARD_KEYS:
        assert data["sources"][platform]["enabled"] is False


def test_a_verified_board_lands_under_its_own_key():
    rows = [_confirmed(platform="greenhouse", slug="acme"), _confirmed(platform="ashby", slug="acme-ash")]
    data = yaml.safe_load(gen.render(_profile(rows)))
    assert data["sources"]["greenhouse"]["boards"] == ["acme"]
    assert data["sources"]["ashby"]["orgs"] == ["acme-ash"]
    assert data["sources"]["lever"]["enabled"] is False


def test_the_header_names_the_counts_and_the_verification():
    rows = [_confirmed(platform="greenhouse", slug="acme")]
    text = gen.render(_profile(rows), today="2026-12-01")
    assert "7 titles become requests" in text
    assert "Verified employer boards: greenhouse 1" in text


def test_the_header_explains_the_exclusion_count():
    text = gen.render(_profile())
    assert "10 titles are excluded after matching" in text


def test_shifts_are_offered_as_a_commented_line():
    text = gen.render(_profile())
    assert "# shifts: [1st shift, 2nd shift" in text


def test_render_quotes_a_name_with_a_colon():
    profile = gen.build_profile(
        sector_codes=["53"],
        name="Warehouse: Night Shift",
        location="Newark, NJ",
    )
    data = yaml.safe_load(gen.render(profile))
    assert data["name"] == "Warehouse: Night Shift"


# ---------------------------------------------------------------------------
# Verify pass
# ---------------------------------------------------------------------------


def test_sources_config_enables_only_the_verified_platforms():
    rows = [_confirmed(platform="greenhouse", slug="acme")]
    config = gen.sources_config(_profile(rows))
    assert config["greenhouse"] == {"enabled": True, "boards": ["acme"]}
    assert config["lever"]["enabled"] is False
    assert config["jobspy"]["linkedin"] is True


def test_verify_skips_when_no_board_was_verified():
    result = gen.verify_profile(_profile())
    assert result["read"] == 0
    assert "JobSpy only" in result["note"]


def test_verify_reports_postings_and_employers():
    seen = {}

    def fake_discover(sources, **kwargs):
        seen.update(sources)
        jobs = [
            {"title": "Warehouse Supervisor", "company": "Acme"},
            {"title": "Warehouse Manager", "company": "Beta"},
        ]
        return jobs, {"Greenhouse": 2}

    rows = [_confirmed(platform="greenhouse", slug="acme")]
    result = gen.verify_profile(_profile(rows), discover=fake_discover)
    assert result["read"] == 2
    assert result["employers"] == ["Acme", "Beta"]
    assert result["leaked"] == []
    assert seen["greenhouse"]["boards"] == ["acme"]


def test_verify_flags_an_excluded_title_that_reached_the_result():
    def fake_discover(sources, **kwargs):
        return [{"title": "Product Manager", "company": "Acme"}], {}

    rows = [_confirmed(platform="greenhouse", slug="acme")]
    result = gen.verify_profile(_profile(rows), discover=fake_discover)
    assert result["leaked"] == ["Product Manager"]


# ---------------------------------------------------------------------------
# Command line
# ---------------------------------------------------------------------------


def test_unknown_sector_code_fails_before_writing(tmp_path, capsys):
    target = tmp_path / "nope.yaml"
    code = gen.main(["--sector", "99", "--out", str(target)])
    assert code == 2
    assert not target.exists()
    assert "Choose one of" in capsys.readouterr().err


def test_unknown_platform_fails_with_the_list(capsys):
    code = gen.main(["--sector", "53", "--platforms", "taleo"])
    assert code == 2
    assert "greenhouse" in capsys.readouterr().err


def test_out_writes_a_loadable_profile(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(gen, "verified_boards", lambda *a, **k: ([], []))
    target = tmp_path / "warehouse.yaml"
    code = gen.main(
        ["--sector", "53", "--name", "Warehouse", "--location", "New York, NY", "--out", str(target)]
    )
    assert code == 0
    data = yaml.safe_load(target.read_text(encoding="utf-8"))
    assert data["search"]["sectors"] == ["53"]
    assert "Wrote" in capsys.readouterr().out


def test_without_out_the_profile_goes_to_stdout(monkeypatch, capsys):
    monkeypatch.setattr(gen, "verified_boards", lambda *a, **k: ([], []))
    code = gen.main(["--sector", "53", "--location", "New York, NY"])
    assert code == 0
    out = capsys.readouterr().out
    assert out.startswith("#") or "name:" in out
    assert yaml.safe_load(out)["name"] == "Transportation and Material Moving"


def test_verify_failure_returns_one(monkeypatch, capsys):
    monkeypatch.setattr(gen, "verified_boards", lambda *a, **k: ([_confirmed()], []))
    monkeypatch.setattr(
        gen,
        "verify_profile",
        lambda *a, **k: {
            "read": 1,
            "leaked": ["Project Manager"],
            "employers": ["Acme"],
            "counts": {},
            "boards": 1,
            "note": "",
        },
    )
    code = gen.main(["--sector", "53", "--verify"])
    assert code == 1
    assert "FAIL" in capsys.readouterr().err


def test_missing_platform_msg_names_every_supported_platform(capsys):
    gen.main(["--sector", "53", "--platforms", "bamboo"])
    err = capsys.readouterr().err
    for platform in gen.BOARD_KEYS:
        assert platform in err


def test_sector_catalog_reports_the_same_exclusion_count_the_render_uses():
    plan = sectors.resolve(["53"])
    text = gen.render(_profile())
    assert f"{len(plan['exclude_titles'])} titles are excluded after matching" in text


# ---------------------------------------------------------------------------
# Workday boards
# ---------------------------------------------------------------------------


def test_a_verified_workday_board_lands_in_its_own_block():
    profile = gen.build_profile(
        sector_codes=["41"],
        name="Retail",
        location="New York, NY",
        workday=["target.wd5/External"],
    )
    data = yaml.safe_load(gen.render(profile))
    assert data["sources"]["workday"]["boards"] == ["target.wd5/External"]
    assert data["sources"]["workday"]["pages"] == 3
    assert data["sources"]["workday"]["max_details"] == 15


def test_a_malformed_workday_board_is_refused():
    with pytest.raises(ValueError) as excinfo:
        gen.verified_workday(["target.wd5"])
    assert "probe_workday" in str(excinfo.value)


def test_duplicate_workday_boards_collapse():
    assert gen.verified_workday(["a.wd1/External", "a.wd1/External"]) == ["a.wd1/External"]


def test_a_bad_workday_board_exits_two(monkeypatch, capsys):
    monkeypatch.setattr(gen, "verified_boards", lambda *a, **k: ([], []))
    code = gen.main(["--sector", "41", "--workday", "target.wd5"])
    assert code == 2
    assert "tenant.wdN/Site" in capsys.readouterr().err


def test_the_workday_block_satisfies_the_verify_guard(monkeypatch):
    profile = gen.build_profile(
        sector_codes=["41"],
        name="Retail",
        location="New York, NY",
        workday=["target.wd5/External"],
    )
    seen = {}

    def fake_discover(sources, **kwargs):
        seen.update(sources)
        return [{"title": "Store Manager", "company": "Target"}], {"Workday": 1}

    result = gen.verify_profile(profile, discover=fake_discover)
    assert result["boards"] == 1
    assert result["read"] == 1
    assert seen["workday"]["boards"] == ["target.wd5/External"]
