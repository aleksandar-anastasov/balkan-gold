"""Build the quarterly apartment price table (EUR/m2 per capital) from fetched levels, indices and anchors.

Each city has up to two price lines, kept apart and never mixed:
    sales   official or recorded transaction prices
    asking  published listing-based prices
and each line has one primary source plus, optionally, one cross-check source (source_role).

Inputs (data/processed unless noted):
    apartment_level_<source>.csv          measured levels; line per source in MEASURED_LINES. Sources whose published
                                          reuse terms are unclear are read from data/unpublished (common.UNPUBLISHED_SOURCES)
    apartment_index*.csv                  official indices (BIS, Pristina); price type in INDEX_PRICE_TYPE
    fx.csv                                monthly average rates, for levels published in local currency
    data/curated/anchors.csv              one reviewed EUR/m2 figure per city line without a scripted level
    apartment_anchor_<source>.csv         scripted anchors (same columns), one row per published report; the newest
                                          row whose quarters the line's index covers is used (Ljubljana, GURS)
    apartment_points_deloitte.csv         All-data tier: Deloitte Property Index figures as published (ALL_DATA_*)

Rules (CLAUDE.md, docs/methodology.md):
    - A line with a measured level source uses it; an anchor for the same line is an error.
    - Half-year values are spread over their two quarters and flagged is_estimated, except on a line whose source
      is half-yearly throughout (HALF_YEARLY_LINES): there each half-year is the measurement itself.
    - Sofia: measured to 2014-Q4, then chained to the BIS index assuming no change 2014-Q4 -> 2015-Q1.
    - Belgrade: the measured span (2019-2024) is carried back to 2010 and forward to the latest quarter by the
      index (BIS Belgrade from 2017, extended before 2017 by the Serbian national index).
    - Indices are converted to EUR terms on load (INDEX_CURRENCY): index / average units per EUR of the quarter.
    - An anchored line: level = anchor x index / index at the anchor period, using an index of the same
      price type; all is_estimated except a quarter that is itself the anchor period.
    - Index-only lines (INDEX_ONLY_LINES: no official level with a matching basis) publish the index alone, with
      eur_per_m2 empty and status "index only".
    - Recorded-point lines (RECORDED_POINT_LINES) take several anchors.csv rows, each published for its own
      quarters only: no index carries them and nothing is interpolated between them.
    - Every line except recorded points gets index_value: value / average of the line's first year x 100.
    - A city with no level source, no anchor and no index-only declaration is skipped, not failed.
    - An unpublished source may only be a cross-check: its rows go to data/unpublished, never to data/processed.
    - Two tiers, never mixed (column tier): "official" lines follow every rule above; "all_data" lines (CLAUDE.md,
      All-data tier) come from aggregate non-official sources, are capped Low, never headline a city and fail soft.

Outputs: data/processed/apartment_prices.csv, data/unpublished/apartment_prices_unpublished.csv
"""

from __future__ import annotations

import re
import sys
from dataclasses import dataclass

import pandas as pd

from common import (CURATED_DIR, PROCESSED_DIR, UNPUBLISHED_DIR, UNPUBLISHED_SOURCES, CheckFailed, check, log,
                    clear_soft_failure, record_soft_failure, setup_logging, write_processed)

CAPITALS = ["Skopje", "Belgrade", "Sofia", "Zagreb", "Ljubljana", "Bucharest", "Athens", "Tirana", "Sarajevo",
            "Podgorica", "Pristina"]
PRICE_TYPES = ["sales", "asking"]
SOURCE_ROLES = ["primary", "crosscheck"]
FIRST_QUARTER = pd.Period("2010Q1", freq="Q")
ANCHOR_COLUMNS = ["city", "price_type", "source_role", "eur_per_m2", "period", "basis", "source_name",
                  "source_url", "published_date", "confidence", "notes"]
# anchors.csv adds the tier: "official" anchors set an Official line's level; "all_data" anchors (decision
# 2026-12-21) give an All-data € level to a city whose Official line is index-only, carried by that index.
ANCHOR_FILE_COLUMNS = ANCHOR_COLUMNS + ["tier"]
ANCHOR_BASES = {"transactions", "median, used flats", "asking", "new dwellings", "bank valuations"}
BASIS_PRICE_TYPE = {"transactions": "sales", "median, used flats": "sales", "bank valuations": "sales",
                    "asking": "asking"}  # "new dwellings": either
ANCHOR_CONFIDENCE = {"High", "Medium", "Low"}
PERIOD_FORMAT = re.compile(r"^(\d{4})(?:-(Q[1-4]|H[12]))?$")
PLAUSIBLE_EUR_PER_M2 = (200, 15_000)
# Level files in local currency, by source. A row with no local value (Zagreb from 2023, after the euro) uses
# the file's eur_per_m2.
LOCAL_CURRENCY = {"belgrade": "RSD", "sarajevo": "BAM", "zagreb": "HRK", "zagreb_mpgi": "HRK"}
TIERS = ["official", "all_data"]


@dataclass(frozen=True, order=True)
class Line:
    city: str
    price_type: str
    source_role: str
    tier: str = "official"

    def __str__(self) -> str:
        suffix = "" if self.tier == "official" else f" ({self.tier})"
        return f"{self.city} {self.price_type} {self.source_role}{suffix}"


# Price line fed by each measured level file apartment_level_<source>.csv.
# RGZ becomes Belgrade's primary (and SORS its cross-check) only once RGZ confirms reuse; see UNPUBLISHED_SOURCES.
MEASURED_LINES = {
    "belgrade": Line("Belgrade", "sales", "primary"),         # SORS, contract prices of new dwellings
    "belgrade_rgz": Line("Belgrade", "sales", "crosscheck"),  # RGZ Table 10, inner urban area, recorded sales
    "sofia": Line("Sofia", "sales", "primary"),               # NSI, average market prices of dwellings
    "podgorica": Line("Podgorica", "sales", "primary"),       # MONSTAT, prices of new dwellings sold
    "sarajevo": Line("Sarajevo", "sales", "primary"),         # FZS, prices of sold new dwellings (first results)
    "zagreb": Line("Zagreb", "sales", "primary"),             # DZS table 3.1.8, new dwellings sold, half-yearly
    "zagreb_mpgi": Line("Zagreb", "sales", "crosscheck"),     # MPGI table 3.2, median of all flats sold, annual
}

