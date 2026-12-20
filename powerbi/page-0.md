# Page 0: Home

The landing page of version 1.1 (`docs/storyboard-v1.1.md`). One focal point, the hero, answers question 1. Three cards answer questions 2, 3 and 5 in one number each, and six buttons lead to the question pages. All text comes from HTML measures. The only motion is CSS (fade-up, a bar that grows), switched off for readers who ask for reduced motion.

Before you start, the model must be set up as in `README.md`, with this version's `dax/measures.tmdl` applied (213 measures plus the `Page question` table) and refreshed.

Positions are in pixels on a 1440 × 810 canvas, given as x, y, width, height (**Format > General > Properties**).

```
 0                                                                                       1440
 ┌────────────────────────────────────────────────────────────────────────────────────────┐ 0
 │ Frame header: eyebrow · title · one line                     [Official|All data] [Group▾]│
 ├────────────────────────────────────────────────────────────────────────────────────────┤ 112
 │ HERO (forest): question 1 · big live sentence · subline           70 m² in gold: 100 → 50 │
 ├────────────────────────────┬────────────────────────────┬──────────────────────────────┤ 380
 │ Gold: 3.1 → 1.6 kg          │ Salaries: 15.5 → 14.1 years │ Last 12 months: +10% · −16%   │
 ├────────────────────────────┴────────────────────────────┴──────────────────────────────┤ 624
 │ EXPLORE THE QUESTIONS                                    City profile → · Sources →     │
 │ [1 question] [2 question] [3 question] [4 question] [5 question] [6 question]            │
 ├────────────────────────────────────────────────────────────────────────────────────────┤ 772
 │ Frame footer: updated weekly · tier · EUR, BNR credit, non-commercial · repo link        │
 └────────────────────────────────────────────────────────────────────────────────────────┘ 810
```

Preview, rendered headless from the measures' real output (native visuals drawn as dashed placeholders):

- `preview/page-0_official_all-capitals.png`: Official, All capitals (the default view).
- `preview/page-0_all-data_eu.png`: All data, EU.
- `preview/page-0_phone_official_all-capitals.png`: the phone layout (section 6).

Run `python powerbi/preview/render_page0.py` to redraw them after a data or measure change. It stops if a style in its mirror is missing from `measures.dax`.

## 1. Pages

Create the nine version 1.1 pages first, so the buttons have destinations. All are 1440 × 810 (**Canvas settings:** Custom, vertical alignment Top), canvas background #F5F1E8 at 0% transparency, wallpaper the same.

| # | Page name |
|---|---|
| 0 | `Home` |
| 1 | `Gold or apartment` |
| 2 | `Kilograms of gold` |
| 3 | `Years of salary` |
| 4 | `Prices since 2010` |
| 5 | `Last 12 months` |
| 6 | `Groups` |
| 7 | `City profile` |
| 8 | `Sources & how to read` |

Pages 1–8 can stay empty until their own guides; they need the frame (section 2) only.

## 2. The frame (every version 1.1 page)

Defined once here, and identical on pages 0–8. Build it on Home, then copy the five visuals to the other pages (**Ctrl+C / Ctrl+V** keeps positions). Pasting the slicers asks whether to sync them: choose **Sync**.

| Visual | Type | Content | x | y | w | h |
|---|---|---|---|---|---|---|
| Header | HTML Content | `HTML frame header` | 24 | 16 | 1000 | 80 |
| Data tier toggle | Button slicer | `'Data tier'[Data tier]` | 1048 | 34 | 200 | 36 |
| Group filter | Slicer, dropdown | `Group[Group]` | 1264 | 34 | 152 | 36 |
| Footer | HTML Content | `HTML frame footer` | 24 | 772 | 1392 | 24 |

Content area between them: y 112 to 760.

### Header

- One measure for every page. It reads the page's eyebrow and question from the `Page question` table, and the live answer from that page's `Answer: …` measure (page 0: a one-line tagline).
- On each page, add a **visual-level filter** on the header: `'Page question'[Page]` is the page number (Basic filtering, tick one value). Without the filter it shows the Home text.
- HTML Content settings as in `page-a.md`, section 3 (title, background, border and shadow off, padding 0).

### Data tier toggle

The **Button slicer** visual (Visualizations pane; in older Desktop versions turn it on under **Options > Preview features**).

