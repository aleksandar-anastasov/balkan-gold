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

| Country | Capital | Years | Source | Link | Tier | Notes |
| --- | --- | --- | --- | --- | --- | --- |

## Salaries (average and minimum, net)

| Country | Measure | Years | Net or gross | Source | Link | Notes |
| --- | --- | --- | --- | --- | --- | --- |

## Inflation (CPI)

| Country | Years | Source | Link | Notes |
| --- | --- | --- | --- | --- |