# Lines whose source publishes half-years only: the half-year is measured, not an estimate of its quarters.
HALF_YEARLY_LINES = {Line("Zagreb", "sales", "primary")}
# Lines whose source publishes years only: the year is measured, spread over its four quarters.
ANNUAL_LINES = {Line("Zagreb", "sales", "crosscheck")}

# Measured lines whose span is carried back to 2010 and forward to the latest index quarter.
EXTEND_WITH_INDEX = {Line("Belgrade", "sales", "primary")}

# Caps on the confidence rating of a city's price line (docs/sources.md, Final source matrix): Low for asking
# prices; Medium for new-build only, valuations, a level carried by an index, or a series starting after 2010.
CONFIDENCE_CAPS = {
    ("Skopje", "asking"): "Low",        # asking prices (NBRM notices of sale)
    ("Belgrade", "sales"): "Medium",    # new dwellings, level 2019-2024 only; 2010-2016 from the national index
    ("Sofia", "sales"): "Medium",       # measured to 2014, then chained to the BIS index (no-change assumption)
    ("Zagreb", "sales"): "Medium",      # new dwellings only
    ("Ljubljana", "sales"): "Medium",   # one scripted anchor (GURS median, used flats) carried by the index
    ("Athens", "sales"): "Medium",      # index built from bank valuations, not transactions
    ("Sarajevo", "sales"): "Medium",    # new dwellings only, canton, from 2015
    ("Podgorica", "sales"): "Medium",   # new dwellings only
}

# Caps on the rating of a line's index since 2010. Only what limits the trend itself counts: an anchor sets the
# level, not the movement, so anchored lines are not capped here.
INDEX_CONFIDENCE_CAPS = {
    ("Skopje", "asking"): "Low",        # asking prices
    ("Belgrade", "sales"): "Medium",    # 2010-2016 from the national new-flats index, series break at 2017
    ("Sofia", "sales"): "Medium",       # chained 2014-Q4 -> 2015-Q1 assuming no change
    ("Zagreb", "sales"): "Medium",      # new dwellings only
    ("Athens", "sales"): "Medium",      # bank valuations
    ("Sarajevo", "sales"): "Medium",    # new dwellings only, small samples
    ("Podgorica", "sales"): "Medium",   # new dwellings only
}

# Lines published as their official index only: no official EUR level with a matching basis exists (decision
# 2026-12-19, option A). eur_per_m2 stays empty; status "index only".
INDEX_ONLY_LINES = {
    Line("Bucharest", "sales", "primary"),  # INS notary-registered sales, existing flats
    Line("Athens", "sales", "primary"),     # Bank of Greece valuations
    Line("Pristina", "sales", "primary"),   # KAS registered transactions, Pristina region, from 2018
    Line("Skopje", "asking", "primary"),    # NBRM asking-price index; NBRM publishes no level (2026-12-19)
}
INDEX_ONLY_NOTE = "no official level with a matching basis"
# The basis of an index that readers could mistake for asking prices, added to the line's note after "; index: " and
# shown by the dashboard next to the city ([Index basis note]).
INDEX_BASIS_NOTES = {
    Line("Bucharest", "sales", "primary"): "sales of existing flats, quality-adjusted (INS), not asking prices",
}

# Lines held back pending review: rows are kept with status "under review" and no values (no EUR level, no
# index), so every measure stays blank until the review is closed (docs/methodology.md, Known limitations).
UNDER_REVIEW_LINES: dict[Line, str] = {}
# Bucharest was held back 2026-12-19 (gap with listing prices) and approved into Official on 2026-12-22 for the
# index-based measures: the gap is a basis difference, named in the line's note (INDEX_BASIS_NOTES).

# Lines made of recorded points only (anchors.csv, several rows per line): each point is published for its own
# quarters, never carried by an index or interpolated between points. Unused: AREC (Skopje sales) was rejected on
# 2026-12-19 (reports have no text layer, "all rights reserved"); kept for a future source.
RECORDED_POINT_LINES = {Line("Skopje", "sales", "primary")}

# The line the dashboard headlines when a city has more than one primary line (the others are shown beside it).
# Only takes effect if Skopje ever gets a second primary line.
HEADLINE_PRICE_TYPE = {"Skopje": "asking"}

# Type badge of each price line, shown next to every EUR level (docs/sources.md, Final source matrix).
PRICE_BADGES = {"sales", "new-build sales", "valuation", "survey", "asking", "sales, recorded points"}
LINE_BADGES = {
    Line("Skopje", "asking", "primary"): "asking",
    Line("Skopje", "sales", "primary"): "sales, recorded points",
    Line("Belgrade", "sales", "primary"): "new-build sales",
    Line("Belgrade", "sales", "crosscheck"): "sales",          # RGZ, all flats sold, inner urban area
    Line("Sofia", "sales", "primary"): "sales",
    Line("Zagreb", "sales", "primary"): "new-build sales",
    Line("Zagreb", "sales", "crosscheck"): "sales",            # MPGI, median of all flats sold
    Line("Ljubljana", "sales", "primary"): "sales",
    Line("Bucharest", "sales", "primary"): "sales",
    Line("Athens", "sales", "primary"): "valuation",
    Line("Sarajevo", "sales", "primary"): "new-build sales",
    Line("Podgorica", "sales", "primary"): "new-build sales",
    Line("Pristina", "sales", "primary"): "sales",
}
assert set(LINE_BADGES.values()) <= PRICE_BADGES

