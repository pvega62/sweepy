"""Tests for the batch Workday seed probe."""

from __future__ import annotations

from pathlib import Path

from tools import probe_workday_seeds as probe


def _write(path: Path, text: str) -> Path:
    path.write_text(text, encoding="utf-8")
    return path


# -- reading the candidate list ---------------------------------------------


def test_candidates_are_read_with_their_sector(tmp_path):
    path = _write(
        tmp_path / "candidates.txt",
        "# a comment\n"
        "target | Target | retail\n"
        "\n"
        "mountsinai | Mount Sinai | healthcare | MountSinaiCareers\n",
    )
    rows = probe.load_candidates(path)
    assert [(row.token, row.label, row.sector, row.site) for row in rows] == [
        ("target", "Target", "retail", ""),
        ("mountsinai", "Mount Sinai", "healthcare", "MountSinaiCareers"),
    ]


def test_a_candidate_without_a_sector_still_reads(tmp_path):
    path = _write(tmp_path / "candidates.txt", "acme | Acme Corp\n")
    row = probe.load_candidates(path).pop()
    assert (row.token, row.label, row.sector) == ("acme", "Acme Corp", "other")


def test_a_missing_candidate_file_reads_as_empty(tmp_path):
    assert probe.load_candidates(tmp_path / "absent.txt") == []


def test_site_candidates_fill_the_token_and_never_repeat():
    sites = probe.site_candidates("acme", "Acme Corp")
    assert "External" in sites
    assert "acmecareers" in sites
    assert "AcmeCorpCareers" in sites
    assert "AcmeCorpExternalCareerSite" in sites
    assert len(sites) == len(set(sites))


def test_exact_site_hint_is_tried_before_common_names():
    sites = probe.site_candidates("acme", "Acme Corp", "CorporateCareers")
    assert sites[0] == "CorporateCareers"


def test_the_camel_case_site_uses_the_employer_own_spelling():
    """``mountsinai`` alone reads ``Mountsinai``; the label knows better."""
    assert "MountSinaiCareers" in probe.site_candidates("mountsinai", "Mount Sinai")


# -- verifying a board ------------------------------------------------------


def test_board_count_reads_the_total(monkeypatch):
    monkeypatch.setattr(probe, "_request_json", lambda *a, **k: {"total": 412})
    assert probe.board_count("acme.wd5/External") == 412


def test_board_count_is_none_when_the_board_is_empty(monkeypatch):
    monkeypatch.setattr(probe, "_request_json", lambda *a, **k: {"total": 0})
    assert probe.board_count("acme.wd5/External") is None


def test_board_count_is_none_when_the_board_throws(monkeypatch):
    def boom(*args, **kwargs):
        raise RuntimeError("404")

    monkeypatch.setattr(probe, "_request_json", boom)
    assert probe.board_count("acme.wd5/External") is None


def test_board_count_is_none_for_a_malformed_line():
    assert probe.board_count("not-a-board") is None


def test_the_first_answering_board_wins(monkeypatch):
    answers = {"acme.wd1/Careers": (88, "ok")}
    monkeypatch.setattr(
        probe, "_attempt", lambda board, timeout=6.0: answers.get(board, (None, "http"))
    )
    candidate = probe.Candidate(token="acme", label="Acme", sector="retail")
    found = probe.probe_candidate(candidate)
    assert found["board"] == "acme.wd1/Careers"
    assert found["count"] == 88


def test_candidate_site_hint_is_used_for_the_probe(monkeypatch):
    seen = []

    def fake_attempt(board, timeout=6.0):
        seen.append(board)
        if board == "acme.wd5/CorporateCareers":
            return 88, "ok"
        return None, "http"

    monkeypatch.setattr(probe, "_attempt", fake_attempt)
    candidate = probe.Candidate("acme", "Acme", "finance", "CorporateCareers")
    found = probe.probe_candidate(candidate)
    assert found["board"] == "acme.wd5/CorporateCareers"
    assert seen[0] == found["board"]


def test_a_candidate_with_no_board_returns_none(monkeypatch):
    monkeypatch.setattr(probe, "_attempt", lambda board, timeout=6.0: (None, "http"))
    candidate = probe.Candidate(token="ghost", label="Ghost", sector="retail")
    assert probe.probe_candidate(candidate) is None


