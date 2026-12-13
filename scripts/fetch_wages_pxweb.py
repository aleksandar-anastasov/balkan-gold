"""Fetch average net wages from four PxWeb statistics databases (POST query, "json" response).

    North Macedonia  MakStat 175_PazTrud_Mk_neto_ml   monthly, MKD, 2005-01 onward (total of all sectors)
    Slovenia         SiStat 0701087S, 0701054S, 0701015S   monthly, EUR, legal persons, public + private sector
    Croatia          DZS T2_Eng (2000-2013, HRK) and T01 (2025 onward, EUR, JOPPD forms)
    Kosovo           KAS tab01                         annual, EUR, average salary of all sectors

Months from 2009-01 are kept (2009 gives 2010 a previous period to compare with); Kosovo starts in 2012.
Slovenia's three tables overlap: each month is taken from the newest table that has it. Single months can
differ a lot between tables (2023-12: +16% in 0701015S, which times payments differently), so only the average
over the overlap must agree within OVERLAP_TOLERANCE, or the run stops. The first period taken from a newer
table is flagged is_break (Slovenia 2014-01 and 2023-01, Croatia 2025-01). Croatia has no table for 2014-2024 in PxWeb;
that gap is left open (the build marks it pending), and the two tables are never bridged.
Conversion to EUR (MKD, HRK) and annual averages happen in build.py.

Outputs: data/processed/net_wage_<north_macedonia|slovenia|croatia|kosovo>.csv
"""

from __future__ import annotations

import sys
from dataclasses import dataclass, field
from typing import Callable

import pandas as pd

from common import (CheckFailed, check, fetch, find_period_jumps, log, record_period_jumps, run_date, save_raw,
                    setup_logging, write_processed)

DZS = "https://web.dzs.hr/PxWeb/api/v1/en/Tr%C5%BEi%C5%A1te%20rada/Zaposlenost%20i%20pla%C4%87e%20-%20administrativni%20izvori"
SISTAT = "https://pxweb.stat.si/SiStatData/api/v1/en/Data"
FIRST_MONTH = pd.Period("2009-01", freq="M")
OVERLAP_TOLERANCE = 0.02  # on the average over the overlapping periods
JUMP_WARN, JUMP_FAIL = 0.20, 0.50
MAX_STALENESS_DAYS = {"month": 150, "year": 800}
MISSING = {"-", "..", "...", ""}


def month_from_code(code: str) -> pd.Period:          # 200501 or 2005M01
    return pd.Period(f"{code[:4]}-{code[-2:]}", freq="M")


@dataclass(frozen=True)
class Table:
    name: str                       # raw snapshot name
    url: str
    selection: dict[str, list[str]]  # fixed dimensions -> one value each
    period: Callable[[list[str]], pd.Period | None]  # key -> period (None = not a month/year we keep)
    currency: str
    source_name: str


@dataclass(frozen=True)
class Country:
    output: str
    city: str
    code: str
    period_type: str
    tables: list[Table] = field(default_factory=list)  # oldest first; newer tables win on overlap


def slovenia_table(code: str, first: str) -> Table:
    return Table(f"sistat_{code}", f"{SISTAT}/{code}.px",
                 {"SEKTOR": ["TOT"], "PLAČE": ["2"], "MERITVE": ["1"]},
                 lambda key: next(month_from_code(k) for k in key if len(k) == 7 and k[4] == "M"), "EUR",
                 f"SURS, average monthly net earnings, legal persons, public and private sector ({code}, {first})")


COUNTRIES = [
    Country("net_wage_north_macedonia.csv", "Skopje", "MK", "month", [
        Table("makstat_175_neto", "https://makstat.stat.gov.mk/PXWeb/api/v1/en/MakStat/PazarNaTrud/Plati/"
              "MesecnaBrutoNeto/175_PazTrud_Mk_neto_ml.px", {"Сектори": ["100"]},
              lambda key: month_from_code(key[1]), "MKD",
              "State Statistical Office of North Macedonia (MakStat), average paid net wage per employee, total"),
    ]),
    Country("net_wage_slovenia.csv", "Ljubljana", "SI", "month", [
        slovenia_table("0701087S", "2005-2015"), slovenia_table("0701054S", "2014-2024"),
        slovenia_table("0701015S", "2023 onward"),
    ]),
    Country("net_wage_croatia.csv", "Zagreb", "HR", "month", [
        # T2: YEAR codes 0..13 = 2000..2013; MONTH 0 = I-XII (annual), 1..12 = months
        Table("dzs_T2_Eng", f"{DZS}/Arhiva%20od%202000-2013/T2_Eng.px", {"ACTIVITY": ["RH"]},
              lambda key: None if key[2] == "0" else pd.Period(f"{2000 + int(key[1])}-{int(key[2]):02d}", freq="M"),
              "HRK", "Croatian Bureau of Statistics (DZS), average monthly net earnings, total (T2, 2000-2013)"),
        # T01: PERIOD 0 = I-XII, 1..12 = months, 13..18 = quarters and half-years
        Table("dzs_T01", f"{DZS}/Od%202025/T01.px", {"DJELATNOST": ["000"], "PLAĆA": ["2"]},
              lambda key: pd.Period(f"{key[1]}-{int(key[2]):02d}", freq="M") if 1 <= int(key[2]) <= 12 else None,
              "EUR", "Croatian Bureau of Statistics (DZS), average monthly net earnings per person in paid "
                     "employment in legal entities, total (T01, JOPPD forms, 2025 onward)"),
    ]),
    Country("net_wage_kosovo.csv", "Pristina", "XK", "year", [
        # Viti codes 0.. = 2025 down to 2012, so the year is read from the metadata text
        Table("kas_tab01", "https://askdata.rks-gov.net/api/v1/en/ASKdata/Labour%20market/Niveli%20i%20Pagave/"
              "tab01.px", {"Variabla": ["0"], "Bruto/neto": ["1"]}, None, "EUR",
              "Kosovo Agency of Statistics, average net salary, all sectors (tab01)"),
    ]),
]


