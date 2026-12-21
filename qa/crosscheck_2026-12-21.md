# Cross-check report, 2026-12-21

Primary vs cross-check source per city, price type and quarter. Gap = crosscheck / primary - 1; flagged when the absolute gap is above 10%. Built from `data/processed/apartment_prices.csv`; for unpublished sources (reuse terms unclear) only flagged / not flagged is shown.

- Quarters compared: 30
- Flagged: 24, of which 24 a reviewed difference of basis (does not lower confidence: MPGI is the median of all flats sold; DZS is the average of new flats sold)
- Cross-check sources failed this run: 0
- Daily spikes: not checked
- Wage cross-checks: croatia: not checked this run
- Index cross-checks: Zagreb: not checked this run
- Gross-to-net validation: not run this run
- Period jumps: 0 new; 0 reviewed (see `qa/reviewed_jumps.csv`)

## New daily spikes in gold and exchange rates (not yet reviewed)

A day more than 3% away from both neighbouring days: dropped before averaging for exchange rates (treated as a publication error), flagged only for gold (real moves can be that large). Once checked, add each day to `qa/reviewed_spikes.csv`.

Not checked: the gold and exchange-rate fetch did not run today.

## New period-on-period jumps (not yet reviewed)

A change from one period to the next above the source's review threshold (20% for wages and minimum wages, 3% a month for inflation). Values are kept as published. Once checked, add each jump to `qa/reviewed_jumps.csv`.

None.

## Wage cross-checks

- croatia: not checked this run

Flagged: none.

## Index cross-checks

Cumulative change over rolling 3 years of the published level against an index that does not feed it; flagged when the two changes differ by more than 15% points. Annual averages, complete years only.

- Zagreb: not checked this run


## Gross-to-net validation

Net calculated from official gross with `data/curated/tax_parameters.csv`, against the official net (average wage: annual average of the months; minimum wage: the legally set net). Gap = calculated / official - 1; above 2% is a warning, above 5% stops the run. Countries without an official net average (BG, RO, EL) are checked against Eurostat's tax-benefit model net at 100% of the average wage.

Not run this run.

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
