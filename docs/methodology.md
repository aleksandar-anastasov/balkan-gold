# Methodology

Draft. Filled in during the data build (Phase 2).

## Measures
## Apartment prices

`scripts/build.py` produces quarterly EUR/m² series per capital (`data/processed/apartment_prices.csv`).

- **Two price lines per city**, never mixed: `price_type = sales` (official or recorded transaction prices) and `price_type = asking` (published listing-based prices). A city may have one, both or neither.
- **One primary source per line, optionally one cross-check** (`source_role = primary | crosscheck`). The dashboard shows primary rows; cross-check rows exist only to test them.
- Each scripted source declares its line in `build.py` (`MEASURED_LINES` for level files, `INDEX_PRICE_TYPE` for indices); an undeclared source stops the build. An anchor is only carried by an index of the same price type. The Athens index is built from bank valuations of financed flats; it is classed as sales, the closer of the two.
- **Cross-check QA.** `scripts/qa_crosscheck.py` compares the two roles for every city, price type and quarter they share and writes `qa/crosscheck_<date>.md`. A gap above 10% (crosscheck / primary − 1) is flagged for review; it does not stop the run.

- **Measured levels** (Podgorica, Sofia to 2014, Belgrade) are used as published. Values in local currency are converted at the average monthly rate of the same period. A half-year value is applied to both of its quarters and flagged `is_estimated`.
- **Anchors.** Where no level source is reachable by script, one reviewed figure per city line (city, price_type, source_role) in `data/curated/anchors.csv` sets the level. The city's official index of the same price type carries it to every other quarter: level(q) = anchor × index(q) / index(anchor period), where index(anchor period) is the average of the index over the anchor's quarters. Every derived quarter is `is_estimated`; only an anchor given for a single quarter is not. A city with an anchor but no index shows the anchor period only. Cities with neither are left out until an anchor is added.

### Sofia

- 2010-Q1 to 2014-Q4: NSI average market prices of dwellings for Sofia (capital), BGN/m², from the quarterly releases. Converted to EUR at the fixed rate 1.95583 BGN = 1 EUR.
- From 2015-Q1: the BIS residential property price index for Sofia (NSI, all dwellings) carries the level forward.
- The two series do not overlap. They are chained at the 2014-Q4 → 2015-Q1 boundary assuming no price change between those two quarters: the 2015-Q1 level equals the 2014-Q4 level, and later quarters follow the index. 2015-Q1 and every later quarter are flagged `is_estimated`.

## Salaries (gross to net)
## Gold and exchange rates
## Inflation
## Confidence rating
## Known limitations

- Sofia, 2010-Q1 and 2010-Q2: NSI published the same average price, 1,558.33 BGN/m², for both quarters (index 100.0). It is kept exactly as published.
