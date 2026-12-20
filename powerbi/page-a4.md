# Page A4: gold vs salaries

Four HTML blocks and one slicer. The scatter is SVG drawn by a DAX measure. Before you start, the model must be set up as in `README.md`; the `HighlightCity` table comes from `measures.tmdl`.

Positions are in pixels on a 1440 × 810 canvas, given as x, y, width, height (**Format > General > Properties**).

```
 0                                                                                     1440
 ┌──────────────────────────────────────────────────────────────────────────────────────┐ 0
 │ Header: eyebrow, title                                         [Gold pill] [Updated] │
 ├──────────────┐                                                                       │ 104
 │ [City ▾]     │                                                                       │
 ├──────────────┴──────────────────────────────────────────────┬────────────────────────┤ 168
 │ Scatter: x = price in gold, y = price in salaries           │ One apartment, four    │
 │                                                              │ prices (highlighted)   │
 │                                                              │                        │
 ├──────────────────────────────────────────────────────────────┴────────────────────────┤ 762
 │ Dot legend · confidence legend · BNR attribution · Sources & methodology             │
 └──────────────────────────────────────────────────────────────────────────────────────┘ 810
```

## 1. Page

1. **New page**, rename it `Gold vs salaries`.
2. **Canvas settings:** Custom, 1440 × 810, vertical alignment Top.

## 2. Highlight slicer

At x 24, y 104, w 240, h 56.

- **Field:** `HighlightCity[city]`.
- **Slicer settings:** style Dropdown, Single select on.
- **Header:** on, text "Highlight". Background off.
- Select **Skopje** before saving.
- **View > Sync slicers:** sync it with the highlight slicer on page A3.

## 3. HTML blocks

Use the HTML Content settings from `page-a.md`, section 3. No interactions need editing.

| Visual | Measure | x | y | w | h |
|---|---|---|---|---|---|
| Header | `HTML header A4` | 24 | 16 | 1392 | 80 |
| Scatter | `HTML A4 scatter` | 24 | 168 | 952 | 578 |
| Four prices | `HTML A4 four prices` | 992 | 168 | 424 | 578 |
| Footer | `HTML footer A4` | 24 | 762 | 1392 | 32 |

## 4. What each block shows

### Scatter

- **Dots:** one per city with both values, each the latest quarter, base-year average = 100.
  - x is price in gold; y is price in salaries, using the latest quarter whose year has a wage.
  - Each label shows the city and both values. A label moves to the left of its dot when it would leave the plot, run into a close dot on its right, or cross the vertical 100 line. A dot within 10 px of the horizontal 100 line gets its label moved above or below, off the line (Zagreb, 99).
- **Reference lines:** dashed lines at 100 on both axes.
- **Shaded quadrant:** below y = 100 and left of x = 100, labelled "cheaper in gold and for locals". The area above y = 100 is labelled "cheaper in gold, dearer for locals". Both labels sit on a panel-coloured box (#FFFDF8, 85% opacity) so gridlines don't run through them.
- **Highlighted city:** a larger gold dot.
- **Note under the chart:**
  - Base years other than 2010 are flagged with an asterisk on the label and listed: Sarajevo gold 2015, salaries 2016; Podgorica salaries 2012; Pristina 2018.
  - Cities not shown are listed with the reason: Bucharest under review, Tirana no source.

### Four prices

The highlighted city's 70 m² apartment:
- € per m², 70 m² in EUR and kg of gold, each at the latest quarter with a € level;
- months of average and of minimum net salary, at the latest quarter whose year has that wage;
- rank in gold and rank in salaries, where 1 is the largest fall against the base year, with the index value;
- the confidence badge for price in gold.

What replaces the € rows when a city has no € level:

| City type | Shown instead of the € rows | Ranks |
|---|---|---|
| Index-only (Skopje, Athens, Pristina) | "no official level with a matching basis" | still shown |
| Bucharest | "under review" | none |
| Tirana | "no source" | none |

The minimum-wage row reads "no national minimum wage" for Sarajevo and Pristina, and "net minimum wage pending" where the net tax rows are missing (Podgorica).

### Footer

- the dot legend, the asterisk note and the confidence legend;
- "All values in EUR";
- the BNR attribution;
- the repo link.

## 5. Expected values

Data of 2026-12-20; 2026 wages are the average of the last 12 published months.

**Scatter** (price in gold · price in salaries, latest quarter):

| City | Gold | Salaries | Quadrant |
|---|---|---|---|
| Athens | 30 | 107 | cheaper in gold, dearer for locals |
| Pristina* | 40 | 83 | cheaper in both |
| Ljubljana | 43 | 104 | cheaper in gold, dearer for locals |
| Belgrade | 48 | 67 | cheaper in both |
| Zagreb | 50 | 100 | cheaper in both, just (99.9, drawn just below the line) |
| Skopje | 53 | 92 | cheaper in both |
| Podgorica* | 56 | 92 | cheaper in both |
| Sarajevo* | 73 | 117 | cheaper in gold, dearer for locals |
| Sofia | 74 | 63 | cheaper in both |

**Four prices**, for each city as the highlight:

| City | € per m² | 70 m² | Kg of gold | Months avg | Months min | Rank gold / salaries (of 9) |
|---|---|---|---|---|---|---|
| Skopje | index only | | | | | 6 / 4 |
| Belgrade | €2,956 (2026 Q2) | €206,886 | 1.66 | 205 | 376 | 4 / 2 |
| Sofia | €2,489 (2026 Q2) | €174,239 | 1.40 | 133 (2025 Q4) | 376 (2025 Q4) | 9 / 1 |
| Zagreb | €3,518 (2026 Q2) | €246,260 | 1.97 | 161 | 308 | 5 / 6 |
| Ljubljana | €5,633 (2026 Q2) | €394,290 | 3.16 | 235 | 395 | 3 / 7 |
| Athens | index only | | | | | 1 / 8 |
| Sarajevo | €2,213 (2026, annual average) | €154,913 | 1.30 | 178 | no national minimum wage | 8 / 9 |
| Podgorica | €2,530 (2026 Q3) | €177,100 | 1.49 | 148 (2025 Q4) | pending | 7 / 5 |
| Pristina | index only | | | | | 2 / 3 |
| Bucharest | under review | | | | | – |
| Tirana | no source | | | | | – |

The last `EVALUATE` in `dax/measures.dax` returns these numbers.
