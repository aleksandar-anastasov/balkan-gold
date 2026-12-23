# Cross-check report, 2026-12-23

Primary vs cross-check source per city, price type and quarter. Gap = crosscheck / primary - 1; flagged when the absolute gap is above 10%. Built from `data/processed/apartment_prices.csv`; for unpublished sources (reuse terms unclear) only flagged / not flagged is shown.

- Quarters compared: 30
- Flagged: 24, of which 24 a reviewed difference of basis (does not lower confidence: MPGI is the median of all flats sold; DZS is the average of new flats sold)
- Cross-check sources failed this run: 0
- Daily spikes: 0 new (0 dropped, 0 flagged); 8 reviewed (1 dropped, 7 flagged, see `qa/reviewed_spikes.csv`)
- Wage cross-checks: croatia: 60 months compared, 0 flagged
- Index cross-checks: Zagreb: 13 3-year windows compared, 3 flagged (0 new, 3 reviewed in `qa/reviewed_index_windows.csv`)
- Gross-to-net validation: 115 compared, 3 above 2%, 129 pending
- Period jumps: 1 new; 23 reviewed (see `qa/reviewed_jumps.csv`)

## New daily spikes in gold and exchange rates (not yet reviewed)

A day more than 3% away from both neighbouring days: dropped before averaging for exchange rates (treated as a publication error), flagged only for gold (real moves can be that large). Once checked, add each day to `qa/reviewed_spikes.csv`.

None.

## New period-on-period jumps (not yet reviewed)

A change from one period to the next above the source's review threshold (20% for wages and minimum wages, 3% a month for inflation). Values are kept as published. Once checked, add each jump to `qa/reviewed_jumps.csv`.

| dataset | series | from | to | change |
|---|---|---|---|---|
| earn_mw_cur | AL | 2023-H1: 298.00 | 2023-H2: 376.00 | +26.2% |

## Wage cross-checks

- croatia: 60 months compared, 0 flagged

Flagged: none.

## Index cross-checks

Cumulative change over rolling 3 years of the published level against an index that does not feed it; flagged when the two changes differ by more than 15% points. Annual averages, complete years only.

- Zagreb: 13 3-year windows compared, 3 flagged (0 new, 3 reviewed in `qa/reviewed_index_windows.csv`)

**Zagreb**: apartment_level_zagreb.csv (annual) against index `Q.HR.2.1.0.1.6.0`

| years | level change | index change | difference (points) | flagged |
|---|---|---|---|---|
| 2010-2013 | -9.9% | -8.2% | +1.7 |  |
| 2011-2014 | -3.2% | -9.0% | -5.9 |  |
| 2012-2015 | -5.8% | -9.1% | -3.3 |  |
| 2013-2016 | -5.9% | -2.6% | +3.4 |  |
| 2014-2017 | +1.2% | +3.1% | +1.9 |  |
| 2015-2018 | +8.1% | +16.4% | +8.4 |  |
| 2016-2019 | +22.9% | +30.4% | +7.5 |  |
| 2017-2020 | +15.8% | +35.1% | +19.3 | reviewed |
| 2018-2021 | +15.1% | +31.2% | +16.1 | reviewed |
| 2019-2022 | +51.3% | +37.3% | -14.0 |  |
| 2020-2023 | +44.3% | +41.6% | -2.7 |  |
| 2021-2024 | +49.8% | +43.4% | -6.4 |  |
| 2022-2025 | +21.4% | +38.4% | +17.0 | reviewed |


## Gross-to-net validation

Net calculated from official gross with `data/curated/tax_parameters.csv`, against the official net (average wage: annual average of the months; minimum wage: the legally set net). Gap = calculated / official - 1; above 2% is a warning, above 5% stops the run. Countries without an official net average (BG, RO, EL) are checked against Eurostat's tax-benefit model net at 100% of the average wage.

