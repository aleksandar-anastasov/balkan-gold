# Data contract: processed CSVs read by Power BI

The Power Query layer reads these ten files and nothing else (`powerbi/m/`, one file per query). All are built by the weekly run; a run that fails a check publishes nothing, so a file never mixes two runs.

**Base URL:** `https://raw.githubusercontent.com/aleksandar-anastasov/balkan-gold/main/data/processed/<file>`

**Format, all files:** UTF-8, comma-separated, header row, LF line ends. Dates `yyyy-mm-dd`. Booleans `True` / `False`. A missing value is an empty field: read it as null, never as 0. Money is EUR unless the column name says otherwise.

**Tiers:** `apartment_prices.csv`, `city_confidence.csv` and `sources.csv` carry `tier`: `official` (the rules in CLAUDE.md, Data rules) or `all_data` (aggregate non-official sources, CLAUDE.md, All-data tier; capped Low). The two are never mixed in one line. The Power Query layer loads both tiers; the dashboard's Official / All data toggle decides what a measure reads: Official by default, and with All data an All-data line only fills a gap where the city has no Official value (`line_use` = `gap fill`), never replacing or averaging with an Official one.

**Cities (DimCity):** Skopje, Belgrade, Sofia, Zagreb, Ljubljana, Bucharest, Athens, Tirana, Sarajevo, Podgorica, Pristina. The `city` text is the key everywhere.

## Status values

