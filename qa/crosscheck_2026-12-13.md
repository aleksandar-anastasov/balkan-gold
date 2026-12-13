# Cross-check report, 2026-12-13

Primary vs cross-check source per city, price type and quarter. Gap = crosscheck / primary - 1; flagged when the absolute gap is above 10%. Built from `data/processed/apartment_prices.csv`; for unpublished sources (reuse terms unclear) only flagged / not flagged is shown.

- Quarters compared: 2
- Flagged: 0
- Cross-check sources failed this run: 0
- Daily spikes: 0 new (0 dropped, 0 flagged); 8 reviewed (1 dropped, 7 flagged, see `qa/reviewed_spikes.csv`)
- Wage cross-checks: croatia: 60 months compared, 0 flagged
- Period jumps: 4 new; 19 reviewed (see `qa/reviewed_jumps.csv`)

## New daily spikes in gold and exchange rates (not yet reviewed)

A day more than 3% away from both neighbouring days: dropped before averaging for exchange rates (treated as a publication error), flagged only for gold (real moves can be that large). Once checked, add each day to `qa/reviewed_spikes.csv`.

None.

## New period-on-period jumps (not yet reviewed)

A change from one period to the next above the source's review threshold (20% for wages and minimum wages, 3% a month for inflation). Values are kept as published. Once checked, add each jump to `qa/reviewed_jumps.csv`.

| dataset | series | from | to | change |
|---|---|---|---|---|
| earn_mw_cur | AL | 2023-H1: 298.00 | 2023-H2: 376.00 | +26.2% |
| fzs_new_dwellings | Sarajevo | 2021-Q1: 1,996.80 | 2021-Q2: 3,044.10 | +52.4% |
| fzs_new_dwellings | Sarajevo | 2022-Q1: 2,359.20 | 2022-Q2: 3,150.20 | +33.5% |
| fzs_new_dwellings | Sarajevo | 2025-Q2: 3,548.90 | 2025-Q3: 4,269.90 | +20.3% |

## Wage cross-checks

- croatia: 60 months compared, 0 flagged

Flagged: none.

## Warnings

None.

## Price lines

| city | price_type | primary | crosscheck | overlapping quarters | flagged | largest gap |
|---|---|---|---|---|---|---|
| Belgrade | sales | yes | yes (not published) | 2 | 0 | not shown (unpublished) |
| Podgorica | sales | yes | no | 0 | 0 | - |
| Sarajevo | sales | yes | no | 0 | 0 | - |
| Sofia | sales | yes | no | 0 | 0 | - |

## Flagged quarters

None.
