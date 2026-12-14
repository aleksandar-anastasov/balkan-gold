"""Fetch inflation, minimum wages and model net earnings from the Eurostat API (JSON-stat 2.0).

Datasets:
    prc_hicp_minr   HICP, all items (ECOICOP ver. 2), monthly index 2025 = 100. Successor of prc_hicp_midx,
                    which stopped at 2025-12; it carries the full history back to the 1990s.
    earn_mw_cur     Monthly minimum wage, gross, EUR, half-yearly (S1 = January, S2 = July); also in national
                    currency (NAC), the input of the gross-to-net calculator. Eurostat states NAC for countries that
                    have since adopted the euro in euro at the fixed conversion rate (HR before 2023, BG before 2026).
    earn_nt_net     Annual net earnings, single person without children at 100% of the average wage, EUR
                    (Eurostat tax-benefit model). Athens and Bucharest use it; BG, HR and SI are kept to check
                    the gross-to-net calculation and the national series. Also gross and net in national currency
                    for BG, RO and EL: the model's own gross-to-net pair, which validates the tax rows of countries
                    without an official net wage series (gross_to_net.py).

Only countries Eurostat covers are requested: BA has no HICP, BA and XK have no minimum wage, and
earn_nt_net covers EU members only. Missing measures are marked "pending" or "not applicable" by the
build, never here.

A structural problem (missing country, gap, stale data, non-positive value) stops the run. Large jumps
between periods are logged and listed in the QA report until they are in qa/reviewed_jumps.csv: minimum
wages in non-euro currencies move with the exchange rate, and some legal increases are large. Values are
kept as published; is_break marks Eurostat's break flag (b), e.g. earn_nt_net 2024.

Outputs:
    data/processed/inflation_eurostat.csv
    data/processed/minimum_wage_eurostat.csv
    data/processed/net_earnings_eurostat.csv
    data/processed/minimum_wage_eurostat_nac.csv
    data/processed/model_earnings_gross_eurostat_nac.csv, model_earnings_net_eurostat_nac.csv
"""

from __future__ import annotations

import json
import sys
from dataclasses import dataclass
from itertools import product
from urllib.parse import urlencode

import pandas as pd

from common import (CheckFailed, check, fetch, find_period_jumps, log, record_period_jumps, run_date, save_raw,
                    setup_logging, write_processed)

API = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/{dataset}?"
CAPITALS = {"EL": "Athens", "BG": "Sofia", "RO": "Bucharest", "HR": "Zagreb", "SI": "Ljubljana", "AL": "Tirana",
            "ME": "Podgorica", "MK": "Skopje", "RS": "Belgrade", "XK": "Pristina"}
SOURCE_PREFIX = "Eurostat"
# One year before 2010, so 2010 has a previous period to compare with (and Bulgaria's 1997 hyperinflation
# stays out of the period-on-period checks).
SINCE = {"M": "2009-01", "S": "2009-S1", "A": "2009"}


@dataclass(frozen=True)
class Dataset:
    code: str
    output: str
    title: str
    filters: dict[str, str]
    geos: tuple[str, ...]
    frequency: str             # "M", "S" (half-year) or "A"
    value_column: str
    max_staleness_days: int
    warn_change: float         # period-on-period change logged for review
    fail_change: float         # period-on-period change that stops the run

    @property
    def url(self) -> str:
        params = [("format", "JSON"), ("lang", "EN"), ("sinceTimePeriod", SINCE[self.frequency]),
                  *self.filters.items(), *(("geo", g) for g in self.geos)]
        return API.format(dataset=self.code) + urlencode(params)


DATASETS = [
    Dataset("prc_hicp_minr", "inflation_eurostat.csv", "HICP, all items, monthly index (2025 = 100)",
            {"unit": "I25", "coicop18": "TOTAL"}, ("EL", "BG", "RO", "HR", "SI", "AL", "ME", "MK", "RS", "XK"),
            "M", "hicp_index_2025", max_staleness_days=120, warn_change=0.03, fail_change=0.15),
    Dataset("earn_mw_cur", "minimum_wage_eurostat.csv", "Monthly minimum wage, gross, EUR",
            {"currency": "EUR"}, ("EL", "BG", "RO", "HR", "SI", "AL", "ME", "MK", "RS"),
            "S", "eur_per_month_gross", max_staleness_days=400, warn_change=0.20, fail_change=1.00),
    Dataset("earn_nt_net", "net_earnings_eurostat.csv",
            "Annual net earnings, single person without children, 100% of average wage, EUR",
            {"currency": "EUR", "estruct": "NET", "ecase": "P1_NCH_AW100"}, ("EL", "BG", "RO", "HR", "SI"),
            "A", "eur_per_year_net", max_staleness_days=800, warn_change=0.20, fail_change=0.50),
    # Same series in national currency; its jumps are reviewed on the EUR series, so only a doubling stops the run.
    Dataset("earn_mw_cur", "minimum_wage_eurostat_nac.csv", "Monthly minimum wage, gross, national currency",
            {"currency": "NAC"}, ("EL", "BG", "RO", "HR", "SI", "AL", "ME", "MK", "RS"),
            "S", "nac_per_month_gross", max_staleness_days=400, warn_change=1.00, fail_change=1.00),
    # Model gross and net at 100% of the average wage, national currency: input and target of the tax-row validation.
    Dataset("earn_nt_net", "model_earnings_gross_eurostat_nac.csv",
            "Annual gross earnings, single person without children, 100% of average wage, national currency",
            {"currency": "NAC", "estruct": "GRS", "ecase": "P1_NCH_AW100"}, ("EL", "BG", "RO", "HR", "SI"),
            "A", "nac_per_year_gross", max_staleness_days=800, warn_change=1.00, fail_change=1.00),
    Dataset("earn_nt_net", "model_earnings_net_eurostat_nac.csv",
            "Annual net earnings, single person without children, 100% of average wage, national currency",
            {"currency": "NAC", "estruct": "NET", "ecase": "P1_NCH_AW100"}, ("EL", "BG", "RO", "HR", "SI"),
            "A", "nac_per_year_net", max_staleness_days=800, warn_change=1.00, fail_change=1.00),
]


