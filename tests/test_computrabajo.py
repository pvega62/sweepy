"""Computrabajo: the reader that gives a Dominican sweep a real board.

Nothing here touches the network. The cards below are the markup the site served
for ``trabajo-de-ventas-en-santo-domingo``, trimmed to the parts the parser
reads, so a markup change shows up as a failing test rather than an empty
report. ``fixtures/computrabajo`` holds the same markup untrimmed, badges and
extra attributes included, so the tests there guard what trimming removes.
"""

import datetime
from pathlib import Path

import pytest

from engine import discovery
from engine.sources import computrabajo as ct
from engine.sweep_config import _NATIVE_SOURCES

CARD = """
<article class="box_offer sel" data-id="29F216B7BC26291661373E686DCF3405">
  <h2 class="fs18 fwB prB">
    <a class="js-o-link fc_base" href="/ofertas-de-trabajo/oferta-de-trabajo-de-vendedora-29F216B7#lc=ListOffers-Score6-0">
      Vendedora puerta a puerta
    </a>
  </h2>
  <p class="dFlex vm_fx fs16 fc_base mt5">
    <span class="icon i_verificada mr5"></span>
    <a class="fc_base t_ellipsis" href="https://do.computrabajo.com/empresas/ofertas-de-trabajo-de-syncrotech-A41A">SYNCROTECH SRL</a>
  </p>
  <p class="fs16 fc_base mt5"><span class="mr10">Santo Domingo Este, Santo Domingo</span></p>
  <div class="fs13 mt15">
    <span class="dIB mr10">
      <span class="icon i_salary"></span>
      15,000.00 $ (Mensual) + Comisiones
    </span>
  </div>
  <p class="fs13 fc_aux mt15">Ayer</p>
</article>
"""

REMOTE_CARD = """
<article class="box_offer" data-id="42FECE776D44A0C761373E686DCF3405">
  <h2 class="fs18 fwB prB">
    <a class="js-o-link fc_base" href="/ofertas-de-trabajo/oferta-de-trabajo-de-agente-42FECE#lc=1">Agente de ventas</a>
  </h2>
  <p class="dFlex vm_fx fs16 fc_base mt5">Importante empresa del sector</p>
  <p class="fs16 fc_base mt5"><span class="mr10">Santiago, Santiago</span></p>
  <div class="fs13 mt15">
    <span class="dIB mr10"><span class="icon i_home"></span>Remoto</span>
  </div>
  <p class="fs13 fc_aux mt15">Hace  5  días</p>
</article>
"""

HYBRID_CARD = """
<article class="box_offer" data-id="7DAF9C55C3AB378D61373E686DCF3405">
  <h2 class="fs18 fwB prB">
    <a class="js-o-link fc_base" href="/ofertas-de-trabajo/oferta-de-trabajo-de-encargado-7DAF9C#lc=2">Encargado/a de tienda</a>
  </h2>
  <p class="dFlex vm_fx fs16 fc_base mt5"><a class="fc_base" href="/empresas/ambar-solar-4BF1">Ámbar Solar</a></p>
  <p class="fs16 fc_base mt5"><span class="mr10">Santo Domingo Este, Santo Domingo</span></p>
  <div class="fs13 mt15">
    <span class="dIB mr10"><span class="icon i_home_office"></span>Presencial y remoto</span>
  </div>
  <p class="fs13 fc_aux mt15">8 de noviembre</p>
</article>
"""

DETAIL = """
<html><head>
<script type="application/ld+json">
{"@context": "https://schema.org/", "@graph": [
  {"@type": "Organization", "name": "Computrabajo"},
  {"@type": "JobPosting",
   "title": "Ejecutivo de ventas",
   "datePosted": "2026-11-13",
   "employmentType": "FULL_TIME",
   "description": "<p>Empresa de eventos busca ejecutivo.</p><ul><li>Ventas B2B</li></ul>",
   "hiringOrganization": {"@type": "Organization", "name": "TDV INVESTMENT"},
   "jobLocation": {"@type": "Place", "address": {"@type": "PostalAddress",
       "addressLocality": "Santo Domingo Oeste", "addressRegion": "Santo Domingo"}},
   "baseSalary": {"@type": "MonetaryAmount", "currency": "DOP",
       "value": {"@type": "QuantitativeValue", "value": 30000, "unitText": "MONTH"}}}
]}
</script></head><body></body></html>
"""

UNPAID_DETAIL = """
<script type="application/ld+json">
{"@type": "JobPosting", "title": "Cajero", "description": "<p>Atiende caja.</p>",
 "baseSalary": {"currency": "USD", "value": {"value": 0, "unitText": "MONTH"}}}
</script>
"""


def _page(*cards):
    return "<html><body>" + "".join(cards) + "</body></html>"


