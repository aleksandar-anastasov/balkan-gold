"""Fetch the Bank of Albania house price index for Tirana (All-data tier; 2013 = 1).

The Bank of Albania's "Survey on developments in the real estate market" (agents and developers, with INSTAT)
publishes its time series as one xlsx per edition ("Seri kohore"), linked from the survey's Albanian page; the
file name changes every edition, so the link is read from the page. Sheet "Tregues sasiorë", block "Indeksi
Fischer për Çmimin e Banesave të shitura … (indeks, viti bazë = 2013)": column "… për Tiranën".

Periods: 2013 (annual), TI_2014 to TIII_2014 (quarters), then half-years 6MI_<year> / 6MII_<year>. A half-year
or annual value is written for each of its quarters (obs_status "H" or "A"); the build marks those estimated.
Currency: the table does not name it (agents report prices in lek or euro, "converted into the same currency").
Decided by data on 2026-12-22: the build uses the index as published, in euro terms, not converted from lek, because
that reading is closer to Deloitte's Tirana points (INDEX_CURRENCY in build.py; docs/methodology.md).

Validation: a Tirana value equal to the national one in the same period is a copy error in the file (6MII_2025 in
the 6MI_2026 edition: the edition's own text says Tirana was almost unchanged); it is dropped and logged, never
replaced. Terms: copyright retained, automated access not forbidden, no robots.txt (docs/all_data_sources.md).

Outputs (same columns as the other index files):
    data/processed/apartment_index_tirana.csv
    data/processed/apartment_index_series_tirana.csv
"""

from __future__ import annotations

import io
import re
import sys
import zipfile
from urllib.parse import urljoin

import pandas as pd

from common import CheckFailed, check, fetch, log, run_date, save_raw, setup_logging, write_processed
from fetch_wages_croatia import read_sheet

PAGE_URL = ("https://www.bankofalbania.org/Stabiliteti_Financiar/Analiza_dhe_studime/Vrojtime/"
            "Vrojtim_mbi_Ecuria_e_Tregut_te_Pasurive_te_Paluajtshme_ne_Shqiperi.html")
TABLE_LINK = re.compile(r'href="([^"]*Tabelat_e_vrojtimit[^"]*\.xlsx)"', re.I)
SHEET = "Tregues sasiorë"
BLOCK_TITLE = "Indeksi Fischer për Çmimin e Banesave të shitura"
NATIONAL_HEADER = "Indeksi i Çmimit të Banesave në rang vendi"
TIRANA_HEADER = "Indeksi i Çmimit të Banesave për Tiranën"
SERIES_KEY = "BOA.HPI.TIRANA"
YEAR = re.compile(r"^(\d{4})$")
QUARTER = re.compile(r"^T(I{1,3}|IV)_(\d{4})$")
HALF = re.compile(r"^6M(I{1,2})_(\d{4})$")
ROMAN = ["I", "II", "III", "IV"]
MAX_HALF_YEAR_CHANGE = 0.35  # the survey index is volatile (6MI_2024 to 6MII_2024: +26%)
MAX_STALENESS_DAYS = 400


def quarters_of(label: str) -> tuple[list[pd.Period], str]:
    """Quarters a period label covers, and the obs_status written for them (A annual, H half-year, '' quarter)."""
    if match := YEAR.match(label):
        year = int(match[1])
        return [pd.Period(f"{year}Q{q}", freq="Q") for q in range(1, 5)], "A"
    if match := QUARTER.match(label):
        return [pd.Period(f"{match[2]}Q{ROMAN.index(match[1]) + 1}", freq="Q")], ""
    if match := HALF.match(label):
        first = 1 if match[1] == "I" else 3
        return [pd.Period(f"{match[2]}Q{q}", freq="Q") for q in (first, first + 1)], "H"
    raise CheckFailed(f"Tirana BoA: unrecognised period label {label!r} (layout changed?)")