| Column | Values | Meaning |
|---|---|---|
| `status`, `net_status`, `cumulative_status` | `available` | value present (current year: check `is_complete`) |
| | `pending` | a planned source or step will fill it; `note` says which |
| | `not available` | no source covers it (e.g. before a source's first year) |
| | `not applicable` | the measure does not exist (no national minimum wage: Sarajevo, Pristina) |
| | `index only` | prices only: the official index is published, but no € level with a matching basis exists (Bucharest, Athens, Pristina, Skopje); also an All-data index (Tirana, Bank of Albania survey). € level, cost of 70 m², kg of gold and months of salary stay blank; the index since 2010 is shown |
| | `under review` | prices only: the line is held back while a gap with other sources is reviewed (no line today; Bucharest was, 2026-12-19 to 2026-12-22). Rows stay, every value is null, `note` gives the reason; all price measures are blank |
| `coverage.status` | the above, plus `partial` | some years available, others not |

## Price badges

`price_badge`: `sales`, `new-build sales`, `valuation`, `survey`, `asking`, `sales, recorded points`. One badge per city line; show it next to every € level. Each city has up to two lines per tier: `price_type` is `sales` or `asking` (never mixed), and `source_role` is `primary` or `crosscheck`. The dashboard shows Official `primary` lines only, and headlines the line with `is_headline = True` (one per city; every city has a single primary line today).

## 1. apartment_prices.csv: fact, apartment prices

Grain: city × price_type × source_role × tier × quarter, from 2010-Q1 (later where the source starts). Key: `city, price_type, source_role, tier, period`. Cities with a level source, an anchor or an index-only line appear; the others are `pending` or `not available` in `coverage.csv`. A recorded-points line has rows only for the quarters its points cover (no interpolation, gaps allowed).

| Column | Type | Meaning |
|---|---|---|
| city | text | capital |
| price_type | text | `sales` / `asking` |
| source_role | text | `primary` / `crosscheck` |
| tier | text | `official` / `all_data`. All-data lines (Deloitte Property Index today): figures as published, recorded points (one value per year, spread over its quarters, not interpolated) or an anchor carried by the city's official index (Skopje, Pristina, Athens: `data/curated/anchors.csv`, `tier = all_data`), or an All-data index alone (Tirana: Bank of Albania survey, index only, 2013 = 100, half-year values spread over their quarters, `is_estimated`); `confidence_cap` Low; never headline |
| price_badge | text | type badge (above) |
| is_headline | bool | the city's headline line (one Official primary line per city) |
| status | text | `available`, `index only` or `under review` |
| period | text | `yyyy-Qn` |
| period_start, period_end | date | quarter bounds |
| eur_per_m2 | decimal | € per m² for the quarter; null on `index only` lines |
| is_estimated | bool | derived from an index or spread from a half-year, not measured in that quarter |
| method | text | how the value was made (e.g. `measured`, `measured year`, `anchor + index`, `recorded point (2024)`) |
| level_source | text | source of the € level (Sources table) |
| index_series_key | text | index series that carries the level, if any |
| index_source | text | attribution of that index (e.g. "BIS, based on Bank of Greece"); show it wherever the line is shown |
| index_value | decimal | index since 2010 **in EUR terms**: value / average of the line's first year × 100 (€ level, or the source index converted to EUR on `index only` lines); null on recorded-points lines |
| index_base_year | integer | year whose average = 100: 2010, or the line's first year (Sarajevo 2015, Pristina 2018) |
| confidence_cap | text | `High` / `Medium` / `Low`: the most this line can be rated |
| crosses_series_break | bool | the index behind this value crosses a series break |
| eur_per_m2_ma4 | decimal | trailing 4-quarter average; null for a line's first 3 quarters |
| eur_per_m2_year_avg | decimal | average of the year's quarters on this line |
| year_quarters | integer | quarters in that year average (under 4 = year incomplete) |
| display_basis | text | `quarterly`, `half-yearly` (Zagreb), `annual` (Zagreb MPGI cross-check), `annual average` (Sarajevo) or `recorded points` (All-data points): which value to chart |
| note | text | reason for `index only` or `under review`, followed for some index lines by "; index: " and the index's basis (Bucharest: "sales of existing flats, quality-adjusted (INS), not asking prices"), shown as `[Index basis note]`; on All-data rows, the source and "figures as published" |
| line_use | text | what the row is for: `headline` (the Official headline line; the Official view), `gap fill` (the All-data line of a city whose headline has no € level: Athens, Bucharest, Tirana; added in the All-data view), `index gap fill` (an All-data index for a city with no Official index: Tirana; read by the index-based measures in the All-data view, shown as an estimate), `second source` (All data next to an Official level: Belgrade, Ljubljana, Sarajevo; chart markers only, never a city's value), `cross-check` (Zagreb MPGI), `other line` |

70 m² cost = `eur_per_m2 × 70`. Index since 2010 = `index_value` (already rebased).

## 2. gold.csv: fact, gold price

Grain: period_type × period. Monthly averages from 2010-01, weekly closes from 2026-12. Key: `period_type, period_start`. Source: BNR via Frankfurter (attribution: "National Bank of Romania, converted to € per kg"; BNR asks that modified information say so).

| Column | Type | Meaning |
|---|---|---|
| period_type | text | `month` / `week` |
| period_start, period_end | date | period bounds (weeks run Monday–Sunday) |
| value_date | date | last trading day in the period |
| eur_per_troy_oz | decimal | average for a month, close of `value_date` for a week |
| eur_per_kg | decimal | same, per kg (kg of gold for 70 m² = 70 × €/m² / `eur_per_kg`) |
| observations | integer | trading days in the period |
| is_complete | bool | the period has ended |
| source_name, source_url | text | Sources table |

## 3. fx.csv: fact, exchange rates (reference only)

Every value in the other files is already in EUR. This file is for showing local-currency figures or tracing a conversion. Grain: period_type × period × currency (ALL, BAM, BGN, HRK to 2022, MKD, RON, RSD). Key: `period_type, period_start, currency`.

| Column | Type | Meaning |
|---|---|---|
| period_type | text | `month` / `week` |
| period_start, period_end, value_date | date | as in gold.csv |
| currency | text | ISO code |
| units_per_eur | decimal | local units per 1 EUR |
| observations | integer | days averaged |
| is_complete | bool | the period has ended |
| is_fixed_peg | bool | BAM and BGN: legal fixed rate |
| source_name, source_url | text | Sources table |

## 4. salaries_annual.csv: fact, average net wage

Grain: city × year, 2010 to the current year (every pair present). Key: `city, year`. Nationwide figures, shown for the capital.

| Column | Type | Meaning |
|---|---|---|
| city | text | capital |
| year | integer | calendar year |
| status | text | status value (above) |
| net_wage_eur | decimal | average monthly net wage, € (null unless `available`) |
| periods | integer | months or other periods averaged |
| is_complete | bool | all the year's periods are in |
| basis | text | `annual` (calendar-year average, or an annual source) or `trailing_12m` (a year still in progress: the last 12 published months) |
| basis_start, basis_end | text | first and last month averaged, `yyyy-mm` (`yyyy-01` to `yyyy-12` for `annual`) |
| is_break | bool | the year contains a series break |
| is_calculated | bool | net calculated from gross |
| is_model | bool | Eurostat model net (Athens, Bucharest, Sofia) |
| is_reconstructed | bool | rebuilt from another currency (Zagreb, kuna years) |
| source_name | text | Sources table |
| note | text | reason for a non-available status, or caveats |

Months of salary for 70 m² = `eur_per_m2 × 70 / net_wage_eur`.

## 5. minimum_wage_annual.csv: fact, minimum wage

Grain and key as salaries_annual.csv.

| Column | Type | Meaning |
|---|---|---|
| city, year | text, integer | key |
| status | text | status of the gross value |
| gross_eur | decimal | monthly gross minimum wage, € (average of the two half-years) |
| net_eur | decimal | monthly net minimum wage, € |
| net_status | text | status of the net value (can be `pending` where gross is available) |
| periods | integer | half-years averaged |
| is_complete | bool | both half-years are in |
| is_calculated | bool | net calculated from gross |
| source_name, note | text | as above |

## 6. inflation_annual.csv: fact, inflation

Grain and key as salaries_annual.csv.

| Column | Type | Meaning |
|---|---|---|
| city, year | text, integer | key |
| status | text | status of the index |
| hicp_avg_2025_100 | decimal | annual average HICP, 2025 = 100 |
| cumulative_since_2010 | decimal | index / 2010 index − 1 (0.25 = +25%) |
| cumulative_status | text | `pending` where HICP starts after 2010 |
| periods | integer | months averaged |
| is_complete | bool | all 12 months are in |
| source_name, note | text | as above |

## 7. coverage.csv: dimension, what each city has

Grain: city × measure. Key: `city, measure`. Drives "data as of", the pending labels and the coverage notes.

| Column | Type | Meaning |
|---|---|---|
| city | text | capital |
| measure | text | `price` (headline line), `price (<badge>)` (a second primary line), `average net wage`, `minimum wage (gross)`, `minimum wage (net)`, `inflation`, `cumulative inflation since 2010` |
| status | text | status value, incl. `partial` and `index only` |
| first, last | text | first and last period with data (`yyyy` or `yyyy-Qn`); empty when none |
| note | text | why years are missing; for prices, the type badge |

## 8. city_confidence.csv: dimension, confidence rating

Grain: city × measure × tier. Key: `city, measure, tier`. Built by `scripts/build_confidence.py` after the QA step; rules in `docs/methodology.md` (Confidence rating).

| Column | Type | Meaning |
|---|---|---|
| city | text | capital |
| measure | text | `price level`, `price level (<badge>)` (second primary line), `price level (all data, <badge>)` (All-data line), `price index since 2010`, `price in gold, 2010 = 100`, `price in salaries, 2010 = 100`, `average net wage`, `minimum wage (net)`, `cumulative inflation since 2010`, `kg of gold per 70 m2`, `months of average net salary`, `months of minimum net salary` |
| tier | text | `official` / `all_data` |
| status | text | status of the measure (as in coverage.csv) |
| confidence | text | `High` / `Medium` / `Low`; empty when not rated (status pending, not available, not applicable or index only) |
| source_tier | text | step 1: tier and its label |
| cap | text | step 2: cap applied, if any |
| crosscheck | text | step 3: cross-check result (`none` when the measure has none) |
| recency | text | step 4: latest period |
| years_covered | text | step 5: complete years since 2010 with data |
| rule | text | the steps that set the rating, in words, ending `= <rating>` |

€/m² and cost of 70 m² use `price level`. The All-data view reads a city's `all_data` row where one exists for the measure, else the `official` row: cities whose € level comes from All data (gap fill: Athens, Bucharest, Tirana) have `all_data` rows for `price level`, `kg of gold per 70 m2` and both months-of-salary measures, rated the lower of the All-data level and the wage (or gold). All-data rows: tier 4, Low; Medium only when the city's Official level agrees within 10% in every year compared, then lowered for recency (a point older than the year before the run year). Combined measures (kg of gold, months of salary, price in gold, price in salaries) carry the lower rating of their parts, with steps 1–5 copied from the weaker part (the price part on a tie); the rule says which part.

## 9. sources.csv: dimension, sources

Grain: publisher × tier. Key: `publisher, tier`. Built by `scripts/build_sources.py` from the source names behind published values, cross-check lines in `apartment_prices.csv` included (apartment rows under review are left out) and `data/curated/source_publishers.csv`. The run fails if a published source name matches no publisher, so no source is published without its reuse terms. Read by the `Sources` query (both tiers) and page A5 (Official rows).

| Column | Type | Meaning |
|---|---|---|
| sort_order | integer | display order (gold, exchange rates, then price and wage sources) |
| publisher | text | organisation, as shown on page A5 |
| tier | text | `official` / `all_data`: the tier of the price lines it feeds (every non-price source is Official) |
| publisher_url | text | publisher's data page |
| used_for | text | comma list: gold price, exchange rates, price level, price index, price cross-check, net wage, minimum wage, inflation. Page A5 leaves out All-data rows and publishers used only as a cross-check |
| cities | text | capitals the publisher's data is used for; `all cities`, or `all except <one or two cities>` |
| reuse_terms | text | `attribution required`, `open licence` or `cited figure` (one aggregate figure cited with attribution; All data only, decision 2026-12-21) (short form of `docs/sources.md`, Reuse terms) |
| reuse_short | text | the same in a few words, for page A5 |
| terms_url | text | the terms or licence page |
| source_names | text | the exact source names in the data, joined with ` \| ` |

## 10. city_groups.csv: dimension, dashboard groups

Grain: group × city. Key: `group, city`. Built by `scripts/build_groups.py` from `data/curated/memberships.csv` (checked by `check_memberships.py`), membership today. Read by the `CityGroups` query (no relationships); the `Group` slicer table and the `Joins` table are calculated from it.

| Column | Type | Meaning |
|---|---|---|
| group | text | `All capitals`, `EU`, `non-EU`, `NATO`, `non-NATO`, `uses the euro` (euro-area members and unilateral users), `non-euro` |
| group_sort | integer | slicer order, 0–6 |
| opposite_group | text | the group it is compared with (non-EU for EU, ...); empty for All capitals |
| city | text | capital in the group |
| country | text | its country |
| membership | text | `member`, `unilateral user` (euro: Montenegro, Kosovo), `not a member`, `no euro`; empty for All capitals |
| join_date | date | EU, NATO or euro-area join date of a member; empty otherwise |
| membership_group | text | `EU`, `NATO` or `euro`; empty for All capitals |

Every pair (EU / non-EU, ...) splits the 11 capitals exactly; the build fails otherwise.

## 11. audit_summary.csv: dimension, latest data audit

Grain: one row, the latest run of the Official data audit. Written by `qa/audit/audit_official.py` (weekly in GitHub Actions after a refresh that changed a price or wage file, and on every run started by hand); the details are in `qa/audit/audit_results.csv` and `docs/data-audit.md`. Read by the `AuditSummary` query (no relationships) for the "Data audit" lines on How we calculate and the Sources and licences footer.

| Column | Type | Meaning |
|---|---|---|
| audit_date | date | the day the audit ran |
| checks | integer | checks done: a published value compared with a publisher figure (`matches + explained + mismatches`) |
| matches | integer | checks within 0.5% of the publisher |
| not_checked | integer | checks that could not be done by script (publisher blocks scripts, has no machine-readable file for the period, was down, or its file could not be read) |
| mismatches | integer | checks more than 0.5% off without a documented reason; the report names them, and the audit job fails |
| explained | integer | checks more than 0.5% off for a documented reason (revision, rounding, basis, conversion) |

## Measures computed in Power BI

Formulas over the files above, in `powerbi/dax/measures.dax`. All are per city and blank where an input is not `available`.

| Measure | Formula | Blank when |
|---|---|---|
| € per m² | `eur_per_m2` of the headline line (`eur_per_m2_year_avg` where `display_basis` = `annual average`) | pending, index only |
| Cost of 70 m² | € per m² × 70 | as above |
| Kg of gold per 70 m² | cost of 70 m² / average monthly `gold.eur_per_kg` over the same quarters | as above |
| Months of average / minimum net salary | cost of 70 m² / `net_wage_eur` or `net_eur` of the same year | as above, or wage not `available` |
| Index since 2010 | `index_value` of the headline line | no price line |
| **Price in gold, base year = 100** | per quarter: (`index_value` / its base-year average) / (gold €/kg of the quarter / gold €/kg of the base year) × 100, gold as average monthly `eur_per_kg`; averaged over the quarters in view | no price line |
| **Price in salaries, base year = 100** | per quarter: (`index_value` / its base-year average) / (`net_wage_eur` of the quarter's year / `net_wage_eur` of the base year) × 100; averaged over the quarters in view | no price line or no `available` wage; quarters before the base year or whose year has no wage |
| Gold € per kg (latest week) | `eur_per_kg` of the latest `week` row (last trading day close) | no weekly row |
| Index since 2010 / Price in gold (latest) | the measure at the latest quarter with an `index_value` on the headline line | no price line |
| Price in salaries (latest) | the measure at the latest quarter whose year has an `available` net wage | as for price in salaries |
| Confidence | `city_confidence.confidence` for the measure in context; with none, the city's headline: `price in gold, 2010 = 100`, falling back to `price index since 2010` | not rated |
| € per m² / kg of gold per 70 m² (latest) | the measure at the latest quarter with a € level on the headline line | index only, under review, no source |
| Months of average / minimum net salary (latest) | the measure at the latest € quarter whose year has an `available` wage | as above, or no wage |

**Version 1.1** (`docs/storyboard-v1.1.md`; definitions in `docs/methodology.md`, What each dashboard section shows). Every € measure above reads the headline line, plus the `gap fill` line when All data is selected; index measures read the headline line only, in both views. Group measures take the cities of the selected group (`city_groups.csv`) and ignore the city slicer.

| Measure | Formula | Blank when |
|---|---|---|
| Level base year | first year with a € level on the line the city reads | no € level |
| Kg of gold per 70 m² (base year) | average € per m² of the base year's quarters × 70 / average monthly gold over the same quarters | as above |
| Years of average / minimum net salary per 70 m² (base year, latest) | months of salary / 12; base year = first year with both a € level and the wage | no € level or no wage |
| Gold € index, base = 100 | gold €/kg / gold €/kg of the city's price-in-gold base year (2010 with no city) × 100 | no price line |
| Since base: apartments / net wages / consumer prices | each / its value in the price-in-salaries base year × 100 (apartment € index, average net wage, HICP annual average) | no price line or no wage |
| 12-month change in € / in gold | the measure at the latest index quarter / at the same quarter a year earlier − 1; All data, a city with no Official index: the last two annual points of its gap-fill line | no value a year earlier |
| … group median | median over the selected group's cities with a value (each on its own base year) | no city with a value |
| Join growth before / after | (index of the join year / index of the start year)^(1/years) − 1, annual averages; start = up to 3 years before (not before the line's first year), end = up to 3 complete years after | join year not complete (too recent) |
| Non-joiners growth before / after | median of the same over the capitals outside the group today with data in the start, join and end years | as above |
| Home: strip 1 | median kg of gold for 70 m² (base year) → median kg (latest) over the capitals with a € level; ratio words: halves, thirds, quarters within 0.04, twice within 0.08, three times within 0.12, otherwise the rounded % less or more; Official, all capitals | no capital with a € level |
| Home: strip 2 | median years of average net salary (base year) → (latest); "about as affordable" within ±2%, "slightly" within ±15% | no capital with a € level and a wage |
| Home: strip 3 | median 12-month change in € and in gold | no capital with a 12-month change |
| Home: question 1–6 | (1) gold € index and median apartment € index now (2010 = 100), as ×; (2) the city with the largest kg (base year) − kg (latest); (3) the cities with the fewest and most years of average salary (latest); (4) the city with the largest Since base: apartments (latest), with its wages; (5) median 12-month change in €, and median 12-month change in gold price to the nearest 5%; (6) median price in gold of EU and of non-EU capitals. Ties go to the city first in alphabetical order | as the measures they read |
| P1: not ranked | capitals of the group without a price in gold, with the reason: under review, no source, or no index | every capital ranked |

**Base year = the first year where both series exist**, shown in the label (`Price in gold base label`, e.g. "2012 average = 100"). The base is the whole base year's average, so a single quarter of the base year can be above or below 100. Gold starts in 2010, so price in gold uses the price line's first year (2010; Sarajevo 2015, Pristina 2018; Tirana with All data 2013). Price in salaries uses the later of that and the first year with an available net wage (Podgorica 2012, Sarajevo 2016, Pristina 2018). Both sides are in EUR: `index_value` is in EUR terms, gold and wages are EUR. Below 100 means the apartment costs less gold, or fewer salaries, than in the base year.

## Not read by Power BI

Every other file in `data/processed/` is a pipeline input or a QA output (source series, gross wages, `net_validation.csv`, `apartment_index*.csv`, `apartment_level_zagreb_mpgi.csv`, `apartment_points_deloitte.csv`, `gross_wage_albania.csv`). The Sources table reads `sources.csv` (section 9), the groups `city_groups.csv` (section 10).
