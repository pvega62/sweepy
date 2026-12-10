"""World boards: ten national sites, one per market, added to the locale registry.

These tests pin the three things a board reader can get wrong: which country a
board answers for, what a card parses to, and the shape of the request the site
actually accepts. Two traps get their own tests — Jobberman's badge row, where
the employer sits in a ``span`` that looks like a location, and Jobs WA's Turbo
Stream, whose text nodes read as empty inside a ``<template>``.
"""

import json

import pytest
import requests
from bs4 import BeautifulSoup

from engine.sources import locale_boards, world_boards


class _Page:
    """A stand-in for ``requests.get`` that returns one body."""

    def __init__(self, text, status=200):
        self.text = text
        self.status_code = status
        self.headers = {"Content-Type": "text/html"}

    def raise_for_status(self):
        if self.status_code >= 400:
            error = requests.HTTPError(str(self.status_code))
            error.response = self
            raise error

    def json(self):
        return json.loads(self.text)


def _record(monkeypatch, texts, calls=None):
    """Serve one body per call, in order, and keep the requests."""
    queue = list(texts)

    def _get(url, *args, **kwargs):
        if calls is not None:
            calls.append({"url": url, "kwargs": kwargs})
        return _Page(queue.pop(0))

    monkeypatch.setattr(world_boards.requests, "get", _get)


def _soup(html):
    return BeautifulSoup(html, "html.parser")


# ---------------------------------------------------------------------------
# Which board serves which market
# ---------------------------------------------------------------------------


def test_each_world_board_names_its_market():
    assert world_boards.sites_for("SE") == ("jobtech",)
    assert world_boards.sites_for("GB") == ("reed",)
    assert world_boards.sites_for("CA") == ("jobbank", "talentca", "eluta", "alberta")
    assert world_boards.sites_for("CO") == ("elempleo",)
    assert world_boards.sites_for("BR") == ("empregos",)
    assert world_boards.sites_for("AE") == ("bayt",)
    assert world_boards.sites_for("GH") == ("jbm:gh",)
    assert world_boards.sites_for("NG") == ("jbm:ng",)
    assert world_boards.sites_for("KE") == ("jwk",)
    assert world_boards.sites_for("AU") == ("jobswa", "ethical", "qldjob")
    assert world_boards.sites_for("US") == ("bandana",)


def test_the_registry_covers_six_continents():
    covered = {spec["market"] for spec in world_boards.WORLD_SITES.values()}
    for market in (
        "Sweden", "United Kingdom", "Canada", "Colombia", "United Arab Emirates",
        "Ghana", "Kenya", "Western Australia", "Australia", "Queensland",
        "Alberta", "United States",
    ):
        assert market in covered


def test_a_country_without_a_board_gets_none():
    for code in ("MX", "FR", "ES", "PL", "TH", "TN"):
        assert world_boards.sites_for(code) == ()


def test_the_gate_reads_the_country_not_the_site_name():
    assert world_boards.serves("reed", "GB") is True
    assert world_boards.serves("reed", "IE") is False
    assert world_boards.serves("jbm:gh", "NG") is False
    assert world_boards.serves("jbm:ng", "NG") is True
    assert world_boards.serves("nope", "GB") is False


def test_every_world_board_reaches_the_one_locale_registry():
    for name in world_boards.WORLD_SITES:
        assert name in locale_boards.LOCALE_SITES
        assert locale_boards.serves(name, locale_boards.LOCALE_SITES[name]["countries"][0])


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def test_a_swedish_title_becomes_a_folded_slug():
    assert world_boards._slug("Säljare") == "saljare"
    assert world_boards._slug("Sales  Assistant") == "sales-assistant"
    assert world_boards._slug("Vendedor / Comercial") == "vendedor-comercial"


def test_a_card_date_reads_the_two_shapes_the_boards_print():
    assert world_boards._month_day("28 October") == "2026-10-28"
    assert world_boards._month_day("November 27, 2026") == "2026-11-27"


def test_a_relative_date_is_counted_back_from_today():
    from datetime import date, timedelta

    assert world_boards._ago("Posted 5 days ago") == (date.today() - timedelta(days=5)).isoformat()
    assert world_boards._ago("Hace 1 semana") == (date.today() - timedelta(days=7)).isoformat()
    assert world_boards._ago("no date here") == ""


def test_a_pay_string_reads_two_figures_and_a_period():
    assert world_boards._money("£26,400 - £55,000 per annum", floor=1000) == (26400.0, 55000.0)
    assert world_boards._money("$17.95 hourly", floor=1) == (17.95, 17.95)
    assert world_boards._money("Job 2647677", floor=1000) == (2647677.0, 2647677.0)
    assert world_boards._period("£26,400 - £55,000 per annum") == "year"
    assert world_boards._period("CA$60,000.00 yearly") == "year"


# ---------------------------------------------------------------------------
# Sweden
# ---------------------------------------------------------------------------


