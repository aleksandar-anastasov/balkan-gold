# Power BI kit

Text sources for the Balkan Gold report: Power Query (M), DAX measures and themes. The `.pbix` stays out of git. The data model reads only the files in `docs/data-contract.md`.

## 1. Queries (`m/`)

In Power Query Editor, create each query with **New Source > Blank Query**, rename it to the file name (without `.pq`), open **Advanced Editor** and paste the file. Create them in this order, because later queries refer to earlier ones:

| # | Query | Load to model |
|---|---|---|
| 1 | `BaseUrl` (becomes a parameter when pasted) | no |
| 2 | `fnReadProcessedCsv` (function) | no |
| 3 | `ApartmentPrices` | yes |
| 4 | `Gold` | yes |
| 5 | `Fx` | no (reference only; every value is already in EUR) |
| 6 | `Salaries` | yes |
| 7 | `MinimumWage` | yes |
| 8 | `Inflation` | yes |
| 9 | `Coverage` | yes |
| 10 | `CityConfidence` | yes |
| 11 | `DimCity` (uses Coverage) | yes |
| 12 | `DimDate` | yes |
| 13 | `Sources` (reads `sources.csv`, both tiers; no relationships) | yes |
| 14 | `CityGroups` (reads `city_groups.csv`; no relationships) | yes |

To skip loading a query, right-click it and clear **Enable load**. If Desktop asks about privacy levels, set the GitHub source to **Public**.

## 2. Model

- Relationships, all one-to-many and single direction:
  - `DimCity[city]` to `city` in ApartmentPrices, Salaries, MinimumWage, Inflation, Coverage and CityConfidence
  - `DimDate[Date]` to `ApartmentPrices[period_start]` and to `Gold[period_start]`
- Salaries, MinimumWage and Inflation are annual and get **no** date relationship: the measures read the year in context themselves.
- Mark `DimDate` as the date table (column `Date`). Sort `DimCity[city]` by `city_sort`.

## 3. Measures (`dax/`)

- **Create them:** open TMDL view, paste `dax/measures.tmdl` and click **Apply**. This creates (or replaces):
  - the `_Measures` table, with every measure, its format string and display folder;
  - the two tables pages A3 and A4 read: `HighlightCity` (a disconnected city list for the highlight slicer) and the `Index view` field parameter (In gold / In salaries / In EUR);
  - the version 1.1 tables, all disconnected: `Data tier` (Official / All data toggle), `Group` (from `CityGroups`), `Joins` (EU, NATO and euro-area joins from 2010, for before vs after) `Dumbbell measure` (kg of gold / years of average or minimum net salary, pages 2–3) and `Page question` (each version 1.1 page's eyebrow and question, read by the frame header).

  Click **Refresh** afterwards so the calculated tables fill.
- **Field parameter:** then paste `dax/price-view.tmdl` and apply it. It adds the `Price view` table (In gold / In salaries) and the two line-chart title measures. This file is hand-written, not generated.
- **Test them:** paste `dax/measures.dax` into DAX query view and run it.
  - The first `EVALUATE` returns one row per city for 2025. Index-only cities (Skopje, Athens, Pristina) should show an index but no € values; Bucharest (under review) and Tirana show none.
  - The second `EVALUATE` lists the latest values that page A uses.
  - The third lists the latest values, levels and ranks that pages A3 and A4 use, with the expected numbers in the comment above it.
  - The six version 1.1 `EVALUATE`s (cities and groups in each tier, joins, Home) have their expected values in `smoke-test-v1.1.md`.
- **Change a measure:** edit `dax/measures.dax`, the source of truth, then run `python powerbi/build_tmdl.py` to regenerate `measures.tmdl`. Never edit the generated `.tmdl` by hand.
  - To change the A3/A4 tables, edit `dax/model-tables.tmdl`. It is a fragment that the generator appends, not a script to paste on its own.
  - The generator stops if a variable is named like a DAX function or keyword.

## 4. Version 1.1 charts (`deneb/`)

Vega-Lite specs for the Deneb visual (free, from AppSource). In each Deneb visual, add the fields named in the spec's `description` (the row column, then the measures the spec reads, by their exact names), open **Edit**, choose Vega-Lite, and paste the file. The data stays the measures' output: a spec only draws it.

| Spec | Page | Rows | Draws |
|---|---|---|---|
| `lines-gold-or-apartment.json` | 1 | `DimDate[QuarterStart]` | apartment € index (forest) vs gold € index (gold), shaded gap, values and quarter at both line ends: the group median, or the highlighted capital |
| `dumbbell.json` | Home section 2 (and 3) | `DimCity[city]` | base year vs latest, unit from the `Dumbbell measure` slicer; hollow dots = All data, diamonds = second source |
| `lines-prices-since-2010.json` | 4 | `DimDate[QuarterStart]` | apartments (forest), net wages (steel blue), consumer prices (dashed) |
| `diverging-bars.json` | 5 | `DimCity[city]` | 12-month change in euros, gold and salaries; hollow bars = All data |
| `lines-groups.json` | 6 | `DimDate[QuarterStart]` | selected group's median vs its opposite, following `Index view` |

Colours: gold #B08D57 for gold, forest #1F3A2E for apartments, steel blue #3D6A8A for salaries, muted #5E6B62 for medians and consumer prices. Tooltips show the value, source, data tier and confidence. Per-city specs filter on `[In selected group] = 1`, so add that measure to their fields.

## 5. Pages

Each guide gives positions on the 1440 × 810 canvas, visual by visual.

- `page-a.md`: page A (overview), including the HTML Content settings and the line-chart setup.
- `page-a3.md`: page A3 (index since 2010): the highlight and view slicers, the SVG line chart and the change panel.
- `page-a4.md`: page A4 (gold vs salaries): the SVG scatter and the "one apartment, four prices" panel.
- `page-a5.md`: page A5 (sources & methodology): the sources table and "How to read this dashboard".
- `home.md`: version 1.1, one long story page (first screen, questions, section 1, placeholders for sections 2–6, footer) and six hidden pages: positions, buttons, interactions, sync, page view (Fit to width). Previews in `preview/home_*.png` (`python powerbi/preview/render_home.py`).
- `city-profile.md`: City profile, How we calculate, About this project. `faq.md`: Questions & answers (accordion, live numbers). `compare.md`: Compare all capitals (chart of every capital, sortable table; launch switch `Show compare page`). Previews by `python powerbi/preview/render_hidden.py`.
- `page-0.md`, `page-1.md`: the earlier multi-page layout of version 1.1, replaced by `home.md`. `page-0.md` still holds the no-scrollbar rule (section 2) and the toggle and group filter settings (section 5).

## 6. Theme (`theme/`)

**View > Themes > Browse for themes**: `theme-light.json` or `theme-dark.json`. Both use Segoe UI everywhere.

## Service

Publish, then set a weekly scheduled refresh. Use anonymous authentication for the GitHub raw URLs. The queries pass the file name as `RelativePath` against a fixed base URL, which keeps them refreshable in the Service.
