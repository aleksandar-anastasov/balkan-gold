"""One-time history load: NSI average market prices of dwellings in Sofia (capital), 2010-2014.

NSI's survey of average market prices by district centre ended in Q4 2014; later releases give
only index changes (covered by the BIS Sofia index from 2015). The quarterly "HFund" releases are
PDFs. Each release's Table 1 lists the previous and current quarter in BGN/m2 plus an index, so
every quarter appears in up to two releases; the latest (revised) value is kept.

The parser is strict: a wrong file name, a missing or duplicated Sofia row, an index that does not
match its own prices, or diverging revisions stop the run.

Output: data/processed/apartment_level_sofia.csv
"""

from __future__ import annotations

import io
import re
import sys
from dataclasses import dataclass

import pandas as pd
import pdfplumber

from common import CURATED_DIR, CheckFailed, check, fetch, log, run_date, save_raw, setup_logging, write_processed

FILE_URL = "https://www.nsi.bg/file/{file_id}/{file_name}"


@dataclass(frozen=True)
class Release:
    quarter: str  # quarter the release reports on, e.g. "2011Q1"
    file_id: int
    file_name: str  # NSI serves files by id; the name is checked against the response header


# NSI has no index page for these archived releases; ids were found from the file-id sequence.
RELEASES = [
    Release("2010Q2", 18427, "HFund_2010q2.pdf"),
    Release("2010Q3", 18429, "HFund_2010q3.pdf"),
    Release("2010Q4", 18431, "HFund_2010q4.pdf"),
    Release("2011Q1", 18433, "HFund_2011q1.pdf"),
    Release("2011Q2", 18435, "HFund_2011q2.pdf"),
    Release("2011Q3", 18437, "HFund_2011q3.pdf"),
    Release("2011Q4", 18439, "HFund_2011q4.pdf"),
    Release("2012Q1", 18441, "HFund_2012q1.pdf"),
    Release("2012Q2", 18443, "HFund_2012q2.pdf"),
    Release("2012Q3", 18445, "HFund_2012q3.pdf"),
    Release("2012Q4", 18900, "HFund_2012q4_en_SVGK3CX.pdf"),
    Release("2013Q1", 18902, "HFund_2013q1_en_5ELCND8.pdf"),
    Release("2013Q3", 19496, "HFund_2013q3_en_MEW0WQA.pdf"),
    Release("2013Q4", 19654, "HFund_2013q4_en_STLLRFF.pdf"),
    Release("2014Q1", 19771, "HFund_2014q1_en_BAS78O0.pdf"),
    Release("2014Q3", 20014, "HFund_2014q3_en_CD1P4NI_0.pdf"),
    Release("2014Q4", 20132, "HFund_2014q4_en_VTO6MJX.pdf"),
]
FIRST_QUARTER, LAST_QUARTER = "2010Q1", "2014Q4"

# The capital's row label changed over the years and between the Bulgarian and English editions.
CAPITAL_ROW = re.compile(
    r"^(?:София-столица|София \(столица\)|Sofia cap\.|Sofia \(stolitsa\))\s+(\d{3,4}\.\d{2})\s+(\d{3,4}\.\d{2})\s+(\d{2,3}\.\d{1,2})$"
)
PLAUSIBLE_BGN_PER_M2 = (800, 4000)
INDEX_TOLERANCE = 0.15  # published index is rounded to one or two decimals
REVISION_TOLERANCE = 0.02