def test_a_host_that_does_not_answer_stops_the_site_guesses(monkeypatch):
    """A connection error means the host carries no such tenant; skip its sites."""
    seen = []

    def fake_attempt(board, timeout=6.0):
        seen.append(board)
        return None, "net"

    monkeypatch.setattr(probe, "_attempt", fake_attempt)
    probe.probe_candidate(probe.Candidate(token="ghost", label="Ghost", sector="retail"))
    assert seen == [f"ghost.{host}/{probe.site_candidates('ghost', 'Ghost')[0]}" for host in probe.HOSTS]


def test_a_404_still_tries_the_next_site_on_that_host(monkeypatch):
    seen = []

    def fake_attempt(board, timeout=6.0):
        seen.append(board)
        if board.endswith("/Careers"):
            return 12, "ok"
        return None, "http"

    monkeypatch.setattr(probe, "_attempt", fake_attempt)
    found = probe.probe_candidate(probe.Candidate(token="acme", label="Acme", sector="retail"))
    assert found["board"].endswith("/Careers")
    assert seen[0].startswith("acme.")


# -- the seed file ----------------------------------------------------------


def test_seed_lines_keep_the_format_the_reader_parses(tmp_path):
    path = tmp_path / "boards.txt"
    probe.write_seed(
        [
            {"board": "acme.wd5/External", "count": 12, "sector": "retail", "label": "Acme"},
            {"board": "osu.wd1/osucareers", "count": 1054, "sector": "education", "label": "Ohio State"},
        ],
        path,
    )
    rows = probe.load_seed(path)
    by_board = {row["board"]: row for row in rows}
    assert by_board["acme.wd5/External"]["count"] == 12
    assert by_board["acme.wd5/External"]["sector"] == "retail"
    assert by_board["osu.wd1/osucareers"]["label"] == "Ohio State"


def test_the_seed_file_groups_by_sector_biggest_first(tmp_path):
    path = tmp_path / "boards.txt"
    probe.write_seed(
        [
            {"board": "b.wd1/External", "count": 5, "sector": "retail", "label": "B"},
            {"board": "a.wd1/External", "count": 90, "sector": "retail", "label": "A"},
            {"board": "c.wd1/External", "count": 900, "sector": "education", "label": "C"},
        ],
        path,
    )
    boards = [row["board"] for row in probe.load_seed(path)]
    assert boards == ["c.wd1/External", "a.wd1/External", "b.wd1/External"]


def test_load_seed_ignores_comments_and_broken_lines(tmp_path):
    path = _write(
        tmp_path / "boards.txt",
        "# header\n\nnot-a-board   # 4 postings, retail, Nope\n"
        "acme.wd5/External   # 12 postings, retail, Acme\n",
    )
    rows = probe.load_seed(path)
    assert [row["board"] for row in rows] == ["acme.wd5/External"]


def test_load_seed_reads_a_country_tag(tmp_path):
    path = _write(
        tmp_path / "boards.txt",
        "maersk.wd3/maersk_Careers   # 1188 postings, logistics, Maersk, ALL\n"
        "aviva.wd1/External   # 20 postings, insurance, Aviva Canada, CA\n"
        "target.wd5/targetcareers   # 2000 postings, retail, Target\n",
    )
    rows = {row["board"]: row for row in probe.load_seed(path)}
    assert rows["maersk.wd3/maersk_Careers"]["country"] == "ALL"
    assert rows["aviva.wd1/External"]["country"] == "CA"
    assert rows["target.wd5/targetcareers"]["country"] == ""


def test_load_seed_keeps_a_label_that_holds_its_own_comma(tmp_path):
    path = _write(tmp_path / "boards.txt", "skadden.wd5/skadden_Careers   # 83 postings, legal, Skadden, Arps\n")
    row = probe.load_seed(path).pop()
    assert row["label"] == "Skadden, Arps"
    assert row["country"] == ""


