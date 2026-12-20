"""Build the annual salary, minimum-wage and inflation tables and the coverage table for all 11 capitals.

Every city and year from 2010 to the run year has a row. A value is never guessed: where there is no data, the
value is empty and its status says why (docs/sources.md, Final source matrix):
    available       value present (current year: is_complete = False until all its periods are in)
    pending         a planned source or step will fill it (the note names it)
    not available   no source covers it (e.g. before a source's first year)
    not applicable  the measure does not exist (no national minimum wage)

Inputs (data/processed): net_wage_<country>.csv, net_earnings_eurostat.csv, minimum_wage_eurostat.csv,
minimum_wage_eurostat_nac.csv, inflation_eurostat.csv, fx.csv, apartment_prices.csv (for the coverage table);
data/curated/tax_parameters.csv (gross-to-net rules, scripts/gross_to_net.py).
Outputs (data/processed): salaries_annual.csv, minimum_wage_annual.csv, inflation_annual.csv, coverage.csv

Rules (docs/methodology.md):
    - Monthly wages in local currency are converted at the same month's average rate, then averaged per year.
    - A year still in progress (fewer than 12 months published) uses the last 12 published months instead
      (basis = trailing_12m, basis_start to basis_end), also after the calendar year ends; complete years and
      annual sources are basis = annual.
    - Eurostat model net earnings (Athens, Bucharest) are annual: divided by 12 for a monthly figure.
    - Breaks are kept as published; a year containing a flagged period is is_break.
    - Minimum wage: Eurostat gross; the annual figure is the average of the two half-years. Net is calculated
      (is_calculated) per half-year: gross EUR x (net / gross in national currency, from the tax rules in force at
      the half-year start). A year's net needs both half-years calculated; otherwise it stays pending.
    - Inflation: HICP annual average (2025 = 100); cumulative inflation since 2010 = index / index 2010 - 1.
"""

from __future__ import annotations

import sys

import pandas as pd

from common import PROCESSED_DIR, CheckFailed, check, log, run_date, setup_logging, write_processed
from gross_to_net import load_rules, minimum_wage_net, net_in

CAPITALS = ["Skopje", "Belgrade", "Sofia", "Zagreb", "Ljubljana", "Bucharest", "Athens", "Tirana", "Sarajevo",
            "Podgorica", "Pristina"]
FIRST_YEAR = 2010
EUR_CURRENCIES = {"EUR"}
PLAUSIBLE_NET_WAGE_EUR = (150, 5000)
PLAUSIBLE_MIN_WAGE_EUR = (50, 3000)

# Monthly or annual national net wage files (fetch_wages_*.py), by city.
NET_WAGE_FILES = {
    "Skopje": "net_wage_north_macedonia.csv", "Belgrade": "net_wage_serbia.csv", "Zagreb": "net_wage_croatia.csv",
    "Ljubljana": "net_wage_slovenia.csv", "Podgorica": "net_wage_montenegro.csv", "Pristina": "net_wage_kosovo.csv",
    "Sarajevo": "net_wage_fbih.csv",  # FZS, Federation of BiH (entity-wide), from 2016
}
EUROSTAT_NET_CITIES = {"Athens": "EL", "Bucharest": "RO", "Sofia": "BG"}  # earn_nt_net, model net (single, 100% AW)
# Cities with an official gross wage only: net calculated with the rules in tax_parameters.csv (is_calculated).
CALCULATED_NET_CITIES = {"Tirana": ("gross_wage_albania.csv", "AL")}  # INSTAT, quarterly gross
CALCULATED_NET_NOTE = "net calculated from the official gross with the tax rules in force (gross_to_net.py)"

# Why a measure has no data yet, per city (planned steps from the fetcher list in docs/sources.md).
PENDING = {
    ("Tirana", "salary"): "net calculated from INSTAT gross (fetchers #6 gross-to-net and #7 INSTAT)",
    ("Sarajevo", "inflation"): "BHAS CPI (fetcher #9)",
    ("Tirana", "inflation_before"): "national CPI before HICP starts (fetcher #10)",
    ("Podgorica", "inflation_before"): "national CPI before HICP starts (fetcher #10)",
    ("Pristina", "inflation_before"): "national CPI before HICP starts (fetcher #10)",
}
NOT_APPLICABLE_MIN_WAGE = {"Sarajevo", "Pristina"}  # no national minimum wage (Eurostat)
NO_PRICE_SOURCE = {"Tirana"}                        # no reusable official price source
NET_MIN_WAGE_PENDING = "no tax rows yet for every half-year (data/curated/tax_parameters.csv)"
NOT_YET_PUBLISHED = "not yet published by the source"
AFTER_LAST: dict[str, str] = {}  # city -> note for years after the source's last year, if not the default


