# Storyboard, version 1.1

Agreed 2026-12-20. The model and measures come first; page layouts follow.

## Seven questions

1. **Gold or apartment?** Which would have kept its value better since 2010?
2. **Kilograms of gold for 70 m², then vs now.**
3. **Years of average and of minimum salary for 70 m², then vs now.**
4. **Prices since 2010 vs wages and inflation.**
5. **The last 12 months** (since Q4 2025).
6. **Groups:** EU / non-EU, NATO / non-NATO, uses the euro / non-euro, by membership today; and before vs after joining.
7. **Trust and sources.**

## Pages

| # | Page | Answers |
|---|---|---|
| 0 | Home: headline, map, three live numbers, links to the questions | 1, 2, 4 |
| 1 | Gold or apartment | 1 |
| 2 | Kilograms of gold | 2 |
| 3 | Years of salary | 3 |
| 4 | Prices since 2010 (today's A3 chart, upgraded) | 4 |
| 5 | Last 12 months | 5 |
| 6 | Groups | 6 |
| 7 | City profile | all, for one city |
| 8 | Sources & how to read | 7 |

## On every page

- The question as the title.
- A live one-sentence answer.
- The Official / All data toggle: Official by default; All-data points drawn hollow or dashed.
- A group filter.
- A synced city highlight.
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
  - `diverging-bars.json` (page 5).
- **Frame** (pages 1–8): `HTML frame header` (question and live answer, from the `Page question` table), `HTML frame footer`, the Data tier toggle and the Group filter, synced across pages 1–8 (`powerbi/page-0.md`, section 6).
- **Page 0, Home** (final design, 2026-12-20): headline and subline on the left, the map as the canvas background (`powerbi/assets/`, from `scripts/make_map.py`), three live numbers in a strip, invisible native buttons for navigation. Always Official data for all capitals; no toggle or group filter. Kit in `powerbi/page-0.md`, previews in `powerbi/preview/`. Top left: the 2DATAiL mark and wordmark with an "Updated" pill (latest gold week).
- **Page 1, Gold or apartment** (2026-12-20): the frame; a Deneb chart of the apartment € index against the gold € index, the group median by default and the highlighted capital when one is chosen, with the gap shaded and both line ends labelled; a live conclusion and how-to-read line under it; a side panel with the group's count of capitals cheaper in gold and the median price in gold. Kit in `powerbi/page-1.md`.
- **Expected values:** `powerbi/smoke-test-v1.1.md`.
- **Definitions:** `docs/methodology.md`, "Version 1.1 measures".
