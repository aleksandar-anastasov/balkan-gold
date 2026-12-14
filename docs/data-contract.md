# Data contract: processed CSVs read by Power BI

The Power Query layer reads these seven files and nothing else. All are built by the weekly run; a run that fails a check publishes nothing, so a file never mixes two runs.

**Base URL:** `https://raw.githubusercontent.com/aleksandar-anastasov/balkan-gold/main/data/processed/<file>`

**Format, all files:** UTF-8, comma-separated, header row, LF line ends. Dates `yyyy-mm-dd`. Booleans `True` / `False`. A missing value is an empty field: read it as null, never as 0. Money is EUR unless the column name says otherwise.

**Cities (DimCity):** Skopje, Belgrade, Sofia, Zagreb, Ljubljana, Bucharest, Athens, Tirana, Sarajevo, Podgorica, Pristina. The `city` text is the key everywhere.

## Status values

| Column | Values | Meaning |
|---|---|---|
| `status`, `net_status`, `cumulative_status` | `available` | value present (current year: check `is_complete`) |
| | `pending` | a planned source or step will fill it; `note` says which |
| | `not available` | no source covers it (e.g. before a source's first year) |
| | `not applicable` | the measure does not exist (no national minimum wage: Sarajevo, Pristina) |
| `coverage.status` | the four above, plus `partial` | some years available, others not |

## Price badges

`price_badge`: `sales`, `new-build sales`, `valuation`, `survey`, `asking`. One badge per city line; show it next to every € level. Each city has up to two lines: `price_type` is `sales` or `asking` (never mixed), and `source_role` is `primary` or `crosscheck`. The dashboard shows `primary` only.

## 1. apartment_prices.csv: fact, apartment prices

Grain: city × price_type × source_role × quarter, from 2010-Q1 (later where the source starts). Key: `city, price_type, source_role, period`. Only cities with a level source or anchor appear: the others are `pending` in `coverage.csv`.

| Column | Type | Meaning |
|---|---|---|
| city | text | capital |
| price_type | text | `sales` / `asking` |
| source_role | text | `primary` / `crosscheck` |
| price_badge | text | type badge (above) |
| period | text | `yyyy-Qn` |
| period_start, period_end | date | quarter bounds |
| eur_per_m2 | decimal | € per m² for the quarter |
| is_estimated | bool | derived from an index or spread from a half-year, not measured in that quarter |
| method | text | how the value was made (e.g. `measured`, `anchor + index`) |
| level_source | text | source of the € level (Sources table) |
| index_series_key | text | index series that carries the level, if any |
| confidence_cap | text | `High` / `Medium` / `Low`: the most this line can be rated |
| crosses_series_break | bool | the index behind this value crosses a series break |
| eur_per_m2_ma4 | decimal | trailing 4-quarter average; null for a line's first 3 quarters |
| eur_per_m2_year_avg | decimal | average of the year's quarters on this line |
| year_quarters | integer | quarters in that year average (under 4 = year incomplete) |
| display_basis | text | `quarterly`, `half-yearly` (Zagreb) or `annual average` (Sarajevo): which value to chart |

70 m² cost = `eur_per_m2 × 70`. Index since 2010 = value / the line's 2010 average.

## 2. gold.csv: fact, gold price

Grain: period_type × period. Monthly averages from 2010-01, weekly closes from 2026-12. Key: `period_type, period_start`. Source: BNR via Frankfurter (non-commercial use only; cite "BNR").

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
| is_break | bool | the year contains a series break |
| is_calculated | bool | net calculated from gross |
| is_model | bool | Eurostat model net (Athens, Bucharest) |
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
| measure | text | `price`, `average net wage`, `minimum wage (gross)`, `minimum wage (net)`, `inflation`, `cumulative inflation since 2010` |
| status | text | status value, incl. `partial` |
| first, last | text | first and last period with data (`yyyy` or `yyyy-Qn`); empty when none |
| note | text | why years are missing; for prices, the type badge |

## Not read by Power BI

Every other file in `data/processed/` is a pipeline input or a QA output (source series, gross wages, `net_validation.csv`, `apartment_index*.csv`). The Sources table is built in Power Query from the distinct `source_name` / `source_url` / `level_source` values of the files above, with reuse terms from `docs/sources.md`.