def read(name: str) -> pd.DataFrame:
    path = PROCESSED_DIR / name
    check(path.exists(), f"missing data/processed/{name}: run its fetch script first")
    return pd.read_csv(path, dtype={"period": "string", "obs_status": "string"}, keep_default_na=False,
                       na_values={"net_wage": [""], "eur_per_year_net": [""]})


def monthly_fx() -> pd.DataFrame:
    fx = read("fx.csv")
    fx = fx[fx["period_type"] == "month"]
    return pd.DataFrame({"month": pd.PeriodIndex(fx["period_start"], freq="M"), "currency": fx["currency"],
                         "units_per_eur": fx["units_per_eur"].astype(float)})


def years() -> range:
    return range(FIRST_YEAR, int(run_date()[:4]) + 1)


def frame_for(city: str, rows: list[dict], columns: list[str], missing_status: str, missing_note: str,
              after_note: str = NOT_YET_PUBLISHED) -> list[dict]:
    """One row per year from 2010 to the run year.

    Years with data keep their row, except a past year with only part of its periods (e.g. HICP starting in
    December), which is treated as missing. Missing years before the source's last year get missing_status and
    missing_note; years after it are pending (not yet published).
    """
    current = years()[-1]
    by_year = {}
    for row in rows:
        if (row["status"] == "available" and not row["is_complete"] and row["year"] < current
                and row.get("basis") != "trailing_12m"):
            row = {"year": row["year"], "status": missing_status,
                   "note": f"only {row['periods']} period(s) of the year in the source; {missing_note}"}
        by_year[row["year"]] = row
    last = max((y for y, r in by_year.items() if r["status"] == "available"), default=None)
    out = []
    for year in years():
        if year in by_year:
            row = by_year[year]
        elif last is not None and year > last:
            row = {"year": year, "status": "pending", "note": after_note}
        else:
            row = {"year": year, "status": missing_status, "note": missing_note}
        out.append({"city": city, **{column: row.get(column, pd.NA) for column in columns}, **row})
    return out


def monthly_wage_years(city: str, data: pd.DataFrame, fx: pd.DataFrame) -> list[dict]:
    data = data.assign(month=pd.PeriodIndex(data["period"], freq="M"))
    data = data[data["month"].dt.year >= FIRST_YEAR]
    local = data[~data["currency"].isin(EUR_CURRENCIES)].merge(fx, on=["month", "currency"], how="left")
    check(local["units_per_eur"].notna().all(),
          f"{city}: no average rate for {sorted(set(local.loc[local['units_per_eur'].isna(), 'period']))[:6]}")
    data = data.merge(fx, on=["month", "currency"], how="left")
    data["eur"] = data["net_wage"].where(data["currency"].isin(EUR_CURRENCIES), data["net_wage"] / data["units_per_eur"])
    data = data.sort_values("month")
    last_year = int(data["month"].dt.year.max())
    rows = []
    for year, group in data.groupby(data["month"].dt.year):
        span = group
        if year == last_year and len(group) < 12 and len(data) >= 12:
            # A year still in progress: the last 12 published months, not the months of this year so far,
            # so a seasonal first half doesn't stand for the whole year.
            span = data.tail(12)
            check(span["month"].iloc[-1] - span["month"].iloc[0] == 11 * span["month"].iloc[0].freq,
                  f"{city}: the last 12 months are not consecutive ({span['period'].iloc[0]} to {span['period'].iloc[-1]})")
        flags = span.get("is_reconstructed", pd.Series(False, index=span.index)).astype(str).eq("True")
        rows.append({
            "year": int(year), "status": "available", "net_wage_eur": round(span["eur"].mean(), 2),
            "periods": len(group), "is_complete": len(group) == 12,
            "basis": "annual" if span is group else "trailing_12m",
            "basis_start": str(span["month"].iloc[0]), "basis_end": str(span["month"].iloc[-1]),
            "is_break": span["is_break"].astype(str).eq("True").any(), "is_calculated": False, "is_model": False,
            "is_reconstructed": bool(flags.any()),
            "source_name": "; ".join(dict.fromkeys(span["source_name"])),
            "note": "; ".join(n for n in dict.fromkeys(span.get("note", pd.Series([], dtype=str))) if n),
        })
    return rows


