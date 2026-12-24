# Official € levels: search for Skopje, Bucharest, Athens, Tirana and Pristina

Search date: 24 December 2026. Time-boxed to about one hour. Report only: no pipeline, data or report file was changed.

**Result: no official body publishes a usable average price per m² for any of the five capitals.** No candidate qualifies as an Official € level. All five stay index-only in the Official tier, and the dashboard does not change.

Each verdict is one of three:
- **usable:** could become an Official level.
- **cross-check only:** could at most be logged as an unpublished cross-check.
- **not usable:** neither, for the reason given.

## How the search was done

- **Order of search:** for each capital we checked three groups of sources, in this order:
  1. the national statistics office and the central bank;
  2. cadastre, tax and registry bodies;
  3. international databases.
- **Rules:**
  - Only levels that a source publishes itself count. Figures we would have to derive or adjust don't.
  - A bot check or a firewall rejection means excluded, and we didn't try to get around one.
  - Terms were read where the site serves them.
- **How access was tested:** with plain HTTP requests carrying the project's User-Agent, from a PC, not from GitHub's runners. NBRM is known to refuse GitHub's runners while answering a PC (see the [data audit](../data-audit.md)), so "200" below means "readable from a PC".
- **Comparable basis:** our existing Official € levels are recorded transaction prices:
  - new dwellings sold: Belgrade, Zagreb, Podgorica, Sarajevo;
  - market prices: Sofia;
  - median price of used flats: Ljubljana.

## Skopje

