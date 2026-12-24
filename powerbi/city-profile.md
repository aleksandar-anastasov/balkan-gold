# City profile, How we calculate, About this project: build guide (v1.1)

The three hidden pages that open from Home: City profile (the "Pick your city →" pill and the "Cities" link), How we calculate and About this project (the footer). Sources and licences is in `home.md` section 12. Every measure is in `dax/measures.dax` (folders "v1.1 City profile" and "v1.1 Hidden pages"); paste `dax/measures.tmdl` once and all of them exist.

Positions are in pixels, given as x, y, width, height (**Format > General > Properties**). Every visual has background, border, shadow and title **off**, and canvas background #F5F1E8, as on Home. Previews: `preview/city_profile_skopje.png`, `city_profile_belgrade.png`, `city_profile_tirana_all-data.png`, `how_we_calculate.png`, `about.png`, drawn by `preview/render_hidden.py` from the measures' own DAX text. The render fails if any block is taller than its visual or cuts a line, in all 11 capitals × both tiers.

## 1. City profile

**Page:** `City profile`, hidden, canvas Custom **1440 × 900**, vertical alignment Top, page view **Fit to page** (900 px or less, so it opens whole).

| Visual | Type | Content | x | y | w | h |
|---|---|---|---|---|---|---|
| Back | Blank button | "← Back to the story", Page navigation → Home | 24 | 16 | 200 | 32 |
| Data tier toggle | Button slicer | `'Data tier'[Data tier]`, synced with Home | 1184 | 24 | 200 | 36 |
| Page header | HTML Content | `HTML page city profile` | 56 | 64 | 1328 | 80 |
| City picker | Button slicer | `HighlightCity[city]` | 56 | 152 | 1328 | 40 |
| City header | HTML Content | `HTML profile header` | 56 | 212 | 1000 | 104 |
| Showing | HTML Content | `HTML profile showing` | 1040 | 236 | 344 | 32 |
| Numbers | HTML Content | `HTML profile numbers` | 56 | 332 | 1328 | 128 |
| Chart | Deneb | `deneb/lines-gold-or-apartment.json` | 56 | 492 | 944 | 324 |
| Chart note | HTML Content | `HTML profile chart note` | 56 | 824 | 944 | 64 |
| Sources | HTML Content | `HTML profile sources` | 1040 | 492 | 344 | 396 |

### Controls

- **City picker:** Button slicer on `HighlightCity[city]` (sorted by city order), **Single select** and **Force selection** on, 1 row × 11 columns, pill corners 18 px, values Segoe UI 13 semibold. Selected: #FFFDF8 on #1E3A2F; not selected: #1E3A2F on #FFFDF8, border 1 px #D9CFBC. Header off. Select **Skopje** before you save.
  - **Why Skopje:** it is first in city order, so Force selection lands on it anyway, and it is where the project started (the December 2025 post). In Official data it shows the index sentence and the quiet "no official € level" notes; switching to All data or to Belgrade shows every number.
  - `HighlightCity` is the disconnected table the section 1 list uses. The picker here is not synced with Home, so a pick on this page leaves Home's chart as it was.
- **Data tier toggle:** select Home's toggle, Ctrl+C, then Ctrl+V on this page and choose **Sync** when asked. Check in **View > Sync slicers**: both pages ticked under sync and visible, same group. Its position on this page is the one in the table. The **Group filter is not copied**: the profile always compares with all capitals (ranks "of N capitals").
- **Back:** as on the other hidden pages (`home.md` section 12).

### Blocks

- **City header:** eyebrow "SKOPJE · NORTH MACEDONIA", the city name, and the answer sentence. Four kinds of sentence:
  - with a € level: "A 70 m² apartment costs 1.7 kg of gold today, down from 3.4 kg in 2010, and 17.1 years of average net pay (25.6 in 2010)."
  - index only: "In gold, a 70 m² apartment costs 47% less than in 2010; in years of average net pay, 8% less than in 2010. No € level with a matching basis, so no kilograms."
  - nothing in Official data: "No official price data for Tirana that may be reused: switch to All data for estimates."
  - estimates end with "(estimate)" in #9A7B45.
