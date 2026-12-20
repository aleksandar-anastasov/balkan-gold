"""Fetch Albania's average monthly gross wage per employee (INSTAT), quarterly, for Tirana's calculated net wage.

INSTAT's wages page links one workbook, paga-tatime-trm<q>_<yyyy>_trm<q>_<yyyy>.xlsx, with the last 13 quarters
of the average monthly gross wage per employee (source: General Directorate of Taxation payroll declarations),
the public and private sector averages, the median and the approved minimum wage, in ALL. Albania publishes no net
wage: build_measures.py turns each quarter's gross into net with the rules in data/curated/tax_parameters.csv
(gross_to_net.py) and flags the result is_calculated.

The workbook drops its oldest quarter each time a new one is added, so quarters already in the processed file are
kept: a quarter in both must agree within REVISION_TOLERANCE (a larger change is a revision, logged; the new
value wins).

Strict checks (any failure writes nothing): one workbook link; the sheet, the unit (Lekë/ALL), the quarter headers
and the average-wage row found; 13 consecutive quarters; values plausible.

Attribution (INSTAT Dissemination Policy, Annex 1): "Source: INSTAT – Institute of Statistics".

Output: data/processed/gross_wage_albania.csv (same columns as the other gross_wage_<country>.csv files)
"""

from __future__ import annotations

import io
import re
import sys
import zipfile
from urllib.parse import urljoin

import pandas as pd

from common import PROCESSED_DIR, CheckFailed, check, fetch, log, run_date, save_raw, setup_logging, write_processed
from fetch_gross_wages import COLUMNS, frame
from fetch_wages_croatia import read_sheet

PAGE = "https://www.instat.gov.al/en/themes/labour-market-and-education/wages/"
LINK = re.compile(r'href="(/media/[^"]+/paga-tatime-trm\d_\d{4}_trm\d_\d{4}\.xlsx)"')
SHEET = "paga_mesat dhe minim"
AVERAGE_ROW = "Average monthly wage gross per employee"
QUARTER = re.compile(r"^(I|II|III|IV)/(\d{2})$")
ROMAN = {"I": 1, "II": 2, "III": 3, "IV": 4}
QUARTERS_PER_FILE = 13
PLAUSIBLE_ALL = (30_000, 300_000)
REVISION_TOLERANCE = 0.005
OUTPUT = "gross_wage_albania.csv"
SOURCE_NAME = "INSTAT – Institute of Statistics, average monthly gross wage per employee (tax administration data)"


def parse(content: bytes) -> pd.DataFrame:
    cells = read_sheet(zipfile.ZipFile(io.BytesIO(content)), SHEET, "Albania wages")
    rows: dict[int, dict[str, str]] = {}
    for (column, row), value in cells.items():
        rows.setdefault(row, {})[column] = value
    check(any(v.strip() == "Lekë/ALL" for r in rows.values() for v in r.values()), "Albania wages: unit Lekë/ALL not found")
    header = [r for r, cols in rows.items() if sum(bool(QUARTER.match(v)) for v in cols.values()) >= QUARTERS_PER_FILE]
    check(len(header) == 1, f"Albania wages: {len(header)} quarter header rows")
    quarters = {column: QUARTER.match(value) for column, value in rows[header[0]].items() if QUARTER.match(value)}
    average = [r for r, cols in rows.items() if any(v.strip() == AVERAGE_ROW for v in cols.values())]
    check(len(average) == 1, f"Albania wages: {len(average)} rows labelled {AVERAGE_ROW!r}")
    periods, values = [], []
    for column, match in sorted(quarters.items(), key=lambda kv: (len(kv[0]), kv[0])):
        periods.append(pd.Period(f"{2000 + int(match[2])}Q{ROMAN[match[1]]}", freq="Q"))
        values.append(float(rows[average[0]][column]))
    check(len(periods) == QUARTERS_PER_FILE, f"Albania wages: {len(periods)} quarters, expected {QUARTERS_PER_FILE}")
    check(all(b - a == 1 * a.freq for a, b in zip(periods, periods[1:])), "Albania wages: quarters not consecutive")
    check(all(PLAUSIBLE_ALL[0] <= v <= PLAUSIBLE_ALL[1] for v in values), f"Albania wages: implausible values {values}")
    return pd.DataFrame({"period": periods, "gross_wage": values})


def keep_history(new: pd.DataFrame) -> pd.DataFrame:
    """Quarters from the previous processed file that the workbook no longer carries."""
    path = PROCESSED_DIR / OUTPUT
    if not path.exists():
        return new
    old = pd.read_csv(path, dtype={"period": str})
    merged = old.merge(new[["period", "gross_wage"]], on="period", how="left", suffixes=("", "_new"))
    for row in merged.dropna(subset=["gross_wage_new"]).itertuples():
        if abs(row.gross_wage_new / row.gross_wage - 1) > REVISION_TOLERANCE:
            log.info("Albania wages %s: revised %.0f -> %.0f ALL", row.period, row.gross_wage, row.gross_wage_new)
    older = old[~old["period"].isin(new["period"])]
    return pd.concat([older, new], ignore_index=True).sort_values("period").reset_index(drop=True)


def main() -> int:
    setup_logging()
    try:
        links = sorted(set(LINK.findall(fetch(PAGE).text)))
        check(len(links) == 1, f"Albania wages: expected one wage workbook on {PAGE}, found {links}")
        url = urljoin(PAGE, links[0])
        content = fetch(url).content
        save_raw(f"instat_{url.rsplit('/', 1)[-1]}", content)
        parsed = parse(content)
        new = frame("Tirana", "AL", "quarter", list(parsed["period"]), list(parsed["gross_wage"]), "ALL",
                    SOURCE_NAME, url)
        table = keep_history(new)[COLUMNS]
        check(table["period"].is_unique, "Albania wages: duplicate quarters after merging history")
    except CheckFailed as failure:
        log.error("Sanity check failed, nothing written: %s", failure)
        return 1
    log.info("Albania gross wage: %d quarters %s to %s, latest %.0f ALL", len(table), table["period"].iloc[0],
             table["period"].iloc[-1], table["gross_wage"].iloc[-1])
    write_processed({OUTPUT: table})
    return 0


if __name__ == "__main__":
    sys.exit(main())