def test_a_swedish_hit_carries_its_town_employer_and_body():
    row = world_boards._jobtech_row(
        {
            "id": "31802875",
            "headline": "Säljare",
            "webpage_url": "https://arbetsformedlingen.se/platsbanken/annonser/31802875",
            "publication_date": "2026-12-01T20:42:50",
            "description": {"text": "Erfaren företagssäljare sökes"},
            "employer": {"name": "Svensk Byggsolution AB", "workplace": "Distans"},
            "workplace_address": {"municipality": "Skövde", "region": "Västra Götalands län", "country": "Sverige"},
            "workplace_model": {"label": "Distansarbete"},
            "occupation": {"label": "Företagssäljare"},
            "employment_type": {"label": "Tillsvidareanställning"},
        }
    )
    assert row["title"] == "Säljare"
    assert row["location"] == "Skövde, Västra Götalands län, Sverige"
    assert row["company"] == "Svensk Byggsolution AB"
    assert row["date_posted"] == "2026-12-01"
    assert row["currency"] == "SEK"
    assert row["remote"] is True


def test_a_swedish_search_asks_the_public_api(monkeypatch):
    calls = []
    _record(monkeypatch, [json.dumps({"hits": [{"id": "1", "headline": "Säljare"}]})], calls)
    rows = world_boards._jobtech_search("säljare", "", 20, 20)
    assert len(rows) == 1
    assert calls[0]["url"] == "https://jobsearch.api.jobtechdev.se/search"
    assert calls[0]["kwargs"]["params"]["q"] == "säljare"


# ---------------------------------------------------------------------------
# Britain
# ---------------------------------------------------------------------------

_REED_CARD = """
<article data-id="job55764193" data-qa="job-card">
  <span>Job hidden. <button>Undo</button></span>
  <h2><a href="/jobs/field-sales-executive/55764193?source=searchResults" title="Field Sales Executive">Field Sales Executive</a></h2>
  <div data-qa="job-posted-by">28 October by Charity Link</div>
  <ul>
    <li data-qa="job-metadata-salary">£26,400 - £55,000 per annum</li>
    <li data-qa="job-metadata-location">Bromley, Kent</li>
  </ul>
</article>
"""


def test_a_reed_card_carries_the_pay_the_town_and_the_poster():
    row = world_boards._reed_row(_soup(_REED_CARD).select_one("article"))
    assert row["title"] == "Field Sales Executive"
    assert row["company"] == "Charity Link"
    assert row["location"] == "Bromley, Kent"
    assert row["date_posted"] == "2026-10-28"
    assert (row["min_amount"], row["max_amount"]) == (26400.0, 55000.0)
    assert row["salary_period"] == "year"
    assert row["currency"] == "GBP"
    assert row["url"] == "https://www.reed.co.uk/jobs/field-sales-executive/55764193"


def test_a_reed_search_asks_for_the_slug_the_site_publishes(monkeypatch):
    calls = []
    _record(monkeypatch, [_REED_CARD], calls)
    rows = world_boards._reed_search("sales assistant", "London", 25, 20)
    assert "/jobs/sales-assistant-jobs" in calls[0]["url"]
    assert len(rows) == 1


# ---------------------------------------------------------------------------
# Canada
# ---------------------------------------------------------------------------

_JOBBANK_ARTICLE = """
<article class="action-buttons" id="article-50817743">
  <a class="resultJobItem" href="/jobsearch/jobposting/50817743;jsessionid=ABC.jobsearch76?source=searchresults">
    <h3 class="title"><span class="noctitle">sales associate</span></h3>
    <ul>
      <li class="date">November 27, 2026</li>
      <li class="business">Kognitive Sales Solutions</li>
      <li class="location"><span class="wb-inv">Location</span> Ottawa (ON)</li>
      <li class="salary"><span class="fa fa-dollar"></span> Salary $17.95 hourly</li>
    </ul>
  </a>
</article>
"""


def test_a_job_bank_card_drops_the_label_and_the_session_id():
    row = world_boards._jobbank_row(_soup(_JOBBANK_ARTICLE).select_one("article"))
    assert row["title"] == "sales associate"
    assert row["company"] == "Kognitive Sales Solutions"
    assert row["location"] == "Ottawa (ON)"
    assert "jsessionid" not in row["url"]
    assert row["url"].endswith("/jobsearch/jobposting/50817743?source=searchresults")
    assert row["date_posted"] == "2026-11-27"
    assert row["currency"] == "CAD"


def test_a_job_bank_search_sends_the_word_the_site_reads(monkeypatch):
    calls = []
    _record(monkeypatch, [_JOBBANK_ARTICLE], calls)
    world_boards._jobbank_search("sales associate", "Toronto", 25, 20)
    assert calls[0]["kwargs"]["params"] == {"searchstring": "sales associate", "locationstring": "Toronto"}


_TALENT_CARD = """
<article class="JobCard_card__TSiPB">
  <div class="JobCard_heading__7POIz">
    <h2 class="JobCard_title__X32Qk">Sales Representative</h2>
    <address class="JobCard_meta__yPOkr">
      <span class="JobCard_company__NmRol">The ML Group</span>
      <span class="JobCard_location__nmTtw">Toronto, ON, Canada</span>
    </address>
  </div>
  <div class="JobCard_body__Q46Ym">
    <svg><title>CA$60,000.00 yearly</title></svg>
    <a href="/view?id=645906804131176456">See more</a>
  </div>
</article>
"""