# ---------------------------------------------------------------------------
# The country map
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "country, expected",
    [
        ("DO", "https://do.computrabajo.com"),
        ("MX", "https://mx.computrabajo.com"),
        ("ar", "https://ar.computrabajo.com"),
        ("PR", "https://pr.computrabajo.com"),
        ("VE", "https://ve.computrabajo.com"),
    ],
)
def test_a_latin_american_country_has_its_own_site(country, expected):
    assert ct.base_url(country) == expected


@pytest.mark.parametrize("country", ["US", "GB", "ES", "BR", "PT", "DE", "", None])
def test_a_country_without_a_site_asks_for_nothing(country):
    """Spain, Brazil, and Portugal redirect to the chooser; there is no site."""
    assert ct.base_url(country) == ""


# ---------------------------------------------------------------------------
# The URL shapes
# ---------------------------------------------------------------------------


def test_the_search_path_carries_the_city():
    assert ct.search_path("ejecutivo de ventas", "Santo Domingo") == (
        "/trabajo-de-ejecutivo-de-ventas-en-santo-domingo"
    )


def test_the_search_path_drops_the_city_when_none_is_known():
    assert ct.search_path("cajero") == "/trabajo-de-cajero"


def test_punctuation_leaves_the_slug_the_way_the_site_writes_it():
    """The site removes ``/`` instead of turning it into a hyphen."""
    assert ct.slug("Encargado/a de tienda") == "encargadoa-de-tienda"
    assert ct.slug("Santiago de los Caballeros") == "santiago-de-los-caballeros"
    assert ct.slug("Higüey") == "higuey"


def test_a_location_that_is_only_a_country_leaves_the_city_empty():
    assert ct.city_from("Santo Domingo, Dominican Republic", "DO") == "Santo Domingo"
    assert ct.city_from("Dominican Republic", "DO") == ""
    assert ct.city_from("", "DO") == ""


# ---------------------------------------------------------------------------
# The listing card
# ---------------------------------------------------------------------------


def test_a_card_becomes_a_source_job():
    job = ct.parse_jobs(_page(CARD), "https://do.computrabajo.com/trabajo-de-ventas", "DO")[0]

    assert job["platform"] == "Computrabajo"
    assert job["id"] == "29F216B7BC26291661373E686DCF3405"
    assert job["title"] == "Vendedora puerta a puerta"
    assert job["company"] == "SYNCROTECH SRL"
    assert job["location"] == "Santo Domingo Este, Santo Domingo"
    assert job["url"] == (
        "https://do.computrabajo.com/ofertas-de-trabajo/"
        "oferta-de-trabajo-de-vendedora-29F216B7"
    )


def test_the_printed_amount_reads_in_the_country_currency():
    job = ct.parse_jobs(_page(CARD), "https://do.computrabajo.com/", "DO")[0]

    assert job["min_amount"] == 15000.0
    assert job["max_amount"] == 15000.0
    assert job["currency"] == "DOP"
    assert job["salary_period"] == "month"


def test_the_city_line_never_reads_as_the_employer():
    """Both lines carry the same classes, and the city one comes second."""
    job = ct.parse_jobs(_page(HYBRID_CARD), "https://do.computrabajo.com/", "DO")[0]

    assert job["company"] == "Ámbar Solar"
    assert job["location"].startswith("Santo Domingo Este")


def test_a_hidden_employer_still_reads_as_a_company():
    job = ct.parse_jobs(_page(REMOTE_CARD), "https://do.computrabajo.com/", "DO")[0]

    assert job["company"] == "Importante empresa del sector"


def test_the_workplace_icon_decides_remote_or_hybrid():
    remote = ct.parse_jobs(_page(REMOTE_CARD), "https://do.computrabajo.com/", "DO")[0]
    hybrid = ct.parse_jobs(_page(HYBRID_CARD), "https://do.computrabajo.com/", "DO")[0]

    assert (remote["remote"], remote["workplace_type"]) == (True, "Remote")
    assert (hybrid["remote"], hybrid["workplace_type"]) == (True, "Hybrid")


def test_an_empty_page_returns_no_jobs():
    assert ct.parse_jobs("<html><body></body></html>", "https://do.computrabajo.com/", "DO") == []


# ---------------------------------------------------------------------------
# Cards captured from the live site
# ---------------------------------------------------------------------------

CAPTURED = Path(__file__).resolve().parent / "fixtures" / "computrabajo"


def _captured(name):
    """A card saved verbatim from a live sweep, badges and extra attributes kept."""
    return _page((CAPTURED / name).read_text(encoding="utf-8"))


