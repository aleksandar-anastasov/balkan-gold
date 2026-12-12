"""Build the quarterly apartment price table (EUR/m2 per capital) from fetched levels, indices and anchors.

Inputs (data/processed unless noted):
    apartment_level_<city>.csv            measured levels (Podgorica, Sofia, Belgrade)
    apartment_index*.csv                  official indices (BIS capitals, Pristina)
    fx.csv                                monthly average rates, for levels published in local currency
    data/curated/anchors.csv              one reviewed EUR/m2 figure per city without a scripted level

Rules (CLAUDE.md, docs/methodology.md):
    - A city with a measured level source uses it; an anchor for such a city is an error.
    - Half-year values are spread over their two quarters and flagged is_estimated.
    - Sofia: measured to 2014-Q4, then chained to the BIS index assuming no change 2014-Q4 -> 2015-Q1.
    - A city with an anchor: level = anchor x index / index at the anchor period, all is_estimated
      except a quarter that is itself the anchor period.
    - A city with no level source and no anchor is skipped, not failed.

Output: data/processed/apartment_prices.csv
"""

from __future__ import annotations

import re
import sys
from dataclasses import dataclass

import pandas as pd

from common import CURATED_DIR, PROCESSED_DIR, CheckFailed, check, log, setup_logging, write_processed

CAPITALS = ["Skopje", "Belgrade", "Sofia", "Zagreb", "Ljubljana", "Bucharest", "Athens", "Tirana", "Sarajevo",
            "Podgorica", "Pristina"]
FIRST_QUARTER = pd.Period("2010Q1", freq="Q")
ANCHOR_COLUMNS = ["city", "eur_per_m2", "period", "basis", "source_name", "source_url", "published_date",
                  "confidence", "notes"]
ANCHOR_BASES = {"transactions", "asking", "new dwellings"}
ANCHOR_CONFIDENCE = {"High", "Medium", "Low"}
PERIOD_FORMAT = re.compile(r"^(\d{4})(?:-(Q[1-4]|H[12]))?$")
PLAUSIBLE_EUR_PER_M2 = (200, 15_000)
LOCAL_CURRENCY = {"Belgrade": "RSD"}


@dataclass(frozen=True)
class Chain:
    """Measured levels end, an index without overlap continues: assume no change across the gap."""
    last_measured: pd.Period
    first_index: pd.Period


CHAINS = {"Sofia": Chain(pd.Period("2014Q4", freq="Q"), pd.Period("2015Q1", freq="Q"))}

OUTPUT_COLUMNS = ["city", "period", "period_start", "period_end", "eur_per_m2", "is_estimated", "method",
                  "level_source", "index_series_key"]


def quarters_in(period: str) -> pd.PeriodIndex:
    """Quarters covered by '2025', '2025-H2' or '2025-Q3'."""
    match = PERIOD_FORMAT.match(period)
    check(match is not None, f"unrecognised period {period!r} (use YYYY, YYYY-H1/H2 or YYYY-Q1..Q4)")
    year, part = int(match[1]), match[2]
    if part is None:
        return pd.period_range(f"{year}Q1", f"{year}Q4", freq="Q")
    if part.startswith("H"):
        first = 1 if part == "H1" else 3
        return pd.period_range(f"{year}Q{first}", f"{year}Q{first + 1}", freq="Q")
    return pd.PeriodIndex([pd.Period(f"{year}{part}", freq="Q")])


def read_csv(name: str) -> pd.DataFrame:
    path = PROCESSED_DIR / name
    check(path.exists(), f"missing input {name}: run its fetch script first")
    return pd.read_csv(path, dtype={"period": "string", "series_key": "string"},
                       parse_dates=["period_start", "period_end"])


def load_indices() -> pd.DataFrame:
    frames = [read_csv(path.name) for path in sorted(PROCESSED_DIR.glob("apartment_index*.csv"))
              if "series" not in path.name]
    indices = pd.concat(frames, ignore_index=True)
    indices["quarter"] = indices["period_start"].dt.to_period("Q")
    check(not indices.duplicated(["city", "quarter"]).any(), "indices: more than one index per city and quarter")
    return indices


