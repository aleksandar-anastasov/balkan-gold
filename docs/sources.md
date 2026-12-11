# Sources

Working source matrix. Phase 1 (source research) cut-off: 2026-12-16.
Tier: A = official statistic for the measure itself, B = official but derived/anchored, C = listings or crowd-sourced.
Status: proposed → tested → adopted.

## Gold and exchange rates

| Measure | Use | Source | Format and access | Tier | Status |
| --- | --- | --- | --- | --- | --- |
| Gold price, 2010 to today (monthly history and weekly refresh) | History and weekly refresh | National Bank of Romania (BNR) official gold price, via Frankfurter API v2 `quotes=XAU&providers=bnr` | JSON/CSV, no API key; monthly series 2010-01 onward confirmed 2026-12-11 | A | adopted |
| Gold price, monthly average | Cross-check only | World Bank Commodity Price Data ("Pink Sheet"), gold (UK), 99.5% fine, London afternoon fixing, USD/troy oz | Monthly Excel, free download | A | proposed |
| EUR/USD, monthly average | Convert Pink Sheet USD to EUR | ECB euro reference rates (via Frankfurter, `providers=ecb`) | JSON/CSV, no key | A | proposed |
| MKD per EUR | North Macedonia | National Bank of the Republic of North Macedonia (Frankfurter `providers=nbrm`, 1993–present) | JSON/CSV, no key | A | proposed |
| RSD per EUR | Serbia | National Bank of Serbia (Frankfurter provider) | JSON/CSV, no key | A | proposed |
| ALL per EUR | Albania | Bank of Albania (Frankfurter provider) | JSON/CSV, no key | A | proposed |
| BAM per EUR | Bosnia and Herzegovina | Fixed peg, 1.95583 BAM = 1 EUR (currency board) | Constant | A | proposed |
| RON per EUR | Romania | ECB reference rate (Frankfurter `providers=ecb`) | JSON/CSV, no key | A | proposed |
| BGN per EUR | Bulgaria to 2025 | Fixed at 1.95583 BGN = 1 EUR; euro from 2026 | Constant | A | proposed |
| EUR | Montenegro, Kosovo, Greece, Croatia (from 2023), Slovenia | No conversion; HRK history at 7.53450 HRK = 1 EUR | Constant | A | proposed |

Notes:
- Frankfurter is free, needs no key, has no daily or monthly caps, and allows commercial use. Each provider's figures stay under that provider's own terms.
- Requests name the provider explicitly (`providers=...`) so every rate traces back to one official source, not a blend. Gold uses BNR only: the Frankfurter blend of 14 providers spread about 5% on 2026-12-11 (€3,370–3,540/oz), too wide to cite as one figure.
- Sanity check: BNR 2010 average = €29,738/kg; the Dec 2025 report used €29,800/kg for 2010.
- The weekly gold value is cross-checked against the Pink Sheet monthly average once that month is published.

Links:
- [Frankfurter](https://frankfurter.dev/) · [currencies](https://frankfurter.dev/currencies/) · [providers](https://frankfurter.dev/providers/) · [NBRM provider](https://frankfurter.dev/providers/nbrm/) · [XAU](https://frankfurter.dev/currencies/xau/)
- [World Bank Pink Sheet](https://thedocs.worldbank.org/en/doc/18675f1d1639c7a34d463f59263ba0a2-0050012025/world-bank-commodities-price-data-the-pink-sheet)

## Apartment prices

Approach: a price level (€/m², official where possible) anchors each city; an official index carries the trend between measured points. Status as of 2026-12-11.

| Country | Capital | Level (€/m²) candidate | Trend candidate | Years | Tier (expected) | Open questions |
| --- | --- | --- | --- | --- | --- | --- |
| North Macedonia | Skopje | Real Estate Cadastre Agency (AREC), Register of Prices and Rents: achieved (transaction) prices per m² by municipality, quarterly and annual, from 2015. 2025 annual: Centar €1,692, Aerodrom €1,558, Karposh €1,419 | NBRM index for Skopje via BIS (FRED QMKN628BIS), quarterly, 2010 = 100, **built from advertised asking prices** | 2010– (transactions 2015–) | A (AREC level) / B (NBRM trend) | AREC report PDFs not reachable from this session: to be downloaded on the local PC into data/raw/sources/arec/ |
| Serbia | Belgrade | Statistical Office (RZS), new dwellings, half-yearly, RSD/m², 2011– (since 2019 from Republic Geodetic Authority sales data) | BIS series (RZS + RGA) | 2011– | A | Belgrade city figure: RZS database tables 050105 / 05010107; RGA market reports |
| Bulgaria | Sofia | NSI, average market prices of dwellings by district centre (Sofia included, to confirm) | NSI / BIS index | 2010– (to confirm) | A | Currency BGN to 2025; transaction or notary basis |
| Croatia | Zagreb | DZS, average price of sold new dwellings (annual; Zagreb split to confirm) | DZS house price index **for City of Zagreb**, quarterly, 2008– (base 2025 = 100) | 2008– | A/B | Level for existing dwellings |
| Slovenia | Ljubljana | Surveying and Mapping Authority (GURS), annual market reports, used flats in Ljubljana €/m², 2009– | SURS / BIS index | 2009– | A | Report extraction is manual (PDF per year) |
| Romania | Bucharest | No official €/m² found yet | INS / BIS index (Bucharest-Ilfov split to confirm) | 2010– (to confirm) | B/C | €/m² level likely from listings data (C) |
| Greece | Athens | Bank of Greece (to confirm whether €/m² is published) | Bank of Greece apartment price index **for Athens**, quarterly | 2010– | B | Level anchor source |
| Albania | Tirana | Bank of Albania real-estate survey (230 developers and agencies), half-yearly, 2013– | Bank of Albania housing price index | 2013– | B/C | Survey, not transactions; Tirana split |
| Bosnia and Herzegovina | Sarajevo | BHAS, new dwellings sold, quarterly, KM/m² (BiH total only: 3,311 KM in Q2 2026) | none found | to confirm | B/C | No Sarajevo figure at state level; check FBiH statistics institute |
| Montenegro | Podgorica | MONSTAT, new dwellings, quarterly, **Podgorica** €/m² (2,395 in Q1 2026) | MONSTAT series itself | to confirm | A | Series start year |
| Kosovo | Pristina | Kosovo Agency of Statistics (RPPI in development with IMF support, 2023–2025) | to confirm | short | C | Likely listings or press data only |

Coverage notes:
- BIS covers 7 of the 11 countries (BG, HR, GR, MK, RO, RS, SI). Not covered: BA, AL, ME, XK.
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

## Inflation (CPI)

| Country | Years | Source | Link | Notes |
| --- | --- | --- | --- | --- |