@pytest.mark.parametrize(
    "card, title, company, amount, remote",
    [
        ("ct_card_0.html", "Vendedora puerta a puerta", "SYNCROTECH SRL", 15000.0, False),
        ("ct_card_1.html", "Agente de ventas", "Importante empresa del sector", 0.0, True),
        ("ct_card_19.html", "Encargado/a de tienda", "Ámbar Solar", 35000.0, False),
    ],
)
def test_a_captured_card_reads_the_way_the_site_writes_it(card, title, company, amount, remote):
    jobs = ct.parse_jobs(_captured(card), "https://do.computrabajo.com/trabajo-de-ventas", "DO")

    assert len(jobs) == 1
    job = jobs[0]
    assert (job["title"], job["company"]) == (title, company)
    assert (job["min_amount"], job["remote"]) == (amount, remote)


def test_the_badges_inside_a_live_heading_stay_out_of_the_title():
    """The site marks a seen or applied offer inside the heading the title lives in.

    Reading the h2 as text instead of following its anchor would fold
    "Postulado" and "Vista" into the title. The trimmed cards carry no badges,
    so only captured markup proves they stay out.
    """
    raw = _captured("ct_card_0.html")
    assert "Postulado" in raw and "Vista" in raw
    job = ct.parse_jobs(raw, "https://do.computrabajo.com/", "DO")[0]

    assert job["title"] == "Vendedora puerta a puerta"


def test_a_captured_link_keeps_the_slug_and_drops_the_fragment():
    job = ct.parse_jobs(_captured("ct_card_0.html"), "https://do.computrabajo.com/", "DO")[0]

    assert job["id"] == "29F216B7BC26291661373E686DCF3405"
    assert job["url"] == (
        "https://do.computrabajo.com/ofertas-de-trabajo/"
        "oferta-de-trabajo-de-vendedora-puerta-a-puerta-con-experiencia-en-ventas-"
        "en-santo-domingo-este-29F216B7BC26291661373E686DCF3405"
    )


# ---------------------------------------------------------------------------
# The printed amount and date
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "printed, expected",
    [
        ("15,000.00", 15000.0),
        ("1.500.000", 1500000.0),
        ("2,500", 2500.0),
        ("1500,50", 1500.5),
        ("35", 35.0),
        ("", 0.0),
    ],
)
def test_a_printed_amount_reads_either_way_a_country_writes_it(printed, expected):
    assert ct._number(printed) == expected


def test_a_salary_label_without_a_period_reads_as_a_year():
    low, high, period, currency = ct._parse_salary("35,000.00 $", "DOP")

    assert (low, high, period) == (35000.0, 35000.0, "year")
    assert currency == "DOP"


def test_a_dollar_sign_does_not_make_a_dominican_amount_american():
    """``$`` is the peso sign in the Dominican Republic."""
    assert ct._parse_salary("30,000 $ (Mensual)", "DOP")[3] == "DOP"
    assert ct._parse_salary("US$ 2,000 (Mensual)", "DOP")[3] == "USD"


@pytest.mark.parametrize(
    "printed, expected",
    [
        ("Ayer", "2026-11-30"),
        ("Hace 5 días", "2026-11-26"),
        ("Hace  5  días", "2026-11-26"),
        ("Hace 1 día", "2026-11-30"),
        ("8 de noviembre", "2026-11-08"),
        ("20 de diciembre", "2025-12-20"),
        ("", ""),
    ],
)
def test_a_printed_date_becomes_an_iso_date(printed, expected):
    today = datetime.date(2026, 12, 1)
    assert ct._parse_date(printed, today) == expected


# ---------------------------------------------------------------------------
# The posting page
# ---------------------------------------------------------------------------


def test_the_posting_page_fills_the_body_and_the_pay():
    """A card that names no employer, no place, and no figure takes all three."""
    filled = ct.apply_detail({"min_amount": 0.0, "max_amount": 0.0}, DETAIL)

    assert "Ventas B2B" in filled["description"]
    assert filled["job_type"] == "Full-time"
    assert filled["company"] == "TDV INVESTMENT"
    assert filled["location"] == "Santo Domingo Oeste, Santo Domingo"
    assert filled["min_amount"] == 30000.0
    assert filled["currency"] == "DOP"


def test_a_card_without_a_date_takes_the_posted_date_from_the_page():
    filled = ct.apply_detail({"date_posted": ""}, DETAIL)

    assert filled["date_posted"] == "2026-11-13"


def test_a_card_date_survives_the_posting_page():
    """The card prints ``Ayer``, which the page does not improve on."""
    card = ct.parse_jobs(_page(CARD), "https://do.computrabajo.com/", "DO")[0]
    filled = ct.apply_detail(card, DETAIL)

    assert filled["date_posted"] == card["date_posted"]


