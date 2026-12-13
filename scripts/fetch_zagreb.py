"""Fetch average prices of new dwellings sold in Zagreb (per m2) from the DZS "Statistika u nizu" workbook.

The workbook msi-gradevinarstvo.xlsx (construction) is linked from the statistika-u-nizu page under a random
folder, so the link is read from that page on every run. Sheet 3.1.8 "Average prices of new dwellings sold per
1 m2" holds two blocks with the same rows: euro first, then kuna. The row used is the first "Zagreb" row of each
block (all sellers, POS included); the rows for trade companies and POS below it are not used.

Columns: years with three columns each (I.-VI., VII.-XII., I.-XII.), 2010-H1 onward; the latest year may have the
first half only. DZS states kuna years in euro at the fixed rate 7.53450. The kuna block holds the original kuna
figures to 2022, so those are kept (hrk_per_m2) and converted in build.py at the period's average rate like every
other currency; from 2023 the euro figure is used. Unit check: for every kuna period, euro x 7.53450 must match
the kuna figure, which confirms which block is which.

Output: data/processed/apartment_level_zagreb.csv (half-years for the price line; years for the QA cross-check
against the BIS index)
"""

from __future__ import annotations

import io
import re
import sys
import zipfile
from urllib.parse import urljoin

import pandas as pd

from common import (CheckFailed, check, fetch, find_period_jumps, log, record_period_jumps, run_date, save_raw,
                    setup_logging, write_processed)
from fetch_wages_croatia import HRK_PER_EUR, INDEX_PAGE, column_order, read_sheet

WORKBOOK_LINK = re.compile(r'href="([^"]*/msi-gradevinarstvo\.xlsx)"')
SHEET = "3.1.8."
TITLE = "AVERAGE PRICES OF NEW DWELLINGS SOLD PER 1 m2"
LABEL = "Zagreb prices"
PERIOD_LABELS = {"I. – VI.": "H1", "VII. – XII.": "H2", "I. – XII.": "year"}
FIRST_PERIOD = "2010-H1"
EURO_FROM_YEAR = 2023
PLAUSIBLE_EUR_PER_M2 = (800, 10_000)
UNIT_TOLERANCE = 0.005  # euro x 7.53450 against the kuna figure; DZS rounds kuna to whole kuna
MAX_STALENESS_DAYS = 300  # DZS adds a half-year about five months after it ends
JUMP_WARN, JUMP_FAIL = 0.20, 0.60
SOURCE_NAME = "Croatian Bureau of Statistics (DZS), Statistika u nizu, table 3.1.8, average prices of new dwellings sold per m2, Zagreb"


def workbook_url() -> str:
    page = fetch(INDEX_PAGE).text
    links = sorted(set(WORKBOOK_LINK.findall(page)))
    check(len(links) == 1, f"{LABEL}: expected one msi-gradevinarstvo.xlsx link on {INDEX_PAGE}, found {links}")
    return urljoin(INDEX_PAGE, links[0])


def periods(cells: dict) -> dict[str, tuple[str, str]]:
    """{column: (period label, period type)} from the year row and the half-year row under it."""
    years = {column: int(text.rstrip(".")) for (column, row), text in cells.items()
             if re.fullmatch(r"\d{4}\.", text.strip())}
    check(years, f"{LABEL}: no year headers in sheet {SHEET}")
    year_row = {row for (column, row), text in cells.items() if re.fullmatch(r"\d{4}\.", text.strip())}
    check(len(year_row) == 1, f"{LABEL}: year headers on more than one row")
    year_row = year_row.pop()
    found, year = {}, None
    columns = sorted({column for (column, row) in cells if row == year_row + 1 and column not in ("A", "B")},
                     key=column_order)
    for column in columns:
        year = years.get(column, year)
        part = PERIOD_LABELS.get(cells[(column, year_row + 1)].strip())
        check(year is not None and part is not None,
              f"{LABEL}: unexpected period header {cells[(column, year_row + 1)]!r} in column {column}")
        found[column] = (str(year) if part == "year" else f"{year}-{part}", "year" if part == "year" else "half_year")
    return found


def zagreb_rows(cells: dict) -> tuple[int, int]:
    """Row numbers of the first 'Zagreb' row in the euro block and in the kuna block."""
    totals = sorted(row for (column, row), text in cells.items() if column == "A" and text.strip() == "Republika Hrvatska")
    zagreb = sorted(row for (column, row), text in cells.items() if column == "A" and text.strip() == "Zagreb")
    check(len(totals) == 6 and len(zagreb) == 6, f"{LABEL}: expected 6 Croatia and 6 Zagreb rows, found "
                                                 f"{len(totals)} and {len(zagreb)} (layout changed?)")
    euro, kuna = zagreb[0], zagreb[3]
    check(euro == totals[0] + 1 and kuna == totals[3] + 1, f"{LABEL}: Zagreb rows not under Republika Hrvatska")
    return euro, kuna


