"""Fetch the Kosovo Agency of Statistics house price index for the Pristina region (2018 = 100).

The PxWeb API is queried for the Pristina index column only, as CSV. The table mixes quarters with
"Annual average <year>" rows; only quarters are kept, and any other label stops the run.
The host drops connections from cloud runners now and then: common.fetch retries with backoff.

Outputs (same columns as the BIS index files):
    data/processed/apartment_index_pristina.csv
    data/processed/apartment_index_series_pristina.csv
"""

from __future__ import annotations

import csv
import io
import re
import sys

import pandas as pd

from common import CheckFailed, check, fetch, log, run_date, save_raw, setup_logging, write_processed

TABLE_URL = ("https://askdata.rks-gov.net/api/v1/en/ASKdata/Prices/"
             "Indeksi%20i%20%C3%87mimeve%20t%C3%AB%20Pron%C3%ABs%20Banesore/IPBN02.px")
SERIES_KEY = "ASK.IPBN02.0"
INDEX_COLUMN = "Index for the Pristina Region (2018=100)"
QUERY = {
    "query": [{"code": "Variables", "selection": {"filter": "item", "values": ["0"]}}],
    "response": {"format": "csv"},
}
QUARTER_LABEL = re.compile(r"^(\d{4})Q([1-4])$")
ANNUAL_LABEL = re.compile(r"^Annual average \d{4}$")
FIRST_QUARTER = "2018Q1"
MAX_QUARTERLY_CHANGE = 0.20
MAX_STALENESS_DAYS = 300


def parse(content: bytes) -> pd.DataFrame:
    text = content.decode("cp1252")  # PxWeb serves this table's CSV as Windows-1252
    rows = list(csv.reader(io.StringIO(text)))
    check(len(rows) > 1, "Pristina: empty response")
    check(rows[0] == ["Year/quarter", INDEX_COLUMN], f"Pristina: unexpected header {rows[0]}")

    quarters = []
    for label, value in rows[1:]:
        if ANNUAL_LABEL.match(label):
            continue
        match = QUARTER_LABEL.match(label)
        check(match is not None, f"Pristina: unrecognised period label {label!r} (layout changed?)")
        quarters.append({"quarter": pd.Period(f"{match[1]}Q{match[2]}", freq="Q"), "index_value": float(value)})
    return pd.DataFrame(quarters).sort_values("quarter").reset_index(drop=True)


def validate(data: pd.DataFrame, as_of: pd.Timestamp) -> None:
    check((data["index_value"] > 0).all(), "Pristina: non-positive index values")
    check(data["quarter"].is_unique, "Pristina: duplicate quarters")
    expected = pd.period_range(FIRST_QUARTER, data["quarter"].max(), freq="Q")
    missing = expected.difference(pd.PeriodIndex(data["quarter"]))
    check(missing.empty, f"Pristina: missing quarters {', '.join(map(str, missing))}")
    change = data["index_value"].pct_change().abs()
    check(change.max() <= MAX_QUARTERLY_CHANGE, f"Pristina: quarterly change {change.max():.0%} too large")
    check((as_of - data["quarter"].max().end_time).days <= MAX_STALENESS_DAYS,
          f"Pristina: latest quarter {data['quarter'].max()} is stale")


def main() -> int:
    setup_logging()
    as_of = pd.Timestamp(run_date())
    try:
        response = fetch(TABLE_URL, method="POST", json_body=QUERY)
        save_raw("ask_ipbn02_pristina_index.csv", response.content)
        data = parse(response.content)
        validate(data, as_of)
    except CheckFailed as failure:
        log.error("Sanity check failed, nothing written: %s", failure)
        return 1

    period = data["quarter"].map(lambda q: f"{q.year}-Q{q.quarter}")
    values = pd.DataFrame({
        "city": "Pristina",
        "series_key": SERIES_KEY,
        "period": period,
        "period_start": data["quarter"].map(lambda q: q.start_time.date()),
        "period_end": data["quarter"].map(lambda q: q.end_time.normalize().date()),
        "index_value": data["index_value"],
        "obs_status": pd.NA,
    })
    series = pd.DataFrame([{
        "series_key": SERIES_KEY,
        "city": "Pristina",
        "title": "Kosovo - House price index, Pristina region",
        "index_base_year": "2018",
        "coverage": "Pristina region",
        "price_data": "Kosovo Agency of Statistics residential property price index",
        "first_period": period.iloc[0],
        "last_period": period.iloc[-1],
        "source_name": "Kosovo Agency of Statistics, ASKdata table IPBN02",
        "source_url": TABLE_URL,
        "retrieved_date": run_date(),
    }])
    log.info("Pristina: %d quarters %s to %s", len(values), period.iloc[0], period.iloc[-1])
    write_processed({"apartment_index_pristina.csv": values, "apartment_index_series_pristina.csv": series})
    return 0


if __name__ == "__main__":
    sys.exit(main())