# All-data tier (decision 2026-12-20): Deloitte Property Index figures, as published (no conversion, no rounding).
ALL_DATA_POINTS_FILE = "apartment_points_deloitte.csv"
# Cities whose Deloitte figures are published as recorded points (one value per year, not carried by an index),
# with the years used (None = every edition). Every edition is kept (decision 2026-12-20): the latest edition gives
# the current point, earlier editions stay as history. Tirana and Bucharest: the only € level (Bucharest's official
# line stays under review); Belgrade, Ljubljana, Sarajevo: a second source next to the official level.
ALL_DATA_POINT_YEARS = {"Belgrade": None, "Ljubljana": None, "Sarajevo": None, "Tirana": None, "Bucharest": None}
# Cities whose Deloitte figure for one year anchors a series carried by the city's official index (as Ljubljana's
# GURS anchor): year of the anchor and the price type of the index that carries it.
# Empty since 2026-12-21: Athens' Deloitte new-build bid anchor was replaced by a curated asking anchor (anchors.csv).
ALL_DATA_ANCHORS: dict[str, tuple[str, str]] = {}
# Price type of the index that carries each curated All-data anchor (anchors.csv, tier all_data).
ALL_DATA_ANCHOR_INDEX = {"Skopje": "asking", "Pristina": "sales", "Athens": "sales"}
# All-data index lines (decision 2026-12-22): an index from a non-official source, published as an index only (no €
# level), for a city with no Official index. Read by the index-based measures with All data selected
# (line_use "index gap fill"). Periods may be missing (a value the source got wrong is dropped, never replaced), and
# quarters spread from a half-year or annual value are is_estimated.
ALL_DATA_INDEX_LINES = {
    Line("Tirana", "sales", "primary", "all_data"): "Bank of Albania survey on developments in the real estate market",
}
ALL_DATA_INDEX_NOTE = "All data: {source}, index only (no € level)"
ALL_DATA_CAP = "Low"  # raised to Medium in build_confidence.py only when an official level agrees
ALL_DATA_NOTE = "All data: {source}, figures as published"

# Lines the dashboard shows as annual averages (with a 4-quarter moving average for charts), because single
# quarters rest on small samples (Sarajevo: 50-60 dwellings sold in some quarters).
ANNUAL_DISPLAY = {Line("Sarajevo", "sales", "primary")}

# Price type of each index series, from the price-data description in apartment_index_series*.csv.
INDEX_PRICE_TYPE = {
    "Q.GR.3.8.0.0.1.0": "sales",   # Bank of Greece: bank valuations of financed flats, closest to sales
    "Q.BG.2.1.0.1.1.0": "sales",   # NSI house price index (EU HPI regulation, transactions)
    "Q.RO.2.8.1.1.6.0": "sales",   # INS: notary-registered sales
    "Q.HR.2.1.0.1.6.0": "sales",   # DZS: all transactions
    "Q.SI.2.8.1.1.6.0": "sales",   # SURS: transaction data
    "Q.MK.2.8.0.0.1.0": "asking",  # NBRM: notices of sale published by agencies
    "ASK.IPBN02.0": "sales",       # KAS RPPI: registered transactions (Kosovo Cadastral Agency)
    "Q.RS.6.8.0.3.6.0": "sales",   # RGZ index, Belgrade: recorded sales, hedonic
    "Q.RS.N.628": "sales",         # Serbia, whole country; extends Belgrade before 2017
    "BOA.HPI.TIRANA": "sales",     # Bank of Albania survey: prices of dwellings sold, reported by agents (All data)
}

# Currency the prices behind each index are in. Indices are converted to EUR terms on load (index / average units
# per EUR of the quarter), so a level carried by an index, and every index_value, moves with prices in EUR.
INDEX_CURRENCY = {
    "Q.GR.3.8.0.0.1.0": "EUR", "Q.BG.2.1.0.1.1.0": "BGN", "Q.RO.2.8.1.1.6.0": "RON", "Q.HR.2.1.0.1.6.0": "HRK",
    "Q.SI.2.8.1.1.6.0": "EUR", "Q.MK.2.8.0.0.1.0": "MKD", "ASK.IPBN02.0": "EUR", "Q.RS.6.8.0.3.6.0": "RSD",
    "Q.RS.N.628": "RSD",
    # BoA's texts say it calculates the index in lek from prices quoted mainly in euros. Decided by data on 2026-12-22:
    # against Deloitte's Tirana points (2024 -> 2025, the only common span), the series read as euro is closer
    # (+17.2% vs +19.4% read as lek, Deloitte +5.0%), and as lek it would give x5.0 in EUR since 2013, far above
    # market levels. So it is used as published, not converted (docs/methodology.md).
    "BOA.HPI.TIRANA": "EUR",
}
# Currencies replaced by the euro: after their last fx.csv month, prices carry on at the legal conversion rate.
EURO_CONVERSION_RATES = {"HRK": 7.53450, "BGN": 1.95583}


@dataclass(frozen=True)
class IndexExtension:
    """A wider index carries a city's index back before its first quarter, chained at that quarter."""
    source_city: str
    method: str
    has_break: bool  # the wider index itself changes source or coverage before the chaining quarter


# BIS documentation of the Serbia series (pp_selected_documentation.pdf): new flats nationwide to 2016-Q4,
# new and existing flats nationwide (RGZ) from 2017-Q1. Quarters taken from it cross that break.
INDEX_EXTENSIONS = {("Belgrade", "sales"): IndexExtension(
    "Serbia", "trend from Serbian national new-flats index (wider than Belgrade; series break at 2017)", has_break=True)}


@dataclass(frozen=True)
class Chain:
    """Measured levels end, an index without overlap continues: assume no change across the gap."""
    last_measured: pd.Period
    first_index: pd.Period


# All-data anchors carried by an index of another price type (a bid-price level moved by a valuation index).
INDEX_PRICE_TYPE_FOR_LINE = {Line(city, "asking", "primary", "all_data"): index_type
                             for city, index_type in ALL_DATA_ANCHOR_INDEX.items()}

CHAINS = {Line("Sofia", "sales", "primary"): Chain(pd.Period("2014Q4", freq="Q"), pd.Period("2015Q1", freq="Q"))}

OUTPUT_COLUMNS = ["city", "price_type", "source_role", "tier", "price_badge", "is_headline", "status", "period",
                  "period_start", "period_end", "eur_per_m2", "is_estimated", "method", "level_source",
                  "index_series_key", "index_source", "index_value", "index_base_year", "confidence_cap",
                  "crosses_series_break", "eur_per_m2_ma4", "eur_per_m2_year_avg", "year_quarters", "display_basis",
                  "note", "line_use"]

# What each row is for (column line_use). The dashboard's Official view reads "headline" rows; its All-data view adds
# "gap fill" rows, the All-data line of a city whose headline has no € level (Athens, Bucharest, Tirana). "second
# source" rows (All data next to an Official level) are markers only, never part of a city's value.
LINE_USES = {"headline", "gap fill", "index gap fill", "second source", "cross-check", "other line"}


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


