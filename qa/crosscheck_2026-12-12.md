# Cross-check report, 2026-12-12

Primary vs cross-check source per city, price type and quarter. Gap = crosscheck / primary - 1; flagged when the absolute gap is above 10%. Built from `data/processed/apartment_prices.csv`; for unpublished sources (reuse not confirmed) only flagged / not flagged is shown.

- Quarters compared: 2
- Flagged: 0
- Cross-check sources failed this run: 0
- Daily spikes: 1 dropped, 7 flagged

## Warnings

None.

## Price lines

| city | price_type | primary | crosscheck | overlapping quarters | flagged | largest gap |
|---|---|---|---|---|---|---|
| Belgrade | sales | yes | yes (not published) | 2 | 0 | not shown (unpublished) |
| Podgorica | sales | yes | no | 0 | 0 | - |
| Sofia | sales | yes | no | 0 | 0 | - |

## Flagged quarters

None.

## Daily spikes in gold and exchange rates

A day more than 3% away from both neighbouring days: dropped before averaging for exchange rates (treated as a publication error), flagged only for gold (real moves can be that large).

| series | action | date | value | previous day | next day | unit |
|---|---|---|---|---|---|---|
| XAU (bnr) | flagged | 2010-05-10 | 910.1666 | 2010-05-07: 941.7969 | 2010-05-11: 953.7434 | EUR per troy oz |
| XAU (bnr) | flagged | 2011-08-25 | 1,191.1001 | 2011-08-24: 1,279.2959 | 2011-08-26: 1,237.1950 | EUR per troy oz |
| XAU (bnr) | flagged | 2011-09-26 | 1,198.9545 | 2011-09-23: 1,279.6724 | 2011-09-27: 1,236.3996 | EUR per troy oz |
| XAU (bnr) | flagged | 2022-02-24 | 1,761.6179 | 2022-02-23: 1,669.2819 | 2022-02-25: 1,709.1388 | EUR per troy oz |
| XAU (bnr) | flagged | 2026-01-29 | 4,609.3570 | 2026-01-28: 4,399.0850 | 2026-01-30: 4,268.2146 | EUR per troy oz |
| XAU (bnr) | flagged | 2026-01-30 | 4,268.2146 | 2026-01-29: 4,609.3570 | 2026-02-02: 3,936.2330 | EUR per troy oz |
| XAU (bnr) | flagged | 2026-02-02 | 3,936.2330 | 2026-01-30: 4,268.2146 | 2026-02-03: 4,171.0115 | EUR per troy oz |
| RSD (bdi) | dropped | 2015-03-12 | 114.2243 | 2015-03-11: 120.4831 | 2015-03-13: 120.4357 | RSD per EUR |
