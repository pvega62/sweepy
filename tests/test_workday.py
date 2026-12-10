"""Tests for the Workday reader that reads the careers-page JSON without a key."""

from __future__ import annotations

import pytest
import requests

from engine import discovery
from engine.locations import normalize_location
from engine.sources import workday


class FakeResponse:
    def __init__(self, payload):
        self._payload = payload
        self.status_code = 200

    def json(self):
        return self._payload

    def raise_for_status(self):
        return None


def _post(*pages):
    """Answer successive ``POST`` calls with the given jobPostings lists."""
    calls = []
    queue = list(pages)

    def fake_post(url, json=None, headers=None, timeout=None):
        calls.append({"url": url, "body": dict(json or {})})
        postings = queue.pop(0) if queue else []
        return FakeResponse({"total": 0, "jobPostings": postings})

    fake_post.calls = calls
    return fake_post


def _posting(title, path="/job/New-York/Lead_JR1"):
    return {"title": title, "externalPath": path, "locationsText": "New York, NY", "postedOn": "Posted Today"}


# ---------------------------------------------------------------------------
# Board lines
# ---------------------------------------------------------------------------


def test_parse_board_splits_tenant_host_and_site():
    parts = workday.parse_board("nvidia.wd5/NVIDIAExternalCareerSite")
    assert parts["tenant"] == "nvidia"
    assert parts["host"] == "wd5"
    assert parts["site"] == "NVIDIAExternalCareerSite"


@pytest.mark.parametrize(
    "value",
    ["", "nvidia", "nvidia.wd5", "nvidia.wd5/", "/External", "nvidia.wd5/External/extra/x", None],
)
def test_parse_board_rejects_a_malformed_line(value):
    assert workday.parse_board(value) is None


def test_public_url_uses_the_en_us_form():
    parts = workday.parse_board("nvidia.wd5/NVIDIAExternalCareerSite")
    url = workday.public_url(parts, "/job/US-CA/Director_JR2030917")
    assert url == (
        "https://nvidia.wd5.myworkdayjobs.com"
        "/en-US/NVIDIAExternalCareerSite/job/US-CA/Director_JR2030917"
    )


def test_public_url_adds_a_missing_leading_slash():
    parts = workday.parse_board("acme.wd1/External")
    assert workday.public_url(parts, "job/x_JR2").endswith("/en-US/External/job/x_JR2")


# ---------------------------------------------------------------------------
# Seed file
# ---------------------------------------------------------------------------


def test_seed_file_keeps_the_count_sector_and_label(tmp_path):
    path = tmp_path / workday.SEED_FILE
    path.write_text(
        "# a comment line\n"
        "nvidia.wd5/NVIDIAExternalCareerSite   # 2000 postings, tech, NVIDIA\n"
        "\n"
        "target.wd5/External   # 3421 postings, retail, Target\n",
        encoding="utf-8",
    )
    rows = workday.load_workday_boards(str(tmp_path))
    assert [row["board"] for row in rows] == [
        "nvidia.wd5/NVIDIAExternalCareerSite",
        "target.wd5/External",
    ]
    assert rows[0]["count"] == 2000
    assert rows[0]["sector"] == "tech"
    assert rows[1]["label"] == "Target"


def test_a_missing_seed_file_reads_as_empty(tmp_path):
    assert workday.load_workday_boards(str(tmp_path)) == []


def test_a_seed_line_without_a_comment_still_loads(tmp_path):
    (tmp_path / workday.SEED_FILE).write_text("acme.wd1/External\n", encoding="utf-8")
    rows = workday.load_workday_boards(str(tmp_path))
    assert rows == [
        {"board": "acme.wd1/External", "count": 0, "sector": "", "label": "", "country": "US"}
    ]


