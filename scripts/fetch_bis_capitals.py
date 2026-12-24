"""Fetch BIS residential property price indices: six capitals, Belgrade, and Serbia as a whole.

Serbia's national index (WS_SPP, from 2000) extends the Belgrade index (WS_DPP, from 2017) back to 2010
in build.py; it is stored under city "Serbia".

Outputs:
    data/processed/apartment_index.csv          one row per city and quarter, index as published
    data/processed/apartment_index_series.csv   one row per series: what it measures, base year, source

Indices keep their published base year (it differs per series); rebasing happens in the model.

Each series is read from the BIS data API, or from BIS's own bulk file of its dataflow when the API is unavailable
(bis.py); the same checks apply to both, and apartment_index_series.csv records which was read (read_method,
source_url). If neither can be read, nothing is written and the step fails.
"""

from __future__ import annotations

import re
import sys
from dataclasses import dataclass

import pandas as pd

import bis
from common import (ROOT, CheckFailed, FetchFailed, check, fetch, fetch_shared, log, run_date, save_raw,
                    setup_logging, write_processed)

# Attribution per BIS terms for statistics: cite the BIS, naming the national compiler of each series.
SOURCE_NAME = "BIS, based on {compiler}"
# Metadata columns differ per dataflow: (title, price data description or None).
METADATA_COLUMNS = {"WS_DPP": ("TITLE_GRP", "DATA_COMP"), "WS_SPP": ("TITLE_TS", None)}
MAX_QUARTERLY_CHANGE = 0.20
MAX_STALENESS_DAYS = 300  # BIS publishes with about one quarter's lag
SKOPJE_REFERENCE_FILE = ROOT / "qa" / "reference" / "2026-12-11" / "skopje_rppi_bis_QMKN628BIS.csv"
SKOPJE_REFERENCE_TOLERANCE = 0.01


@dataclass(frozen=True)
class IndexSeries:
    city: str
    key: str
    first_quarter: str  # earliest quarter we rely on; the series may start earlier
    compiler: str  # national compiler named in the attribution
    dataflow: str = "WS_DPP"

SERIES = [
    IndexSeries("Athens", "Q.GR.3.8.0.0.1.0", "2010-Q1", "Bank of Greece"),
    IndexSeries("Sofia", "Q.BG.2.1.0.1.1.0", "2015-Q1", "NSI Bulgaria"),  # BIS series for Sofia starts in 2015
    IndexSeries("Bucharest", "Q.RO.2.8.1.1.6.0", "2010-Q1", "INS Romania"),
    IndexSeries("Zagreb", "Q.HR.2.1.0.1.6.0", "2010-Q1", "DZS Croatia"),
    IndexSeries("Ljubljana", "Q.SI.2.8.1.1.6.0", "2010-Q1", "SURS Slovenia"),
    IndexSeries("Skopje", "Q.MK.2.8.0.0.1.0", "2010-Q1", "National Bank of the Republic of North Macedonia"),
    IndexSeries("Belgrade", "Q.RS.6.8.0.3.6.0", "2017-Q1", "RGZ Serbia"),  # RGZ index, all flats, Belgrade; starts 2017
    # Whole country, extends Belgrade to 2010. BIS documents another national source before 2017.
    IndexSeries("Serbia", "Q.RS.N.628", "2010-Q1", "Serbian national sources (RGZ from 2017)", dataflow="WS_SPP"),
]

EXPECTED_COLUMNS = {"TIME_PERIOD", "OBS_VALUE", "OBS_STATUS", "UNIT_MEASURE", "COVERAGE"}
# BIS unit codes for the bases these series use (codelist CL_BIS_UNIT).
INDEX_BASES = {"581": "2007", "628": "2010", "801": "2015", "912": "2019", "965": "2025"}


def get_bis(url: str) -> bytes:
    """API responses are saved per series as before; a bulk file is downloaded and saved once per run."""
    if url.startswith(bis.BULK_URL.split("{")[0]):
        return fetch_shared(url, "bis_bulk_" + url.rsplit("/", 1)[-1]).content
    response = fetch(url)
    key, dataflow = url.split("/")[-2], url.split("/")[-3]
    save_raw(f"bis_{dataflow[3:].lower()}_{key.replace('.', '_')}.csv", response.content)
    return response.content


