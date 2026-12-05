"""The MCP interview mirrors the wizard, and create_profile reaches the toolbox."""

import json
import os

import pytest
import yaml

import server
from engine.config import _INTERVIEW_TYPES, _build_steps


def _pdf(tmp_path, name="resume.pdf"):
    path = tmp_path / name
    path.write_bytes(b"%PDF-1.4 fake")
    return path


def _answers(tmp_path, **overrides):
    answers = {
        "name": "Alice",
        "titles": "UX Writer, Content Designer",
        "location": "London, United Kingdom",
        "resume_path": str(_pdf(tmp_path)),
        "min_salary": "45k",
        "platforms": {"ats": ["greenhouse", "locale_boards"], "jobspy": ["indeed"]},
        "formats": ["pdf", "csv"],
    }
    answers.update(overrides)
    return answers


def _saved(path):
    with open(path, encoding="utf-8") as handle:
        return yaml.safe_load(handle)


def test_interview_questions_match_the_wizard_steps_in_order():
    steps = [step.key for step in _build_steps()]

    questions = server.interview_questions()

    assert [question["id"] for question in questions] == steps
    assert set(_INTERVIEW_TYPES) == set(steps)


def test_interview_questions_name_the_profile_field_they_write():
    questions = {question["id"]: question for question in server.interview_questions()}

    assert questions["titles"]["writes_to"] == "search.titles"
    assert questions["platforms"]["writes_to"] == "sources"
    assert questions["portfolio"]["writes_to"] == "portfolio"
    assert questions["formats"]["choices"] == ["pdf", "csv", "json"]
    assert "locale_boards" in questions["platforms"]["choices"]["ats"]
    assert questions["name"]["required"] is True
    assert questions["debug"]["required"] is False


def test_interview_defaults_keep_the_boards_a_new_profile_searches():
    questions = {question["id"]: question for question in server.interview_questions()}

    assert questions["platforms"]["default"]["ats"] == [
        "greenhouse",
        "ashby",
        "lever",
        "workable",
        "workday",
        "smartrecruiters",
        "personio",
        "recruitee",
        "rippling",
        "builtinnyc",
        "computrabajo",
    ]
    assert questions["formats"]["default"] == ["pdf", "csv"]
    assert questions["titles"]["default"] == []


def test_profile_interview_questions_seeds_from_a_saved_profile(tmp_path, monkeypatch):
    monkeypatch.setattr(server, "_WORKSPACE", str(tmp_path))
    created = json.loads(server.create_profile_from_interview(_answers(tmp_path)))
    assert created["status"] == "ok"

    data = json.loads(
        server.profile_interview_questions(profile_path=created["profile_path"])
    )

    questions = {question["id"]: question for question in data["questions"]}
    assert data["status"] == "ok"
    assert questions["name"]["default"] == "Alice"
    assert questions["titles"]["default"] == ["UX Writer", "Content Designer"]
    assert questions["platforms"]["default"] == {
        "jobspy": ["indeed"],
        "ats": ["greenhouse", "locale_boards"],
    }
    assert "create_profile_from_interview" in data["guidance"]


def test_profile_interview_questions_reports_a_missing_profile(tmp_path, monkeypatch):
    monkeypatch.setattr(server, "_WORKSPACE", str(tmp_path))

    data = json.loads(server.profile_interview_questions(profile_path="nope.yaml"))

    assert data["status"] == "error"
    assert "not found" in data["message"]


def test_create_profile_from_interview_writes_the_wizard_shape(tmp_path, monkeypatch):
    monkeypatch.setattr(server, "_WORKSPACE", str(tmp_path))

    data = json.loads(
        server.create_profile_from_interview(
            _answers(
                tmp_path,
                must_have_skills=["docs-as-code"],
                tracks=[{"name": "Tech Writer", "route_keywords": "api, sdk"}],
                portfolio={
                    "sources": [{"track": "Tech Writer", "url": "https://example.com"}]
                },
                debug=True,
            )
        )
    )

    assert data["status"] == "ok"
    assert data["enabled_engines"] == ["jobspy", "ats"]
    assert data["resume_tracks"] == ["Tech Writer"]
    assert data["portfolio_configured"] is True
    saved = _saved(data["profile_path"])
    assert saved["search"]["titles"] == ["UX Writer", "Content Designer"]
    assert saved["search"]["min_salary"] == 45000
    assert saved["resume"]["path"] == os.path.realpath(str(_pdf(tmp_path)))
    assert saved["resume"]["must_have_skills"] == ["docs-as-code"]
    assert saved["sources"]["locale_boards"]["enabled"] is True
    assert saved["sources"]["enabled"] == ["jobspy", "ats"]
    assert saved["platforms"]["ashby"] is False
    assert saved["export"]["format"] == "pdf,csv"
    assert saved["report"]["style"] == "cards"
    assert saved["debug"] is True