def test_a_seed_line_carries_its_country(tmp_path):
    """A board is probed against one country's careers site, so record which."""
    (tmp_path / workday.SEED_FILE).write_text(
        "acme.wd1/External   # 40 postings, retail, Acme, GB\n"
        "other.wd5/Site      # 12 postings, tech, Other, DE\n"
        "legacy.wd1/Main     # 8 postings, tech, Legacy\n",
        encoding="utf-8",
    )
    rows = workday.load_workday_boards(str(tmp_path))
    assert [row["country"] for row in rows] == ["GB", "DE", "US"]
    assert workday.load_workday_boards(str(tmp_path), country="GB") == [rows[0]]
    assert workday.load_workday_boards(str(tmp_path), country="US") == [rows[2]]
    assert workday.load_workday_boards(str(tmp_path), country="LA") == []


# ---------------------------------------------------------------------------
# Normalization
# ---------------------------------------------------------------------------


def test_normalize_carries_the_public_url_and_the_detail_path():
    parts = workday.parse_board("acme.wd1/External")
    job = workday.normalize(_posting("Warehouse Lead", "/job/NJ/Lead_JR9"), parts, "Acme")
    assert job["platform"] == "Workday"
    assert job["title"] == "Warehouse Lead"
    assert job["company"] == "Acme"
    assert job["location"] == "New York, NY"
    assert job["url"].endswith("/en-US/External/job/NJ/Lead_JR9")
    assert job["external_path"] == "/job/NJ/Lead_JR9"
    assert job["id"] == "JR9"
    assert job["description"] == ""


def test_normalize_falls_back_to_the_tenant_for_a_company_name():
    parts = workday.parse_board("acme-logistics.wd1/External")
    job = workday.normalize(_posting("Lead"), parts)
    assert job["company"] == "Acme Logistics"


def test_normalize_marks_a_remote_location():
    parts = workday.parse_board("acme.wd1/External")
    job = workday.normalize(_posting("Lead", "/job/Remote/Lead_JR1"), parts)
    job["location"] = "Remote - US"
    assert workday.normalize({**_posting("Lead"), "locationsText": "Remote - US"}, parts)["remote"] is True


def test_normalize_rejects_a_posting_with_no_path():
    parts = workday.parse_board("acme.wd1/External")
    assert workday.normalize({"title": "Lead"}, parts) is None


@pytest.mark.parametrize(
    "raw,expected",
    [
        ("18275 Kenrick Ave, Lakeville,MN 55044-7306", "Lakeville, MN"),
        ("501 Market Place Blvd, Selinsgrove,PA 17870-2407", "Selinsgrove, PA"),
        ("New York, NY", "New York, NY"),
        ("US-CA-Santa Clara", "US-CA-Santa Clara"),
        ("Remote - US", "Remote - US"),
        ("", ""),
    ],
)
def test_a_street_address_becomes_city_and_state(raw, expected):
    assert workday._place(raw) == expected


def test_a_suite_segment_is_skipped_for_the_city_before_it():
    raw = "1200 Commerce Dr,Bldg 4,Plano,TX 75024-1234"
    assert workday._place(raw) == "Plano, TX"


def test_an_address_with_no_city_keeps_the_raw_text():
    raw = "1200 Commerce Dr, Building 4, TX 75024"
    assert workday._place(raw) == raw


# ---------------------------------------------------------------------------
# Board read
# ---------------------------------------------------------------------------


def test_board_reads_pages_and_keeps_matching_titles(monkeypatch):
    fake = _post(
        [_posting("Warehouse Lead", "/job/1/Lead_JR1"), _posting("Software Engineer", "/job/2/Eng_JR2")],
        [_posting("Warehouse Supervisor", "/job/3/Sup_JR3")],
        [],
    )
    monkeypatch.setattr(workday.requests, "post", fake)
    jobs = workday.fetch_workday_board(
        "acme.wd1/External", titles=["warehouse"], pages=3, max_details=0
    )
    assert [job["title"] for job in jobs] == ["Warehouse Lead", "Warehouse Supervisor"]
    assert len(fake.calls) == 3
    assert [call["body"]["offset"] for call in fake.calls] == [0, 20, 40]


