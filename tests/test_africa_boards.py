"""African boards: the sites a Nigerian, Kenyan, South African, or Tunisian search lands on.

The four African countries that carry a national board are the four the Indeed
table already names, so these tests pin three things: which board answers for
which country, what a card parses to, and the two traps the live pages set — a
pay column that is really a posting date, and a search parameter that is ignored
without complaint.
"""

import json

import pytest
import requests
from bs4 import BeautifulSoup

from engine.sources import africa_boards, locale_boards


class _Page:
    """A stand-in for ``requests.get`` that returns one HTML body."""

    def __init__(self, text, status=200):
        self.text = text
        self.status_code = status

    def raise_for_status(self):
        if self.status_code >= 400:
            error = requests.HTTPError(str(self.status_code))
            error.response = self
            raise error


def _serve(monkeypatch, text, status=200):
    monkeypatch.setattr(africa_boards.requests, "get", lambda *a, **k: _Page(text, status=status))


def _soup(text):
    return BeautifulSoup(text, "html.parser")


# ---------------------------------------------------------------------------
# Which board serves which country
# ---------------------------------------------------------------------------


def test_each_african_board_names_its_markets():
    assert africa_boards.sites_for("NG") == ("mjm:ng",)
    assert africa_boards.sites_for("KE") == ("mjm:ke",)
    assert africa_boards.sites_for("ZA") == ("mjm:za", "cj")
    assert africa_boards.sites_for("TN") == ("tnj",)


def test_a_country_without_a_board_gets_none():
    for code in ("ML", "ET", "GH", "US", "DE", "SG"):
        assert africa_boards.sites_for(code) == ()


def test_the_gate_reads_the_country_not_the_site_name():
    assert africa_boards.serves("mjm:ng", "NG") is True
    assert africa_boards.serves("mjm:ng", "KE") is False
    assert africa_boards.serves("cj", "KE") is False
    assert africa_boards.serves("nonsense", "NG") is False


def test_one_config_key_reaches_both_africa_and_the_rest_of_the_world():
    """A profile turns on one block and gets whichever board its market has."""
    assert "mjm:ng" in locale_boards.LOCALE_SITES
    assert "ba" in locale_boards.LOCALE_SITES
    assert locale_boards.sites_for("NG") == ("mjm:ng", "jbm:ng")
    assert locale_boards.sites_for("KE") == ("mjm:ke", "jwk")
    assert locale_boards.sites_for("DE") == ("ba",)
    assert locale_boards.sites_for("SE") == ("jobtech",)


# ---------------------------------------------------------------------------
# Dates
# ---------------------------------------------------------------------------


def test_a_card_without_a_year_reads_as_the_current_one():
    from datetime import date

    assert africa_boards._dmy("2 December") == f"{date.today().year}-12-02"


def test_a_full_date_is_read_as_written():
    assert africa_boards._dmy("30 Nov 2026") == "2026-11-30"
    assert africa_boards._dmy("27 November 2025") == "2025-11-27"


def test_a_month_without_a_year_never_lands_in_the_future():
    """``27 December`` read in January means last December, not next."""
    from datetime import date

    today = date.today()
    stamp = africa_boards._dmy("27 December")
    assert stamp
    assert int(stamp[:4]) <= today.year


def test_a_string_with_no_month_reads_as_nothing():
    assert africa_boards._dmy("Posted recently") == ""
    assert africa_boards._dmy("") == ""


# ---------------------------------------------------------------------------
# MyJobMag
# ---------------------------------------------------------------------------

_MJM_CARD = """
<li class="job-list-li">
  <ul>
    <li class="job-logo"><a href="/jobs-at/sayed-farms-limited"><img alt="Sayed Farms Limited"/></a></li>
    <li class="job-info">
      <ul>
        <li class="mag-b"><h2><a href="/job/warehouses-and-logistics-manager-sayed-farms-limited">
          Warehouses &amp; Logistics Manager at Sayed Farms Limited</a></h2></li>
        <li class="job-desc">We are seeking a warehouse and distribution lead.</li>
        <li class="job-item"><ul>
          <li id="job-date">27 November</li>
          <li id="job-duration"></li>
        </ul></li>
      </ul>
    </li>
  </ul>
</li>
"""


def test_a_myjobmag_card_splits_the_title_from_the_employer():
    card = _soup(_MJM_CARD).select_one("li.job-list-li")
    row = africa_boards._mjm_row(card, "NG")

    assert row["title"] == "Warehouses & Logistics Manager"
    assert row["company"] == "Sayed Farms Limited"
    assert row["url"] == "https://www.myjobmag.com/job/warehouses-and-logistics-manager-sayed-farms-limited"
    assert row["platform"] == "MyJobMag"
    assert row["currency"] == "NGN"
    assert row["date_posted"].endswith("-11-27")