def annual_wage_years(data: pd.DataFrame, value: str, divisor: int, model: bool) -> list[dict]:
    rows = []
    for _, row in data.iterrows():
        year = int(row["period"])
        if year < FIRST_YEAR:
            continue
        rows.append({
            "year": year, "status": "available", "net_wage_eur": round(float(row[value]) / divisor, 2),
            "periods": 1, "is_complete": True, "basis": "annual", "basis_start": f"{year}-01", "basis_end": f"{year}-12",
            "is_break": str(row["is_break"]) == "True",
            "is_calculated": False, "is_model": model, "is_reconstructed": False,
            "source_name": row["source_name"],
            "note": "annual net earnings / 12 (Eurostat tax-benefit model)" if model else "",
        })
    return rows


def calculated_wage_years(city: str, gross_file: str, code: str, fx: pd.DataFrame) -> list[dict]:
    """Net wage per month from an official gross (each quarter's gross for its three months), then as for monthly net
    files: annual averages, the latest year as its last 12 months. Months without tax rows are left out."""
    rules = load_rules()
    gross = read(gross_file)
    months = []
    for row in gross.itertuples():
        for month in pd.period_range(row.period_start, row.period_end, freq="M"):
            result = net_in(rules, code, month.start_time, float(row.gross_wage), row.currency)
            if result is not None:
                months.append({"period": str(month), "period_type": "month", "net_wage": result[0],
                               "currency": result[1], "is_break": False, "source_name": row.source_name,
                               "note": CALCULATED_NET_NOTE})
    if not months:
        return []
    rows = monthly_wage_years(city, pd.DataFrame(months), fx)
    return [{**row, "is_calculated": True} for row in rows]


SALARY_COLUMNS = ["year", "status", "net_wage_eur", "periods", "is_complete", "basis", "basis_start", "basis_end",
                  "is_break", "is_calculated",
                  "is_model", "is_reconstructed", "source_name", "note"]


def salaries(fx: pd.DataFrame) -> pd.DataFrame:
    eurostat = read("net_earnings_eurostat.csv")
    out = []
    for city in CAPITALS:
        if city in NET_WAGE_FILES:
            data = read(NET_WAGE_FILES[city])
            rows = (monthly_wage_years(city, data, fx) if (data["period_type"] == "month").all()
                    else annual_wage_years(data, "net_wage", 1, model=False))
        elif city in CALCULATED_NET_CITIES:
            rows = calculated_wage_years(city, *CALCULATED_NET_CITIES[city], fx)
        elif city in EUROSTAT_NET_CITIES:
            rows = annual_wage_years(eurostat[eurostat["country_code"] == EUROSTAT_NET_CITIES[city]],
                                     "eur_per_year_net", 12, model=True)
        else:
            rows = []
        if rows:
            out += frame_for(city, rows, SALARY_COLUMNS, "not available", "not covered by the source",
                             AFTER_LAST.get(city, NOT_YET_PUBLISHED))
        else:
            out += frame_for(city, [], SALARY_COLUMNS, "pending", PENDING[(city, "salary")])
    table = pd.DataFrame(out)[["city"] + SALARY_COLUMNS]
    present = table[table["status"] == "available"]
    check(present["net_wage_eur"].between(*PLAUSIBLE_NET_WAGE_EUR).all(),
          f"salaries: EUR values outside {PLAUSIBLE_NET_WAGE_EUR}")
    return table


MIN_WAGE_COLUMNS = ["year", "status", "gross_eur", "net_eur", "net_status", "periods", "is_complete", "is_calculated",
                    "source_name", "note"]


def net_shares() -> dict[tuple[str, str], float]:
    """(country_code, half-year) -> net / gross of the minimum wage, where tax rules cover the half-year."""
    rules = load_rules()
    shares = {}
    for row in read("minimum_wage_eurostat_nac.csv").itertuples():
        result = minimum_wage_net(rules, row.country_code, pd.Timestamp(row.period_start), float(row.nac_per_month_gross))
        if result is not None:
            _, gross, net = result
            shares[(row.country_code, row.period)] = net / gross
    return shares


