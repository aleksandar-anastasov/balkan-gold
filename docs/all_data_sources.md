# All-data tier: source search

Search done on 2026-12-20. **Brought into the data on 2026-12-20** (no dashboard page yet): Deloitte Property Index as All data (`scripts/fetch_deloitte.py`), MPGI as Zagreb's second Official source (`scripts/fetch_zagreb_mpgi.py`, 2019–2025 reachable, not 2012), and Tirana's net wage and net minimum wage from INSTAT gross with Law 29/2023 rules (`scripts/fetch_wages_albania.py`, `tax_parameters.csv`). Imobiliare.ro and City Expert stay excluded. Later decisions (2026-12-20): the MPGI–DZS gap counts as a difference of basis (Zagreb's € level stays Medium), MPGI's 2012–2018 tables on eizg.hr are skipped (no certificate change), and Deloitte's latest edition gives the current figure with earlier editions kept as history (Tirana and Bucharest 2025, Athens anchored on 2025). Details in `docs/methodology.md`. The rules for this tier are in `CLAUDE.md` ("All-data tier"); the Official tier and its sources are in `docs/sources.md`.

**How each candidate was checked.** One scripted request per page with the project's User-Agent (`balkan-gold/0.1 (+https://github.com/aleksandar-anastasov/balkan-gold)`), at least 2 seconds apart. Each check read robots.txt with Python's `urllib.robotparser` (`can_fetch` for our User-Agent), then the terms page and the data page, and parsed one sample value. A bot check, a firewall rejection or a JavaScript-only page counts as "not reachable by script"; nothing was done to get around one.

**Verdicts.**
- **usable official:** a public body, with terms that allow reuse.
- **usable all-data:** not official, but the terms allow reuse or don't expressly forbid automated access, and robots.txt allows the page.
- **excluded:** the reason is given.

Where terms expressly forbid reuse by third parties, the source is excluded even if robots.txt allows the page (see Imobiliare.ro).

## Anchors for the index-only capitals (decision 2026-12-21)

Restrictive terms no longer exclude a source for an All-data anchor (one aggregate figure, cited, non-commercial; CLAUDE.md, All-data tier). Logins, paywalls, CAPTCHAs and bot blocks still do: such figures are read by hand and entered in `data/curated/anchors.csv` (`tier = all_data`).

| City | Anchor in use | Basis | Cross-checks (not used) | kg of gold for 70 m², first year → latest |
|---|---|---|---|---|
| Skopje | €1,680/m², Q3 2024, NBRM average (asking) price, via [Republika](https://english.republika.mk/?p=406) | asking (same as the NBRM index) | AREC Register of Prices 2025 ([report](https://www.katastar.gov.mk/2026/03/24/godisen-izvestaj-registar-na-ceni-i-zakupnini-za-2025/), PDF pp. 18 and 20, read from page images): recorded sales in the 8 Skopje municipalities weighted by contracts, €1,294 (older flats €1,304 over 2,230 contracts, new €1,282 over 2,056); rejected as anchor (transaction level incl. older stock against an asking index). cenakvadrat.com asking average €2,327 (15 Dec 2026); kvadrat.house €1,449 (Q2 2026, unverified) | 2.56 (2010) → 1.36 (Q3 2026) |
| Pristina | €1,367/m², 2024-Q4, weighted average of listings (Endrit Pllashniku), via [Reporteri.net](https://reporteri.net/en/NEWS/vazhdon-rritja-e-cmimit-te-banesave-ne-kosove-2380-euro-metri-katror-ne-qender-te-prishtines/) | asking (index: registered sales) | median €1,250; Scan TV/Alfapress 2025 one-bedroom asking €1,330; Numbeo €1,314 outside centre, €2,226 centre (Dec 2026). No €/m² in the CBK Financial Stability Reports 21 and 22 (text searched); KAS publishes an index only | 2.25 (2018) → 0.90 (Q3 2026) |
| Athens | €2,500/m², 2026-Q1, Spitogatos asking price, Athens – Center, via [Global Property Guide](https://www.globalpropertyguide.com/europe/greece/price-history) (read by hand) | asking (index: bank valuations) | Investropa about €3,000 median 2026; Numbeo €3,031–3,613 (Dec 2026); replaced Deloitte 2025 new-build bid (€4,364) | 4.68 (2010) → 1.42 (Q2 2026) |

Re-checked on 2026-12-21 for Bucharest, Tirana and Athens: Imobiliare.ro (the fetch tool refuses the site), Global Property Guide (403), Spitogatos (bot check), Bank of Greece (403) and the Bank of Albania statistics pages (no €/m² level found). Bucharest and Tirana keep Deloitte.

## Summary

| City | € per m² level (priority) | Second price source | Result |
|---|---|---|---|
| Skopje | MakStat contracted-construction price, Skopje, 1999–2019 (official, archived, cost basis) | – | No current level found. MakStat is history only, and a different basis |
| Bucharest | Deloitte Property Index, all dwellings, annual | – | Deloitte only. Imobiliare.ro excluded by its terms |
| Tirana | Deloitte Property Index, new-build bid price, annual | – | Deloitte only |
| Athens | Deloitte Property Index, new-build bid price, annual | – | Deloitte only. Spitogatos and Bank of Greece block scripts |
| Pristina | – | – | Nothing usable found |
| Belgrade | (has an official level) | Deloitte Property Index | Deloitte. SORS is already the primary |
| Sofia | (has an official level) | – | Nothing usable: alo.bg and imot.bg forbid it in their terms |
| Zagreb | (has an official level) | MPGI "Pregled tržišta nekretnina", median of all flats sold, annual, 2012– | **Official second source found.** Deloitte too |
| Ljubljana | (has an official level) | Deloitte Property Index | Deloitte |
| Sarajevo | (has an official level) | Deloitte Property Index | Deloitte. BHAS has no city split |
| Podgorica | (has an official level) | – | Nothing usable: the central bank, Estitor and Realitica block scripts |
| Tirana wages | INSTAT gross (in use) | – | **Calculated from 2024** (2026-12-20): Law 29/2023 read once in a headless browser on qbz.gov.al (see the last section) |

**Deloitte Property Index.** Deloitte is the one non-official source that recurs: an annual PDF with one figure per city, mostly new-build "average bid prices". Its terms allow copying and distributing "for informational, noncommercial purposes" with attribution, but "not modify". Its city list changes between editions: the 2025 edition has Tirana, Sarajevo, Zagreb, Athens, Bucharest, Belgrade and Ljubljana, and no Skopje, Sofia, Podgorica or Pristina. The 2026 edition's chart page no longer gives names and values on the same text line, so a parser has to place the values by word position and fail on any change.

## Candidates

Every test fetch was made on 2026-12-20.

### Skopje

| Candidate | Measure | Years, frequency | URL | Access | Terms / robots (quoted) | Verdict | Test fetch, sample |
|---|---|---|---|---|---|---|---|
| MakStat PxWeb `125_GradMkCeniStanoviM2_ml`, "average prices of flats for which construction was contracted, per m²", Skopje | € per m² level (MKD) | 1999–2019, annual; archived (last update 2020-04-02) | [PxWeb API](https://makstat.stat.gov.mk/PXWeb/api/v1/mk/MakStat/Ceni/IndeksTrosGradeznistvo/CeniStanovi/125_GradMkCeniStanoviM2_ml.px) | PxWeb JSON API | No robots.txt (404). MakStat releases: "Data in the published news release are free of charge. When using the data, please cite the source." (see `docs/sources.md`) | usable official, history only. It is a contract price (land, construction and other costs), not a market price, and it stops in 2019 | 200, JSON. Skopje total 2010: 64,127 MKD/m²; 2019: 48,204 MKD/m² (about €1,042 and €784 at the annual average rate) |
| AREC (Real Estate Cadastre Agency), Register of Prices and Rents | € per m² by municipality | 2015–, quarterly and annual | [katastar.gov.mk](https://www.katastar.gov.mk/) | Report PDFs without a text layer; not reachable from GitHub Actions | Footer: "Сите права задржани" (all rights reserved) | excluded (decided 2026-12-19) | Not fetched again |
| Pazar3.mk | Listings | – | [pazar3.mk](https://www.pazar3.mk/) | – | robots.txt allows public pages (blocks account paths) | excluded: listing site, no published aggregate | 503 to the script |
| Reklama5.mk | Listings | – | [reklama5.mk](https://www.reklama5.mk/) | – | robots.txt blocks named crawlers (SemrushBot, AhrefsBot, PetalBot, Baiduspider and others), not `*` | excluded: listing site, no published aggregate | 200, homepage only |
| Numbeo | Crowd-sourced € per m² (city centre, outside) | current, rolling | [numbeo.com/property-investment/in/Skopje](https://www.numbeo.com/property-investment/in/Skopje) | HTML | Terms of Use: "Automated data collection methods (such as scraping or crawling) are strictly prohibited unless you have obtained prior written permission from Numbeo." | excluded (also for every other city) | 200. City centre 149,958 MKD/m² (one page read before the terms; not fetched again) |
| Global Property Guide | € per m² (asking, centre apartments) | current | [North Macedonia price history](https://www.globalpropertyguide.com/europe/north-macedonia/price-history) | HTML | robots.txt: `Disallow:` (empty). Terms: "Reproducing, distributing, scraping, or reselling our content is strictly prohibited without prior written consent." | excluded (also for every other city) | 200. "€/sq.m · Avg. 1,854 Centre Apartments - Skopje" |

### Bucharest

| Candidate | Measure | Years, frequency | URL | Access | Terms / robots (quoted) | Verdict | Test fetch, sample |
|---|---|---|---|---|---|---|---|
| Imobiliare.ro index | Asking € per m², apartments | 2010–, monthly | [Indice imobiliar București](https://www.imobiliare.ro/indicele-imobiliare-ro/bucuresti) | HTML (values in the page) | robots.txt allows the page (it blocks `/api/`, search filters and others). Terms §21: "Modificarea, prelucrarea ulterioară și utilizarea de către terți, în orice fel de medii, nu sunt permise." (modification, further processing and use by third parties, in any media, are not permitted) | excluded: reuse by third parties expressly not permitted. §21 is written about listing data; whether it covers the index is your call | 200. November 2026, apartments: 2,327 €/m² (+6.8% a year) |
| Deloitte Property Index, 14th edition (Aug 2025) | Bid price € per m², **all dwellings** (new and older) | annual (editions since 2011) | [PDF](https://www.deloitte.com/content/dam/assets-zone2/at/de/docs/presse/2025/Deloitte%20Property%20Index%202025.pdf) | PDF, text layer | robots.txt allows. [Deloitte terms](https://www.deloitte.com/gr/en/legal/terms-of-use.html): "you are authorized to view, copy, print, and distribute (but not modify) the content … for informational, noncommercial purposes only, and … any copy … must include the copyright notice or other attribution" | usable all-data (asking, annual) | 200, 24.6 MB. "Bucharest (RO)** 1,757" (2024) |
| analizeimobiliare.ro | Market analyses | – | [analizeimobiliare.ro](https://www.analizeimobiliare.ro/) | – | robots.txt allows | excluded for now: unreachable (HTTP 522, origin timeout); test again | 522 |
| Storia.ro | Listings | – | [storia.ro](https://www.storia.ro/) | – | robots.txt fetched | excluded: listing site, no published aggregate found | 200, homepage only |
| INS Romania, Tempo IPPR102 | Index | 2016– | [insse.ro](https://insse.ro/cms/en/content/re-use-ess-statistics) | API | Re-use by request to INS | excluded (decided 2026-12-12) | Not fetched again |

### Tirana

| Candidate | Measure | Years, frequency | URL | Access | Terms / robots (quoted) | Verdict | Test fetch, sample |
|---|---|---|---|---|---|---|---|
| Deloitte Property Index 2025 | Bid price € per m², new dwellings | annual | as above | PDF | as above | usable all-data (asking, new-build, annual) | "Tirana (AL) 2,000" (2024). The 2026 edition marks Tirana "All Dwellings (New + Older)" |
| Bank of Albania, real-estate survey | Price index of dwellings sold, Tirana (Fisher, 2013 = 1; survey of 230 agents and developers, with INSTAT) | 2013 annual, 2014 quarterly, half-yearly from 6MI_2015 | [Survey page (Albanian)](https://www.bankofalbania.org/Stabiliteti_Financiar/Analiza_dhe_studime/Vrojtime/Vrojtim_mbi_Ecuria_e_Tregut_te_Pasurive_te_Paluajtshme_ne_Shqiperi.html), link "Seri kohore" (xlsx, new file name each edition) | xlsx, read by script (`scripts/fetch_tirana_boa.py`) | "The Bank of Albania retains copyright and the other rights to the website and the content published therein." No ban on automated access; no robots.txt (404); no bot check | excluded 2026-12-12; **usable all-data since 2026-12-22**: published aggregate index, cited with attribution (`reuse_terms = cited figure`, All data only), index only (no € level), Low | 6MI_2026 = 3.411 (2013 = 1). The 6MI_2026 file repeats the national value for Tirana in 6MII_2025 (3.6055); the edition's text says Tirana was almost unchanged, so that period is dropped, never replaced. Currency not stated (agents answer in lek or euro, "converted into the same currency"); used as published in euro terms, the reading closer to Deloitte (decided by data 2026-12-22, `docs/methodology.md`) |
| INSTAT, Construction Cost Index for dwellings | Cost index | 1993–, quarterly | [INSTAT CCI](https://www.instat.gov.al/en/themes/prices/construction-cost-index/) | PDF | No robots.txt (404). INSTAT Annex 1: data "must be accompanied by proper reference of source in any form of reuse" | excluded: input costs (materials, labour), not dwelling prices; national | 200 |
| Merrjep.al | Listings | – | [merrjep.al](https://www.merrjep.al/) | – | robots.txt blocks account and admin paths only | excluded: listing site, no published aggregate | 200; the terms link returns a "Na vjen keq" (sorry) page |

### Athens

| Candidate | Measure | Years, frequency | URL | Access | Terms / robots (quoted) | Verdict | Test fetch, sample |
|---|---|---|---|---|---|---|---|
| Spitogatos Property Index (SPI) | Asking € per m² by area | quarterly | [spitogatos.gr](https://www.spitogatos.gr/en/spi) | – | robots.txt allows (`Disallow: /mySpitogatos/`, map search and annual reports) | excluded: bot protection | 200 with a "Pardon Our Interruption" bot-check page, for the index and the terms |
| Bank of Greece | Apartment price indices | quarterly | [bankofgreece.gr](https://www.bankofgreece.gr/en/statistics/real-estate-market) | – | robots.txt itself returns 403 | excluded: "Access Denied" (403) to scripts. Bank of Greece data reach us through the BIS | 403 |
| ELSTAT | – | – | [statistics.gr](https://www.statistics.gr/) | – | robots.txt allows | excluded: no € per m² dwelling price series found | 200 |
| Deloitte Property Index 2025 | Bid price € per m², new dwellings | annual | as above | PDF | as above | usable all-data | "Athens (GR) 4,098" (2024) |

### Pristina

| Candidate | Measure | Years, frequency | URL | Access | Terms / robots (quoted) | Verdict | Test fetch, sample |
|---|---|---|---|---|---|---|---|
| Kosovo Cadastral Agency (AKK) | – | – | [akk.rks-gov.net](https://akk.rks-gov.net/) | PDF reports | robots.txt allows | excluded: no price statistics. The 2023 annual report (83 pages) reports activity and budget; "Çmimore" is the agency's fee list | 200; report PDF 7.5 MB, no €/m² figure |
| KAS RPPI (in use, Official tier) | Index, Prishtina region | 2018–, quarterly | see `docs/sources.md` | PxWeb | "Riprodhimi autorizohet nëse tregohet burimi" | in use; no level | – |
| Merrjep.com | Listings | – | [merrjep.com](https://www.merrjep.com/) | – | robots.txt blocks account paths only | excluded: listing site, no published aggregate | 200, homepage only |
| Deloitte Property Index | – | – | – | – | – | Pristina is not covered | – |

### Belgrade (second source)

| Candidate | Measure | Years, frequency | URL | Access | Terms / robots (quoted) | Verdict | Test fetch, sample |
|---|---|---|---|---|---|---|---|
| Deloitte Property Index 2025 | Bid price € per m², new dwellings | annual | as above | PDF | as above | usable all-data | "Belgrade (RS) 2,436" (2024) |
| SORS, prices of new dwellings | € per m² level (RSD) | 2011–2024, half-yearly | [Dwellings](https://www.stat.gov.rs/en-US/oblasti/gradjevinarstvo/stanovi) | Open data | SORS copyright: reuse with citation | already the Belgrade primary (`05010107IND02`); not a second source. Built from RGZ data since 2019; latest release H1 2024 | 200. "Grad Beograd … 307297" RSD/m², H1 2024 |
| CBRE, Belgrade Residential Figures | Realised € per m², new-build | quarterly | [PDF](https://mktgdocs.cbre.com/2299/4ab3c34d-88d2-4c6a-9e7d-90512d9a39ca-1367771865/Belgrade_Residential_Figures_Q.pdf) | PDF | Terms: "You agree that you will not: (i) use the site to reproduce, transmit, display or distribute copyrighted material in any medium or via any method without CBRE's express written permission" | excluded | 200, 1.2 MB |
| City Expert (agency blog) | Market reports | irregular | [cityexpert.rs blog](https://cityexpert.rs/blog/en/real-estate-market/) | HTML | robots.txt allows the blog. Terms: "It is prohibited to use or try to access the materials, content, and information in a way that is not already provided or offered on the website." | excluded (borderline: read as forbidding scripted access) | 200 |
| nekretnine.rs, price pages | Asking € per m² | – | [nekretnine.rs](https://www.nekretnine.rs/en/cene-nekretnina/) | – | robots.txt not served (status 103) | excluded: bot protection (403) | 403 |

### Sofia (second source)

| Candidate | Measure | Years, frequency | URL | Access | Terms / robots (quoted) | Verdict | Test fetch, sample |
|---|---|---|---|---|---|---|---|
| alo.bg, "Средни цени" | Asking € per m² | 2013–, monthly | [alo.bg/sredni_ceni](https://www.alo.bg/sredni_ceni/?istoriya=1) | HTML | robots.txt allows the page. [Terms](https://www.alo.bg/agreement.html) forbid "всяко автоматизирано извличане, събиране, копиране, индексиране, наблюдение или друго автоматизирано получаване или обработване на Обяви, Съдържание или други данни" (any automated extraction, collection, copying … of ads, content or other data) | excluded | 200. Sofia 2,595 €/m² |
| imot.bg, "Средни цени" | Asking € per m² by district | 1995–, weekly | [imot.bg/sredni-ceni](https://www.imot.bg/sredni-ceni) | HTML (windows-1251) | robots.txt allows. The page: "Данните и информацията от услугата "Средни цени" са само за лична употреба на потребителите на сайта Imot.bg." (personal use only; the data belong to the site owner) | excluded | 200. Banishora 2,456 €/m² (week of 17.12.2026) |
| homes.bg | Listings and statistics | – | [homes.bg](https://www.homes.bg/) | JavaScript app | robots.txt allows everything | excluded: no aggregate in the served HTML (the `/stats` page is an empty app shell) | 200 |
| Deloitte Property Index | – | – | – | – | – | Sofia is not covered | – |

### Zagreb (second source)

| Candidate | Measure | Years, frequency | URL | Access | Terms / robots (quoted) | Verdict | Test fetch, sample |
|---|---|---|---|---|---|---|---|
| MPGI with EIZ, "Pregled tržišta nekretnina Republike Hrvatske" | Median € per m², all flats sold (contract register eNekretnine), Grad Zagreb | annual; tables back to 2012 | [2024 edition](https://mpgi.gov.hr/UserDocsImages/dokumenti/stambeno/Pregled-trzista-nekretnina-2024.pdf) · [2024–2025 presentation](https://mpgi.gov.hr/UserDocsImages/dokumenti/stambeno/Rasic_Pregled-trzista-nekretnina_2024_2025.pdf) | PDF with a text layer | No robots.txt (404). [MPGI terms](https://mpgi.gov.hr/uvjeti-koristenja/76): "Sadržaji s ovih stranica mogu se prenositi bez posebne dozvole uz navođenje izvora … Dakle, ponovna upotreba je dopuštena uz uvjet da bude naveden izvor podataka." (reuse allowed with the source named) | **usable official** (transactions, all flats; annual) | 200, 35.7 MB. Table 3.2: "Grad Zagreb … 2.332 2.682 15,0%" (median €/m² 2023 and 2024). The 2025 presentation: Grad Zagreb 2,917 €/m². The full 2025 edition is hosted on eizg.hr, which fails certificate verification (no fix tried) |
| Deloitte Property Index 2025 | Bid price € per m², new dwellings | annual | as above | PDF | as above | usable all-data | "Zagreb (HR) 2,917" (2024) |

### Ljubljana (second source)

| Candidate | Measure | Years, frequency | URL | Access | Terms / robots (quoted) | Verdict | Test fetch, sample |
|---|---|---|---|---|---|---|---|
| Deloitte Property Index 2025 | Bid price € per m², new dwellings | annual | as above | PDF | as above | usable all-data | "Ljublana (SI) 5,500" (2024; the source misspells it) |
| nepremicnine.net | Listings | – | [nepremicnine.net](https://www.nepremicnine.net/) | – | robots.txt behind the same block | excluded: bot check ("Just a moment…", 403) | 403 |

### Sarajevo (second source)

| Candidate | Measure | Years, frequency | URL | Access | Terms / robots (quoted) | Verdict | Test fetch, sample |
|---|---|---|---|---|---|---|---|
| Deloitte Property Index 2025 | Bid price € per m², new dwellings | annual | as above | PDF | as above | usable all-data | "Sarajevo (BA) 1,823" (2024) |
| BHAS, CON_05 prices of new dwellings sold | € per m² level (KM) | quarterly | [Q2 2025 release](https://bhas.gov.ba/data/Publikacije/Saopstenja/2025/CON_05_2025_Q2_1_HR.pdf) | PDF | No robots.txt (404) | excluded for the city: Bosnia and Herzegovina total only | 200. BiH, Q2 2025: 3,147 KM/m² |
| olx.ba | Listings | – | [olx.ba](https://www.olx.ba/) | – | – | excluded: bot check (403) | 403 |

### Podgorica (second source)

| Candidate | Measure | Years, frequency | URL | Access | Terms / robots (quoted) | Verdict | Test fetch, sample |
|---|---|---|---|---|---|---|---|
| Central Bank of Montenegro (CBCG), real-estate survey | Average € per m², apartments, Podgorica | half-yearly | [Real estate PDF](https://cbcg.me/slike_i_fajlovi/eng/fajlovi/fajlovi_publikacije/polugod_makro/2-2025/real_estate.pdf) | PDF | robots.txt allows | excluded: the firewall rejects the script ("Request Rejected", 244 bytes), including the homepage | Rejected |
| Estitor, market stats | Median asking € per m² | quarterly | [estitor.com](https://estitor.com/me-en/market-stats/podgorica/) | – | robots.txt behind the same block | excluded: bot check ("Just a moment…", 403) | 403 |
| Realitica | Listings | – | [realitica.com](https://www.realitica.com/) | – | – | excluded: 403 (CloudFront) | 403 |
| Deloitte Property Index | – | – | – | – | – | Podgorica is not covered | – |

### Tirana: net wage and minimum wage (calculated from 2024, decision 2026-12-20)

The headless browser renders qbz.gov.al's app and exposes each act's official PDF (with its SHA-256). Two rows are now in `tax_parameters.csv` (2023-06 to 2024-12, art. 69(2); 2025-01 to 2026-12, arts. 22 and 24), with the quotes and the date read. INSTAT's gross comes from its quarterly workbook rather than the PDF release. No official Albanian net exists to validate against, so the results are labelled `is_calculated`. The table below is the search as done before that.

| Candidate | Measure | Years, frequency | URL | Access | Terms / robots (quoted) | Verdict | Test fetch, sample |
|---|---|---|---|---|---|---|---|
| INSTAT, wage statistics release (in use) | Average gross wage | quarterly | [Q1 2026 PDF](https://www.instat.gov.al/media/jcde25r3/wage-statistics-q1-2026.pdf) | PDF | No robots.txt (404); INSTAT Annex 1 (attribution) | in use (gross) | 200. "In the first quarter of 2026, the average monthly gross wage per employee in Albania was 90,119 ALL." The same release states the minimum wage rose "from 40,000 ALL to 50,000 ALL on January 1, 2026, by decision of the Council of Ministers" |
| Eurostat `earn_mw_cur`, AL (in use) | Minimum wage, gross, EUR | half-yearly | Eurostat API | API | attribution | in use | 2026-S2: €531 gross |
| Eurostat `earn_nt_net`, AL | Model net earnings | annual | Eurostat API | API | attribution | excluded: no Albanian data (0 values) | 200, empty |
| Fletorja Zyrtare (qbz.gov.al), Law 29/2023 on income tax | Tax bands, allowance | from 2024 | [ELI link](https://qbz.gov.al/eli/ligj/2023/03/30/29/e0b4e6c5-bf37-4102-a57c-fd51244a2d5f) | JavaScript app (Angular); its data endpoint isn't in the main script | robots.txt: none served (the app shell returns for every path) | the official legal source to cite in `tax_parameters.csv`; the text still has to be read in a browser | 200, app shell only (1.5 KB) |
| Tax authority (tatime.gov.al) | Contribution floors and ceilings, minimum wage notices | yearly | [tatime.gov.al](https://www.tatime.gov.al/) | WordPress | robots.txt: `Disallow: /wp-admin/` only | excluded for scripts: the WordPress API request is rejected by the firewall ("requesti i dërguar nga browseri juaj përmban kod keqdashës") | Homepage 200; API rejected |
| PwC / KPMG Albania tax summaries | Bands and contribution rates | yearly | [PwC tax summaries](https://taxsummaries.pwc.com/albania/individual) | HTML | – | cross-check only (project rule: secondary sources never the only source) | Not fetched |

**To unblock Tirana:** add Albanian rows to `tax_parameters.csv` citing Law 29/2023 (the ELI link above) for the income-tax bands, and the social and health insurance laws for the employee rates. That needs one reviewed reading of the consolidated law text in a browser, which `tax_parameters.csv` allows as a curated exception. Once the rows exist, `gross_to_net.py` calculates Tirana's net wage and net minimum wage. Albania has no official net figure to compare against, so they would stay `is_calculated` and capped Medium.

## Memberships

`data/curated/memberships.csv` gives EU, NATO and euro status for the 11 countries (33 rows). It is checked every week by `scripts/check_memberships.py`. The sources are the EU's country pages ("Member State: since …", "Euro area: member since …"), NATO's member-countries page (accession dates) and the ECB's euro page for Montenegro and Kosovo: "Montenegro and Kosovo likewise use the euro, but without a formal arrangement." That page gives no start date, so those two rows have none.
