# Page 0: Home

> **Replaced by `home.md`** (2026-12-21): version 1.1 is now one long story page plus hidden pages. Kept for the rules it defines (no-scrollbar rule, toggle and group filter settings) and as a record.

The landing page of version 1.1. The 2DATAiL mark and an "Updated" pill at the top left, a headline on the left, the map as the canvas background on the right, and a strip of three live numbers at the bottom. Home always shows **Official data for all capitals**: it has no Data tier toggle and no Group filter, and its measures ignore both. Those start on page 1 (section 6).

Before you start, the model must be set up as in `README.md`, with this version's `dax/measures.tmdl` applied (239 measures) and refreshed.

Positions are in pixels on a 1440 × 810 canvas, given as x, y, width, height (**Format > General > Properties**).

```
 0                                                                                       1440
 ┌────────────────────────────────────────────────────────────────────────────────────────┐ 0
 │ [2D] 2DATAiL  (● Updated 18 Dec 2026)                       Questions · Cities · Sources  │ 28
 │                                                                                         │
 │ 11 BALKAN CAPITALS · 2010 TO TODAY                         ·  ·  map (background)  ·  · │ 196
 │ What does a Balkan                                          ·  ·  ·  ·  ·  ·  ·  ·  ·   │
 │ apartment really cost?                                      ·  ·  ·  ·  ·  ·  ·  ·  ·   │
 │ One 70 m² apartment, priced in gold, …                      ·  ·  ·  ·  ·  ·  ·  ·      │
 │ (Explore the answers →)  or pick a city                     ·  ·  ·  ·  ·               │ 466
 ├─────────────────────────────┬──────────────────────────────┬────────────────────────────┤ 626
 │ 9 of 9                      │ 7.4 → 3.2 kg                  │ +210%                       │
 │ one plain line              │ one plain line                │ one plain line              │
 │ See the answer →            │ See the answer →              │ See the answer →            │ 750
 │ footnote: Official data · gold to … · BNR credit · non-commercial                        │ 784
 └────────────────────────────────────────────────────────────────────────────────────────┘ 810
```

Previews, rendered headless from the measures' real output over the background images:

- `preview/page-0_desktop.png` and `preview/page-0_phone.png`;
- `preview/page-0_desktop_buttons.png` and `preview/page-0_phone_buttons.png`: the same, with the invisible buttons outlined in red dashes.

Run `python powerbi/preview/render_page0.py` to redraw them after a data or measure change. It stops if a style in its mirror is missing from `measures.dax`.

## 1. Page and background

1. **New page** `Home`, first in the page order. Create pages 1–8 too (names in section 6), so the buttons have destinations.
2. **Canvas settings:** Custom, 1440 × 810, vertical alignment Top.
3. **Canvas background:** Image `powerbi/assets/bg_home.png` (2880 × 1620, drawn at 2× for sharpness), **Image fit: Fit**, transparency 0%. **Wallpaper:** #F5F1E8.
4. The map is the background image only: nothing is placed over its right-hand part. The image fades out above the number strip.

The background images come from `scripts/make_map.py` (Natural Earth 1:110m, public domain; no internal borders). It is run by hand when the artwork changes, not in the weekly run, and needs `shapely` and `cairosvg` (in `requirements.txt`; cairosvg also needs the Cairo library on the machine).

## 2. HTML blocks

Five HTML Content visuals, settings as in `page-a.md`, section 3 (title, background, border and shadow **off**, padding **0**). All five measures draw on a transparent background, so the canvas image shows through. Each fixes the size of every block it draws (heights, widths), so the buttons in section 3 sit exactly over the text.

**No scrollbars.** Every HTML block, here and on pages A to A5 and 1 to 8, follows one rule, checked by `build_tmdl.py` (it refuses to write the TMDL otherwise):
- It starts with `[HTML reset]`, which removes the frame page's margin and the visual's own scroll (`#htmlViewer`, `overflow:auto`).
- Its root is exactly the visual: `box-sizing:border-box; height:100vh; overflow:hidden; margin:0`. Padding and borders sit inside that height.
- No animation on the root: the motion runs on an inner element.
- Every text box is sized for Segoe UI, whose glyphs are 1.33 em tall. A box with a tighter line-height gets the extra room at the bottom (the 64 px headline: line-height 1.06, box 144 px for two lines).

`preview/render_page0.py` draws each block inside the visual's own wrapper (`#htmlViewer > #htmlContent > .htmlViewerEntry`, the browser's default body margin left in, the worst case). It fails without writing an image if any element is taller than its box, during the motion or after it. It checks the Home blocks, desktop and phone, the frame header with all nine page questions, plus the frame footer.

| Visual | Measure | x | y | w | h |
|---|---|---|---|---|---|
| Brand | `HTML home brand` | 56 | 24 | 360 | 32 |
| Top links | `HTML home top links` | 1136 | 28 | 248 | 24 |
| Intro | `HTML home intro` | 56 | 188 | 760 | 330 |
| Number strip | `HTML home strip` | 56 | 626 | 1328 | 148 |
| Footnote | `HTML home footnote` | 56 | 784 | 1328 | 18 |

