"""Fetch Zagreb's median price per m2 of all flats sold from the Ministry's annual real estate market review.

The Ministry of Physical Planning, Construction and State Assets (MPGI) publishes "Pregled tržišta nekretnina
Republike Hrvatske" once a year as a PDF at a fixed URL pattern. Table 3.2 gives, per county and county seat, the
number of flats/apartments sold and their median price per m2 for the edition year and the year before, with
the annual change of each. The row used is "Grad Zagreb". All flats sold (new and existing, every seller), from
the tax administration's register of contracts, so it is a broader basis than DZS's new dwellings (Zagreb's
primary line); build.py uses it as Zagreb's Official cross-check.

Unit: HRK in the editions to 2021, EUR from the 2023 edition (read from the table caption, never assumed).
When two editions give the same year, the newer one wins (MPGI revises the previous year).

Strict checks (any failure writes nothing, so the last good file stays): caption, unit and years found; one
Grad Zagreb row; the printed annual changes match the values (within rounding); values plausible; the newest
edition is at most MAX_STALENESS_YEARS old. The 2022 edition has no usable text layer (fonts without a
character map); its two years are covered by the 2021 and 2023 editions, so it is not downloaded.

Reuse (mpgi.gov.hr/uvjeti-koristenja/76): "ponovna upotreba je dopuštena uz uvjet da bude naveden izvor
podataka" (reuse allowed provided the source is named).

Output: data/processed/apartment_level_zagreb_mpgi.csv (one row per year)
"""

from __future__ import annotations

import io
import re
import sys

import pandas as pd
import pdfplumber
import requests

from common import CheckFailed, check, fetch, fetch_unless_unchanged, log, run_date, setup_logging, write_processed

URL = "https://mpgi.gov.hr/UserDocsImages/dokumenti/stambeno/Pregled-trzista-nekretnina-{year}.pdf"
FIRST_EDITION = 2020  # earlier editions are not at this pattern (2018 and 2019 return 404)
KNOWN_UNREADABLE = {2022}
MAX_STALENESS_YEARS = 2
# Matched with all spaces removed: the PDFs sometimes split a word ("B roj").
CAPTION = re.compile(r"Tablica3\.2\.?:Brojprodanihstanova/apartmanaimedijalnacijenastana/apartmanapom2u"
                     r"(HRK|EUR).{0,200}?u(\d{4})\.i(\d{4})\.godini")
NUMBER = r"(\d{1,3}(?:\.\d{3})*)"
CHANGE = r"(-?\d{1,3},\d)%"
ROW = re.compile(rf"^Grad Zagreb {NUMBER} {NUMBER} {CHANGE} {NUMBER} {NUMBER} {CHANGE}$", re.M)
PLAUSIBLE_PER_M2 = {"HRK": (5_000, 30_000), "EUR": (700, 6_000)}
SOURCE_NAME = ("Ministry of Physical Planning, Construction and State Assets (MPGI), Pregled tržišta nekretnina "
               "{edition}, table 3.2, median price per m2 of flats/apartments sold, Grad Zagreb")


def number(text: str) -> int:
    return int(text.replace(".", ""))


def percent(text: str) -> float:
    return float(text.replace(",", "."))


def parse(content: bytes, edition: int) -> list[dict]:
    """Both years of the Grad Zagreb row in table 3.2."""
    with pdfplumber.open(io.BytesIO(content)) as pdf:
        for page in pdf.pages:
            text = page.extract_text() or ""
            caption = CAPTION.search("".join(text.split()))
            if not caption or not ROW.search(text):
                continue
            unit, first, second = caption[1], int(caption[2]), int(caption[3])
            check((first, second) == (edition - 1, edition),
                  f"MPGI {edition}: table 3.2 covers {first}-{second}, expected {edition - 1}-{edition}")
            rows = ROW.findall(text)
            check(len(rows) == 1, f"MPGI {edition}: {len(rows)} Grad Zagreb rows under table 3.2")
            count_a, count_b, count_change, price_a, price_b, price_change = rows[0]
            counts, prices = (number(count_a), number(count_b)), (number(price_a), number(price_b))
            for label, (a, b), printed in (("sales", counts, count_change), ("median", prices, price_change)):
                computed = (b / a - 1) * 100
                check(abs(computed - percent(printed)) <= 0.15,
                      f"MPGI {edition}: printed {label} change {printed}% but the values give {computed:.1f}%")
            low, high = PLAUSIBLE_PER_M2[unit]
            check(all(low <= p <= high for p in prices), f"MPGI {edition}: medians {prices} {unit}/m2 implausible")
            return [{"year": year, "unit": unit, "median": price, "sales": count, "edition": edition}
                    for year, price, count in ((first, prices[0], counts[0]), (second, prices[1], counts[1]))]
    raise CheckFailed(f"MPGI {edition}: table 3.2 with a Grad Zagreb row not found (layout changed?)")


def editions() -> list[int]:
    """Edition years published at the URL pattern, from FIRST_EDITION to this year."""
    found = []
    for year in range(FIRST_EDITION, pd.Timestamp(run_date()).year + 1):
        if year in KNOWN_UNREADABLE:
            continue
        try:
            fetch(URL.format(year=year), method="HEAD")
            found.append(year)
        except requests.HTTPError as error:
            check(error.response.status_code == 404, f"MPGI {year}: HTTP {error.response.status_code}")
    return found


def main() -> int:
    setup_logging()
    try:
        years: dict[int, dict] = {}
        published = editions()
        check(published, "MPGI: no edition found at the URL pattern")
        for edition in published:
            url = URL.format(year=edition)
            content, _ = fetch_unless_unchanged(url, f"mpgi_{url.rsplit('/', 1)[-1]}")
            for row in parse(content, edition):
                if row["year"] in years:  # the newer edition revises the year before
                    old = years[row["year"]]
                    log.info("MPGI %d: %d edition revises %s %d -> %d", row["year"], edition, row["unit"], old["median"],
                             row["median"])
                years[row["year"]] = {**row, "url": url}
        newest = max(published)
        check(pd.Timestamp(run_date()).year - newest <= MAX_STALENESS_YEARS, f"MPGI: newest edition {newest} is stale")
        missing = sorted(set(range(min(years), max(years) + 1)) - set(years))
        check(not missing, f"MPGI: no value for {missing}")
    except CheckFailed as failure:
        log.error("Sanity check failed, nothing written: %s", failure)
        return 1
    rows = []
    for year, row in sorted(years.items()):
        rows.append({"city": "Zagreb", "period_type": "year", "period": str(year),
                     "period_start": f"{year}-01-01", "period_end": f"{year}-12-31",
                     "eur_per_m2": row["median"] if row["unit"] == "EUR" else None,
                     "hrk_per_m2": row["median"] if row["unit"] == "HRK" else None,
                     "dwelling_scope": "all flats and apartments sold (new and existing), median",
                     "sales_count": row["sales"], "edition": row["edition"],
                     "source_name": SOURCE_NAME.format(edition=row["edition"]), "source_url": row["url"],
                     "retrieved_date": run_date()})
        log.info("Zagreb MPGI %d: median %d %s/m2 (%d sales, %d edition)", year, row["median"], row["unit"],
                 row["sales"], row["edition"])
    write_processed({"apartment_level_zagreb_mpgi.csv": pd.DataFrame(rows)})
    return 0


if __name__ == "__main__":
    sys.exit(main())