def test_board_stops_at_the_first_empty_page(monkeypatch):
    fake = _post([])
    monkeypatch.setattr(workday.requests, "post", fake)
    assert workday.fetch_workday_board("acme.wd1/External", pages=3) == []
    assert len(fake.calls) == 1


def test_board_sends_twenty_per_page(monkeypatch):
    fake = _post([_posting("Lead")])
    monkeypatch.setattr(workday.requests, "post", fake)
    workday.fetch_workday_board("acme.wd1/External", pages=1, max_details=0)
    assert fake.calls[0]["body"]["limit"] == 20
    assert fake.calls[0]["url"] == (
        "https://acme.wd1.myworkdayjobs.com/wday/cxs/acme/External/jobs"
    )


def _search_post(total, *pages):
    """A ``POST`` fake that reports ``total``, so the reader can size the board."""
    calls = []
    queue = list(pages)

    def fake_post(url, json=None, headers=None, timeout=None):
        calls.append({"url": url, "body": dict(json or {})})
        postings = queue.pop(0) if queue else []
        return FakeResponse({"total": total, "jobPostings": postings})

    fake_post.calls = calls
    return fake_post


def test_a_board_bigger_than_the_budget_is_searched_by_title(monkeypatch):
    """781 postings answer with 60 newest, so paging reaches one week of work."""
    fake = _search_post(781, [_posting("Barista")])
    monkeypatch.setattr(workday.requests, "post", fake)

    workday.fetch_workday_board(
        "acme.wd1/External", titles=["Sales Associate", "Barista"], pages=3, max_details=0
    )

    assert len(fake.calls) == 3
    assert fake.calls[0]["body"]["searchText"] == ""
    assert [call["body"]["searchText"] for call in fake.calls[1:]] == [
        "Sales Associate",
        "Barista",
    ]


def test_every_search_reads_the_first_page(monkeypatch):
    """A search result is ranked, so page two of a search buys nothing."""
    fake = _search_post(400, [_posting("Barista")])
    monkeypatch.setattr(workday.requests, "post", fake)
    workday.fetch_workday_board("acme.wd1/External", titles=["Barista"], pages=3, max_details=0)
    assert all(call["body"]["offset"] == 0 for call in fake.calls)


def test_searches_stop_at_the_cap(monkeypatch):
    fake = _search_post(400, [_posting("Barista")])
    monkeypatch.setattr(workday.requests, "post", fake)
    titles = [f"Title {index}" for index in range(9)]
    workday.fetch_workday_board(
        "acme.wd1/External", titles=titles, pages=3, max_details=0, max_searches=4
    )
    assert len(fake.calls) == 5


def test_a_small_board_still_pages(monkeypatch):
    """A board under the page budget is fully read by paging, search or not."""
    fake = _search_post(45, [_posting("Lead")], [_posting("Lead")], [_posting("Lead")])
    monkeypatch.setattr(workday.requests, "post", fake)
    workday.fetch_workday_board("acme.wd1/External", titles=["Lead"], pages=3, max_details=0)
    assert [call["body"]["offset"] for call in fake.calls] == [0, 20, 40]
    assert all(call["body"]["searchText"] == "" for call in fake.calls)


def test_search_can_be_turned_off(monkeypatch):
    fake = _search_post(781, [_posting("Lead")])
    monkeypatch.setattr(workday.requests, "post", fake)
    workday.fetch_workday_board(
        "acme.wd1/External", titles=["Lead"], pages=2, max_details=0, search=False
    )
    assert [call["body"]["offset"] for call in fake.calls] == [0, 20]


def test_a_posting_returned_by_two_searches_is_counted_once(monkeypatch):
    same = _posting("Warehouse Lead", path="/job/New-York/Lead_JR9")
    fake = _search_post(400, [same], [same])
    monkeypatch.setattr(workday.requests, "post", fake)
    jobs = workday.fetch_workday_board(
        "acme.wd1/External", titles=["Warehouse Lead", "Lead"], pages=3, max_details=0
    )
    assert len(jobs) == 1