def number(text: str | None) -> float | None:
    if text is None or text.strip() == "-":
        return None
    check(re.fullmatch(r"\d+(\.\d+)?(E[+-]?\d+)?", text.strip()) is not None, f"{LABEL}: non-numeric value {text!r}")
    return float(text)


def parse(book: zipfile.ZipFile) -> pd.DataFrame:
    cells = read_sheet(book, SHEET, LABEL)
    check(any(text.strip() == TITLE for text in cells.values()), f"{LABEL}: sheet {SHEET} title is not {TITLE!r}")
    euro_row, kuna_row = zagreb_rows(cells)
    columns = periods(cells)
    rows = []
    for column, (period, period_type) in columns.items():
        eur, hrk = number(cells.get((column, euro_row))), number(cells.get((column, kuna_row)))
        if eur is None:
            check(column == max(columns, key=column_order) or period_type == "year",
                  f"{LABEL}: no euro value for {period}")
            continue
        year = int(period[:4])
        if year < EURO_FROM_YEAR:
            check(hrk is not None, f"{LABEL}: no kuna value for {period}")
            check(abs(eur * HRK_PER_EUR / hrk - 1) <= UNIT_TOLERANCE,
                  f"{LABEL}: {period} euro {eur:.2f} x {HRK_PER_EUR} does not match kuna {hrk} (unit or block changed?)")
        rows.append({"period": period, "period_type": period_type, "eur_per_m2": eur,
                     "hrk_per_m2": hrk if year < EURO_FROM_YEAR else None})
    return pd.DataFrame(rows)


def validate(data: pd.DataFrame, as_of: pd.Timestamp) -> list[dict]:
    halves = data[data["period_type"] == "half_year"].reset_index(drop=True)
    check(halves["period"].is_unique and data["period"].is_unique, f"{LABEL}: duplicate periods")
    check(halves["period"].iloc[0] == FIRST_PERIOD, f"{LABEL}: first period {halves['period'].iloc[0]}")
    expected = [f"{y}-H{h}" for y in range(2010, int(halves["period"].iloc[-1][:4]) + 1) for h in (1, 2)]
    expected = expected[:expected.index(halves["period"].iloc[-1]) + 1]
    check(halves["period"].tolist() == expected, f"{LABEL}: half-years missing or out of order")
    check(data["eur_per_m2"].between(*PLAUSIBLE_EUR_PER_M2).all(), f"{LABEL}: values outside {PLAUSIBLE_EUR_PER_M2}")
    last_end = halves["period_end"].iloc[-1]
    check((as_of - pd.Timestamp(last_end)).days <= MAX_STALENESS_DAYS, f"{LABEL}: latest half-year {expected[-1]} is stale")
    return find_period_jumps("dzs_new_dwellings", "Zagreb", halves["period"].tolist(), halves["eur_per_m2"].tolist(),
                             warn=JUMP_WARN, fail=JUMP_FAIL)


def add_dates(data: pd.DataFrame) -> pd.DataFrame:
    starts, ends = [], []
    for period in data["period"]:
        year = int(period[:4])
        first, last = {"H1": (1, 6), "H2": (7, 12)}.get(period[5:], (1, 12))
        starts.append(pd.Timestamp(year, first, 1).date())
        ends.append((pd.Timestamp(year, last, 1) + pd.offsets.MonthEnd(0)).date())
    return data.assign(period_start=starts, period_end=ends)


def main() -> int:
    setup_logging()
    try:
        url = workbook_url()
        content = fetch(url).content
        save_raw("dzs_statistika_u_nizu_msi_gradevinarstvo.xlsx", content)
        data = add_dates(parse(zipfile.ZipFile(io.BytesIO(content))))
        jumps = validate(data, pd.Timestamp(run_date()))
    except CheckFailed as failure:
        log.error("Sanity check failed, nothing written: %s", failure)
        return 1

    out = pd.DataFrame({
        "city": "Zagreb",
        "period_type": data["period_type"],
        "period": data["period"],
        "period_start": data["period_start"],
        "period_end": data["period_end"],
        "eur_per_m2": data["eur_per_m2"],
        "hrk_per_m2": data["hrk_per_m2"],
        "dwelling_scope": "new dwellings, all sellers (POS included)",
        "source_name": SOURCE_NAME,
        "source_url": url,
        "retrieved_date": run_date(),
    })
    halves = out[out["period_type"] == "half_year"]
    log.info("Zagreb: %d half-years %s to %s, %.0f to %.0f EUR/m2; %d years", len(halves), halves["period"].iloc[0],
             halves["period"].iloc[-1], halves["eur_per_m2"].iloc[0], halves["eur_per_m2"].iloc[-1],
             int((out["period_type"] == "year").sum()))
    write_processed({"apartment_level_zagreb.csv": out})
    record_period_jumps("zagreb_prices", jumps)
    return 0


if __name__ == "__main__":
    sys.exit(main())
