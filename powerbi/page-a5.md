# Page A5: sources & methodology

Four HTML blocks and no slicers. Before you start, the model must be set up as in `README.md`. The `Sources` query reads `sources.csv`, so after pulling this version, paste the new `m/Sources.pq` over the old query.

Positions are in pixels on a 1440 × 810 canvas, given as x, y, width, height (**Format > General > Properties**).

```
 0                                                                                     1440
 ┌──────────────────────────────────────────────────────────────────────────────────────┐ 0
 │ Header: eyebrow, "Sources & methodology"                       [Gold pill] [Updated] │
 ├─────────────────────────────────────────────────────────────┬────────────────────────┤ 104
 │ Sources: one row per publisher                              │ How to read this       │
 │ name (link) · used for · cities · reuse (link)              │ dashboard: 7 points    │
 │                                                             │                        │
 ├─────────────────────────────────────────────────────────────┴────────────────────────┤ 762
 │ Non-commercial note · BNR attribution · Sources & methodology link                   │
 └──────────────────────────────────────────────────────────────────────────────────────┘ 810
```

## 1. Page

1. **New page**, rename it `Sources & methodology`.
2. **Canvas settings:** Custom, 1440 × 810, vertical alignment Top.

## 2. HTML blocks

Use the HTML Content settings from `page-a.md`, section 3. Turn **Allow opening URLs** on for the sources table and the footer, because both carry links.

| Visual | Measure | x | y | w | h |
|---|---|---|---|---|---|
| Header | `HTML header A5` | 24 | 16 | 1392 | 80 |
| Sources | `HTML A5 sources` | 24 | 104 | 936 | 642 |
| How to read | `HTML A5 how to read` | 976 | 104 | 440 | 642 |
| Footer | `HTML footer A5` | 24 | 762 | 1392 | 32 |

**Since the hidden-pages round (v1.1):** the sources table has two groups (Official, All data) and needs 710 px. Page A5 is replaced by the hidden page Sources and licences (`home.md` section 12, canvas 1440 × 900); on A5 itself, at 642 px, the table's last rows are cut.

## 3. What each block shows

### Sources

The sources table has one row per publisher (13 rows), in the order of `sort_order`:

| Column | Shows | Link |
|---|---|---|
| Source | the publisher's name | its data page |
| Used for | gold price, exchange rates, price level, price index, net wage, minimum wage or inflation | – |
| Cities | the capitals the data is used for, `all cities`, or `all except Sarajevo` | – |
| Reuse | the terms in a few words: attribution or CC BY 4.0 | the licence or terms page |

**Where the rows come from:** `scripts/build_sources.py` reads the source names behind every published value and matches each to a publisher in `data/curated/source_publishers.csv`.
- A new source that matches no publisher stops the weekly run, so nothing is published without its reuse terms.
- Bucharest's BIS series isn't listed while it is under review, because none of its values are published.

### How to read this dashboard

Seven fixed points in plain language:
1. the two yardsticks (index ÷ index, both 100 at the start);
2. the starting year;
3. index-only cities;
4. Bucharest and Tirana;
5. take-home pay and calculated net wages;
6. what sets the confidence rating;
7. updates and dates.

The text quotes Skopje's 53 as an example. If that number changes a lot after a data update, edit the example in the measure.

### Footer

- the non-commercial note (our own rule, not a BNR requirement);
- "All values in EUR";
- the BNR attribution;
- the repo link.

## 4. Check

- The table shows 13 rows and ends with the Kosovo Agency of Statistics (KAS).
- Every name and every reuse label opens its page in a new tab, once **Allow opening URLs** is on.
