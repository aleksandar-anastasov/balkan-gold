"""Fetch MONSTAT's average price per m2 of new dwellings in Podgorica (EUR), full history.

MONSTAT publishes one cumulative workbook ("Data" on the release page) whose URL changes each
quarter, so the link is read from the page first. The English sheet holds half-years 2006-2010,
quarters from 2011 and annual averages; from 2017 each period has three rows (average price,
enterprises, solidarity housing) and only "Average price" is kept.

Output: data/processed/apartment_level_podgorica.csv
"""

from __future__ import annotations

import re
import sys
from urllib.parse import urljoin

import pandas as pd
import xlrd

from common import CheckFailed, check, fetch, log, run_date, save_raw, setup_logging, write_processed

RELEASE_PAGE = "https://monstat.org/eng/page.php?id=320&page_id=320"
WORKBOOK_LINK = re.compile(r'href="([^"]*baza-podataka[^"]*\.xls)"', re.IGNORECASE)
SHEET = "PricesOfDwellingsInNewResBuildi"
CITY_HEADER = re.compile(r"Podgorica", re.IGNORECASE)

ROMAN = {"I": 1, "II": 2, "III": 3, "IV": 4}
QUARTER_LABEL = re.compile(r"^(I|II|III|IV)Q (\d{4})$")
HALF_LABEL = re.compile(r"^(I|II) semester (\d{4})$")
YEAR_LABEL = re.compile(r"^(\d{4})(?:\.0)?$")
DROP_FROM_LABEL = re.compile(r"\[\d+\]|\(p\)")  # footnote markers and the preliminary flag

FIRST_QUARTER = "2011Q1"
FIRST_YEAR = 2010
PLAUSIBLE_EUR_PER_M2 = (300, 10_000)
MAX_QUARTERLY_CHANGE = 0.40  # small market: quarterly averages are noisy
MAX_STALENESS_DAYS = 250


def find_workbook_url() -> str:
    page = fetch(RELEASE_PAGE)
    links = sorted(set(WORKBOOK_LINK.findall(page.text)))
    check(len(links) == 1, f"MONSTAT page: expected one 'baza-podataka' workbook link, found {links}")
    return urljoin(RELEASE_PAGE, links[0].replace("&amp;", "&"))


def cell_text(cell: xlrd.sheet.Cell) -> str:
    if cell.ctype == xlrd.XL_CELL_NUMBER:
        return str(int(cell.value)) if float(cell.value).is_integer() else str(cell.value)
    return re.sub(r"\s+", " ", str(cell.value)).strip()


def parse_period(label: str) -> tuple[str, str, pd.Timestamp, pd.Timestamp]:
    """Return (period type, period code, first day, last day) for a MONSTAT period label."""
    cleaned = re.sub(r"\s+", " ", DROP_FROM_LABEL.sub("", label)).strip()
    if match := QUARTER_LABEL.match(cleaned):
        quarter = pd.Period(f"{match[2]}Q{ROMAN[match[1]]}", freq="Q")
        return "quarter", f"{quarter.year}-Q{quarter.quarter}", quarter.start_time, quarter.end_time.normalize()
    if match := HALF_LABEL.match(cleaned):
        year, half = int(match[2]), 1 if match[1] == "I" else 2
        start = pd.Timestamp(year, 1 if half == 1 else 7, 1)
        end = pd.Timestamp(year, 6, 30) if half == 1 else pd.Timestamp(year, 12, 31)
        return "half_year", f"{year}-H{half}", start, end
    if match := YEAR_LABEL.match(cleaned):
        year = int(match[1])
        return "year", str(year), pd.Timestamp(year, 1, 1), pd.Timestamp(year, 12, 31)
    raise CheckFailed(f"Podgorica: unrecognised period label {label!r} (layout changed?)")


