"""Fetch the Statistical Office of Serbia average price per m2 of new dwellings, City of Belgrade.

Source: SORS open data, dataset 05010107IND02 (CSV download link), half-years and annual
averages from 2019, in RSD. Conversion to EUR at the same period's average rate happens in the
build step. The 2011-2018 table (05010105) has no download route: only its form-based viewer.

Output: data/processed/apartment_level_belgrade.csv (RSD/m2)
"""

from __future__ import annotations

import io
import sys

import pandas as pd

from common import CheckFailed, check, fetch, log, run_date, save_raw, setup_logging, write_processed

DATASET_URL = "https://opendata.stat.gov.rs/data/WcfJsonRestService.Service1.svc/dataset/05010107IND02/3/csv"
EXPECTED_COLUMNS = ["idindikator", "mes", "god", "IDTer", "nTer", "vrednost", "idJedinicaMere", "nJedinicaMere",
                    "nIzvorI", "Indikator", "IDStatusPodatka", "nStatusPodatka"]
CITY_TERRITORY_ID = "79014"  # Grad Beograd
CITY_NAME = "Grad Beograd"
PERIOD_CODES = {"00": "year", "P1": "half_year", "P2": "half_year"}
USABLE_STATUS = {"A": False, "P": True}  # status code -> is provisional
FIRST_YEAR = 2019
PLAUSIBLE_RSD_PER_M2 = (50_000, 1_500_000)
STALE_AFTER_DAYS = 400  # the dataset stopped at 2024-H1; warn, do not fail, while that holds


def period_bounds(code: str, year: int) -> tuple[str, pd.Timestamp, pd.Timestamp]:
    if code == "00":
        return str(year), pd.Timestamp(year, 1, 1), pd.Timestamp(year, 12, 31)
    if code == "P1":
        return f"{year}-H1", pd.Timestamp(year, 1, 1), pd.Timestamp(year, 6, 30)
    return f"{year}-H2", pd.Timestamp(year, 7, 1), pd.Timestamp(year, 12, 31)


def parse(content: bytes) -> pd.DataFrame:
    raw = pd.read_csv(io.BytesIO(content), dtype=str, encoding="utf-8-sig")
    check(list(raw.columns) == EXPECTED_COLUMNS, f"Belgrade: columns changed: {list(raw.columns)}")
    check((raw["idindikator"] == "05010107IND02").all(), "Belgrade: unexpected indicator id")
    check((raw["idJedinicaMere"] == "RSD").all(), "Belgrade: unit is no longer RSD")
    unknown = set(raw["mes"]) - set(PERIOD_CODES)
    check(not unknown, f"Belgrade: unknown period codes {sorted(unknown)}")

    city = raw[raw["IDTer"] == CITY_TERRITORY_ID]
    check(not city.empty, f"Belgrade: territory {CITY_TERRITORY_ID} missing")
    check((city["nTer"] == CITY_NAME).all(), f"Belgrade: territory {CITY_TERRITORY_ID} is no longer {CITY_NAME}")
    bad_status = set(city["IDStatusPodatka"]) - set(USABLE_STATUS)
    check(not bad_status, f"Belgrade: unexpected data status {sorted(bad_status)}")

    rows = []
    for record in city.itertuples():
        period, start, end = period_bounds(record.mes, int(record.god))
        rows.append({"period_type": PERIOD_CODES[record.mes], "period": period, "period_start": start,
                     "period_end": end, "rsd_per_m2": float(record.vrednost),
                     "is_preliminary": USABLE_STATUS[record.IDStatusPodatka]})
    return pd.DataFrame(rows).sort_values(["period_type", "period_start"]).reset_index(drop=True)


def validate(levels: pd.DataFrame, as_of: pd.Timestamp) -> None:
    low, high = PLAUSIBLE_RSD_PER_M2
    check(levels["rsd_per_m2"].between(low, high).all(), f"Belgrade: values outside RSD {low:,}-{high:,}/m2")
    check(not levels.duplicated(["period"]).any(), "Belgrade: duplicate periods")

    halves = levels[levels["period_type"] == "half_year"]
    expected = {f"{year}-H{half}" for year in range(FIRST_YEAR, halves["period_start"].max().year + 1) for half in (1, 2)}
    expected = {p for p in expected if pd.Timestamp(p[:4] + ("-01-01" if p.endswith("H1") else "-07-01")) <= halves["period_start"].max()}
    missing = expected - set(halves["period"])
    check(not missing, f"Belgrade: missing half-years {sorted(missing)}")

    for year in levels.loc[levels["period_type"] == "year", "period_start"].dt.year:
        check({f"{year}-H1", f"{year}-H2"} <= set(halves["period"]), f"Belgrade: annual {year} without both halves")

    age = (as_of - halves["period_end"].max()).days
    if age > STALE_AFTER_DAYS:
        log.warning("Belgrade: latest half-year %s ended %d days ago; the source has not been updated since",
                    halves.iloc[-1]["period"], age)


def main() -> int:
    setup_logging()
    as_of = pd.Timestamp(run_date())
    try:
        response = fetch(DATASET_URL)
        save_raw("sors_05010107IND02_dwelling_prices.csv", response.content)
        levels = parse(response.content)
        validate(levels, as_of)
    except CheckFailed as failure:
        log.error("Sanity check failed, nothing written: %s", failure)
        return 1

    output = pd.DataFrame({
        "city": "Belgrade",
        "period_type": levels["period_type"],
        "period": levels["period"],
        "period_start": levels["period_start"].dt.date,
        "period_end": levels["period_end"].dt.date,
        "rsd_per_m2": levels["rsd_per_m2"],
        "is_preliminary": levels["is_preliminary"],
        "dwelling_scope": "new dwellings",
        "source_name": "Statistical Office of Serbia, average price per m2 of new dwellings, City of Belgrade "
                       "(open data 05010107IND02)",
        "source_url": DATASET_URL,
        "retrieved_date": run_date(),
    })
    log.info("Belgrade: %d rows, %s to %s", len(output), output["period"].iloc[0], output["period"].iloc[-1])
    write_processed({"apartment_level_belgrade.csv": output})
    return 0


if __name__ == "__main__":
    sys.exit(main())