- **Field:** `'Data tier'[Data tier]`, sorted by its order column (Official, All data).
- **Selection:** Single select **on**, Force selection **on**: one tier is always selected.
- **Layout:** 1 row, 2 columns, padding 0, spacing 0.
- **Shape:** pill, rounded corners 18 px. **Border:** #1F3A2E, 1 px.
- **Values:** Segoe UI 13, centred.
- **States** (callout values / button fill):
  - Default: text #1E2B24, fill #FFFDF8.
  - Selected: text #F5F1E8 semibold, fill #1F3A2E.
  - Hover: fill #F5F1E8.
- Header **off**, title **off**, background **off**, shadow **off**.
- **Official by default:** select Official before you save and publish. Publish to Web opens on the saved selection. The measures also read Official when nothing is selected.
- No Button slicer in your Desktop: use the classic slicer, **Style: Tile**, single select on, the same colours.

### Group filter

The classic **Slicer** visual.

- **Field:** `Group[Group]`, sorted by `Group order` (All capitals, EU, non-EU, NATO, non-NATO, uses the euro, non-euro).
- **Slicer settings:** Style **Dropdown**, Single select **on**, Show "Select all" **off**.
- **Slicer header** off. **Values:** Segoe UI 13, #1E2B24, background #FFFDF8. **Border:** #E3DCCB, rounded corners 18 px (Format > General > Effects > Visual border).
- **All capitals by default:** select it before you save. With nothing selected the measures read All capitals too.

### Footer

`HTML frame footer`, HTML Content settings as in `page-a.md`, section 3, with **Allow opening URLs** on (repo link). It shows the gold week, the selected tier, the EUR and BNR credit, the non-commercial note and the repo link, on one line at 1392 px.

### Sync

**View > Sync slicers.** Select each slicer and tick both **Sync** and **Visible** for pages 0–8 only. Leave pages A to A5 unticked: they show Official data and all capitals, as published.

| Slicer | Pages 0–8 | Advanced options: group name |
|---|---|---|
| Data tier toggle | Sync ✓ · Visible ✓ | `tier` |
| Group filter | Sync ✓ · Visible ✓ | `group` |
| City highlight (`HighlightCity[city]`, built on pages 1–7) | Sync ✓ · Visible on 1–7 only | `city` |

In **Advanced options**, tick **Sync field changes to other slicers** and **Sync filter changes to other slicers** for each group. The city highlight is listed here so that one pick carries across pages 1–7; Home doesn't show it.

## 3. Home: HTML blocks

HTML Content settings as in `page-a.md`, section 3. The measures carry their own `<style>` block (the animation and the phone sizes); the HTML Content visual keeps `@keyframes` and `@media` rules.

| Visual | Measure | x | y | w | h |
|---|---|---|---|---|---|
| Hero | `HTML home hero` | 24 | 112 | 1392 | 248 |
| Card: gold | `HTML home card gold` | 24 | 380 | 448 | 224 |
| Card: salaries | `HTML home card salaries` | 496 | 380 | 448 | 224 |
| Card: last 12 months | `HTML home card 12 months` | 968 | 380 | 448 | 224 |
| Menu label | `HTML home menu label` | 24 | 624 | 900 | 20 |

**What each block shows** (every number follows the Data tier and Group slicers; the measures ignore the city highlight):

- **Hero**, question 1: `Hero headline` ("Gold beat the apartment in all 9 capitals with a price index."), the counting rule being price in gold below 100 after rounding. Then `Hero subline` with the group's median price in gold as a % change and how many of the group's capitals have a price index; under 5 cities it adds "few cities, so read it as a pattern, not a rule". On the right, two bars: base year (100) and the median now.
- **Gold card**, question 2: median kg of gold for 70 m² in each city's first year with a € level, then the latest. The sentence names the first years that aren't 2010.
- **Salaries card**, question 3: median years of average net pay for 70 m², first year with a € level and a wage, then now.
- **Last 12 months card**, question 5: median change of the apartment price over each city's latest 12 months, in € and in gold (the price measured in gold). With All data, cities with only annual points (Bucharest, Tirana) are counted and named as such.
- Each card ends with the count behind its median ("Behind the median: 6 of 11 capitals · Official data"), plus "few cities" under 5.

## 4. Home: buttons

Eight native buttons. Insert > Buttons > **Blank**, then:

