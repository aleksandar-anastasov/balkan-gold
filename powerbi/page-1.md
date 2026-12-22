# Page 1: Gold or apartment?

> **Replaced by `home.md`** (2026-12-21): version 1.1 is now one long story page plus hidden pages. Kept for the rules it defines (no-scrollbar rule, toggle and group filter settings) and as a record.

Question 1 of `docs/storyboard-v1.1.md`: which kept its value better since 2010, gold or a 70 m² apartment? The page shows two lines from the base year to today, the apartment € index and the gold € index (base-year average = 100). The shaded gap between them is the story. By default the lines are the **median of the selected group**. With a capital chosen in the highlight slicer, they are **that capital's** own lines.

Before you start, set up the model as in `README.md`, with this version's `dax/measures.tmdl` applied (239 measures) and refreshed, and build the frame on this page (`page-0.md`, section 5).

Positions are in pixels on a 1440 × 810 canvas, given as x, y, width, height.

```
 0                                                                                       1440
 ┌────────────────────────────────────────────────────────────────────────────────────────┐ 0
 │ QUESTION 1 · GOLD OR APARTMENT                          (Official|All data) (Group ▾)  │ 16
 │ Gold or apartment: which kept its value better since 2010?                              │
 │ live answer                                                                             │
 │                                                          Highlight a capital            │ 120
 │  Apartment € index vs gold € index · …                   (All ▾)                        │
 │  ╭─ Gold 419                                             ALL CAPITALS · OFFICIAL DATA   │ 200
 │ ╱  shaded gap                                            9 of 9                         │
 │╱_______ Apartment 208                                    ───────                        │
 │ ··· 100 ·····························                    50                             │
 │                                                          ───────                        │
 │ live conclusion (bold)                                   How to read.                   │ 672
 │ how-to-read line                                                                        │
 │ footer                                                                                  │ 772
 └────────────────────────────────────────────────────────────────────────────────────────┘ 810
```

Previews, rendered headless from the measures' real output (native slicers drawn as placeholders):

- `preview/page-1_official_all-capitals.png`: Official data, all capitals, no highlight (the median);
- `preview/page-1_all-data_eu.png`: All data, EU, no highlight;
- `preview/page-1_official_skopje.png`: Official data, all capitals, Skopje highlighted.

Run `python powerbi/preview/render_page1.py` to redraw them. Each HTML block is drawn inside the HTML Content visual's own wrapper. The render fails without writing an image if a block is taller than its visual or a one-line text (the header answer) is cut short. The chart is the Deneb spec drawn with Vega-Lite on the rows Deneb receives.

## 1. Page

Page `Gold or apartment`, 1440 × 810, canvas background #F5F1E8. Every visual has its background, border and shadow **off**: the page is ivory, with no boxes.

## 2. Frame

As in `page-0.md`, section 5: the header (visual-level filter `'Page question'[Page]` = 1), the Data tier toggle, the Group filter and the footer, synced across pages 1–8.

| Visual | Type | Content | x | y | w | h |
|---|---|---|---|---|---|---|
| Header | HTML Content | `HTML frame header` | 24 | 16 | 1000 | 80 |
| Data tier toggle | Button slicer | `'Data tier'[Data tier]` | 1048 | 34 | 200 | 36 |
| Group filter | Slicer, dropdown | `Group[Group]` | 1264 | 34 | 152 | 36 |
| Footer | HTML Content | `HTML frame footer` | 24 | 772 | 1392 | 24 |

The header's live answer is `Answer: gold or apartment`. It fits on one line in every view: the render fails if the answer is cut.

## 3. Content

| Visual | Type | Content | x | y | w | h |
|---|---|---|---|---|---|---|
| Chart | Deneb | `deneb/lines-gold-or-apartment.json` | 24 | 120 | 1000 | 544 |
| Conclusion | HTML Content | `HTML page 1 conclusion` | 24 | 672 | 1000 | 88 |
| City highlight | Slicer, dropdown | `HighlightCity[city]` | 1064 | 120 | 352 | 64 |
| Side panel | HTML Content | `HTML page 1 panel` | 1064 | 200 | 352 | 560 |

### Chart (Deneb)

1. Insert **Deneb** (AppSource, free). Title, background, border and shadow **off**, padding 0.
2. **Fields**, in this order: `DimDate[QuarterStart]` (**Show items with no data** off), then the measures `P1 chart: apartment`, `P1 chart: gold`, `P1 chart: series`, `P1 chart: title`, `P1 chart: source`, `P1 chart: confidence`, `Data tier label`.
3. **Edit** > Vega-Lite > paste `deneb/lines-gold-or-apartment.json` > **Apply**.