def test_the_interview_keeps_every_chosen_format_and_the_card_cap(tmp_path, monkeypatch):
    """The wizard and the MCP interview write the keys the sweep reads for parity."""
    monkeypatch.setattr(server, "_WORKSPACE", str(tmp_path))

    created = json.loads(
        server.create_profile_from_interview(_answers(tmp_path, formats=["pdf", "csv", "json"]))
    )

    saved = _saved(created["profile_path"])
    assert saved["export"]["format"] == "pdf,csv,json"
    assert saved["report"]["max_cards"] == 24


def test_interview_asks_for_a_zip_and_the_radius_around_it(tmp_path, monkeypatch):
    monkeypatch.setattr(server, "_WORKSPACE", str(tmp_path))

    questions = {question["id"]: question for question in server.interview_questions()}
    created = json.loads(
        server.create_profile_from_interview(
            _answers(tmp_path, location="New York, NY", zip="10032", radius="25")
        )
    )

    assert questions["zip"]["writes_to"] == "search.zip"
    assert questions["zip"]["required"] is False
    assert questions["radius"]["writes_to"] == "search.radius_miles or search.radius_km"
    saved = _saved(created["profile_path"])
    assert saved["search"]["zip"] == "10032"
    assert saved["search"]["radius_miles"] == 25


def test_interview_radius_keeps_the_unit_the_answer_names(tmp_path, monkeypatch):
    monkeypatch.setattr(server, "_WORKSPACE", str(tmp_path))

    created = json.loads(
        server.create_profile_from_interview(_answers(tmp_path, radius="40 km"))
    )

    saved = _saved(created["profile_path"])
    assert saved["search"]["radius_km"] == 40
    assert "radius_miles" not in saved["search"]


def test_interview_leaves_the_area_alone_without_a_zip(tmp_path, monkeypatch):
    monkeypatch.setattr(server, "_WORKSPACE", str(tmp_path))

    created = json.loads(server.create_profile_from_interview(_answers(tmp_path)))

    saved = _saved(created["profile_path"])
    assert "zip" not in saved["search"]
    assert "radius_miles" not in saved["search"]
    assert "radius_km" not in saved["search"]


def test_interview_rejects_a_radius_that_is_not_a_distance(tmp_path, monkeypatch):
    monkeypatch.setattr(server, "_WORKSPACE", str(tmp_path))

    data = json.loads(
        server.create_profile_from_interview(_answers(tmp_path, radius="wide"))
    )

    assert data["status"] == "error"
    assert "radius" in data["message"]


def test_create_profile_from_interview_updates_in_place(tmp_path, monkeypatch):
    monkeypatch.setattr(server, "_WORKSPACE", str(tmp_path))
    created = json.loads(server.create_profile_from_interview(_answers(tmp_path)))
    before = _saved(created["profile_path"])

    data = json.loads(
        server.create_profile_from_interview(
            {"location": "Bristol, United Kingdom"},
            profile_path=created["profile_path"],
        )
    )

    after = _saved(data["profile_path"])
    assert data["status"] == "ok"
    assert data["profile_path"] == created["profile_path"]
    assert after["search"]["location"] == "Bristol, United Kingdom"
    assert after["search"]["titles"] == before["search"]["titles"]
    assert after["sources"] == before["sources"]
    assert after.get("portfolio") == before.get("portfolio")


def test_create_profile_from_interview_rejects_an_unknown_question(tmp_path, monkeypatch):
    monkeypatch.setattr(server, "_WORKSPACE", str(tmp_path))

    data = json.loads(
        server.create_profile_from_interview(_answers(tmp_path, title=["Typo"]))
    )

    assert data["status"] == "error"
    assert "Unknown interview question id" in data["message"]
    assert "title" in data["message"]


def test_create_profile_from_interview_needs_a_real_resume(tmp_path, monkeypatch):
    monkeypatch.setattr(server, "_WORKSPACE", str(tmp_path))

    data = json.loads(
        server.create_profile_from_interview(
            _answers(tmp_path, resume_path=str(tmp_path / "missing.pdf"))
        )
    )

    assert data["status"] == "error"
    assert "not found" in data["message"].lower()


def test_create_profile_from_interview_rejects_an_unknown_board(tmp_path, monkeypatch):
    monkeypatch.setattr(server, "_WORKSPACE", str(tmp_path))

    data = json.loads(
        server.create_profile_from_interview(
            _answers(tmp_path, platforms={"ats": ["not-a-board"]})
        )
    )

    assert data["status"] == "error"
    assert "unknown board" in data["message"]


