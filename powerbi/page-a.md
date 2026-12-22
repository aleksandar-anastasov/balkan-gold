# Page A: overview

The page has eight HTML blocks (one DAX measure each) and a native line chart switched by two slicers. Before you start, the model must be set up as in `README.md` (queries, relationships, `measures.tmdl`).

Positions are in pixels on a 1440 × 810 canvas, given as x, y, width, height. Set them in **Format > General > Properties** for each visual.

```
 0                                                                                     1440
 ┌──────────────────────────────────────────────────────────────────────────────────────┐ 0
 │ Header: eyebrow, title                                         [Gold pill] [Updated] │
 ├────────────────────┬────────────────────┬────────────────────┬────────────────────┤ 112
 │ Gold, latest week  │ Skopje in gold     │ Skopje in salaries │ Largest change     │
 ├────────────────────┴───────────┬────────┴────────────────────┴────────────────────┤ 240
 │ Ranking: 11 cities,            │ [City ▾]                    [In gold|In salaries] │
 │ price in gold                  │ Line chart: title, subtitle                       │
 │                                │                                                   │
 ├────────────────────────────────┴───────────────────────────────────────────────────┤ 762
 │ Confidence legend · BNR attribution · Sources & methodology                          │
 └──────────────────────────────────────────────────────────────────────────────────────┘ 810
```

## 1. Page and theme

