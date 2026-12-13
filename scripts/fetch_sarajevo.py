"""Fetch average prices of sold new dwellings in Sarajevo (KM/m2) from the FBiH Institute for Statistics (FZS).

FZS publishes one release per quarter ("CIJENE PRODATIH / PRODANIH NOVIH STANOVA, <quarter> TROMJESEČJE <year>",
first results), each with a PDF and an xls copy. The two 2015 releases are half-years (PRVO / DRUGO
POLUGODIŠTE 2015); quarters follow from 2016-Q1. The release list is read from the FZS WordPress API (posts),
and the xls link from each post, because file names are irregular (e.g. 2016-Q2).

Each xls holds one period. The value is the "Sarajevo" row of the first table under the "ukupno" (total) column
of the average price per m2. The release labels the row "Sarajevo" against "Ostale općine" (other municipalities)
and does not define the area further. Dwellings sold are kept as a sample-size indicator.

Raw files: every xls is downloaded on every run (to validate the whole series), but a raw copy is stored only
when the file is new or its bytes changed since the last stored copy, so data/raw does not grow by ~45 files a week.

Output: data/processed/apartment_level_sarajevo.csv (bam_per_m2; converted to EUR in build.py at the BAM peg)
"""

from __future__ import annotations

import hashlib
import re
import sys

import pandas as pd
import xlrd

from common import (RAW_DIR, CheckFailed, check, fetch, find_period_jumps, log, record_period_jumps, run_date,
                    save_raw, setup_logging, write_processed)

POSTS_API = "https://fzs.ba/?rest_route=/wp/v2/posts&search=NOVIH%20STANOVA&per_page=100&page={page}&_fields=date,title,content"
TITLE = re.compile(r"CIJENE PRODATIH( / PRODANIH)? NOVIH STANOVA,\s*(?:(I|II|III|IV) TROMJESE[ČC]JE|(PRVO|DRUGO) POLUGODI[ŠS]TE)\s+(\d{4})")
XLS_LINK = re.compile(r'href="([^"]+\.xls)"')
ROMAN_QUARTER = {"I": 1, "II": 2, "III": 3, "IV": 4}
FIRST_PERIOD, FIRST_QUARTER = "2015-H1", pd.Period("2016Q1", freq="Q")
PLAUSIBLE_BAM_PER_M2 = (1000, 10_000)
MAX_STALENESS_DAYS = 200  # FZS publishes about 50 days after the quarter
# Quarters with 50-60 dwellings sold move a lot (2021-Q2 +52%): large moves go to the QA review, not a failure.
JUMP_WARN, JUMP_FAIL = 0.20, 1.00


def releases() -> list[dict]:
    posts, page = [], 1
    while True:
        batch = fetch(POSTS_API.format(page=page)).json()
        posts += batch
        if len(batch) < 100:
            break
        page += 1
    found = []
    for post in posts:
        title = re.sub(r"\s+", " ", post["title"]["rendered"])
        match = TITLE.search(title)
        if not match:
            continue  # e.g. the methodology note
        _, quarter, half, year = match.groups()
        if quarter:
            period = pd.Period(f"{year}Q{ROMAN_QUARTER[quarter]}", freq="Q")
            label, period_type = f"{period.year}-Q{period.quarter}", "quarter"
            start, end = period.start_time, period.end_time
        else:
            label, period_type = f"{year}-H{1 if half == 'PRVO' else 2}", "half_year"
            start = pd.Timestamp(f"{year}-{'01' if half == 'PRVO' else '07'}-01")
            end = start + pd.offsets.MonthEnd(6)
        links = sorted(set(XLS_LINK.findall(post["content"]["rendered"])))
        check(len(links) == 1, f"Sarajevo: {label} post has {len(links)} xls links")
        found.append({"period": label, "period_type": period_type, "period_start": start.date(),
                      "period_end": end.normalize().date(), "url": links[0], "published": post["date"][:10]})
    check(found, "Sarajevo: no releases found")
    return found


def raw_name(url: str) -> str:
    return "fzs_" + url.split("/uploads/")[-1].replace("/", "_")


def store_raw(name: str, content: bytes) -> None:
    """Keep a raw copy only if no earlier copy of this file has the same bytes."""
    digest = hashlib.sha256(content).hexdigest()
    stem = name.rsplit(".", 1)[0]
    for earlier in sorted(RAW_DIR.glob(f"*/{stem}*")):
        if hashlib.sha256(earlier.read_bytes()).hexdigest() == digest:
            return
    save_raw(name, content)