def test_a_talent_card_reads_the_pay_from_the_icon_label():
    row = world_boards._talent_row(_soup(_TALENT_CARD).select_one("article"))
    assert row["title"] == "Sales Representative"
    assert row["company"] == "The ML Group"
    assert row["location"] == "Toronto, ON, Canada"
    assert row["min_amount"] == 60000.0
    assert row["salary_period"] == "year"
    assert row["url"] == "https://ca.talent.com/view?id=645906804131176456"


# ---------------------------------------------------------------------------
# Colombia and Brazil
# ---------------------------------------------------------------------------

_ELEMPLEO_CARD = """
<div class="col-md-7 p-0 list-unstyled result-info m-0">
  <div class="col-md-12 p-0">
    <h2 class="h4 item-title ee-mod m-0"><a href="/co/ofertas-trabajo/vendedor-comercial-1886802201">Vendedor comercial</a></h2>
  </div>
  <h3 class="company-name-text"><span class="info-company-name js-offer-company">ATCG DE COLOMBIA S.A.S</span></h3>
  <span class="info-publish-date js-offer-date">Hace 1 semana</span>
</div>
"""


def test_a_colombian_card_carries_the_employer_and_a_relative_date():
    row = world_boards._elempleo_row(_soup(_ELEMPLEO_CARD).select_one("div.result-info"))
    assert row["title"] == "Vendedor comercial"
    assert row["company"] == "ATCG DE COLOMBIA S.A.S"
    assert row["currency"] == "COP"
    assert row["id"] == "1886802201"
    assert row["date_posted"]


def test_a_colombian_search_puts_the_word_in_the_path(monkeypatch):
    calls = []
    _record(monkeypatch, [_ELEMPLEO_CARD], calls)
    world_boards._elempleo_search("vendedor comercial", "", 25, 20)
    assert calls[0]["url"] == "https://www.elempleo.com/co/ofertas-empleo/trabajo-vendedor-comercial"


_EMPREGOS_CARD = """
<div class="cmp-job-card-area-expand p-6">
  <h2><span>Vendedor</span></h2>
  <h3><a href="https://empregos.com.br/empresa/rh-curitiba/e-457649">Rh curitiba</a></h3>
  <a href="/vaga/12067793/vendedor-em-curitiba-pr">Mais detalhes</a>
</div>
"""


def test_a_brazilian_card_carries_the_employer_and_a_clean_url():
    row = world_boards._empregos_row(_soup(_EMPREGOS_CARD).select_one("div.cmp-job-card-area-expand"))
    assert row["title"] == "Vendedor"
    assert row["company"] == "Rh curitiba"
    assert row["id"] == "12067793"
    assert row["url"] == "https://www.empregos.com.br/vaga/12067793/vendedor-em-curitiba-pr"
    assert row["currency"] == "BRL"


# ---------------------------------------------------------------------------
# United Arab Emirates
# ---------------------------------------------------------------------------

_BAYT_CARD = """
<li class="col is-12 p0 bb p20x p10y has-pointer-d" data-job-id="5510912">
  <div class="row is-m no-wrap v-align-center">
    <h2 class="t-large-d"><a href="/en/uae/jobs/supermarket-sales-assistant-5510912/" title="Supermarket Sales Assistant">Supermarket Sales Assistant</a></h2>
    <div class="job-company-location-wrapper"><a href="/en/company/al-basateen-al-syria-2306658/">Al Basateen Al Syria</a></div>
  </div>
  <div class="jb-descr"><span>Summary:</span> Stocking and serving customers.</div>
  <dl>
    <dt class="jb-label-location"><a><span>Sharjah</span></a>, <a><span>UAE</span></a></dt>
    <dt class="jb-label-salary">AED 1,836 - 3,673</dt>
  </dl>
</li>
"""


def test_an_emirati_card_reads_the_city_the_country_and_the_pay():
    row = world_boards._bayt_row(_soup(_BAYT_CARD).select_one("li.has-pointer-d"))
    assert row["title"] == "Supermarket Sales Assistant"
    assert row["company"] == "Al Basateen Al Syria"
    assert row["location"] == "Sharjah, UAE"
    assert (row["min_amount"], row["max_amount"]) == (1836.0, 3673.0)
    assert row["salary_period"] == "month"
    assert row["currency"] == "AED"


# ---------------------------------------------------------------------------
# Ghana and Nigeria
# ---------------------------------------------------------------------------

_JOBERMAN_CARD = """
<article data-cy="listing-cards-components">
  <h3><a data-cy="listing-title-link" href="https://www.jobberman.com.gh/listings/truck-sales-executive-jq8xvw" title="Truck Sales Executive">Truck Sales Executive</a></h3>
  <p><span class="truncate text-text-secondary">HP Automotive Ghana Limited</span></p>
  <span>Featured</span>
  <span>Posted 5 days ago</span>
  <span>Accra &amp; Tema Region</span>
  <span>Full Time</span>
  <span>Confidential</span>
</article>
"""


