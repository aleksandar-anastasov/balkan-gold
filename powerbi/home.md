# Home: the story page

Version 1.1 is one long page plus six hidden pages. Home holds the first screen, "Start with a question", one section per question (sections 1–6) and the footer. The hidden pages (City profile, Compare all capitals, Questions & answers, Sources and licences, How we calculate, About this project) open from the top links (Questions → FAQ, Cities, Sources) and the footer (all six; Compare all capitals only there). This replaces the pages 1–8 of `page-0.md` and `page-1.md`.

Before you start, the model must be set up as in `README.md`, with this version's `dax/measures.tmdl` applied (351 measures; it also carries the `Page question` table with the shorter question titles) and refreshed.

Positions are x, y, width, height in pixels (**Format > General > Properties**), all in the table of section 2.

Previews (headless Chrome, the measures' real output; native visuals drawn as stand-ins):

- `preview/home_desktop.png`: the whole page, Official data, all capitals, no capital highlighted;
- `preview/home_desktop_buttons.png`: the same, with the invisible buttons outlined in red dashes;
- `preview/home_section1_skopje.png`: section 1 with Skopje clicked in the ranked list;
- `preview/home_section1_all-data_eu.png`: section 1 with All data and the EU group;
- `preview/home_section2_all-data.png`: section 2 with All data (hollow dots and diamonds);
- `preview/home_section3_all-data.png`: section 3 (years of salary) with All data;
- `preview/home_section4_eu.png`: section 4 (prices vs wages) for the EU group;
- `preview/home_section5_all-data.png`: section 5 (last 12 months) with All data (hollow estimate bars);
- `preview/home_questions_all-data.png`: the questions section (y 810 to 1510) with the toggle on All data;
- `preview/home_phone.png`: what a phone shows (section 13).

Side by side with the approved mockups (drawn in Inter), mockup left, preview right: `preview/home_vs_mockup.png` (first screen, `mockup_home_final.png`), `preview/home_vs_mockup_questions_official.png` and `preview/home_vs_mockup_questions_alldata.png` (questions, `mockup_questions_official.png` and `mockup_questions_alldata.png`). Redraw them with `python powerbi/preview/side_by_side.py` after `render_home.py`.

Run `python powerbi/preview/render_home.py` to redraw them. It stops if a mirror's style is missing from `measures.dax`, if any block is taller than its visual, or if a one-line text is cut.

```
 y     0 ┌──────────────────────────────────────────────────────────────┐
         │ [2D] 2DATAiL (● Updated …)               Questions Cities Sources │  first screen
   180   │ eyebrow, headline, subline, (Pick your city →) or scroll down ↓   │  map image on the right
   626   │ 3.1 → 1.6 kg  │ 15.5 → 14.1 years │ +13% € · −16% gold          │  strip (always Official)
   860   │ Start with a question          [Official|All data] [Group ▾]     │  the one toggle and filter
         │ Question 1 … Question 6 (answers follow the controls)            │  band to 1450
  1450   │ Section 1 · Gold or apartment (810)      Showing: Official data · … │
  2260   │ Section 2 · Kilograms of gold (810)      Showing: …              │
  3070   │ Section 3 · Years of salary (810)        Showing: …              │
  3880   │ Section 4 · Prices since 2010 (810)      Showing: Official data · … │
  4690   │ Section 5 · Last 12 months (810)         Showing: …              │
  5500   │ Section 6 · Groups (810)                 Showing: Official data · every group │
  6310   │ Footer: dark forest band (380)                                   │
  6690   └──────────────────────────────────────────────────────────────┘
```

## 1. Page settings

1. Rename the page `Home` and keep it first in the page order.
2. **Canvas settings:** Type Custom, **1440 × 6690**, vertical alignment Top. Microsoft documents no maximum; Desktop is reported to refuse 10000 and above, so 6690 leaves room. When the sections are built, change the height here and move the footer and its buttons.
3. **Canvas background:** colour #F5F1E8, no image. **Wallpaper:** #F5F1E8. The map is not a canvas background any more: an image set to Fit would stretch over the whole tall page.
4. **Page view: Fit to width.** In Desktop, **View > Page view > Fit to width**, with Home open, then save and publish. The setting is saved with the page, and the published report opens with it: the page fills the window's width and scrolls down. With Fit to page, the default, a 6690 px page would shrink to a thin strip. Check after publishing: open the [Publish to web link](https://app.powerbi.com/view?r=eyJrIjoiNzRkNWE0YTAtOGJjMy00ZDg5LWI4YjEtMDhhZjI3MzlmMWMxIiwidCI6IjEzMjViNTdhLTFjZmItNGFhZC04YTZkLTNkYmRiNWJjYjQyZCIsImMiOjl9) and confirm the page scrolls. If it opens at Fit to page, open the report in the Service, choose **Edit > View > Fit to width**, and save.
5. **Map:** Insert > Image, `powerbi/assets/bg_home.png` (position in section 2), scaling **Fit**, alt text "Map of the 11 capitals". In **View > Selection**, send it to the back.

## 2. Every visual and button on Home

Final positions (x, y, w, h), top to bottom. The sections below give each visual's settings; positions are only here. Compared with the previous version (fecacc3): the questions block is 572 tall and carries the one Data tier toggle and Group filter, the per-section copies are gone (each section shows a "Showing" line in their place), the band ends at 1450, and section 1 and everything below it moved down 80 px.

| Visual | Type | Content | x | y | w | h |
|---|---|---|---|---|---|---|
| Map | Image | `assets/bg_home.png`, scaling Fit, at the back (its bottom 53 px sit under the band) | 0 | 0 | 1440 | 863 |
| Band | Rectangle | fill #FBF8F2, no border, behind the questions | 0 | 810 | 1440 | 640 |
| Brand | HTML Content | `HTML home brand` | 56 | 24 | 360 | 32 |
| Top links | HTML Content | `HTML home top links` | 1150 | 28 | 182 | 24 |
| Intro | HTML Content | `HTML home intro` | 56 | 180 | 760 | 360 |
| Strip | HTML Content | `HTML home strip` | 56 | 626 | 1328 | 176 |
| Questions | HTML Content | `HTML home questions` | 56 | 860 | 1328 | 572 |
| Data tier toggle | Button slicer | `'Data tier'[Data tier]`, above the questions block | 1012 | 886 | 200 | 36 |
| Group filter | Group "Q Slicer Group": dropdown slicer `Group[Group]` (0, 0, 178, 36 inside the group) over a pill rectangle (0, 3, 178, 38) | 1220 | 882 | 178 | 41 |
| S1 header | HTML Content | `HTML frame header`, filter Page = 1 | 56 | 1490 | 1000 | 80 |
| S1 showing | HTML Content | `HTML section showing` | 1040 | 1514 | 344 | 32 |
| S1 chart | Deneb | `deneb/lines-gold-or-apartment.json` | 56 | 1586 | 944 | 520 |
| S1 panel | HTML Content | `HTML page 1 panel` | 1040 | 1586 | 344 | 216 |
| S1 ranked list | Clustered bar chart | `HighlightCity[city]`, `P1 list: price in gold` | 1040 | 1810 | 344 | 296 |
| S1 conclusion | HTML Content | `HTML page 1 conclusion` | 56 | 2114 | 944 | 88 |
| S1 list note | HTML Content | `HTML page 1 list note` | 1040 | 2114 | 344 | 88 |
| S2 header | HTML Content | `HTML frame header`, filter Page = 2 | 56 | 2300 | 1000 | 80 |
| S2 showing | HTML Content | `HTML section showing` | 1040 | 2324 | 344 | 32 |
| S2 dumbbell | Deneb | `deneb/dumbbell.json` | 56 | 2396 | 944 | 520 |
| S2 panel | HTML Content | `HTML section 2 panel` | 1040 | 2396 | 344 | 216 |
| S2 legend | HTML Content | `HTML section 2 legend` | 1040 | 2636 | 344 | 160 |
| S2 conclusion | HTML Content | `HTML section 2 conclusion` | 56 | 2924 | 944 | 88 |
| S3 header | HTML Content | `HTML frame header`, filter Page = 3 | 56 | 3110 | 1000 | 80 |
| S3 showing | HTML Content | `HTML section showing` | 1040 | 3134 | 344 | 32 |
| S3 dumbbell | Deneb | `deneb/dumbbell-years.json`, visual filter `'Dumbbell measure'` = years of average net pay | 56 | 3206 | 944 | 520 |
| S3 panel | HTML Content | `HTML section 3 panel` | 1040 | 3206 | 344 | 216 |
| S3 legend | HTML Content | `HTML section 3 legend` | 1040 | 3446 | 344 | 160 |
| S3 conclusion | HTML Content | `HTML section 3 conclusion` | 56 | 3734 | 944 | 88 |
| S4 header | HTML Content | `HTML frame header`, filter Page = 4 | 56 | 3920 | 1000 | 80 |
| S4 showing | HTML Content | `HTML section showing` | 1040 | 3944 | 344 | 32 |
| S4 chart | Deneb | `deneb/dots-since-base.json` | 56 | 4016 | 944 | 520 |
| S4 panel | HTML Content | `HTML section 4 panel` | 1040 | 4016 | 344 | 216 |
| S4 legend | HTML Content | `HTML section 4 legend` | 1040 | 4256 | 344 | 160 |
| S4 conclusion | HTML Content | `HTML section 4 conclusion` | 56 | 4544 | 944 | 88 |
| S5 header | HTML Content | `HTML frame header`, filter Page = 5 | 56 | 4730 | 1000 | 80 |
| S5 showing | HTML Content | `HTML section showing` | 1040 | 4754 | 344 | 32 |
| S5 chart | Deneb | `deneb/diverging-bars.json` | 56 | 4826 | 944 | 520 |
| S5 panel | HTML Content | `HTML section 5 panel` | 1040 | 4826 | 344 | 216 |
| S5 legend | HTML Content | `HTML section 5 legend` | 1040 | 5066 | 344 | 160 |
| S5 conclusion | HTML Content | `HTML section 5 conclusion` | 56 | 5354 | 944 | 88 |
| S6 header | HTML Content | `HTML frame header`, filter Page = 6 | 56 | 5540 | 1000 | 80 |
| S6 showing | HTML Content | `HTML section 6 showing` | 1040 | 5564 | 344 | 32 |
| S6 chart | Deneb | `deneb/bars-groups.json` | 56 | 5636 | 944 | 520 |
| S6 joins | HTML Content | `HTML section 6 joins` | 1040 | 5636 | 344 | 400 |
| S6 conclusion | HTML Content | `HTML section 6 conclusion` | 56 | 6164 | 944 | 88 |
| Footer | HTML Content | `HTML story footer`, Allow opening URLs on | 0 | 6340 | 1440 | 350 |
| Button: Questions | Blank button | Page navigation → FAQ | 1150 | 28 | 72 | 24 |
| Button: Cities | Blank button | Page navigation → City profile | 1226 | 28 | 44 | 24 |
| Button: Sources | Blank button | Page navigation → Sources and licences | 1274 | 28 | 58 | 24 |
| Button: Pick your city | Blank button | Page navigation → City profile | 56 | 480 | 188 | 52 |
| Button: City profile | Blank button | Page navigation → City profile | 700 | 6430 | 78 | 24 |
| Button: Compare all capitals | Blank button | Page navigation → Compare all capitals (fixed; delete it if `[Show compare page]` = FALSE) | 700 | 6458 | 134 | 24 |
| Button: Questions & answers | Blank button | Page navigation → FAQ | 700 | 6486 | 140 | 24 |
| Button: Sources and licences | Blank button | Page navigation → Sources and licences | 916 | 6431 | 140 | 24 |
| Button: How we calculate | Blank button | Page navigation → How we calculate | 916 | 6458 | 124 | 25 |
| Button: About this project | Blank button | Page navigation → About this project | 1134 | 6430 | 129 | 24 |

## 3. First screen and questions

**Type.** Headings and big numbers use the display stack `Segoe UI Variable Display, Segoe UI, system-ui, sans-serif`, letter-spacing −0.5 px on the headline and the questions title, −0.3 px on numbers. On the first screen and in the questions, the headline, the strip numbers, the questions title and the question titles are weight 700: Segoe's Semibold is visibly lighter than the mockup's Inter. Section headers stay 600. Body text stays Segoe UI 400. Windows 11 has Segoe UI Variable Display; Windows 10 falls back to Segoe UI Semibold; Macs and phones to the system font. This applies to every story measure (first screen, sections, hidden page titles).

**Band.** A native rectangle, fill #FBF8F2, no border, sent behind the questions; it ends where section 1 starts.

HTML Content visuals, settings as in `README.md`, HTML Content visual settings (title, background, border and shadow off, padding 0). Every measure draws on a transparent background and follows the no-scrollbar rule of `page-0.md` section 2.

| Visual | Measure |
|---|---|
| Brand | `HTML home brand` |
| Top links | `HTML home top links` |
| Intro | `HTML home intro` |
| Strip | `HTML home strip` |
| Questions | `HTML home questions` |

- **Top links:** "Questions Cities Sources" in one style (15 px, forest), as in the mockup, ending at x 1332, each with a button (section 11): Questions → FAQ, Cities → City profile, Sources → Sources and licences. Slots 72, 44 and 58 px, 4 px apart. Compare all capitals is reached from the footer only, so `[Show compare page]` affects only the footer link.
- **Intro:** as built, with a new call to action. The pill "Pick your city →" opens City profile (invisible button, section 7). Beside it, plain text "or scroll down for the answers ↓" (muted, not underlined, no button): Power BI can't scroll within a page, so it points down instead.
- **Strip:** big numbers coloured by yardstick (kg in gold #A8864A, years in forest #1E3A2F, the 12-month figure in blue #3E6A8A) and a muted cue under each column: "↓ Kilograms of gold", "↓ Years of salary", "↓ Last 12 months" (no buttons), in the mockup's place under the line, with the small print below them. Short dividers (2 px #EAE1D2) between the columns, as in the mockup. Three medians over the capitals with data, Official data, all capitals. Each has a big number, one line whose words are live (ratio words, more or less affordable, rose or fell), and small print with the count and the later base years. Expected (data of 2026-12-20):
  1. **3.1 → 1.6 kg**: "of gold buy 70 m²: about half as much as in 2010". Small print: "Median of 6 capitals with a € level · Sarajevo from 2015".
  2. **15.5 → 14.1 years**: "of average net pay buy 70 m²: slightly more affordable, as wages rose faster". Small print: "Median of 6 capitals with a € level · Sarajevo from 2016, Podgorica from 2012".
  3. **+13% € · −16% gold**: "last 12 months: apartments rose in euros, but got cheaper in gold". Small print: "Median of 9 capitals · Q2 2025 → Q2 2026" (the common 12-month window, see Q5).
- **Questions:** the gold eyebrow "SIX QUESTIONS, ANSWERED WITH DATA", the title "Start with a question", then the six questions of the `Page question` table, labelled "Question 1" … "Question 6" in gold, each with a "↓ below" cue (no buttons). Rules 2 px #ECE5D7, rows 240 px apart, as in `mockup_questions_official.png`. Each answer is answer-first: a bold opening (forest), the rest of line 1 (16 px), then line 2 (15 px), all rule-based and live. Percentages only: no index numbers and no "points" here or on the first screen.

### The one Data tier toggle and Group filter

One pair for the whole story, at the top right of the questions block (positions in section 2). They filter the six answers and every section below. The first-screen strip ignores them (its measures fix Official data and all capitals), and so does Q6.

- **Data tier toggle:** Button slicer, field `'Data tier'[Data tier]` (sorted by its order column), Single select and Force selection on, 1 row × 2 columns. Pill: corners 18 px, border 1 px #1E3A2F, values Segoe UI 14 semibold, centred. Selected: text #FFFDF8 on #1E3A2F; not selected: text #1E3A2F on #FFFDF8. Header, title, background and shadow off. Select **Official** before you save.
- **Group filter:** Slicer, Style Dropdown, field `Group[Group]` (sorted by `Group order`), Single select on, "Select all" off, header off. Values Segoe UI Semibold 13 #1E3A2F on #FFFDF8; a rounded rectangle behind it draws the pill, and the two are grouped ("Q Slicer Group"). Select **All capitals** before you save.
- **Note** under them (drawn by `HTML home questions`): "All data adds unofficial estimates for Athens, Bucharest, Pristina, Skopje and Tirana (marked “estimate”)." The city names are live: the capitals with an All-data € level. The note is 372 px wide (two lines).
- **Edit interactions:** leave both slicers on **Filter** for every visual (the default). No sync groups: there is one pair, on one page.
- **Layer order:** keep the two slicers above `HTML home questions` in **View > Selection**.

### The answers

| Q | Data | Opening rule | Expected, Official · All capitals |
|---|---|---|---|
| 1 | Official, follows the group | "Gold." when gold's € index is more than 5% above the median apartment's, "Apartments." the other way round, else "About the same." | **Gold.** Gold ×4.2, apartments ×2.1 since 2010. / Fell most in gold: Athens −70%; least: Sofia −26%. |
| 2 | tier and group | the least and the most kg today, one decimal | **From 1.3 to 3.2 kg.** Least in Sarajevo, most in Ljubljana. / Biggest drop since 2010: Ljubljana, 7.4 → 3.2 kg. |
| 3 | line 1: tier and group; line 2: Official, group | the fewest and the most years today, whole years | **From 11 to 20 years.** 11.1 in Sofia, 19.6 in Ljubljana. / More affordable now in 5 capitals, less in 3; about the same in Zagreb. |
| 4 | Official, follows the group | among the capitals with a clear direction (about even left out), wages rose faster in 60% or more: "Mostly not."; 40% or less: "Mostly yes."; else "About evenly." | **Mostly not.** Wages rose faster in 5 of 9 capitals; about even in Zagreb. (With "Mostly yes." line 1 counts the other side: "Prices rose faster in 2 of 4 capitals; wages in 1; about even in Zagreb.") / Sofia: apartments +210%, wages +351%. (new line) Athens: +27% vs +16%. |
| 5 | tier and group | the median € change and the median change in gold, each up, down or flat | **Up in euros, down in gold.** Apartments +13% in euros; gold about +35% (Q2 2025 → Q2 2026). / Fastest: Sarajevo +21%; slowest: Pristina +4%. |
| 6 | Official, all capitals | the gap between EU and non-EU in % cheaper in gold: under 5 "Hardly.", 5–15 "Only slightly.", above 15 "Yes." | **Only slightly.** Since 2010, apartments got 54% cheaper in gold in EU capitals, 47% outside. / NATO made almost no difference (49% vs 52%). |

- Counts on price in salaries (Q3 line 2, Q4) use the rounded value: below 100 wages rose faster (more affordable), above 100 slower (less affordable), exactly 100 (a 0% change) is "about the same" / "about even" and is named (Zagreb, 99.9). Page 1's counts on price in gold already leave 0% out (rounded below 100 / above 100). Q4 line 2 names the biggest and the smallest € price rise since the price-in-salaries base year, with "(since <year>)" when that isn't 2010. Q1 line 2 stays on one line up to 56 characters (measured in Segoe UI for every pair of capitals); a longer one breaks before its second part. Q5 uses one 12-month window per group: it ends at the latest quarter every capital with quarterly data has (Q2 2026 today, set by Belgrade, Sofia, Zagreb, Ljubljana and Athens), for the median € change, the median change in gold, gold's own price and the fastest and slowest capital; the window is named in line 1 and in the strip's small print. Q5 line 2 names the fastest and slowest capital with quarterly data; with All data it adds the capitals whose change comes from All-data annual points, in muted gold: "Estimates: Bucharest +15%, Tirana +5% (2024 → 2025)." They are never the fastest or slowest.
- **All data:** Q1, Q4 and Q6 don't change. Q2, Q3 (line 1) and Q5 may name All-data values, marked "(estimate)" in muted gold #9A7B45. A small tag "changed by All data" appears next to "Question N" when All data is on **and** the answer differs from the Official one. Expected with All data, all capitals:
  - Q2: **From 0.9 to 3.2 kg.** Least in Pristina (estimate), most in Ljubljana. / Biggest drop since 2010: Ljubljana, 7.4 → 3.2 kg. Tag shown.
  - Q3: **From 8 to 20 years.** 8.0 in Athens (estimate), 19.6 in Ljubljana. Tag shown.
  - Q5: tag shown; line 2 becomes "Fastest: Sarajevo +21%; slowest: Pristina +4%. Estimates: Bucharest +15%, Tirana +5% (2024 → 2025)."
  - The exact strings, and the EU views, are in `smoke-test-v1.1.md` ("v1.1 questions").

## 4. Section 1: Gold or apartment (y 1450 to 2260)

| Visual | Type | Content |
|---|---|---|
| Header | HTML Content | `HTML frame header`, visual filter `'Page question'[Page]` = 1 |
| Showing | HTML Content | `HTML section showing` |
| Chart | Deneb | `deneb/lines-gold-or-apartment.json` |
| Conclusion | HTML Content | `HTML page 1 conclusion` |
| Panel | HTML Content | `HTML page 1 panel` |
| Ranked list | Clustered bar chart | `HighlightCity[city]`, `P1 list: price in gold` |
| List note | HTML Content | `HTML page 1 list note` |

- **Showing:** right of the header, where the toggle and filter used to be: "Showing: Official data · All capitals", live, since the controls above the questions scroll out of view.
- **Chart:** Deneb fields as in the spec's `description`. The x axis labels every second year (2010, 2012 … 2026). Both line ends are labelled with value and quarter ("Gold 419 (Q2 2026)", "Apartment 208 (Q2 2026)"). In Deneb's settings, turn **cross-filtering off**: the chart only reads the highlight.
- **Highlight by clicking the list.** The ranked list is a native bar chart, so a click on a bar cross-filters `HighlightCity`, and the chart, the conclusion and the how-to-read line switch to that capital. A second click clears it: the chart then shows the "Median of all capitals" (or "Median of capitals in “EU”" for a group). No highlight slicer is needed.
  - **Y axis:** `HighlightCity[city]`. **X axis:** `P1 list: price in gold`. **Tooltips:** `P1 list: base label`, `P1 list: confidence`.
  - **Bar colour:** Format > Bars > Colour > fx > Format style **Field value**, field `P1 list: bar colour` (#B08D57; an estimate #E3D5B8, so Tirana's All-data bar reads like the hollow marks on the charts).
  - **Sort:** `P1 list: price in gold`, ascending (cheapest in gold first).
  - **Format:** bars #B08D57; data labels on, 0 decimals, Segoe UI 12 #1E2B24; Y axis labels Segoe UI 12 #1E2B24, no title; X axis off; gridlines off; title, background and border off.
  - Tirana (no source) has no value in Official data, so no bar; the list note names it. Bucharest's tooltip adds its index basis: "sales of existing flats, quality-adjusted (INS), not asking prices". With All data, Tirana gets a pale bar (Bank of Albania survey index, 2013 average = 100, estimate).
- **Edit interactions** (select the ranked list, **Format > Edit interactions**): **Filter** on the chart and the conclusion; **None** on every other visual of the page, section 2 included. The first screen, questions and the other sections must not react to a click in the list.
- **Expected** (Official, all capitals, no highlight): header "In all 9 capitals, a 70 m² apartment now costs less gold than in its base year: about half as much (median −50%)."; panel "9 of 9", "−50% median change in gold since the base year"; list from Athens 30 to Sofia 74; conclusion "From 2010 to Q2 2026, the median apartment price of the 9 capitals rose 108% in euros and gold rose 319%, so the same apartment now costs about half as much gold." With Skopje clicked: "From 2010 to Q3 2026, apartment prices in Skopje rose 113% in euros and gold rose 301%, so the same apartment now costs about half as much gold."

## 5. Section 2: Kilograms of gold (y 2260 to 3070)

| Visual | Type | Content |
|---|---|---|
| Header | HTML Content | `HTML frame header`, visual filter `'Page question'[Page]` = 2 |
| Showing | HTML Content | `HTML section showing` |
| Dumbbell | Deneb | `deneb/dumbbell.json` |
| Conclusion | HTML Content | `HTML section 2 conclusion` |
| Panel | HTML Content | `HTML section 2 panel` |
| Legend | HTML Content | `HTML section 2 legend` |

- **Showing:** as in section 1.
- **Dumbbell:** one row per capital, kg of gold for 70 m² from the base year (hollow grey dot) to the latest quarter (gold dot #B08D57, value labelled with one decimal, left of the leftmost marker in the row so no dot or diamond covers it), sorted by today's value, fewest kilograms on top. City names bold, 11 px, #1E2B24; x axis title "kg of gold". Official points solid; estimates (All-data gap fills: Skopje, Pristina, Athens, Bucharest, Tirana) hollow; second-source levels (Belgrade, Ljubljana, Sarajevo) as diamonds, All data only, converted with the same gold price as the latest dot (tooltip "Second source: Deloitte Property Index (14th edition), €5,500/m², 2024"). Capitals of the group without a value get a quiet row at the bottom ("Skopje · no official € level (see All data)", from `Dumbbell missing note`), so they don't silently disappear. Transparent background, dashed light grid, as section 1.
  - **Fields:** `DimCity[city]`, `In selected group`, `Dumbbell base`, `Dumbbell latest`, `Dumbbell base year`, `Dumbbell latest period`, `Dumbbell unit`, `Dumbbell change`, `Source label`, `€ level tier`, `Dumbbell confidence`, `Dumbbell second source`, `Dumbbell second source label`, `Dumbbell missing note`, `Is highlight city`.
  - Leave `'Dumbbell measure'` unfiltered on this page: with nothing selected the measures show kg of gold. If section 3 later gets a `'Dumbbell measure'` slicer, set its **Edit interactions** to None on this dumbbell.
  - Deneb settings: **cross-filtering off**.
- **Panel:** group · tier eyebrow, the median "then → now kg" in gold (40 px), one line, and "N of N need fewer kilograms than then".
- **Legend:** "READING THE DOTS"; the hollow-dot and diamond rows appear only with All data.
- **Conclusion:** the biggest drop in kg, then the least and the most gold today, plus the how-to-read line. These facts use **Official levels only, in both tiers**: All-data capitals stay in the chart (hollow) but never become the headline fact.
- **Expected:**

| View | Header answer | Conclusion |
|---|---|---|
| Official · All capitals | "In all 6 capitals with a € level, 70 m² now cost fewer kilograms of gold than in their first year (median 3.1 → 1.6 kg)." Five quiet rows at the bottom. | "Biggest drop: Ljubljana, 7.4 → 3.2 kg (−57%). Least gold today: Sarajevo, 1.3 kg; most: Ljubljana, 3.2 kg." |
| All data · All capitals | 11 of 11, median 2.6 → 1.4 kg; no quiet rows | Same as Official (Official levels only). |
| Official · EU | 3 of 3, median 4.0 → 2.0 kg; Athens and Bucharest as quiet rows | "…Least gold today: Sofia, 1.4 kg; most: Ljubljana, 3.2 kg." |

  The exact strings are in `smoke-test-v1.1.md` ("v1.1 section 2").

## 6. Section 3: Years of salary (y 3070 to 3880)

| Visual | Type | Content |
|---|---|---|
| Header | HTML Content | `HTML frame header`, visual filter `'Page question'[Page]` = 3 |
| Showing | HTML Content | `HTML section showing` |
| Dumbbell | Deneb | `deneb/dumbbell-years.json` |
| Panel | HTML Content | `HTML section 3 panel` |
| Legend | HTML Content | `HTML section 3 legend` |
| Conclusion | HTML Content | `HTML section 3 conclusion` |

- **Dumbbell:** section 2's dumbbell in years of average net pay for 70 m²: first year with a € level and a wage (hollow grey dot) → now (blue dot, wages over the last 12 published months), sorted by today's value. Estimates hollow, second-source diamonds with All data, quiet bottom rows for capitals without a value.
  - **Fields:** as section 2 (`DimCity[city]`, `In selected group`, `Dumbbell base`, `Dumbbell latest`, `Dumbbell base year`, `Dumbbell latest period`, `Dumbbell unit`, `Dumbbell change`, `Source label`, `€ level tier`, `Dumbbell confidence`, `Dumbbell second source`, `Dumbbell second source label`, `Dumbbell missing note`, `Is highlight city`).
  - **Visual-level filter:** `'Dumbbell measure'[Dumbbell measure]` = "years of average net pay" (Basic filtering, one value). The measures then read years instead of kilograms on this visual only.
  - Deneb settings: **cross-filtering off**.
- **Panel:** the median years then → now (blue, 40 px), "N of N need fewer years than then", and the same at the minimum wage.
- **Conclusion:** fewest and most years today and the biggest fall; an All-data value is named "(estimate)" in muted gold.

## 7. Section 4: Prices since 2010 vs wages and inflation (y 3880 to 4690)

| Visual | Type | Content |
|---|---|---|
| Header | HTML Content | `HTML frame header`, visual filter `'Page question'[Page]` = 4 |
| Showing | HTML Content | `HTML section showing` (the selected tier and group, like the other sections) |
| Chart | Deneb | `deneb/dots-since-base.json` |
| Panel | HTML Content | `HTML section 4 panel` |
| Legend | HTML Content | `HTML section 4 legend` |
| Conclusion | HTML Content | `HTML section 4 conclusion` |

- **Chart:** one row per capital of the group, the rise since the first year with both a price index and a net wage: apartment € index (green dot), net wages (blue dot), consumer prices (grey tick, drawn above the dots; none for Sarajevo and Podgorica, whose tooltip says "no consumer price index"; Pristina has Eurostat HICP), the gap as a grey bar; sorted by the gap, apartments furthest ahead on top. Labels in %; "(since 2016)" after a capital whose base isn't 2010. Tirana ("no price source") as a quiet row in Official data. Tooltip field `Index basis note` (Bucharest's index basis; blank elsewhere).
  - **Fields:** `DimCity[city]`, `In selected group`, `S4: city label`, `S4: apartments change`, `S4: wages change`, `S4: consumer prices change`, `S4: missing note`, `S4: is estimate`, `Index basis note`.
  - **With All data**, Tirana's row comes from the Bank of Albania survey index: hollow green dot, label "Tirana, since 2024 (estimate)" (+35% apartments, +22% wages, +5% consumer prices). Medians and the conclusion stay Official.
- **Header:** Q4's opening and first line as one sentence; the counts follow the tier. Official: "Mostly not: wages rose faster in 5 of 9 capitals; about even in Zagreb." All data: "About evenly: wages rose faster in 5 of 10 capitals; about even in Zagreb.", and Question 4 gets the "changed by All data" tag.

## 8. Section 5: The last 12 months (y 4690 to 5500)

| Visual | Type | Content |
|---|---|---|
| Header | HTML Content | `HTML frame header`, visual filter `'Page question'[Page]` = 5 |
| Showing | HTML Content | `HTML section showing` |
| Chart | Deneb | `deneb/diverging-bars.json` |
| Panel | HTML Content | `HTML section 5 panel` |
| Legend | HTML Content | `HTML section 5 legend` |
| Conclusion | HTML Content | `HTML section 5 conclusion` |

- **Chart:** per capital, two bars from 0: the apartment price change in euros (green) and in gold (gold), over the group's common window (Q2 2025 → Q2 2026 today: the latest quarter all its capitals have). Estimates (All data: Bucharest, Tirana, last two annual points) hollow. Sorted by the € change.
  - **Fields:** `DimCity[city]`, `In selected group`, `S5: € change`, `S5: gold change`, `S5: is estimate`, `S5: window label`, `S5: missing note`, `€ level tier`, `Index basis note`.
  - Official bars use the group's common 12-month window, estimates their own period (tooltip `S5: window label`). The smoke test's "v1.1 section 5 cities" groups by city and `city_sort`, as this visual does, and `S5 check: matches common window` must be 1 on every row.
- **Panel:** the median "+13% € · −16% gold", the window, gold's own € price ("about +35%", rounded to 5% as in Q5) and the number of capitals.
- **Conclusion:** Q5 line 2 (fastest, slowest, and the estimates with All data).

- **Zero changes (sections 4, 5, 6):** a change that rounds to 0 reads "0%" (no sign); in sections 5 and 6 a short tick on the zero line stands in for the bar.

## 9. Section 6: Groups (y 5500 to 6310)

| Visual | Type | Content |
|---|---|---|
| Header | HTML Content | `HTML frame header`, visual filter `'Page question'[Page]` = 6 |
| Showing | HTML Content | `HTML section 6 showing` ("Official data · every group") |
| Chart | Deneb | `deneb/bars-groups.json` |
| Joins | HTML Content | `HTML section 6 joins` |
| Conclusion | HTML Content | `HTML section 6 conclusion` |

- **Ignores the controls, as Q6:** Official data for all capitals. The measures force Official; for the Group filter, select the Group slicer, **Format > Edit interactions**, and set **None** on the S6 chart (its rows are the groups themselves, so the filter would otherwise leave one row).
- **Chart:** six rows in pairs (EU / non-EU, NATO / non-NATO, uses the euro / non-euro), the median change since the base year in gold and in salaries; members solid, the rest lighter.
  - **Fields:** `'Group'[Group]`, `'Group'[Group order]`, `S6: block`, `S6: row label`, `S6: is member`, `S6: gold change`, `S6: salaries change`.
  - **Fit:** the two panels sit side by side, which Vega-Lite can't fit to the visual (`autosize: fit` works only for single views), so the widths are fixed: 170 + 280 + 280 + 2 × 24, height 430, so the chart fills the 944 × 520 visual down to the conclusion. `render_home.py` fails if a fixed-size chart draws closer than 40 px to its visual's edge (the 921 px drawing that scrolled in a 944 px visual was 23 px from it).
  - **Axes:** 4 ticks per panel (gold every 20%, salaries every 5% today), overlapping labels hidden, end labels flush.
- **Joins:** each EU, NATO or euro join from 2010 on: average yearly € price growth up to 3 years before and after, and the capitals still outside over the same years; Bulgaria's euro entry (2026) shows "Too recent".
- **Conclusion:** Q6 line 2 (NATO) plus the same comparison for the euro.

## 10. Footer

| Visual | Measure |
|---|---|
| Footer | `HTML story footer` |

- **Footer:** **Allow opening URLs** on (GitHub and the external links). Dark forest band with the mark in reverse (ivory "2", champagne "D"), the description, a "Data as of" pill (latest gold week), then three columns showing only links whose pages exist: Explore (City profile, Compare all capitals, Questions & answers; with `[Show compare page]` = FALSE the Compare line stays empty, so Questions & answers keeps its place), About the data (Sources and licences, How we calculate, Full methodology ↗ to `docs/methodology.md` on GitHub, below the How we calculate button, which ends at y 6483, so the link stays clickable), Project (About this project, Code and data on GitHub ↗, The first post (Dec 2025) ↗, 2DATAiL on LinkedIn ↗; the last two from `Footer: first post URL` and `Footer: LinkedIn URL`, the company page, and left out while a URL is empty). Description: "What a 70 m² apartment really costs in 11 Balkan capitals, in gold, euros and years of salary. Updated every week." Bottom line: "© <year> 2DATAiL · Non-commercial project · All values in EUR · Gold: National Bank of Romania, converted to € per kg", the year from `YEAR ( TODAY () )`, so it follows the refresh date. No "Back to top".
- **External URLs:** set them in the measures `Footer: first post URL` and `Footer: LinkedIn URL` (today empty, so the links are left out), regenerate the TMDL and apply it. Adding a link moves nothing: the Project column grows downwards below GitHub.

## 11. Invisible buttons

Insert > Buttons > **Blank**: fill, border, text, icon and shadow off in every state; action **Page navigation**; tooltip and alt text = the visible text. Keep them above the HTML visuals in **View > Selection**.

| Button | Over | Destination |
|---|---|---|
| Questions | top link | FAQ |
| Cities | top link | City profile |
| Sources | top link | Sources and licences |
| Pick your city | pill "Pick your city →" | City profile |
| City profile | footer, Explore | City profile |
| Compare all capitals | footer, Explore | Compare all capitals (fixed destination) |
| Questions & answers | footer, Explore | FAQ |
| Sources and licences | footer, About the data | Sources and licences |
| How we calculate | footer, About the data | How we calculate |
| About this project | footer, Project | About this project |

Check them against `preview/home_desktop_buttons.png`. In Publish to web a button opens its page with one click; in Desktop, Ctrl+click.

**Compare button (footer):** a fixed destination, Compare all capitals (the fx destination isn't available in this Desktop). If `[Show compare page]` is set to FALSE, delete this button: the footer line goes empty but the button would still open the page.

**Tab order:** Questions, Cities, Sources, Pick your city, the Data tier toggle, the Group filter, the section 1 ranked list, then the footer buttons. Hide the HTML visuals from tab order.

## 12. Hidden pages

Six pages, each **hidden** (right-click the tab > Hide page) so it opens only from a button. Each has a **"← Back to the story"** button: Insert > Buttons > Blank, text "← Back to the story" (Segoe UI 13, semibold, #1F3A2E), fill off, border off, action Page navigation to Home.

| Page | Canvas | Back button | Header measure | Content |
|---|---|---|---|---|
| `City profile` | 1440 × 900 | 24, 16, 200, 32 | `HTML page city profile` at 56, 64, 1328, 80 | picker, toggle, five HTML blocks and the section 1 chart: `city-profile.md` section 1 |
| `Sources and licences` | 1440 × 900 | 24, 16, 200, 32 | `HTML page sources` at 24, 56, 1392, 80 | page A5's blocks (below) |
| `How we calculate` | 1440 × 900 | 24, 16, 200, 32 | `HTML page how we calculate` at 56, 64, 1328, 80 | `HTML page how we calculate content` at 56, 168, 1328, 600 (fits; needs 565); **Allow opening URLs** on (last lines: "Full methodology, city by city ↗" and "Data audit: all 74 checks match the publishers (24 Dec 2026) ↗", live from `AuditSummary` via [Audit: calculate line]) |
| `About this project` | 1440 × 900 | 24, 16, 200, 32 | `HTML page about` at 56, 64, 1328, 80 | `HTML page about content` at 56, 168, 1328, 600 |
| `FAQ` | 1440 × 900 | 24, 16, 200, 32 | `HTML page faq` at 56, 64, 1328, 80 | `HTML page faq content` at 56, 168, 1328, 700: `faq.md` |
| `Compare all capitals` | **1440 × 1260** | 24, 16, 200, 32 | `HTML page compare` at 56, 64, 1328, 80 | toggle, picker, chart, table and five HTML blocks: `compare.md` |

`HTML page stub` was removed from the model (2026-12-23); no visual uses it.

**Sources and licences** takes page A5's blocks: duplicate page A5, rename it, set the canvas to 1440 × 900, delete A5's header and put `HTML page sources` in its place. Then set `HTML A5 sources` to 24, 148, 936, 710; `HTML A5 how to read` to 976, 148, 440, 710; `HTML footer A5` to 24, 860, 1392, 32 (at the bottom; its "docs/methodology.md on GitHub ↗" and "all 74 checks match ↗" links (the audit text is live: [Audit: footer label] and [Audit: footer result], from `AuditSummary`) open the full methodology and the data audit, so turn on **Allow opening URLs**). The sources table has two groups, Official and All data (estimates, cited figures), in 11 px type so it fits 710 px; `render_hidden.py` fails if a new source row would make either panel taller than 710 px. Preview: `preview/sources.png`. Page A5 itself (version 1) shows the same text, since it uses the same measures; its 642 px panels cut the table, so retire A5 or give it the same sizes.

Five hidden pages are 1440 × 900, page view **Fit to page**. Compare all capitals is 1440 × 1260, page view **Fit to width** (it scrolls, like Home).

## 13. Phones: no mobile layout in Publish to web

Microsoft's Publish to web page lists "Mobile layout views" as not supported, and its mobile-layout page says browsers always show the standard view. So the public link shows this page on a phone too, scaled to the phone's width (Fit to width) and scrolling. `preview/home_phone.png` is that view at 390 px: the headline, the big numbers and the charts read; the body text (12–15 px on the canvas) comes out at 3–4 px and needs zooming in. There is no mobile layout to build for Home, and no phone edition for the launch: phone readers get the story through the LinkedIn carousel, and the dashboard link is for a larger screen.

## 14. Sync

None on Home: one Data tier toggle and one Group filter filter the whole page (section 3). The section 1 ranked list keeps **Edit interactions** None on every visual but its chart and conclusion. The Group filter has **Edit interactions** None on the S6 chart.

## 15. Check

- **At a glance:** paste `qa/desktop_check.dax` into DAX query view and run it. It returns one table, one row per key value (Home strip, Q1–Q6 in Official / All data × All capitals / EU, sections 1–6 headers, medians and conclusions, the section 5 chart against the common window, City profile for Skopje, Belgrade and Tirana with All data), with the Desktop value, the expected value and ok. The last row, FAILED, must read 0. Rebuild the file with `python qa/build_desktop_check.py` after any data or measure change.
- Result 1 of `measures.dax` is the version 1 table for the 2025 annual average (`DimDate[Year] = 2025`, the year's average price and gold price), not the latest quarter Home shows: Ljubljana 3.89 kg there, 3.2 kg on Home.
- In DAX query view, run `measures.dax`. The "v1.1 Home" `EVALUATE` returns the strip (one row), "v1.1 questions" the six answers in four views (tier · group), "v1.1 page 1" four views of section 1, "v1.1 section 2" three views of section 2, "v1.1 section 3" to "v1.1 section 5" six views each (Official / All data × All capitals / EU / non-EU), "v1.1 section 6" two views (the same values: it ignores the controls), and "v1.1 section 4 cities", "v1.1 section 5 cities", "v1.1 section 6 groups" the charts' rows, and "v1.1 city profile" the City profile page for every capital in both tiers (`city-profile.md`). Compare them with `smoke-test-v1.1.md`, or paste them into `qa/dax_result.tsv` and run `python qa/check_headlines.py --dax qa/dax_result.tsv`.
- Switch the toggle to All data: Q2, Q3 and Q5 change and show "changed by All data"; Q1, Q4, Q6 and the strip don't; every "Showing" line reads "All data". Set the group to EU: Q3 line 2 reads "More affordable now in 1 capital, less in 2; about the same in Zagreb.", Q4 reads "Mostly yes. Prices rose faster in 2 of 4 capitals; wages in 1; about even in Zagreb.", Q5 reads "Apartments +10% in euros; gold about +35% (Q2 2025 → Q2 2026)." (the same gold figure in every group), Q6 doesn't change, section 1 shows "4 of 4", median 46, and "Median of capitals in “EU”". Clicking a capital in section 1's list must not change section 2.