def test_a_malformed_board_line_never_makes_a_request(monkeypatch):
    def boom(*args, **kwargs):
        raise AssertionError("no request expected")

    monkeypatch.setattr(workday.requests, "post", boom)
    assert workday.fetch_workday_board("not-a-board") == []


def test_the_detail_read_fills_the_description_and_the_apply_url(monkeypatch):
    monkeypatch.setattr(workday.requests, "post", _post([_posting("Warehouse Lead")]))

    def fake_get(url, headers=None, timeout=None):
        assert url.endswith("/wday/cxs/acme/External/job/New-York/Lead_JR1")
        return FakeResponse(
            {
                "jobPostingInfo": {
                    "jobDescription": "<p>Own the dock.</p>",
                    "externalUrl": "https://acme.wd1.myworkdayjobs.com/apply/1",
                    "location": "Newark, NJ",
                    "startDate": "2026-11-29",
                    "timeType": "Full time",
                    "jobReqId": "JR1",
                }
            }
        )

    monkeypatch.setattr(workday.requests, "get", fake_get)
    job = workday.fetch_workday_board("acme.wd1/External", pages=1, max_details=5)[0]
    assert "Own the dock" in job["description"]
    assert job["apply_url"] == "https://acme.wd1.myworkdayjobs.com/apply/1"
    assert job["date_posted"] == "2026-11-29"
    assert job["job_type"] == "Full time"


def test_a_failed_detail_read_keeps_the_posting(monkeypatch):
    monkeypatch.setattr(workday.requests, "post", _post([_posting("Warehouse Lead")]))

    def bad_get(url, headers=None, timeout=None):
        raise RuntimeError("detail down")

    monkeypatch.setattr(workday.requests, "get", bad_get)
    jobs = workday.fetch_workday_board("acme.wd1/External", pages=1, max_details=5)
    assert len(jobs) == 1
    assert jobs[0]["description"] == ""


def test_detail_reads_stop_at_the_budget(monkeypatch):
    postings = [_posting(f"Warehouse Lead {index}", f"/job/{index}/Lead_JR{index}") for index in range(6)]
    monkeypatch.setattr(workday.requests, "post", _post(postings))
    seen = []

    def fake_get(url, headers=None, timeout=None):
        seen.append(url)
        return FakeResponse({"jobPostingInfo": {"jobDescription": "<p>Body</p>"}})

    monkeypatch.setattr(workday.requests, "get", fake_get)
    jobs = workday.fetch_workday_board("acme.wd1/External", pages=1, max_details=2)
    assert len(jobs) == 6
    assert len(seen) == 2


# ---------------------------------------------------------------------------
# Discovery wiring
# ---------------------------------------------------------------------------


def test_discovery_reads_a_board_named_in_the_profile(monkeypatch):
    calls = []

    def fake_fetch(board, *, titles, pages, label, max_details, states=None, search=True, max_searches=0):
        calls.append(
            {"board": board, "label": label, "pages": pages, "titles": titles, "states": states}
        )
        return [
            {
                "id": "JR1",
                "platform": "Workday",
                "url": "https://acme.wd1.myworkdayjobs.com/en-US/External/job/1/JR1",
                "apply_url": "",
                "title": "Warehouse Lead",
                "company": "Acme",
                "location": "New York, NY",
                "job_type": "",
                "date_posted": "",
                "description": "",
                "min_amount": 0.0,
                "max_amount": 0.0,
                "currency": "USD",
                "department": "",
                "remote": False,
                "workplace_type": "",
            }
        ]

    monkeypatch.setattr(discovery, "fetch_workday_board", fake_fetch)
    monkeypatch.setattr(discovery, "load_workday_boards", lambda **kwargs: [
        {"board": "acme.wd1/External", "count": 10, "sector": "retail", "label": "Acme"}
    ])

    sources = {
        "workday": {"enabled": True, "boards": ["acme.wd1/External"], "pages": 2, "max_details": 4},
        "ashby": {"enabled": False},
        "workable": {"enabled": False},
        "smartrecruiters": {"enabled": False},
        "greenhouse": {"enabled": False},
        "lever": {"enabled": False},
        "builtinnyc": {"enabled": False},
        "recruitee": {"enabled": False},
        "personio": {"enabled": False},
        "rippling": {"enabled": False},
    }
    sources["seed_lists"] = {"enabled": True}
    jobs, counts = discovery._discover_sources_core(
        sources, ["warehouse"], "New York, NY", False, True, 0
    )
    assert counts == {"Workday": 1}
    assert jobs[0]["company"] == "Acme"
    assert calls[0]["label"] == "Acme"
    assert calls[0]["pages"] == 2
    assert calls[0]["states"] == ["New York"]