- **Showing:** "Showing: Official data" or "Showing: All data (estimates marked)".
- **Numbers:** four columns: KILOGRAMS OF GOLD (base → now), YEARS OF SALARY (base → now, minimum wage in the note), LAST 12 MONTHS (in euros, gold in the note, the common window of section 5), RANK AMONG CAPITALS (kg, years in the note). A missing value is a grey "—" with the same quiet note Home uses ("no official € level (see All data)", "no wage data yet"); an estimate is drawn in #9A7B45 with "(estimate)" in its note.
- **Chart:** the section 1 chart for one capital. Paste the same spec and the same fields as on Home (`home.md` section 4, the spec's `description`); its measures read `HighlightCity`, so the picker drives it. Deneb settings: **cross-filtering off**. `render_hidden.py` checks that it draws inside the 944 × 324 visual.
- **Chart note:** the section 1 conclusion for this capital ("From 2010 to Q3 2026, apartment prices in Skopje rose 113% in euros and gold rose 301%, so the same apartment now costs about half as much gold."), or "Tirana has no apartment price history in Official data, so there is no line.", then a one-line how-to-read.
- **Sources:** SOURCES AND CONFIDENCE: the apartment price source with its type badge and basis note (Bucharest: "sales of existing flats, quality-adjusted (INS), not asking prices"), the index source when it differs, the net wage source (Tirana: "net calculated from gross"), and the three confidence ratings (price in gold, kg of gold, years of pay; "not rated" where there is no value).

### Edit interactions

Leave the defaults (Filter). The picker filters only through `HighlightCity`, which no other table depends on.

### Expected values

| View | Header sentence starts | Kg | Years | 12 months | Rank |
|---|---|---|---|---|---|
| Official · Skopje | In gold, a 70 m² apartment costs 47% less than in 2010 | — | — | +13% (−15% in gold) | — |
| Official · Belgrade | A 70 m² apartment costs 1.7 kg of gold today | 3.4 → 1.7 | 25.6 → 17.1 (min. 45.4 → 31.3) | +6% (−21%) | 4th of 6 (5th of 6 in years) |
| Official · Bucharest | In gold, a 70 m² apartment costs 77% less than in 2010 | — | — | +9% (−18%) | — |
| Official · Tirana | No official price data for Tirana | — | — | — | — |
| All data · Skopje | A 70 m² apartment costs 1.4 kg of gold today (estimate) | 2.6 → 1.4 | 19.0 → 17.4 | +13% (−15%) | 5th of 11 (9th) |
| All data · Tirana | A 70 m² apartment costs 1.3 kg of gold today (estimate) | 2.0 → 1.3 (2024 → Q4 2025) | 18.7 → 17.7 | +9% (−19%, half-yearly survey index) | 3rd of 11 (10th) |

The full set (11 capitals × both tiers, 12 texts each) is the "v1.1 city profile" table in `smoke-test-v1.1.md`.

### Check

In DAX query view, run `measures.dax`: the "v1.1 city profile" `EVALUATE` returns one row per tier and capital. Paste the results into `qa/dax_result.tsv` (with the other blocks) and run `python qa/check_headlines.py --dax qa/dax_result.tsv`. On the page: click Belgrade, then switch to All data; the rank changes from "of 6" to "of 11", and Home's toggle shows All data too (synced).

## 2. How we calculate

**Page:** `How we calculate`, hidden, canvas **1440 × 900**, Fit to page.

| Visual | Type | Content | x | y | w | h |
|---|---|---|---|---|---|---|
| Back | Blank button | "← Back to the story" → Home | 24 | 16 | 200 | 32 |
| Page header | HTML Content | `HTML page how we calculate` | 56 | 64 | 1328 | 80 |
| Content | HTML Content | `HTML page how we calculate content` | 56 | 168 | 1328 | 600 |

Fixed text in three columns, a summary of `docs/methodology.md` in plain words: price in gold, the base year, kilograms of gold and years of pay, net wages, the last 12 months, Official and All data, confidence, different bases, rounding ("a change is the rounded index minus 100": 53 reads −47%), euros. Two last lines open GitHub: "Full methodology, city by city ↗" (`docs/methodology.md`) and "Data audit: all 74 checks match the publishers (24 Dec 2026) ↗" (`docs/data-audit.md`; the text is live, [Audit: calculate line] from `AuditSummary`, and names any mismatch). Turn on **Allow opening URLs** in the visual's format pane. The block needs 565 px of its 600. Keep it in step with `methodology.md` when a rule changes.

## 3. About this project

**Page:** `About this project`, hidden, canvas **1440 × 900**, Fit to page.

| Visual | Type | Content | x | y | w | h |
|---|---|---|---|---|---|---|
| Back | Blank button | "← Back to the story" → Home | 24 | 16 | 200 | 32 |
| Page header | HTML Content | `HTML page about` | 56 | 64 | 1328 | 80 |
| Content | HTML Content | `HTML page about content` | 56 | 168 | 1328 | 600 |

Why (a year after the December 2025 Skopje post), what (11 capitals, updated weekly), how (a GitHub pipeline, free public sources), non-commercial, contact. "Read the first post ↗" links to `Footer: first post URL` (the December 2025 post) and "message me on LinkedIn ↗" to `Footer: LinkedIn URL` (2DATAiL's public company page). An empty URL leaves the link out (contact then reads "message me on LinkedIn" as plain text). Turn on **Allow opening URLs** in the HTML Content visual's format pane.
