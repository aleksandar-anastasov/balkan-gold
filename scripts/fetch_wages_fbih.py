"""Fetch the average monthly net wage of the Federation of BiH (KM) from the FBiH Institute for Statistics (FZS).

Sarajevo's wage line (decision 2026-12-19): FZS monthly releases "PROSJEČNA MJESEČNA ISPLAĆENA NETO (I BRUTO)
PLAĆA ZAPOSLENIH PO PODRUČJIMA KD BiH 2010, <month> <year>", one xlsx per month. Entity-wide, like the other
cities' nationwide wages. The release list comes from the FZS WordPress API (posts) and the xlsx link from each
post, as in fetch_sarajevo.py. Reuse terms: attribution required (docs/sources.md).

Each workbook's first sheet is the net wage. Its header row labels the value columns "<month> <year>" in Roman
numerals (e.g. "X 2026"; earlier releases also the previous month) and "0 <year>" / "Ø <year>" for the previous
year's average (from the 2018 average on). Index columns carry two-line labels and are ignored. Values are read
from the "UKUPNO" (total) row.

Two releases of 2016 are on the FZS server but not linked from any post (January and March 2016, uploaded with
the site migration of June 2016); they are read from their fixed URLs in UNLINKED_RELEASES.

Checks: every month from 2016-01 to the latest is present, a month printed in two releases has the same value
in both, the mean of a year's months is within 1% of the published annual average where FZS prints one, and the
latest month is recent. A layout change (no first-sheet labels, no UKUPNO row) stops the run.

Raw files: every xlsx is read on every run; a raw copy is stored only when new or changed (as fetch_sarajevo.py).
Output: data/processed/net_wage_fbih.csv (monthly, KM; converted to EUR in build_measures.py at the BAM peg)
"""

from __future__ import annotations

import io
import re
import sys
import zipfile
from urllib.parse import quote

import pandas as pd

from common import (CheckFailed, check, fetch, find_period_jumps, log, record_period_jumps, run_date,
                    setup_logging, store_raw, write_processed)
from fetch_sarajevo import raw_name
from fetch_wages_croatia import read_sheet

POSTS_API = ("https://fzs.ba/?rest_route=/wp/v2/posts&search=" + quote("ISPLAĆENA NETO")
             + "&per_page=100&page={page}&_fields=date,title,content")
TITLE = re.compile(r"PROSJE[ČC]NA MJESE[ČC]NA ISPLA[ĆC]ENA NETO", re.IGNORECASE)
XLSX_LINK = re.compile(r'href="([^"]+\.xlsx)"')
UNLINKED_RELEASES = ["http://fzs.ba/wp-content/uploads/2016/06/8.1.1.xlsx",   # January 2016
                     "http://fzs.ba/wp-content/uploads/2016/06/8.1.3.xlsx"]   # March 2016
LABEL = re.compile(r"^(0|Ø|[IVX]+) (\d{4})\.?$")
ROMAN = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII"]
FIRST_MONTH = pd.Period("2016-01", freq="M")
PLAUSIBLE_KM = (500, 5000)
ANNUAL_TOLERANCE = 0.01
MAX_STALENESS_DAYS = 120  # FZS publishes about 45 days after the month
JUMP_WARN, JUMP_FAIL = 0.20, 0.50
SOURCE_NAME = "Institute for Statistics of FBiH (FZS), average monthly paid net wage, Federation of BiH, total"


def release_urls() -> list[str]:
    posts, page = [], 1
    while True:
        batch = fetch(POSTS_API.format(page=page)).json()
        posts += batch
        if len(batch) < 100:
            break
        page += 1
    urls = []
    for post in posts:
        if not TITLE.search(re.sub(r"\s+", " ", post["title"]["rendered"])):
            continue
        links = sorted(set(XLSX_LINK.findall(post["content"]["rendered"])))
        if len(links) == 1:
            urls.append(links[0])
        else:
            # One release (November 2021) has a PDF only; its month is also printed in the next release.
            log.info("FBiH wages: post of %s has %d xlsx links, skipped", post["date"][:10], len(links))
    check(len(urls) > 100, f"FBiH wages: only {len(urls)} releases found (API or titles changed?)")
    return urls + UNLINKED_RELEASES


def first_sheet_name(book: zipfile.ZipFile) -> str:
    names = re.findall(r'<sheet [^>]*name="([^"]+)"', book.read("xl/workbook.xml").decode("utf-8"))
    check(names, "FBiH wages: workbook without sheets")
    return names[0]