def quarterly_units_per_eur(fx: pd.DataFrame, currency: str, quarters: pd.Series) -> pd.Series:
    """Average units per EUR of each quarter from the monthly rates; 1 for EUR."""
    if currency == "EUR":
        return pd.Series(1.0, index=quarters.index)
    monthly = fx[(fx["currency"] == currency) & (fx["period_type"] == "month")]
    monthly = monthly.assign(quarter=monthly["period_start"].dt.to_period("Q"))
    by_quarter = monthly.groupby("quarter")["units_per_eur"].agg(["mean", "size"])
    rates = []
    for quarter in quarters:
        if quarter in by_quarter.index:
            check(by_quarter.loc[quarter, "size"] == 3, f"indices: {currency} rates incomplete for {quarter}")
            rates.append(by_quarter.loc[quarter, "mean"])
        else:
            check(currency in EURO_CONVERSION_RATES and quarter > by_quarter.index.max(),
                  f"indices: no {currency} rate for {quarter}")
            rates.append(EURO_CONVERSION_RATES[currency])
    return pd.Series(rates, index=quarters.index)


def load_indices(fx: pd.DataFrame) -> pd.DataFrame:
    frames = [read_csv(path.name) for path in sorted(PROCESSED_DIR.glob("apartment_index*.csv"))
              if "series" not in path.name]
    indices = pd.concat(frames, ignore_index=True)
    unknown = set(indices["series_key"]) - set(INDEX_PRICE_TYPE)
    check(not unknown, f"indices: no price type declared for {sorted(unknown)} (add to INDEX_PRICE_TYPE)")
    no_currency = set(indices["series_key"]) - set(INDEX_CURRENCY)
    check(not no_currency, f"indices: no currency declared for {sorted(no_currency)} (add to INDEX_CURRENCY)")
    indices["price_type"] = indices["series_key"].map(INDEX_PRICE_TYPE)
    indices["quarter"] = indices["period_start"].dt.to_period("Q")
    for series_key, rows in indices.groupby("series_key"):
        rates = quarterly_units_per_eur(fx, INDEX_CURRENCY[series_key], rows["quarter"])
        indices.loc[rows.index, "index_value"] = rows["index_value"] / rates
    check(not indices.duplicated(["city", "price_type", "quarter"]).any(),
          "indices: more than one index per city, price type and quarter")
    return indices


def check_anchor_rows(anchors: pd.DataFrame, file_name: str) -> None:
    for row in anchors.itertuples():
        label = f"{file_name} row for {row.city!r}"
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


def read_anchor_file() -> pd.DataFrame:
    """anchors.csv, every tier, checked."""
    anchors = pd.read_csv(CURATED_DIR / "anchors.csv", dtype=str, keep_default_na=False)
    check(list(anchors.columns) == ANCHOR_FILE_COLUMNS, f"anchors.csv: columns must be {ANCHOR_FILE_COLUMNS}")
    check(anchors["tier"].isin(TIERS).all(), f"anchors.csv: tier must be one of {TIERS}")
    check_anchor_rows(anchors, "anchors.csv")
    return anchors


def load_all_data_anchors() -> pd.DataFrame:
    """anchors.csv rows of tier all_data: one per city, for a city whose Official line is index-only."""
    anchors = read_anchor_file()
    anchors = anchors[anchors["tier"] == "all_data"].copy()
    check(not anchors.duplicated("city").any(), "anchors.csv: one All-data anchor per city")
    undeclared = sorted(set(anchors["city"]) - set(ALL_DATA_ANCHOR_INDEX))
    check(not undeclared, f"anchors.csv: All-data anchors for {undeclared} have no carrying index (ALL_DATA_ANCHOR_INDEX)")
    check((anchors["price_type"] == "asking").all() and (anchors["source_role"] == "primary").all(),
          "anchors.csv: All-data anchors are asking, primary (INDEX_PRICE_TYPE_FOR_LINE)")
    anchors["eur_per_m2"] = anchors["eur_per_m2"].astype(float)
    return anchors


def load_anchors() -> pd.DataFrame:
    anchors = read_anchor_file()
    anchors = anchors[anchors["tier"] == "official"].drop(columns="tier")
    is_points = pd.Series([Line(*key) in RECORDED_POINT_LINES
                           for key in zip(anchors["city"], anchors["price_type"], anchors["source_role"])],
                          index=anchors.index, dtype=bool)
    check(not anchors[~is_points].duplicated(["city", "price_type", "source_role"]).any(),
          "anchors.csv: one anchor per city, price_type and source_role (except RECORDED_POINT_LINES)")
    points = anchors[is_points]
    overlapping = [line for line, rows in points.groupby(["city", "price_type", "source_role"])
                   if not pd.PeriodIndex([q for p in rows["period"] for q in quarters_in(p)]).is_unique]
    check(not overlapping, f"anchors.csv: recorded points overlap in time for {overlapping}")
    anchors["eur_per_m2"] = anchors["eur_per_m2"].astype(float)
    return anchors


def index_sources() -> dict[str, str]:
    """Attribution of each index series (e.g. "BIS, based on Bank of Greece"), by series key."""
    frames = [pd.read_csv(path, dtype=str) for path in sorted(PROCESSED_DIR.glob("apartment_index_series*.csv"))]
    series = pd.concat(frames, ignore_index=True)
    return dict(zip(series["series_key"], series["source_name"]))


def load_scripted_anchors(indices: pd.DataFrame) -> dict[Line, pd.Series]:
    """Per line, the newest scripted anchor whose quarters the line's index covers."""
    chosen = {}
    for path in sorted(PROCESSED_DIR.glob("apartment_anchor_*.csv")):
        frame = pd.read_csv(path, dtype=str, keep_default_na=False)
        check(set(ANCHOR_COLUMNS) <= set(frame.columns), f"{path.name}: columns must include {ANCHOR_COLUMNS}")
        check(not frame.empty, f"{path.name}: no rows")
        check_anchor_rows(frame[ANCHOR_COLUMNS], path.name)
        frame["eur_per_m2"] = frame["eur_per_m2"].astype(float)
        frame["last_quarter"] = frame["period"].map(lambda period: quarters_in(period).max())
        for key, rows in frame.groupby(["city", "price_type", "source_role"]):
            line = Line(*key)
            check(line not in chosen, f"{line}: scripted anchors in more than one file")
            index = line_index(line, indices)
            check(not index.empty, f"{path.name}: {line} has no {line.price_type} index to carry the anchor")
            rows = rows.sort_values("last_quarter", ascending=False)
            covered = [row for _, row in rows.iterrows() if quarters_in(row["period"]).isin(index.index).all()]
            check(covered, f"{path.name}: no {line} anchor period is covered by the index (ends {index.index.max()})")
            if covered[0]["period"] != rows.iloc[0]["period"]:
                log.info("%s: anchor %s not yet covered by the index (ends %s), using %s", line, rows.iloc[0]["period"],
                         index.index.max(), covered[0]["period"])
            chosen[line] = covered[0][ANCHOR_COLUMNS]
    return chosen


