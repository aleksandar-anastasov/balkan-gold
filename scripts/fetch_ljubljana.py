"""Fetch the Ljubljana price-level anchor: median price per m2 of used flats from the GURS market reports.

GURS (Geodetska uprava Republike Slovenije) publishes a half-year report (Polletno porocilo, first half) and an
annual report (Letno porocilo) as PDF, CC BY 4.0. Both carry a table "Cene in lastnosti prodanih stanovanj na
sekundarnem trgu" with, per analytical area, the sample size and the 25th percentile, median and 75th percentile
price in EUR/m2. The row used is LJUBLJANA (half-year report, Slovenia by area) or TAO LJUBLJANA (annual report,
Ljubljana by local area). GURS publishes the median, not the average, so the anchor is labelled
"median, used flats".

The two newest reports are parsed on every run (they use different table layouts, so both parsers are exercised);
build.py anchors on the newest one whose quarters the Ljubljana index already covers. A report is downloaded
only when its ETag, Last-Modified or size differs from the last saved copy. Strict checks: the run stops
if the caption, the unit, the period or the Ljubljana row cannot be identified, or if the period in the table does
not match the report.

Attribution required by GURS: "Geodetska uprava Republike Slovenije", data type and reference date.

Output: data/processed/apartment_anchor_ljubljana.csv (one row per report; same columns as data/curated/anchors.csv)
"""

from __future__ import annotations

import io
import re
import sys
from email.utils import parsedate_to_datetime
from urllib.parse import urljoin

import pandas as pd
import pdfplumber

from common import CheckFailed, check, fetch, fetch_unless_unchanged, log, run_date, setup_logging, write_processed

MARKET_PAGE = "https://www.e-prostor.gov.si/podrocja/trg-in-vrednosti-nepremicnin/trg-nepremicnin/"
REPORT_LINK = re.compile(r'href="([^"]*/Porocila_o_trgu_nepremicnin/(\d{4})/(Letno|Polletno)_porocilo_za_leto_(\d{4})\.pdf)"')
REPORTS_USED = 2
CAPTION = re.compile(r"Preglednica \d+: Cene in lastnosti prodanih stanovanj na sekundarnem trgu,(.{0,160}?)"
                     r"(?:(1|2)\. polletj[ea] (\d{4})|leto (\d{4}))")
ROW = re.compile(r"^(?:TAO )?LJUBLJANA (\d{1,3}(?:\.\d{3})*) (\d{1,2}\.\d{3}) (\d{1,2}\.\d{3}) (\d{1,2}\.\d{3}) (\d{4}) (\d+)$",
                 re.M)
PLAUSIBLE_EUR_PER_M2 = (1500, 15_000)
MIN_SAMPLE = 200
MAX_STALENESS_DAYS = 400  # the annual report appears in spring, the half-year report in autumn
SOURCE_NAME = ("Geodetska uprava Republike Slovenije (GURS), real estate market report, median price per m2 of "
               "used flats sold, Ljubljana")


def latest_reports() -> list[dict]:
    page = fetch(MARKET_PAGE).text
    reports = {}
    for path, folder, kind, year in REPORT_LINK.findall(page):
        check(folder == year, f"Ljubljana: report {path} filed under {folder}")
        period = year if kind == "Letno" else f"{year}-H1"
        reports[period] = {"period": period, "url": urljoin(MARKET_PAGE, path), "kind": kind,
                           "order": (int(year), kind == "Letno")}
    check(len(reports) >= REPORTS_USED, f"Ljubljana: only {len(reports)} reports linked on {MARKET_PAGE}")
    return sorted(reports.values(), key=lambda r: r["order"], reverse=True)[:REPORTS_USED]


def number(text: str) -> int:
    return int(text.replace(".", ""))


def parse(content: bytes, report: dict) -> dict:
    """Sample size, quartiles and median of the Ljubljana row; every matching table must agree."""
    found = []
    with pdfplumber.open(io.BytesIO(content)) as pdf:
        for page in pdf.pages:
            text = page.extract_text() or ""
            flat = " ".join(text.split())
            for caption in CAPTION.finditer(flat):
                half, half_year, year = caption[2], caption[3], caption[4]
                period = year if year else f"{half_year}-H{half}"
                check(period == report["period"],
                      f"Ljubljana: table period {period} does not match the {report['kind']} report {report['period']}")
                after = text[text.find("Preglednica"):] if "Preglednica" in text else text
                rows = ROW.findall(after)
                if not rows:  # caption without the table itself, e.g. the list of tables
                    continue
                check(after.count("€/m2") >= 3 and "(mediana)" in after and "25." in after and "75." in after,
                      f"Ljubljana {period}: price columns (EUR/m2, 25th percentile, median, 75th percentile) not found")
                check(len(rows) == 1, f"Ljubljana {period}: expected one LJUBLJANA row under the table, found {len(rows)}")
                sample, p25, median, p75, built, area = rows[0]
                found.append({"sample": number(sample), "p25": number(p25), "median": number(median),
                              "p75": number(p75)})
    check(found, f"Ljubljana {report['period']}: no 'Cene in lastnosti prodanih stanovanj na sekundarnem trgu' table")
    check(all(f == found[0] for f in found), f"Ljubljana {report['period']}: tables disagree: {found}")
    row = found[0]
    check(row["p25"] < row["median"] < row["p75"], f"Ljubljana {report['period']}: median outside the quartiles {row}")
    check(PLAUSIBLE_EUR_PER_M2[0] <= row["median"] <= PLAUSIBLE_EUR_PER_M2[1],
          f"Ljubljana {report['period']}: median {row['median']} EUR/m2 implausible")
    check(row["sample"] >= MIN_SAMPLE, f"Ljubljana {report['period']}: sample of {row['sample']} sales too small")
    return row


def period_end(period: str) -> pd.Timestamp:
    year = int(period[:4])
    return pd.Timestamp(year, 6, 30) if period.endswith("-H1") else pd.Timestamp(year, 12, 31)


def main() -> int:
    setup_logging()
    as_of = pd.Timestamp(run_date())
    try:
        rows = []
        for report in latest_reports():
            # the reports are 7-12 MB and rarely change: skipped when HEAD says the saved copy is current
            content, modified = fetch_unless_unchanged(report["url"], f"gurs_{report['url'].rsplit('/', 1)[-1]}")
            values = parse(content, report)
            published = parsedate_to_datetime(modified).date().isoformat() if modified else run_date()
            rows.append({"city": "Ljubljana", "price_type": "sales", "source_role": "primary",
                         "eur_per_m2": values["median"], "period": report["period"], "basis": "median, used flats",
                         "source_name": SOURCE_NAME, "source_url": report["url"],
                         "published_date": published, "confidence": "Medium",
                         "notes": f"{values['sample']} sales; quartiles {values['p25']}-{values['p75']}",
                         "sample_size": values["sample"], "retrieved_date": run_date()})
            log.info("Ljubljana %s: median %d EUR/m2 (%d sales, quartiles %d-%d)", report["period"], values["median"],
                     values["sample"], values["p25"], values["p75"])
        newest = rows[0]["period"]
        check((as_of - period_end(newest)).days <= MAX_STALENESS_DAYS, f"Ljubljana: newest report {newest} is stale")
    except CheckFailed as failure:
        log.error("Sanity check failed, nothing written: %s", failure)
        return 1
    write_processed({"apartment_anchor_ljubljana.csv": pd.DataFrame(rows)})
    return 0


if __name__ == "__main__":
    sys.exit(main())