def parse(content: bytes, url: str) -> dict[str, float]:
    """{'2026-10': 1752.0, '2025': 1594.0, ...} from the UKUPNO row of the first sheet."""
    book = zipfile.ZipFile(io.BytesIO(content))
    cells = read_sheet(book, first_sheet_name(book), "FBiH wages")
    labels = {}
    for (column, row), text in cells.items():
        match = LABEL.match(text.strip())
        if match and row <= 10:
            labels[column] = match
    check(labels, f"FBiH wages: no period labels in {url} (layout changed?)")
    totals = [row for (column, row), text in cells.items() if text.strip().upper() == "UKUPNO"]
    check(len(totals) == 1, f"FBiH wages: {len(totals)} UKUPNO rows in {url}")
    values = {}
    for column, match in labels.items():
        period, year = match[1], int(match[2])
        key = str(year) if period in ("0", "Ø") else f"{year}-{ROMAN.index(period) + 1:02d}"
        raw = cells.get((column, totals[0]))
        try:
            values[key] = float(raw)
        except (TypeError, ValueError):
            raise CheckFailed(f"FBiH wages: non-numeric {raw!r} for {key} in {url}") from None
    return values


def collect(urls: list[str]) -> tuple[pd.Series, pd.Series, dict[str, str]]:
    """Monthly and annual values across releases; a period printed twice must agree."""
    months, years, source = {}, {}, {}
    for url in urls:
        content = fetch(url).content
        store_raw(raw_name(url), content)
        for key, value in parse(content, url).items():
            target = years if len(key) == 4 else months
            check(target.get(key, value) == value,
                  f"FBiH wages: {key} is {target.get(key)} in one release and {value} in {url}")
            target[key] = value
            source.setdefault(key, url)
    monthly = pd.Series(months).sort_index()
    monthly.index = pd.PeriodIndex(monthly.index, freq="M")
    return monthly[monthly.index >= FIRST_MONTH], pd.Series(years, dtype=float).sort_index(), source


def validate(monthly: pd.Series, annual: pd.Series, as_of: pd.Timestamp) -> list[dict]:
    check(monthly.between(*PLAUSIBLE_KM).all(), f"FBiH wages: values outside {PLAUSIBLE_KM} KM")
    check(monthly.index.min() == FIRST_MONTH, f"FBiH wages: first month {monthly.index.min()}")
    gaps = pd.period_range(FIRST_MONTH, monthly.index.max(), freq="M").difference(monthly.index)
    check(gaps.empty, f"FBiH wages: missing months {', '.join(map(str, gaps))}")
    check((as_of - monthly.index.max().end_time).days <= MAX_STALENESS_DAYS,
          f"FBiH wages: latest month {monthly.index.max()} is stale")
    for year, published in annual.items():
        own = monthly[monthly.index.year == int(year)]
        if len(own) == 12:
            gap = own.mean() / published - 1
            check(abs(gap) <= ANNUAL_TOLERANCE,
                  f"FBiH wages: mean of {year} months {own.mean():.1f} vs published average {published} ({gap:+.2%})")
    return find_period_jumps("fzs_net_wage", "FBiH", [str(m) for m in monthly.index], monthly.tolist(),
                             warn=JUMP_WARN, fail=JUMP_FAIL)


def main() -> int:
    setup_logging()
    as_of = pd.Timestamp(run_date())
    try:
        monthly, annual, source = collect(release_urls())
        jumps = validate(monthly, annual, as_of)
    except CheckFailed as failure:
        log.error("Sanity check failed, nothing written: %s", failure)
        return 1

    out = pd.DataFrame({
        "city": "Sarajevo",
        "country_code": "BA",
        "period_type": "month",
        "period": [str(m) for m in monthly.index],
        "period_start": [m.start_time.date() for m in monthly.index],
        "period_end": [m.end_time.normalize().date() for m in monthly.index],
        "net_wage": monthly.to_numpy(),
        "currency": "BAM",
        "obs_status": "",
        "is_break": False,
        "source_name": SOURCE_NAME,
        "source_url": [source[str(m)] for m in monthly.index],
        "retrieved_date": run_date(),
    })
    log.info("FBiH wages: %d months %s to %s; %d published annual averages checked", len(out), out["period"].iloc[0],
             out["period"].iloc[-1], len(annual))
    write_processed({"net_wage_fbih.csv": out})
    record_period_jumps("wages_fbih", jumps)
    return 0


if __name__ == "__main__":
    sys.exit(main())