def test_discovery_uses_the_seed_file_when_the_profile_names_no_board(monkeypatch):
    calls = []
    monkeypatch.setattr(
        discovery,
        "fetch_workday_board",
        lambda board, **kwargs: calls.append(board) or [],
    )
    monkeypatch.setattr(discovery, "load_workday_boards", lambda **kwargs: [
        {"board": "small.wd1/External", "count": 10, "sector": "retail", "label": "Small"},
        {"board": "big.wd1/External", "count": 900, "sector": "retail", "label": "Big"},
    ])
    sources = {name: {"enabled": False} for name in (
        "ashby", "workable", "smartrecruiters", "greenhouse", "lever", "builtinnyc",
        "recruitee", "personio", "rippling",
    )}
    sources["workday"] = {"enabled": True}
    sources["seed_lists"] = {"enabled": True}
    discovery._discover_sources_core(sources, ["warehouse"], "", False, True, 0)
    # Biggest board first, so a capped sweep still reads the broadest coverage.
    assert calls == ["big.wd1/External", "small.wd1/External"]


def test_seed_mode_stops_at_max_boards(monkeypatch):
    calls = []
    monkeypatch.setattr(
        discovery, "fetch_workday_board", lambda board, **kwargs: calls.append(board) or []
    )
    monkeypatch.setattr(
        discovery,
        "load_workday_boards",
        lambda **kwargs: [
            {"board": f"b{index}.wd1/External", "count": 100 - index, "sector": "", "label": ""}
            for index in range(5)
        ],
    )
    sources = {name: {"enabled": False} for name in (
        "ashby", "workable", "smartrecruiters", "greenhouse", "lever", "builtinnyc",
        "recruitee", "personio", "rippling",
    )}
    sources["workday"] = {"enabled": True, "max_boards": 2}
    sources["seed_lists"] = {"enabled": True}
    discovery._discover_sources_core(sources, ["lead"], "", False, True, 0)
    assert calls == ["b0.wd1/External", "b1.wd1/External"]


def test_a_failing_board_reaches_the_report(monkeypatch):
    def boom(board, **kwargs):
        raise RuntimeError("HTTP 404")

    monkeypatch.setattr(discovery, "fetch_workday_board", boom)
    monkeypatch.setattr(discovery, "load_workday_boards", lambda **kwargs: [])
    reported = []
    sources = {name: {"enabled": False} for name in (
        "ashby", "workable", "smartrecruiters", "greenhouse", "lever", "builtinnyc",
        "recruitee", "personio", "rippling",
    )}
    sources["workday"] = {"enabled": True, "boards": ["dead.wd1/External"]}
    discovery._discover_sources_core(
        sources, ["lead"], "", False, True, 0, report=lambda target, reason: reported.append(target)
    )
    assert reported == ["workday:dead.wd1/External"]


# ---------------------------------------------------------------------------
# State facets and location honesty
# ---------------------------------------------------------------------------


def test_states_for_location_reads_the_state_out_of_a_city():
    assert workday.states_for_location("New York, NY") == ["New York"]
    assert workday.states_for_location("Austin, TX") == ["Texas"]
    assert workday.states_for_location("New York") == ["New York"]


@pytest.mark.parametrize("value", ["", "Remote", "United States", "Toronto, ON"])
def test_states_for_location_gives_up_outside_the_us(value):
    assert workday.states_for_location(value) == []