def minimum_wage_row(year: int, group: pd.DataFrame, shares: dict) -> dict:
    gross_eur = group["eur_per_month_gross"].astype(float)
    halves = [shares.get((code, period)) for code, period in zip(group["country_code"], group["period"])]
    calculated = all(h is not None for h in halves) and len(group) == 2
    net_eur = round(sum(g * h for g, h in zip(gross_eur, halves)) / len(group), 2) if calculated else pd.NA
    return {"year": int(year), "status": "available", "gross_eur": round(gross_eur.mean(), 2), "net_eur": net_eur,
            "net_status": "available" if calculated else "pending", "periods": len(group),
            "is_complete": len(group) == 2, "is_calculated": calculated, "source_name": group["source_name"].iloc[0],
            "note": "gross: average of the half-years; net: " +
                    ("calculated from gross with the tax rules in force (gross_to_net.py)" if calculated
                     else NET_MIN_WAGE_PENDING)}


def minimum_wages() -> pd.DataFrame:
    data = read("minimum_wage_eurostat.csv")
    data["year"] = data["period"].str[:4].astype(int)
    shares = net_shares()
    out = []
    for city in CAPITALS:
        if city in NOT_APPLICABLE_MIN_WAGE:
            rows = [{"year": y, "status": "not applicable", "net_status": "not applicable",
                     "note": "no national minimum wage (Eurostat)"} for y in years()]
            out += frame_for(city, rows, MIN_WAGE_COLUMNS, "", "")
            continue
        own = data[(data["city"] == city) & (data["year"] >= FIRST_YEAR)]
        rows = [minimum_wage_row(year, group, shares) for year, group in own.groupby("year")]
        check(rows, f"minimum wage: no Eurostat data for {city}")
        out += [r if r.get("status") == "available" else {**r, "net_status": r["status"]}
                for r in frame_for(city, rows, MIN_WAGE_COLUMNS, "not available", "not covered by Eurostat")]
    table = pd.DataFrame(out)[["city"] + MIN_WAGE_COLUMNS]
    present = table[table["status"] == "available"]
    check(present["gross_eur"].between(*PLAUSIBLE_MIN_WAGE_EUR).all(),
          f"minimum wage: EUR values outside {PLAUSIBLE_MIN_WAGE_EUR}")
    net = present["net_eur"].dropna().astype(float)
    check(((net > 0) & (net < present.loc[net.index, "gross_eur"])).all(), "minimum wage: net not between 0 and gross")
    return table


INFLATION_COLUMNS = ["year", "status", "hicp_avg_2025_100", "cumulative_since_2010", "cumulative_status", "periods",
                     "is_complete", "source_name", "note"]


def inflation() -> pd.DataFrame:
    data = read("inflation_eurostat.csv")
    data["year"] = data["period"].str[:4].astype(int)
    out = []
    for city in CAPITALS:
        own = data[(data["city"] == city) & (data["year"] >= FIRST_YEAR)]
        if own.empty:
            out += [{**r, "cumulative_status": r["status"]}
                    for r in frame_for(city, [], INFLATION_COLUMNS, "pending", PENDING[(city, "inflation")])]
            continue
        annual = own.groupby("year").agg(avg=("hicp_index_2025", "mean"), periods=("period", "size"),
                                         source_name=("source_name", "first"))
        base = annual.loc[FIRST_YEAR, "avg"] if FIRST_YEAR in annual.index and annual.loc[FIRST_YEAR, "periods"] == 12 else None
        rows = []
        for year, row in annual.iterrows():
            rows.append({
                "year": int(year), "status": "available", "hicp_avg_2025_100": round(row["avg"], 3),
                "cumulative_since_2010": round(row["avg"] / base - 1, 4) if base else pd.NA,
                "cumulative_status": "available" if base else "pending",
                "periods": int(row["periods"]), "is_complete": row["periods"] == 12,
                "source_name": row["source_name"],
                "note": "" if base else f"HICP starts after 2010; base year from {PENDING[(city, 'inflation_before')]}",
            })
        before_note = PENDING.get((city, "inflation_before"), "not covered by Eurostat")
        out += [r if r.get("status") == "available" else {**r, "cumulative_status": r["status"]}
                for r in frame_for(city, rows, INFLATION_COLUMNS,
                                   "pending" if (city, "inflation_before") in PENDING else "not available", before_note)]
    return pd.DataFrame(out)[["city"] + INFLATION_COLUMNS]


def year_runs(values: list[int]) -> str:
    """[2010, 2011, 2026] -> '2010-2011, 2026'."""
    runs, start = [], None
    for i, year in enumerate(sorted(values)):
        if start is None:
            start = year
        if i + 1 == len(values) or sorted(values)[i + 1] != year + 1:
            runs.append(str(start) if start == year else f"{start}-{year}")
            start = None
    return ", ".join(runs)


