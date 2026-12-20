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
| 13 | `Sources` (reads `sources.csv`; no relationships) | yes |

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
  - the two tables pages A3 and A4 read: `HighlightCity` (a disconnected city list for the highlight slicer) and the `Index view` field parameter (In gold / In salaries / In EUR).

  Click **Refresh** afterwards so the calculated tables fill.
- **Field parameter:** then paste `dax/price-view.tmdl` and apply it. It adds the `Price view` table (In gold / In salaries) and the two line-chart title measures. This file is hand-written, not generated.
- **Test them:** paste `dax/measures.dax` into DAX query view and run it.
  - The first `EVALUATE` returns one row per city for 2025. Index-only cities (Skopje, Athens, Pristina) should show an index but no € values; Bucharest (under review) and Tirana show none.
  - The second `EVALUATE` lists the latest values that page A uses.
  - The third lists the latest values, levels and ranks that pages A3 and A4 use, with the expected numbers in the comment above it.
- **Change a measure:** edit `dax/measures.dax`, the source of truth, then run `python powerbi/build_tmdl.py` to regenerate `measures.tmdl`. Never edit the generated `.tmdl` by hand.
  - To change the A3/A4 tables, edit `dax/model-tables.tmdl`. It is a fragment that the generator appends, not a script to paste on its own.
  - The generator stops if a variable is named like a DAX function or keyword.

## 4. Pages

Each guide gives positions on the 1440 × 810 canvas, visual by visual.

- `page-a.md`: page A (overview), including the HTML Content settings and the line-chart setup.
- `page-a3.md`: page A3 (index since 2010): the highlight and view slicers, the SVG line chart and the change panel.
- `page-a4.md`: page A4 (gold vs salaries): the SVG scatter and the "one apartment, four prices" panel.
- `page-a5.md`: page A5 (sources & methodology): the sources table and "How to read this dashboard".

## 5. Theme (`theme/`)

**View > Themes > Browse for themes**: `theme-light.json` or `theme-dark.json`. Both use Segoe UI everywhere.

## Service

Publish, then set a weekly scheduled refresh. Use anonymous authentication for the GitHub raw URLs. The queries pass the file name as `RelativePath` against a fixed base URL, which keeps them refreshable in the Service.
