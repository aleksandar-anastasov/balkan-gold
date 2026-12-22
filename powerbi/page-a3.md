# Page A3: index since 2010

Five HTML blocks and two slicers. The chart is SVG drawn by a DAX measure, so you don't need Deneb or a native chart. Before you start, the model must be set up as in `README.md`.

Positions are in pixels on a 1440 × 810 canvas, given as x, y, width, height (**Format > General > Properties**).

```
 0                                                                                     1440
 ┌──────────────────────────────────────────────────────────────────────────────────────┐ 0
 │ Header: eyebrow, title                                         [Gold pill] [Updated] │
 ├──────────────┬───────────────────────────────────────────────┬──────────────────────┤ 104
 │ [City ▾]     │              [In gold|In salaries|In EUR]      │                      │
 ├──────────────┴───────────────────────────────────────────────┼──────────────────────┤ 168
 │ Chart: one line per city, highlighted city in gold           │ Change since base    │
 │                                                               │ year: 11 cities      │
 ├───────────────────────────────────────────────────────────────┴──────────────────────┤ 762
 │ Line legend · BNR attribution · Sources & methodology                                │
 └──────────────────────────────────────────────────────────────────────────────────────┘ 810
```

## 1. Model objects

`measures.tmdl` creates both tables this page needs:

- **`HighlightCity`:** a calculated copy of the city list with no relationship. Its slicer picks the gold line without filtering the grey ones.
- **`Index view`:** a field parameter: In gold (0), In salaries (1), In EUR (2). The HTML measures read its order column.

After applying the script, click **Refresh** so both calculated tables fill.

## 2. Page

1. **New page**, rename it `Index since 2010`.
2. **Format page > Canvas settings:** Custom, 1440 × 810, vertical alignment Top. The page background comes from `theme-light.json`.

## 3. Slicers

### Highlight slicer

At x 24, y 104, w 240, h 56.

- **Field:** `HighlightCity[city]`. It is sorted by `city_sort` through the TMDL.
- **Slicer settings:** style Dropdown, Single select on.
- **Header:** on, text "Highlight". Background off.
- Select **Skopje** before saving. With nothing selected, the measures also fall back to Skopje.
- **View > Sync slicers:** sync it with the highlight slicer on page A4, so the choice carries across both pages.

### View slicer

At x 664, y 112, w 360, h 40.

- **Field:** `'Index view'[Index view]`.
- **Slicer settings:** style Tile, or the Button slicer with 3 columns. Single select on.
- **Header:** off.
- Selected tile: fill #1F3A2E, text #F5F1E8. Other tiles: fill #FFFDF8, text #1E2B24, border #B08D57.
- Select **In gold** before saving.

## 4. HTML blocks

Use the **HTML Content** visual with the settings from `page-a.md`, section 3:

- measure in **Values**;
- title, background, border and shadow off;
- padding 0, Segoe UI;
- **Allow opening URLs** on the footer only.

No interactions need editing: the measures read the two slicer tables themselves and ignore any other city filter.

| Visual | Measure | x | y | w | h |
|---|---|---|---|---|---|
| Header | `HTML header A3` | 24 | 16 | 1392 | 80 |
| Chart | `HTML A3 chart` | 24 | 168 | 1000 | 578 |
| Change panel | `HTML A3 change panel` | 1040 | 168 | 376 | 578 |
| Footer | `HTML footer A3` | 24 | 762 | 1392 | 32 |

## 5. What each block shows

### Chart

- **Lines:**
  - One line per city with an index, from its first quarter.
  - The values depend on the view:
    - *In gold:* price index ÷ gold.
    - *In salaries:* price index ÷ average net wage index.
    - *In EUR:* the price index converted to EUR.
  - Each line is 100 for the average of its own base year (labelled "2010 average = 100"), so a line can start above or below 100: 2010, or Sarajevo 2015/2016 and Pristina 2018, and Podgorica 2012 in salaries.
- **Highlighted city:** thick gold (#B08D57), labelled with its latest value. The other cities are thin grey (#B9BFB8). Hovering a grey line shows the city's name.
- **Axes:**
  - The dashed line marks 100.
  - The y axis is scaled to the data and always includes 100. Steps are 10, 25, 50 or 100, depending on the range.
  - The x axis runs from 2010 to the latest quarter with an index.
- **Cities without a line:** if the highlighted city has none (Tirana, no source), the subtitle gives the reason and only grey lines show.

### Change panel

- Every city's latest value in the selected view, as a change against its base year (e.g. "−47%"), lowest first.
- **Rounding:** the change is the rounded index minus 100, so it always matches the index shown elsewhere (index 56 → −44%). The same rule applies on every page.
- The highlighted city is bold, with its value in gold.
- The base year appears next to the city where it isn't 2010.
- Tirana ("no source") sits at the bottom.
- Bucharest's index is sales of existing flats, quality-adjusted (INS), not asking prices: its tooltip says so.

### Footer

- the line legend;
- "All values in EUR";
- the BNR attribution;
- the repo link.

## 6. Expected values

With Skopje highlighted (latest quarter per city; data of 2026-12-20, 2026 wages = average of the last 12 published months):

| City | In gold | In salaries | In EUR | Base year (gold / salaries / EUR) |
|---|---|---|---|---|
| Bucharest | −77% | −74% (2025 Q4) | −4% | 2010 |
| Athens | −70% | +7% (2025 Q4) | +27% | 2010 |
| Pristina | −60% | −17% (2025 Q4) | +37% | 2018 |
| Ljubljana | −57% | +4% | +80% | 2010 |
| Belgrade | −52% | −33% | +103% | 2010 |
| Zagreb | −50% | 0% | +108% | 2010 |
| Skopje | −47% | −8% | +113% | 2010 |
| Podgorica | −44% | −8% (2025 Q4) | +122% | 2010 / 2012 / 2010 |
| Sarajevo | −27% | +17% | +159% | 2015 / 2016 / 2015 |
| Sofia | −26% | −37% (2025 Q4) | +210% | 2010 |
| Tirana | no source | no source | no source | |

The chart's gold line for Skopje ends at **53** (2026 Q3) in the gold view, 92 in salaries and 213 in EUR. The last `EVALUATE` in `dax/measures.dax` returns the same values as index numbers.
