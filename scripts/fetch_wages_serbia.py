"""Fetch the average monthly net wage for Serbia (RSD) from SORS open data.

Source: SORS open data, dataset 2403040101IND01 (CSV download link, Latin/English version), Republic of
Serbia, monthly from 1977. Only 2009-01 onward is kept: 2009 gives 2010 a previous period to compare with.
SORS marks time-series breaks (status B) in 2009-01 and 2018-01; they are kept as published and flagged
is_break. Conversion to EUR and annual averages happen in build.py.

Output: data/processed/net_wage_serbia.csv
"""

from __future__ import annotations

import io
import sys

import pandas as pd

from common import (CheckFailed, check, fetch, find_period_jumps, log, record_period_jumps, run_date, save_raw,
                    setup_logging, write_processed)

DATASET_ID = "2403040101IND01"
DATASET_URL = f"https://opendata.stat.gov.rs/data/WcfJsonRestService.Service1.svc/dataset/{DATASET_ID}/3/csv"
COLUMNS = ["idindikator", "IDTer", "nTer", "mes", "god", "vrednost", "idJedinicaMere", "nJedinicaMere", "nIzvorI",
           "Indikator", "IDStatusPodatka", "nStatusPodatka"]
FIRST_MONTH = "2009-01"
MAX_STALENESS_DAYS = 150  # SORS publishes about two months after the reference month
JUMP_WARN, JUMP_FAIL = 0.20, 0.50  # December bonuses lift the month by about 10-15%


def parse(content: bytes, dataset_id: str = DATASET_ID, indicator: str = "Average net earnings") -> pd.DataFrame:
    raw = pd.read_csv(io.StringIO(content.decode("utf-8-sig")), dtype=str, keep_default_na=False)
    check(list(raw.columns) == COLUMNS, f"Serbia wages: unexpected columns {list(raw.columns)}")
    check((raw["idindikator"] == dataset_id).all(), "Serbia wages: unexpected indicator id")
    check((raw["Indikator"] == indicator).all(), f"Serbia wages: not the {indicator.lower()} indicator")
    check((raw["IDTer"] == "RS").all(), "Serbia wages: territory other than the Republic of Serbia")
    check((raw["idJedinicaMere"] == "RSD").all(), "Serbia wages: unit other than RSD")
    raw["month"] = pd.PeriodIndex(raw["god"] + "-" + raw["mes"], freq="M")
    data = raw[raw["month"] >= pd.Period(FIRST_MONTH, freq="M")].copy()
    check((data["vrednost"] != "").all(), "Serbia wages: empty values")
    data["value"] = data["vrednost"].astype(float)
    return data.sort_values("month").reset_index(drop=True)


def validate(data: pd.DataFrame, as_of: pd.Timestamp) -> list[dict]:
    check((data["value"] > 0).all(), "Serbia wages: non-positive values")
    months = pd.PeriodIndex(data["month"])
    check(months.is_unique, "Serbia wages: duplicate months")
    check(months.min() == pd.Period(FIRST_MONTH, freq="M"), f"Serbia wages: first month {months.min()}")
    gaps = pd.period_range(months.min(), months.max(), freq="M").difference(months)
    check(gaps.empty, f"Serbia wages: missing months {', '.join(map(str, gaps[:6]))}")
    check((as_of - months.max().end_time).days <= MAX_STALENESS_DAYS,
          f"Serbia wages: latest month {months.max()} is stale")
    return find_period_jumps(DATASET_ID, "RS", [str(m) for m in months], data["value"].tolist(),
                             warn=JUMP_WARN, fail=JUMP_FAIL)


def main() -> int:
    setup_logging()
    as_of = pd.Timestamp(run_date())
    try:
        response = fetch(DATASET_URL)
        save_raw(f"sors_{DATASET_ID}_net_wage.csv", response.content)
        data = parse(response.content)
        jumps = validate(data, as_of)
    except CheckFailed as failure:
        log.error("Sanity check failed, nothing written: %s", failure)
        return 1

    out = pd.DataFrame({
        "city": "Belgrade",
        "country_code": "RS",
        "period_type": "month",
        "period": data["month"].astype(str),
        "period_start": data["month"].map(lambda m: m.start_time.date()),
        "period_end": data["month"].map(lambda m: m.end_time.date()),
        "net_wage": data["value"],
        "currency": "RSD",
        "obs_status": data["nStatusPodatka"],
        "is_break": data["IDStatusPodatka"] == "B",
        "source_name": f"Statistical Office of Serbia, average net earnings, Republic of Serbia (open data {DATASET_ID})",
        "source_url": DATASET_URL,
        "retrieved_date": run_date(),
    })
    log.info("Serbia wages: %d months %s to %s; breaks at %s", len(out), out["period"].iloc[0],
             out["period"].iloc[-1], ", ".join(out.loc[out["is_break"], "period"]) or "none")
    write_processed({"net_wage_serbia.csv": out})
    record_period_jumps("wages_serbia", jumps)
    return 0


if __name__ == "__main__":
    sys.exit(main())