def to_eur(levels: pd.DataFrame, source: str, fx: pd.DataFrame) -> pd.Series:
    """Convert a local-currency level at the average monthly rate of the same period.

    Rows without a local-currency value take eur_per_m2 as published (Zagreb from 2023).
    """
    currency = LOCAL_CURRENCY.get(source)
    if currency is None:
        check("eur_per_m2" in levels.columns, f"{source}: no eur_per_m2 column and no LOCAL_CURRENCY entry")
        return levels["eur_per_m2"]
    column = f"{currency.lower()}_per_m2"
    monthly = fx[(fx["currency"] == currency) & (fx["period_type"] == "month")]
    values = []
    for row in levels.itertuples():
        local = getattr(row, column)
        if pd.isna(local):
            euro = getattr(row, "eur_per_m2", float("nan"))
            check(pd.notna(euro), f"{source}: {row.period} has neither a {currency} nor a EUR value")
            values.append(euro)
            continue
        window = monthly[(monthly["period_start"] >= row.period_start) & (monthly["period_end"] <= row.period_end)]
        expected_months = (row.period_end.year - row.period_start.year) * 12 + row.period_end.month - row.period_start.month + 1
        check(len(window) == expected_months, f"{source}: {currency} rates incomplete for {row.period}")
        values.append(local / window["units_per_eur"].mean())
    return pd.Series(values, index=levels.index)


def measured_quarters(source: str, fx: pd.DataFrame) -> pd.DataFrame:
    """Quarterly rows from a measured level file: quarters as published, half-years spread over two quarters."""
    folder = UNPUBLISHED_DIR if source in UNPUBLISHED_SOURCES else PROCESSED_DIR
    levels = pd.read_csv(folder / f"apartment_level_{source}.csv", dtype={"period": "string"},
                         parse_dates=["period_start", "period_end"])
    half_yearly = MEASURED_LINES[source] in HALF_YEARLY_LINES
    annual = MEASURED_LINES[source] in ANNUAL_LINES  # other files' annual rows repeat their quarters: not used
    levels = levels[levels["period_type"].isin(["year"] if annual else ["quarter", "half_year"])].copy()
    levels["eur"] = to_eur(levels, source, fx)
    # one source name per line, except annual files whose rows come from different editions (MPGI)
    levels["line_source"] = levels["source_name"] if annual else levels["source_name"].iloc[0]

    rows = []
    for row in levels.itertuples():
        quarters = pd.period_range(row.period_start, row.period_end, freq="Q")
        estimated = row.period_type != "quarter" and not (half_yearly or annual)
        for quarter in quarters:
            rows.append({"quarter": quarter, "eur_per_m2": row.eur, "is_estimated": estimated,
                         "method": ("measured" if row.period_type == "quarter" else
                                    "measured year" if row.period_type == "year" else
                                    "measured half-year" if half_yearly else "half-year average"),
                         "level_source": row.line_source, "index_series_key": pd.NA, "source_period": row.period,
                         "is_quarterly": row.period_type == "quarter"})
    table = pd.DataFrame(rows)
    # Where a quarter is both published itself and covered by a half-year, the quarter wins.
    table = table.sort_values("is_quarterly").drop_duplicates("quarter", keep="last").drop(columns="is_quarterly")
    return table[table["quarter"] >= FIRST_QUARTER].sort_values("quarter").reset_index(drop=True)


def line_index(line: Line, indices: pd.DataFrame) -> pd.DataFrame:
    """The city's index of the line's price type, by quarter (empty if there is none).

    Column trend_method is empty for the city's own index and names the extension where a wider index
    (INDEX_EXTENSIONS) carries it back, rescaled to match the city's index at its first quarter.
    """
    index_type = INDEX_PRICE_TYPE_FOR_LINE.get(line, line.price_type)

    def select(city: str) -> pd.DataFrame:
        match = (indices["city"] == city) & (indices["price_type"] == index_type)
        return indices[match].set_index("quarter")

    own = select(line.city).assign(trend_method=pd.NA, crosses_break=False)
    extension = INDEX_EXTENSIONS.get((line.city, line.price_type))
    if extension is None or own.empty:
        return own
    wider = select(extension.source_city)
    first = own.index.min()
    check(first in wider.index, f"{line}: {extension.source_city} index has no value for {first} to chain at")
    earlier = wider[wider.index < first].copy()
    earlier["index_value"] = earlier["index_value"] * own.loc[first, "index_value"] / wider.loc[first, "index_value"]
    earlier["trend_method"] = extension.method
    earlier["crosses_break"] = extension.has_break
    return pd.concat([earlier, own]).sort_index()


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


def extend_with_index(line: Line, measured: pd.DataFrame, indices: pd.DataFrame) -> pd.DataFrame:
    """Carry the first and last measured periods back to 2010 and forward with the line's index.

    level(q) = level(period) x index(q) / mean index over that period's quarters, so a half-year is matched
    to the average of its two index quarters.
    """
    index = line_index(line, indices)
    check(not index.empty, f"{line}: no {line.price_type} index to extend the measured span with")
    first_period, last_period = measured["source_period"].iloc[0], measured["source_period"].iloc[-1]
    parts = [measured]
    for period, side in ((first_period, "before"), (last_period, "after")):
        if side == "before":
            span = index[(index.index < measured["quarter"].min()) & (index.index >= FIRST_QUARTER)]
        else:
            span = index[index.index > measured["quarter"].max()]
        if span.empty:  # e.g. the level is already newer than the latest index quarter
            continue
        block = measured[measured["source_period"] == period]
        missing = pd.PeriodIndex(block["quarter"]).difference(index.index)
        check(missing.empty, f"{line}: index has no value for {', '.join(map(str, missing))}")
        base_level = block["eur_per_m2"].mean()
        base_index = index.loc[block["quarter"], "index_value"].mean()
        parts.append(pd.DataFrame({
            "quarter": span.index,
            "eur_per_m2": base_level * span["index_value"].to_numpy() / base_index,
            "is_estimated": True,
            "method": span["trend_method"].fillna(f"measured {period} carried by index").to_numpy(),
            "crosses_series_break": span["crosses_break"].to_numpy(),
            "level_source": measured["level_source"].iloc[0],
            "index_series_key": span["series_key"].to_numpy(),
        }))
    return pd.concat(parts, ignore_index=True).sort_values("quarter").reset_index(drop=True)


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
        "crosses_series_break": span["crosses_break"].to_numpy(),
    })
    if single_quarter:
        derived.loc[derived["quarter"] == anchor_quarters[0], ["is_estimated", "method"]] = [False, "anchor"]
    return derived