def test_a_rewrite_keeps_every_country(tmp_path):
    """A merge must never demote a global board to one market."""
    path = tmp_path / "boards.txt"
    probe.write_seed(
        [
            {"board": "maersk.wd3/maersk_Careers", "count": 1188, "sector": "logistics",
             "label": "Maersk", "country": "ALL"},
            {"board": "aviva.wd1/External", "count": 20, "sector": "insurance",
             "label": "Aviva Canada", "country": "CA"},
            {"board": "acme.wd5/External", "count": 12, "sector": "retail", "label": "Acme"},
        ],
        path,
    )
    assert "# 1188 postings, logistics, Maersk, ALL" in path.read_text(encoding="utf-8")
    rows = {row["board"]: row for row in probe.load_seed(path)}
    assert rows["maersk.wd3/maersk_Careers"]["country"] == "ALL"
    assert rows["aviva.wd1/External"]["country"] == "CA"
    assert rows["acme.wd5/External"]["country"] == ""


# -- the command ------------------------------------------------------------


def test_merge_writes_only_the_boards_that_answered(tmp_path, monkeypatch):
    candidates = _write(
        tmp_path / "candidates.txt",
        "acme | Acme | retail\nghost | Ghost | retail\n",
    )
    seed = tmp_path / "boards.txt"

    def fake_probe(candidate, timeout=12.0):
        if candidate.token == "acme":
            return {"board": "acme.wd5/External", "count": 40, "label": "Acme", "sector": "retail"}
        return None

    monkeypatch.setattr(probe, "probe_candidate", fake_probe)
    code = probe.main(
        ["--candidates", str(candidates), "--seed", str(seed), "--merge", "--workers", "1"]
    )
    assert code == 0
    rows = probe.load_seed(seed)
    assert [row["board"] for row in rows] == ["acme.wd5/External"]


def test_merge_tags_a_new_line_with_the_country_it_was_given(tmp_path, monkeypatch):
    candidates = _write(tmp_path / "candidates.txt", "acme | Acme | retail\n")
    seed = tmp_path / "boards.txt"
    monkeypatch.setattr(
        probe,
        "probe_candidate",
        lambda candidate, timeout=12.0: {
            "board": "acme.wd5/External",
            "count": 40,
            "label": "Acme",
            "sector": "retail",
        },
    )
    probe.main(
        [
            "--candidates", str(candidates), "--seed", str(seed), "--merge",
            "--country", "all", "--workers", "1",
        ]
    )
    assert "# 40 postings, retail, Acme, ALL" in seed.read_text(encoding="utf-8")


def test_dry_run_writes_nothing(tmp_path, monkeypatch):
    candidates = _write(tmp_path / "candidates.txt", "acme | Acme | retail\n")
    seed = tmp_path / "boards.txt"
    monkeypatch.setattr(
        probe,
        "probe_candidate",
        lambda candidate, timeout=12.0: {
            "board": "acme.wd5/External",
            "count": 40,
            "label": "Acme",
            "sector": "retail",
        },
    )
    code = probe.main(
        ["--candidates", str(candidates), "--seed", str(seed), "--merge", "--dry-run"]
    )
    assert code == 0
    assert not seed.exists()


def test_refresh_keeps_a_silent_board_unless_asked_to_prune(tmp_path, monkeypatch):
    seed = _write(
        tmp_path / "boards.txt",
        "# header\nacme.wd5/External   # 12 postings, retail, Acme\n"
        "gone.wd1/Careers   # 8 postings, retail, Gone\n",
    )
    monkeypatch.setattr(
        probe, "board_count", lambda board, timeout=12.0: 99 if "acme" in board else None
    )

    probe.main(["--seed", str(seed), "--refresh", "--merge", "--workers", "1"])
    assert [row["board"] for row in probe.load_seed(seed)] == [
        "acme.wd5/External",
        "gone.wd1/Careers",
    ]
    assert probe.load_seed(seed)[0]["count"] == 99

    probe.main(["--seed", str(seed), "--refresh", "--merge", "--prune", "--workers", "1"])
    assert [row["board"] for row in probe.load_seed(seed)] == ["acme.wd5/External"]


def test_a_sector_filter_probes_only_that_sector(tmp_path, monkeypatch):
    candidates = _write(
        tmp_path / "candidates.txt",
        "acme | Acme | retail\nmedco | MedCo | healthcare\n",
    )
    seen = []
    monkeypatch.setattr(
        probe,
        "probe_candidate",
        lambda candidate, timeout=12.0: seen.append(candidate.token) or None,
    )
    probe.main(
        ["--candidates", str(candidates), "--seed", str(tmp_path / "b.txt"), "--sector", "healthcare"]
    )
    assert seen == ["medco"]