def test_create_profile_from_interview_honours_an_alternate_output_path(
    tmp_path, monkeypatch
):
    monkeypatch.setattr(server, "_WORKSPACE", str(tmp_path))

    data = json.loads(
        server.create_profile_from_interview(
            _answers(tmp_path), output_filename="profiles/renamed.yaml"
        )
    )

    assert data["status"] == "ok"
    assert data["profile_path"].endswith("renamed.yaml")


def test_create_profile_accepts_the_wizard_board_picker(tmp_path, monkeypatch):
    monkeypatch.setattr(server, "_WORKSPACE", str(tmp_path))
    monkeypatch.setattr(
        server,
        "engine_status",
        lambda name: {"name": name, "installed": False, "detail": f"Install {name}"},
    )

    data = json.loads(
        server.create_profile(
            name="Bob",
            titles=["Sales Assistant"],
            location="Manchester, United Kingdom",
            resume_path=str(_pdf(tmp_path)),
            boards={"ats": ["greenhouse", "locale_boards"], "free_api": ["remotive"]},
            custom_platforms=["Breezy HR:breezy.hr"],
            export_formats="csv,json",
            output_dir="out",
            timezone="America/New_York",
            report_config={"style": "legacy", "max_cards": 12},
            debug=True,
        )
    )

    assert data["status"] == "ok"
    saved = _saved(data["profile_path"])
    assert saved["sources"]["locale_boards"]["enabled"] is True
    assert saved["sources"]["free_api"]["providers"] == ["remotive"]
    assert "free_api" in saved["sources"]["enabled"]
    assert "jobspy" not in saved["sources"]["enabled"]
    assert saved["platforms"]["greenhouse"] is True
    assert saved["platforms"]["lever"] is False
    assert saved["platforms"]["custom"] == [
        {"name": "Breezy HR", "domain": "breezy.hr", "enabled": True}
    ]
    assert saved["export"] == {
        "format": "csv,json",
        "output_dir": "out",
        "tracking": True,
        "timezone": "America/New_York",
    }
    assert saved["report"] == {"assessment": "agent", "style": "legacy", "max_cards": 12}
    assert saved["debug"] is True


def test_create_profile_keeps_its_export_defaults(tmp_path, monkeypatch):
    monkeypatch.setattr(server, "_WORKSPACE", str(tmp_path))

    data = json.loads(
        server.create_profile(
            name="Alice",
            titles=["Writer"],
            location="NYC",
            resume_path=str(_pdf(tmp_path)),
        )
    )

    saved = _saved(data["profile_path"])
    assert saved["export"] == {
        "format": "pdf,csv,json",
        "output_dir": "results",
        "tracking": True,
    }
    assert saved["report"] == {"assessment": "agent"}
    assert "debug" not in saved


@pytest.mark.parametrize(
    "field, value, message",
    [
        ("export_formats", ["docx"], "export_formats"),
        ("report_config", {"style": "fancy"}, "report_config.style"),
        ("report_config", {"cards_per_page": 0}, "report_config.cards_per_page"),
        ("timezone", "Mars/Olympus", "timezone"),
        ("custom_platforms", [{"name": "NoDomain"}], "custom_platforms"),
        ("output_dir", "../escape", "output_dir"),
    ],
)
def test_create_profile_rejects_bad_toolbox_values(
    tmp_path, monkeypatch, field, value, message
):
    monkeypatch.setattr(server, "_WORKSPACE", str(tmp_path))

    data = json.loads(
        server.create_profile(
            name="Alice",
            titles=["Writer"],
            location="NYC",
            resume_path=str(_pdf(tmp_path)),
            **{field: value},
        )
    )

    assert data["status"] == "error"
    assert message in data["message"]


def test_engines_not_enabled_names_the_missing_key(tmp_path, monkeypatch):
    monkeypatch.setattr(server, "_WORKSPACE", str(tmp_path))
    monkeypatch.delenv("ADZUNA_APP_ID", raising=False)
    monkeypatch.delenv("ADZUNA_APP_KEY", raising=False)
    monkeypatch.setattr(
        server,
        "engine_status",
        lambda name: {"name": name, "installed": True, "detail": ""},
    )

    data = json.loads(
        server.create_profile_from_interview(
            _answers(tmp_path, platforms={"keyed_api": ["adzuna"]})
        )
    )

    assert data["status"] == "ok"
    assert "keyed_api" in data["engines_not_enabled"]
    assert "ADZUNA" in data["engines_not_enabled"]["keyed_api"]