def test_a_jobberman_card_never_reads_the_employer_as_the_town():
    row = world_boards._jobberman_row(
        _soup(_JOBERMAN_CARD).select_one("article"), "https://www.jobberman.com.gh", "GHS"
    )
    assert row["title"] == "Truck Sales Executive"
    assert row["company"] == "HP Automotive Ghana Limited"
    assert row["location"] == "Accra & Tema Region"
    assert row["job_type"] == "Full Time"
    assert row["currency"] == "GHS"
    assert row["date_posted"]


def test_each_jobberman_site_asks_its_own_host(monkeypatch):
    calls = []
    _record(monkeypatch, [_JOBERMAN_CARD, _JOBERMAN_CARD], calls)
    world_boards._jobberman_search_for("GH")("sales", "", 25, 20)
    world_boards._jobberman_search_for("NG")("sales", "", 25, 20)
    assert calls[0]["url"] == "https://www.jobberman.com.gh/jobs"
    assert calls[1]["url"] == "https://www.jobberman.com/jobs"


# ---------------------------------------------------------------------------
# Kenya
# ---------------------------------------------------------------------------

_JWK_CARD = """
<li class="job job-featured">
  <div id="titlo"><strong><a href="https://jobwebkenya.com/jobs/sales-manager-nairobi-9/">Sales Manager at Acme Kenya</a></strong></div>
  <span class="jtype full-time">Full-Time</span>
  <div id="exc">Lead the sales team across the coast.</div>
  <div id="location"><strong>Location:</strong> Kenya</div>
  <div id="date"><span class="year">01/Dec/2026</span></div>
</li>
"""


def test_a_kenyan_card_reads_the_employer_out_of_the_title():
    row = world_boards._jwk_row(_soup(_JWK_CARD).select_one("li.job"))
    assert row["title"] == "Sales Manager"
    assert row["company"] == "Acme Kenya"
    assert row["location"] == "Kenya"
    assert row["date_posted"] == "2026-12-01"
    assert row["job_type"] == "Full-Time"
    assert row["currency"] == "KES"


# ---------------------------------------------------------------------------
# Western Australia
# ---------------------------------------------------------------------------

_WA_SHELL = """
<html><body><form action="https://search.jobs.wa.gov.au/jobs/search">
  <input type="hidden" name="block_uid" value="BLOCK" />
  <input type="hidden" name="block_index" value="0" />
  <input type="hidden" name="page_row_uid" value="ROW" />
  <input type="hidden" name="page_row_index" value="1" />
  <input type="hidden" name="page_version_uid" value="VERSION" />
</form></body></html>
"""

_WA_FRAGMENT = """
<turbo-stream action="replace" targets=".job-search-results-form"><template>
  <form class="job-search-results-form"></form>
  <article class="col-12 job-search-results-card-col">
    <h3 class="card-title job-search-results-card-title"><a href="https://search.jobs.wa.gov.au/jobs/shop-supervisor-perth">Shop Supervisor</a></h3>
    <span class="job-component-department"><span>Department of Justice</span></span>
    <span class="job-component-employment-type"><span>Permanent - Full Time</span></span>
    <span class="job-component-closing-at"><span>Closing at: Dec 6 2026 - 17:00 AWST</span></span>
  </article>
</template></turbo-stream>
"""


def test_the_turbo_stream_text_nodes_survive_the_template(monkeypatch):
    """A parser reads the text inside ``<template>`` as empty, so it is unwrapped."""
    _record(monkeypatch, [_WA_SHELL, _WA_FRAGMENT])
    rows = world_boards._wa_search("sales", "", 25, 20)
    assert len(rows) == 1
    assert rows[0]["title"] == "Shop Supervisor"
    assert rows[0]["company"] == "Department of Justice"
    assert rows[0]["job_type"] == "Permanent - Full Time"
    assert rows[0]["url"] == "https://search.jobs.wa.gov.au/jobs/shop-supervisor-perth"


def test_the_jobs_wa_reader_sends_the_form_shape_and_asks_for_the_fragment(monkeypatch):
    calls = []
    _record(monkeypatch, [_WA_SHELL, _WA_FRAGMENT], calls)
    world_boards._wa_search("sales", "", 25, 20)
    assert len(calls) == 2
    second = calls[1]
    assert second["kwargs"]["params"]["block_uid"] == "BLOCK"
    assert second["kwargs"]["params"]["page_version_uid"] == "VERSION"
    assert second["kwargs"]["params"]["query"] == "sales"
    assert second["kwargs"]["headers"]["Accept"] == "text/vnd.turbo-stream.html"


# ---------------------------------------------------------------------------
# The registry gate
# ---------------------------------------------------------------------------


def test_a_british_profile_never_pays_for_a_swedish_request(monkeypatch):
    calls = []
    _record(monkeypatch, [_REED_CARD], calls)
    rows = locale_boards.fetch_locale_site("jobtech", "säljare", "GB", "London", timeout=20, titles=["säljare"])
    assert rows == []
    assert calls == []


