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
| 5 | `Salaries` | yes |
| 6 | `MinimumWage` | yes |
| 7 | `Inflation` | yes |
| 8 | `Coverage` | yes |
| 9 | `CityConfidence` | yes |
| 10 | `DimCity` (uses Coverage) | yes |
| 11 | `DimDate` | yes |
| 12 | `Sources` (reads `sources.csv`, both tiers; no relationships) | yes |
| 13 | `CityGroups` (reads `city_groups.csv`; no relationships) | yes |
| 14 | `AuditSummary` (reads `audit_summary.csv`, one row: the latest data audit; no relationships) | yes |

`fx.csv` is not read by the model (every value is already in EUR); the pipeline uses it for the conversions and `qa/check_fx.py` checks them.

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
  - `HighlightCity`, a disconnected city list for the city pickers and the section 1 highlight;
  - the version 1.1 tables, all disconnected: `Data tier` (Official / All data toggle), `Group` (from `CityGroups`), `Joins` (EU, NATO and euro-area joins from 2010, for before vs after) `Dumbbell measure` (kg of gold / years of average or minimum net salary, pages 2–3) and `Page question` (each version 1.1 page's eyebrow and question, read by the frame header).

  Click **Refresh** afterwards so the calculated tables fill.
- **Test them:** paste `dax/measures.dax` into DAX query view and run it.
  - Every `EVALUATE` (cities and groups in each tier, joins, Home, the questions, sections 1–6, City profile, Compare, FAQ) has its expected values in `smoke-test-v1.1.md`; paste the results into `qa/dax_result.tsv` and run `python qa/check_headlines.py --dax qa/dax_result.tsv`.
  - For a one-glance check, run `qa/desktop_check.dax`: one table of key values with `FAILED` = 0 in its last row.
- **Change a measure:** edit `dax/measures.dax`, the source of truth, then run `python powerbi/build_tmdl.py` to regenerate `measures.tmdl`. Never edit the generated `.tmdl` by hand.
  - To change the hand-written tables (HighlightCity, Data tier, Group, Joins, Dumbbell measure, Page question), edit `dax/model-tables.tmdl`. It is a fragment that the generator appends, not a script to paste on its own.
  - The generator stops if a variable is named like a DAX function or keyword.

## 4. Version 1.1 charts (`deneb/`)

Vega-Lite specs for the Deneb visual (free, from AppSource). In each Deneb visual, add the fields named in the spec's `description` (the row column, then the measures the spec reads, by their exact names), open **Edit**, choose Vega-Lite, and paste the file. The data stays the measures' output: a spec only draws it.

| Spec | Page | Rows | Draws |
|---|---|---|---|
| `lines-gold-or-apartment.json` | 1 | `DimDate[QuarterStart]` | apartment € index (forest) vs gold € index (gold), shaded gap, values and quarter at both line ends: the group median, or the highlighted capital |
| `dumbbell.json` | Home section 2 (and 3) | `DimCity[city]` | base year vs latest, unit from the `Dumbbell measure` slicer; hollow dots = All data, diamonds = second source |
| `lines-prices-since-2010.json` | 4 | `DimDate[QuarterStart]` | apartments (forest), net wages (steel blue), consumer prices (dashed) |
| `diverging-bars.json` | 5 | `DimCity[city]` | 12-month change in euros, gold and salaries; hollow bars = All data |

Colours: gold #B08D57 for gold, forest #1F3A2E for apartments, steel blue #3D6A8A for salaries, muted #5E6B62 for medians and consumer prices. Tooltips show the value, source, data tier and confidence. Per-city specs filter on `[In selected group] = 1`, so add that measure to their fields.

## 5. Pages

Each guide gives positions on the page canvas, visual by visual. The v1 pages A, A3, A4 and A5 and their guides were retired on 2026-12-23 (their sources-and-licences blocks live on as the Sources and licences page, in `home.md` section 12).

### HTML Content visual settings (every HTML block)

Install **HTML Content** (Daniel Marsh-Patrick) from AppSource: **Visualizations > Get more visuals**. It is certified, so it renders under Publish to Web.

1. Add the measure to the **Values** well. Nothing else goes in the visual.
2. **Format > General:** title **off**, background **off** (the measures draw their own panels), visual border **off**, shadow **off**, padding **0**.
3. **Format > Visual > Content formatting:** font family **Segoe UI**, **Show raw HTML** off.
4. **Blocks with links** (footer, FAQ, About, Sources, How we calculate): turn on **Allow opening URLs** under Hyperlinks.
5. **Card height:** each block's root is `height:100vh` with `box-sizing:border-box`, `overflow:hidden` and no margin, and every measure starts with `[HTML reset]`, so the card fills its visual exactly and never shows a scrollbar. Keep padding at **0** and the title off: either one shrinks the frame, and the card with it. `build_tmdl.py` checks the rule; see `page-0.md`, section 2.

### Guides

- `home.md`: version 1.1, one long story page (first screen, questions, section 1, placeholders for sections 2–6, footer) and six hidden pages: positions, buttons, interactions, sync, page view (Fit to width). Previews in `preview/home_*.png` (`python powerbi/preview/render_home.py`).
- `city-profile.md`: City profile, How we calculate, About this project. `faq.md`: Questions & answers (accordion, live numbers). `compare.md`: Compare all capitals (chart of every capital, sortable table; launch switch `Show compare page`). Previews by `python powerbi/preview/render_hidden.py`.
- `page-0.md`, `page-1.md`: the earlier multi-page layout of version 1.1, replaced by `home.md`. `page-0.md` still holds the no-scrollbar rule (section 2) and the toggle and group filter settings (section 5).

## 6. Theme (`theme/`)

**View > Themes > Browse for themes**: `theme-light.json` or `theme-dark.json`. Both use Segoe UI everywhere.

## Service

Publish, then set a weekly scheduled refresh. Use anonymous authentication for the GitHub raw URLs. The queries pass the file name as `RelativePath` against a fixed base URL, which keeps them refreshable in the Service.

## Publish to Web

Live report: https://app.powerbi.com/view?r=eyJrIjoiNzRkNWE0YTAtOGJjMy00ZDg5LWI4YjEtMDhhZjI3MzlmMWMxIiwidCI6IjEzMjViNTdhLTFjZmItNGFhZC04YTZkLTNkYmRiNWJjYjQyZCIsImMiOjl9

Embed code (from the Service: **File > Embed report > Publish to web**):

```html
<iframe title="balkan-gold" width="600" height="373.5" src="https://app.powerbi.com/view?r=eyJrIjoiNzRkNWE0YTAtOGJjMy00ZDg5LWI4YjEtMDhhZjI3MzlmMWMxIiwidCI6IjEzMjViNTdhLTFjZmItNGFhZC04YTZkLTNkYmRiNWJjYjQyZCIsImMiOjl9" frameborder="0" allowFullScreen="true"></iframe>
```

The embed code belongs to the report in **My workspace**. Republishing from Desktop with **Replace** keeps the link; deleting or re-creating the report (or deleting its embed code under **Settings > Manage embed codes**) breaks it, and every place that uses the link would need the new one.
