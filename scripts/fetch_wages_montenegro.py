"""Fetch the annual average net wage for Montenegro (EUR) from MONSTAT.

Source: MONSTAT earnings data page (Zarade_podaci.html). The page embeds the data as JavaScript:
    const SEC=[["", "Ukupno", "Total", ...], ["A", ...], ...]   sectors, the first one is the total
    const NETO={"2012": [total, A, ..., S], ...}                annual averages, EUR
Only the total is kept. The years the page covers (2012 onward) are all kept; there is no 2010-2011.
A change in the page layout (variable names, the first sector not being the total) stops the run.

Output: data/processed/net_wage_montenegro.csv
"""

from __future__ import annotations

import json
import re
import sys

import pandas as pd

from common import (CheckFailed, check, describe_response, fetch_shared, find_period_jumps, log, record_period_jumps,
                    run_date, setup_logging, write_processed)

PAGE_URL = "https://monstat.org/DS/ZARADE/Zarade_podaci.html?lang=en"
SECTORS = re.compile(r"^const SEC=(\[.*\]);$", re.MULTILINE)
NET = re.compile(r"^const NETO=(\{.*\});$", re.MULTILINE)
GROSS = re.compile(r"^const BRUTO=(\{.*\});$", re.MULTILINE)
FIRST_YEAR = 2012
MAX_YEARS_BEHIND = 2  # the annual average for year Y is published during Y+1
JUMP_WARN, JUMP_FAIL = 0.20, 0.50


def parse(content: bytes, values: re.Pattern = NET) -> pd.DataFrame:
    """Annual totals of NETO (net, default) or BRUTO (gross)."""
    text = content.decode("utf-8")
    sectors, net = SECTORS.search(text), values.search(text)
    check(sectors is not None and net is not None, "Montenegro wages: SEC or the value table not found (page layout changed?)")
    sectors, net = json.loads(sectors[1]), json.loads(net[1])
    check(sectors[0][:3] == ["", "Ukupno", "Total"], f"Montenegro wages: first sector is {sectors[0][:3]}, not the total")
    check(all(len(values) == len(sectors) for values in net.values()),
          "Montenegro wages: a year has a different number of sectors")
    rows = [{"year": int(year), "value": float(values[0])} for year, values in net.items()]
    return pd.DataFrame(rows).sort_values("year").reset_index(drop=True)


def validate(data: pd.DataFrame, as_of: pd.Timestamp) -> list[dict]:
    check((data["value"] > 0).all(), "Montenegro wages: non-positive values")
    check(data["year"].is_unique, "Montenegro wages: duplicate years")
    check(data["year"].min() == FIRST_YEAR, f"Montenegro wages: first year {data['year'].min()}")
    check(data["year"].tolist() == list(range(FIRST_YEAR, data["year"].max() + 1)), "Montenegro wages: missing years")
    check(as_of.year - data["year"].max() <= MAX_YEARS_BEHIND,
          f"Montenegro wages: latest year {data['year'].max()} is stale")
    return find_period_jumps("monstat_zarade", "ME", data["year"].astype(str).tolist(), data["value"].tolist(),
                             warn=JUMP_WARN, fail=JUMP_FAIL)


def main() -> int:
    setup_logging()
    as_of = pd.Timestamp(run_date())
    try:
        response = fetch_shared(PAGE_URL, "monstat_zarade_podaci.html")  # fetch_gross_wages.py reads the same page
        try:
            data = parse(response.content)
        except CheckFailed as failure:  # same check, plus what the server sent instead of the data page
            raise CheckFailed(f"{failure}; received: {describe_response(response)}") from failure
        jumps = validate(data, as_of)
    except CheckFailed as failure:
        log.error("Sanity check failed, nothing written: %s", failure)
        return 1

    out = pd.DataFrame({
        "city": "Podgorica",
        "country_code": "ME",
        "period_type": "year",
        "period": data["year"].astype(str),
        "period_start": data["year"].map(lambda y: f"{y}-01-01"),
        "period_end": data["year"].map(lambda y: f"{y}-12-31"),
        "net_wage": data["value"],
        "currency": "EUR",
        "obs_status": "",
        "is_break": False,
        "source_name": "MONSTAT, average net earnings, Montenegro, annual average (earnings data page)",
        "source_url": PAGE_URL,
        "retrieved_date": run_date(),
    })
    log.info("Montenegro wages: %d years %s to %s", len(out), out["period"].iloc[0], out["period"].iloc[-1])
    write_processed({"net_wage_montenegro.csv": out})
    record_period_jumps("wages_montenegro", jumps)
    return 0


if __name__ == "__main__":
    sys.exit(main())