def span(rows: pd.DataFrame, value_status: str = "status") -> tuple[str, str]:
    present = rows[rows[value_status] == "available"]
    return (str(present["year"].min()), str(present["year"].max())) if len(present) else ("", "")


def coverage(salary: pd.DataFrame, minimum: pd.DataFrame, prices_by_city: dict, inflation_: pd.DataFrame) -> pd.DataFrame:
    """One row per city and measure: overall status, first and last period with data, and what is missing."""
    rows = []
    for city in CAPITALS:
        lines = prices_by_city.get(city)
        if lines:
            for line in lines:
                late = line["first"] > f"{FIRST_YEAR}-Q1"
                if line["status"] in ("index only", "under review"):
                    status = line["status"]
                    note = f"{line['note']}; type badge: {line['badge']}"
                else:
                    status = "partial" if late else "available"
                    note = f"type badge: {line['badge']}"
                if line["display_basis"] == "recorded points":
                    note += "; recorded points only, not interpolated"
                elif late:
                    note += f"; not available before {line['first']}: the source starts then"
                measure = "price" if line["is_headline"] else f"price ({line['badge']})"
                rows.append({"city": city, "measure": measure, "status": status, "first": line["first"],
                             "last": line["last"], "note": note})
        elif city in NO_PRICE_SOURCE:
            rows.append({"city": city, "measure": "price", "status": "not available", "first": "", "last": "",
                         "note": "no reusable official price source"})
        else:
            rows.append({"city": city, "measure": "price", "status": "pending", "first": "", "last": "",
                         "note": PENDING.get((city, "price"), "level anchor still to set (data/curated/anchors.csv)")})
        for measure, table, status_column in [("average net wage", salary, "status"),
                                              ("minimum wage (gross)", minimum, "status"),
                                              ("minimum wage (net)", minimum, "net_status"),
                                              ("inflation", inflation_, "status"),
                                              ("cumulative inflation since 2010", inflation_, "cumulative_status")]:
            own = table[table["city"] == city]
            statuses = own[status_column]
            first, last = span(own, status_column)
            if (statuses == "available").all():
                status, note = "available", ""
            else:
                missing = own[statuses != "available"]
                status = ("partial" if (statuses == "available").any() else
                          "pending" if (statuses == "pending").any() else statuses.iloc[0])
                note = "; ".join(f"{s} {year_runs(g['year'].tolist())}: {g['note'].iloc[0]}"
                                 for s, g in missing.groupby(status_column, sort=False))
            rows.append({"city": city, "measure": measure, "status": status, "first": first, "last": last, "note": note})
    return pd.DataFrame(rows)


def price_lines() -> dict:
    """Per city, its primary price lines, headline first."""
    prices = read("apartment_prices.csv")
    prices = prices[(prices["source_role"] == "primary") & (prices["tier"] == "official")]  # All data: no coverage row
    lines = {}
    for (city, _), group in prices.groupby(["city", "price_type"]):
        lines.setdefault(city, []).append({
            "first": group["period"].min(), "last": group["period"].max(), "badge": group["price_badge"].iloc[0],
            "status": group["status"].iloc[0], "note": group["note"].iloc[0],
            "display_basis": group["display_basis"].iloc[0],
            "is_headline": bool(group["is_headline"].iloc[0])})
    return {city: sorted(found, key=lambda line: not line["is_headline"]) for city, found in lines.items()}


def main() -> int:
    setup_logging()
    try:
        salary = salaries(monthly_fx())
        minimum = minimum_wages()
        inflation_ = inflation()
        cover = coverage(salary, minimum, price_lines(), inflation_)
        for name, table in [("salaries", salary), ("minimum wage", minimum), ("inflation", inflation_)]:
            check(len(table) == len(CAPITALS) * len(years()), f"{name}: expected one row per city and year")
            check(table["status"].ne("").all() and table["status"].notna().all(), f"{name}: row without a status")
    except CheckFailed as failure:
        log.error("Build failed, nothing written: %s", failure)
        return 1
    for _, row in cover.iterrows():
        log.info("%-10s %-32s %-14s %s-%s %s", row["city"], row["measure"], row["status"], row["first"], row["last"],
                 row["note"])
    write_processed({"salaries_annual.csv": salary, "minimum_wage_annual.csv": minimum,
                     "inflation_annual.csv": inflation_, "coverage.csv": cover})
    return 0


if __name__ == "__main__":
    sys.exit(main())
