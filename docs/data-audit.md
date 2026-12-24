# Data audit

<!-- audit:lead -->
On 24 December 2026 we checked the numbers in the [live report](https://app.powerbi.com/view?r=eyJrIjoiNzRkNWE0YTAtOGJjMy00ZDg5LWI4YjEtMDhhZjI3MzlmMWMxIiwidCI6IjEzMjViNTdhLTFjZmItNGFhZC04YTZkLTNkYmRiNWJjYjQyZCIsImMiOjl9) against the figures the publishers release themselves. **Every value we could check (71 of 71) matches its publisher within 0.5%.** 9 checks could not be done by script: they compare a value with its original national publisher, and each of those values matched the same series as BIS republishes it (see [Limits of this audit](#limits-of-this-audit)).
<!-- /audit:lead -->

The audit runs automatically after every weekly data refresh that brings new apartment prices or wages, so this page always shows the latest result. It covers the Official data, the default view of the report. How each number is built is in the [methodology](methodology.md). The publishers and their reuse terms are in [sources.md](sources.md).

**Contents**

- [What was checked](#what-was-checked)
- [How it was checked](#how-it-was-checked)
- [Results by capital](#results-by-capital)
- [Differences found](#differences-found)
- [Limits of this audit](#limits-of-this-audit)
- [Sources whose figures we do not republish](#sources-whose-figures-we-do-not-republish)
- [Re-running the audit](#re-running-the-audit)

## What was checked

<!-- audit:points -->
57 values, chosen to cover the start, the middle and the end of each series:
<!-- /audit:points -->

- **Apartment prices**, three quarters per capital:
  - the first quarter shown (2010-Q1 for most capitals, 2015-Q1 for Sarajevo, 2018-Q1 for Pristina);
  - a quarter in the middle (2018-Q2);
  - the latest quarter shown.
- **Average net wage:** the latest year for every capital. For Tirana, where net pay is calculated from gross, the latest gross wage too.
- **Gold price in € per kg** on three dates: January 2010, June 2018 and the latest week.
- **Exchange rates:** each non-euro currency on two dates. The Macedonian denar, Serbian dinar, Albanian lek and Romanian leu were checked for January 2010 and June 2018. The Bulgarian lev and the convertible mark of Bosnia and Herzegovina, both fixed to the euro, were checked for January 2010 and December 2025.

Tirana has no official apartment price, so only its wage is checked.

## How it was checked

A script reads each value from the files the report uses, then fetches the publisher's own table, file, API or release PDF. It never uses a secondary website. It then compares the two.

- **Tolerance.** A difference of 0.5% or less counts as a match. A larger difference is classed as explained (revision, rounding, basis or conversion, with the reason given) or unexplained, and listed under [Differences found](#differences-found).
- **Double checks for price indices.** Several capitals' prices follow an index that we read from the Bank for International Settlements (BIS), which republishes national series. Those values were checked twice: once against BIS and once against the original national publisher (the National Bank of North Macedonia, the statistics offices of Slovenia, Bulgaria and Romania, and the Republic Geodetic Authority of Serbia). Where the national publisher uses a different base year, its index was rebased to ours before the comparison.
- **Values we calculate were calculated again** from the publishers' raw numbers, independently of the report's own code:
  - **Euro conversions:** local-currency figures were divided by the central bank's own average rate for the same period (for example, Zagreb's kuna prices by the Croatian National Bank's half-year average).
  - **Net wages:** Tirana's net wage was calculated from INSTAT's gross wage using Albania's tax rules. Wages published monthly in local currency were averaged and converted again.
  - **Prices carried by an index:** where one published price is moved forward and back in time by an index (Belgrade, Ljubljana, Sofia), the published price and the index were combined again.
- **Gold** was compared with the National Bank of Romania's daily fixing in lei per gram, converted to € per kg at its euro rate of the same day. Monthly values are averages of the days. The latest week is the fixing of its last trading day.
- **Exchange rates** were compared with each central bank's own figures. For the dinar, lek and leu, they were also compared with the series the report uses (Banca d'Italia and the ECB).

## Results by capital

<!-- audit:results -->
| Capital | Values | Checks | Match | Explained | Unexplained | Not checked by script |
|---|---|---|---|---|---|---|
| Skopje | 4 | 7 | 4 | 0 | 0 | 3 |
| Belgrade | 4 | 7 | 5 | 0 | 0 | 2 |
| Sofia | 4 | 6 | 6 | 0 | 0 | 0 |
| Zagreb | 4 | 4 | 4 | 0 | 0 | 0 |
| Ljubljana | 4 | 7 | 7 | 0 | 0 | 0 |
| Bucharest | 4 | 7 | 6 | 0 | 0 | 1 |
| Athens | 4 | 7 | 4 | 0 | 0 | 3 |
| Tirana | 2 | 2 | 2 | 0 | 0 | 0 |
| Sarajevo | 4 | 4 | 4 | 0 | 0 | 0 |
| Podgorica | 4 | 4 | 4 | 0 | 0 | 0 |
| Pristina | 4 | 4 | 4 | 0 | 0 | 0 |
| Gold and exchange rates | 15 | 21 | 21 | 0 | 0 | 0 |
| **Total** | **57** | **80** | **71** | **0** | **0** | **9** |

A value has more than one check when it was compared with both BIS and the national publisher, or with two exchange-rate series. The largest difference among the matches is 0.39%. Every check, with its source link and the publisher's figure, is in [audit_results.csv](../qa/audit/audit_results.csv). The list of values and the publisher table each should match is in [audit_points.csv](../qa/audit/audit_points.csv).
<!-- /audit:results -->

## Differences found

<!-- audit:differences -->
None: every check that ran matched within 0.5%.
<!-- /audit:differences -->

## Limits of this audit

<!-- audit:limits -->
9 checks could not be done automatically. We do not get around bot checks or logins, so a publisher that blocks scripts stays unchecked.

| Capital | Value | Why it was not checked |
|---|---|---|
| Athens | 2010-Q1, 2018-Q2, 2026-Q2 | The Bank of Greece's statistics pages refuse automated requests (HTTP 403). The same index as BIS republishes it matched in every one of these periods. |
| Belgrade | 2010-Q1, 2018-Q2 | The Republic Geodetic Authority of Serbia publishes its index only in PDF reports from 2024 onward, so these quarters cannot be read from it. The latest quarter is checked against its report. The same index as BIS republishes it matched in every one of these periods. |
| Bucharest | 2010-Q1 | Romania's statistics institute (INS) offers this series in machine-readable form from 2016 only. Later quarters are checked against INS as the change since 2016. The same index as BIS republishes it matched. |
| Skopje | 2010-Q1, 2018-Q2, 2026-Q3 | The publisher refuses automated requests or has no machine-readable file for this period. The same index as BIS republishes it matched in every one of these periods. |
<!-- /audit:limits -->

## Sources whose figures we do not republish

The audit reads two publishers whose reuse terms do not allow us to republish their figures: the Republic Geodetic Authority of Serbia (terms unclear) and Romania's statistics institute (reuse only on request). For their checks, the audit files record only whether the values match and the difference in percent. Neither publisher's own figures appear in this repository. The report itself uses these series only as BIS republishes them, under the BIS terms.

## Re-running the audit

The audit runs in GitHub Actions ([weekly.yml](../.github/workflows/weekly.yml)) after the weekly data refresh, whenever that refresh changed an apartment price or wage file, and whenever the workflow is started by hand. Each run rewrites this page's results, `qa/audit/audit_results.csv` and the one-line summary `data/processed/audit_summary.csv`, which the report's "Data audit" lines read. A run fails only when a value differs from its publisher by more than 0.5% without a documented reason; that result is still published here and in the report. A publisher that is down or blocks scripts is a warning on the run, not a failure.

Anyone can also repeat the audit from this repository:

```
python qa/audit/audit_official.py
```

It needs Python with the packages in `requirements.txt`. It takes about 6 minutes, because it waits about a second between requests to the same publisher. Each result row records the date it was checked and the exact page or file it was read from.