def test_a_slow_board_reads_with_its_own_timeout(monkeypatch):
    """Bayt answers in 11 seconds warm and 23 cold, so 20 was too short."""
    calls = []
    _record(monkeypatch, [_BAYT_CARD], calls)

    rows = locale_boards.fetch_locale_site("bayt", "sales", "AE", titles=["sales"])

    assert locale_boards.site_timeout("bayt") == 45
    assert calls[0]["kwargs"]["timeout"] == 45
    assert [row["title"] for row in rows] == ["Supermarket Sales Assistant"]


def test_the_shared_default_still_governs_a_board_without_its_own_clock():
    assert locale_boards.site_timeout("reed") == 20
    assert locale_boards.site_timeout("no-such-board") == 20


_WA_CHALLENGE = """
<!DOCTYPE html>
<html><head><title></title>
<script type="text/javascript">
window.awsWafCookieDomainList = ['rec-marketing.dc2.pageuppeople.com'];
window.gokuProps = {"key": "AQIDAHjcYu", "iv": "D54j9wBYEQAACWxL"};
</script>
</head><body></body></html>
"""


def test_a_bot_check_is_named_instead_of_read_as_an_empty_market(monkeypatch):
    """A 202 challenge parses as zero cards, which reads as "no postings"."""
    _record(monkeypatch, [_WA_CHALLENGE])

    with pytest.raises(RuntimeError, match="WAF challenge"):
        world_boards._wa_search("sales", "", 25, 20)


def test_a_jobs_wa_search_still_parses_a_plain_page(monkeypatch):
    """The guard must not fire on a normal answer that happens to be short."""
    _record(monkeypatch, [_WA_SHELL, _WA_FRAGMENT])

    rows = world_boards._wa_search("sales", "", 25, 20)

    assert [row["title"] for row in rows] == ["Shop Supervisor"]


_WA_CARD_FIELDS = """
<article class="col-12 job-search-results-card-col">
  <h3 class="card-title"><a href="https://search.jobs.wa.gov.au/jobs/shop-supervisor-perth">Shop Supervisor</a></h3>
  <span class="job-component-department"><span>Western Australian Museum</span></span>
  <li class="job-component-icon-and-text job-component-dropdown-field-5">From $60,000</li>
  <li class="job-component-icon-and-text job-component-dropdown-field-9">WA Museum Boola Bardip, Perth</li>
</article>
"""


def test_a_jobs_wa_card_names_the_town_the_pay_and_the_department():
    row = world_boards._wa_row(_soup(_WA_CARD_FIELDS).select_one("article"))

    assert row["location"] == "Perth, WA, Australia"
    assert (row["min_amount"], row["max_amount"]) == (60000.0, 60000.0)
    assert row["salary_period"] == "year"
    assert row["company"] == "Western Australian Museum"


def test_a_jobs_wa_register_names_the_state_instead_of_a_town():
    assert world_boards._wa_place("Perth") == "Perth, WA, Australia"
    assert world_boards._wa_place("Mount Claremont/Joondalup") == "Mount Claremont, WA, Australia"
    assert world_boards._wa_place("Perth/Regional") == "Perth, WA, Australia"
    assert world_boards._wa_place("Various") == "Western Australia, Australia"
    assert world_boards._wa_place("") == "Western Australia, Australia"


# ---------------------------------------------------------------------------
# The second gate: a state board answers for one state
# ---------------------------------------------------------------------------


def test_a_state_board_reads_its_own_state_and_no_other():
    """Jobs WA is Western Australia's board, and it declared only ``AU``."""
    assert locale_boards.serves_place("jobswa", "AU", "Perth, Australia") is True
    assert locale_boards.serves_place("jobswa", "AU", "Perth, Western Australia") is True
    assert locale_boards.serves_place("jobswa", "AU", "Bunbury, Australia") is True
    assert locale_boards.serves_place("jobswa", "AU", "Sydney, Australia") is False
    assert locale_boards.serves_place("jobswa", "AU", "Melbourne, Australia") is False
    assert locale_boards.serves_place("jobswa", "AU", "Brisbane, Australia") is False


def test_a_place_the_tables_cannot_put_keeps_the_board():
    """An unknown town must not lose a market the code cannot prove is elsewhere."""
    assert locale_boards.place_state("Nowheretown, Australia", "AU") == ""
    assert locale_boards.serves_place("jobswa", "AU", "Nowheretown, Australia") is True


def test_the_state_comes_from_the_name_or_the_city_table():
    assert locale_boards.place_state("Perth, Western Australia", "AU") == "WA"
    assert locale_boards.place_state("Sydney, Australia", "AU") == "NSW"
    assert locale_boards.place_state("Melbourne, Australia", "AU") == "VIC"


def test_a_country_board_is_not_gated_by_state():
    """Reed serves Britain whole, so a Glasgow profile still reads it."""
    assert locale_boards.serves_place("reed", "GB", "Glasgow, United Kingdom") is True
    assert locale_boards.serves_place("reed", "GB", "London, United Kingdom") is True