def test_a_state_facet_narrows_the_board_server_side(monkeypatch):
    page = {
        "total": 781,
        "jobPostings": [_posting("Warehouse Lead")],
        "facets": [
            {
                "facetParameter": "Location_Region_State_Province",
                "values": [
                    {"id": "ny-id", "descriptor": "New York", "count": 781},
                    {"id": "tx-id", "descriptor": "Texas", "count": 1084},
                ],
            }
        ],
    }
    bodies = []

    def fake_post(url, json=None, headers=None, timeout=None):
        bodies.append(dict(json or {}))
        return FakeResponse(page)

    monkeypatch.setattr(workday.requests, "post", fake_post)
    workday._STATE_FACET_CACHE.clear()
    jobs = workday.fetch_workday_board(
        "acme.wd1/External", titles=["warehouse"], pages=1, max_details=0, states=["New York"]
    )
    assert bodies[0]["appliedFacets"] == {}
    assert bodies[1]["appliedFacets"] == {"Location_Region_State_Province": ["ny-id"]}
    assert [job["title"] for job in jobs] == ["Warehouse Lead"]


def test_a_state_the_board_does_not_publish_reads_unfiltered(monkeypatch):
    page = {
        "jobPostings": [_posting("Warehouse Lead")],
        "facets": [
            {
                "facetParameter": "Location_Region_State_Province",
                "values": [{"id": "tx-id", "descriptor": "Texas", "count": 5}],
            }
        ],
    }
    bodies = []

    def fake_post(url, json=None, headers=None, timeout=None):
        bodies.append(dict(json or {}))
        return FakeResponse(page)

    monkeypatch.setattr(workday.requests, "post", fake_post)
    workday._STATE_FACET_CACHE.clear()
    workday.fetch_workday_board(
        "acme.wd1/External", titles=["warehouse"], pages=1, max_details=0, states=["New York"]
    )
    assert all(body["appliedFacets"] == {} for body in bodies)


def test_the_facet_map_is_reused_for_the_same_board(monkeypatch):
    page = {
        "jobPostings": [_posting("Warehouse Lead")],
        "facets": [
            {
                "facetParameter": "Location_Region_State_Province",
                "values": [{"id": "ny-id", "descriptor": "New York", "count": 9}],
            }
        ],
    }
    calls = []

    def fake_post(url, json=None, headers=None, timeout=None):
        calls.append(dict(json or {}))
        return FakeResponse(page)

    monkeypatch.setattr(workday.requests, "post", fake_post)
    workday._STATE_FACET_CACHE.clear()
    for _ in range(2):
        workday.fetch_workday_board(
            "acme.wd1/External", pages=1, max_details=0, states=["New York"]
        )
    # One facet lookup, then one page per board read: the map is not re-fetched.
    assert [body["appliedFacets"] for body in calls] == [
        {},
        {"Location_Region_State_Province": ["ny-id"]},
        {"Location_Region_State_Province": ["ny-id"]},
    ]


def test_a_site_name_is_not_read_as_a_city():
    parts = workday.parse_board("nyp.wd1/nypcareers")
    job = workday.normalize(
        {
            "title": "Registered Nurse",
            "externalPath": "/job/Queens/RN_JR1",
            "locationsText": "NYP/Queens Medical Group",
            "bulletFields": ["JR1"],
        },
        parts,
    )
    assert job["location"] == "NYP/Queens Medical Group"
    assert normalize_location(job["location"])["unknown"] is True


def test_a_street_address_is_a_known_place():
    parts = workday.parse_board("acme.wd1/External")
    job = workday.normalize(
        {
            "title": "Warehouse Lead",
            "externalPath": "/job/MN/Lead_JR1",
            "locationsText": "18275 Kenrick Ave, Lakeville,MN 55044-7306",
            "bulletFields": ["JR1"],
        },
        parts,
    )
    assert job["location"] == "Lakeville, MN"
    assert normalize_location(job["location"])["unknown"] is False