def from_points(line: Line, points: pd.DataFrame) -> pd.DataFrame:
    """Recorded points: each value applies to its own quarters only; nothing between or around them is filled."""
    rows = []
    for point in points.sort_values("period").itertuples():
        for quarter in quarters_in(point.period):
            rows.append({"quarter": quarter, "eur_per_m2": point.eur_per_m2, "is_estimated": False,
                         "method": f"recorded point ({point.period})",
                         "level_source": f"{point.source_name} ({point.period}, {point.basis})",
                         "index_series_key": pd.NA})
    return pd.DataFrame(rows)


def index_only(line: Line, indices: pd.DataFrame) -> pd.DataFrame:
    """The line's official index alone, from 2010: no EUR level."""
    index = line_index(line, indices)
    check(not index.empty, f"{line}: declared index-only but has no {line.price_type} index")
    span = index[index.index >= FIRST_QUARTER]
    return pd.DataFrame({"quarter": span.index, "eur_per_m2": float("nan"), "source_index": span["index_value"].to_numpy(),
                         "is_estimated": False, "method": "index only", "level_source": pd.NA,
                         "index_series_key": span["series_key"].to_numpy(),
                         "crosses_series_break": span["crosses_break"].to_numpy()})


def validate(line: Line, table: pd.DataFrame, *, points: bool = False) -> None:
    low, high = PLAUSIBLE_EUR_PER_M2
    check(table["quarter"].is_unique, f"{line}: duplicate quarters")
    if line in INDEX_ONLY_LINES or line in ALL_DATA_INDEX_LINES:
        check((table["source_index"] > 0).all(), f"{line}: index values must be positive")
    else:
        check(table["eur_per_m2"].between(low, high).all(), f"{line}: EUR/m2 outside {low}-{high}")
    if points or line in RECORDED_POINT_LINES or line in ALL_DATA_INDEX_LINES:
        return  # points may leave gaps: they are never interpolated
    expected = pd.period_range(table["quarter"].min(), table["quarter"].max(), freq="Q")
    missing = expected.difference(pd.PeriodIndex(table["quarter"]))
    check(missing.empty, f"{line}: gaps at {', '.join(map(str, missing))}")


def all_data_badge(price_type: str, scopes: set[str]) -> str:
    if price_type == "asking":
        return "asking"
    return "new-build sales" if scopes == {"new dwellings"} else "sales"


def all_data_tables(indices: pd.DataFrame) -> list[pd.DataFrame]:
    """All-data lines from the Deloitte figures: recorded points and index-carried anchors (ALL_DATA_*).

    A failing line fails soft (QA report), like a cross-check: the Official tier never waits for All data.
    """
    path = PROCESSED_DIR / ALL_DATA_POINTS_FILE
    if not path.exists():
        log.info("%s not fetched yet: no All-data lines", ALL_DATA_POINTS_FILE)
        return []
    points = pd.read_csv(path, dtype={"period": str}, keep_default_na=False)
    points["eur_per_m2"] = points["eur_per_m2"].astype(float)
    points["basis"] = points["price_basis"] + ", " + points["dwelling_scope"]
    jobs = []
    for city, years in ALL_DATA_POINT_YEARS.items():
        rows = points[(points["city"] == city) & (points["period"].isin(years) if years else True)]
        for price_type, group in rows.groupby("price_type"):
            jobs.append((Line(city, price_type, "primary", "all_data"), "points", group))
    for city, (year, _) in ALL_DATA_ANCHORS.items():
        rows = points[(points["city"] == city) & (points["period"] == year)]
        price_type = rows["price_type"].iloc[0] if len(rows) == 1 else "asking"
        jobs.append((Line(city, price_type, "primary", "all_data"), "anchor", rows))
    for _, anchor in load_all_data_anchors().iterrows():
        jobs.append((Line(anchor["city"], anchor["price_type"], "primary", "all_data"), "curated anchor",
                     anchor.to_frame().T))
    for line in ALL_DATA_INDEX_LINES:
        jobs.append((line, "index", pd.DataFrame({"city": [line.city]})))
    tables = []
    for line, kind, rows in jobs:
        status_id = f"build_{line.city}_{line.price_type}_{line.source_role}_{line.tier}"
        try:
            check(not rows.empty, f"{line}: no {ALL_DATA_POINTS_FILE} rows")
            if kind == "points":
                table = from_points(line, rows)
            elif kind == "curated anchor":
                table = from_anchor(line, rows.iloc[0], indices)
            elif kind == "index":
                table = index_only(line, indices)
                spread = line_index(line, indices)["obs_status"].isin(["A", "H"])
                table["is_estimated"] = table["quarter"].map(spread).fillna(False).astype(bool)
            else:
                check(len(rows) == 1, f"{line}: {len(rows)} anchor rows")
                check(line in INDEX_PRICE_TYPE_FOR_LINE, f"{line}: anchor of price type {line.price_type} has no "
                                                         "declared index (INDEX_PRICE_TYPE_FOR_LINE)")
                table = from_anchor(line, rows.iloc[0], indices)
            validate(line, table, points=kind == "points")
        except CheckFailed as failure:
            log.warning("%s failed, left out of this run: %s", line, failure)
            record_soft_failure(status_id, str(failure))
            continue
        clear_soft_failure(status_id)
        table.insert(0, "city", line.city)
        table.insert(1, "price_type", line.price_type)
        table.insert(2, "source_role", line.source_role)
        table.insert(3, "tier", line.tier)
        scopes = set(rows["dwelling_scope"]) if "dwelling_scope" in rows else set()
        table.insert(4, "price_badge", "survey" if kind == "index" else all_data_badge(line.price_type, scopes))
        table["confidence_cap"] = ALL_DATA_CAP
        table["crosses_series_break"] = table.get("crosses_series_break", pd.Series(False, index=table.index)) \
            .fillna(False).astype(bool)
        table["is_published"] = True
        table["all_data_note"] = (
            ALL_DATA_INDEX_NOTE.format(source=ALL_DATA_INDEX_LINES[line]) if kind == "index" else
            f"All data: {rows.iloc[0]['source_name']}, one cited figure carried by the index" if kind == "curated anchor"
            else ALL_DATA_NOTE.format(source="Deloitte Property Index"))
        tables.append(table)
        log.info("%s: %d quarters %s to %s (%s)", line, len(table), table["quarter"].min(), table["quarter"].max(), kind)
    return tables