def parse(content: bytes, period: str) -> tuple[float, float]:
    """(KM per m2, dwellings sold) from the Sarajevo row of the first price table."""
    sheet = xlrd.open_workbook(file_contents=content).sheet_by_index(0)
    cells = [[str(v).strip() for v in sheet.row_values(r)] for r in range(sheet.nrows)]
    header = next(((r, c) for r, row in enumerate(cells) for c, v in enumerate(row) if v.lower() == "ukupno"), None)
    check(header is not None, f"Sarajevo {period}: no 'ukupno' column header (layout changed?)")
    header_row, column = header
    row = next((r for r in range(header_row + 1, len(cells)) if any(v == "Sarajevo" for v in cells[r][:3])), None)
    check(row is not None, f"Sarajevo {period}: no 'Sarajevo' row under the price table")
    count_column = next((c for c, v in enumerate(cells[header_row]) if v.lower() == "broj"), None)
    try:
        price = float(cells[row][column])
        dwellings = float(cells[row][count_column]) if count_column is not None else float("nan")
    except ValueError:
        raise CheckFailed(f"Sarajevo {period}: non-numeric value {cells[row][column]!r}") from None
    check(PLAUSIBLE_BAM_PER_M2[0] <= price <= PLAUSIBLE_BAM_PER_M2[1], f"Sarajevo {period}: {price} KM/m2 implausible")
    return price, dwellings


def validate(data: pd.DataFrame, as_of: pd.Timestamp) -> list[dict]:
    check(data["period"].is_unique, "Sarajevo: duplicate periods")
    check(data["period"].iloc[0] == FIRST_PERIOD, f"Sarajevo: first period {data['period'].iloc[0]}")
    quarters = pd.PeriodIndex(data.loc[data["period_type"] == "quarter", "period"].str.replace("-", ""), freq="Q")
    check(quarters.min() == FIRST_QUARTER, f"Sarajevo: first quarter {quarters.min()}")
    gaps = pd.period_range(quarters.min(), quarters.max(), freq="Q").difference(quarters)
    check(gaps.empty, f"Sarajevo: missing quarters {', '.join(map(str, gaps))}")
    check((as_of - quarters.max().end_time).days <= MAX_STALENESS_DAYS, f"Sarajevo: latest quarter {quarters.max()} is stale")
    return find_period_jumps("fzs_new_dwellings", "Sarajevo", data["period"].tolist(), data["bam_per_m2"].tolist(),
                             warn=JUMP_WARN, fail=JUMP_FAIL)


def main() -> int:
    setup_logging()
    as_of = pd.Timestamp(run_date())
    try:
        rows = []
        for release in releases():
            content = fetch(release["url"]).content
            store_raw(raw_name(release["url"]), content)
            price, dwellings = parse(content, release["period"])
            rows.append({**release, "bam_per_m2": price, "dwellings_sold": dwellings})
        data = pd.DataFrame(rows).sort_values("period_start").reset_index(drop=True)
        jumps = validate(data, as_of)
    except CheckFailed as failure:
        log.error("Sanity check failed, nothing written: %s", failure)
        return 1

    out = pd.DataFrame({
        "city": "Sarajevo",
        "period_type": data["period_type"],
        "period": data["period"],
        "period_start": data["period_start"],
        "period_end": data["period_end"],
        "bam_per_m2": data["bam_per_m2"],
        "dwellings_sold": data["dwellings_sold"].astype("Int64"),
        "is_preliminary": True,  # FZS publishes these as first results
        "dwelling_scope": "new dwellings",
        "source_name": "Institute for Statistics of FBiH (FZS), prices of sold new dwellings, Sarajevo (first results)",
        "source_url": data["url"],
        "retrieved_date": run_date(),
    })
    log.info("Sarajevo: %d periods %s to %s, %.0f to %.0f KM/m2", len(out), out["period"].iloc[0], out["period"].iloc[-1],
             out["bam_per_m2"].iloc[0], out["bam_per_m2"].iloc[-1])
    write_processed({"apartment_level_sarajevo.csv": out})
    record_period_jumps("sarajevo_prices", jumps)
    return 0


if __name__ == "__main__":
    sys.exit(main())
