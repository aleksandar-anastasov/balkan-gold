"""Probe candidate data sources: can a script reach them, and is the figure machine-readable?

Usage:
    python scripts/probe_sources.py --env local     # run from this PC
    python scripts/probe_sources.py --env github    # run inside GitHub Actions
    python scripts/probe_sources.py --report-only   # rebuild the markdown from saved results
    python scripts/probe_sources.py --pull-github <commit sha>   # fetch a GitHub run's result

Each run saves qa/probe/source_probe_<date>_<env>.json, then rebuilds qa/source_probe_<date>.md
from every saved result of that date, so the report shows local and GitHub reachability side by side.
On GitHub the result is also published as a check-run annotation: annotations of a public repo can be
read without a login, unlike artifacts and logs, so --pull-github needs no token.
Unreachable sources are findings, not errors: the run exits 0 unless the script itself breaks.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import time
from dataclasses import dataclass
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
PROBE_DIR = ROOT / "qa" / "probe"
USER_AGENT = "balkan-gold-probe/0.1 (+https://github.com/aleksandar-anastasov/balkan-gold)"
TIMEOUT_SECONDS = 60
PAUSE_SECONDS = 1  # be polite: one request at a time, short pause between hosts
GITHUB_REPO = "aleksandar-anastasov/balkan-gold"
ANNOTATION_TITLE = "source-probe-result"
ANNOTATION_CHUNK = 8  # results per annotation; keeps each message under GitHub's 4096-character cut

# Rank per CLAUDE.md: 1 API/CSV feed, 2 structured file at a stable URL, 3 PDF parsed by script,
# 4 needs a login or a person (excluded).
RANK_LABELS = {1: "1 API/CSV", 2: "2 structured file", 3: "3 PDF", 4: "4 excluded"}

BIS_DPP = "https://stats.bis.org/api/v1/data/WS_DPP/{key}/all?format=csv"
BIS_CSV_PATTERN = r"TIME_PERIOD.*OBS_VALUE"

# Eurostat uses EL for Greece. The ten countries Eurostat may cover; Bosnia (BA) is not in these datasets.
EUROSTAT = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/{dataset}?format=JSON&lang=EN&{filters}"
EUROSTAT_GEOS = "&".join(f"geo={geo}" for geo in "EL BG RO HR SI AL ME MK RS XK BA".split())
PXWEB_HR = "https://web.dzs.hr/PxWeb/api/v1/en/Tr%C5%BEi%C5%A1te%20rada/Zaposlenost%20i%20pla%C4%87e%20-%20administrativni%20izvori"
FZS_MEDIA = "https://fzs.ba/?rest_route=/wp/v2/media&search=2.3&per_page=100&orderby=date&order={order}&_fields=source_url"
FZS_DWELLING_FILE = r"regex:uploads\\/(\d{4})\\/(\d\d)\\/2\.3\.\d(?:-\d)?\.pdf"
# GoHome's "market overview" box, the same on its .hr, .rs, .ba and .si sites.
GOHOME_MEDIAN = r"text:(?:Medijalna cijena po|Medijalna cena po|Mediana cene na) m²\s*<b>[0-9.]+&#xA0;(?:€|KM)/m2</b>"


@dataclass(frozen=True)
class Source:
    source_id: str
    city: str
    measure: str  # what we would take from it: level (EUR/m2), trend (index), gold, fx
    name: str
    url: str
    rank: int
    expect: str  # "text:<regex>" must match the body; "bytes:<hex prefix>" must start the body
    note: str = ""
    # How to read the first and last period from the response (see extract_periods):
    # "pxweb", "eurostat", "tempo", or "regex:<pattern>" (each match, groups joined by "-", is one period).
    periods: str = ""


SOURCES = [
    Source("frankfurter_fx", "All", "fx", "Frankfurter v2, EUR rates (MKD, RSD, ALL, RON)",
           "https://api.frankfurter.dev/v2/rates?base=EUR&quotes=MKD,RSD,ALL,RON", 1, r"text:MKD"),
    Source("frankfurter_gold_bnr", "All", "gold", "Frankfurter v2, gold monthly, National Bank of Romania",
           "https://api.frankfurter.dev/v2/rates.csv?base=EUR&quotes=XAU&providers=bnr&from=2010-01-01&group=month",
           1, r"text:XAU"),
    Source("bis_spp_mk", "Skopje", "trend", "BIS selected property prices, North Macedonia (2010=100)",
           "https://stats.bis.org/api/v1/data/WS_SPP/Q.MK.N.628/all?format=csv", 1, f"text:{BIS_CSV_PATTERN}"),
    Source("fred_qmkn628bis", "Skopje", "trend", "FRED mirror of BIS QMKN628BIS",
           "https://fred.stlouisfed.org/graph/fredgraph.csv?id=QMKN628BIS", 1, r"text:QMKN628BIS",
           "Cross-check only; BIS is the primary."),
    Source("bis_dpp_athens", "Athens", "trend", "BIS detailed, Athens + suburbs, flats, per m2 (Bank of Greece)",
           BIS_DPP.format(key="Q.GR.3.8.0.0.1.0"), 1, f"text:{BIS_CSV_PATTERN}"),
    Source("bis_dpp_sofia", "Sofia", "trend", "BIS detailed, Sofia, all dwellings, per m2 (NSI)",
           BIS_DPP.format(key="Q.BG.2.1.0.1.1.0"), 1, f"text:{BIS_CSV_PATTERN}", "Starts 2015-Q1."),
    Source("bis_dpp_bucharest", "Bucharest", "trend", "BIS detailed, Bucharest, existing flats (INS)",
           BIS_DPP.format(key="Q.RO.2.8.1.1.6.0"), 1, f"text:{BIS_CSV_PATTERN}"),
    Source("bis_dpp_zagreb", "Zagreb", "trend", "BIS detailed, Zagreb, all dwellings (DZS)",
           BIS_DPP.format(key="Q.HR.2.1.0.1.6.0"), 1, f"text:{BIS_CSV_PATTERN}"),
    Source("bis_dpp_ljubljana", "Ljubljana", "trend", "BIS detailed, Ljubljana, existing flats (SURS)",
           BIS_DPP.format(key="Q.SI.2.8.1.1.6.0"), 1, f"text:{BIS_CSV_PATTERN}"),
    Source("bis_dpp_skopje", "Skopje", "trend", "BIS detailed, Skopje, flats, per m2 (NBRM, asking prices)",
           BIS_DPP.format(key="Q.MK.2.8.0.0.1.0"), 1, f"text:{BIS_CSV_PATTERN}"),
    Source("arec_register", "Skopje", "level", "Real Estate Cadastre Agency, Register of Prices and Rents",
           "https://www.katastar.gov.mk/registar-ceni-zakupnini-nedviznostite/", 3, r"text:\.pdf",
           "Server omits the Sectigo intermediate certificate (local: SSL error). Report PDFs on an HTML page."),
    Source("rzs_05010105", "Belgrade", "level", "RZS dissemination database, new dwellings RSD/m2, 2011-2018",
           "https://data.stat.gov.rs/Home/Result/05010105?languageCode=en-US", 2,
           r"text:Beogradska oblast.{0,200}RSD/m2",
           "Data embedded as JSON in the HTML page. Belgrade region, not city. 2019+ table still to locate."),
    Source("nsi_infostat_1434", "Sofia", "level", "NSI Infostat, average market prices of dwellings, district centres",
           "https://www.nsi.bg/en/infostat/1434", 2,
           r"text:Sofia \(stolitsa\)\s*</t[dh]>\s*<td[^>]*>\s*[\d][\d ,.]{2,}",  # a table cell, not the menu
           "No API. Infostat renders the table server-side after a form POST; its CSV/Excel export is built "
           "in the browser from that table. data.egov.bg API returns 403 to scripts."),
    Source("dzs_pxweb_me_ps14", "Zagreb", "trend", "DZS PxWeb API, house price indices quarterly (City of Zagreb)",
           "https://web.dzs.hr/PxWeb/api/v1/en/Cijene/Indeksi%20cijena%20stambenih%20objekata/ME_PS14.px",
           1, r"text:City of Zagreb", "Metadata via GET; data via PxWeb POST query."),
    Source("dzs_release_xlsx", "Zagreb", "trend", "DZS house price indices Q1 2026, release tables (xlsx)",
           "https://podaci.dzs.hr/media/uv5fzfgg/cij-2026-2-1_1_tablice-eng.xlsx", 2, "bytes:504b0304",
           "URL changes per release; PxWeb API preferred."),
    Source("surs_0419001s", "Ljubljana", "trend", "SiStat API, house price indices, existing flats Ljubljana",
           "https://pxweb.stat.si/SiStatData/api/v1/en/Data/0419001S.px", 1, r"text:Ljubljana municipality",
           "Metadata via GET; data via PxWeb POST query."),
    Source("gurs_report_2023", "Ljubljana", "level", "GURS annual real-estate market report 2023 (PDF)",
           "https://www.e-prostor.gov.si/fileadmin/Podrocja/Trg_vrednosti_nep/Trg_nepremicnin/"
           "Porocila_o_trgu_nepremicnin/2023/The_2023_annual_report.pdf", 3, "bytes:25504446",
           "One PDF per year, ~18 MB."),
    Source("monstat_q3_2026", "Podgorica", "level", "MONSTAT prices of new dwellings, Q3 2026 (xls)",
           "https://monstat.org/uploads/files/gradjevinarstvo/Cijene%20stanova%20u%20novogradnji/2026/3/"
           "price_of_dwellings_in_new_residential_buildings_iii_quarter_2026.xls", 2, "bytes:d0cf11e0",
           "One xls per quarter at a predictable path. Parsed with xlrd (adopted)."),
    Source("rgz_reports_page", "Belgrade", "level", "RGZ quarterly, half-year and annual market reports (listing)",
           "https://www.rgz.gov.rs/kvartalni-polugodi%C5%A1nji-i-godi%C5%A1nji-izve%C5%A1taji", 3,
           r"text:href=\"[^\"]*\.pdf\"",
           "File names are irregular (Cyrillic, suffixes like 'n'); a script must read links from this page."),
    Source("rgz_q3_2026", "Belgrade", "level", "RGZ quarterly market report Q3 2026 (PDF, Table 10 BEOGRAD*)",
           "https://www.rgz.gov.rs/content/docs/000/000/007/"
           "%D0%9A%D0%B2%D0%B0%D1%80%D1%82%D0%B0%D0%BB%D0%BD%D0%B8%20%D0%B8%D0%B7%D0%B2%D0%B5%D1%88%D1%82%D0%B0%D1%98"
           "%20III%202026.pdf", 3, "bytes:25504446",
           "2026 layout: inner urban area of Belgrade, median and average EUR/m2, existing/new/total."),
    Source("bis_dpp_belgrade", "Belgrade", "trend", "BIS detailed, Belgrade, all flats (RGZ index, 2019-Q1=100)",
           BIS_DPP.format(key="Q.RS.6.8.0.3.6.0"), 1, f"text:{BIS_CSV_PATTERN}", "Starts 2017-Q1."),
    Source("bis_spp_rs", "Belgrade", "trend", "BIS selected property prices, Serbia, whole country (2010=100)",
           "https://stats.bis.org/api/v1/data/WS_SPP/Q.RS.N.628/all?format=csv", 1, f"text:{BIS_CSV_PATTERN}",
           "National, not Belgrade. Covers 2010-2016 where the Belgrade index has no data."),
    Source("boa_survey", "Tirana", "level", "Bank of Albania real-estate market survey page",
           "https://www.bankofalbania.org/Financial_Stability/Analysis_and_studies/Surveys/"
           "Survey_on_the_developments_in_the_real_estate_market_in_Albania.html", 3, r"text:\.pdf",
           "English page stops at H1 2021; the Albanian page lists newer surveys and the time-series xlsx (below)."),
    Source("bhas_q2_2026", "Sarajevo", "level", "BHAS new dwellings sold, Q2 2026 release (PDF)",
           "https://bhas.gov.ba/data/Publikacije/Saopstenja/2026/CON_05_2026_Q2_1_HR.pdf", 3, "bytes:25504446",
           "BiH total only, no Sarajevo figure."),
    Source("bog_real_estate", "Athens", "level", "Bank of Greece real-estate statistics page",
           "https://www.bankofgreece.gr/en/statistics/real-estate-market", 2, r"text:xls",
           "Akamai returns 403 to scripts. Athens trend available via BIS instead."),
    Source("ins_ippr102", "Bucharest", "trend", "INS Tempo API, residential property price index (IPPR102)",
           "http://statistici.insse.ro:8077/tempo-ins/matrix/IPPR102", 1, r"text:Bucuresti",
           "Plain HTTP only. Index from 2016."),
    Source("ask_ipbn02", "Pristina", "trend", "Kosovo Agency of Statistics PxWeb, HPI Prishtina region (2018=100)",
           "https://askdata.rks-gov.net/api/v1/en/ASKdata/Prices/"
           "Indeksi%20i%20%C3%87mimeve%20t%C3%AB%20Pron%C3%ABs%20Banesore/IPBN02.px", 1, r"text:Prisht",
           "Metadata via GET; data via PxWeb POST query.", "pxweb"),

    # --- Inflation, minimum and net wages (probe of 2026-12-12; nothing published from these yet) ---
    Source("eurostat_hicp", "All", "inflation", "Eurostat API, HICP monthly index 2025=100 (prc_hicp_minr)",
           EUROSTAT.format(dataset="prc_hicp_minr", filters=f"unit=I25&coicop18=TOTAL&{EUROSTAT_GEOS}"), 1,
           r"text:\"value\"", "Successor of prc_hicp_midx, which stopped at 2025-12 (ECOICOP ver. 2 from Jan 2026). "
           "No BA.", "eurostat"),
    Source("eurostat_hicp_old", "All", "inflation", "Eurostat API, HICP monthly index 2015=100 (prc_hicp_midx, frozen)",
           EUROSTAT.format(dataset="prc_hicp_midx", filters=f"unit=I15&coicop=CP00&{EUROSTAT_GEOS}"), 1,
           r"text:\"value\"", "Last update 2026-02-06; ends 2025-12.", "eurostat"),
    Source("eurostat_mw", "All", "min wage", "Eurostat API, monthly minimum wages, EUR, half-yearly (earn_mw_cur)",
           EUROSTAT.format(dataset="earn_mw_cur", filters=f"currency=EUR&{EUROSTAT_GEOS}"), 1, r"text:\"value\"",
           "Gross minimum wages. No XK, no BA.", "eurostat"),
    Source("eurostat_net", "All", "net wage", "Eurostat API, annual net earnings, single, no children, 100% AW, EUR "
           "(earn_nt_net)", EUROSTAT.format(dataset="earn_nt_net",
                                            filters=f"currency=EUR&estruct=NET&ecase=P1_NCH_AW100&{EUROSTAT_GEOS}"),
           1, r"text:\"value\"", "Model net earnings (tax-benefit calculation), EU members only.", "eurostat"),
    Source("eurostat_cpc_pslm", "All", "gross wage", "Eurostat API, candidate countries labour market (cpc_pslm)",
           EUROSTAT.format(dataset="cpc_pslm", filters=EUROSTAT_GEOS), 1, r"text:\"value\"",
           "Discontinued: 404 'not available for dissemination'. No successor with wage levels for AL, BA, ME, "
           "MK, RS, XK in the Eurostat catalogue (2026-12-12).", "eurostat"),
    Source("bhas_cpi", "Sarajevo", "inflation", "BHAS release listing, consumer price index (PDF releases)",
           "https://bhas.gov.ba/Calendar/Category/10?lang=en", 3, r"text:Consumer price index",
           "Monthly PDF (2026 file code PRI_01). BiH total only. Listing shows recent releases only; file codes "
           "changed over the years, so the earliest month is not read here.",
           r"regex:Consumer price index(?: in Bosnia and Herzegovina)?,\s+([a-z]+\s+\d{4})"),
    Source("bhas_net_wage", "Sarajevo", "net wage", "BHAS release listing, average monthly net earnings, KM (PDF)",
           "https://bhas.gov.ba/Calendar/Category/13?lang=en", 3, r"text:net earnings",
           "Monthly PDF (2026 file code LAB_04). BiH total only, no FBiH or Sarajevo figure. Recent releases only.",
           r"regex:paid off net earnings of persons in employment,\s+([a-z]+\s+\d{4})"),
    Source("fzs_net_wage", "Sarajevo", "net wage", "FZS FBiH monthly net and gross wage releases (earliest post)",
           "https://fzs.ba/?rest_route=/wp/v2/posts&search=PROSJE%C4%8CNA%20MJESE%C4%8CNA%20ISPLA%C4%86ENA%20NETO"
           "&per_page=1&orderby=date&order=asc&_fields=date", 3, r"text:\"date\"",
           "FBiH total, PDF + xlsx (file 8.1.N). No canton (Sarajevo) breakdown in the monthly release. "
           "Periods are publication months (data month = one or two months earlier).",
           r"regex:\"date\":\"(\d{4})-(\d\d)"),
    Source("fzs_dwellings_first", "Sarajevo", "level", "FZS prices of sold new dwellings, 2.3.Q releases (earliest)",
           FZS_MEDIA.format(order="asc"), 2, r"text:2\.3\.\d",
           "Upload months. Read from the files: 2016/06 holds H1 2015, year 2015 and 2016-Q1; quarterly from "
           "2016-Q1. Sarajevo canton row in every release; xls copy next to each PDF.", FZS_DWELLING_FILE),
    Source("fzs_dwellings_latest", "Sarajevo", "level", "FZS prices of sold new dwellings, 2.3.Q releases (latest)",
           FZS_MEDIA.format(order="desc"), 2, r"text:2\.3\.\d", "Upload months; 2026/11 = 2026-Q3.",
           FZS_DWELLING_FILE),
    Source("makstat_net_wage", "Skopje", "net wage", "MakStat PxWeb, average paid net wage per employee, monthly (MKD)",
           "https://makstat.stat.gov.mk/PXWeb/api/v1/en/MakStat/PazarNaTrud/Plati/MesecnaBrutoNeto/"
           "175_PazTrud_Mk_neto_ml.px", 1, r"text:net wage", "Net published.", "pxweb"),
    Source("rzs_net_wage", "Belgrade", "net wage", "RZS database 2403040101, average monthly earnings (net, gross), RSD",
           "https://data.stat.gov.rs/Home/Result/2403040101?languageCode=en-US", 2,
           r"text:Average net earnings", "Net published. Period list of the table (Serbia total). Table 24030105 "
           "has Belgrade region, 2011-2017.", r"regex:\"id\":\"(\d{6})\",\"text\":\"\d{4}/[a-z]+\""),
    Source("dzs_net_wage", "Zagreb", "net wage", "DZS PxWeb, average monthly gross and net earnings, from 2025 (T01)",
           f"{PXWEB_HR}/Od%202025/T01.px", 1, r"text:NET", "Net published. Years 2025-2026, monthly (PERIOD). "
           "2014-2024 not in PxWeb.", "pxweb"),
    Source("dzs_net_wage_2000", "Zagreb", "net wage", "DZS PxWeb archive, average monthly net earnings 2000-2013 (T2)",
           f"{PXWEB_HR}/Arhiva%20od%202000-2013/T2_Eng.px", 1, r"text:net earnings", "Monthly.", "pxweb"),
    Source("surs_net_wage", "Ljubljana", "net wage", "SiStat PxWeb, average monthly gross and net earnings (0701015S)",
           "https://pxweb.stat.si/SiStatData/api/v1/en/Data/0701015S.px", 1, r"text:Net earnings",
           "Net published. Earlier: 0701054S (2014M01-2024M03), 0701087S (2005M01-2015M10).", "pxweb"),
    Source("surs_net_wage_2014", "Ljubljana", "net wage", "SiStat PxWeb, gross and net earnings 2014-2024 (0701054S)",
           "https://pxweb.stat.si/SiStatData/api/v1/en/Data/0701054S.px", 1, r"text:Net earnings", "", "pxweb"),
    Source("surs_net_wage_2005", "Ljubljana", "net wage", "SiStat PxWeb, gross and net earnings 2005-2015 (0701087S)",
           "https://pxweb.stat.si/SiStatData/api/v1/en/Data/0701087S.px", 1, r"text:Net earnings", "", "pxweb"),
    Source("nsi_wage", "Sofia", "gross wage", "NSI Infostat 2422, average monthly wages, EUR, by district, monthly",
           "https://www.nsi.bg/en/infostat/2422", 2, r"text:AVERAGE MONTHLY WAGES",
           "Gross only (NSI publishes no net wage). Title says 2008-2026; BGN tables 689/1058 for 2008-2025. "
           "Infostat renders after a form POST, like 1434."),
    Source("ins_net_wage", "Bucharest", "net wage", "INS Tempo FOM106D, average net monthly earnings, CAEN Rev.2",
           "http://statistici.insse.ro:8077/tempo-ins/matrix/FOM106D", 1, r"text:dimensionsMap",
           "Net published. Plain HTTP. Ends 2025-12 (CAEN Rev.2).", "tempo"),
    Source("ins_net_wage_rev3", "Bucharest", "net wage", "INS Tempo FOM106G, average net monthly earnings, CAEN Rev.3",
           "http://statistici.insse.ro:8077/tempo-ins/matrix/FOM106G", 1, r"text:dimensionsMap",
           "Continues FOM106D from 2025-01. FOM106H: annual, by county incl. Bucharest (2024-2025).", "tempo"),
    Source("instat_wage", "Tirana", "gross wage", "INSTAT wages page (quarterly releases, xlsx)",
           "https://www.instat.gov.al/en/themes/labour-market-and-education/wages/", 2, r"text:\.xlsx",
           "Gross only. The xlsx holds the last 13 quarters and its URL changes per release.",
           r"regex:wage-statistics-(q\d)-(\d{4})"),
    Source("instat_pxweb", "Tirana", "gross wage", "INSTAT PxWeb database API",
           "https://databaza.instat.gov.al:8083/pxweb/api/v1/en/DST/", 1, r"text:\"dbid\"|\"id\""),
    Source("monstat_wage_annual", "Podgorica", "net wage", "MONSTAT earnings data page, annual net and gross by sector",
           "https://monstat.org/DS/ZARADE/Zarade_podaci.html?lang=en", 2, r"text:NETO",
           "Net published. Data embedded in the page. Monthly: one page per release (Earnings_ME_<Mon>_<YYYY>.html) "
           "with the last 13 months.", r"regex:\"(\d{4})\":\s*\["),
    Source("monstat_wage_monthly", "Podgorica", "net wage", "MONSTAT earnings section (link to the latest monthly page)",
           "https://monstat.org/eng/page.php?id=24&pageid=24", 2, r"text:Earnings_ME_",
           "Gives the latest release only.", r"regex:Earnings_ME_([A-Za-z]{3})_(\d{4})"),
    Source("kas_wage", "Pristina", "net wage", "KAS PxWeb, average gross and net salary, annual (tab01)",
           "https://askdata.rks-gov.net/api/v1/en/ASKdata/Labour%20market/Niveli%20i%20Pagave/tab01.px", 1,
           r"text:Net", "Net published, annual only.", "pxweb"),
    Source("boa_survey_sq", "Tirana", "level", "Bank of Albania survey page (Albanian), reports and time-series xlsx",
           "https://www.bankofalbania.org/Stabiliteti_Financiar/Analiza_dhe_studime/Vrojtime/"
           "Vrojtim_mbi_Ecuria_e_Tregut_te_Pasurive_te_Paluajtshme_ne_Shqiperi.html", 3, r"text:Seri kohore",
           "Half-yearly survey reports listed.", r"regex:6M_?(II|I)_(\d{4})"),
    Source("boa_survey_tables", "Tirana", "level", "Bank of Albania survey time-series tables, 6M I 2026 (xlsx)",
           "https://www.bankofalbania.org/rc/doc/Tabelat_e_vrojtimi_6M_I_2026_35728.xlsx", 2, "bytes:504b0304",
           "Linked as 'Seri kohore'. The report cites an index methodology from 2014-Q1."),

    # --- Market tier (asking prices), feasibility probe B1 of 2026-12-24 (docs/research/market-tier-probe.md).
    # Only sources whose terms do not forbid automated access; Numbeo, Homezone, 4zida, Halo oglasi and
    # Global Property Guide forbid it and are left out on purpose.
    Source("gohome_belgrade", "Belgrade", "market", "GoHome.rs market overview, median asking EUR/m2, flats, Belgrade",
           "https://www.gohome.rs/nekretnine/beograd/stan", 2, GOHOME_MEDIAN,
           "Meta-search over ~55 portals and agencies; snapshot only, no history."),
    Source("gohome_zagreb", "Zagreb", "market", "GoHome.hr market overview, median asking EUR/m2, flats, Zagreb",
           "https://www.gohome.hr/nekretnine/zagreb/stanovi", 2, GOHOME_MEDIAN, "Snapshot only, no history."),
    Source("gohome_ljubljana", "Ljubljana", "market", "GoHome.si market overview, median asking EUR/m2, flats, Ljubljana",
           "https://www.gohome.si/nepremicnine/ljubljana/stanovanje", 2, GOHOME_MEDIAN,
           "Thin sample (~140 listings): nepremicnine.net is not covered."),
    Source("gohome_sarajevo", "Sarajevo", "market", "GoHome.ba market overview, median asking KM/m2, flats, Sarajevo",
           "https://www.gohome.ba/nekretnine/sarajevo/stan", 2, GOHOME_MEDIAN, "In KM (fixed 1.95583 per EUR)."),
    Source("cenakvadrat_skopje", "Skopje", "market", "cenakvadrat.com API, average asking EUR/m2, flats for sale, Skopje",
           "https://cenakvadrat.com/api/market/v1/cities/skopje", 1, r'text:"avgPricePerSqm":[0-9.]+',
           "Public JSON API; headline = mean of the last daily averages."),
    Source("cenakvadrat_skopje_hist", "Skopje", "market", "cenakvadrat.com API, daily history, Skopje",
           "https://cenakvadrat.com/api/market/v1/cities/skopje/history", 1, r'text:"history":\[\{"date"',
           "Daily from 2021-12 with gaps.", r'regex:"date":"(\d{4})-(\d\d)-\d\d"'),
    Source("imobiliare_bucharest", "Bucharest", "market", "Imobiliare.ro index, average asking EUR/m2, flats, Bucharest",
           "https://www.imobiliare.ro/indicele-imobiliare-ro/bucuresti", 2,
           r"text:solicitat pentru apartamente scoase la v.nzare .n Bucure.ti este de [\d.]+ €/mp",
           "Monthly series from 2012-07 embedded as JSON. Terms §21 restrict third-party use of listing data."),
    Source("ered_athens", "Athens", "market", "ERED / Ask Wire, median asking EUR/m2, Municipality of Athens (monthly)",
           "https://ered.gr/el/property-market/", 2, r"text:<td>Αθηναίων</td><td>[\d.]+ €</td>",
           "Representative flat (80 m2, 35 years). Terms forbid republication: cross-check only."),
]


MONTHS = {name: number for number, names in enumerate([
    ("jan", "january", "ianuarie", "januar"), ("feb", "february", "februarie", "februar"),
    ("mar", "march", "martie", "mart"), ("apr", "april", "aprilie"), ("may", "mai", "maj"),
    ("jun", "june", "iunie", "juni"), ("jul", "july", "iulie", "juli"), ("aug", "august", "avg"),
    ("sep", "september", "septembrie", "septembar"), ("oct", "october", "octombrie", "oktobar", "okt"),
    ("nov", "november", "noiembrie", "novembar"), ("dec", "december", "decembrie", "decembar"),
], start=1) for name in names}


def normalize_period(label: str) -> str | None:
    """Turn the period labels these sources use into sortable YYYY, YYYY-MM, YYYY-Qn, YYYY-Sn or YYYY-Hn."""
    text = label.strip()
    patterns = [
        (r"(\d{4})M(\d\d)", "{0}-{1}"), (r"(\d{4})-?(\d\d)", "{0}-{1}"), (r"(\d{4})-?Q([1-4])", "{0}-Q{1}"),
        (r"(\d{4})-?S([12])", "{0}-S{1}"), (r"[Qq]([1-4])-(\d{4})", "{1}-Q{0}"), (r"(\d{4})", "{0}"),
    ]
    for pattern, template in patterns:
        match = re.fullmatch(pattern, text)
        if match:
            return template.format(*match.groups())
    match = re.fullmatch(r"(II|I)-(\d{4})", text)  # Bank of Albania half-years: 6M I / 6M II
    if match:
        return f"{match.group(2)}-H{len(match.group(1))}"
    year = re.search(r"\b(\d{4})\b", text)
    words = [w for w in re.findall(r"[a-z]+", text.lower()) if w in MONTHS]
    if year and words:
        return f"{year.group(1)}-{MONTHS[words[0]]:02d}"
    if year and re.fullmatch(r"(?i)anul\s+\d{4}", text):
        return year.group(1)
    return None


def span(labels: list[str]) -> tuple[str, str] | None:
    periods = sorted({p for p in map(normalize_period, labels) if p})
    return (periods[0], periods[-1]) if periods else None


def extract_periods(spec: str, response: requests.Response) -> dict:
    """First and last period offered by the source, read from the probe response itself."""
    kind, _, pattern = spec.partition(":")
    detail = ""
    if kind == "regex":
        labels = ["-".join(m) if isinstance(m, tuple) else m
                  for m in re.findall(pattern, response.text, re.IGNORECASE)]
    elif kind == "pxweb":
        variables = response.json()["variables"]
        time_var = next((v for v in variables if v.get("time")), None) or next(
            v for v in variables if re.search(r"(?i)year|viti|godina|month|mesec|месец|period|time|tid", v["code"]))
        labels = time_var["valueTexts"]
    elif kind == "tempo":
        dims = response.json()["dimensionsMap"]
        time_dim = next(d for d in dims if re.match(r"(?i)(luni|ani|trimestre|perioade)\b", d["label"]))
        labels = [option["label"] for option in time_dim["options"]]
    elif kind == "eurostat":
        return eurostat_periods(response.json())
    else:
        raise ValueError(f"unknown periods spec {spec!r}")
    found = span(labels)
    if not found:
        return {"first": None, "last": None, "detail": f"no period in {len(labels)} labels"}
    return {"first": found[0], "last": found[1], "detail": detail}


def eurostat_periods(data: dict) -> dict:
    """Per country, first and last period with a value (JSON-stat 2.0: values keyed by flat index)."""
    dims, sizes = data["id"], data["size"]
    strides = [1] * len(sizes)
    for i in range(len(sizes) - 2, -1, -1):
        strides[i] = strides[i + 1] * sizes[i + 1]
    geo_i, time_i = dims.index("geo"), dims.index("time")
    geo_of = {i: g for g, i in data["dimension"]["geo"]["category"]["index"].items()}
    time_of = {i: t for t, i in data["dimension"]["time"]["category"]["index"].items()}
    per_geo: dict[str, list[str]] = {}
    for key in data["value"]:
        flat = int(key)
        geo = geo_of[(flat // strides[geo_i]) % sizes[geo_i]]
        per_geo.setdefault(geo, []).append(time_of[(flat // strides[time_i]) % sizes[time_i]])
    spans = {geo: (min(times), max(times)) for geo, times in per_geo.items()}
    absent = [g for g in EUROSTAT_GEOS.replace("geo=", "").split("&") if g not in spans]
    detail = "; ".join(f"{g} {a}..{b}" for g, (a, b) in sorted(spans.items()))
    if absent:
        detail += "; none: " + ", ".join(absent)
    firsts = sorted(a for a, _ in spans.values())
    lasts = sorted(b for _, b in spans.values())
    return {"first": firsts[0] if firsts else None, "last": lasts[-1] if lasts else None, "detail": detail}


def probe(source: Source) -> dict:
    """Request one source and record what came back. Never raises for network problems."""
    result = {"source_id": source.source_id, "status": None, "content_type": None, "bytes": 0,
              "seconds": None, "figure_found": False, "error": None, "periods": None}
    started = time.monotonic()
    try:
        response = requests.get(source.url, headers={"User-Agent": USER_AGENT}, timeout=TIMEOUT_SECONDS)
    except requests.RequestException as exc:
        result["error"] = f"{type(exc).__name__}: {str(exc)[:200]}"
        result["seconds"] = round(time.monotonic() - started, 1)
        return result

    result.update(status=response.status_code, content_type=response.headers.get("content-type"),
                  bytes=len(response.content), seconds=round(time.monotonic() - started, 1))
    if response.ok:
        kind, _, pattern = source.expect.partition(":")
        if kind == "bytes":
            result["figure_found"] = response.content.startswith(bytes.fromhex(pattern))
        else:
            result["figure_found"] = re.search(pattern, response.text, re.IGNORECASE | re.DOTALL) is not None
        if source.periods:
            try:
                result["periods"] = extract_periods(source.periods, response)
            except (ValueError, KeyError, StopIteration) as exc:  # a layout surprise is a finding, not a crash
                result["periods"] = {"first": None, "last": None, "detail": f"{type(exc).__name__}: {exc}"[:200]}
    return result


def run_probe(env: str, run_date: str) -> Path:
    results = []
    for source in SOURCES:
        outcome = probe(source)
        print(f"{source.source_id:24} status={outcome['status']} found={outcome['figure_found']} "
              f"{outcome['error'] or ''}", flush=True)
        results.append(outcome)
        time.sleep(PAUSE_SECONDS)

    payload = {"env": env, "run_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
               "results": results}
    if env == "github":
        print_annotation(payload)
    return save_results(payload, run_date)


def save_results(payload: dict, run_date: str) -> Path:
    PROBE_DIR.mkdir(parents=True, exist_ok=True)
    path = PROBE_DIR / f"source_probe_{run_date}_{payload['env']}.json"
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8", newline="\n")
    return path


def print_annotation(payload: dict) -> None:
    """Emit the result as GitHub Actions notices (workflow-command escaping: % CR LF).

    GitHub cuts an annotation message at 4096 characters, so the results go out in chunks,
    each one a complete JSON document that pull_github merges back together.
    """
    results = payload["results"]
    for start in range(0, len(results), ANNOTATION_CHUNK):
        chunk = {**payload, "results": results[start:start + ANNOTATION_CHUNK]}
        message = json.dumps(chunk, separators=(",", ":"))
        if len(message) > 4000:
            raise SystemExit(f"Annotation chunk is {len(message)} characters; lower ANNOTATION_CHUNK")
        message = message.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")
        print(f"::notice title={ANNOTATION_TITLE}::{message}", flush=True)


def pull_github(commit_sha: str) -> Path:
    """Read the probe annotation of the GitHub run for a commit and save it like a local run."""
    api = f"https://api.github.com/repos/{GITHUB_REPO}"
    headers = {"User-Agent": USER_AGENT, "Accept": "application/vnd.github+json"}
    runs = requests.get(f"{api}/commits/{commit_sha}/check-runs", headers=headers, timeout=TIMEOUT_SECONDS)
    runs.raise_for_status()
    for check_run in runs.json()["check_runs"]:
        notes = requests.get(f"{api}/check-runs/{check_run['id']}/annotations?per_page=100", headers=headers,
                             timeout=TIMEOUT_SECONDS)
        notes.raise_for_status()
        chunks = [json.loads(note["message"]) for note in notes.json() if note.get("title") == ANNOTATION_TITLE]
        if chunks:
            payload = {**chunks[0], "results": [r for chunk in chunks for r in chunk["results"]]}
            expected = {source.source_id for source in SOURCES}
            missing = expected - {r["source_id"] for r in payload["results"]}
            if missing:
                raise SystemExit(f"GitHub probe results incomplete; missing: {sorted(missing)}")
            return save_results(payload, payload["run_at_utc"][:10])
    raise SystemExit(f"No '{ANNOTATION_TITLE}' annotation found for commit {commit_sha}")


def describe(outcome: dict | None) -> str:
    if outcome is None:
        return "not run"
    if outcome["error"]:
        return "no: " + outcome["error"].split(":")[0]
    if outcome["status"] != 200:
        return f"no: HTTP {outcome['status']}"
    return "yes" if outcome["figure_found"] else "yes, figure not found"


def describe_periods(outcome: dict | None) -> str:
    periods = (outcome or {}).get("periods")
    if not periods:
        return "-"
    text = f"{periods['first']} to {periods['last']}" if periods["first"] else "not found"
    return f"{text} ({periods['detail']})" if periods["detail"] else text


def write_report(run_date: str) -> Path:
    runs = {}
    for env in ("local", "github"):
        path = PROBE_DIR / f"source_probe_{run_date}_{env}.json"
        if path.exists():
            data = json.loads(path.read_text(encoding="utf-8"))
            runs[env] = (data["run_at_utc"], {r["source_id"]: r for r in data["results"]})

    lines = [
        f"# Source probe, {run_date}",
        "",
        "Generated by `scripts/probe_sources.py`. A source is **usable** only if GitHub Actions reaches it,",
        "the expected figure is in the response, and its rank is 1 to 3.",
        "",
        "Runs: " + ", ".join(f"{env} at {at}" for env, (at, _) in runs.items()),
        "",
        "| Source | City | Measure | Rank | Reachable from local PC | Reachable from GitHub Actions "
        "| Format (content type) | Usable | Periods (first to last) | Notes |",
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for source in SOURCES:
        local = runs.get("local", (None, {}))[1].get(source.source_id)
        github = runs.get("github", (None, {}))[1].get(source.source_id)
        seen = github or local
        content_type = (seen or {}).get("content_type") or "-"
        usable = bool(github and github["status"] == 200 and github["figure_found"] and source.rank <= 3)
        lines.append(
            f"| [{source.name}]({source.url}) | {source.city} | {source.measure} | {RANK_LABELS[source.rank]} "
            f"| {describe(local)} | {describe(github)} | {content_type.split(';')[0]} "
            f"| {'yes' if usable else 'no'} | {describe_periods(seen)} | {source.note} |"
        )
    path = ROOT / "qa" / f"source_probe_{run_date}.md"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    return path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--env", choices=["local", "github"], help="where this probe runs")
    parser.add_argument("--date", default=dt.date.today().isoformat(), help="report date (default: today)")
    parser.add_argument("--report-only", action="store_true", help="rebuild the markdown from saved results")
    parser.add_argument("--pull-github", metavar="COMMIT_SHA", help="save the GitHub run result for a commit")
    args = parser.parse_args()
    if not (args.report_only or args.pull_github or args.env):
        parser.error("give --env, --pull-github or --report-only")

    if args.pull_github:
        saved = pull_github(args.pull_github)
        print(f"Saved {saved.relative_to(ROOT)}")
        args.date = saved.stem.split("_")[2]
    elif not args.report_only:
        print(f"Saved {run_probe(args.env, args.date).relative_to(ROOT)}")
    print(f"Wrote {write_report(args.date).relative_to(ROOT)}")


if __name__ == "__main__":
    main()