| Button | Text | Destination | x | y | w | h |
|---|---|---|---|---|---|---|
| Q1 | `1 · Gold or apartment: which kept its value?` | Gold or apartment | 24 | 656 | 212 | 92 |
| Q2 | `2 · How many kilograms of gold buy 70 m²?` | Kilograms of gold | 260 | 656 | 212 | 92 |
| Q3 | `3 · How many years of salary buy 70 m²?` | Years of salary | 496 | 656 | 212 | 92 |
| Q4 | `4 · Prices since 2010: faster than wages and inflation?` | Prices since 2010 | 732 | 656 | 212 | 92 |
| Q5 | `5 · What changed in the last 12 months?` | Last 12 months | 968 | 656 | 212 | 92 |
| Q6 | `6 · Do EU, NATO and euro capitals differ?` | Groups | 1204 | 656 | 212 | 92 |
| Link | `City profile →` | City profile | 1124 | 622 | 128 | 24 |
| Link | `Sources & how to read →` | Sources & how to read | 1264 | 622 | 152 | 24 |

**Question buttons, styled as cards** (Format > Button > Style, state by state):

- **Text:** on, Segoe UI Semibold 15, #1F3A2E, horizontal alignment left, vertical alignment top, text wrap on, padding 16 top and bottom, 18 left and right.
- **Fill:** #FFFDF8, 0% transparency. **Border:** #E3DCCB, 1 px, rounded corners 12 px. Icon **off**, shadow **off**, glow **off**.
- **On hover:** fill #FFFFFF, border #B08D57 2 px. **On press:** fill #F5F1E8. **Disabled:** not used.
- **Action:** on, type **Page navigation**, destination as in the table. **Tooltip:** "Go to question N".
- **Accessibility:** alt text = the question (Format > General > Alt text), so screen readers read the destination.

**Links:** the same, but no fill and no border in every state, text Segoe UI Semibold 13 #1F3A2E aligned right, hover text #B08D57.

In Publish to Web, a button opens its page with one click. In Desktop, hold **Ctrl** and click.

## 5. Tab order

**View > Selection > Tab order**, top to bottom: header, Data tier toggle, Group filter, hero, the three cards, menu label, Q1–Q6, the two links, footer.

## 6. Phone layout

**View > Mobile layout.** Drag the visuals onto the phone canvas in this order, each across the full width unless noted. Heights are those of the phone preview (360 px wide canvas, 12 px margins and gaps); snap them to the nearest grid line.

| # | Visual | Width | Height |
|---|---|---|---|
| 1 | Header | full | 132 |
| 2 | Data tier toggle, Group filter | side by side (196 + 128) | 36 |
| 3 | Hero | full | 440 |
| 4 | Card: gold | full | 236 |
| 5 | Card: salaries | full | 236 |
| 6 | Card: last 12 months | full | 236 |
| 7 | Menu label | full | 20 |
| 8 | Q1 to Q6, one per row | full | 60 each |
| 9 | City profile, Sources links | side by side (160 + 176) | 24 |
| 10 | Footer | full | 96 |

Below 720 px the measures switch by themselves: the hero stacks its bars under the text and its headline drops to 26 px, the big card numbers to 30 px, and the footer wraps into three lines. On the phone, set the button text to 14 px if a question wraps to three lines.

## 7. Check

- In DAX query view, run `measures.dax`. The two "v1.1 Home" `EVALUATE`s (one row per group, Official and All data) list every number and sentence of the hero and the cards. Compare them with `smoke-test-v1.1.md` (tables "v1.1 home, …"), or paste them into `qa/dax_result.tsv` and run `python qa/check_headlines.py --dax qa/dax_result.tsv`: the sentences are compared character by character.
- In the report, switch the tier and the group on Home, then open page 1: both slicers should show the same selection.
- **Expected (Official, All capitals):** hero "Gold beat the apartment in all 9 capitals with a price index.", median 50; gold card 3.1 → 1.6 kg (6 of 11 capitals); salaries card 15.5 → 14.1 years (6 of 11); last 12 months +10% in €, −16% in gold (9 of 11).
- **Expected (All data, EU):** hero "Gold beat the apartment in all 4 EU capitals with a price index.", median 46; gold card 4.0 → 2.0 kg (5 of 5); salaries 13.5 → 13.4 years (5 of 5); last 12 months +13% in €, −16% in gold (5 of 5, Bucharest on annual points).