1. Apply `theme/theme-light.json` (**View > Themes > Browse for themes**).
2. **Format page > Canvas settings**: Type **Custom**, 1440 × 810, vertical alignment **Top**.
3. Rename the page to `Overview`. The page background (#F5F1E8) comes from the theme.

## 2. Field parameter and line-chart titles

1. Open TMDL view, paste `dax/price-view.tmdl` and click **Apply**. Apply `measures.tmdl` first, because this script refers to its measures.
   - It creates the field parameter table `Price view`, plus two measures on it: `Line chart title` and `Line chart subtitle`.
2. Click **Refresh** on the Home ribbon so the calculated table fills.

If TMDL view rejects the script, create the same parameter by hand:

1. **Modeling > New parameter > Fields**, name it `Price view`.
2. Add `Price in gold, 2010 = 100`, then `Price in salaries, 2010 = 100`, and clear **Add slicer to this page**.
3. Replace the table's DAX with:

```dax
Price view = {
    ( "In gold", NAMEOF ( '_Measures'[Price in gold, 2010 = 100] ), 0 ),
    ( "In salaries", NAMEOF ( '_Measures'[Price in salaries, 2010 = 100] ), 1 )
}
```

4. Copy the two title measures from `price-view.tmdl` onto the `Price view` table with **New measure**.

The title measures read `'Price view'[Price view Order]`. 0 is gold and 1 is salaries, so keep that order.

## 3. HTML blocks

### Install the visual

Install **HTML Content** (Daniel Marsh-Patrick) from AppSource: **Visualizations > Get more visuals**. It is certified, so it renders under Publish to Web.

### Settings for every HTML block

1. Add the measure to the **Values** well. Nothing else goes in the visual.
2. **Format > General:**
   - Title **off**.
   - Background **off**: the measures draw their own panels, and the header and footer sit on the page ground.
   - Visual border **off**, shadow **off**, padding **0**.
3. **Format > Visual > Content formatting:** font family **Segoe UI**, **Show raw HTML** off.
4. **Footer only:** turn on **Allow opening URLs** under Hyperlinks, so the repo link opens. Older versions don't have this setting; the text still shows.
5. **Card height:** each block's root is `height:100vh` with `box-sizing:border-box`, `overflow:hidden` and no margin, and every measure starts with `[HTML reset]` (no page margin, no scroll in the visual). So the card fills its visual exactly and never shows a scrollbar. The visual draws inside its own frame, whose scroll container is `100vw × 100vh`; the wrappers around the measure have no height, so a `%` height does nothing. Keep padding at **0** and the title off: either one shrinks the frame, and the card shrinks with it. The rule is checked by `build_tmdl.py`; see `page-0.md`, section 2.
6. **Edit interactions:** none needed. The measures set their own city context (Skopje, or all 11 cities), so the city slicer doesn't move them.

### Positions

| Visual | Measure | x | y | w | h |
|---|---|---|---|---|---|
| Header | `HTML header` | 24 | 16 | 1392 | 80 |
| KPI 1 | `HTML KPI gold` | 24 | 112 | 336 | 112 |
| KPI 2 | `HTML KPI Skopje in gold` | 376 | 112 | 336 | 112 |
| KPI 3 | `HTML KPI Skopje in salaries` | 728 | 112 | 336 | 112 |
| KPI 4 | `HTML KPI largest change` | 1080 | 112 | 336 | 112 |
| Ranking | `HTML ranking` | 24 | 240 | 560 | 506 |
| Footer | `HTML footer` | 24 | 762 | 1392 | 32 |

### What each block shows

- **Header:** eyebrow, title, and two pills. "Gold, latest week" is the last weekly close in `gold.csv`. "Updated weekly" shows `[Gold data as of]`.
- **KPI 1:** the latest weekly close in €/kg, its date, and how many times the 2010 monthly average it is.
- **KPI 2 and 3:** Skopje's latest price in gold and price in salaries against the base year, as a %, with the quarter and a confidence badge. When the salary year is still in progress, KPI 3's quarter carries a `*`, and the footer adds "* 2026 wages: average of the latest 12 published months" (measure `Wage basis note`).
  - Price in salaries uses the latest quarter whose year has a net wage, because annual wages lag prices.
- **KPI 4:** the largest change in the EUR price index, latest quarter vs 2010, among cities whose index starts in 2010.
  - Sarajevo (2015) and Pristina (2018) are left out because their periods are shorter.
  - Bucharest's index starts in 2010 and counts (sales of existing flats, quality-adjusted, INS). Tirana has no source, so no index.
- **Ranking:** all 11 cities by price in gold, lowest first, using each city's latest quarter.
  - The bar track is the base-year average (= 100). A label ("2015 average = 100") shows the base year where it isn't 2010.
  - Tirana reads "no source" and sits at the bottom with no bar and no badge.
- **Footer:**
  - the confidence legend (same badges as the ranking);
  - "All values in EUR";
  - the BNR attribution, which states the conversion as BNR's terms require: "Gold: National Bank of Romania, converted to € per kg";
  - the repo link.

## 4. Right panel: city slicer, view slicer, line chart

### Panel background

**Insert > Shapes > Rectangle**, at x 600, y 240, w 816, h 506.

- Fill #FFFDF8.
- Border on, #E3DCCB, 1 px, rounded corners 8.
- Title off, shadow off.
- **Send to back** (Format > Arrange) so the slicers and chart sit on top of it.

### City slicer

At x 616, y 252, w 240, h 52.

- **Field:** `DimCity[city]`, sorted by `city_sort` per the README.
- **Slicer settings:**
  - Style **Dropdown**.
  - **Single select** on. With single select, one city is always selected.
- **Header:** on, text "City", Segoe UI 10.
- Background off.
- Select **Skopje** before saving. The saved selection is what Publish to Web viewers see first.

### View slicer

At x 1176, y 256, w 224, h 40.

- **Field:** `'Price view'[Price view]`.
- **Slicer settings:**
  - Style **Tile**. In the new slicer this is the **Button slicer**, 2 columns.
  - **Single select** on.
- **Header:** off.
- Selected tile: fill #1F3A2E, text #F5F1E8. Other tile: fill #FFFDF8, text #1E2B24, border #B08D57.
- Select **In gold** before saving.

### Line chart

Insert a native **Line chart** at x 616, y 312, w 784, h 418.

**Fields:**
- **X-axis:** `DimDate[QuarterStart]`. Use the plain column, not the date hierarchy: in the well, click the arrow on the field and choose `QuarterStart`.
- **Y-axis:** `'Price view'[Price view]`, the field parameter.
- **Legend, small multiples, secondary y-axis:** empty.

**Format > Visual:**
- **X-axis:**
  - Type **Continuous**.
  - Range start 2010-01-01, end auto.
  - Title off. Values Segoe UI 10, #5E6B62.
- **Y-axis:**
  - Range start auto, end auto.
  - Title off. Values Segoe UI 10, #5E6B62.
  - Gridlines on, #F5F1E8, 1 px.
- **Lines:** color #1F3A2E, stroke width 2.5 (3 if your version has no half steps), interpolation linear. Markers off.
- **Data labels:** off. **Legend:** off.

**Format > General:**
- **Title:** on.
  - Text: **fx > Field value > `Line chart title`**.
  - Segoe UI 14, bold off, #1F3A2E.
- **Subtitle:** on.
  - Text: **fx > Field value > `Line chart subtitle`**.
  - Segoe UI 11, #5E6B62.
- **Background:** off, because the rectangle is the panel.
- **Tooltips:** default. The tooltip shows the quarter start date and the value.

**Analytics pane > Constant line > Add:**
- Value 100, color #B08D57, style dashed, width 1.
- Data label on: text "Base-year average = 100", position left, color #B08D57.

**What it shows:**
- Each point is one quarter: the apartment price index ÷ gold (or ÷ the net wage index), both in EUR, with the base-year average = 100. A quarter can sit above or below 100 in the base year itself.
- The title gives the base year, which can differ by city and by view: Podgorica salaries 2012, Sarajevo gold 2015 and salaries 2016, Pristina 2018.
- **Blank lines:**
  - Tirana (no source) shows no line, and the subtitle says why.
  - Sofia, Athens, Podgorica and Pristina stop at 2025 Q4 in the salaries view: 2026 wages aren't published yet.

## 5. Check before publishing

1. In DAX query view, run `dax/measures.dax`. The second `EVALUATE` lists the latest values per city.
   - Skopje: price in gold 53.1 (2026 Q3) and price in salaries 91.7.
   - Bucharest: price in gold 22.9 (2026 Q2), price in salaries 25.7. Tirana: blank.
2. Click each city in the slicer:
   - Tirana must show an empty chart with the reason in the subtitle.
   - Sarajevo and Pristina must show their own base year in the title.
3. Run `python qa/check_headlines.py`: it recomputes every number on pages A, A3, A4 and A5 from `data/processed` and compares with the expected values in the guides (or, with `--dax <file>`, with any of the `EVALUATE` results pasted from DAX query view, each with its header row, several in one file if you like: the first is compared for its year, 2025, the third for the latest quarter). `python qa/spot_check_sources.py` compares one price figure and the latest net wage per city with the raw files and the live sources. `python qa/check_fx.py` recomputes every conversion to EUR from the raw exchange rates and compares one rate per currency and year with the central bank.
4. Switch the theme to dark only if you also change the HTML measures: their colors are hard-coded to the light palette.

## 6. Expected values

Data of 2026-12-20 (weekly run of that day; 2026 wages = average of the last 12 published months). `qa/check_headlines.py` recomputes them from `data/processed`.

| KPI | Value | Detail |
|---|---|---|
| Gold, latest week | €109,449 / kg | 18 Dec 2026 close, ×3.7 the 2010 average |
| Skopje, price in gold | −47% | 2026 Q3 vs 2010 average |
| Skopje, price in salaries | −8% | 2026 Q3* vs 2010 average |
| Largest price change since 2010 | +210% Sofia | 2026 Q2 vs 2010 average, 8 cities |

Ranking (price in gold, latest quarter): Bucharest 23, Athens 30, Pristina 40 (2018 average = 100), Ljubljana 43, Belgrade 48, Zagreb 50, Skopje 53, Podgorica 56, Sarajevo 73 (2015 average = 100), Sofia 74, Tirana no source.