def load_series(series: IndexSeries, as_of: pd.Timestamp) -> tuple[pd.DataFrame, dict]:
    # FetchFailed = retries used up on a network error or HTTP 429/5xx: the API is unavailable, read the bulk file.
    read = bis.read_series(series.key, series.dataflow, get_bis, lambda error: isinstance(error, FetchFailed))
    if read.method != "api":
        log.warning("%s (%s): %s; read from the bulk file %s", series.city, series.key, read.note, read.url)
    raw = read.frame

    label = f"{series.city} ({series.key})"
    title_column, data_column = METADATA_COLUMNS[series.dataflow]
    expected = EXPECTED_COLUMNS | {title_column} | ({data_column} if data_column else set())
    check(expected.issubset(raw.columns), f"{label}: BIS columns changed, missing {expected - set(raw.columns)}")
    check(not raw.empty, f"{label}: empty response")
    for column in expected - {"TIME_PERIOD", "OBS_VALUE", "OBS_STATUS"}:
        check(raw[column].nunique(dropna=False) == 1, f"{label}: {column} varies within the series")
    unit = raw["UNIT_MEASURE"].iloc[0]
    check(unit in INDEX_BASES, f"{label}: unknown unit code {unit} (expected an index base in {sorted(INDEX_BASES)})")

    check(raw["TIME_PERIOD"].str.fullmatch(r"\d{4}-Q[1-4]").all(), f"{label}: unexpected period format")
    quarters = pd.PeriodIndex(raw["TIME_PERIOD"].str.replace("-", ""), freq="Q")
    values = pd.to_numeric(raw["OBS_VALUE"], errors="coerce")
    check(values.notna().all() and (values > 0).all(), f"{label}: missing or non-positive values")
    check(quarters.is_unique, f"{label}: duplicate quarters")

    data = pd.DataFrame({"quarter": quarters, "index_value": values.to_numpy(),
                         "obs_status": raw["OBS_STATUS"].to_numpy()}).sort_values("quarter")
    first = pd.Period(series.first_quarter.replace("-", ""), freq="Q")
    check(data["quarter"].min() <= first, f"{label}: starts {data['quarter'].min()}, after {first}")
    data = data[data["quarter"] >= first].reset_index(drop=True)

    expected = pd.period_range(first, data["quarter"].max(), freq="Q")
    missing = expected.difference(pd.PeriodIndex(data["quarter"]))
    check(missing.empty, f"{label}: missing quarters {', '.join(map(str, missing))}")
    change = data["index_value"].pct_change().abs()
    check(change.max() <= MAX_QUARTERLY_CHANGE,
          f"{label}: quarter-on-quarter change {change.max():.1%} exceeds ±{MAX_QUARTERLY_CHANGE:.0%} "
          f"at {data.loc[change.idxmax(), 'quarter']}")
    latest_end = data["quarter"].max().end_time
    check((as_of - latest_end).days <= MAX_STALENESS_DAYS, f"{label}: latest quarter {data['quarter'].max()} is stale")

    data.insert(0, "city", series.city)
    data.insert(1, "series_key", series.key)
    data["period"] = data["quarter"].astype(str).str.replace("Q", "-Q")
    data["period_start"] = data["quarter"].map(lambda q: q.start_time.date())
    data["period_end"] = data["quarter"].map(lambda q: q.end_time.date())

    metadata = {
        "series_key": series.key,
        "city": series.city,
        "title": raw[title_column].iloc[0],
        "index_base_year": INDEX_BASES[unit],
        "coverage": raw["COVERAGE"].iloc[0],
        "price_data": re.sub(r"\s+", " ", raw[data_column].iloc[0]).strip() if data_column else pd.NA,
        "first_period": data["period"].iloc[0],
        "last_period": data["period"].iloc[-1],
        "source_name": SOURCE_NAME.format(compiler=series.compiler),
        "source_url": read.url,
        "read_method": read.method,
        "retrieved_date": run_date(),
    }
    log.info("%s: %d quarters %s to %s, base %s", label, len(data), metadata["first_period"],
             metadata["last_period"], metadata["index_base_year"])
    return data.drop(columns="quarter"), metadata


def check_skopje_reference(values: pd.DataFrame) -> None:
    """The Skopje series is the one saved from FRED (QMKN628BIS) on 2026-12-11; allow for revisions."""
    reference = pd.read_csv(SKOPJE_REFERENCE_FILE, parse_dates=["date"])
    reference["period_start"] = reference["date"].dt.date
    skopje = values[values["city"] == "Skopje"]
    joined = skopje.merge(reference, on="period_start")
    check(len(joined) >= 60, f"Skopje reference: only {len(joined)} quarters overlap")
    worst = (joined["index_value"] / joined["index_2010_100"] - 1).abs().max()
    check(worst <= SKOPJE_REFERENCE_TOLERANCE, f"Skopje reference: max deviation {worst:.2%}")
    log.info("Skopje matches the 2026-12-11 reference over %d quarters (max deviation %.3f%%)", len(joined), worst * 100)


def main() -> int:
    setup_logging()
    as_of = pd.Timestamp(run_date())
    try:
        loaded = [load_series(series, as_of) for series in SERIES]
        check_skopje_reference(pd.concat([data for data, _ in loaded]))
    except CheckFailed as failure:
        log.error("Sanity check failed, nothing written: %s", failure)
        return 1

    values = pd.concat([data for data, _ in loaded], ignore_index=True)
    values = values[["city", "series_key", "period", "period_start", "period_end", "index_value", "obs_status"]]
    series_table = pd.DataFrame([metadata for _, metadata in loaded])
    write_processed({"apartment_index.csv": values, "apartment_index_series.csv": series_table})
    return 0


if __name__ == "__main__":
    sys.exit(main())