def parse_jsonstat(payload: dict, dataset: Dataset) -> pd.DataFrame:
    """Flatten a JSON-stat 2.0 response to one row per geo and time, keeping only filled cells."""
    ids, sizes, dims = payload["id"], payload["size"], payload["dimension"]
    check(ids[-2:] == ["geo", "time"], f"{dataset.code}: unexpected dimension order {ids}")
    for dim, size in zip(ids[:-2], sizes[:-2]):
        check(size == 1, f"{dataset.code}: dimension {dim} has {size} categories, expected 1 (filter changed?)")
    positions = {dim: {pos: code for code, pos in dims[dim]["category"]["index"].items()} for dim in ids}
    values, status = payload.get("value", {}), payload.get("status", {})
    rows = []
    for flat, (g, t) in enumerate(product(range(sizes[-2]), range(sizes[-1]))):
        value = values.get(str(flat))
        if value is None:
            continue
        rows.append({"geo": positions["geo"][g], "time": positions["time"][t], "value": float(value),
                     "obs_status": status.get(str(flat), "")})
    check(rows, f"{dataset.code}: no values in the response")
    return pd.DataFrame(rows)


def to_period(time: str, frequency: str) -> pd.Period:
    if frequency == "M":
        return pd.Period(time, freq="M")                     # 2026-11
    if frequency == "S":
        year, half = time.split("-S")                        # 2026-S2 -> first month of the half-year
        return pd.Period(f"{year}-{1 if half == '1' else 7:02d}", freq="6M")
    return pd.Period(time, freq="Y")


def label(period: pd.Period, frequency: str) -> str:
    if frequency == "M":
        return f"{period.year}-{period.month:02d}"
    if frequency == "S":
        return f"{period.year}-H{1 if period.month == 1 else 2}"
    return str(period.year)


def validate(data: pd.DataFrame, dataset: Dataset, as_of: pd.Timestamp) -> list[dict]:
    """Stop on structural problems; return large period-on-period changes for review."""
    missing = set(dataset.geos) - set(data["geo"])
    check(not missing, f"{dataset.code}: no data for {sorted(missing)}")
    check((data["value"] > 0).all(), f"{dataset.code}: non-positive values")
    jumps = []
    for geo, rows in data.groupby("geo"):
        periods = pd.PeriodIndex(rows["period"])
        check(periods.is_unique, f"{dataset.code} {geo}: duplicate periods")
        expected = pd.period_range(periods.min(), periods.max(), freq=periods.freq)
        gaps = expected.difference(periods)
        check(gaps.empty, f"{dataset.code} {geo}: missing periods {', '.join(map(str, gaps[:6]))}")
        check((as_of - periods.max().end_time).days <= dataset.max_staleness_days,
              f"{dataset.code} {geo}: latest period {periods.max()} is stale")
        jumps += find_period_jumps(dataset.code, geo, [label(p, dataset.frequency) for p in rows["period"]],
                                   rows["value"].tolist(), warn=dataset.warn_change, fail=dataset.fail_change)
    return jumps


def load(dataset: Dataset, as_of: pd.Timestamp) -> tuple[pd.DataFrame, list[dict]]:
    response = fetch(dataset.url)
    suffix = "".join(f"_{dataset.filters[k].lower()}" for k in ("currency", "estruct") if k in dataset.filters)
    save_raw(f"eurostat_{dataset.code}{suffix}.json", response.content)
    data = parse_jsonstat(json.loads(response.content), dataset)
    data["period"] = data["time"].map(lambda t: to_period(t, dataset.frequency))
    data = data.sort_values(["geo", "period"]).reset_index(drop=True)
    jumps = validate(data, dataset, as_of)

    out = pd.DataFrame({
        "city": data["geo"].map(CAPITALS),
        "country_code": data["geo"],
        "period_type": {"M": "month", "S": "half_year", "A": "year"}[dataset.frequency],
        "period": data["period"].map(lambda p: label(p, dataset.frequency)),
        "period_start": data["period"].map(lambda p: p.start_time.date()),
        "period_end": data["period"].map(lambda p: p.end_time.date()),
        dataset.value_column: data["value"],
        "obs_status": data["obs_status"],
        "is_break": data["obs_status"].str.contains("b"),  # Eurostat flag b: break in time series
        "source_name": f"{SOURCE_PREFIX}, {dataset.title} ({dataset.code})",
        "source_url": dataset.url,
        "retrieved_date": run_date(),
    })
    for geo, rows in out.groupby("country_code"):
        log.info("%s %s: %d rows %s to %s", dataset.code, geo, len(rows), rows["period"].iloc[0], rows["period"].iloc[-1])
    return out, jumps


def main() -> int:
    setup_logging()
    as_of = pd.Timestamp(run_date())
    try:
        loaded = {dataset.output: load(dataset, as_of) for dataset in DATASETS}
    except CheckFailed as failure:
        log.error("Sanity check failed, nothing written: %s", failure)
        return 1
    write_processed({name: frame for name, (frame, _) in loaded.items()})
    record_period_jumps("eurostat", [jump for _, jumps in loaded.values() for jump in jumps])
    return 0


if __name__ == "__main__":
    sys.exit(main())