def parse_workbook(content: bytes) -> pd.DataFrame:
    book = xlrd.open_workbook(file_contents=content)
    check(SHEET in book.sheet_names(), f"Podgorica: sheet {SHEET!r} missing, found {book.sheet_names()}")
    sheet = book.sheet_by_name(SHEET)

    header_row = next((r for r in range(min(sheet.nrows, 10)) if cell_text(sheet.cell(r, 1)) == "Period"), None)
    check(header_row is not None, "Podgorica: header row with 'Period' not found")
    headers = [cell_text(c) for c in sheet.row(header_row)]
    city_columns = [i for i, h in enumerate(headers) if CITY_HEADER.search(h)]
    check(len(city_columns) == 1, f"Podgorica: expected one Podgorica column, headers are {headers}")
    column = city_columns[0]

    rows = []
    for r in range(header_row + 1, sheet.nrows):
        row_label, period_label = cell_text(sheet.cell(r, 0)), cell_text(sheet.cell(r, 1))
        if not period_label:
            continue  # sub-rows (enterprises, solidarity housing), notes and blank lines
        if row_label and row_label.split(" [")[0] != "Average price":
            raise CheckFailed(f"Podgorica: unexpected row label {row_label!r} at row {r + 1}")
        period_type, period, start, end = parse_period(period_label)
        value_cell = sheet.cell(r, column)
        check(value_cell.ctype == xlrd.XL_CELL_NUMBER, f"Podgorica: no number for {period_label!r} (row {r + 1})")
        rows.append({"period_type": period_type, "period": period, "period_start": start, "period_end": end,
                     "eur_per_m2": float(value_cell.value), "is_preliminary": "(p)" in period_label})
    check(rows, "Podgorica: no data rows found")
    return pd.DataFrame(rows)


def validate(levels: pd.DataFrame, as_of: pd.Timestamp) -> pd.DataFrame:
    low, high = PLAUSIBLE_EUR_PER_M2
    check(levels["eur_per_m2"].between(low, high).all(), f"Podgorica: values outside EUR {low}-{high}/m2")
    check(not levels.duplicated(["period_type", "period"]).any(), "Podgorica: duplicate periods")

    quarters = levels[levels["period_type"] == "quarter"].sort_values("period_start")
    found = pd.PeriodIndex(quarters["period_start"], freq="Q")
    expected = pd.period_range(FIRST_QUARTER, found.max(), freq="Q")
    missing = expected.difference(found)
    check(missing.empty, f"Podgorica: missing quarters {', '.join(map(str, missing))}")
    change = quarters["eur_per_m2"].pct_change().abs()
    check(change.max() <= MAX_QUARTERLY_CHANGE, f"Podgorica: quarterly change {change.max():.0%} too large")
    check((as_of - quarters["period_end"].max()).days <= MAX_STALENESS_DAYS,
          f"Podgorica: latest quarter {found.max()} is stale")

    years = levels.loc[levels["period_type"] == "year", "period_start"].dt.year
    last_full_year = found.max().year - (0 if found.max().quarter == 4 else 1)
    missing_years = set(range(FIRST_YEAR, last_full_year + 1)) - set(years)
    check(not missing_years, f"Podgorica: missing annual averages {sorted(missing_years)}")
    return levels


def main() -> int:
    setup_logging()
    as_of = pd.Timestamp(run_date())
    try:
        url = find_workbook_url()
        content = fetch(url).content
        save_raw("monstat_dwelling_prices_new_buildings.xls", content)
        levels = validate(parse_workbook(content), as_of)
    except CheckFailed as failure:
        log.error("Sanity check failed, nothing written: %s", failure)
        return 1

    levels = levels.sort_values(["period_type", "period_start"]).reset_index(drop=True)
    output = pd.DataFrame({
        "city": "Podgorica",
        "period_type": levels["period_type"],
        "period": levels["period"],
        "period_start": levels["period_start"].dt.date,
        "period_end": levels["period_end"].dt.date,
        "eur_per_m2": levels["eur_per_m2"],
        "is_preliminary": levels["is_preliminary"],
        "dwelling_scope": "new dwellings",
        "source_name": "MONSTAT, average price per m2 of dwellings in new residential buildings",
        "source_url": url,
        "retrieved_date": run_date(),
    })
    latest = levels[levels["period_type"] == "quarter"].iloc[-1]
    log.info("Podgorica: %d rows, latest %s EUR %.0f/m2", len(output), latest["period"], latest["eur_per_m2"])
    write_processed({"apartment_level_podgorica.csv": output})
    return 0


if __name__ == "__main__":
    sys.exit(main())