def test_the_same_card_prices_itself_in_the_market_currency():
    card = _soup(_MJM_CARD).select_one("li.job-list-li")

    assert africa_boards._mjm_row(card, "KE")["currency"] == "KES"
    assert africa_boards._mjm_row(card, "ZA")["currency"] == "ZAR"


def test_an_employer_name_with_at_in_it_keeps_its_own_words():
    card = _soup(
        '<li class="job-list-li"><h2><a href="/job/x">Buyer at Atlas at Home</a></h2></li>'
    ).select_one("li.job-list-li")

    row = africa_boards._mjm_row(card, "NG")

    assert row["title"] == "Buyer at Atlas"
    assert row["company"] == "Home"


def test_the_search_asks_the_site_of_the_profile_country(monkeypatch):
    asked = []

    def fake_get(url, **kwargs):
        asked.append(url)
        return _Page(_MJM_CARD)

    monkeypatch.setattr(africa_boards.requests, "get", fake_get)

    rows = africa_boards._mjm_search("warehouse manager", "", 25, 5, country="KE")

    assert asked == ["https://www.myjobmag.co.ke/search?q=warehouse+manager"]
    assert len(rows) == 1


# ---------------------------------------------------------------------------
# The posting page: two shapes, one reader
# ---------------------------------------------------------------------------

_MJM_POSTING_LD = """
<html><body>
<script type="application/ld+json">
{"@context":"https://schema.org","@type":"JobPosting",
 "title":"Warehouses & Logistics Manager",
 "datePosted":"2026-11-27T12:00:12+00:00",
 "description":"<p>Lead the warehouse.</p>",
 "employmentType":["FULL_TIME"],
 "hiringOrganization":{"@type":"Organization","name":"Sayed Farms Limited"},
 "jobLocation":[{"@type":"Place","address":{"@type":"PostalAddress",
   "addressLocality":"Ibadan","addressRegion":"Oyo","addressCountry":"NG"}}],
 "baseSalary":{"@type":"MonetaryAmount","value":{"@type":"QuantitativeValue",
   "minValue":450000,"maxValue":600000,"unitText":"MONTH"}}}
</script>
</body></html>
"""

_MJM_POSTING_PLAIN = """
<html><body>
<ul class="job-key-info"><li>Job Type Full Time</li><li>Qualification BA/BSc/HND</li>
<li>Experience 5 years</li><li>Location Kisumu</li>
<li>Job Field Procurement / Store-keeping / Supply Chain</li></ul>
<div class="job-description">Run the plant store and the dispatch desk.</div>
</body></html>
"""


def _detail_for(monkeypatch, text):
    _serve(monkeypatch, text)
    row = {"url": "https://www.myjobmag.com/job/x", "company": "", "location": ""}
    return africa_boards._mjm_detail(row, 5)[0]


def test_a_schema_posting_gives_the_city_the_country_and_the_pay(monkeypatch):
    row = _detail_for(monkeypatch, _MJM_POSTING_LD)

    assert row["location"] == "Ibadan, Oyo, NG"
    assert row["company"] == "Sayed Farms Limited"
    assert row["min_amount"] == 450000
    assert row["max_amount"] == 600000
    assert row["salary_period"] == "month"
    assert "Lead the warehouse" in row["description"]


def test_a_page_without_a_schema_block_still_names_the_city(monkeypatch):
    """The Kenyan site publishes no ``JobPosting``; the city sits in a text line."""
    _serve(monkeypatch, _MJM_POSTING_PLAIN)
    row = {"url": "https://www.myjobmag.co.ke/job/x", "company": "SunCulture", "location": ""}

    filled = africa_boards._mjm_detail(row, 5)[0]

    assert filled["location"] == "Kisumu, Kenya"


def test_a_field_next_to_location_is_not_swallowed_by_it():
    town = africa_boards._key_info(
        "Job Type Full Time Experience 5 years Location Kisumu Job Field Supply Chain",
        "Location",
        ("Job Field", "Job Type", "Qualification", "Experience", "Salary"),
    )

    assert town == "Kisumu"


# ---------------------------------------------------------------------------
# CareerJunction
# ---------------------------------------------------------------------------

_CJ_PAID = """
<div class="module job-result" jobid="2647677">
  <div class="job-result-title">
    <h2><a href="/warehouse-manager-job-2647677.aspx">Warehouse Manager</a></h2>
    <h3><a href="/companies/37564/fusion-personnel">Fusion Personnel</a></h3>
  </div>
  <div class="job-result-overview">R50,000 - R55,000 per month Permanent Intermediate position
    Durban (Durban CBD) Posted 30 Nov 2026 Expires in 27 days Job 2647677 - Ref JHB006432</div>
</div>
"""

