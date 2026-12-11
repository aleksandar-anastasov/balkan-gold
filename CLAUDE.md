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
- **Confidence:** High / Medium / Low per city from source tier, cross-check agreement, recency, years covered. Measured points flagged separately from estimated ones (`is_estimated`).
- **Salaries:** net everywhere. Official net first; otherwise calculated from gross (employee contributions + income tax, single employee, no dependents), flagged `is_calculated`.
- **Currency:** historical values converted at the average rate of the same period.
- Every curated row has: source name, source URL, retrieved date, confidence. No row without a source.
- Only sources whose terms allow automated access and republishing. No scraping of listing sites.

## Pipeline

```
weekly GitHub Actions (cron) → scripts/fetch_*.py → data/raw/<yyyy-mm-dd>/ (never edited)
                             → scripts/build.py    → data/processed/*.csv (+ sanity checks)
manual monthly edits         → data/curated/*.csv  (GitHub web editor is fine)
Power BI Web connector       → raw.githubusercontent.com/aleksandar-anastasov/balkan-gold/main/data/processed/*.csv
Power BI Service             → weekly scheduled refresh, Publish to Web
```

- A failed sanity check stops the run; nothing half-built is committed. GitHub e-mails on failure.
- GitHub pauses scheduled workflows after 60 days without repo activity: monthly curated commits keep it alive.

## Power BI

- Pro licence, Publish to Web, weekly refresh. HTML Content visuals driven by DAX measures (tested under Publish to Web).
- Font: **Segoe UI** everywhere. Palette (light): ground #F5F1E8, panel #FFFDF8, ink #1E2B24, forest #1F3A2E, gold #B08D57, muted #5E6B62. Dark: ground #0F1620, panel #17212D, line #263345, ink #EDE6D6, champagne #C9A96E, muted #9AA3AE.
- Model: star schema — DimCity, DimDate, facts for apartments, salaries, gold, FX, inflation; a Sources table.
- DAX and M kept as text under `powerbi/dax` and `powerbi/m` so changes are reviewable. The `.pbix` stays out of git.

## Folder protocol

- Everything for this project lives in this folder. No separate CLAUDE OUTPUTS folder.
- Deliverable naming: `Balkan-Gold_<content-type>_v1.ext` (e.g. `linkedin/Balkan-Gold_LinkedIn-Post_v1.md`). Increment the version, never overwrite.
- `data/raw/` is append-only. Never delete files without asking.
