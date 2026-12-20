# Sources

## Final source matrix

Decided 2026-12-13. One row per city and measure. Nothing below is built yet unless the fetcher is named in the sections further down; data in `data/processed/` is unchanged.

- **Type badge** (prices only): **sales** = recorded transactions, all or existing dwellings · **new-build sales** = sold new dwellings only · **valuation** = bank valuations · **survey** = survey of developers or agents (none adopted: the Bank of Albania survey is excluded) · **asking** = listing prices.
- **Salaries:** annual net averages, nationwide (the dashboard uses the annual average of monthly figures). Tirana: net calculated from gross (`is_calculated`). Athens, Bucharest and Sofia (decision 2026-12-19): Eurostat model net earnings (single, no children, 100% of the average wage), capped Medium. Sarajevo: FZS average net wage of the Federation of BiH (entity-wide), from 2016.
- **Minimum wage:** Eurostat publishes gross minimum wages only; net is calculated for every country (`is_calculated`).
- **Confidence cap** = the highest rating the row can get. High: official, measured, the measure itself. Medium: one level figure carried by an index, new-build only, valuation, model or calculated net, or a gap before 2010-01. Low: asking prices.
- **First period** = first period the source offers; "gap" = years from 2010 it does not cover.

| City | Measure | Source | Type badge | Frequency | First period | Gross or net | reuse_terms | Confidence cap |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Skopje | Price | BIS `Q.MK.2.8.0.0.1.0` (NBRM, flats, Skopje); index only (NBRM publishes no level) | asking | quarterly | 2010-Q1 | – | attribution required: "BIS, based on National Bank of the Republic of North Macedonia" | Low |
| Skopje | Average net wage | MakStat PxWeb `175_PazTrud_Mk_neto_ml`, adopted: `scripts/fetch_wages_pxweb.py` | – | monthly | 2005-01 | net | attribution required | High |
| Skopje | Minimum wage | Eurostat `earn_mw_cur` | – | half-yearly | 2013-S1 (gap 2010–2012) | gross; net calculated | attribution required | Medium |
| Skopje | Inflation | Eurostat HICP `prc_hicp_minr` | – | monthly | 2004-12 | – | attribution required | High |
| Belgrade | Price | SORS open data `05010107IND02` (City of Belgrade, 2019-H1 to 2024-H1), carried by BIS `Q.RS.6.8.0.3.6.0` and `Q.RS.N.628` (adopted) | new-build sales | half-yearly level, quarterly index | 2010-Q1 (index) | – | attribution required: SORS; trend "BIS, based on RGZ Serbia" (before 2017 "BIS, based on Serbian national sources") | Medium |
| Belgrade | Average net wage | SORS open data `2403040101IND01` (Serbia), adopted: `scripts/fetch_wages_serbia.py`; breaks 2009-01, 2018-01 | – | monthly | 1977-01 (kept from 2009-01) | net | attribution required | High |
| Belgrade | Minimum wage | Eurostat `earn_mw_cur` | – | half-yearly | 1999-S1 | gross; net calculated | attribution required | Medium |
| Belgrade | Inflation | Eurostat HICP `prc_hicp_minr` | – | monthly | 2005-12 | – | attribution required | High |
| Sofia | Price | NSI HFund releases (Sofia, 2010-Q1 to 2014-Q4), then BIS `Q.BG.2.1.0.1.1.0` from 2015-Q1 (adopted) | sales | quarterly | 2010-Q1 | – | attribution required: NSI; from 2015 "BIS, based on NSI Bulgaria" | Medium |
| Sofia | Average net wage | Eurostat `earn_nt_net` (BG, model net, single person, 100% of the average wage), adopted 2026-12-19 | – | annual | 2009 | net (model) | attribution required | Medium |
| Sofia | Minimum wage | Eurostat `earn_mw_cur` | – | half-yearly | 1999-S1 | gross; net calculated | attribution required | Medium |
| Sofia | Inflation | Eurostat HICP `prc_hicp_minr` | – | monthly | 1996-12 | – | attribution required | High |
| Zagreb | Price | DZS "Statistika u nizu" workbook `msi-gradevinarstvo.xlsx` (link read from the statistika-u-nizu page), sheet 3.1.8, average price of new dwellings sold per m², Zagreb, all sellers (POS included), adopted: `scripts/fetch_zagreb.py`. Cross-check (not published as a line): BIS `Q.HR.2.1.0.1.6.0` (DZS, all dwellings), cumulative change over rolling 3 years compared in the QA report (flag above 15 points) | new-build sales | half-yearly | 2010-H1 | – | attribution required: DZS | Medium |
| Zagreb | Average net wage | DZS "Statistika u nizu" workbook `place.xlsx` (link read from the statistika-u-nizu page): sheet 9.3.2 to 2014-12, sheet 9.3.1 (JOPPD forms) from 2015-01, adopted: `scripts/fetch_wages_croatia.py`; break 2015-01; kuna years rebuilt from DZS euro figures (`is_reconstructed`). months after the workbook ends from PxWeb `T01` (same JOPPD basis). Cross-check: DZS PxWeb `T2_Eng` and `T01` over the workbook's months (not published) | – | monthly | 2010-01 | net | attribution required | High |
| Zagreb | Minimum wage | Eurostat `earn_mw_cur` | – | half-yearly | 2008-S2 | gross; net calculated | attribution required | Medium |
| Zagreb | Inflation | Eurostat HICP `prc_hicp_minr` | – | monthly | 1997-12 | – | attribution required | High |
| Ljubljana | Price | Level: GURS market report (PDF), median price per m² of used flats, Ljubljana, newest report the index covers, adopted as a scripted anchor: `scripts/fetch_ljubljana.py`; trend: BIS `Q.SI.2.8.1.1.6.0` (SURS, existing flats, Ljubljana) | sales (median, used flats) | quarterly (index); anchor half-yearly / annual | 2010-Q1 | – | level: CC BY 4.0, "Geodetska uprava Republike Slovenije", data type and reference date; trend: "BIS, based on SURS Slovenia" | Medium |
| Ljubljana | Average net wage | SiStat `0701087S` (2005–2015), `0701054S` (2014–2024), `0701015S` (2023–), adopted: `scripts/fetch_wages_pxweb.py`; newest table wins, breaks 2014-01 and 2023-01 | – | monthly | 2005-01 | net | attribution required | High |
| Ljubljana | Minimum wage | Eurostat `earn_mw_cur` | – | half-yearly | 1999-S1 | gross; net calculated | attribution required | Medium |
| Ljubljana | Inflation | Eurostat HICP `prc_hicp_minr` | – | monthly | 1996-01 | – | attribution required | High |
| Bucharest | Price | BIS `Q.RO.2.8.1.1.6.0` (INS, existing flats, Bucharest); level anchor still to set | sales | quarterly | 2010-Q1 | – | attribution required: "BIS, based on INS Romania" (published, BIS decision) | Medium |
| Bucharest | Average net wage | Eurostat `earn_nt_net` (model net, 100% AW) | – | annual | 2008 | net (model) | attribution required | Medium |
| Bucharest | Minimum wage | Eurostat `earn_mw_cur` | – | half-yearly | 1999-S1 | gross; net calculated | attribution required | Medium |
| Bucharest | Inflation | Eurostat HICP `prc_hicp_minr` | – | monthly | 1996-01 | – | attribution required | High |
| Athens | Price | BIS `Q.GR.3.8.0.0.1.0` (Bank of Greece, flats, Greater Athens); level anchor still to set | valuation | quarterly | 2010-Q1 | – | attribution required: "BIS, based on Bank of Greece" (published, BIS decision) | Medium |
| Athens | Average net wage | Eurostat `earn_nt_net` (model net, 100% AW) | – | annual | 2000 | net (model) | attribution required | Medium |
| Athens | Minimum wage | Eurostat `earn_mw_cur` | – | half-yearly | 1999-S1 | gross; net calculated | attribution required | Medium |
| Athens | Inflation | Eurostat HICP `prc_hicp_minr` | – | monthly | 1996-01 | – | attribution required | High |
| Tirana | Price | no reusable official price source | – | – | – | – | – | – |
| Tirana | Average net wage | INSTAT wage release xlsx (last 13 quarters per file); history before 2024 still to find (PxWeb API returns 500) | – | quarterly | 2024-Q1 (gap 2010–2023) | gross; net calculated | attribution required | Medium |
| Tirana | Minimum wage | Eurostat `earn_mw_cur` | – | half-yearly | 1999-S2 | gross; net calculated | attribution required | Medium |
| Tirana | Inflation | Eurostat HICP `prc_hicp_minr` | – | monthly | 2015-12 (gap 2010–2015) | – | attribution required | Medium |
| Sarajevo | Price | FZS prices of sold new dwellings, row "Sarajevo" (area not defined in the release; shown against "other municipalities"), first results; xls link read from each release post (WordPress API), adopted: `scripts/fetch_sarajevo.py` | new-build sales | half-yearly 2015, quarterly from 2016-Q1 | 2015-H1 (gap 2010–2014) | – | attribution required | Medium |
| Sarajevo | Average net wage | FZS monthly releases "Prosječna mjesečna isplaćena neto plaća", Federation of BiH total (xlsx per month; links from the WordPress API, January and March 2016 from fixed URLs), adopted 2026-12-19: `scripts/fetch_wages_fbih.py` | – | monthly | 2016-01 | net | attribution required | High |
| Sarajevo | Minimum wage | no national minimum wage (Eurostat) | – | – | – | – | – | – |
| Sarajevo | Inflation | BHAS CPI monthly release, BiH total (PDF); earliest month still to read | – | monthly | to confirm | – | attribution required | High |
| Podgorica | Price | MONSTAT prices of new dwellings, Podgorica (adopted) | new-build sales | half-yearly 2006–2010, quarterly from 2011 | 2006-H1 | – | open licence | Medium |
| Podgorica | Average net wage | MONSTAT earnings data page (annual), adopted: `scripts/fetch_wages_montenegro.py` | – | annual (monthly releases too) | 2012 (gap 2010–2011) | net | open licence | Medium |
| Podgorica | Minimum wage | Eurostat `earn_mw_cur` | – | half-yearly | 2013-S2 (gap 2010–2013) | gross; net calculated | attribution required | Medium |
| Podgorica | Inflation | Eurostat HICP `prc_hicp_minr` | – | monthly | 2014-12 (gap 2010–2014) | – | attribution required | Medium |
| Pristina | Price | KAS RPPI `IPBN02` (Prishtina region, registered transactions, adopted); level anchor still to set | sales | quarterly | 2018-Q1 (gap 2010–2017) | – | attribution required | Medium |
| Pristina | Average net wage | KAS PxWeb `tab01`, adopted: `scripts/fetch_wages_pxweb.py` | – | annual | 2012 (gap 2010–2011) | net | attribution required | Medium |
| Pristina | Minimum wage | no national minimum wage (Eurostat) | – | – | – | – | – | – |
| Pristina | Inflation | Eurostat HICP `prc_hicp_minr` | – | monthly | 2015-01 (gap 2010–2014) | – | attribution required | Medium |