def test_a_posting_that_names_no_figure_prices_nothing():
    filled = ct.apply_detail({"min_amount": 0.0, "max_amount": 0.0}, UNPAID_DETAIL)

    assert filled["min_amount"] == 0.0
    assert "Atiende caja" in filled["description"]


def test_the_card_amount_survives_a_posting_page():
    card = {"min_amount": 15000.0, "max_amount": 15000.0, "salary_period": "month", "currency": "DOP"}
    filled = ct.apply_detail(card, DETAIL)

    assert filled["min_amount"] == 15000.0


# ---------------------------------------------------------------------------
# The fetch
# ---------------------------------------------------------------------------


class _Response:
    def __init__(self, text, status=200):
        self.text = text
        self.status_code = status

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(f"HTTP {self.status_code}")


def test_a_city_search_that_finds_nothing_asks_the_whole_country(monkeypatch):
    asked = []

    def fake_get(url, **kwargs):
        asked.append(url)
        if url.endswith("-en-santo-domingo"):
            return _Response(_page())
        return _Response(_page(CARD))

    monkeypatch.setattr(ct.requests, "get", fake_get)
    jobs = ct.fetch_computrabajo(
        "vendedora", "DO", "Santo Domingo", titles=["vendedora"], detail_pages=False
    )

    assert len(asked) == 2
    assert asked[1] == "https://do.computrabajo.com/trabajo-de-vendedora"
    assert [job["title"] for job in jobs] == ["Vendedora puerta a puerta"]


def test_a_country_without_a_site_never_makes_a_request(monkeypatch):
    def fake_get(*args, **kwargs):
        raise AssertionError("a request left the country sites")

    monkeypatch.setattr(ct.requests, "get", fake_get)

    assert ct.fetch_computrabajo("vendedora", "US") == []


def test_a_posting_outside_the_wanted_titles_is_dropped(monkeypatch):
    monkeypatch.setattr(ct.requests, "get", lambda url, **kwargs: _Response(_page(CARD)))

    assert ct.fetch_computrabajo("enfermero", "DO", titles=["enfermero"], detail_pages=False) == []


# ---------------------------------------------------------------------------
# The gate in discovery
# ---------------------------------------------------------------------------


def _quiet_sources():
    """Every reader off except Computrabajo, so no test touches the network."""
    sources = {key: {"enabled": False} for key in _NATIVE_SOURCES}
    sources["builtinnyc"] = {"enabled": False}
    sources["computrabajo"] = {"enabled": True, "max_searches": 2, "max_details": 0}
    return sources


def test_a_dominican_sweep_asks_computrabajo_for_local_words(monkeypatch):
    calls = []

    def fake_fetch(title, country, city="", timeout=20, **kwargs):
        calls.append((title, country, city, kwargs))
        return []

    monkeypatch.setattr(discovery, "fetch_computrabajo", fake_fetch)
    discovery._discover_sources_core(
        _quiet_sources(),
        ["sales representative", "ejecutivo de ventas"],
        "Santo Domingo, Dominican Republic",
        country="DO",
        local_titles=["ejecutivo de ventas", "asesor comercial"],
    )

    assert calls, "Computrabajo was never asked"
    assert calls[0][0] == "ejecutivo de ventas"
    assert calls[0][2] == "Santo Domingo"
    assert len(calls) == 2


def test_a_london_sweep_never_asks_computrabajo(monkeypatch):
    def fake_fetch(*args, **kwargs):
        raise AssertionError("Computrabajo ran outside its markets")

    monkeypatch.setattr(discovery, "fetch_computrabajo", fake_fetch)
    jobs, counts = discovery._discover_sources_core(
        _quiet_sources(), ["sales assistant"], "London, UK", country="GB"
    )

    assert jobs == []
    assert counts == {}


def test_a_disabled_computrabajo_is_not_asked(monkeypatch):
    def fake_fetch(*args, **kwargs):
        raise AssertionError("a disabled reader ran anyway")

    monkeypatch.setattr(discovery, "fetch_computrabajo", fake_fetch)
    sources = _quiet_sources()
    sources["computrabajo"] = {"enabled": False}
    discovery._discover_sources_core(sources, ["vendedor"], "Santo Domingo", country="DO")


def test_a_failed_search_reaches_the_report(monkeypatch):
    def fake_fetch(*args, **kwargs):
        raise RuntimeError("HTTP 403")

    monkeypatch.setattr(discovery, "fetch_computrabajo", fake_fetch)
    reported = []
    discovery._discover_sources_core(
        _quiet_sources(),
        ["vendedor"],
        "Santo Domingo",
        country="DO",
        report=lambda target, reason: reported.append((target, reason)),
    )

    assert reported and reported[0][0] == "computrabajo:vendedor"
    # A 403 names the blocker: a proxy is needed, where a 429 would clear on its own.
    assert reported[0][1] == "blocked (403)"