_CJ_UNPAID = """
<div class="module job-result" jobid="2647687">
  <div class="job-result-title">
    <h2><a href="/team-leader-job-2647687.aspx">Warehouse Team Leader [REF: 24834]</a></h2>
    <h3><a href="/companies/1/sinakho">Sinakho Staffshop</a></h3>
  </div>
  <div class="job-result-overview">Permanent Senior position Midrand Posted 01 Dec 2026
    Expires in 20 days Job 2647687 - Ref 24834</div>
</div>
"""


def test_a_rand_range_is_read_from_the_printed_pay():
    row = africa_boards._cj_row(_soup(_CJ_PAID).select_one(".job-result"))

    assert row["min_amount"] == 50000
    assert row["max_amount"] == 55000
    assert row["salary_period"] == "month"
    assert row["currency"] == "ZAR"


def test_a_card_without_pay_never_reads_the_date_as_a_salary():
    """``Posted 30 Nov 2026 ... Job 2647687`` used to become a 2-million-rand job."""
    row = africa_boards._cj_row(_soup(_CJ_UNPAID).select_one(".job-result"))

    assert row["min_amount"] == 0
    assert row["max_amount"] == 0
    assert row["date_posted"] == "2026-12-01"


def test_the_city_and_the_country_arrive_together():
    row = africa_boards._cj_row(_soup(_CJ_PAID).select_one(".job-result"))

    assert row["location"] == "Durban (Durban CBD), South Africa"


def test_the_posting_url_is_absolute():
    row = africa_boards._cj_row(_soup(_CJ_PAID).select_one(".job-result"))

    assert row["url"] == "https://www.careerjunction.co.za/warehouse-manager-job-2647677.aspx"


# ---------------------------------------------------------------------------
# Tanitjobs
# ---------------------------------------------------------------------------

_TNJ_CARD = """
<div class="sj-job-card" id="2061447">
  <div class="sj-card-content">
    <div class="sj-card-title"><a href="https://www.tanitjobs.com/job/2061447/charge-h-f-tunis/">
      Assistant(e) logistique (H/F) | Tunis</a></div>
    <div class="sj-card-company"><a href="https://www.tanitjobs.com/job/2061447/charge-h-f-tunis/">
      SMDP</a><span class="sj-sep">·</span> Tunis, Tunis, Tunisie</div>
    <div class="sj-card-desc">Gestion des stocks et planification des tournees.</div>
  </div>
</div>
"""


def test_a_tunisian_card_splits_the_title_from_the_city():
    row = africa_boards._tnj_row(_soup(_TNJ_CARD).select_one(".sj-job-card"))

    assert row["title"] == "Assistant(e) logistique (H/F)"
    assert row["company"] == "SMDP"
    assert row["location"] == "Tunis, Tunis, Tunisie"
    assert row["currency"] == "TND"
    assert row["id"] == "2061447"


def test_the_search_uses_the_parameter_the_site_actually_reads(monkeypatch):
    """``?q=`` is accepted and ignored, so the form's own parameter is sent."""
    asked = []

    def fake_get(url, **kwargs):
        asked.append(url)
        return _Page(f"<div>{_TNJ_CARD}</div>")

    monkeypatch.setattr(africa_boards.requests, "get", fake_get)

    africa_boards._tnj_search("logistique", "", 25, 5)

    assert asked == [
        "https://www.tanitjobs.com/jobs/?action=search&keywords%5Ball_words%5D=logistique"
    ]


# ---------------------------------------------------------------------------
# The shared reader honors the budget
# ---------------------------------------------------------------------------


def test_the_detail_budget_belongs_to_the_sweep(monkeypatch):
    calls = []

    def fake_get(url, **kwargs):
        calls.append(url)
        return _Page(_MJM_CARD)

    monkeypatch.setattr(africa_boards.requests, "get", fake_get)

    rows = locale_boards.fetch_locale_site(
        "mjm:ng", "warehouse manager", "NG", titles=["warehouse"], detail_pages=True, max_details=1
    )

    assert rows
    # One search page, then at most one posting page.
    assert len(calls) == 2


def test_a_refused_request_raises_instead_of_returning_nothing(monkeypatch):
    """A 403 is recorded as a board failure, not as a market with no jobs."""
    _serve(monkeypatch, "no", status=403)

    with pytest.raises(requests.HTTPError):
        africa_boards._cj_search("warehouse manager", "", 25, 5)