Notes:
- **BIS decision (2026-12-13):** every BIS-sourced line is published under the BIS terms for statistics and attributed "BIS, based on <national compiler>". This includes Bucharest (INS Romania, whose own site routes re-use by request) and Athens (Bank of Greece, own terms unclear): the data are taken from the BIS, under the BIS's terms, not from the compilers' sites.
- **Croatia wages (adopted 2026-12-13).** DZS "Statistika u nizu" workbook `place.xlsx`, linked from [podaci.dzs.hr/hr/statistika-u-nizu](https://podaci.dzs.hr/hr/statistika-u-nizu/); the file URL has a random folder, so the link is read from that page on every run. Sheet 9.3.2 (old method) to 2014-12, sheet 9.3.1 (JOPPD forms) from 2015-01; over 2015 the JOPPD sheet is 2.0% lower (break flagged at 2015-01). DZS states kuna years in euro at the fixed rate 7.53450, rounded to whole euros; the kuna value is rebuilt (x 7.53450) and converted at the period's average rate like every other currency. The PxWeb tables `T2_Eng` (2010–2013) and `T01` (2025) are a cross-check only: first run 60 months, largest gap 0.07%. The series ends 2025-12 (NKD 2007); 2026 is only in PxWeb `T01` (NKD 2025), so months after the workbook's last month come from `T01`, noted "T01, same basis as workbook 9.3.1" (2026-01 to 2026-09 on 2026-12-13); when the workbook covers them, it takes over. Sheet 9.3.1 has a stray column after XII 2025 (labelled VI. 2025, value 146), which is ignored and logged. The workbook carries "Users are kindly requested to state the source."
- **Levels** (decision 2026-12-19, option A): Bucharest, Athens, Pristina and Skopje are index only ("no official level with a matching basis"; no € level, cost of 70 m², kg of gold or months of salary). Skopje's NBRM index is built from asking prices and capped Low; NBRM publishes no € level, and AREC is not used (all rights reserved, no text layer).
- **Scriptable level probes (2026-12-13; both adopted the same day: Zagreb as a measured line, Ljubljana as a scripted anchor).**
  - **Zagreb, works.** DZS "Statistika u nizu" workbook `msi-gradevinarstvo.xlsx` (same page, random folder), sheet 3.1.8 "Average prices of new dwellings sold per 1 m²": rows Zagreb (all sellers) and Zagreb (trade companies and other legal entities, excluding POS), plus POS. Half-years and years, €/m², 2010-H1 to 2026-H1 (kuna years stated in euro at 7.53450; from 2023 whole euros). Zagreb 2025: €3,129 (all sellers); 2026-H1: €3,518. Format xlsx (tier 2), same reader as `place.xlsx`. Terms as DZS (attribution required). New dwellings only, so the badge would be "new-build sales".
  - **Ljubljana, partly.** GURS market reports (PDF, half-yearly and annual, 2007–2026-H1), CC BY 4.0. Used flats, Ljubljana: mean and median €/m² per half-year in the early reports (2010-H2: mean €2,470, median €2,410), mean only around 2015, median only in recent reports (2025: median €5,050, n = 1,365; 2026-H1: median €5,630, n = 742). Area label changes ("Ljubljana" → "TAO Ljubljana") and the table layout changes across years, so a full history parser would be fragile; parsing only the latest report's Ljubljana median (tier 3, strict validation) is feasible. No SURS €/m² level table in SiStat (indices only). The raw ETN transactions would allow a true average, but their download host blocks scripts.
- Minimum wages in North Macedonia, Serbia and Montenegro are set in net terms by law; Eurostat reports their gross equivalent, so the calculated net is a round trip and should land close to the legal net figure (a useful check).

## Working notes

Phase 1 (source research) cut-off: 2026-12-16.
Tier: A = official statistic for the measure itself, B = official but derived/anchored, C = listings or crowd-sourced.
Status: proposed → tested → adopted.

## Reuse terms

`reuse_terms` per source: **open licence** · **attribution required** · **unclear** · **not allowed** · **relay** (a service that passes on another source's data; the data's terms are the original source's). "Unclear" means no terms page was found or read yet, or the terms do not clearly cover automated access and republishing. Rule (CLAUDE.md): only sources whose terms allow automated access and republishing; a source marked unclear can run as an unpublished cross-check (`UNPUBLISHED_SOURCES`, `scripts/common.py`) but not as published data. Checked 2026-12-12.

The published sources carry a short form of these terms in `data/curated/source_publishers.csv` (one row per publisher, read by `scripts/build_sources.py` for page A5). When a row below changes, change that file too: the weekly run fails if a published source has no publisher there.

| Source | Used for | reuse_terms | Terms link | Notes |
| --- | --- | --- | --- | --- |
| BIS residential property prices (WS_DPP, WS_SPP) | Trend: Athens, Sofia, Bucharest, Zagreb, Ljubljana, Skopje, Belgrade, Serbia (published) | attribution required | [BIS terms for statistics](https://www.bis.org/terms_statistics.htm) | Decided 2026-12-13: "The use of the statistics is unrestricted, provided that... the BIS must be cited as the source" (quote supplied by Aleksandar; the page answers HTTP 403 to scripts and could not be re-read on 2026-12-13). No implied endorsement. Attribution per line: "BIS, based on <compiler>" (Bank of Greece, NSI Bulgaria, INS Romania, DZS Croatia, SURS Slovenia, National Bank of the Republic of North Macedonia, RGZ Serbia), set in `scripts/fetch_bis_capitals.py` |
| ECB euro reference rates (via Frankfurter) | FX: RON, HRK | attribution required | [ESCB statistics reuse policy](https://www.ecb.europa.eu/stats/ecb_statistics/governance_and_quality_framework/html/usage_policy.en.html) | "Source: ECB statistics." Monthly averages are our derivation and are labelled as such |
| National Bank of Romania, gold price (via Frankfurter) | Gold (published) | attribution required, non-commercial only | [Disclaimer & Copyright](https://www.bnr.ro/en/2573-disclaimer-copyright) (RO: [Termeni și condiții](https://www.bnr.ro/2281-termeni-si-conditii)) · [Monthly Bulletin 5/2025, p. 2](https://www.bnr.ro/uploads/2025-07-08monthlybulletin05_documentpdf_545_1751974213.pdf) | Website terms, read 2026-12-20 (the page body loads by script; read in a headless browser): reproduction or distribution of the website's content "is permitted provided the source is acknowledged"; information modified by the user must say so explicitly; paid uses must tell end users the data is free on bnr.ro; automated download allowed under the "Information for developers" recommendations. The gold price comes from the website's daily fixing (via Frankfurter), so these terms apply; the A5 terms link points here. The Monthly Bulletin's own notice is stricter ("Reproduction for educational and non-commercial purposes is permitted provided that the source is acknowledged"). The dashboard stays non-commercial while BNR data is used (CLAUDE.md) until that rule is revisited |
| National Bank of the Republic of North Macedonia (via Frankfurter) | FX: MKD (published) | attribution required | [NBRM web info](https://www.nbrm.mk/veb-info-en.nspx) · [NBRM statistics](https://www.nbrm.mk/statistika-en.nspx) | "Copying of the materials from the National Bank web site is allowed, under the condition that the NBRNM is stated as a source"; statistics: "the source of data needs to be indicated" |
| Banca d'Italia (via Frankfurter) | FX: ALL, RSD (published) | attribution required | [Copyright and Disclaimer](https://www.bancaditalia.it/footer/copyright/index.html?com.dotmarketing.htmlpage.language=1) · [ESCB statistics reuse](https://www.bancaditalia.it/statistiche/condizioni-utilizzo/index.html?com.dotmarketing.htmlpage.language=1) | Website information "may be freely reused without prior authorization": cite Banca d'Italia, link where possible, mark changes as ours, no implied endorsement |
| Frankfurter API | Delivery of the rates above | relay: free open-source API, no key; the data's terms are those of the source central banks (BNR, NBRM, Banca d'Italia, ECB), listed separately | [License & Terms](https://frankfurter.dev/license/) · [repo](https://github.com/lineofflight/frankfurter) | Checked 2026-12-12. Code under the MIT License. License page: "Frankfurter doesn't own the rates, so it can't give you rights the provider doesn't"; "If a provider publishes terms of use, they apply." FAQ: commercial use allowed, no API key, no quotas (rate-limited against abuse), attribution not required. Rates come as is, no warranty |
| Fixed pegs (BAM, BGN) | FX | not needed | [CBBH](https://www.cbbh.ba/) · [BNB](https://www.bnb.bg/) | Conversion rates set by law, not a dataset |
| FRED mirror of BIS QMKN628BIS | Skopje cross-check of the BIS series (QA only) | unclear | [FRED terms](https://fred.stlouisfed.org/legal/) | Reference copy only; the published series is BIS |
| Statistical Office of Serbia (SORS), open data 05010107IND02 | Level: Belgrade (published) | attribution required | [SORS copyright](https://www.stat.gov.rs/en-us/copyright/) | Commercial and non-commercial reuse; cite SORS and mark changes (EUR conversion, quarter split) |
| Republic Geodetic Authority (RGZ), quarterly market reports | Belgrade cross-check (unpublished) | unclear | [RGZ](https://www.rgz.gov.rs/) | Status: unpublished cross-check; reuse terms unclear; not requested. Site footer: "Сва права задржана" (all rights reserved); no reuse statement found |
| MONSTAT, prices of new dwellings | Level: Podgorica (published) | open licence | [MONSTAT terms of use](https://monstat.org/eng/page.php?id=2242&pageid=1) | CC BY 4.0: free use, reproduction and adaptation, commercial included; cite MONSTAT and mark modified or recalculated data (EUR quarters from half-years) |
| NSI Bulgaria, HFund releases 2010–2014 | Level: Sofia (published) | attribution required | [NSI general conditions](https://www.nsi.bg/en/pages/general-conditions-for-using-the-nsi-website-687) · [NSI licence](https://www.nsi.bg/en/pages/license-to-use-statistical-information-produced-and-disseminated-by-the-national-statistical-institute-485) | Users may "reproduce, disseminate and use statistical or other information provided by the NSI website"; "the User is obliged to indicate the source of information" |
| Kosovo Agency of Statistics (KAS/ASK), RPPI table IPBN02 | Trend: Pristina | attribution required | [KAS RPPI Q3 2025 publication](https://askapi.rks-gov.net/Custom/a101cc8d-242e-470f-9c27-27c205831e03.pdf) | No terms page on ask.rks-gov.net (site rendered by script). The publication states "Riprodhimi autorizohet nëse tregohet burimi" (reproduction authorised if the source is indicated) |
| DZS Croatia (PxWeb, release xlsx) | Zagreb trend, net wages (tested, not used) | attribution required | [Uvjeti korištenja](https://dzs.gov.hr/uvjeti-koristenja/76) | Checked 2026-12-12. Croatian only: "Zabranjeno je umnožavanje bilo koje publikacije Državnog zavoda za statistiku" in whole or in part without naming the Bureau as source. Nothing on commercial use or automated access |
| SURS Slovenia (SiStat) | Ljubljana trend, net wages (tested, not used) | attribution required | [SURS copyright](https://www.stat.si/StatWeb/en/StaticPages/Index/Copyright) | Checked 2026-12-12. Free use "for any purpose, including forprofit (commercial) and nonprofit purposes" if SURS is acknowledged as source; changes must be marked |
| GURS Slovenia, market reports and ETN data | Ljubljana level (tested) | open licence (CC BY 4.0) | [Javni dostop, pogoji uporabe](https://www.e-prostor.gov.si/dostopi/javni-dostop/) | Checked 2026-12-13: GURS data under CC BY 4.0, commercial and non-commercial use, sharing and adaptation allowed; every publication must cite "Geodetska uprava Republike Slovenije, data type and reference date". The bulk ETN download host (ipi.eprostor.gov.si, JGP app) answers HTTP 403 to scripts, robots.txt included; reports (PDF) on www.e-prostor.gov.si are reachable |
| INS Romania, Tempo (IPPR102, FOM106D/G) | Bucharest trend, net wages (tested, not used) | not usable (re-use by request) | [Re-use of ESS statistics](https://insse.ro/cms/en/content/re-use-ess-statistics) | Decided 2026-12-12: the re-use page routes re-use requests to INS (Data Dissemination Department), so INS data are not used. Romania wages come from Eurostat `earn_nt_net`. The page could not be quoted: insse.ro fails certificate verification for scripts and, with curl, answers with a JavaScript bot check (HTTP 503) |
| Bank of Greece | Athens level (blocked, 403) | unclear | [Bank of Greece](https://www.bankofgreece.gr/en) | Not reachable by script |
| Bank of Albania, real-estate survey | Tirana level (tested) | excluded: copyright retained, no reuse statement | [Terms of Use](https://www.bankofalbania.org/Term_of_Use/) | Checked 2026-12-12: "The Bank of Albania retains copyright and the other rights to the website and the content published therein." Footer: all rights reserved. Time-series xlsx link returns 404 |
| BHAS (new dwellings sold, CPI, net wages) | Sarajevo (tested; BiH total only) | attribution required | [BiH u brojkama 2025, p. 3](https://bhas.gov.ba/data/Publikacije/Bilteni/2026/NUM_00_2025_TB_1_HR.pdf) | Verified 2026-12-12 on the imprint page of the annual publication "BiH u brojkama 2025": "Obvezni ste da prilikom dozvoljenih radnji, u svom proizvodu ili aplikaciji navedete izvor podataka." (beside a note on the Council of Ministers' Open Government Partnership action plan). The CPI release (PRI_01, Oct 2026) ends with a CC BY 4.0 badge linked to the licence. The footer link "Uslovi korištenja" has no target |
| Eurostat (HICP, minimum wages, net earnings) | Inflation, minimum wages, model net earnings (adopted 2026-12-13: `scripts/fetch_eurostat.py`) | attribution required | [Copyright notice and free re-use of data](https://ec.europa.eu/eurostat/web/main/help/copyright-notice) | Checked 2026-12-12: reuse "for commercial or non-commercial purposes is authorised provided the source is acknowledged" (Commission Decision 2011/833/EU). `earn_nt_net` 2024 carries the break flag `b` for every country (+20% to +30% on 2023) |
| FZS (Federal Office of Statistics FBiH) | Sarajevo canton new-dwelling prices, FBiH wages (probed) | attribution required | [FZS](https://fzs.ba/) | Every release carries the request: 2016 releases "Those using data from this issue are requested to state the source" (e.g. 2.3.1, 20 May 2016); current releases "Users are kindly requested to state the source" ("Molimo korisnike da pri korištenju podataka navedu izvor"; 2.3.3 Q3 2026, 8.1.9 Sep 2026). No terms page on the site |
| State Statistical Office of North Macedonia (MakStat) | Skopje net wages (probed) | attribution required | [News release page (old site), Jan 2025 wages](https://www.stat.gov.mk/PrikaziSoopstenie_en.aspx?rbrtxt=40) · [stat.mk](https://www.stat.mk/) | Decided 2026-12-12, same standard as FZS. The old-site news release pages carry: "Податоците во објавеното соопштение се бесплатни. При користење, ве молиме наведете го изворот." / "Data in the published news release are free of charge. When using the data, please cite the source." The current releases on stat.mk (Dec 2025 to Sep 2026, HTML) carry no such line, and there is no terms page in EN or MK. NBRM publishes no average net wage series |
| INSTAT Albania | Tirana wages (probed; gross only) | attribution required | [Dissemination Policy & Guideline, Annex 1](https://www.instat.gov.al/media/nvfpwhqj/dissemination-policy-guideline.pdf) | Annex 1 "Rules for the Proper Use and Referencing of INSTAT's Statistical Data": data "must be accompanied by proper reference of source in any form of reuse"; format "Source: INSTAT – Institute of Statistics, [title], [date or year]"; processed data need "Processing and visualization: Institution X, based on data from INSTAT." Nothing on commercial use or automated access |
| AREC North Macedonia, Register of Prices and Rents | Not used (decided 2026-12-19) | not allowed | [AREC](https://www.katastar.gov.mk/) | Site footer: "Сите права задржани" (all rights reserved); no terms-of-use page. The CC0 copy on data.gov.mk (dataset 8fa57183) is one 2020 XLSX only. Report PDFs (annual 2025, H1 2026) have no text layer and give averages per municipality only, no City of Skopje figure. Not reachable from GitHub Actions. Not used, not even as a cross-check |

## Gold and exchange rates

| Measure | Use | Source | Format and access | Tier | Status |
| --- | --- | --- | --- | --- | --- |
| Gold price, 2010 to today (monthly history and weekly refresh) | History and weekly refresh | National Bank of Romania (BNR) official gold price, via Frankfurter API v2 `quotes=XAU&providers=bnr` | JSON/CSV, no API key; daily series 2010 onward; 2010 average €29,737/kg checked on every run | A | adopted |
| MKD per EUR | North Macedonia | National Bank of the Republic of North Macedonia (Frankfurter `providers=nbrm`, 1993–present) | JSON/CSV, no key | A | adopted |
| RSD per EUR | Serbia | Banca d'Italia official rate (Frankfurter `providers=bdi`; RSD listed for BDI by [`/v2/currency/RSD`](https://api.frankfurter.dev/v2/currency/RSD)). Daily spike test drops 2015-03-12 (114.22 vs ~120.5); monthly averages 2010–2026 within 0.22% of the National Bank of Serbia | JSON/CSV, no key | A | adopted 2026-12-12 |
| ALL per EUR | Albania | Banca d'Italia official rate (Frankfurter `providers=bdi`). Bank of Albania is not a Frankfurter provider | JSON/CSV, no key | A | adopted |
| BAM per EUR | Bosnia and Herzegovina | Fixed peg, 1.95583 BAM = 1 EUR (currency board), `data/curated/fx_pegs.csv` | Constant | A | adopted |
| RON per EUR | Romania | ECB reference rate (Frankfurter `providers=ecb`) | JSON/CSV, no key | A | adopted |
| BGN per EUR | Bulgaria to 2025 | Fixed at 1.95583 BGN = 1 EUR; euro from 2026, `data/curated/fx_pegs.csv` | Constant | A | adopted |
| HRK per EUR | Croatia to 2022 | ECB reference rate (Frankfurter `providers=ecb`), monthly average. Not the 7.53450 conversion rate: HRK floated until 2023 | JSON/CSV, no key | A | adopted |
| EUR | Montenegro, Kosovo, Greece, Croatia (from 2023), Slovenia | No conversion | Constant | A | adopted |

Notes:
- `scripts/fetch_gold_fx.py` fetches daily rates per provider and averages them per month itself (Frankfurter's `group=month` rounds the average; gold must be averaged as EUR/oz, not oz/EUR). Weekly rows hold the last trading-day close.
- Frankfurter is free, needs no key, has no daily or monthly caps, and allows commercial use ([License & Terms](https://frankfurter.dev/license/)). Each provider's figures stay under that provider's own terms.
- Requests name the provider explicitly (`providers=...`) so every rate traces back to one official source, not a blend. Gold uses BNR only: the Frankfurter blend of 14 providers spread about 5% on 2026-12-11 (€3,370–3,540/oz), too wide to cite as one figure.
- Sanity check: BNR 2010 average = €29,738/kg; the Dec 2025 report used €29,800/kg for 2010.
- Reference for checking dates: BNR's own yearly XML, `https://curs.bnr.ro/files/xml/years/nbrfxrates<year>.xml` (XAU in RON per gram; EUR/oz = XAU × 31.1034768 / EUR). Frankfurter's BNR value dated D equals BNR's fixing for D (checked 2026-12-12: same date, largest gap 0.0023%). The older `bnr.ro/files/xml/years/` path redirects to the BNR home page.

Links:
- [Frankfurter](https://frankfurter.dev/) · [currencies](https://frankfurter.dev/currencies/) · [providers](https://frankfurter.dev/providers/) · [NBRM provider](https://frankfurter.dev/providers/nbrm/) · [XAU](https://frankfurter.dev/currencies/xau/)
- [BNR yearly XML, 2026](https://curs.bnr.ro/files/xml/years/nbrfxrates2026.xml) (replace the year for others)

### Considered, not used

- **National Bank of Serbia, official middle rate (Frankfurter `providers=nbs`)**, for RSD. Used until 2026-12-12, replaced by Banca d'Italia: reuse needs prior written consent. [NBS copyright](https://nbs.rs/en/copyright/): "Files published on the NBS website may be saved, reproduced, distributed and used for commercial purposes only subject to prior written consent of the NBS."
- **World Bank Commodity Price Data ("Pink Sheet")**, gold (UK), monthly USD/troy oz, as a cross-check of the BNR gold price (with ECB EUR/USD). Not used: the BNR series already matches the 2026-12-11 reference file within 0.03%, and on 2026-12-12 the World Bank's dataset-terms link redirected to its general terms ("informational and non-commercial purposes only, unless otherwise stated"); no CC BY statement for this dataset was found. [Commodity Markets page](https://www.worldbank.org/en/research/commodity-markets)

## Apartment prices

Approach: a price level (€/m², official where possible) anchors each city; an official index carries the trend between measured points. Status as of 2026-12-11.

| Country | Capital | Level (€/m²) candidate | Trend candidate | Years | Tier (expected) | Open questions |
| --- | --- | --- | --- | --- | --- | --- |
| North Macedonia | Skopje | Real Estate Cadastre Agency (AREC), Register of Prices and Rents: achieved (transaction) prices per m² by municipality, quarterly and annual, from 2015. 2025 annual: Centar €1,692, Karposh €1,558, Aerodrom €1,419 | NBRM index for Skopje via BIS (FRED QMKN628BIS), quarterly, 2010 = 100, **built from advertised asking prices** | 2010– (transactions 2015–) | A (AREC level) / B (NBRM trend) | AREC site blocked from GitHub Actions (timeout, 2026-12-11); level source undecided |
| Serbia | Belgrade | Statistical Office (RZS), new dwellings, half-yearly, RSD/m², 2019-H1 to 2024-H1 (adopted). Cross-check: RGZ quarterly reports, Table 10, inner urban area, 2026– (unpublished) | BIS Belgrade index (RGZ, 2019-Q1 = 100) from 2017; BIS Serbia national index before 2017 | 2010– (level 2019–2024) | A level / B trend | — |
| Bulgaria | Sofia | NSI, average market prices of dwellings by district centre (Sofia included, to confirm) | NSI / BIS index | 2010– (to confirm) | A | Currency BGN to 2025; transaction or notary basis |
| Croatia | Zagreb | DZS, average price of sold new dwellings (annual; Zagreb split to confirm) | DZS house price index **for City of Zagreb**, quarterly, 2008– (base 2025 = 100) | 2008– | A/B | Level for existing dwellings |
| Slovenia | Ljubljana | Surveying and Mapping Authority (GURS), annual market reports, used flats in Ljubljana €/m², 2009– | SURS / BIS index | 2009– | A | Report extraction is manual (PDF per year) |
| Romania | Bucharest | No official €/m² found yet | INS / BIS index (Bucharest-Ilfov split to confirm) | 2010– (to confirm) | B/C | €/m² level likely from listings data (C) |
| Greece | Athens | Bank of Greece (to confirm whether €/m² is published) | Bank of Greece apartment price index **for Athens**, quarterly | 2010– | B | Level anchor source |
| Albania | Tirana | Bank of Albania real-estate survey (230 developers and agencies), half-yearly, 2013– | Bank of Albania housing price index | 2013– | B/C | Survey, not transactions; Tirana split |
| Bosnia and Herzegovina | Sarajevo | BHAS, new dwellings sold, quarterly, KM/m² (BiH total only: 3,311 KM in Q2 2026) | none found | to confirm | B/C | No Sarajevo figure at state level; check FBiH statistics institute |
| Montenegro | Podgorica | MONSTAT, new dwellings, quarterly, **Podgorica** €/m² (2,395 in Q1 2026) | MONSTAT series itself | 2006– (quarterly 2011–) | A | New dwellings only |
| Kosovo | Pristina | none found | Kosovo Agency of Statistics RPPI, Prishtina region, 2018 = 100, quarterly from 2018: "based on actual market transactions" registered by the Kosovo Cadastral Agency (KAS, [RPPI Q3 2025, 28.01.2026](https://askapi.rks-gov.net/Custom/a101cc8d-242e-470f-9c27-27c205831e03.pdf)) | 2018– | B | Level anchor source |

### Script probe, 2026-12-11

Tested by `scripts/probe_sources.py` from the local PC and from GitHub Actions (two runs). Full table: [qa/source_probe_2026-12-11.md](../qa/source_probe_2026-12-11.md). Rank per CLAUDE.md: 1 API/CSV, 2 structured file, 3 PDF, 4 excluded. Usable = GitHub Actions reaches it.

| Capital | Source | Measure | Rank | GitHub Actions | Status |
| --- | --- | --- | --- | --- | --- |
| Athens, Sofia, Bucharest, Zagreb, Ljubljana, Skopje | BIS detailed residential property prices (`WS_DPP`), capital-city series: GR `Q.GR.3.8.0.0.1.0` (Athens + suburbs, flats, Bank of Greece), BG `Q.BG.2.1.0.1.1.0` (Sofia, 2015–), RO `Q.RO.2.8.1.1.6.0` (Bucharest, existing flats), HR `Q.HR.2.1.0.1.6.0` (Zagreb), SI `Q.SI.2.8.1.1.6.0` (Ljubljana, existing flats), MK `Q.MK.2.8.0.0.1.0` (Skopje, asking prices) | trend (index; base years differ) | 1 | reachable | tested |
| Skopje | BIS `WS_SPP` `Q.MK.N.628` (national, 2010 = 100); FRED mirror QMKN628BIS for cross-check | trend | 1 | reachable | tested |
| Skopje | AREC Register of Prices and Rents | level | 3 | **timeout in both runs** | blocked |
| Belgrade | SORS open data 05010107IND02 (CSV download link), City of Belgrade (Grad Beograd), new dwellings, RSD/m², half-years and annual, 2019-H1 to 2024-H1 | level | 1 | not yet tested from GitHub | adopted: `scripts/fetch_belgrade.py`. Dataset last updated Sep 2024 |
| Belgrade | SORS table 05010105, Beogradska oblast, 2011–2018 | level | none fits | page embeds only 2018; full table only through the form-based viewer | blocked: no download route |
| Sofia | NSI Infostat 1434 / 1439, average market prices of dwellings, district centres | level | none fits | reachable, but no data in the response | blocked: no API (see below) |
| Sofia | NSI quarterly "HFund" release PDFs, average market prices of dwellings, Sofia (capital), BGN/m², 2010-Q1 to 2014-Q4 (the survey ended in 2014) | level | 3 | reachable | adopted: `scripts/fetch_sofia_nsi.py` (one-time history load) |
| Zagreb | DZS PxWeb API, table ME_PS14 (City of Zagreb index) | trend | 1 | reachable | tested |
| Zagreb | DZS release xlsx (URL changes per release) | trend | 2 | 1 of 2 runs (read timeout) | tested, flaky; API preferred |
| Ljubljana | SiStat PxWeb API, table 0419001S (existing flats, Ljubljana municipality) | trend | 1 | reachable | tested |
| Ljubljana | GURS annual report PDF | level | 3 | reachable | tested |
| Podgorica | MONSTAT cumulative workbook ("Data" link on the release page, URL changes per quarter): half-years 2006–2010, quarters 2011–, annual averages | level | 2 | reachable | adopted: `scripts/fetch_podgorica.py` |
| Tirana | Bank of Albania survey PDF | level | 3 | reachable | tested; no time-series file found |
| Sarajevo | BHAS release PDF (BiH total only) | level | 3 | reachable | tested; no Sarajevo figure |
| Athens | Bank of Greece statistics page | level | – | **403 in both runs** (also locally) | blocked; trend via BIS instead |
| Bucharest | INS Tempo API, IPPR102 (Bucharest existing flats, 2016–) | trend | 1 | reachable | tested (plain HTTP only) |
| Pristina | Kosovo Agency of Statistics PxWeb, IPBN02 (Prishtina region, 2018 = 100) | trend | 1 | 1 of 2 runs (connection error) | adopted: `scripts/fetch_kosovo.py` (with retries). Sales line: registered transactions (KAS RPPI Q3 2025 publication) |
| Belgrade | BIS `WS_DPP` `Q.RS.6.8.0.3.6.0` (Belgrade, all flats, RGZ, 2017–) and `WS_SPP` `Q.RS.N.628` (Serbia, whole country, 2000–) | trend | 1 | reachable (2026-12-12) | adopted: `scripts/fetch_bis_capitals.py` |
| Belgrade | RGZ quarterly market reports (PDF, links read from the listing page), Table 10, Belgrade inner urban area | level | 3 | reachable (2026-12-12) | adopted as unpublished cross-check: `scripts/fetch_belgrade_rgz.py` (2026 layout only) |

Findings:
- **Skopje, AREC certificate.** The server sends only its leaf certificate (`*.katastar.gov.mk`, valid to 2027-02-10) without the intermediate *Sectigo Public Server Authentication CA OV R36* (published at `http://crt.sectigo.com/SectigoPublicServerAuthenticationCAOVR36.crt`). No certificate was added: GitHub Actions cannot reach the host at all, so the fix would not make the source usable.
- **Sofia, NSI.** No API or open-data route found. Infostat renders its table on the server after a form submission; the CSV/Excel buttons build the file in the browser from that table. The national open-data portal API (data.egov.bg) returns 403 to scripts. Current quarterly PDFs give % changes only. Levels exist in the "HFund" releases up to Q4 2014 and are parsed from PDF; from 2015 the trend is the BIS Sofia index. The two do not overlap: bridging 2014-Q4 to 2015-Q1 is a methodology decision still open.
- **Athens, Bank of Greece.** Akamai returns 403 from both the PC and GitHub. The Bank of Greece Athens index reaches us through BIS.

Coverage notes:
- BIS covers 7 of the 11 countries (BG, HR, GR, MK, RO, RS, SI). Not covered: BA, AL, ME, XK.
- BIS detailed series give a capital-city trend for 7 capitals, Belgrade included (from 2017). There is no "big cities" series for Serbia in BIS; RGZ's "bigger cities" (Belgrade, Novi Sad, Niš, Kragujevac) appear only as an image table in its index PDF.
- Several level sources cover **new dwellings only** (RS, HR, BA, ME); others cover all dwellings. Definition per city goes into the methodology and the confidence rating.

Links:
- [BIS property price sources](https://www.bis.org/pages/statistics/pp-sources.pdf) · [BIS data portal](https://data.bis.org/topics/RPP) · [Skopje index on FRED](https://fred.stlouisfed.org/data/QMKN628BIS)
- [RZS dwellings](https://www.stat.gov.rs/en-US/oblasti/gradjevinarstvo/stanovi) · [NSI market prices of dwellings](https://www.nsi.bg/en/statistical-data/90/304) · [DZS house price indices Q1 2026](https://podaci.dzs.hr/2026/en/121606)
- [GURS annual real-estate reports (2023)](https://www.e-prostor.gov.si/fileadmin/Podrocja/Trg_vrednosti_nep/Trg_nepremicnin/Porocila_o_trgu_nepremicnin/2023/The_2023_annual_report.pdf) · [MONSTAT release Q1 2026](https://monstat.org/eng/novosti.php?id=4359)
- [Bank of Albania real-estate survey](https://www.bankofalbania.org/Financial_Stability/Analysis_and_studies/Surveys/Survey_on_the_developments_in_the_real_estate_market_in_Albania.html) · [BHAS Q2 2026 release](https://bhas.gov.ba/data/Publikacije/Saopstenja/2026/CON_05_2026_Q2_1_HR.pdf)
- [IMF Kosovo RPPI technical assistance](https://www.imf.org/en/publications/cr/issues/2023/12/11/republic-of-kosovo-technical-assistance-report-residential-property-price-index-mission-542284)

## Salaries (average and minimum, net)

| Country | Measure | Years | Net or gross | Source | Link | Notes |
| --- | --- | --- | --- | --- | --- | --- |

### Gross wages and tax rules (gross-to-net, adopted 2026-12-13)

- **Gross wages** (`scripts/fetch_gross_wages.py`, same publishers and terms as the net series): MakStat 125_PazTrud_Mk_bruto_ml; SORS 2403040101IND02 "Average gross earnings"; MONSTAT `BRUTO`; DZS `place.xlsx` sheets 9.3.4 and 9.3.3; SiStat gross tables. Output `gross_wage_<country>.csv`.
- **Minimum wage in national currency**: Eurostat `earn_mw_cur`, `currency=NAC` (`minimum_wage_eurostat_nac.csv`); HR before 2023 and BG before 2026 are stated in euro at the fixed rates.
- **Tax rules** (`data/curated/tax_parameters.csv`, reviewed 2026-12-13):
  - North Macedonia: [UJP yearly allowance notices](https://ujp.gov.mk/mk/plakjanje/licno_osloboduvanje/2026) (one URL per year, with the Sluzben vesnik number) and the [UJP contribution-rate table](https://www.ujp.gov.mk/mk/javnost/soopstenija/pogledni/987).
  - Serbia: the [Personal Income Tax Law register](https://pravno-informacioni-sistem.rs/eli/rep/sgrs/skupstina/zakon/2001/24/1/reg) (amendments by Sl. glasnik number), Government notices 5/2016 and 4/2019, the [contributions law](https://pravno-informacioni-sistem.rs/SlGlasnikPortal/eli/rep/sgrs/skupstina/zakon/2004/84/7/reg), and Government and Ministry pages for the hourly minimum wage 2020–2026.
  - Croatia (reviewed 2026-12-14): Zakon o porezu na dohodak and Zakon o doprinosima as published in [Narodne novine](https://narodne-novine.nn.hr/) (issue per row in `source_url`); Zagreb rates from the Tax Administration rate tables ([2024](https://porezna-uprava.gov.hr/UserDocsImages/Arhiva/Dokumenti%20vijesti/Stope_poreza_na_dohodak.xlsx), [2026](https://porezna-uprava.gov.hr/UserDocsImages/Portal_porezne_konkurentnosti/Odluke_JLS/Porezne%20stope%20godi%C5%A1njeg%20poreza%20na%20dohodak/Tablica%20poreznih%20stopa%20godi%C5%A1njeg%20poreza%20na%20dohodak%20za%202026%20godinu.xlsx)).
  - Slovenia (reviewed 2026-12-14): FURS yearly tables of withholding brackets and allowances ([archive 2008–2022](https://www.fu.gov.si/fileadmin/Internet/Davki_in_druge_dajatve/Podrocja/Dohodnina/Letna_odmera_dohodnine/Opis/Arhiv_Lestvica_za_odmero_dohodnine_in_olajsave.zip), then `Lestvica_za_leto_YYYY.docx`); OZP from [ZZZS](https://zavezanec.zzzs.si/prispevki-za-obvezno-zdravstveno-zavarovanje/obvezni-zdravstveni-prispevek/) and [Uradni list 2026](https://www.uradni-list.si/glasilo-uradni-list-rs/vsebina/2026-01-0608/visina-obveznega-zdravstvenega-prispevka).
  - Bulgaria (reviewed 2026-12-14): [NOI contribution table](https://nssi.bg/wp-content/uploads/Trudov_dogovor_vnoski.pdf) (rates and insurable-income ceiling by period) and the [Ministry of Finance](https://www.minfin.bg/bg/827) for the 10% tax.
  - Cross-checks only: PwC tax summaries, Paragraf archive.
- **Model net for validation**: Eurostat `earn_nt_net` in national currency, gross (`estruct=GRS`) and net (`NET`) at 100% of the average wage, single person without children (`model_earnings_gross_eurostat_nac.csv`, `model_earnings_net_eurostat_nac.csv`; BG, RO, EL, HR, SI). Used only to check the tax rows; same Eurostat terms as above.

## Inflation (CPI)

| Country | Years | Source | Link | Notes |
| --- | --- | --- | --- | --- |
