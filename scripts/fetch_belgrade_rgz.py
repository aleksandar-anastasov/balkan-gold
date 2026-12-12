"""Fetch the Republic Geodetic Authority (RGZ) average apartment price for Belgrade, EUR/m2, per quarter.

Source: RGZ quarterly real-estate market reports (PDF), "Табела 10: Статистика цена станова у градовима",
row "БЕОГРАД*": recorded sales in the cadastral municipalities of Belgrade's inner urban area. The row holds
median, average, a dispersion %, and the number of sales, for all flats, existing flats and new flats; the
total average is used. Only the layout used from 2026 is parsed; earlier reports use another table and are
skipped. Any change to the table, the row or its footnote fails the run.

RGZ's published reuse terms are unclear (and are not requested), so this is an unpublished source (common.UNPUBLISHED_SOURCES): raw PDFs
and the output stay in the gitignored data/unpublished/ and feed only the cross-check report.
As a cross-check it fails soft: a failure is a warning in the QA report and the weekly run carries on.

Output: data/unpublished/apartment_level_belgrade_rgz.csv
"""

from __future__ import annotations

import io
import re
import sys
from urllib.parse import unquote, urljoin

import pandas as pd
import pdfplumber

from build import MEASURED_LINES
from common import (PROCESSED_DIR, UNPUBLISHED_DIR, UNPUBLISHED_SOURCES, check, fetch, log, run_date, run_source,
                    save_raw, setup_logging, write_processed)

SOURCE_ID = "belgrade_rgz"
LISTING_URL = "https://www.rgz.gov.rs/kvartalni-polugodi%C5%A1nji-i-godi%C5%A1nji-izve%C5%A1taji"
REPORT_LINK = re.compile(r'href="([^"]+\.pdf)"', re.IGNORECASE)
REPORT_NAME = re.compile(r"Квартални извештај (I|II|III|IV) (\d{4})", re.IGNORECASE)
QUARTERS = {"I": 1, "II": 2, "III": 3, "IV": 4}
FIRST_YEAR = 2026  # the Table 10 layout parsed here starts with the Q1 2026 report
TABLE_TITLE = "Табела 10: Статистика цена станова у градовима"
FOOTNOTE = re.compile(r"^\*Статистика цена станова за Град Београд обрачуната је за станове у катастарским "
                      r"општинама (у )?уже[мг]")
INT = r"\d{1,3}(?:\.\d{3})*"   # 3.080 = 3,080
DEC = r"\d{1,3},\d{2}"         # 13,85 = 13.85
GROUP = rf"({INT}) ({INT}) ({DEC}) ({INT})"  # median, average, dispersion %, number of sales
BELGRADE_ROW = re.compile(rf"^БЕОГРАД\* {GROUP} {GROUP} {GROUP}$")
PLAUSIBLE_EUR_PER_M2 = (1_000, 10_000)
MIN_SALES = 100


def to_int(text: str) -> int:
    return int(text.replace(".", ""))


def report_links(listing_html: str) -> dict[pd.Period, str]:
    """Quarterly report URLs from FIRST_YEAR on, by quarter, read from the listing page."""
    reports = {}
    for href in REPORT_LINK.findall(listing_html):
        match = REPORT_NAME.search(unquote(href))
        if not match or int(match[2]) < FIRST_YEAR:
            continue
        quarter = pd.Period(f"{match[2]}Q{QUARTERS[match[1].upper()]}", freq="Q")
        check(quarter not in reports, f"RGZ: two quarterly reports listed for {quarter}")
        reports[quarter] = urljoin(LISTING_URL, href)
    check(reports, f"RGZ: no quarterly reports from {FIRST_YEAR} found on the listing page (layout changed?)")
    return reports


def parse_report(content: bytes, quarter: pd.Period) -> dict:
    label = f"RGZ {quarter}"
    with pdfplumber.open(io.BytesIO(content)) as pdf:
        pages = [page.extract_text() or "" for page in pdf.pages]
    table_pages = [text for text in pages if TABLE_TITLE in text]
    check(len(table_pages) == 1, f"{label}: expected one page with '{TABLE_TITLE}', found {len(table_pages)}")
    lines = [line.strip() for line in table_pages[0].splitlines()]

    rows = [BELGRADE_ROW.match(line) for line in lines if line.startswith("БЕОГРАД")]
    check(len(rows) == 1 and rows[0] is not None,
          f"{label}: Belgrade row missing or changed: {[line for line in lines if line.startswith('БЕОГРАД')]}")
    check(any(FOOTNOTE.match(line) for line in lines), f"{label}: inner-urban-area footnote missing or changed")

    values = rows[0].groups()
    total, existing, new = (values[i:i + 4] for i in (0, 4, 8))
    average, sales = to_int(total[1]), to_int(total[3])
    low, high = PLAUSIBLE_EUR_PER_M2
    check(low <= average <= high, f"{label}: average {average} EUR/m2 outside {low}-{high}")
    check(sales >= MIN_SALES, f"{label}: only {sales} sales")
    check(sales == to_int(existing[3]) + to_int(new[3]),
          f"{label}: total sales {sales} != existing {existing[3]} + new {new[3]}")
    bounds = sorted([to_int(existing[1]), to_int(new[1])])
    check(bounds[0] - 1 <= average <= bounds[1] + 1,
          f"{label}: total average {average} not between existing and new averages {bounds}")
    return {"eur_per_m2": float(average), "median_eur_per_m2": float(to_int(total[0])), "sales": sales}


def fetch_and_write() -> None:
    unpublished = SOURCE_ID in UNPUBLISHED_SOURCES
    listing = fetch(LISTING_URL)
    reports = report_links(listing.text)
    expected = pd.period_range(min(reports), max(reports), freq="Q")
    missing = expected.difference(pd.PeriodIndex(list(reports)))
    check(missing.empty, f"RGZ: quarterly reports missing for {', '.join(map(str, missing))}")
    rows = []
    for quarter, url in sorted(reports.items()):
        response = fetch(url)
        check(response.content.startswith(b"%PDF"), f"RGZ {quarter}: not a PDF")
        save_raw(f"rgz_quarterly_{quarter.year}Q{quarter.quarter}.pdf", response.content, unpublished=unpublished)
        parsed = parse_report(response.content, quarter)
        rows.append({"city": "Belgrade", "period_type": "quarter", "period": f"{quarter.year}-Q{quarter.quarter}",
                     "period_start": quarter.start_time.date(), "period_end": quarter.end_time.date(),
                     **parsed, "is_preliminary": False, "dwelling_scope": "all flats, inner urban area",
                     "source_name": "Republic Geodetic Authority (RGZ), quarterly market report, Table 10, "
                                    "average price of flats, Belgrade inner urban area",
                     "source_url": url, "retrieved_date": run_date()})
        log.info("RGZ %s: %.0f EUR/m2 average, %d sales", quarter, parsed["eur_per_m2"], parsed["sales"])
    write_processed({f"apartment_level_{SOURCE_ID}.csv": pd.DataFrame(rows)},
                    UNPUBLISHED_DIR if unpublished else PROCESSED_DIR)


def main() -> int:
    setup_logging()
    # A cross-check (or unpublished) source fails soft; as Belgrade's primary it would fail hard.
    soft = MEASURED_LINES[SOURCE_ID].source_role == "crosscheck" or SOURCE_ID in UNPUBLISHED_SOURCES
    return run_source(SOURCE_ID, fetch_and_write, soft=soft)


if __name__ == "__main__":
    sys.exit(main())