What it draws:
- The apartment line in forest #1F3A2E and the gold line in gold #B08D57. The band between them is shaded in light gold.
- A dotted rule at 100.
- At the last quarter, a dot and a label on each line ("Gold 419", "Apartment 208"). The right padding leaves room for them.
- A small title above the plot naming what is drawn: "… · Median of 9 capitals · 2010 average = 100" or "… · Skopje · 2010 average = 100".
- The tooltip on each line gives the quarter, the value, the source, the data tier and the confidence.

Which lines:
- **No capital highlighted:** `P1 chart: apartment` is `Apartment € index, group median`, the median of the group's capitals' € indices, each on its own base year (Sarajevo and Pristina join from their later base years). The line stops at `Page 1 median last quarter`, the last quarter every indexed capital of the group has reached, so its end is a median of all of them. `P1 chart: gold` is the gold € index on 2010 over the same quarters.
- **A capital highlighted:** both lines are on that capital's base year and end at its latest quarter. A capital without an index (Tirana; Bucharest, under review) draws no lines, and the conclusion says why.
- **Data tier:** the lines are price indices, and All data adds no index, so they're the same in both tiers. The tier changes the header answer and the footer, and the tooltip shows it.

### Conclusion (HTML)

`HTML page 1 conclusion`, under the chart, transparent:
- `P1: conclusion` (16 px, semibold, at most two lines), for example "From 2010 to Q2 2026, the median apartment price of the 9 capitals with a price index rose 108% in euros, and gold rose 319%. Gold rose faster: the gap between the lines is how much." Highlighted: "From 2010 to Q3 2026, apartment prices in Skopje rose 113% in euros and gold rose 301%: a 70 m² apartment now costs 47% less gold."
- `How to read: gold or apartment` (12 px, muted, at most two lines). It names, from the data, the capitals in the median whose index starts later (`P1: later base cities`).

The changes are the rounded index minus 100, as everywhere in the dashboard.

### City highlight (slicer)

The classic **Slicer**, Style **Dropdown**, field `HighlightCity[city]`:
- **Single select on**, **Force selection off**, "Select all" off. Leave it **empty** before you save: empty means the group median.
- Header **on**, title text "Highlight a capital", Segoe UI 12, #5E6B62. Values Segoe UI 13, #1E2B24 on #FFFDF8; border #E3DCCB, 18 px corners. Background off.
- **Sync** (View > Sync slicers): group `city`, Sync and Visible on pages 1–7, as in `page-0.md`, section 5. The other pages use Skopje when it is empty.
- `HighlightCity` has no relationship, so the slicer filters nothing directly; the page 1 measures read it.

### Side panel (HTML)

`HTML page 1 panel`, transparent, thin rules between the parts, no boxes:
1. Eyebrow: the group and the tier ("ALL CAPITALS · OFFICIAL DATA").
2. `Cities cheaper in gold` of `Cities with price in gold` (52 px, forest), for example "9 of 9", with the sentence "capitals with a price index, where a 70 m² apartment now costs less gold than in its base year."
3. `Price in gold (latest), group median`, rounded (52 px, gold), for example "50", with "median price in gold now, base year = 100: the typical apartment costs 50% less gold than then."
4. Only with a capital highlighted: its own price in gold now, its base label and its confidence ("53 price in gold now · 2010 average = 100 · Low confidence").
5. How to read: "Price in gold = the apartment's € index ÷ gold's € index. Below 100, the apartment costs less gold than in its base year."

## 4. Interactions

**Format > Edit interactions:** the Data tier toggle, the Group filter and the city highlight are disconnected tables, read by the measures. Leave the interactions as they are (Filter); they don't filter the visuals directly.

## 5. Check

- In DAX query view, run `measures.dax`. The "v1.1 page 1" `EVALUATE` returns four views: Official · All capitals, All data · EU, Skopje highlighted, Tirana highlighted. Compare with `smoke-test-v1.1.md` (table "v1.1 page 1"), or paste the result into `qa/dax_result.tsv` and run `python qa/check_headlines.py --dax qa/dax_result.tsv`. Texts are compared character by character.
- **Expected (data of 2026-12-20):**

| View | Count | Median | Last quarter | Apartment | Gold |
|---|---|---|---|---|---|
| Official · All capitals | 9 of 9 | 49.7 | Q2 2026 | 208.4 | 419.5 |
| All data · EU | 4 of 4 | 46.3 | Q2 2026 | 194.3 | 419.5 |
| Skopje highlighted | 9 of 9 (the group) | 49.7 | Q3 2026 | 212.7 | 400.5 |
| Tirana highlighted | 9 of 9 | 49.7 | – | – | – |

- On the page:
  - Clear the highlight: the chart title reads "Median of 9 capitals" and the lines end at Q2 2026.
  - Pick Skopje: the chart title reads "Skopje", the panel adds "53 price in gold now", and the conclusion reads "… costs 47% less gold."
  - Pick Tirana: no lines, and the conclusion says Tirana has no apartment price history.
