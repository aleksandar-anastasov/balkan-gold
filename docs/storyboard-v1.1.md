# Storyboard, version 1.1

Agreed 2026-12-20. The model and measures come first; page layouts follow.

## Seven questions

1. **Gold or apartment?** Which would have kept its value better since 2010?
2. **Kilograms of gold for 70 m², then vs now.**
3. **Years of average and of minimum salary for 70 m², then vs now.**
4. **Prices since 2010 vs wages and inflation.**
5. **The last 12 months**: one common window per group, ending at the latest quarter all its capitals have (Q2 2025 → Q2 2026 today), the same for apartments, gold and every capital in the section.
6. **Groups:** EU / non-EU, NATO / non-NATO, uses the euro / non-euro, by membership today; and before vs after joining.
7. **Trust and sources.**

## Structure (changed 2026-12-21)

One long scrolling story page plus hidden pages. This replaces the earlier plan of nine pages (0 Home, 1–6 one per question, 7 City profile, 8 Sources).

**Home** (1440 wide, height as needed; `powerbi/home.md`), top to bottom:

| Part | Content | Answers |
|---|---|---|
| First screen | brand and "Updated" pill, links (Questions · Cities · Sources), headline, map, a strip of three medians (kg of gold, years of pay, last 12 months) | 2, 3, 5 |
| Start with a question | the six questions, each with a live line that doesn't repeat the strip, and a "↓ below" cue | 1–6 |
| Sections 1–6 | one per question, about 810 px each | 1–6 |
| Footer | dark band: mark, description, "Data as of", links to the hidden pages and outside, ©, non-commercial note, BNR credit | 7 |

**Hidden pages**, opened from the top links and the footer, each with "← Back to the story": City profile, Sources and licences (today's A5 content), How we calculate, About this project.

Power BI can't scroll within a page, so nothing on Home links to a place lower on Home: the questions carry a "↓ below" cue instead of buttons. Publish to web shows no mobile layout: phones see the page scaled to their width.

## In every section

- The question as the title.
- A live one-sentence answer.
- One Official / All data toggle and one group filter, at the top right of the questions: Official and All capitals by default; they filter the six answers and every section below (each section header says "Showing: …"). All-data points drawn hollow or dashed, All-data values in text marked "(estimate)". The first-screen strip always shows Official data for all capitals; Q6 ignores the group filter.
- A city highlight: in section 1, a click in the ranked list.
- A how-to-read line under each chart.
- Confidence on hover.

## Visuals

Free visuals only: HTML Content for text and cards, Deneb for charts, native slicers, buttons and bookmarks.

## What exists (model and measures, 2026-12-20)

- **Tables:** `Data tier` (Official, All data) and `Group` (from `city_groups.csv`), both disconnected; `Joins` (joins from 2010) and `Dumbbell measure` for pages 2–3. They are created by `powerbi/dax/measures.tmdl`.
- **Measures** (`powerbi/dax/measures.dax`, folders "v1.1 …"): per page, plus one live answer per page (`Answer: …`) and one how-to-read line per chart (`How to read: …`). Every measure respects the tier and the group.
- **Deneb specs** (`powerbi/deneb/`):
  - `dumbbell.json` (pages 2–3);
  - `lines-gold-or-apartment.json` (page 1), `lines-prices-since-2010.json` (page 4), `lines-groups.json` (page 6);
  - `diverging-bars.json` (page 5);
  - Home (2026-12-22): `dumbbell.json` (section 2), `dumbbell-years.json` (3), `dots-since-base.json` (4), `diverging-bars.json` (5, rewritten for the common window), `bars-groups.json` (6).
- **Section header:** `HTML frame header` (question and live answer, from the `Page question` table), one per section.
- **Home, the story page** (2026-12-21): the first screen with the new strip, "Start with a question", section 1 (Gold or apartment: Deneb chart with labelled line ends, live conclusion, a compact panel and a native ranked list whose click highlights a capital), sections 2–6 (2026-12-22: dumbbells for kilograms and years, dots for prices vs wages since the base year, bars for the last 12 months on one common window, group bars and before/after joining), the dark footer, and four hidden page stubs. Kit in `powerbi/home.md`, previews `powerbi/preview/home_*.png`. `page-0.md` and `page-1.md` describe the earlier multi-page layout.
- **Expected values:** `powerbi/smoke-test-v1.1.md`.
- **Definitions:** `docs/methodology.md`, "Version 1.1 measures".