| Source | What it measures | Geography | Unit, frequency, history | Format and URL | Script access | Terms | Comparable? | Verdict |
|---|---|---|---|---|---|---|---|---|
| MakStat, PxWeb table 125 "Average prices of residential dwellings contracted for construction per 1 m²" | Contracted construction price, split into land, building and other costs. A builder's price, not a market sale price | Skopje is a separate row | MKD/m², annual, 2005–**2019 (discontinued; last update 2 Apr 2020)** | PxWeb API, `makstat.stat.gov.mk/PXWeb/api/v1/en/MakStat/Ceni/IndeksTrosGradeznistvo/CeniStanovi/125_GradMkCeniStanoviM2_ml.px` | 200 | "When using the data, please cite the source" (news releases). The PX file has `COPYRIGHT=YES` | No: cost basis, far below market (2019 ≈ €784/m²), stopped in 2019 | **not usable** |
| MakStat, "Data for dwellings finished" folder (tables 175–375) | Counts and floor area of completed dwellings. No prices, despite the folder name | National, regions, municipalities | counts, m² | PxWeb, `…/MakStat/Gradeznistvo/PodatociZaStanovi/` | 200 | as above | No | **not usable** (no price) |
| NBRM, residential real estate price index (xlsx) | Hedonic index of asking prices of flats | Skopje | index 2010 = 100, quarterly, from 2000 | `nbrm.mk/content/statistika/pokazateli/Residential_real_estate_prices.xlsx` | 200 from a PC; 403 from GitHub runners | "Copying of the materials … is allowed, under the condition that the NBRNM is stated as a source" | Index only; the sheet holds no level | **not usable** as a level (it's the series behind the BIS index we use) |
| NBRM, Financial Stability Report | "Average achieved price of traded apartments" for the whole country: total sales value ÷ total m², from cadastre data. Transactions, all flats | **National only** | MKD/m², one figure per annual report (2023: 48,318; 2024: 52,748 ≈ €857) | Narrative text in PDF: `nbrm.mk/content/Regulativa/FSR_2023_ENG.pdf`, `…/FSR_2024_MKDkoregiran.pdf` | 200 | NBRM terms as above | Basis yes; geography no (not the capital) | **cross-check only** (national, one sentence in a PDF) |
| "NBRM report" cited by Republika (Skopje €1,680/m², Q3 2024, asking) | Average asking price | Skopje | €/m² | Secondary only (english.republika.mk); no original found on nbrm.mk | – | – | Asking basis | **not usable** as Official (already the All-data anchor) |
| AREC, Register of Prices and Rents | Average contract price per m² of flats, split into existing and new-build, with sample sizes | **Municipalities only**; no City of Skopje total | €/m², quarterly, half-yearly and annual, from 2016 | PDF reports at `katastar.gov.mk/registar-ceni-zakupnini-nedviznostite/`. **The price tables are images** | 200 on Windows. The TLS chain is incomplete (leaf only), so Python and Linux clients fail verification | "Сите права задржани" (all rights reserved) | Partly, but no city total; adding up municipalities would be our own derived number | **not usable** |
| data.gov.mk, AREC register dataset | One-off copy of the Q1 2020 AREC report | National, municipalities | xlsx, 2020 only | CKAN dataset `8fa57183-0238-46d5-bf85-230cb909a8ad` | 200 | CC0 | Stale since 2020 | **not usable** |
| Municipal property-tax valuations | Points-based "market value" per property set by municipal commissions | Per property | – | – | not tested | – | No published average | **not usable** |

## Bucharest

| Source | What it measures | Geography | Unit, frequency, history | Format and URL | Script access | Terms | Comparable? | Verdict |
|---|---|---|---|---|---|---|---|---|
| INS, TEMPO online | House price index only. A filter of the full matrix list found no €/m² or average dwelling value | Romania, Bucharest-Ilfov | index, quarterly, from 2009 | JSON API, `statistici.insse.ro:8077/tempo-ins/` | 200 (API) | Re-use goes through a request to INS (docs/sources.md); the terms page is behind a JavaScript bot check (503) | No level | **not usable** |
| INS Bucharest regional office | Not verified | Bucharest | – | `bucuresti.insse.ro` | 503; wrong HTTPS certificate | – | – | **not usable** |
| BNR, Financial Stability Report | No level of BNR's own: it publishes ratios built from notaries' declared prices. The one Bucharest € figure in the text (new dwellings, 2024) is quoted from the Deloitte Property Index | Romania, cities | ratios, semi-annual | PDF, `bnr.ro/uploads/…raportasuprastabilitatiifinanciare…pdf` | 200 | Reuse "permitted provided the source is acknowledged" (bnr.ro disclaimer, read 20 Dec) | No level | **not usable** (the € figure is Deloitte's, already in All data) |
| ANCPI (cadastre), transaction statistics | Counts of properties sold. No prices | County, Bucharest | count, monthly | xlsx, `ancpi.ro/statistici/` | 200 | not needed | No | **not usable** |
| Bucharest Notaries' Chamber, minimum values study | Tax minimum values for notaries by zone and street. The study itself advises against using it as a price reference | Bucharest zones | €/m² grids, annual | PDF, about 160 MB, `cnpb.ro/studiile-de-piata-privind-valorile-minime-imobiliare` | 200 | No reuse statement found | No: tax floor, not transactions, and no city level | **not usable** |
| UNNPR (national notaries' union) | Holds the declared contract prices; no published statistic found | Romania | – | `uniuneanotarilor.ro` | connection refused | – | – | **not usable** |
| ANEVAR (valuers' association), BIG reports | Median value per m² from bank collateral valuations, e.g. Bucharest apartments in blocks €1,729/m² (Q3 2022). Levels stop after Q3 2022; the current index page shows % changes only | Bucharest, sectors | €/m², quarterly, 2015–2022 | PDF, `anevar.ro/images/_upload/big-q3-2022.pdf` | 200 | No terms page found; robots.txt signals "use=reference". A professional association, not official statistics | Partly: valuation basis, not transactions | **cross-check only** (and only after its terms are read) |
| bucharest.ro article | About €2,000/m² (Aug 2025), sourced from a listings site | Bucharest | – | `bucharest.ro/articles/…-466` | 200 | – | No: asking prices | **not usable** |

## Athens

| Source | What it measures | Geography | Unit, frequency, history | Format and URL | Script access | Terms | Comparable? | Verdict |
|---|---|---|---|---|---|---|---|---|
| Bank of Greece, apartment price indices | Index of flat prices from bank valuation reports; all, new and old flats | Athens, Thessaloniki, other cities | index, quarterly, from 1997 | xls on `bankofgreece.gr/en/statistics/real-estate-market/` | **403** (Akamai), robots.txt included | Not readable (403) | Index only | **not usable** as a level (already used through BIS) |
| Bank of Greece €/m² table | Searched in English and Greek; releases show only indices and % changes | – | – | none found | – | – | – | **not usable** (no evidence it exists) |
| ELSTAT, building activity | Building permits: counts, surface, volume. No value or price | Regions | monthly, from 2007 | xls, `statistics.gr/en/statistics/-/publication/SOP03/-` | 200 | Not found | No | **not usable** |
| ELSTAT, land registry operations | Number and **total** value of transfers. No area, no per-m² figure | Greece | € total, annual, about 2 years' lag | PDF press release | 200 | Not found | No | **not usable** |
| AADE / Ministry of Finance, objective values | Administrative tax value per m² by zone, set by ministerial decision | Price zones | €/m², irregular | Gazette PDFs, AADE lookup tool | aade.gr, minfin.gr, minfin.gov.gr: **403** | Not readable | No: tax value | **not usable** |
| AADE transfer-value register / Hellenic Cadastre price platform | Press reports give only a national average value per property (2025: €100,770), not per m². A public price platform was announced for 2025; not confirmed live | Greece | € per property | none found | ktimatologio.gr: **403** | – | No area basis | **not usable** (re-check if the platform goes live and is reachable) |

## Tirana

| Source | What it measures | Geography | Unit, frequency, history | Format and URL | Script access | Terms | Comparable? | Verdict |
|---|---|---|---|---|---|---|---|---|
| INSTAT, house price index | Does not exist yet; Eurostat metadata (Sep 2025) lists it as being implemented | – | – | – | – | – | – | **not usable** (nothing published; re-check yearly) |
| INSTAT, construction cost index for dwellings | Input costs (materials, labour) | National | index, quarterly, from 1993 | PDF on `instat.gov.al` | 200, then timeouts (unstable) | "must be accompanied by proper reference of source in any form of reuse" | No: cost measure | **not usable** |
| INSTAT, building permits | Declared value and floor area of permits | National, regions | ALL, m², quarterly | PDF on `instat.gov.al` | 200 | as above | No: value ÷ area would be our own number | **not usable** |
| INSTAT, hedonic regression article | Research paper on Tirana's housing market | Tirana | one-off | PDF on `instat.gov.al` | 200 | – | No: not a statistic | **not usable** |
| Bank of Albania, real-estate market survey | Fisher price index of dwellings sold, from a developer and agent survey; the xlsx and reports hold no €/m² level | Tirana, national | index 2013 = 1, half-yearly | xlsx and PDF, `bankofalbania.org/…/Survey_on_the_developments_in_the_real_estate_market_in_Albania.html` | 200 | "The Bank of Albania retains copyright and the other rights…" (Term_of_Use, re-read 24 Dec) | Survey basis, index only | **not usable** as Official (stays the All-data index, as now) |
| Council of Ministers decision 132/2018 (amended to 2023): building-tax reference prices | Administrative average reference sale prices per cadastral zone | 32 zones in Tirana city; no city figure | ALL/m², changed by decision | PDF, `dptp.financa.gov.al/wp-content/uploads/2023/08/VKM_132-date-32018_perditesuar_-2020-2023.pdf` | 200 | No terms page found | No: tax base; a city figure would need our own averaging | **not usable** |
| Draft reference-price maps (public consultation 850, Jul 2025) | Value-zone maps from 2022–2024 sale contracts; Tirana not covered | Districts | ALL/m² | `konsultimipublik.gov.al` | **Incapsula bot check** | – | No | **not usable** |
| Instruction No. 1 of 17 Mar 2023: average sale price of dwellings (National Housing Agency with the State Cadastre Agency) | Method for average sale prices from **contracts registered with the cadastre**, flats, per cadastral zone. Tables are to be approved each December and published in the Official Gazette | Municipality, cadastral zone | ALL/m², annual by design | Method PDF, `ekb.gov.al/wp-content/uploads/2023/05/Udhëzim-Nr.1-datë-17.03.2023.pdf`. **No published table found**; the gazette site doesn't serve PDFs to scripts | Method PDF 200 | No terms page | **Yes, if published**: recorded transactions of flats | **not usable now** (the one lead worth following) |
| State Cadastre Agency (ASHK) | Annual reports: counts and revenue only | National | annual | `ashk.gov.al/raporti-vjetor/` | 200 | None found | No price level | **not usable** |

## Pristina

| Source | What it measures | Geography | Unit, frequency, history | Format and URL | Script access | Terms | Comparable? | Verdict |
|---|---|---|---|---|---|---|---|---|
| KAS residential property price index (PxWeb IPBN01, IPBN02, weights) | Hedonic index of registered transactions, flats and houses together. The weights table is shares, not € | Prishtina region, other regions, Kosovo | index 2018 = 100, quarterly, from 2018 | PxWeb API, `askdata.rks-gov.net/api/v1/en/ASKdata/Prices/` | 200 | "Reproduction authorised if the source is indicated" (release text) | No level | **not usable** as a level (already our Official index) |
| KAS index releases (PDF) | Index and methodology; price and area are inputs only, no average €/m² table | as above | quarterly, from Dec 2025 | `askapi.rks-gov.net/Custom/…pdf` | 200 | as above | – | **not usable** |
| KAS, other PxWeb folders | All 26 root folders searched; no average dwelling price table. The construction cost index is an input-cost index | Kosovo | index | `askdata.rks-gov.net/api/v1/en/ASKdata/` | 200 | as above | No | **not usable** |
| Central Bank of Kosovo, stability and annual reports | Cites the KAS index; no level of its own | Kosovo | – | PDF on `bqk-kos.org` | 200 | No reuse line found | – | **not usable** |
| Kosovo Cadastral Agency | Daily counts of cases per municipality; annual report has transaction counts, no prices | Municipality | count | `akk-statistics.rks-gov.net` | 200 | not needed | No | **not usable** |
| Ministry of Finance, property-tax mass valuation | Administrative value per m² by zone | Zones | €/m² | No published zone table found | – | – | No: tax value | **not usable** |
| Prishtina Municipality | Cadastre office assessment and tax work plans; no prices | Prishtina | – | `prishtinaonline.com/uploads/…` | 200 | – | No | **not usable** |

## International databases

| Source | What it measures | Which of the five | Unit | Format and URL | Script access | Terms | Verdict |
|---|---|---|---|---|---|---|---|
| BIS detailed residential property prices (WS_DPP) | Greece: 18 series; Skopje: 1; Romania: 6. **Every one is an index** (Greece 2007 = 100 or 1993 Q4 = 100, North Macedonia 2010 = 100, Romania 2015 = 100). Nothing for Albania or Kosovo. BIS does publish currency levels for other countries (e.g. Serbia, Hungary, Poland), so the gap is real | Athens, Skopje, Bucharest (index only) | index | Bulk file `data.bis.org/static/bulk/WS_DPP_csv_flat.zip` (units re-checked from our 24 Dec copy) | 200; API 503 that day | "The use of the statistics is unrestricted, provided that … the BIS must be cited" | **not usable** for levels (our index source) |
| Eurostat Urban Audit (`urb_clivcon`), "Average price for buying an apartment per m² – EUR" (SA1053V) and related variables | The right variable, city level | **None.** Bucharest (RO001C) and Athens (EL001C) have no values (re-checked: empty value set); North Macedonia, Albania and Kosovo have no city rows | €/m² | JSON-stat API, `ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/urb_clivcon` | 200 | CC BY 4.0 | **not usable** (no data for the five) |
| Eurostat HPI | House price index | Romania, Greece national (no Greek values in `prc_hpi_a`) | index | API | 200 | CC BY 4.0 | **not usable** |
| ECB data portal, RESR | Greece: 7 national index series; Romania: 1. Unit is index throughout | Greece, Romania national | index | `data-api.ecb.europa.eu/service/data/RESR` | 200 | Reuse with source quoted | **not usable** |
| OECD analytical house prices | Indices and price-to-income and price-to-rent ratios | Greece, Romania; none for North Macedonia, Albania, Kosovo | index, ratio | SDMX, `sdmx.oecd.org/public/rest/data/OECD.ECO.MPD,DSD_AN_HOUSE_PRICES@DF_HOUSE_PRICES,` | 200 | not needed | **not usable** |
| IMF Global Housing Watch | National indices and ratios (not verified directly) | – | – | `imf.org/external/research/housing/` | **403** (Akamai) | not readable | **not usable** |
| World Bank (all API indicators) | No housing price indicator; the only per-m² indicator is school construction cost | – | – | `api.worldbank.org/v2/indicator` | 200 | CC BY 4.0 | **not usable** |
| UN-Habitat housing data | Price-to-income ratios, world and regional tables | No level for the five | ratio | `unhabitat.org/housing-data` | 200 | not needed | **not usable** |

DG ECFIN was not checked in depth within the time box. It relies on Eurostat and OECD indices.

## Recommendation

**Add no Official € level for any of the five capitals.** The report stays as it is:
- **Official tier:** Skopje, Bucharest, Athens and Pristina keep an index line only. Tirana has no Official price line.
- **All data:** € levels stay where they are, as cited estimates (Low, or Medium where an Official level agrees).
- **Nothing changes in the report:**
  - no new € level, cost of 70 m², kg of gold or years of pay in the Official view;
  - no change to rankings, profiles, Compare or the section 2 medians.

**Optional unpublished cross-checks.** These two would never be shown in the report. They would be listed under `UNPUBLISHED_SOURCES` if adopted:

| Candidate | Value for us | Limits |
|---|---|---|
| NBRM national average traded-apartment price (Financial Stability Report) | A sense of scale beside Skopje's All-data anchor | National, one figure a year, read from report text |
| ANEVAR Bucharest valuation median | A sense of scale beside Bucharest's Deloitte level | Stops at Q3 2022; terms not yet read |

Neither is worth adding before launch.

**Worth re-checking about once a year:**

| Lead | What to look for |
|---|---|
| Tirana, Instruction No. 1/2023 | Annual tables of average sale prices from registered contracts. If they appear in a readable form, they would be the only official source likely to give Tirana an Official sales line |
| Tirana, INSTAT | A house price index |
| Athens, Cadastre/AADE price platform | Whether it went live, and whether scripts can reach it |
| Pristina, KAS index releases | An average-price table |
| Bucharest and Athens, Eurostat Urban Audit | Whether either starts reporting apartment price levels |
