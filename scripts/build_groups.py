"""Build data/processed/city_groups.csv: which capitals belong to each dashboard group, by membership today.

Groups: All capitals, EU, non-EU, NATO, non-NATO, uses the euro, non-euro. "Uses the euro" counts euro-area members
and unilateral users (Montenegro, Kosovo) and says which in `membership`. One row per group and capital that belongs
to it, with the group's counterpart (`opposite_group`, for the gap between groups) and, for EU, NATO and euro-area
members, the join date (the before/after-joining measures use joins inside the dashboard's years).

Input: data/curated/memberships.csv (checked by check_memberships.py, which runs first)
Output: data/processed/city_groups.csv
"""

from __future__ import annotations

import sys

import pandas as pd

from common import CURATED_DIR, CheckFailed, check, log, setup_logging, write_processed

COLUMNS = ["group", "group_sort", "opposite_group", "city", "country", "membership", "join_date", "membership_group"]
# group: (sort order, membership group in memberships.csv, statuses that put a country in the group, opposite group)
GROUPS = {
    "All capitals": (0, None, None, None),
    "EU": (1, "EU", {"member"}, "non-EU"),
    "non-EU": (2, "EU", {"not member"}, "EU"),
    "NATO": (3, "NATO", {"member"}, "non-NATO"),
    "non-NATO": (4, "NATO", {"not member"}, "NATO"),
    "uses the euro": (5, "euro", {"member", "unilateral"}, "non-euro"),
    "non-euro": (6, "euro", {"none"}, "uses the euro"),
}
CAPITALS = 11


def build() -> pd.DataFrame:
    memberships = pd.read_csv(CURATED_DIR / "memberships.csv", dtype=str, keep_default_na=False)
    countries = memberships.drop_duplicates("capital")[["capital", "country"]]
    check(len(countries) == CAPITALS, f"{len(countries)} capitals in memberships.csv, expected {CAPITALS}")
    rows = []
    for group, (sort, source_group, statuses, opposite) in GROUPS.items():
        if source_group is None:
            members = countries.assign(status="", join_date="")
        else:
            own = memberships[memberships["group"] == source_group]
            members = own[own["status"].isin(statuses)]
        for row in members.itertuples(index=False):
            membership = {"member": "member", "unilateral": "unilateral user", "not member": "not a member",
                          "none": "no euro"}.get(row.status, "")
            rows.append({"group": group, "group_sort": sort, "opposite_group": opposite or "", "city": row.capital,
                         "country": row.country, "membership": membership,
                         "join_date": row.join_date if row.status == "member" else "",
                         "membership_group": source_group or ""})
    table = pd.DataFrame(rows, columns=COLUMNS)
    for group, (_, source_group, _, opposite) in GROUPS.items():
        if opposite:
            both = set(table.loc[table["group"] == group, "city"]) | set(table.loc[table["group"] == opposite, "city"])
            overlap = set(table.loc[table["group"] == group, "city"]) & set(table.loc[table["group"] == opposite, "city"])
            check(len(both) == CAPITALS and not overlap, f"{group} / {opposite}: do not split the {CAPITALS} capitals")
    return table


def main() -> int:
    setup_logging()
    try:
        table = build()
    except CheckFailed as failure:
        log.error("Groups build failed, nothing written: %s", failure)
        return 1
    write_processed({"city_groups.csv": table})
    counts = table.groupby("group", sort=False)["city"].count().to_dict()
    log.info("Wrote city_groups.csv (%d rows): %s", len(table), counts)
    return 0


if __name__ == "__main__":
    sys.exit(main())