# ---------------------------------------------------------------------------
# Australia: Ethical Jobs
# ---------------------------------------------------------------------------

_ETHICAL_TILE = """
<div data-testid="search-result-tile">
  <a href="/members/the3bees/farmers-market-honey-sales-brisbane?keywords=sales">
    <div>Featured</div>
    <div>
      <div><div>
        <h2>Farmers Market - Honey Sales - Brisbane</h2>
        <div>The 3 Bees</div>
      </div></div>
      <div><div><div>
        <div><svg><title>Job location</title></svg></div>
        <p>Brisbane &amp; Gold Coast</p>
        <p>&gt; CBD &amp; Inner Suburbs Brisbane</p>
      </div></div></div>
    </div>
    <p>Working in a fun community-based environment selling raw amazing honey.</p>
    <div><p>Save</p></div>
  </a>
</div>
"""

_ETHICAL_SINGLE_TOWN = """
<div data-testid="search-result-tile">
  <a href="/members/wildlifeacoustics/inside-sales-representative?keywords=sales">
    <div>
      <div><div>
        <h2>Inside Sales Representative</h2>
        <div>Wildlife Acoustics</div>
      </div></div>
      <div><div><div>
        <div><svg><title>Job location</title></svg></div>
        <p>Sydney</p>
      </div></div></div>
    </div>
    <p>Sell bioacoustics recorders across Australia and New Zealand.</p>
    <div><p>5 days left to apply</p><p>Save</p></div>
  </a>
</div>
"""


def test_an_ethical_jobs_card_reads_the_employer_the_region_and_the_body():
    row = world_boards._ethical_row(_soup(_ETHICAL_TILE).select_one("[data-testid='search-result-tile']"))

    assert row["title"] == "Farmers Market - Honey Sales - Brisbane"
    assert row["company"] == "The 3 Bees"
    assert row["location"] == "CBD & Inner Suburbs Brisbane, Brisbane & Gold Coast, Australia"
    assert row["url"] == "https://www.ethicaljobs.com.au/members/the3bees/farmers-market-honey-sales-brisbane"
    assert row["currency"] == "AUD"
    assert row["description"].startswith("Working in a fun community-based environment")
    assert row["id"] == "farmers-market-honey-sales-brisbane"


def test_the_save_control_and_the_countdown_never_become_the_body():
    row = world_boards._ethical_row(_soup(_ETHICAL_SINGLE_TOWN).select_one("[data-testid='search-result-tile']"))

    assert row["location"] == "Sydney, Australia"
    assert row["description"] == "Sell bioacoustics recorders across Australia and New Zealand."


def test_an_ethical_jobs_search_sends_the_word_the_site_indexes(monkeypatch):
    """`keywords=sales associate` answered zero tiles; `keywords=sales` answered thirty."""
    calls = []
    _record(monkeypatch, [_ETHICAL_TILE], calls)

    rows = world_boards._ethical_search("sales", "Sydney", 25, 20)

    assert calls[0]["url"] == world_boards._ETHICAL_SEARCH
    assert calls[0]["kwargs"]["params"] == {"keywords": "sales"}
    assert [row["title"] for row in rows] == ["Farmers Market - Honey Sales - Brisbane"]
    assert locale_boards.searches_head_word("ethical") is True


# ---------------------------------------------------------------------------
# Queensland: SmartJobs
# ---------------------------------------------------------------------------

_QLD_CARD = """
<ol class="search-results jobs"><li>
  <h3>
    <a href="jncustomsearch.viewFullSingle?in_organid=14904&amp;in_jnCounter=223220356">
      <span class="result-title"><strong>Cook</strong> , Queensland Health</span>
    </a>
    <span class="type">Permanent Full-time</span>
  </h3>
  <ul class="location"><li><strong class="locality">Brisbane - North</strong></li></ul>
  <div class="search-description">
    <img alt="Metro North Health recruitment banner" src="banner.jpg" />
    A permanent full-time opportunity to prepare meals.
  </div>
  <div class="meta">
    <strong class="grade">OO3</strong>
    <span class="salary"><script>sal1 =  '71568'; sal2 =  ''; sal3 =  ''; sal4 =  '';</script></span>
    <time class="date-closes" datetime="2026-12-16T23:59:59+10:00">closes 16-Dec-2026</time>
  </div>
</li></ol>
"""


def test_a_queensland_card_reads_the_department_the_pay_and_the_closing_date():
    row = world_boards._qld_row(_soup(_QLD_CARD).select_one("ol.search-results.jobs > li"))

    assert row["title"] == "Cook"
    assert row["company"] == "Queensland Health"
    assert row["location"] == "Brisbane, QLD, Australia"
    assert row["job_type"] == "Permanent Full-time"
    assert (row["min_amount"], row["max_amount"]) == (71568.0, 71568.0)
    assert row["salary_period"] == "year"
    assert row["currency"] == "AUD"
    assert "prepare meals" in row["description"]
    assert row["description"].endswith("Closes 2026-12-16.")
    assert row["url"].endswith("jncustomsearch.viewFullSingle?in_organid=14904&in_jnCounter=223220356")