def test_a_rate_limited_response_is_retried(monkeypatch):
    monkeypatch.setattr(workday.time, "sleep", lambda seconds: None)
    attempts = []

    def fake_post(url, json=None, headers=None, timeout=None):
        attempts.append(url)
        if len(attempts) == 1:
            raise RuntimeError("200 with no JSON body")
        return FakeResponse({"jobPostings": [_posting("Warehouse Lead")]})

    monkeypatch.setattr(workday.requests, "post", fake_post)
    workday._STATE_FACET_CACHE.clear()
    jobs = workday.fetch_workday_board(
        "acme.wd1/External", titles=["warehouse"], pages=1, max_details=0
    )
    assert len(attempts) == 2
    assert [job["title"] for job in jobs] == ["Warehouse Lead"]


def test_a_missing_board_is_not_retried(monkeypatch):
    """A 404 is an answer. Three attempts turned every dead board into six seconds."""
    sleeps = []
    monkeypatch.setattr(workday.time, "sleep", lambda seconds: sleeps.append(seconds))
    attempts = []

    def fake_post(url, json=None, headers=None, timeout=None):
        attempts.append(url)
        response = requests.Response()
        response.status_code = 404
        raise requests.HTTPError("404 Client Error", response=response)

    monkeypatch.setattr(workday.requests, "post", fake_post)
    with pytest.raises(requests.HTTPError):
        workday._request_json("POST", "https://acme.wd1.myworkdayjobs.com/x", 5, {})
    assert len(attempts) == 1
    assert sleeps == []


def test_a_global_board_answers_every_country(tmp_path):
    """Maersk, Cisco, and Salesforce hire in many countries on one board.

    Tagging such a board one country would hide it from a London or Berlin
    profile, so ``ALL`` keeps it in every country's seed list.
    """
    (tmp_path / workday.SEED_FILE).write_text(
        "local.wd1/External   # 40 postings, retail, Local, GB\n"
        "global.wd3/Careers   # 900 postings, logistics, Global, ALL\n",
        encoding="utf-8",
    )
    rows = workday.load_workday_boards(str(tmp_path), country="GB")
    assert [row["board"] for row in rows] == ["local.wd1/External", "global.wd3/Careers"]

    germany = workday.load_workday_boards(str(tmp_path), country="DE")
    assert [row["board"] for row in germany] == ["global.wd3/Careers"]

    america = workday.load_workday_boards(str(tmp_path), country="US")
    assert [row["board"] for row in america] == ["global.wd3/Careers"]

def test_workday_honours_retry_after(monkeypatch):
    """A 429 that names a wait is obeyed rather than slept through blindly."""
    slept = []
    monkeypatch.setattr(workday.time, "sleep", lambda seconds: slept.append(seconds))

    class Response:
        status_code = 429
        headers = {"Retry-After": "7"}

        def raise_for_status(self):
            raise requests.HTTPError("429", response=self)

    monkeypatch.setattr(workday.requests, "post", lambda *a, **k: Response())

    with pytest.raises(workday.RateLimited):
        workday._request_json("POST", "https://x/jobs", 5.0, {})

    assert 7.0 in slept


def test_rate_limited_stops_paging(monkeypatch):
    """One refusal ends the board instead of paying three sleeps per page."""
    calls = []

    def fake_request(method, url, timeout, body=None):
        calls.append(body)
        if len(calls) == 1:
            return {
                "jobPostings": [{"title": "Technical Writer", "externalPath": "/job/1"}],
                "total": 5000,
            }
        raise workday.RateLimited(url)

    monkeypatch.setattr(workday, "_request_json", fake_request)
    monkeypatch.setattr(workday, "_facet_ids", lambda *a, **k: [])

    jobs = workday.fetch_workday_board(
        "acme.wd5/External", titles=["Technical Writer"], pages=5
    )

    assert len(jobs) == 1
    # No second page was requested: every list call stayed at offset 0.
    offsets = [call.get("offset") for call in calls if isinstance(call, dict)]
    assert offsets and set(offsets) == {0}