def load_anchors() -> pd.DataFrame:
    anchors = pd.read_csv(CURATED_DIR / "anchors.csv", dtype=str, keep_default_na=False)
    check(list(anchors.columns) == ANCHOR_COLUMNS, f"anchors.csv: columns must be {ANCHOR_COLUMNS}")
    for row in anchors.itertuples():
        label = f"anchors.csv row for {row.city!r}"
        check(row.city in CAPITALS, f"{label}: not one of the 11 capitals")
        check(all(getattr(row, c).strip() for c in ANCHOR_COLUMNS if c != "notes"), f"{label}: empty required field")
        check(float(row.eur_per_m2) > 0, f"{label}: eur_per_m2 must be positive")
        check(row.basis in ANCHOR_BASES, f"{label}: basis must be one of {sorted(ANCHOR_BASES)}")
        check(row.confidence in ANCHOR_CONFIDENCE, f"{label}: confidence must be one of {sorted(ANCHOR_CONFIDENCE)}")
        check(row.source_url.startswith(("https://", "http://")), f"{label}: source_url must be a URL")
        pd.Timestamp(row.published_date)  # raises on a malformed date
        quarters_in(row.period)
    check(anchors["city"].is_unique, "anchors.csv: one anchor per city")
    anchors["eur_per_m2"] = anchors["eur_per_m2"].astype(float)
    return anchors


def to_eur(levels: pd.DataFrame, city: str, fx: pd.DataFrame) -> pd.Series:
    """Convert a local-currency level at the average monthly rate of the same period."""
    currency = LOCAL_CURRENCY.get(city)
    if currency is None:
        return levels["eur_per_m2"]
    column = f"{currency.lower()}_per_m2"
    monthly = fx[(fx["currency"] == currency) & (fx["period_type"] == "month")]
    rates = []
    for row in levels.itertuples():
        window = monthly[(monthly["period_start"] >= row.period_start) & (monthly["period_end"] <= row.period_end)]
        expected_months = (row.period_end.year - row.period_start.year) * 12 + row.period_end.month - row.period_start.month + 1
        check(len(window) == expected_months, f"{city}: {currency} rates incomplete for {row.period}")
        rates.append(window["units_per_eur"].mean())
    return levels[column] / pd.Series(rates, index=levels.index)


def measured_quarters(city: str, fx: pd.DataFrame) -> pd.DataFrame:
    """Quarterly rows from a measured level file: quarters as published, half-years spread over two quarters."""
    levels = read_csv(f"apartment_level_{city.lower()}.csv")
    levels = levels[levels["period_type"].isin(["quarter", "half_year"])].copy()
    levels["eur"] = to_eur(levels, city, fx)
    source = levels["source_name"].iloc[0]

    rows = []
    for row in levels.itertuples():
        quarters = pd.period_range(row.period_start, row.period_end, freq="Q")
        for quarter in quarters:
            rows.append({"quarter": quarter, "eur_per_m2": row.eur, "is_estimated": row.period_type != "quarter",
                         "method": "measured" if row.period_type == "quarter" else "half-year average",
                         "level_source": source, "index_series_key": pd.NA, "is_quarterly": row.period_type == "quarter"})
    table = pd.DataFrame(rows)
    # Where a quarter is both published itself and covered by a half-year, the quarter wins.
    table = table.sort_values("is_quarterly").drop_duplicates("quarter", keep="last").drop(columns="is_quarterly")
    return table[table["quarter"] >= FIRST_QUARTER].sort_values("quarter").reset_index(drop=True)


def chain_to_index(city: str, measured: pd.DataFrame, indices: pd.DataFrame, chain: Chain) -> pd.DataFrame:
    index = indices[indices["city"] == city].set_index("quarter")
    check(chain.last_measured in set(measured["quarter"]), f"{city}: chain needs a measured {chain.last_measured}")
    check(chain.first_index in index.index, f"{city}: chain needs an index value for {chain.first_index}")
    check(index.index.min() == chain.first_index, f"{city}: index now starts {index.index.min()}, chain assumes {chain.first_index}")
    base_level = measured.loc[measured["quarter"] == chain.last_measured, "eur_per_m2"].iloc[0]
    base_index = index.loc[chain.first_index, "index_value"]
    later = index[index.index >= chain.first_index]
    chained = pd.DataFrame({
        "quarter": later.index,
        "eur_per_m2": base_level * later["index_value"].to_numpy() / base_index,
        "is_estimated": True,
        "method": f"chained to index, no change assumed {chain.last_measured}->{chain.first_index}",
        "level_source": measured["level_source"].iloc[0],
        "index_series_key": later["series_key"].to_numpy(),
    })
    return pd.concat([measured[measured["quarter"] <= chain.last_measured], chained], ignore_index=True)


