# Compare all capitals: build guide (v1.1)

A hidden page with every capital at once: the price in gold of each since its base year (a chart) and the key numbers side by side (a table readers can sort). It opens from the footer's "Compare all capitals" on Home (not from the top links). Every measure is in `dax/measures.dax` (folder "v1.1 Compare"); paste `dax/measures.tmdl` once and all of them exist. Previews: `preview/compare_official.png` (Official, Skopje chosen) and `preview/compare_all-data_bucharest.png` (All data, Bucharest chosen), drawn by `preview/render_hidden.py`. The render fails if any block is taller than its visual or cuts a line, for every capital chosen (and none) in both tiers, or if the chart draws outside its visual.

**Launch switch:** `[Show compare page]` (TRUE now). If Compare isn't verified by 24 Dec evening, set it to FALSE: see section 6.

## 1. Page

- **Name:** `Compare all capitals` (the buttons' destination measure uses this name), hidden.
- **Canvas:** Custom **1440 × 1260**, vertical alignment Top, background #F5F1E8.
- **Page view: Fit to width.** The chart and the 11-row table don't fit in 900 px at a readable size, so this page is taller than the other hidden pages and scrolls, as Home does (View > Page view > Fit to width, with the page open, then save).

| Visual | Type | Content | x | y | w | h |
|---|---|---|---|---|---|---|
| Back | Blank button | "← Back to the story", Page navigation → Home | 24 | 16 | 200 | 32 |
| Data tier toggle | Button slicer | `'Data tier'[Data tier]`, synced with Home | 1184 | 24 | 200 | 36 |
| Page header | HTML Content | `HTML page compare` | 56 | 64 | 1328 | 80 |
| Answer | HTML Content | `HTML compare answer` | 56 | 160 | 960 | 80 |
| Showing | HTML Content | `HTML compare showing` | 1040 | 184 | 344 | 32 |
| City picker | Button slicer | `HighlightCity[city]` | 56 | 256 | 1328 | 40 |
| Chart header | HTML Content | `HTML compare chart header` | 56 | 320 | 1328 | 48 |
| Chart | Deneb | `deneb/lines-compare.json` | 56 | 372 | 1328 | 360 |
| Table | Table (native), with its own title | section 4 | 56 | 747 | 1328 | 425 |
| Table note | HTML Content | `HTML compare table note` | 56 | 1184 | 1328 | 44 |

HTML Content settings as everywhere else (`README.md`, HTML Content visual settings). No group filter on this page: every count, median and 12-month window is the one all capitals share.

## 2. Controls

- **Data tier toggle:** copy Home's toggle (Ctrl+C, Ctrl+V on this page, choose **Sync**). Check **View > Sync slicers**: Home, City profile and this page ticked, same group.
- **City picker:** Button slicer on `HighlightCity[city]`, exactly as on City profile (`city-profile.md` section 1): Single select and **Force selection** on, 1 row × 11 columns, pills 18 px, Segoe UI 13 semibold, selected #FFFDF8 on #1E3A2F, others #1E3A2F on #FFFDF8 with a 1 px #D9CFBC border, header off. Select **Skopje** before you save. **Not synced** with City profile: each page opens on its own default, and a pick here changes only this page.
  - **Why Skopje by default:** it is first in city order (Force selection lands on it anyway), it is where the project started, and its price in gold (−47%) sits near the median of the capitals (−51%), so the gold line shows a typical path rather than an extreme. A median line would need a "Median" choice that `HighlightCity` doesn't have.
- **Edit interactions:** leave the defaults (Filter). The picker filters only through `HighlightCity`, which the chart's highlight, the chart legend and the table's row colour read; no table depends on it, so no row disappears.

## 3. Chart (Deneb)

- **Fields (Values):** `DimCity[city]`, `DimDate[QuarterStart]` (the plain column, not the date hierarchy), `Compare chart: price in gold`, `Compare chart: highlight`, `Compare chart: estimate`, `Compare chart: label`, `Compare chart: base label`, `Index source label`, `Confidence`. The spec's `description` lists the same.
- **Deneb settings:** Vega-Lite, paste `deneb/lines-compare.json`, **cross-filtering off**, tooltips on. Title, background, border off.
- **What it draws:** one line per capital with a price history, the base-year average = 100 (dashed gold rule). The capital chosen in the picker is a 3 px gold line with a dot and an end label ("Skopje −47%") on a halo in the page ground, so it stays readable where it crosses a line or the 100 rule; the others are thin grey lines. Dashed lines are estimates (All data: Tirana's Bank of Albania survey index). Tooltip: capital, quarter, price in gold, change since the base year, base ("2010 average = 100"; "· estimate (All data)" for an estimate), source and confidence.
- **Chart header (HTML above it):** "Apartment price in gold, 2010 average = 100 (later for Sarajevo and Pristina)", then "Gold line: Skopje. Grey lines: the other capitals. Below 100: the apartment costs less gold than in its base year." With All data it adds "Dashed: estimate (All data)."; a capital with no line in the tier reads "Tirana has no price history in Official data; grey lines: the other capitals."
- **Alt text:** "Line chart: price in gold for every capital since its base year, base-year average = 100; the chosen capital in gold."

## 4. Table (native)

**Fields (Columns), in this order, renamed in the well (double-click):**

| Field | Shown as | Width | Align | Format (from the measure) | Font colour (fx > Field value) |
|---|---|---|---|---|---|
| `DimCity[city]` | Capital | 182 | left | | — |
| `Compare table: kg then` | Kg of gold, then | 124 | right | 0.0 | `Compare table: kg colour` |
| `Compare table: kg now` | Kg of gold, now | 124 | right | 0.0 | `Compare table: kg colour` |
| `Compare table: years then` | Years of salary, then | 140 | right | 0.0 | `Compare table: years colour` |
| `Compare table: years now` | Years of salary, now | 140 | right | 0.0 | `Compare table: years colour` |
| `Compare table: 12 months in €` | Last 12 months, € | 140 | right | +0%;−0%;0% | `Compare table: 12 months colour` |
| `Compare table: 12 months in gold` | Last 12 months, gold | 140 | right | +0%;−0%;0% | `Compare table: 12 months colour` |
| `Compare table: in gold since base year` | In gold since base year | 196 | right | +0%;−0%;0% | `Compare table: gold colour` |
| `Compare table: confidence` | Confidence | 132 | left | | `Compare table: confidence colour` |

The widths add up to 1318 px. Turn off **Column headers > Auto-size column width**, then drag each column to its width (or set it under **Specific column** if your Desktop version shows a width there).

**Format:**
- **Style presets:** None. **Grid:** horizontal gridlines on, #EFE9DC, 1 px; vertical gridlines off; border: column header bottom #D9CFBC 1 px; row padding 6.
- **Values:** Segoe UI 13, text #1E2B24, background #FFFDF8, alternate background #FFFDF8 (no banding), text wrap off.
- **Column headers:** Segoe UI Semibold 12, #5E6B62, background #FFFDF8, **text wrap on**, alignment as in the table above (Specific column > Alignment, per column, header and values).
- **Cell elements:** for each column, **Font colour** fx > Format style **Field value**, the measure in the table above. For every column, **Background colour** fx > Field value `Compare table: row background` (the chosen capital's row in #F3EADB, the rest #FFFDF8).
- **Title:** on, text "Every capital in numbers", Segoe UI Semibold 14, #1F3A2E; subtitle off; Spacing > space above plot area 2. (This replaces the separate HTML header visual, so the title moves with the table.)
- **Totals:** off. **Visual header:** off, including the **Filter** button (Visual header > Filter restatement off), so readers see no filter icon on the table. **Tooltips:** off. Background, border, shadow off.
- **Sorting:** default by Capital in city order (`DimCity[city]` is sorted by `city_sort`). Readers click a column header to sort; this works under Publish to web.
- **Alt text:** "Table: kilograms of gold, years of salary, the last 12 months and the change in gold since the base year, for every capital."

**What the cells show:**
- A missing value reads "—" in light grey (#A3ACA5), never an empty cell: the measures return the number or "—". Estimates (All data) are in the estimate colour #9A7B45.
- "Then" is each capital's first year with a € level (2010 unless the note names another); for years of salary, the first year with a wage as well. The note under the table lists them, live.
- Last 12 months: the window all capitals share (Q2 2025 → Q2 2026), as section 5 on Home; with All data, estimates over their own period.
- In gold since base year: the rounded price in gold minus 100, as on Home (53.1 reads −47%).
- Confidence: the capital's headline rating (price in gold), as on City profile.

**If the "—" columns misbehave in Desktop** (sorting as text, or the number formats not applied): replace each `Compare table: …` field with its plain twin, which leaves the cell empty instead of "—": `Kg of gold per 70 m² (base year)`, `Kg of gold per 70 m² (latest)`, `Years of average net salary per 70 m² (base year)`, `Years of average net salary per 70 m² (latest)`, `S5: € change`, `S5: gold change`, `Confidence`, and for "In gold since base year" keep the measure (blank only for Tirana in Official). Tell me what you saw and I'll adjust.

## 5. Expected values

Data of 2026-12-20, Skopje chosen. The full set (both tiers, every capital) is in `smoke-test-v1.1.md`, tables "v1.1 compare" and "v1.1 compare cities".

| View | Answer | Showing |
|---|---|---|
| Official | All 10 capitals got cheaper in gold since their base year; Bucharest most (−77%), Sofia least (−26%). | Showing: Official data · not shown: Tirana (no source) |
| All data | All 11 capitals got cheaper in gold since their base year; Bucharest most (−77%), Tirana (estimate) least (−6%). | Showing: All data (estimates marked) · all 11 capitals |

Official table:

| Capital | Kg then | Kg now | Years then | Years now | 12 m € | 12 m gold | In gold | Confidence |
|---|---|---|---|---|---|---|---|---|
| Skopje | — | — | — | — | +13% | −15% | −47% | Low |
| Belgrade | 3.4 | 1.7 | 25.6 | 17.1 | +6% | −21% | −52% | Medium |
| Sofia | 1.9 | 1.4 | 17.5 | 11.1 | +13% | −16% | −26% | Medium |
| Zagreb | 4.0 | 2.0 | 13.4 | 13.4 | +19% | −11% | −50% | Medium |
| Ljubljana | 7.4 | 3.2 | 18.9 | 19.6 | +6% | −21% | −57% | High |
| Bucharest | — | — | — | — | +9% | −18% | −77% | High |
| Athens | — | — | — | — | +5% | −22% | −70% | Medium |
| Tirana | — | — | — | — | — | — | — | — |
| Sarajevo | 1.8 | 1.3 | 13.1 | 14.9 | +21% | −9% | −27% | Low |
| Podgorica | 2.7 | 1.5 | 13.4 | 12.3 | +19% | −11% | −44% | Medium |
| Pristina | — | — | — | — | +4% | −22% | −60% | Medium |

With All data, Skopje, Bucharest, Athens, Tirana and Pristina gain kilograms and years in the estimate colour (Skopje 2.6 → 1.4 kg, Tirana 2.0 → 1.3 kg), and Tirana's 12-month and in-gold cells (+9%, −19%, −6%) are estimates too.

## 6. Switching the page off

Set `[Show compare page]` to `FALSE ()` in `measures.dax`, regenerate the TMDL and apply it. Then:
- Home's top links don't change (Questions · Cities · Sources). The footer's Explore column shows City profile, an empty line, then Questions & answers, in their usual places.
- **If `[Show compare page]` = FALSE, delete the footer button "Compare all capitals" (700, 6458).** It has a fixed destination (the fx destination isn't available in this Desktop), so it would still open the hidden page from the empty footer line. Then hide or delete the page.

## 7. Check

- `qa/desktop_check.dax` has rows "Compare Official · …", "Compare All data · …" and "Compare table …"; FAILED must read 0.
- `measures.dax`'s "v1.1 compare" and "v1.1 compare cities" `EVALUATE`s return the page's texts and every cell; paste them into `qa/dax_result.tsv` and run `python qa/check_headlines.py --dax qa/dax_result.tsv` ("—" counts as a blank).
- On the page: pick Bucharest (gold line, end label "Bucharest −77%", its table row tinted), switch to All data (Tirana appears dashed, the answer names it as an estimate), click "In gold since base year" to sort.