def query(table: Table, metadata: dict) -> list[tuple[pd.Period, float]]:
    """POST the query; return (period, value) pairs in the table's own order, missing cells dropped."""
    codes = {v["code"]: v for v in metadata["variables"]}
    check(set(table.selection) <= set(codes), f"{table.name}: dimensions {sorted(codes)} (layout changed?)")
    body = {"query": [{"code": code, "selection": {"filter": "item", "values": values}}
                      for code, values in table.selection.items()], "response": {"format": "json"}}
    response = fetch(table.url, method="POST", json_body=body)
    save_raw(f"{table.name}.json", response.content)
    data = response.json()["data"]
    period = table.period
    if period is None:  # Kosovo: year from the value text of the first dimension
        years = dict(zip(codes["Viti"]["values"], codes["Viti"]["valueTexts"]))
        period = lambda key: pd.Period(years[key[0]], freq="Y")
    rows = []
    for cell in data:
        when = period(cell["key"])
        value = cell["values"][0].strip()
        if when is None or value in MISSING:
            continue
        rows.append((when, float(value)))
    check(rows, f"{table.name}: no values")
    return rows


def splice(country: Country, per_table: list[list[tuple[pd.Period, float]]]) -> pd.DataFrame:
    """One value per period; a newer table replaces an older one where both exist, if their overlap agrees."""
    chosen: dict[pd.Period, tuple[float, Table]] = {}
    for table, rows in zip(country.tables, per_table):
        overlap = [(chosen[when][0], value) for when, value in rows if when in chosen]
        if overlap:
            older, newer = (sum(v) / len(v) for v in zip(*overlap))
            log.info("%s %s: %d overlapping periods, average %+.2f%% on the older table", country.code,
                     table.name, len(overlap), (newer / older - 1) * 100)
            check(abs(newer / older - 1) <= OVERLAP_TOLERANCE,
                  f"{country.code}: {table.name} differs by {newer / older - 1:+.1%} on average from the older table")
        for when, value in rows:
            chosen[when] = (value, table)
    frame = pd.DataFrame([(when, value, table) for when, (value, table) in chosen.items()],
                         columns=["period", "value", "table"]).sort_values("period").reset_index(drop=True)
    if country.period_type == "month":
        frame = frame[frame["period"] >= FIRST_MONTH].reset_index(drop=True)
    return frame


def validate(country: Country, frame: pd.DataFrame, as_of: pd.Timestamp) -> list[dict]:
    check((frame["value"] > 0).all(), f"{country.code}: non-positive values")
    check(frame["period"].is_unique, f"{country.code}: duplicate periods")
    # No gaps inside the span of each table; Croatia's 2014-2024 lies between tables and stays open.
    for table, rows in frame.groupby(frame["table"].map(lambda t: t.name), sort=False):
        periods = pd.PeriodIndex(rows["period"])
        gaps = pd.period_range(periods.min(), periods.max(), freq=periods.freq).difference(periods)
        check(gaps.empty, f"{country.code} {table}: missing periods {', '.join(map(str, gaps[:6]))}")
    latest = frame["period"].iloc[-1]
    check((as_of - latest.end_time).days <= MAX_STALENESS_DAYS[country.period_type],
          f"{country.code}: latest period {latest} is stale")
    dataset = country.output.removesuffix(".csv")
    jumps = []
    for _, rows in frame.groupby(frame["table"].map(lambda t: t.currency), sort=False):  # no jumps across HRK -> EUR
        jumps += find_period_jumps(dataset, country.code, [str(p) for p in rows["period"]], rows["value"].tolist(),
                                   warn=JUMP_WARN, fail=JUMP_FAIL)
    return jumps


def build(country: Country, frame: pd.DataFrame) -> pd.DataFrame:
    return pd.DataFrame({
        "city": country.city,
        "country_code": country.code,
        "period_type": country.period_type,
        "period": frame["period"].astype(str),
        "period_start": frame["period"].map(lambda p: p.start_time.date()),
        "period_end": frame["period"].map(lambda p: p.end_time.date()),
        "net_wage": frame["value"],
        "currency": frame["table"].map(lambda t: t.currency),
        "obs_status": "",
        "is_break": frame["table"].ne(frame["table"].shift()) & frame.index.to_series().gt(0),
        "source_name": frame["table"].map(lambda t: t.source_name),
        "source_url": frame["table"].map(lambda t: t.url),
        "retrieved_date": run_date(),
    })


def main() -> int:
    setup_logging()
    as_of = pd.Timestamp(run_date())
    outputs, jumps = {}, []
    try:
        for country in COUNTRIES:
            per_table = [query(table, fetch(table.url).json()) for table in country.tables]
            frame = splice(country, per_table)
            jumps += validate(country, frame, as_of)
            outputs[country.output] = build(country, frame)
            spans = frame.groupby(frame["table"].map(lambda t: t.name), sort=False)["period"].agg(["min", "max", "size"])
            for name, span in spans.iterrows():
                log.info("%s %s: %d periods %s to %s", country.code, name, span["size"], span["min"], span["max"])
    except CheckFailed as failure:
        log.error("Sanity check failed, nothing written: %s", failure)
        return 1
    write_processed(outputs)
    record_period_jumps("wages_pxweb", jumps)
    return 0


if __name__ == "__main__":
    sys.exit(main())