def parse_release(release: Release) -> list[dict]:
    response = fetch(FILE_URL.format(file_id=release.file_id, file_name=release.file_name))
    disposition = response.headers.get("content-disposition", "")
    check(f'filename="{release.file_name}"' in disposition,
          f"NSI file {release.file_id}: expected {release.file_name}, got {disposition!r}")
    save_raw(f"nsi_{release.file_name}", response.content)

    with pdfplumber.open(io.BytesIO(response.content)) as pdf:
        lines = [line.strip() for page in pdf.pages for line in (page.extract_text() or "").splitlines()]
    capital_rows = [CAPITAL_ROW.match(line) for line in lines]
    capital_rows = [match for match in capital_rows if match]
    is_q4 = release.quarter.endswith("Q4")
    expected_rows = 2 if is_q4 else 1  # Q4 releases add an annual table
    label = f"NSI {release.file_name}"
    check(len(capital_rows) == expected_rows, f"{label}: found {len(capital_rows)} Sofia rows, expected {expected_rows}")

    previous, current, index = (float(value) for value in capital_rows[0].groups())  # Table 1 comes first
    check(abs(current / previous * 100 - index) <= INDEX_TOLERANCE,
          f"{label}: index {index} does not match {current}/{previous} (columns moved?)")

    this_quarter = pd.Period(release.quarter, freq="Q")
    source_url = FILE_URL.format(file_id=release.file_id, file_name=release.file_name)
    return [
        {"quarter": this_quarter - 1, "bgn_per_m2": previous, "release": release.quarter, "source_url": source_url},
        {"quarter": this_quarter, "bgn_per_m2": current, "release": release.quarter, "source_url": source_url},
    ]


def combine(observations: pd.DataFrame) -> pd.DataFrame:
    low, high = PLAUSIBLE_BGN_PER_M2
    check(observations["bgn_per_m2"].between(low, high).all(), f"Sofia: values outside BGN {low}-{high}/m2")
    spread = observations.groupby("quarter")["bgn_per_m2"].agg(lambda v: v.max() / v.min() - 1)
    check(spread.max() <= REVISION_TOLERANCE, f"Sofia: releases disagree by {spread.max():.1%} for {spread.idxmax()}")

    latest = observations.sort_values("release").groupby("quarter").tail(1).sort_values("quarter")
    expected = pd.period_range(FIRST_QUARTER, LAST_QUARTER, freq="Q")
    missing = expected.difference(pd.PeriodIndex(latest["quarter"]))
    check(missing.empty, f"Sofia: missing quarters {', '.join(map(str, missing))}")
    return latest[latest["quarter"].isin(expected)].reset_index(drop=True)


def bgn_peg() -> float:
    pegs = pd.read_csv(CURATED_DIR / "fx_pegs.csv", dtype={"currency": "string"})
    rate = pegs.loc[pegs["currency"] == "BGN", "units_per_eur"]
    check(len(rate) == 1, "fx_pegs.csv: expected exactly one BGN row")
    return float(rate.iloc[0])


def main() -> int:
    setup_logging()
    try:
        observations = pd.DataFrame([row for release in RELEASES for row in parse_release(release)])
        quarters = combine(observations)
        units_per_eur = bgn_peg()
    except CheckFailed as failure:
        log.error("Sanity check failed, nothing written: %s", failure)
        return 1

    output = pd.DataFrame({
        "city": "Sofia",
        "period_type": "quarter",
        "period": quarters["quarter"].map(lambda q: f"{q.year}-Q{q.quarter}"),
        "period_start": quarters["quarter"].map(lambda q: q.start_time.date()),
        "period_end": quarters["quarter"].map(lambda q: q.end_time.normalize().date()),
        "bgn_per_m2": quarters["bgn_per_m2"],
        "eur_per_m2": (quarters["bgn_per_m2"] / units_per_eur).round(2),
        "dwelling_scope": "flats",  # exact scope per NSI methodology still to be written up in docs
        "source_name": "NSI, average market prices of dwellings, Sofia (capital), quarterly release " + quarters["release"],
        "source_url": quarters["source_url"],
        "retrieved_date": run_date(),
    })
    log.info("Sofia: %d quarters %s to %s, latest BGN %.2f/m2", len(output), output["period"].iloc[0],
             output["period"].iloc[-1], output["bgn_per_m2"].iloc[-1])
    write_processed({"apartment_level_sofia.csv": output})
    return 0


if __name__ == "__main__":
    sys.exit(main())