def build() -> pd.DataFrame:
    fx = read_csv("fx.csv")
    indices = load_indices(fx)
    anchors = load_anchors()
    point_lines = {Line(*key): rows for key, rows in anchors.groupby(["city", "price_type", "source_role"])
                   if Line(*key) in RECORDED_POINT_LINES}
    anchor_lines = {Line(row["city"], row["price_type"], row["source_role"]): row for _, row in anchors.iterrows()
                    if Line(row["city"], row["price_type"], row["source_role"]) not in RECORDED_POINT_LINES}
    anchored_index_only = set(anchor_lines) & INDEX_ONLY_LINES
    check(not anchored_index_only, f"anchors.csv: {sorted(map(str, anchored_index_only))} are index-only lines "
                                   "(INDEX_ONLY_LINES); remove the anchor or the declaration")
    scripted = load_scripted_anchors(indices)
    both = set(scripted) & set(anchor_lines)
    check(not both, f"anchors.csv: {sorted(map(str, both))} already have a scripted anchor; remove the curated row")
    anchor_lines.update(scripted)
    published = {p.stem.removeprefix("apartment_level_") for p in PROCESSED_DIR.glob("apartment_level_*.csv")}
    unpublished = {p.stem.removeprefix("apartment_level_") for p in UNPUBLISHED_DIR.glob("apartment_level_*.csv")}
    check(not published & UNPUBLISHED_SOURCES,
          f"data/processed holds unpublished sources {sorted(published & UNPUBLISHED_SOURCES)}: remove them")
    sources = published | (unpublished & UNPUBLISHED_SOURCES)
    unmapped = sources - set(MEASURED_LINES)
    check(not unmapped, f"level files without a declared price line: {sorted(unmapped)} (add to MEASURED_LINES)")
    measured_lines = {MEASURED_LINES[source]: source for source in sources}
    check(len(measured_lines) == len(sources), "MEASURED_LINES: two level sources feed the same line")
    for line, source in measured_lines.items():
        check(source not in UNPUBLISHED_SOURCES or line.source_role == "crosscheck",
              f"{source} is unpublished and can only be a cross-check, not {line}")
    conflicts = set(measured_lines) & set(anchor_lines)
    check(not conflicts, f"anchors.csv: {sorted(map(str, conflicts))} already have a measured level source")

    tables = []
    for city in CAPITALS:
        lines = [Line(city, price_type, role) for price_type in PRICE_TYPES for role in SOURCE_ROLES]
        lines = [line for line in lines
                 if line in measured_lines or line in anchor_lines or line in point_lines or line in INDEX_ONLY_LINES]
        if not lines:
            log.info("%s: no level source and no anchor yet, skipped", city)
            continue
        for line in lines:
            status_id = f"build_{line.city}_{line.price_type}_{line.source_role}"
            try:
                if line in measured_lines:
                    table = measured_quarters(measured_lines[line], fx)
                    if line in CHAINS:
                        table = chain_to_index(line, table, indices, CHAINS[line])
                    elif line in EXTEND_WITH_INDEX:
                        table = extend_with_index(line, table, indices)
                elif line in point_lines:
                    table = from_points(line, point_lines[line])
                elif line in INDEX_ONLY_LINES:
                    table = index_only(line, indices)
                else:
                    table = from_anchor(line, anchor_lines[line], indices)
                validate(line, table)
            except CheckFailed as failure:
                if line.source_role == "primary":
                    raise
                # A cross-check line fails soft: noted for the QA report, the published lines carry on.
                log.warning("%s failed, left out of this run: %s", line, failure)
                record_soft_failure(status_id, str(failure))
                continue
            clear_soft_failure(status_id)
            table.insert(0, "city", line.city)
            table.insert(1, "price_type", line.price_type)
            table.insert(2, "source_role", line.source_role)
            table.insert(3, "tier", line.tier)
            check(line in LINE_BADGES, f"{line}: no type badge declared (add to LINE_BADGES)")
            table.insert(4, "price_badge", LINE_BADGES[line])
            table["confidence_cap"] = CONFIDENCE_CAPS.get((line.city, line.price_type), pd.NA)
            table["crosses_series_break"] = table.get("crosses_series_break", pd.Series(False, index=table.index)) \
                .fillna(False).astype(bool)
            table["is_published"] = measured_lines.get(line) not in UNPUBLISHED_SOURCES
            tables.append(table)
            log.info("%s: %d quarters %s to %s, %d estimated", line, len(table), table["quarter"].min(),
                     table["quarter"].max(), int(table["is_estimated"].sum()))

    tables += all_data_tables(indices)
    prices = pd.concat(tables, ignore_index=True)
    prices["period"] = prices["quarter"].map(lambda q: f"{q.year}-Q{q.quarter}")
    prices["period_start"] = prices["quarter"].map(lambda q: q.start_time.date())
    prices["period_end"] = prices["quarter"].map(lambda q: q.end_time.normalize().date())
    prices = add_smoothing(prices)
    prices = add_index(prices)
    prices["eur_per_m2"] = prices["eur_per_m2"].round(2)
    prices["index_source"] = prices["index_series_key"].map(index_sources())
    prices["status"] = ["index only" if line in INDEX_ONLY_LINES or line in ALL_DATA_INDEX_LINES else "available"
                        for line in line_keys(prices)]
    prices["note"] = ["" if line not in INDEX_ONLY_LINES else INDEX_ONLY_NOTE
                      + (f"; index: {INDEX_BASIS_NOTES[line]}" if line in INDEX_BASIS_NOTES else "")
                      for line in line_keys(prices)]
    under_review = pd.Series([line in UNDER_REVIEW_LINES for line in line_keys(prices)], index=prices.index)
    prices.loc[under_review, "status"] = "under review"
    prices.loc[under_review, "note"] = [UNDER_REVIEW_LINES[line] for line in line_keys(prices[under_review])]
    all_data = prices["tier"] == "all_data"
    prices.loc[all_data, "note"] = prices.loc[all_data, "all_data_note"]
    value_columns = ["eur_per_m2", "eur_per_m2_ma4", "eur_per_m2_year_avg", "year_quarters", "index_value",
                     "index_base_year"]
    prices[value_columns] = prices[value_columns].astype(object).mask(under_review, None)
    prices = mark_headline(prices)
    prices = mark_line_use(prices)
    return prices[OUTPUT_COLUMNS + ["is_published"]]


