"""Build the quarterly apartment price table (EUR/m2 per capital) from fetched levels, indices and anchors.

Each city has up to two price lines, kept apart and never mixed:
    sales   official or recorded transaction prices
    asking  published listing-based prices
and each line has one primary source plus, optionally, one cross-check source (source_role).

Inputs (data/processed unless noted):
    apartment_level_<city>.csv            measured levels (Podgorica, Sofia, Belgrade); line in MEASURED_LINES
    apartment_index*.csv                  official indices (BIS capitals, Pristina); price type in INDEX_PRICE_TYPE
    fx.csv                                monthly average rates, for levels published in local currency
    data/curated/anchors.csv              one reviewed EUR/m2 figure per city line without a scripted level

Rules (CLAUDE.md, docs/methodology.md):
    - A line with a measured level source uses it; an anchor for the same line is an error.
    - Half-year values are spread over their two quarters and flagged is_estimated.
    - Sofia: measured to 2014-Q4, then chained to the BIS index assuming no change 2014-Q4 -> 2015-Q1.
    - An anchored line: level = anchor x index / index at the anchor period, using an index of the same
      price type; all is_estimated except a quarter that is itself the anchor period.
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
PRICE_TYPES = ["sales", "asking"]
SOURCE_ROLES = ["primary", "crosscheck"]
FIRST_QUARTER = pd.Period("2010Q1", freq="Q")
ANCHOR_COLUMNS = ["city", "price_type", "source_role", "eur_per_m2", "period", "basis", "source_name",
                  "source_url", "published_date", "confidence", "notes"]
ANCHOR_BASES = {"transactions", "asking", "new dwellings"}
BASIS_PRICE_TYPE = {"transactions": "sales", "asking": "asking"}  # "new dwellings" can be either
ANCHOR_CONFIDENCE = {"High", "Medium", "Low"}
PERIOD_FORMAT = re.compile(r"^(\d{4})(?:-(Q[1-4]|H[12]))?$")
PLAUSIBLE_EUR_PER_M2 = (200, 15_000)
LOCAL_CURRENCY = {"Belgrade": "RSD"}


@dataclass(frozen=True, order=True)
class Line:
    city: str
    price_type: str
    source_role: str

    def __str__(self) -> str:
        return f"{self.city} {self.price_type} {self.source_role}"


# Price line fed by each measured level file apartment_level_<city>.csv.
MEASURED_LINES = {
    "Belgrade": Line("Belgrade", "sales", "primary"),    # SORS, contract prices of new dwellings
    "Sofia": Line("Sofia", "sales", "primary"),          # NSI, average market prices of dwellings
    "Podgorica": Line("Podgorica", "sales", "primary"),  # MONSTAT, prices of new dwellings sold
}

# Price type of each index series, from the price-data description in apartment_index_series*.csv.
INDEX_PRICE_TYPE = {
    "Q.GR.3.8.0.0.1.0": "sales",   # Bank of Greece: bank valuations of financed flats, closest to sales
    "Q.BG.2.1.0.1.1.0": "sales",   # NSI house price index (EU HPI regulation, transactions)
    "Q.RO.2.8.1.1.6.0": "sales",   # INS: notary-registered sales
    "Q.HR.2.1.0.1.6.0": "sales",   # DZS: all transactions
    "Q.SI.2.8.1.1.6.0": "sales",   # SURS: transaction data
    "Q.MK.2.8.0.0.1.0": "asking",  # NBRM: notices of sale published by agencies
    "ASK.IPBN02.0": "sales",       # Kosovo Agency of Statistics HPI; basis not stated in the table
}


@dataclass(frozen=True)
class Chain:
    """Measured levels end, an index without overlap continues: assume no change across the gap."""
    last_measured: pd.Period
    first_index: pd.Period


CHAINS = {Line("Sofia", "sales", "primary"): Chain(pd.Period("2014Q4", freq="Q"), pd.Period("2015Q1", freq="Q"))}

OUTPUT_COLUMNS = ["city", "price_type", "source_role", "period", "period_start", "period_end", "eur_per_m2",
                  "is_estimated", "method", "level_source", "index_series_key"]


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
    unknown = set(indices["series_key"]) - set(INDEX_PRICE_TYPE)
    check(not unknown, f"indices: no price type declared for {sorted(unknown)} (add to INDEX_PRICE_TYPE)")
    indices["price_type"] = indices["series_key"].map(INDEX_PRICE_TYPE)
    indices["quarter"] = indices["period_start"].dt.to_period("Q")
    check(not indices.duplicated(["city", "price_type", "quarter"]).any(),
          "indices: more than one index per city, price type and quarter")
    return indices


def load_anchors() -> pd.DataFrame:
    anchors = pd.read_csv(CURATED_DIR / "anchors.csv", dtype=str, keep_default_na=False)
    check(list(anchors.columns) == ANCHOR_COLUMNS, f"anchors.csv: columns must be {ANCHOR_COLUMNS}")
    for row in anchors.itertuples():
        label = f"anchors.csv row for {row.city!r}"
        check(row.city in CAPITALS, f"{label}: not one of the 11 capitals")
        check(all(getattr(row, c).strip() for c in ANCHOR_COLUMNS if c != "notes"), f"{label}: empty required field")
        check(row.price_type in PRICE_TYPES, f"{label}: price_type must be one of {PRICE_TYPES}")
        check(row.source_role in SOURCE_ROLES, f"{label}: source_role must be one of {SOURCE_ROLES}")
        check(float(row.eur_per_m2) > 0, f"{label}: eur_per_m2 must be positive")
        check(row.basis in ANCHOR_BASES, f"{label}: basis must be one of {sorted(ANCHOR_BASES)}")
        check(BASIS_PRICE_TYPE.get(row.basis, row.price_type) == row.price_type,
              f"{label}: basis {row.basis!r} does not fit price_type {row.price_type!r}")
        check(row.confidence in ANCHOR_CONFIDENCE, f"{label}: confidence must be one of {sorted(ANCHOR_CONFIDENCE)}")
        check(row.source_url.startswith(("https://", "http://")), f"{label}: source_url must be a URL")
        pd.Timestamp(row.published_date)  # raises on a malformed date
        quarters_in(row.period)
    check(not anchors.duplicated(["city", "price_type", "source_role"]).any(),
          "anchors.csv: one anchor per city, price_type and source_role")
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


def line_index(line: Line, indices: pd.DataFrame) -> pd.DataFrame:
    """The city's index of the line's price type, by quarter (empty if there is none)."""
    match = (indices["city"] == line.city) & (indices["price_type"] == line.price_type)
    return indices[match].set_index("quarter")


def chain_to_index(line: Line, measured: pd.DataFrame, indices: pd.DataFrame, chain: Chain) -> pd.DataFrame:
    index = line_index(line, indices)
    check(chain.last_measured in set(measured["quarter"]), f"{line}: chain needs a measured {chain.last_measured}")
    check(chain.first_index in index.index, f"{line}: chain needs a {line.price_type} index value for {chain.first_index}")
    check(index.index.min() == chain.first_index, f"{line}: index now starts {index.index.min()}, chain assumes {chain.first_index}")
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


def from_anchor(line: Line, anchor: pd.Series, indices: pd.DataFrame) -> pd.DataFrame:
    anchor_quarters = quarters_in(anchor["period"])
    single_quarter = len(anchor_quarters) == 1
    source = f"Anchor: {anchor['source_name']} ({anchor['period']}, {anchor['basis']})"
    index = line_index(line, indices)
    if index.empty:
        log.info("%s: anchor without a %s index, only the anchor period is published", line, line.price_type)
        return pd.DataFrame({"quarter": anchor_quarters, "eur_per_m2": anchor["eur_per_m2"],
                             "is_estimated": not single_quarter, "method": "anchor",
                             "level_source": source, "index_series_key": pd.NA})

    missing = anchor_quarters.difference(index.index)
    check(missing.empty, f"{line}: index has no value for anchor quarters {', '.join(map(str, missing))}")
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


def validate(line: Line, table: pd.DataFrame) -> None:
    low, high = PLAUSIBLE_EUR_PER_M2
    check(table["quarter"].is_unique, f"{line}: duplicate quarters")
    check(table["eur_per_m2"].between(low, high).all(), f"{line}: EUR/m2 outside {low}-{high}")
    expected = pd.period_range(table["quarter"].min(), table["quarter"].max(), freq="Q")
    missing = expected.difference(pd.PeriodIndex(table["quarter"]))
    check(missing.empty, f"{line}: gaps at {', '.join(map(str, missing))}")


def build() -> pd.DataFrame:
    fx = read_csv("fx.csv")
    indices = load_indices()
    anchors = load_anchors()
    anchor_lines = {Line(row["city"], row["price_type"], row["source_role"]): row for _, row in anchors.iterrows()}
    measured_cities = {path.stem.removeprefix("apartment_level_").capitalize()
                       for path in PROCESSED_DIR.glob("apartment_level_*.csv")}
    unmapped = measured_cities - set(MEASURED_LINES)
    check(not unmapped, f"level files without a declared price line: {sorted(unmapped)} (add to MEASURED_LINES)")
    measured_lines = {MEASURED_LINES[city]: city for city in measured_cities}
    conflicts = set(measured_lines) & set(anchor_lines)
    check(not conflicts, f"anchors.csv: {sorted(map(str, conflicts))} already have a measured level source")

    tables = []
    for city in CAPITALS:
        lines = [Line(city, price_type, role) for price_type in PRICE_TYPES for role in SOURCE_ROLES]
        lines = [line for line in lines if line in measured_lines or line in anchor_lines]
        if not lines:
            log.info("%s: no level source and no anchor yet, skipped", city)
            continue
        for line in lines:
            if line in measured_lines:
                table = measured_quarters(city, fx)
                if line in CHAINS:
                    table = chain_to_index(line, table, indices, CHAINS[line])
            else:
                table = from_anchor(line, anchor_lines[line], indices)
            validate(line, table)
            table.insert(0, "city", line.city)
            table.insert(1, "price_type", line.price_type)
            table.insert(2, "source_role", line.source_role)
            tables.append(table)
            log.info("%s: %d quarters %s to %s, %d estimated", line, len(table), table["quarter"].min(),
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