def test_a_queensland_district_reads_as_a_place_not_as_a_tail():
    assert world_boards._qld_place("Brisbane - North") == "Brisbane, QLD, Australia"
    assert world_boards._qld_place("Townsville region") == "Townsville, QLD, Australia"
    assert world_boards._qld_place("Central West Qld") == "Central West, QLD, Australia"
    assert world_boards._qld_place("") == "Queensland, Australia"


def test_a_queensland_search_sends_the_position_field_not_the_ignored_keyword(monkeypatch):
    """`in_keyword=xyzzy` returned the same 1,912 postings as no keyword at all."""
    calls = []
    _record(monkeypatch, [_QLD_CARD], calls)

    rows = world_boards._qld_search("cleaner", "Brisbane", 25, 20)

    params = calls[0]["kwargs"]["params"]
    assert params["in_position"] == "cleaner"
    assert params["in_organid"] == "14904"
    assert "in_keyword" not in params
    assert [row["title"] for row in rows] == ["Cook"]


# ---------------------------------------------------------------------------
# The Australian boards behind the gate
# ---------------------------------------------------------------------------


def test_ethical_jobs_answers_for_the_national_market_and_queensland_does_not():
    assert locale_boards.serves_place("ethical", "AU", "Sydney, Australia") is True
    assert locale_boards.serves_place("ethical", "AU", "Melbourne, Australia") is True
    assert locale_boards.serves_place("ethical", "AU", "Perth, Australia") is True
    assert locale_boards.serves_place("qldjob", "AU", "Brisbane, Australia") is True
    assert locale_boards.serves_place("qldjob", "AU", "Cairns, Australia") is True
    assert locale_boards.serves_place("qldjob", "AU", "Sydney, Australia") is False
    assert locale_boards.serves_place("qldjob", "AU", "Perth, Australia") is False


_NZ_HTML = """
<table>
<tr>
 <td class="job_title">
  <div class="position">
   <a href="jncustomsearch.viewFullSingle?in_organid=16563&amp;in_jnCounter=226739139">
    Senior Advisor - Policy
   </a>
  </div>
  <div>at NZ Police</div>
  <div class="highlight Fixed Term"></div>
 </td>
 <td class="job_location">Wellington</td>
 <td class="job_listed">02-Dec-2026</td>
 <td class="job_closing">10-Dec-2026</td>
</tr>
</table>
"""


def test_nzgovt_parses_government_table_rows(monkeypatch):
    class _Resp:
        status_code = 200
        text = _NZ_HTML

        def raise_for_status(self):
            return None

    monkeypatch.setattr(world_boards.requests, "get", lambda *a, **k: _Resp())
    rows = world_boards._nz_search("advisor", "Wellington, New Zealand", 10, 35)

    assert len(rows) == 1
    assert rows[0]["title"] == "Senior Advisor - Policy"
    assert rows[0]["company"] == "NZ Police"
    assert rows[0]["location"] == "Wellington, New Zealand"
    assert rows[0]["date_posted"] == "2026-12-02"
    assert rows[0]["currency"] == "NZD"
    assert rows[0]["platform"] == "NZ Government Jobs"


# ---------------------------------------------------------------------------
# Canada: Eluta and Alberta
# ---------------------------------------------------------------------------

_ELUTA_CARD = """
<div data-url="spl/technical-writer-abc123?imo=12" class="organic-job odd">
  <h2 class="title">
    <a class="lk-job-title" data-url="spl/technical-writer-abc123?imo=12"
       href="#!" title="Technical Writer">Technical Writer</a>
    <span class="position-salary"><span>$32</span> - <span>$37</span><span>/hr</span></span>
  </h2>
  <a class="employer lk-employer" href="#!" title="See all jobs at Tigercat Industries Inc.">Tigercat Industries Inc.</a>
  <span class="location"><span>Brant ON</span></span>
  <span class="description">...you will produce high-quality documentation...</span>
  <a class="lk lastseen" href="#!" title="See how this page looked">6 hours ago</a>
</div>
"""

_ALBERTA_ROW = """
<table><tbody><tr class="data-row">
  <td class="colTitle">
    <span class="jobTitle hidden-phone">
      <a href="/job/Edmonton-Writer/608577117/" class="jobTitle-link">Writer</a>
    </span>
  </td>
  <td class="colLocation"><span class="jobLocation">Edmonton, AB</span></td>
  <td class="colDate"><span class="jobDate">Dec 1, 2026</span></td>
</tr></tbody></table>
"""


def test_an_eluta_card_reads_the_employer_the_town_and_an_hourly_rate():
    row = world_boards._eluta_row(_soup(_ELUTA_CARD).select_one("div.organic-job"))

    assert row["title"] == "Technical Writer"
    assert row["company"] == "Tigercat Industries Inc."
    assert row["location"] == "Brant ON"
    assert (row["min_amount"], row["max_amount"]) == (32.0, 37.0)
    assert row["salary_period"] == "hour"
    assert row["currency"] == "CAD"
    assert row["url"] == "https://www.eluta.ca/spl/technical-writer-abc123?imo=12"
    assert "documentation" in row["description"]