- **Brand:** the 2DATAiL mark (`assets/2datail_mark.svg`, its three shapes as drawn, 28 px tall), the wordmark "2DATA" (#1E3A2F) + "iL" (#A8864A), Segoe UI 18 px bold, and a pill "● Updated 18 Dec 2026" (green dot; the date is the latest gold week, `Home: updated label`; border #D9CCB2, 26 px tall). Everything is centred on y 40, the line of the top-right links. It has no button.
- **Intro:** the eyebrow "11 BALKAN CAPITALS · 2010 TO TODAY" (gold, letter-spaced, centred on y 196), the headline "What does a Balkan / apartment really cost?" (64 px, forest, two lines), the subline, then the pill "Explore the answers →" and the underlined link "or pick a city". The pill and the link are drawn here; the buttons over them do the navigation.
- **Number strip:** a thin line on top and three columns divided by thin vertical lines, with no cards or boxes. Each column has a big number (40 px), one plain line and "See the answer →". The numbers, always Official data for all capitals:
  1. `Home: number 1`: capitals with a price index whose apartment now costs less gold than in their base year, as "9 of 9" (price in gold below 100 after rounding). The line reads "…less gold than in 2010", plus "(later for Sarajevo and Pristina)" naming, from the data, the counted capitals whose series start after 2010 (`Home: later base cities`).
  2. `Home: number 2`: the capital with the biggest drop in kg of gold for 70 m², from its first year with a € level to the latest quarter, as "then → now kg". Ties go to the city first in alphabetical order.
  3. `Home: number 3`: the capital with the biggest rise of its apartment € index since its base year, and whether its net wages rose faster or slower over the same years. It uses page 4's base year, the first with both a price index and a wage, so the two changes are comparable.
- **Footnote:** "Official data, updated weekly", the gold week, the BNR credit ("converted to € per kg") and the non-commercial note. It is there because Home shows numbers derived from BNR's gold price, and BNR's terms ask for the source and any modification to be stated.
- **Motion:** the intro and then the strip fade in on load while growing very slightly (from 98.5% size, anchored top left), in CSS only, off for readers who ask for reduced motion. It doesn't rise from below: content that starts lower than its final place reaches past the bottom of the visual, and the visual shows a scrollbar.

## 3. Invisible buttons

Insert > Buttons > **Blank**, one per hotspot. For each:

- **Style:** fill **off**, border **off**, text **off**, icon **off**, shadow **off** in every state (Default, On hover, On press). It is fully transparent; the HTML below it shows the text.
- **Action:** on, type **Page navigation**, destination as in the table.
- **Tooltip** and **alt text** (Format > General > Alt text): the visible text, e.g. "Explore the answers".
- Keep the buttons **above** the HTML visuals in **View > Selection** (layer order), or the HTML visual takes the click.

| Button | Over | Destination | x | y | w | h |
|---|---|---|---|---|---|---|
| Questions | top link | Gold or apartment (page 1) | 1136 | 28 | 92 | 24 |
| Cities | top link | City profile (page 7) | 1248 | 28 | 60 | 24 |
| Sources | top link | Sources & how to read (page 8) | 1328 | 28 | 56 | 24 |
| Explore the answers | pill | Gold or apartment (page 1) | 56 | 466 | 248 | 48 |
| Pick a city | "or pick a city" | City profile (page 7) | 328 | 466 | 132 | 48 |
| Answer 1 | "See the answer →", column 1 | Gold or apartment (page 1) | 56 | 750 | 140 | 24 |
| Answer 2 | "See the answer →", column 2 | Kilograms of gold (page 2) | 530 | 750 | 140 | 24 |
| Answer 3 | "See the answer →", column 3 | Prices since 2010 (page 4) | 973 | 750 | 140 | 24 |

In Publish to Web a button opens its page with one click; in Desktop, hold **Ctrl** and click. Check the outlines against `preview/page-0_desktop_buttons.png`.

**Tab order** (View > Selection > Tab order): Questions, Cities, Sources, Explore the answers, Pick a city, Answer 1–3. Put the five HTML visuals after them, or hide them from tab order: they carry no actions.

## 4. Phone layout

**View > Mobile layout.**

1. **Canvas background:** Image `powerbi/assets/bg_home_phone_v2.png` (1240 × 1313), **Image fit: Fit**, at the top of the page. It is the phone map with a 56 px ivory band above it, for the brand row (`scripts/make_phone_bg.py`; Power BI can't offset a mobile background). The map then fills y 56 to 381 of the 360 px wide canvas. If your Desktop version has no background settings in Mobile layout, place an Image visual with the same file at 0, 0, 360 × 381 and send it to the back.
2. Place the visuals in this order. Positions are those of the phone preview (360 px wide canvas, 12 px margins); snap them to the nearest grid line.

| # | Visual | x | y | w | h |
|---|---|---|---|---|---|
| 1 | Brand (mark, wordmark, Updated pill) | 12 | 12 | 336 | 32 |
| 2 | Intro (eyebrow, headline, subline, pill and link) | 12 | 368 | 336 | 206 |
| 3 | Number strip (the three numbers, stacked) | 12 | 598 | 336 | 432 |
| 4 | Footnote | 12 | 1042 | 336 | 40 |
| – | Explore the answers (button) | 12 | 530 | 212 | 44 |
| – | Pick a city (button) | 236 | 530 | 112 | 44 |
| – | Answer 1, 2, 3 (buttons) | 12 | 706 / 850 / 994 | 140 | 24 |

The top links are left off the phone. Below 720 px the measures switch by themselves: the headline drops to 28 px, the pill to 212 × 44, the strip stacks its three numbers (32 px) with a line above each, and every block keeps a fixed height so the buttons stay on their text.

## 5. Check

- In DAX query view, run `measures.dax`. The "v1.1 Home" `EVALUATE` returns one row: the counts, the two chosen cities with their values, and the six texts. Compare it with `smoke-test-v1.1.md` (table "v1.1 home"), or paste it into `qa/dax_result.tsv` and run `python qa/check_headlines.py --dax qa/dax_result.tsv`: the texts are compared character by character.
- **Expected (data of 2026-12-20):**
  1. "9 of 9": "capitals: a 70 m² apartment now costs less gold than in 2010 (later for Sarajevo and Pristina)."
  2. "7.4 → 3.2 kg": Ljubljana, the biggest drop in kg of gold for 70 m², 2010 to now (−57%).
  3. "+210%": Sofia, the biggest € price rise since 2010; wages there rose faster (+351%).
- Switch the Data tier toggle to All data on page 1, then go back to Home: the numbers must not change.

## 6. The frame (pages 1–8)

Pages 1–8 share a header, the Data tier toggle, the Group filter and a footer. Home doesn't use them.

| # | Page name |
|---|---|
| 1 | `Gold or apartment` |
| 2 | `Kilograms of gold` |
| 3 | `Years of salary` |
| 4 | `Prices since 2010` |
| 5 | `Last 12 months` |
| 6 | `Groups` |
| 7 | `City profile` |
| 8 | `Sources & how to read` |

Each is 1440 × 810, canvas background #F5F1E8. Build the frame on page 1, then copy its four visuals to pages 2–8 (**Ctrl+C / Ctrl+V** keeps positions; choose **Sync** when asked about the slicers).

| Visual | Type | Content | x | y | w | h |
|---|---|---|---|---|---|---|
| Header | HTML Content | `HTML frame header` | 24 | 16 | 1000 | 80 |
| Data tier toggle | Button slicer | `'Data tier'[Data tier]` | 1048 | 34 | 200 | 36 |
| Group filter | Slicer, dropdown | `Group[Group]` | 1264 | 34 | 152 | 36 |
| Footer | HTML Content | `HTML frame footer` | 24 | 772 | 1392 | 24 |

Content area between them: y 112 to 760.

### Header

- One measure for every page. It reads the page's eyebrow and question from the `Page question` table, and the live answer from that page's `Answer: …` measure.
- On each page, add a **visual-level filter** on the header: `'Page question'[Page]` is the page number (Basic filtering, tick one value).
- HTML Content settings as in `page-a.md`, section 3.

### Data tier toggle

The **Button slicer** visual (Visualizations pane; in older Desktop versions turn it on under **Options > Preview features**).

- **Field:** `'Data tier'[Data tier]`, sorted by its order column (Official, All data).
- **Selection:** Single select **on**, Force selection **on**.
- **Layout:** 1 row, 2 columns, padding 0, spacing 0. **Shape:** pill, rounded corners 18 px. **Border:** #1F3A2E, 1 px. **Values:** Segoe UI 13, centred.
- **States:** default text #1E2B24 on #FFFDF8; selected text #F5F1E8 semibold on #1F3A2E; hover fill #F5F1E8.
- Header, title, background and shadow **off**.
- **Official by default:** select Official before you save and publish. The measures also read Official when nothing is selected.
- No Button slicer in your Desktop: use the classic slicer, **Style: Tile**, single select on, the same colours.

### Group filter

The classic **Slicer** visual: field `Group[Group]` (sorted by `Group order`), Style **Dropdown**, Single select **on**, "Select all" **off**, header off, values Segoe UI 13 #1E2B24 on #FFFDF8, border #E3DCCB with 18 px corners. Select **All capitals** before you save.

### Footer

`HTML frame footer`, with **Allow opening URLs** on (repo link): gold week, selected tier, EUR and BNR credit, non-commercial note, repo link, on one line.

### Sync

**View > Sync slicers.** Tick **Sync** and **Visible** on pages 1–8 only. Home and pages A to A5 stay unticked.

| Slicer | Pages 1–8 | Advanced options: group name |
|---|---|---|
| Data tier toggle | Sync ✓ · Visible ✓ | `tier` |
| Group filter | Sync ✓ · Visible ✓ | `group` |
| City highlight (`HighlightCity[city]`, built on pages 1–7) | Sync ✓ · Visible on 1–7 | `city` |

In **Advanced options**, tick **Sync field changes to other slicers** and **Sync filter changes to other slicers** for each group.