| country | check | periods | compared | largest gap | above 2% |
|---|---|---|---|---|---|
| BG | model wage (Eurostat) | 2010 to 2025 | 16 | +0.00% (2010) | 0 |
| HR | average wage | 2010 to 2025 | 16 | -5.50% (2024) | 11 (info only) |
| HR | model wage (Eurostat) | 2013 to 2025 | 13 | -0.58% (2024) | 0 |
| MK | average wage | 2010 to 2025 | 16 | -0.48% (2018) | 0 |
| RS | average wage | 2018 to 2025 | 8 | -0.81% (2023) | 0 |
| RS | legal net minimum wage | 2020-H1 to 2026-H2 | 14 | +0.00% (2023-H1) | 0 |
| SI | average wage | 2010 to 2025 | 16 | +2.30% (2010) | 3 |
| SI | model wage (Eurostat) | 2010 to 2025 | 16 | +0.00% (2010) | 0 |
| EL | model wage (Eurostat) | 2010 to 2025 | 0 | pending (16): Greek rules (tax credit with phase-out, solidarity levy, 14 salaries) not yet built | 0 |
| ME | average wage | 2012 to 2025 | 0 | pending (14): Montenegro rules history 2010-2025 not yet sourced to consolidated official texts | 0 |
| ME | legal net minimum wage | 2013-H2 to 2026-H2 | 0 | pending (27): Montenegro rules history 2010-2025 not yet sourced to consolidated official texts | 0 |
| MK | legal net minimum wage | 2013-H1 to 2026-H2 | 0 | pending (28): the dated legal net minimum wage amounts are not yet sourced to an official page (ministry table unreachable) | 0 |
| RO | model wage (Eurostat) | 2010 to 2025 | 0 | pending (16): the Eurostat model net differs about 7% from the statutory calculation in 2018-2023; not entered until explained | 0 |
| RS | average wage | 2010 to 2017 | 0 | pending (8): Serbia 2010-2017 rules deferred until after launch | 0 |
| RS | legal net minimum wage | 2010-H1 to 2019-H2 | 0 | pending (20): Serbia 2010-2019 rules deferred until after launch | 0 |
| BA | average wage |  | 0 | not compared: no official Sarajevo wage source yet (fetcher #9) | 0 |
| AL | average wage |  | 0 | not compared: no official net wage to compare (INSTAT publishes gross only; Eurostat earn_nt_net has no Albanian data): Tirana's net stays is_calculated | 0 |

| country | check | period | calculated | official | currency | gap |
|---|---|---|---|---|---|---|
| SI | average wage | 2010 | 988.87 | 966.63 | EUR | +2.30% |
| SI | average wage | 2011 | 1007.68 | 987.34 | EUR | +2.06% |
| SI | average wage | 2012 | 1012.02 | 991.47 | EUR | +2.07% |

HR average wage: 11 periods above 2%, for information only (official net includes dependant allowances, lower local rates and youth relief; single-earner Zagreb net runs 3-6% below it from 2015 (binding check: Eurostat model)).

## Warnings

None.

## Price lines

| city | price_type | primary | crosscheck | overlapping quarters | flagged | largest gap |
|---|---|---|---|---|---|---|
| Athens | sales | yes | no | 0 | 0 | - |
| Belgrade | sales | yes | yes (not published) | 2 | 0 | not shown (unpublished) |
| Bucharest | sales | yes | no | 0 | 0 | - |
| Ljubljana | sales | yes | no | 0 | 0 | - |
| Podgorica | sales | yes | no | 0 | 0 | - |
| Pristina | sales | yes | no | 0 | 0 | - |
| Sarajevo | sales | yes | no | 0 | 0 | - |
| Skopje | asking | yes | no | 0 | 0 | - |
| Sofia | sales | yes | no | 0 | 0 | - |
| Zagreb | sales | yes | yes | 28 | 24 | 29.5% |

## Flagged quarters

| city | price_type | period | primary EUR/m2 | crosscheck EUR/m2 | gap | estimated (primary / crosscheck) | basis difference |
|---|---|---|---|---|---|---|---|
| Zagreb | sales | 2019-Q1 | 1,671 | 1,431 | -14.4% | False / False | reviewed |
| Zagreb | sales | 2019-Q2 | 1,671 | 1,431 | -14.4% | False / False | reviewed |
| Zagreb | sales | 2019-Q3 | 1,785 | 1,431 | -19.8% | False / False | reviewed |
| Zagreb | sales | 2019-Q4 | 1,785 | 1,431 | -19.8% | False / False | reviewed |
| Zagreb | sales | 2020-Q1 | 1,898 | 1,466 | -22.8% | False / False | reviewed |
| Zagreb | sales | 2020-Q2 | 1,898 | 1,466 | -22.8% | False / False | reviewed |
| Zagreb | sales | 2020-Q3 | 1,830 | 1,466 | -19.9% | False / False | reviewed |
| Zagreb | sales | 2020-Q4 | 1,830 | 1,466 | -19.9% | False / False | reviewed |
| Zagreb | sales | 2021-Q1 | 1,871 | 1,598 | -14.6% | False / False | reviewed |
| Zagreb | sales | 2021-Q2 | 1,871 | 1,598 | -14.6% | False / False | reviewed |
| Zagreb | sales | 2021-Q3 | 2,038 | 1,598 | -21.6% | False / False | reviewed |
| Zagreb | sales | 2021-Q4 | 2,038 | 1,598 | -21.6% | False / False | reviewed |
| Zagreb | sales | 2022-Q1 | 2,452 | 1,929 | -21.3% | False / False | reviewed |
| Zagreb | sales | 2022-Q2 | 2,452 | 1,929 | -21.3% | False / False | reviewed |
| Zagreb | sales | 2022-Q3 | 2,735 | 1,929 | -29.5% | False / False | reviewed |
| Zagreb | sales | 2022-Q4 | 2,735 | 1,929 | -29.5% | False / False | reviewed |
| Zagreb | sales | 2023-Q1 | 2,623 | 2,332 | -11.1% | False / False | reviewed |
| Zagreb | sales | 2023-Q2 | 2,623 | 2,332 | -11.1% | False / False | reviewed |
| Zagreb | sales | 2023-Q3 | 2,762 | 2,332 | -15.6% | False / False | reviewed |
| Zagreb | sales | 2023-Q4 | 2,762 | 2,332 | -15.6% | False / False | reviewed |
| Zagreb | sales | 2024-Q3 | 2,992 | 2,682 | -10.4% | False / False | reviewed |
| Zagreb | sales | 2024-Q4 | 2,992 | 2,682 | -10.4% | False / False | reviewed |
| Zagreb | sales | 2025-Q3 | 3,428 | 2,917 | -14.9% | False / False | reviewed |
| Zagreb | sales | 2025-Q4 | 3,428 | 2,917 | -14.9% | False / False | reviewed |

## All data vs Official

Deloitte Property Index figures (as published) against the city's Official headline level, annual average of its quarters (or the anchored All-data series). Gap = all data / other - 1; agrees within 10%. Published = shown in the All-data tier of apartment_prices.csv.

| city | year | all data (EUR/m2) | basis | compared with | other (EUR/m2) | gap | agrees | published |
|---|---|---|---|---|---|---|---|---|
| Athens | 2022 | 2,972 | transaction price, new dwellings | anchored series: All-data anchor carried by the official index | 1,836 | +61.9% | no | yes |
| Athens | 2023 | 3,329 | transaction price, new dwellings | anchored series: All-data anchor carried by the official index | 2,091 | +59.2% | no | yes |
| Athens | 2024 | 4,098 | bid price, new dwellings | anchored series: All-data anchor carried by the official index | 2,271 | +80.5% | no | yes |
| Athens | 2025 | 4,364 | bid price, new dwellings | anchored series: All-data anchor carried by the official index | 2,420 | +80.3% | no | yes |
| Belgrade | 2022 | 2,587 | bid price, new dwellings | official level: new-build sales (estimated) | 2,586 | +0.0% | yes | yes |
| Belgrade | 2023 | 2,413 | bid price, new dwellings | official level: new-build sales (estimated) | 2,654 | -9.1% | yes | yes |
| Belgrade | 2024 | 2,436 | bid price, new dwellings | official level: new-build sales (estimated) | 2,660 | -8.4% | yes | yes |
| Belgrade | 2025 | 2,923 | bid price, new dwellings | official level: new-build sales (estimated) | 2,823 | +3.6% | yes | yes |
| Ljubljana | 2022 | 3,359 | transaction price, new dwellings | official level: sales (estimated) | 4,785 | -29.8% | no | yes |
| Ljubljana | 2023 | 3,990 | median transaction price, apartments, secondary market | official level: sales (estimated) | 4,890 | -18.4% | no | yes |
| Ljubljana | 2024 | 5,500 | bid price, new dwellings | official level: sales (estimated) | 5,246 | +4.8% | yes | yes |
| Sarajevo | 2022 | 1,631 | transaction price, new dwellings | official level: new-build sales | 1,489 | +9.5% | yes | yes |
| Sarajevo | 2024 | 1,823 | bid price, new dwellings | official level: new-build sales | 1,809 | +0.7% | yes | yes |
| Zagreb | 2022 | 2,579 | transaction price, new dwellings | official level: new-build sales | 2,593 | -0.6% | yes | no |
| Zagreb | 2023 | 2,684 | transaction price, new dwellings | official level: new-build sales | 2,692 | -0.3% | yes | no |
| Zagreb | 2024 | 2,917 | bid price, new dwellings | official level: new-build sales | 2,911 | +0.2% | yes | no |
| Zagreb | 2025 | 3,172 | bid price, new dwellings | official level: new-build sales | 3,193 | -0.7% | yes | no |