def test_an_eluta_figure_without_a_suffix_reads_as_annual():
    """The board prints `/hr` on an hourly rate and no suffix on a salary."""
    card = _soup(
        _ELUTA_CARD.replace(
            "<span>$32</span> - <span>$37</span><span>/hr</span>",
            "<span>$60,480</span> - <span>$75,600</span>",
        )
    ).select_one("div.organic-job")

    row = world_boards._eluta_row(card)

    assert (row["min_amount"], row["max_amount"]) == (60480.0, 75600.0)
    assert row["salary_period"] == "year"


def test_an_alberta_row_reads_the_title_the_town_and_the_date():
    row = world_boards._alberta_row(_soup(_ALBERTA_ROW).select_one("tr.data-row"))

    assert row["title"] == "Writer"
    assert row["location"] == "Edmonton, AB"
    assert row["date_posted"] == "2026-12-01"
    assert row["currency"] == "CAD"
    assert row["url"] == "https://jobpostings.alberta.ca/job/Edmonton-Writer/608577117/"


def test_alberta_reads_only_its_own_province():
    assert locale_boards.serves_place("alberta", "CA", "Edmonton, AB") is True
    assert locale_boards.serves_place("alberta", "CA", "Toronto, ON") is False


# ---------------------------------------------------------------------------
# United States: Bandana
# ---------------------------------------------------------------------------

_BANDANA_PAGE = """
<h1>Technical Writer</h1>
<div>ECS FEDERAL &middot; Pinecrest &middot; Reston, Virginia</div>
<script id="googleJobPostingSchema" type="application/ld+json">
{
  "@type": "JobPosting",
  "url": "https://bandana.com/jobs/16c716ad-3c7f-482d-95b5-8d13ab06b6b1",
  "title": "Technical Writer",
  "description": "<p>Write the docs.</p>",
  "datePosted": "10/07/2026 23:13:00",
  "employmentType": "FULL_TIME",
  "hiringOrganization": {
    "@type": "Organization",
    "name": "ECS FEDERAL",
    "sameAs": "ecstech.com"
  },
  "jobLocationType": "TELECOMMUTE",
  "baseSalary": {
    "@type": "MonetaryAmount",
    "currency": "USD",
    "value": {"@type": "QuantitativeValue", "minValue": 100000, "maxValue": 110000, "unitText": "YEAR"}
  },
  "directApply": "http://schema.org/True"
}
</script>
"""

_BANDANA_BODY = json.dumps(
    {
        "result": {
            "data": {
                "json": {
                    "jobs": [
                        {"uuid": "sponsored-1", "isSponsoredSlot": True},
                        {"uuid": "16c716ad-3c7f-482d-95b5-8d13ab06b6b1", "payQuantity": 0},
                    ]
                }
            }
        }
    }
)


def test_a_bandana_posting_reads_its_json_ld_and_the_place_under_the_title():
    soup = _soup(_BANDANA_PAGE)
    node = json.loads(soup.select_one('script[type="application/ld+json"]').string)

    row = world_boards._bandana_posting(node, world_boards._bandana_place(soup))

    assert row["title"] == "Technical Writer"
    assert row["company"] == "ECS FEDERAL"
    assert row["location"] == "Reston, Virginia"
    assert (row["min_amount"], row["max_amount"]) == (100000.0, 110000.0)
    assert row["salary_period"] == "year"
    assert row["currency"] == "USD"
    assert row["date_posted"] == "10/07/2026"
    # The employer's own address is the apply target, with a scheme added.
    assert row["apply_url"] == "https://ecstech.com"
    assert row["workplace_type"] == "remote"


def test_a_bandana_search_skips_sponsored_slots_and_hydrates_the_rest(monkeypatch):
    calls = []
    bodies = [_BANDANA_BODY, _BANDANA_PAGE]

    def _get(url, *args, **kwargs):
        calls.append({"url": url, "kwargs": kwargs})
        return _Page(bodies.pop(0))

    monkeypatch.setattr(world_boards.requests, "get", _get)

    rows = world_boards._bandana_search("technical writer", "New York, NY", 5, 45)

    assert [row["title"] for row in rows] == ["Technical Writer"]
    assert "sponsored-1" not in " ".join(call["url"] for call in calls)
    # The query carries every facet the endpoint validates, plus the bbox.
    sent = json.loads(calls[0]["kwargs"]["params"]["input"])["json"]
    assert sent["query"] == "technical writer"
    assert sent["page"] == 1
    assert sent["benefits"] == []
    assert (sent["north"], sent["south"]) == (40.9643, 40.4643)


def test_bandana_answers_nothing_for_a_city_it_cannot_place(monkeypatch):
    """Without a US centre the endpoint answers from anywhere, so it is not called."""

    def _boom(*args, **kwargs):
        raise AssertionError("the endpoint must not be called")

    monkeypatch.setattr(world_boards.requests, "get", _boom)

    assert world_boards._bandana_search("technical writer", "Toronto, ON", 5, 45) == []
    assert locale_boards.serves_place("bandana", "CA", "Toronto, ON") is False