LINE_KEY = ["city", "price_type", "source_role", "tier"]


def line_keys(prices: pd.DataFrame) -> list[Line]:
    return [Line(*key) for key in zip(*(prices[column] for column in LINE_KEY))]


def add_index(prices: pd.DataFrame) -> pd.DataFrame:
    """Index since 2010 per line: value / average of the line's first calendar year x 100.

    The first year is 2010 for lines that start then, otherwise the line's own first year (Sarajevo 2015,
    Pristina 2018); index_base_year says which. The value is the EUR level, or the source index on an
    index-only line. Recorded-point lines have no continuous series and get no index.
    """
    value = prices["eur_per_m2"].where(prices["source_index"].isna(), prices["source_index"]) \
        if "source_index" in prices else prices["eur_per_m2"]
    year = prices["quarter"].map(lambda q: q.year)
    keys = [prices[column] for column in LINE_KEY]
    base_year = year.groupby(keys).transform("min")
    base = value.where(year == base_year).groupby(keys).transform("mean")
    no_index = prices["method"].str.startswith("recorded point")
    prices["index_value"] = (value / base * 100).round(2).mask(no_index)
    prices["index_base_year"] = base_year.astype("Int64").mask(no_index)
    return prices


def mark_headline(prices: pd.DataFrame) -> pd.DataFrame:
    """One primary Official line per city is the headline; a city with two names it in HEADLINE_PRICE_TYPE.
    All-data lines never headline."""
    official = prices["tier"] == "official"
    primary = prices[(prices["source_role"] == "primary") & official]
    for city, group in primary.groupby("city"):
        types = set(group["price_type"])
        check(len(types) == 1 or city in HEADLINE_PRICE_TYPE,
              f"{city}: {len(types)} primary lines and no HEADLINE_PRICE_TYPE entry")
    headline = {city: HEADLINE_PRICE_TYPE.get(city, group["price_type"].iloc[0])
                for city, group in primary.groupby("city")}
    prices["is_headline"] = (prices["source_role"] == "primary") & official & \
        (prices["price_type"] == prices["city"].map(headline))
    return prices


def mark_line_use(prices: pd.DataFrame) -> pd.DataFrame:
    """line_use per row (LINE_USES). An All-data line fills a gap only where the city's headline has no € level."""
    headline_level = prices[prices["is_headline"]].groupby("city")["eur_per_m2"].apply(lambda s: s.notna().any())
    has_level = prices["city"].map(headline_level).fillna(False).astype(bool)
    all_data = prices["tier"] == "all_data"
    index_only_line = all_data & (prices["method"] == "index only")
    headline_index = prices[prices["is_headline"]].groupby("city")["index_value"].apply(lambda s: s.notna().any())
    has_index = prices["city"].map(headline_index).fillna(False).astype(bool)
    prices["line_use"] = "other line"
    prices.loc[prices["is_headline"], "line_use"] = "headline"
    prices.loc[(prices["tier"] == "official") & (prices["source_role"] == "crosscheck"), "line_use"] = "cross-check"
    prices.loc[all_data & ~has_level & ~index_only_line, "line_use"] = "gap fill"
    prices.loc[all_data & has_level & ~index_only_line, "line_use"] = "second source"
    # An All-data index only line: read by the index-based measures with All data, where the city has no Official index.
    prices.loc[index_only_line & ~has_index, "line_use"] = "index gap fill"
    index_lines = prices[prices["line_use"] == "index gap fill"].groupby("city")["price_type"].nunique()
    check((index_lines <= 1).all(), f"more than one index gap-fill line: {index_lines[index_lines > 1].to_dict()}")
    gap_lines = prices[prices["line_use"] == "gap fill"].groupby("city")["price_type"].nunique()
    check((gap_lines <= 1).all(), f"more than one gap-fill line: {gap_lines[gap_lines > 1].to_dict()}")
    check(set(prices["line_use"]) <= LINE_USES, f"unknown line_use: {set(prices['line_use']) - LINE_USES}")
    return prices


def add_smoothing(prices: pd.DataFrame) -> pd.DataFrame:
    """Per line: trailing 4-quarter moving average (from the 4th quarter) and the average of each year's quarters."""
    prices = prices.sort_values(LINE_KEY + ["quarter"]).reset_index(drop=True)
    by_line = prices.groupby(LINE_KEY, sort=False)["eur_per_m2"]
    prices["eur_per_m2_ma4"] = by_line.transform(lambda s: s.rolling(4, min_periods=4).mean()).round(2)
    year = prices["quarter"].map(lambda q: q.year)
    by_year = prices.groupby([prices[c] for c in LINE_KEY] + [year], sort=False)["eur_per_m2"]
    prices["eur_per_m2_year_avg"] = by_year.transform("mean").round(2)
    prices["year_quarters"] = by_year.transform("size")
    lines = line_keys(prices)
    points = prices["method"].str.startswith("recorded point")
    prices["year_quarters"] = prices["year_quarters"].where(prices["eur_per_m2"].notna())  # none on index-only lines
    prices["display_basis"] = ["annual average" if line in ANNUAL_DISPLAY else
                               "half-yearly" if line in HALF_YEARLY_LINES else
                               "annual" if line in ANNUAL_LINES else
                               "recorded points" if point else "quarterly" for line, point in zip(lines, points)]
    return prices


def main() -> int:
    setup_logging()
    try:
        prices = build()
    except (CheckFailed, ValueError) as failure:
        log.error("Build failed, nothing written: %s", failure)
        return 1
    is_published = prices.pop("is_published")
    write_processed({"apartment_prices.csv": prices[is_published]})
    write_processed({"apartment_prices_unpublished.csv": prices[~is_published]}, UNPUBLISHED_DIR)
    return 0


if __name__ == "__main__":
    sys.exit(main())
