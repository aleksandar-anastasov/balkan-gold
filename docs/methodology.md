# Methodology

Draft. Filled in during the data build (Phase 2).

## Measures

### Comparing cities

- **The index since 2010 is the main city comparison** (page A3). Each city's price line is rebased to the average of its first calendar year (= 100; `index_value`, base year in `index_base_year`), so cities are compared on how prices moved, not on their € level. A city whose line starts later (Sarajevo 2015, Pristina 2018) is rebased to its first year and labelled with that start.
- **Index-only cities** (decision 2026-12-19, option A): Bucharest, Athens and Pristina have an official index but no official € level with a matching basis. They appear on the index page only, with status `index only` ("no official level with a matching basis"); € level, cost of 70 m², kg of gold and months of salary stay blank for them, never estimated.
- **€ levels carry a "bases differ" note** wherever they are shown side by side (pages A, A2, A4). Price lines differ in type (sales, new-build sales, valuation, asking; badge per city in `docs/sources.md`, Final source matrix) and in area (city, canton, region). A € gap between two cities can come from the basis as much as from the market.

### Missing data: pending, never blank

`scripts/build_measures.py` writes one row per city and year from 2010 for salaries, minimum wages and inflation (`salaries_annual.csv`, `minimum_wage_annual.csv`, `inflation_annual.csv`), and one row per city and measure in `coverage.csv`. A missing value is empty and its status says why: **pending** (a planned source or step will fill it, or the source has not published that year yet), **not available** (no source covers it, e.g. before the source's first year), **not applicable** (no national minimum wage). A past year with only part of its periods in the source (e.g. HICP from December 2015 for Albania) counts as missing; the current year is shown with `is_complete = false`.

- Monthly wages in local currency are converted at the same month's average rate, then averaged per year. Eurostat model net earnings are annual and divided by 12.
- Minimum wage: average of the two Eurostat half-years (gross). Net per half-year = gross EUR × (net / gross in national currency, from the tax rules in force at the half-year start), flagged `is_calculated`; a year's net needs both half-years covered by tax rows, otherwise it stays pending.
- Inflation: annual average of the monthly HICP (2025 = 100); cumulative inflation since 2010 = annual index / 2010 index − 1, pending where HICP starts after 2010.

## Apartment prices

`scripts/build.py` produces quarterly EUR/m² series per capital (`data/processed/apartment_prices.csv`).

- **Two price lines per city**, never mixed: `price_type = sales` (official or recorded transaction prices) and `price_type = asking` (published listing-based prices). A city may have one, both or neither.
- **One primary source per line, optionally one cross-check** (`source_role = primary | crosscheck`). The dashboard shows primary rows; cross-check rows exist only to test them.
- Each scripted source declares its line in `build.py` (`MEASURED_LINES` for level files, `INDEX_PRICE_TYPE` for indices); an undeclared source stops the build. An anchor is only carried by an index of the same price type.
- **Unpublished sources.** A source whose terms do not yet clearly allow republishing (`reuse_terms` in `docs/sources.md`) can run only as a cross-check. Its raw files and rows stay in the gitignored `data/unpublished/`, never in `data/processed/`, and the cross-check report shows only whether each quarter is flagged, not its values or the size of the gap, so its figures cannot be worked out from the report (`UNPUBLISHED_SOURCES` in `scripts/common.py`).
- **Type badge.** Every price line carries `price_badge` (sales, new-build sales, valuation, survey, asking), shown next to its € level.
- **Confidence caps.** Each price line carries a cap on its confidence rating (`confidence_cap`): Low for asking prices (Skopje); Medium for new-build only (Belgrade, Zagreb, Sarajevo, Podgorica), valuations (Athens), a level carried by an index from one anchor (Ljubljana) or a measured series chained to an index (Sofia).
- **Cross-check QA.** `scripts/qa_crosscheck.py` compares the two roles for every city, price type and quarter they share and writes `qa/crosscheck_<date>.md`. A gap above 10% (crosscheck / primary − 1) is flagged for review; it does not stop the run. Where the cross-check is an index that does not feed the line (Zagreb: BIS), the report compares cumulative changes over rolling 3-year windows instead (annual averages, complete years), flagged when the two changes differ by more than 15 percentage points.
- **Failures.** A primary source that fails its checks stops the run and nothing is published. A cross-check source fails soft: its fetch or its build line is skipped, the failure is listed under Warnings in the cross-check report, and the published lines carry on.

- **Measured levels** (Podgorica, Sofia to 2014, Belgrade) are used as published. Values in local currency are converted at the average monthly rate of the same period. A half-year value is applied to both of its quarters and flagged `is_estimated`.
- **Scripted anchors.** Where a report with a level can be parsed by script but carries no history (Ljubljana), the fetcher writes one anchor row per report to `data/processed/apartment_anchor_<source>.csv` (same columns as `anchors.csv`), and the build uses the newest one whose quarters the index already covers. It is then carried by the index exactly like a curated anchor.
- **Recorded points** (Skopje sales, `RECORDED_POINT_LINES` in `build.py`): several anchors.csv rows for one line, each a recorded figure for a year or half-year. Each applies to its own quarters only (`is_estimated = false`, `display_basis` "recorded points", badge "sales, recorded points"); nothing is carried by an index or interpolated between points, and the line has no index since 2010.
- **Headline line.** Where a city has two primary lines (Skopje), `is_headline` marks the one the dashboard headlines (`HEADLINE_PRICE_TYPE`: Skopje asking, the only line back to 2010); the other is shown beside it.
- **Anchors.** Where no level source is reachable by script, one reviewed figure per city line (city, price_type, source_role) in `data/curated/anchors.csv` sets the level. The city's official index of the same price type carries it to every other quarter: level(q) = anchor × index(q) / index(anchor period), where index(anchor period) is the average of the index over the anchor's quarters. Every derived quarter is `is_estimated`; only an anchor given for a single quarter is not. A city with an anchor but no index shows the anchor period only. Cities with neither are left out until an anchor is added.

### Belgrade

- **Level (primary):** Statistical Office of Serbia, average price per m² of new dwellings, City of Belgrade, half-years 2019-H1 to 2024-H1, RSD converted at the same period's average rate. Half-years are spread over their two quarters (`is_estimated`).
- **Trend:** the BIS index for Belgrade, all flats (RGZ, hedonic, recorded sales, 2019-Q1 = 100) from 2017-Q1. Before 2017 the BIS index for Serbia as a whole (2010 = 100) is chained to it at 2017-Q1, where both exist.
- **Series break at 2017-Q1 in the national index.** BIS documents the Serbia series as "new flats nationwide" for Q1 2000–Q4 2016 and "new and existing flats nationwide" (RGZ, `Q.RS.4.8.0.3.6.0`) from Q1 2017 ([BIS selected residential property prices, data documentation](https://www.bis.org/statistics/pp_selected_documentation.pdf), last updated 31 July 2026). From 2017-Q1 the national series equals the RGZ whole-country index times a constant (1.33238, all 38 quarters); before it, the series has a different source and coverage. The SDMX `BREAKS` attribute is empty, so the break is only visible in the documentation. Belgrade rows 2010-Q1 to 2016-Q4 rely on the pre-2017 part and are flagged `crosses_series_break = true`.
- The first measured half-year (2019-H1) is carried back to 2010 and the last (2024-H1) forward to the latest index quarter: level(q) = level(half-year) × index(q) / average index over the half-year's two quarters. All these quarters are `is_estimated`. Quarters 2010-Q1 to 2016-Q4 are labelled "trend from Serbian national new-flats index (wider than Belgrade; series break at 2017)": before 2017 the national index covers new flats only, the same scope as the Belgrade level (new dwellings).
- **Cross-check:** RGZ quarterly market reports, Table 10, average price of all flats sold in Belgrade's inner urban area (cadastral municipalities such as Stari grad, Vračar, Savski venac and Novi Beograd), from 2026-Q1. Only this 2026 layout is read. RGZ's reuse terms are unclear and, under the no-outreach rule, will not be requested, so it stays an unpublished cross-check permanently (see above).
- **Confidence capped at Medium:** the level covers new dwellings only and ends in 2024; 2010–2016 follow the whole-country index.

### Athens

- The Bank of Greece index (via BIS) is built from bank valuations of flats financed by credit institutions, not from transaction prices. It is treated as the sales line (basis "bank valuations"), the closer of the two types, and its confidence is capped at Medium.

### Sofia

- 2010-Q1 to 2014-Q4: NSI average market prices of dwellings for Sofia (capital), BGN/m², from the quarterly releases. Converted to EUR at the fixed rate 1.95583 BGN = 1 EUR.
- From 2015-Q1: the BIS residential property price index for Sofia (NSI, all dwellings) carries the level forward.
- The two series do not overlap. They are chained at the 2014-Q4 → 2015-Q1 boundary assuming no price change between those two quarters: the 2015-Q1 level equals the 2014-Q4 level, and later quarters follow the index. 2015-Q1 and every later quarter are flagged `is_estimated`.

### Zagreb

- **Level:** DZS (Croatian Bureau of Statistics), average price per m² of new dwellings sold, City of Zagreb, all sellers (POS, the state-subsidised scheme, included), half-years from 2010-H1 ("Statistika u nizu", table 3.1.8). The source is half-yearly throughout, so each half-year is a measurement (`is_estimated = false`, method "measured half-year"), applied to both of its quarters; the dashboard shows Zagreb half-yearly (`display_basis`).
- **Currency:** to 2022 the kuna figures DZS publishes are converted at the same period's average rate; from 2023 the euro figures are used as published. The fetcher checks that DZS's euro figure × 7.53450 equals its kuna figure for every kuna period, which confirms the unit.
- **Cross-check:** the BIS index for Zagreb (all dwellings) does not feed the line. The QA report compares cumulative changes over rolling 3-year windows and flags windows more than 15 points apart (2026-12-13: 3 of 13 windows, 2017–2020 +19.3 points, 2018–2021 +16.1 and 2022–2025 +17.0). All three are reviewed in `qa/reviewed_index_windows.csv` as a segment difference: new-build prices against all dwellings. A reviewed window is flagged again if its difference moves by 1 point or more. The jump of 2022-H1 (+20.8%) is reviewed: consistent with BIS +18.2% in 2022.
- Confidence capped at Medium (new dwellings only).

### Ljubljana

- **Level:** GURS (Geodetska uprava Republike Slovenije) market reports: the median price per m² of used flats sold in Ljubljana, from the newest report whose period the index covers (2026-12-13: 2026-H1, €5,630, 742 sales). GURS publishes the median, not the average; the line is labelled "median, used flats".
- **Trend:** BIS index for Ljubljana, existing flats (SURS), carries the anchor back to 2010 and to the latest quarter. Every quarter is `is_estimated`.
- **Caveat:** carried back, the anchor gives €3,117 for 2010-Q1, while GURS's own 2010-H2 report shows a median of €2,410 (mean €2,470). The SURS index and the GURS median have not moved together (the index is mix-adjusted; the median is not), so the level of early years rests on the index.
- **Backfill probe (2026-12-13, not adopted):** GURS reports give a Ljubljana median for 2010–2013 and 2020–2026-H1, with only averages for 2014–2019, and the area definition changes between the older and newer tables. Over 2020–2025 the GURS median rose +70.6% against +45.8% for the BIS index. The anchor is kept, so Ljubljana's "since 2010" change follows the index, not the GURS median.
- The fetcher stops the run if the caption, the unit (€/m², quartiles and median), the period or the Ljubljana row cannot be identified, or if the table's period does not match the report. Confidence capped at Medium.

### Sarajevo

- **Level:** FZS (Institute for Statistics of FBiH), average price per m² of sold new dwellings, the row labelled "Sarajevo" (the release contrasts it with "other municipalities" and does not define the area), first results. Half-years 2015-H1 and 2015-H2, spread over their quarters (`is_estimated`); quarters from 2016-Q1. KM converted at the fixed rate 1.95583 KM = 1 EUR.
- No index carries it before 2015, so 2010–2014 are not available; the line starts in 2015-Q1.
- Small samples: some quarters rest on 50–60 dwellings sold (`dwellings_sold`), and the price moves with the mix (2021-Q2 +52%, 2022-Q2 +34%, 2025-Q3 +20%). Values are kept as published; moves above 20% go to the QA review (2021-Q2, 2022-Q2 and 2025-Q3 reviewed: "small sample, 53–63 dwellings; kept as published").
- **Display:** the dashboard shows Sarajevo as annual averages (`eur_per_m2_year_avg`, `display_basis` = "annual average"; `year_quarters` says how many quarters the year has so far) and charts a trailing 4-quarter moving average (`eur_per_m2_ma4`, from the fourth quarter of the series). Quarterly values stay in the file.
- Confidence capped at Medium (new dwellings only, from 2015).

## Salaries (gross to net)

- **Gross-to-net calculator** (`scripts/gross_to_net.py`). Rules come from `data/curated/tax_parameters.csv`, the second documented exception to "nothing manual" (see CLAUDE.md). There is one row per country per period the rules were in force, each citing a law, gazette or official ministry or tax-authority page. Scope: a single employee, no dependants, standard rates. For each month: contributions = rate × gross (capped at the contribution ceiling, less any low-wage relief, plus any flat contribution); tax = bracket rates × (gross − contributions, or gross, by country − monthly allowance, which can depend on gross), less any tax credit, times 1 + city surtax; net = gross − contributions − tax − any levy. The month's rules are those in force on its first day. A row can say it does not cover the minimum wage (`covers_minimum_wage = false`); the net minimum wage then stays pending.
- **Validation, every run.** Each month's official gross (`scripts/fetch_gross_wages.py`) is turned into net, and the annual average is compared with the official net. Eurostat's gross minimum wage is turned into net and compared with the legally set net (MK, RS, ME). Where there is no official net average (Bulgaria, Romania, Greece), and as a second check for Croatia and Slovenia, Eurostat's tax-benefit model (`earn_nt_net`, single person without children at 100% of the average wage, national currency) is used: the model gross / 12 goes through the monthly rules and is compared with the model net / 12. Gap above 2%: warning in the QA report. Above 5%: the run stops. Results are in `data/processed/net_validation.csv`.
- **Croatia's official net is for information only.** The official average net includes dependant allowances, lower local tax rates outside Zagreb and youth relief, so a single Zagreb earner's net runs 3–6% below it from 2015 (−5.5% in 2024). That comparison is listed (flag `info`) but neither warns nor stops; the Eurostat model is the binding check for Croatia.
- **Rows so far (2026-12-14).**
  - **North Macedonia**, 2010 onward: allowance from the UJP yearly notice; contributions from the UJP rate table (27.0% to 2018, 27.5% in 2019, 28.0% from 2020); flat 10%, tax base gross less contributions. Average-wage gap −0.48% to +0.08%.
  - **Serbia**: 10% on gross above the tax-free amount, contributions 19.9%. Rows cover 2016-02 to 2017-01 and 2018-01 onward; the indexed amounts for 2010–2015 and 2017 are in Government notices the script cannot read, so they stay pending. Average-wage gap −0.08% to −0.81% (2018–2025); legal net minimum wage (hourly rate × 174) within 0.01% for every half-year from 2020.
  - **Croatia**, 2010 onward, Zagreb resident: contributions 20% (Zakon o doprinosima, NN 84/08); allowance and brackets from Zakon o porezu na dohodak and its amendments in Narodne novine (NN 73/08, 80/10, 22/12, 143/14, 115/16, 106/18, 121/19, 138/20, 151/22, 114/23, 152/24); Zagreb surtax 18% to 2023, Zagreb's own rates from 2024 (23.6/35.4%, 23/33% from March 2025) per the Tax Administration rate tables; from 2024 the low-wage reduction of the pension base (NN 114/23). For March 2012 to 2014 the monthly thresholds are the law's annual amounts divided by 12. The 2009–2010 crisis tax is not modelled. Eurostat model gap −0.58% to +0.29% (2013–2025); official net: information only (above).
  - **Slovenia**, 2010 onward: monthly withholding brackets and general allowance, with its low-income schedule, from the FURS table for each year; contributions 22.1%, 23.1% from July 2025 (long-term care); the flat compulsory health contribution (OZP) from 2024. Eurostat model gap 0.00% every year 2010–2025; official net +0.6% to +2.3%, above 2% in 2010–2012 (warnings: the official average includes people with reliefs for dependants).
  - **Bulgaria**, 2010 to 2025: flat 10% on gross less contributions (ZDDFL art. 48); employee contributions (pension 6.7–8.38%, supplementary pension 2.2%, health 3.2%) and the monthly insurable-income ceiling from the National Social Security Institute table. Eurostat model gap 0.00% every year. 2026 (the euro switch) is pending.
  - **Pending, with reasons** (shown in the QA report):
    - Montenegro: the 2010–2025 rules history is not yet sourced to consolidated official texts.
    - Romania: Eurostat's model net differs about 7% from the statutory calculation in 2018–2023 (and unevenly before); no rows until that is explained.
    - Greece: not yet built (tax credit with phase-out, solidarity levy, 14 salaries).
    - Serbia 2010–2017: deferred until after launch.
    - North Macedonia legal net minimum wage: the dated legal amounts are not yet sourced to an official page (the Ministry of Labour table does not resolve). Gazette amounts found so far (8,050 MKD in 2012, 8,800 in 2014, 9,590 in 2015) do not match Eurostat's gross round trip (2014: 9,360), which is still to explain. One cause to check: until 2017 textile, leather and footwear had a separate, lower minimum wage, so some gazette amounts may be sector figures. Stays pending for launch.
- **Not modelled:** contribution base floors, ceilings outside Bulgaria (irrelevant at the average and minimum wage), dependants, and North Macedonia's 2019 18% rate on labour income above 90,000 MKD a month.

- **Sources per country** are in `docs/sources.md` (Final source matrix). Fetchers keep each source's own frequency and currency; annual averages and the conversion to EUR happen in the build.
- **Breaks are kept, not adjusted.** A value the source marks as a break in the series is published as is and flagged `is_break`; the dashboard marks it.
  - **Athens and Bucharest** (Eurostat model net earnings, `earn_nt_net`): Eurostat flags 2024 as a break for every country (flag `b`). The values change method in 2024 (+11% Greece, +21% Romania on 2023, against +7% and +16% in 2023), so part of the 2024 rise is the method, not wages. The dashboard marks the 2024 point for both cities.
  - **Belgrade** (SORS): breaks in 2009-01 and 2018-01.
  - **Ljubljana** (SURS): three overlapping tables; each month comes from the newest. Breaks at 2014-01 (+0.3% on the older table over the overlap) and 2023-01 (+1.3% on average, single months up to +16%, December 2023).
  - **Zagreb** (DZS "Statistika u nizu"): old method to 2014-12, JOPPD forms from 2015-01, break at 2015-01 (about −2.0% against the old method over 2015). Kuna years (to 2022-12) are rebuilt from DZS's euro figures at 7.53450 (`is_reconstructed`, "kuna rebuilt from DZS euro figures at 7.53450; rounding error under 0.1%") and then converted at the period's average rate. The DZS PxWeb tables are a cross-check only (flagged above 1%) for the months the workbook covers. Months after the workbook's last month (2026 so far) come from PxWeb `T01`, same JOPPD basis as sheet 9.3.1, noted "T01, same basis as workbook 9.3.1"; once the workbook covers them, it takes over automatically.
- **Large jumps** between periods (above 20% for wages and minimum wages) are listed in the QA report until reviewed in `qa/reviewed_jumps.csv`. Review changes only the report, never the value.
## Gold and exchange rates

- Source per series (`scripts/fetch_gold_fx.py`, via Frankfurter): gold from the National Bank of Romania; MKD from the National Bank of North Macedonia; RSD and ALL from Banca d'Italia; RON and HRK from the ECB; BAM and BGN at their fixed pegs. Daily values are averaged per month in code; gold is averaged as a price (EUR per troy ounce).
- BNR gold and FX values dated D are BNR's fixing published shortly after 13:00 Bucharest time on D; market moves after that appear on the next working day.
- **Daily spike test.** A day is a spike when its value is more than 3% away from both the previous and the next published day.
  - **Exchange rates:** the day is dropped before the monthly average, as a publication error. Exchange rates of these currencies do not move 3% in one day and back the next.
  - **Gold:** the day is kept and only flagged. Gold can genuinely move more than 3% in a day (for example 2022-02-24).
  - Every dropped or flagged day is listed in `qa/crosscheck_<date>.md` with its value and both neighbouring days; the raw file in `data/raw/` keeps the value as published.
  - **Review.** Checked days go into `qa/reviewed_spikes.csv` (date, series, value, decision `dropped`/`kept`, note). The rule is applied either way; review only changes the report: reviewed days appear as a count, new ones in full at the top. A day counts as reviewed only while its source value and the rule's action still match the file, so a revised value shows up again as new. A missing or malformed file is a warning in the report (every spike is then listed as new); it does not stop the run.
  - Applied to the whole series from 2010 on every run. The first and last day of a series have only one neighbour and are not tested. An error lasting two or more days in a row is not caught, because each bad day has a bad neighbour; the monthly checks (no gaps, month-on-month change within ±10% for exchange rates, ±25% for gold) still apply.
- As of 2026-12-12 the test drops one day: RSD (Banca d'Italia) on 2015-03-12, 114.22 against 120.48 the day before and 120.44 the day after. Without it, March 2015 differs from the National Bank of Serbia average by 0.02% instead of 0.22%. Over 2010–2026 the Banca d'Italia monthly RSD averages stay within 0.22% of the NBS ones.
## Inflation
## Confidence rating

`scripts/build_confidence.py` rates every city and measure High, Medium or Low after the QA step and writes `data/processed/city_confidence.csv`, one row per city and measure, with each step in its own column and the rule in words. Measured points are flagged separately (`is_estimated`), not through the rating.

1. **Source tier** sets the starting point. Tier 1, official measured statistics or registers (statistical offices, central banks via BIS, cadastres, Eurostat HICP): High. Tier 2, official inputs calculated or modelled (net from gross with `tax_parameters.csv`, Eurostat model net): Medium. Tier 3, listing-based (asking prices): Low.
2. **Cap.** The rating cannot exceed the line's cap: `confidence_cap` for € levels (Low for asking; Medium for new-build only, valuations, an anchor carried by an index, a chained series), the anchor's own `confidence` in anchors.csv, and for the index since 2010 a separate cap that counts only what limits the trend (asking, valuations, new-build only, the Belgrade pre-2017 national index, the Sofia chain). An anchor sets the level, not the movement, so Ljubljana's index is not capped.
3. **Cross-check.** One level down if a cross-check disagrees and the difference is not reviewed: price quarters more than 10% apart, rolling 3-year windows more than 15 points apart (reviewed windows in `qa/reviewed_index_windows.csv` do not count), or, for a net calculated from gross, a gap above 2% in the country's binding gross-to-net check (Eurostat model where there is one, otherwise official average or legal minimum net). No cross-check: no change.
4. **Recency.** One level down if the latest price is more than 3 quarters before the run quarter, or the latest annual value is older than the year before the run year.
5. **Years covered.** One level down if fewer than 75% of the complete years since 2010 have data.

Rating = the lower of tier and cap, then one level down per failed step, never below Low. Measures without data (pending, not available, not applicable, index only) are not rated. Kg of gold per 70 m² takes the lower of the price level and gold (BNR fixing, High); months of average or minimum net salary take the lower of the price level and the wage.
## Known limitations

- Sofia, 2010-Q1 and 2010-Q2: NSI published the same average price, 1,558.33 BGN/m², for both quarters (index 100.0). It is kept exactly as published.
- Belgrade, 2016-Q4 to 2017-Q1: the series falls 7.5%. The drop is in the Serbian national index itself (120.1 to 111.1) and sits exactly at its documented series break (new flats only to 2016, new and existing flats from 2017; see Belgrade above), not in our chaining. Values are kept as published; the 2010–2016 rows carry `crosses_series_break`.
