"""Check data/curated/memberships.csv: EU, NATO and euro membership of the 11 capitals' countries.

One row per country and group. EU and NATO: member or not member. Euro: member (euro area), unilateral (uses the
euro without being in the euro area: Montenegro, Kosovo) or none. A member has a join date; the others have none.
Column uses_euro (euro rows only) is the "uses the euro" group: "yes (member)", "yes (unilateral)" or "no", so a
count of countries using the euro takes both member and unilateral and says which. Every row cites an official page (europa.eu, nato.int,
ecb.europa.eu) and a review date.

The euro rows are also checked against the exchange rates the pipeline uses (data/processed/fx.csv): a country that
joined the euro area after 2010 must have its national currency converted up to the month before its join date and
not after, and a country priced in euros from 2010 must be a euro member or a unilateral user since then.

Inputs: data/curated/memberships.csv, data/processed/fx.csv
Output: none; exits non-zero on the first failed check.
"""

from __future__ import annotations

import sys

import pandas as pd

from common import CURATED_DIR, PROCESSED_DIR, CheckFailed, check, log, setup_logging

COLUMNS = ["country", "country_code", "capital", "group", "status", "uses_euro", "join_date", "source_name", "source_url",
           "reviewed_on", "notes"]
COUNTRIES = {"MK": "Skopje", "RS": "Belgrade", "BG": "Sofia", "HR": "Zagreb", "SI": "Ljubljana", "RO": "Bucharest",
             "GR": "Athens", "AL": "Tirana", "BA": "Sarajevo", "ME": "Podgorica", "XK": "Pristina"}
STATUSES = {"EU": {"member", "not member"}, "NATO": {"member", "not member"},
            "euro": {"member", "unilateral", "none"}}
USES_EURO = {"member": "yes (member)", "unilateral": "yes (unilateral)", "none": "no"}
OFFICIAL_DOMAINS = {"EU": ("https://european-union.europa.eu/",),
                    "NATO": ("https://www.nato.int/",),
                    "euro": ("https://european-union.europa.eu/", "https://www.ecb.europa.eu/")}
# National currency converted by the pipeline, per country (fx.csv). Countries not listed are priced in euros.
NATIONAL_CURRENCY = {"MK": "MKD", "RS": "RSD", "BG": "BGN", "HR": "HRK", "RO": "RON", "AL": "ALL", "BA": "BAM"}
FIRST_YEAR = 2010


def check_rows(table: pd.DataFrame) -> None:
    check(list(table.columns) == COLUMNS, f"columns are {list(table.columns)}, expected {COLUMNS}")
    check(set(table["country_code"]) == set(COUNTRIES), f"countries are {sorted(set(table['country_code']))}, "
          f"expected {sorted(COUNTRIES)}")
    pairs = table[["country_code", "group"]]
    check(not pairs.duplicated().any(), f"duplicate country and group: {pairs[pairs.duplicated()].values.tolist()}")
    check(len(table) == len(COUNTRIES) * len(STATUSES), f"{len(table)} rows, expected one per country and group")
    for row in table.itertuples(index=False):
        where = f"{row.country_code} {row.group}"
        check(row.group in STATUSES, f"{where}: unknown group")
        check(COUNTRIES[row.country_code] == row.capital, f"{where}: capital {row.capital!r}")
        check(row.status in STATUSES[row.group], f"{where}: status {row.status!r} not allowed for {row.group}")
        check(row.uses_euro == (USES_EURO[row.status] if row.group == "euro" else ""),
              f"{where}: uses_euro {row.uses_euro!r} does not match status {row.status!r}")
        if row.status == "member":
            check(bool(row.join_date), f"{where}: a member needs a join date")
            joined = pd.Timestamp(row.join_date)
            check(joined.strftime("%Y-%m-%d") == row.join_date, f"{where}: join date {row.join_date!r} not ISO")
            check(joined <= pd.Timestamp(row.reviewed_on), f"{where}: joined after it was reviewed")
        else:
            check(not row.join_date, f"{where}: {row.status} but a join date is given")
        check(row.source_url.startswith(OFFICIAL_DOMAINS[row.group]), f"{where}: source is not an official page")
        check(bool(row.source_name) and bool(row.reviewed_on), f"{where}: source name and review date required")
        pd.Timestamp(row.reviewed_on)


def check_euro_after_eu(table: pd.DataFrame) -> None:
    status = table.set_index(["country_code", "group"])
    for code in COUNTRIES:
        euro = status.loc[(code, "euro")]
        if euro["status"] == "member":
            eu = status.loc[(code, "EU")]
            check(eu["status"] == "member", f"{code}: in the euro area but not in the EU")
            check(eu["join_date"] <= euro["join_date"], f"{code}: joined the euro area before the EU")


def check_against_fx(table: pd.DataFrame, fx: pd.DataFrame) -> None:
    euro = table[table["group"] == "euro"].set_index("country_code")
    months = fx[fx["period_type"] == "month"]
    for code, row in euro.iterrows():
        currency = NATIONAL_CURRENCY.get(code)
        if currency is None:
            joined_early = row["status"] == "member" and pd.Timestamp(row["join_date"]).year <= FIRST_YEAR
            check(row["status"] == "unilateral" or joined_early,
                  f"{code}: priced in euros from {FIRST_YEAR} but euro status is {row['status']!r}")
            continue
        converted = months[months["currency"] == currency]
        check(not converted.empty, f"{code}: no {currency} months in fx.csv")
        last_month = pd.Timestamp(converted["period_start"].max())
        if row["status"] == "member":
            expected = pd.Timestamp(row["join_date"]) - pd.offsets.MonthBegin(1)
            check(last_month == expected, f"{code}: {currency} converted to {last_month:%Y-%m}, but the euro "
                  f"join date {row['join_date']} means the last month should be {expected:%Y-%m}")
        else:
            check(row["status"] == "none", f"{code}: {row['status']!r}, but prices are converted from {currency}")
            check(last_month.year >= pd.Timestamp(row["reviewed_on"]).year - 1,
                  f"{code}: not a euro member, but {currency} stops in fx.csv at {last_month:%Y-%m}")


def main() -> int:
    setup_logging()
    table = pd.read_csv(CURATED_DIR / "memberships.csv", dtype=str, keep_default_na=False)
    fx = pd.read_csv(PROCESSED_DIR / "fx.csv", dtype=str)
    try:
        check_rows(table)
        check_euro_after_eu(table)
        check_against_fx(table, fx)
    except CheckFailed as error:
        log.error("memberships.csv: %s", error)
        return 1
    members = table[table["status"] == "member"].groupby("group").size().to_dict()
    users = table.loc[table["uses_euro"].str.startswith("yes"), "uses_euro"].value_counts().to_dict()
    log.info("memberships.csv: %d rows checked; members per group: %s; uses the euro: %d %s", len(table), members,
             sum(users.values()), users)
    return 0


if __name__ == "__main__":
    sys.exit(main())
