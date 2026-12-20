"""Fetch official average gross wages for the countries that also publish an official net wage.

They feed only the gross-to-net validation (gross_to_net.py): the calculator turns each official gross figure into
a net figure, which is compared with the official net figure from the net-wage fetchers. Same sources, same
coverage and currency as the net series:

    North Macedonia  MakStat 125_PazTrud_Mk_bruto_ml      monthly, MKD
    Serbia           SORS open data 2403040101IND02         monthly, RSD
    Montenegro       MONSTAT earnings page (BRUTO)          annual, EUR
    Croatia          DZS place.xlsx 9.3.4 (old method) to 2014-12, 9.3.3 (JOPPD) from 2015-01, monthly;
                     kuna years rebuilt from DZS euro figures, as for the net series (no 2026 extension)
    Slovenia         SiStat 0701087S, 0701054S, 0701015S (gross earnings), monthly, EUR

Outputs: data/processed/gross_wage_<north_macedonia|serbia|montenegro|croatia|slovenia>.csv
"""

from __future__ import annotations

import io
import sys
import zipfile

import pandas as pd

import fetch_wages_croatia as croatia
import fetch_wages_montenegro as montenegro
import fetch_wages_pxweb as pxweb
import fetch_wages_serbia as serbia
from common import CheckFailed, check, fetch, fetch_shared, log, run_date, save_raw, setup_logging, write_processed

MK_GROSS = pxweb.Country("gross_wage_north_macedonia.csv", "Skopje", "MK", "month", [
    pxweb.Table("makstat_125_bruto", "https://makstat.stat.gov.mk/PXWeb/api/v1/en/MakStat/PazarNaTrud/Plati/"
                "MesecnaBrutoNeto/125_PazTrud_Mk_bruto_ml.px", {"Сектор": ["100"]},
                lambda key: pxweb.month_from_code(key[1]), "MKD",
                "State Statistical Office of North Macedonia (MakStat), average paid gross wage per employee, total"),
])
SI_GROSS = pxweb.Country("gross_wage_slovenia.csv", "Ljubljana", "SI", "month", [
    pxweb.slovenia_table("0701087S", "2005-2015", "gross"), pxweb.slovenia_table("0701054S", "2014-2024", "gross"),
    pxweb.slovenia_table("0701015S", "2023 onward", "gross"),
])
RS_DATASET = "2403040101IND02"
RS_URL = f"https://opendata.stat.gov.rs/data/WcfJsonRestService.Service1.svc/dataset/{RS_DATASET}/3/csv"
HR_OLD_SHEET, HR_JOPPD_SHEET = "9.3.4.", "9.3.3."
COLUMNS = ["city", "country_code", "period_type", "period", "period_start", "period_end", "gross_wage", "currency",
           "source_name", "source_url", "retrieved_date"]


def frame(city: str, code: str, period_type: str, periods: list[pd.Period], values: list[float], currency,
          source_name, source_url) -> pd.DataFrame:
    check(len(periods) and all(v > 0 for v in values), f"{code} gross: empty or non-positive values")
    check(pd.Index(periods).is_unique, f"{code} gross: duplicate periods")
    return pd.DataFrame({
        "city": city, "country_code": code, "period_type": period_type, "period": [str(p) for p in periods],
        "period_start": [p.start_time.date() for p in periods], "period_end": [p.end_time.date() for p in periods],
        "gross_wage": values, "currency": currency, "source_name": source_name, "source_url": source_url,
        "retrieved_date": run_date()})[COLUMNS]


def pxweb_country(country: pxweb.Country) -> pd.DataFrame:
    per_table = [pxweb.query(table, fetch(table.url).json()) for table in country.tables]
    data = pxweb.splice(country, per_table)
    return frame(country.city, country.code, country.period_type, list(data["period"]), list(data["value"]),
                 list(data["table"].map(lambda t: t.currency)), list(data["table"].map(lambda t: t.source_name)),
                 list(data["table"].map(lambda t: t.url)))


def serbia_gross() -> pd.DataFrame:
    response = fetch(RS_URL)
    save_raw(f"sors_{RS_DATASET}_gross_wage.csv", response.content)
    data = serbia.parse(response.content, RS_DATASET, "Average gross earnings")
    gaps = pd.period_range(data["month"].min(), data["month"].max(), freq="M").difference(pd.PeriodIndex(data["month"]))
    check(gaps.empty, f"RS gross: missing months {', '.join(map(str, gaps[:6]))}")
    return frame("Belgrade", "RS", "month", list(data["month"]), list(data["value"]), "RSD",
                 f"Statistical Office of Serbia, average gross earnings, Republic of Serbia (open data {RS_DATASET})",
                 RS_URL)


def montenegro_gross() -> pd.DataFrame:
    response = fetch_shared(montenegro.PAGE_URL, "monstat_zarade_podaci.html")  # shared with fetch_wages_montenegro.py
    data = montenegro.parse(response.content, montenegro.GROSS)
    return frame("Podgorica", "ME", "year", [pd.Period(str(y), freq="Y") for y in data["year"]], list(data["value"]),
                 "EUR", "MONSTAT, average gross earnings, Montenegro, annual average (earnings data page)",
                 montenegro.PAGE_URL)


def croatia_gross() -> pd.DataFrame:
    url = croatia.workbook_url()
    content = fetch_shared(url, "dzs_statistika_u_nizu_place.xlsx").content  # shared with fetch_wages_croatia.py
    book = zipfile.ZipFile(io.BytesIO(content))
    data = croatia.splice(croatia.monthly_total(book, HR_OLD_SHEET), croatia.monthly_total(book, HR_JOPPD_SHEET))
    return frame("Zagreb", "HR", "month", list(data["period"]), list(data["net_wage"]), list(data["currency"]),
                 [f"Croatian Bureau of Statistics (DZS), Statistika u nizu, table "
                  f"{'9.3.4 (old method)' if p < croatia.JOPPD_FROM else '9.3.3 (JOPPD forms)'}, average monthly "
                  f"gross earnings, total" for p in data["period"]], url)


def main() -> int:
    setup_logging()
    try:
        outputs = {MK_GROSS.output: pxweb_country(MK_GROSS), SI_GROSS.output: pxweb_country(SI_GROSS),
                   "gross_wage_serbia.csv": serbia_gross(), "gross_wage_montenegro.csv": montenegro_gross(),
                   "gross_wage_croatia.csv": croatia_gross()}
    except CheckFailed as failure:
        log.error("Sanity check failed, nothing written: %s", failure)
        return 1
    for name, data in outputs.items():
        log.info("%s: %d periods %s to %s", name, len(data), data["period"].iloc[0], data["period"].iloc[-1])
    write_processed(outputs)
    return 0


if __name__ == "__main__":
    sys.exit(main())