def from_anchor(anchor: pd.Series, indices: pd.DataFrame) -> pd.DataFrame:
    city = anchor["city"]
    anchor_quarters = quarters_in(anchor["period"])
    single_quarter = len(anchor_quarters) == 1
    source = f"Anchor: {anchor['source_name']} ({anchor['period']}, {anchor['basis']})"
    index = indices[indices["city"] == city].set_index("quarter")
    if index.empty:
        log.info("%s: anchor without an index, only the anchor period is published", city)
        return pd.DataFrame({"quarter": anchor_quarters, "eur_per_m2": anchor["eur_per_m2"],
                             "is_estimated": not single_quarter, "method": "anchor",
                             "level_source": source, "index_series_key": pd.NA})

    missing = anchor_quarters.difference(index.index)
    check(missing.empty, f"{city}: index has no value for anchor quarters {', '.join(map(str, missing))}")
    anchor_index = index.loc[anchor_quarters, "index_value"].mean()
    span = index[index.index >= FIRST_QUARTER]
    derived = pd.DataFrame({
        "quarter": span.index,
        "eur_per_m2": anchor["eur_per_m2"] * span["index_value"].to_numpy() / anchor_index,
        "is_estimated": True,
        "method": "anchor + index",
        "level_source": source,
        "index_series_key": span["series_key"].to_numpy(),
    })
    if single_quarter:
        derived.loc[derived["quarter"] == anchor_quarters[0], ["is_estimated", "method"]] = [False, "anchor"]
    return derived


def validate(city: str, table: pd.DataFrame) -> None:
    low, high = PLAUSIBLE_EUR_PER_M2
    check(table["quarter"].is_unique, f"{city}: duplicate quarters")
    check(table["eur_per_m2"].between(low, high).all(), f"{city}: EUR/m2 outside {low}-{high}")
    expected = pd.period_range(table["quarter"].min(), table["quarter"].max(), freq="Q")
    missing = expected.difference(pd.PeriodIndex(table["quarter"]))
    check(missing.empty, f"{city}: gaps at {', '.join(map(str, missing))}")


def build() -> pd.DataFrame:
    fx = read_csv("fx.csv")
    indices = load_indices()
    anchors = load_anchors().set_index("city", drop=False)
    measured_cities = {path.stem.removeprefix("apartment_level_").capitalize()
                       for path in PROCESSED_DIR.glob("apartment_level_*.csv")}
    conflicts = measured_cities & set(anchors.index)
    check(not conflicts, f"anchors.csv: {sorted(conflicts)} already have a measured level source")

    tables = []
    for city in CAPITALS:
        if city in measured_cities:
            table = measured_quarters(city, fx)
            if city in CHAINS:
                table = chain_to_index(city, table, indices, CHAINS[city])
        elif city in anchors.index:
            table = from_anchor(anchors.loc[city], indices)
        else:
            log.info("%s: no level source and no anchor yet, skipped", city)
            continue
        validate(city, table)
        table.insert(0, "city", city)
        tables.append(table)
        log.info("%s: %d quarters %s to %s, %d estimated", city, len(table), table["quarter"].min(),
                 table["quarter"].max(), int(table["is_estimated"].sum()))

    prices = pd.concat(tables, ignore_index=True)
    prices["period"] = prices["quarter"].map(lambda q: f"{q.year}-Q{q.quarter}")
    prices["period_start"] = prices["quarter"].map(lambda q: q.start_time.date())
    prices["period_end"] = prices["quarter"].map(lambda q: q.end_time.normalize().date())
    prices["eur_per_m2"] = prices["eur_per_m2"].round(2)
    return prices[OUTPUT_COLUMNS]


def main() -> int:
    setup_logging()
    try:
        prices = build()
    except (CheckFailed, ValueError) as failure:
        log.error("Build failed, nothing written: %s", failure)
        return 1
    write_processed({"apartment_prices.csv": prices})
    return 0


if __name__ == "__main__":
    sys.exit(main())