def parse(content: bytes) -> pd.DataFrame:
    cells = read_sheet(zipfile.ZipFile(io.BytesIO(content)), SHEET, "Tirana BoA")
    titles = [(column, row) for (column, row), text in cells.items() if text.startswith(BLOCK_TITLE)]
    check(len(titles) == 1, f"Tirana BoA: {len(titles)} blocks titled {BLOCK_TITLE!r} (layout changed?)")
    label_column, title_row = titles[0]
    header_row = title_row + 1
    columns = {text: column for (column, row), text in cells.items() if row == header_row}
    check(NATIONAL_HEADER in columns and TIRANA_HEADER in columns,
          f"Tirana BoA: headers under the block title are {sorted(columns)} (layout changed?)")
    rows, row = [], header_row + 1
    while (label := cells.get((label_column, row), "").strip()):
        tirana, national = cells.get((columns[TIRANA_HEADER], row)), cells.get((columns[NATIONAL_HEADER], row))
        try:
            rows.append({"label": label, "tirana": float(tirana), "national": float(national)})
        except (TypeError, ValueError):
            raise CheckFailed(f"Tirana BoA: non-numeric value for {label}: {tirana!r}") from None
        row += 1
    check(len(rows) >= 20, f"Tirana BoA: only {len(rows)} periods in the block")
    return pd.DataFrame(rows)


def to_quarters(data: pd.DataFrame) -> pd.DataFrame:
    copied = data[data["tirana"] == data["national"]]
    copied = copied[copied["label"] != copied["label"].iloc[0]] if not copied.empty else copied  # the base: both 1
    for label in copied["label"]:
        log.warning("Tirana BoA: %s equals the national value (copy error in the file), left out", label)
    data = data.drop(copied.index)
    rows = []
    for item in data.itertuples():
        quarters, status = quarters_of(item.label)
        rows += [{"quarter": q, "index_value": item.tirana * 100, "obs_status": status, "label": item.label}
                 for q in quarters]
    return pd.DataFrame(rows)


def validate(data: pd.DataFrame, as_of: pd.Timestamp) -> None:
    check((data["index_value"] > 0).all(), "Tirana BoA: non-positive index values")
    check(data["quarter"].is_unique, "Tirana BoA: a quarter appears in two periods")
    by_period = data.drop_duplicates("label")["index_value"]
    change = by_period.pct_change().abs()
    check(change.max() <= MAX_HALF_YEAR_CHANGE, f"Tirana BoA: change of {change.max():.0%} between two periods")
    check((as_of - data["quarter"].max().end_time).days <= MAX_STALENESS_DAYS,
          f"Tirana BoA: latest quarter {data['quarter'].max()} is stale")


def main() -> int:
    setup_logging()
    as_of = pd.Timestamp(run_date())
    try:
        page = fetch(PAGE_URL)
        links = sorted(set(TABLE_LINK.findall(page.text)))
        check(len(links) == 1, f"Tirana BoA: {len(links)} 'Seri kohore' xlsx links on the survey page")
        table_url = urljoin(PAGE_URL, links[0])
        response = fetch(table_url)
        save_raw("boa_tirana_" + table_url.rsplit("/", 1)[-1], response.content)
        data = to_quarters(parse(response.content))
        validate(data, as_of)
    except CheckFailed as failure:
        log.error("Sanity check failed, nothing written: %s", failure)
        return 1

    data = data.sort_values("quarter")
    period = data["quarter"].map(lambda q: f"{q.year}-Q{q.quarter}")
    values = pd.DataFrame({
        "city": "Tirana",
        "series_key": SERIES_KEY,
        "period": period,
        "period_start": data["quarter"].map(lambda q: q.start_time.date()),
        "period_end": data["quarter"].map(lambda q: q.end_time.normalize().date()),
        "index_value": data["index_value"].round(4),
        "obs_status": data["obs_status"],
    })
    series = pd.DataFrame([{
        "series_key": SERIES_KEY,
        "city": "Tirana",
        "title": "Albania - House price index of dwellings sold, Tirana (survey of agents and developers)",
        "index_base_year": "2013",
        "coverage": "Tirana",
        "price_data": "Bank of Albania survey on developments in the real estate market (Fisher index; currency not stated, used as published in euro terms)",
        "first_period": period.iloc[0],
        "last_period": period.iloc[-1],
        "source_name": "Bank of Albania, Survey on developments in the real estate market",
        "source_url": table_url,
        "retrieved_date": run_date(),
    }])
    log.info("Tirana BoA: %d quarters %s to %s", len(values), period.iloc[0], period.iloc[-1])
    write_processed({"apartment_index_tirana.csv": values, "apartment_index_series_tirana.csv": series})
    return 0


if __name__ == "__main__":
    sys.exit(main())
