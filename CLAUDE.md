# CLAUDE.md — Balkan Gold Dashboard

> Global rules in `C:\Users\ANASTASOFF\CLAUDE CODE\CLAUDE.md` apply (DAX, M, Python, security, workflow).
> For anything written as Aleksandar (LinkedIn post, README, methodology), read
> `C:\Users\ANASTASOFF\CLAUDE COWORK\ABOUT ME\` first. This file adds project context only.

## What this is

A public Power BI dashboard: what a 70 m² apartment costs in 11 Balkan capitals, measured in
gold, euros and months of net salary, 2010 to today. Launch with a LinkedIn post on **2026-12-26**.
Follow-up of the Dec 2025 Skopje-only analysis (9,231 impressions).

Roadmap (live doc): https://claude.ai/artifact/2ogB2iW1pYpoxkgZaiVHKU
Design mockups (direction A): https://claude.ai/artifact/Rjr9ejaNv3TmRyC3P4EF7A

## Scope

- Capitals: Skopje, Belgrade, Sofia, Zagreb, Ljubljana, Bucharest, Athens, Tirana, Sarajevo, Podgorica, Pristina.
- Metrics: €/m², cost of 70 m², kg of gold per 70 m², months of average net salary, months of minimum net salary, cumulative inflation since 2010.
- English only (dashboard and post). All values in EUR.
- Pages: A (overview), A2 (then vs now), A3 (index since 2010), A4 (gold vs salary).
- Out of scope: rental yield, inflation toggle, second cities (later version).

## Data rules

- **Refresh:** gold and FX weekly (last trading day close). Apartments, salaries, inflation monthly or when the source publishes. Every city carries a "data as of" date.
- **History:** monthly averages 2010–2025, weekly from launch.
- **Apartments:** target = average €/m² of dwellings in the capital, transaction prices preferred. Hierarchy: official €/m² for the capital → official index anchored to a cross-checked level → listings/crowd-sourced.
- **Price lines:** each city has up to two lines, `price_type = sales` (official or recorded transactions) and `asking` (published listing-based indices), never mixed. Each line has one primary source and optionally one cross-check (`source_role`). `qa/crosscheck_<date>.md` flags city-quarters where they differ by more than 10%.
- **Confidence:** High / Medium / Low per city from source tier, cross-check agreement, recency, years covered. Measured points flagged separately from estimated ones (`is_estimated`).
- **Salaries:** net everywhere. Official net first; otherwise calculated from gross (employee contributions + income tax, single employee, no dependents), flagged `is_calculated`.
- **Currency:** historical values converted at the average rate of the same period.
- Every curated row has: source name, source URL, retrieved date, confidence. No row without a source.
- **Nothing manual.** Every number reaches `data/processed/` through code: fetched and parsed by a script in the weekly run. No hand-downloaded files, no hand-typed figures, no manual monthly step. The one-time history load is a script too.
- **Exception: price-level anchors.** Where no €/m² source is reachable by script, a city's level comes from one reviewed anchor in `data/curated/anchors.csv` (city, price_type, source_role, eur_per_m2, period, basis, source_name, source_url, published_date, confidence, notes, tier), one per city line. `tier = all_data` rows (since 2026-12-21) give an index-only city an All-data € level, carried by its index. The official index carries it back to 2010 and forward every week; derived rows have `is_estimated = true`. One documented figure per city, never a recurring manual step. Cities without an anchor are skipped, not failed.
- **Exception: tax parameters.** Gross-to-net rules live in `data/curated/tax_parameters.csv`: one row per country per period the rules were in force (employee contributions, income tax, tax-free allowance, legal net minimum wage where set), for a single employee with no dependants at standard rates. Each row cites a law, gazette or official ministry or tax-authority page (`legal_source`, `source_url`) and has a `reviewed_on` date. Secondary sources (PwC, KPMG, Paragraf) appear only as `crosscheck_source`, never as the only source. Every run, `scripts/gross_to_net.py` checks the file and compares calculated with official net (average wages MK, RS, ME, SI; legal net minimum wages MK, RS, ME) and with Eurostat's model net (`earn_nt_net`, single person at 100% of the average wage: BG, RO, EL, HR, SI). Gaps over 2% are warnings in the QA report; any gap over 5% stops the run. Croatia's official average net is compared for information only (it includes dependants, lower local rates and youth relief); the Eurostat model is Croatia's binding check. Calculated values carry `is_calculated`; periods without rows stay "pending".
- Source preference by machine-readability: (1) API / CSV feed, (2) structured file (xlsx, PC-Axis, SDMX) at a stable URL, (3) PDF parsed by script with strict validation (layout change = run fails, last good data kept). Sources that need a login or a person are excluded.
- Only sources whose terms allow automated access and republishing. No scraping of listing sites.
- **Non-commercial, our own rule.** BNR's site terms allow reuse with attribution (Disclaimer & Copyright page); the gold price is credited "National Bank of Romania, converted to € per kg", because BNR asks that modified information say so. The dashboard, post and any derived product stay non-commercial (no ads, paywall, sponsorship or sale).
- **No outreach to data owners** (no emails or permission requests). A source is used only if its published terms already allow automated access and reuse; otherwise it is either an unpublished cross-check or excluded.
- **Reuse terms** per source live in `docs/sources.md` (open licence / attribution required / unclear / not allowed). A source with unclear terms may run only as an unpublished cross-check: listed in `UNPUBLISHED_SOURCES` (`scripts/common.py`), kept in the gitignored `data/unpublished/`, never in `data/processed/`.

**All-data tier (decided 2026-12-20; in the data and the v1.1 model since 2026-12-20, behind an Official / All data toggle, Official by default; All data only fills gaps where no Official value exists):** a second tier next to the Official data, kept apart from it (`tier = all_data` in `apartment_prices.csv`, `city_confidence.csv`, `sources.csv`). All data is Low at most, Medium only when an Official level agrees within 10%. Sources in use: Deloitte Property Index (figures as published), and one cited anchor each for Skopje (NBRM average asking price via Republika), Pristina (Reporteri.net listings average) and Athens (Spitogatos via Global Property Guide); and since 2026-12-22 the Bank of Albania survey index for Tirana (index only, half-yearly, currency not stated: used as published in euro terms, decided by data 2026-12-22, cited "Bank of Albania"), which puts Tirana in the index-based sections as an estimate. **Decision 2026-12-21 (the owner's):** for All-data anchors, "all rights reserved" or restrictive terms no longer exclude a source: we cite single aggregate figures (one €/m² for a city and period) with attribution in a non-commercial project, never reuse databases (`reuse_terms = cited figure`, All data only). No logins, paywalls, CAPTCHAs or bypassing bot blocks: where a site blocks scripts, the owner reads the figure in a browser and it goes into `anchors.csv`. The rules above stay as they are for the Official tier. Candidates and verdicts are in `docs/all_data_sources.md`.
- Script-only sources: no manual downloads or copy-paste.
- A source qualifies if its terms allow reuse, or if automated access is not expressly forbidden. Check the terms and robots.txt and quote the relevant line. Terms that expressly forbid automated access or reuse by third parties exclude the source.
- No logins, paywalls or CAPTCHAs, and no getting around bot protection: a bot check or a firewall rejection means excluded.
- Aggregate figures only (published averages, medians, indices), never individual listings or personal data.
- Polite rate limits, the project's honest User-Agent, attribution.
- No paid sources, no outreach.

**Memberships:** `data/curated/memberships.csv` holds EU, NATO and euro membership for the 11 countries: one row per country and group, status, join date and an official page (europa.eu, nato.int, ecb.europa.eu). Euro status is member, unilateral (Montenegro, Kosovo) or none; column `uses_euro` ("yes (member)", "yes (unilateral)", "no") is the "uses the euro" group, which counts both and says which. `scripts/check_memberships.py` checks it in every run, and checks the euro rows against the currencies converted in `fx.csv`. `scripts/build_groups.py` turns it into `data/processed/city_groups.csv`, the dashboard's groups (by membership today).

**Source decisions (final, 2026-12-13; matrix in `docs/sources.md`):**
- Prices: one line per city, with a type badge (sales / new-build sales / valuation / survey / asking). The index since 2010 is the main comparison; € levels carry a "bases differ" note.
- Salaries: annual net averages, nationwide. Tirana net calculated from gross (`is_calculated`). Sofia, Athens, Bucharest: Eurostat model net (capped Medium). Sarajevo: FZS net wage of the Federation of BiH, from 2016.
- Tirana: no reusable official price source, so no Official price line.
- Bucharest (decision 2026-12-22): Official for the index-based measures (index only, BIS based on INS), with the basis note "sales of existing flats, quality-adjusted (INS), not asking prices".
- Minimum wage: none for Sarajevo and Pristina (no national minimum wage in Eurostat).
- BIS series are published under the BIS terms, attributed "BIS, based on <national compiler>" (Athens and Bucharest included).
- Until a measure has data, the processed output marks it "pending", never a blank or a guess.

## Pipeline

```
weekly GitHub Actions (cron) → scripts/fetch_*.py → data/raw/<yyyy-mm-dd>/ (never edited)
                             → scripts/build.py    → data/processed/*.csv (+ sanity checks)
Power BI Web connector       → raw.githubusercontent.com/aleksandar-anastasov/balkan-gold/main/data/processed/*.csv
Power BI Service             → weekly scheduled refresh, Publish to Web
```

- A failed sanity check on a source stops that source only: its processed files keep their last good data (and "data as of" date), the other sources and every build step still run, and a final step lists the failed sources and marks the run red. A failed build step stops the run; nothing half-built is committed. GitHub e-mails on failure. Cross-check sources fail soft: a warning in `qa/crosscheck_<date>.md`, and publishing carries on.
- GitHub pauses scheduled workflows after 60 days without repo activity: the weekly data commits are expected to count; to be confirmed after launch.

## Power BI

- Pro licence, Publish to Web, weekly refresh. HTML Content visuals driven by DAX measures (tested under Publish to Web).
- Font: **Segoe UI** everywhere. Palette (light): ground #F5F1E8, panel #FFFDF8, ink #1E2B24, forest #1F3A2E, gold #B08D57, muted #5E6B62. Dark: ground #0F1620, panel #17212D, line #263345, ink #EDE6D6, champagne #C9A96E, muted #9AA3AE.
- Model: star schema — DimCity, DimDate, facts for apartments, salaries, gold, FX, inflation; a Sources table.
- DAX and M kept as text under `powerbi/dax` and `powerbi/m` so changes are reviewable. The `.pbix` stays out of git.

## Folder protocol

- Everything for this project lives in this folder. No separate CLAUDE OUTPUTS folder.
- Deliverable naming: `Balkan-Gold_<content-type>_v1.ext` (e.g. `linkedin/Balkan-Gold_LinkedIn-Post_v1.md`). Increment the version, never overwrite.
- `data/raw/` is append-only. Never delete files without asking.
