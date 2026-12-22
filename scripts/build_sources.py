"""Build the published sources table: one row per publisher, with what it is used for, which cities and its reuse terms.

Every source name that reaches a published value is read from the contract files and matched to a publisher in
data/curated/source_publishers.csv (first matching name_pattern, in sort_order). The run fails if a source name
matches no publisher, so a new source cannot be published without its reuse terms. The terms are the short form of
docs/sources.md (Reuse terms), which stays the reference with the quotes and the dates checked.

Column tier: "official" or "all_data", from the price line a source feeds (every non-price source is Official).
Cross-check lines published in apartment_prices.csv count too, as "price cross-check"; the dashboard's Sources
query keeps Official rows that feed a shown value.

Inputs (data/processed): apartment_prices.csv, gold.csv, fx.csv, salaries_annual.csv, minimum_wage_annual.csv,
inflation_annual.csv; data/curated/source_publishers.csv
Output: data/processed/sources.csv
"""

from __future__ import annotations

import re
import sys

import pandas as pd

from common import CURATED_DIR, PROCESSED_DIR, CheckFailed, check, log, setup_logging, write_processed

CAPITALS = ["Skopje", "Belgrade", "Sofia", "Zagreb", "Ljubljana", "Bucharest", "Athens", "Tirana", "Sarajevo",
            "Podgorica", "Pristina"]
CURRENCY_CITIES = {"MKD": "Skopje", "RSD": "Belgrade", "BGN": "Sofia", "HRK": "Zagreb", "RON": "Bucharest",
                   "ALL": "Tirana", "BAM": "Sarajevo"}
USE_ORDER = ["gold price", "exchange rates", "price level", "second source", "price index", "price cross-check",
             "net wage", "minimum wage", "inflation"]
# BIS series are credited "BIS, based on <national compiler>": the sources page names the compilers in short.
BIS_PREFIX = "BIS, based on "
COMPILER_SHORT = {"National Bank of the Republic of North Macedonia": "NBRM",
                  "Serbian national sources (RGZ from 2017)": "RGZ Serbia"}
TERMS = {"attribution required", "open licence", "cited figure"}
# "cited figure" (decision 2026-12-21): one aggregate figure (one EUR/m2 for a city and period) cited with attribution
# in this non-commercial project, whatever the site's terms; allowed for All-data anchors only, never Official data.
CITED_FIGURE_TIER = "all_data"
OUTPUT_COLUMNS = ["sort_order", "publisher", "tier", "publisher_url", "used_for", "cities", "reuse_terms", "reuse_short",
                  "terms_url", "source_names"]


def read(name: str, **kwargs) -> pd.DataFrame:
    path = PROCESSED_DIR / name
    check(path.exists(), f"missing data/processed/{name}: run its build step first")
    return pd.read_csv(path, **kwargs)


def published_uses() -> pd.DataFrame:
    """(source_name, used_for, city, tier) for every source behind a published value."""
    prices = read("apartment_prices.csv")
    prices = prices[prices["status"] != "under review"]
    primary, crosscheck = prices[prices["source_role"] == "primary"], prices[prices["source_role"] == "crosscheck"]
    frames = [
        primary.loc[primary["eur_per_m2"].notna(), ["level_source", "city", "tier", "line_use"]]
               .rename(columns={"level_source": "source_name"})
               # A second-source line is a marker next to the city's own value, never the value: named apart.
               .assign(used_for=lambda f: f["line_use"].map({"second source": "second source"}).fillna("price level"))
               .drop(columns="line_use"),
        primary.loc[primary["index_value"].notna(), ["index_source", "city", "tier"]]
               .rename(columns={"index_source": "source_name"}).assign(used_for="price index"),
        crosscheck.loc[crosscheck["eur_per_m2"].notna(), ["level_source", "city", "tier"]]
                  .rename(columns={"level_source": "source_name"}).assign(used_for="price cross-check"),
    ]
    gold = read("gold.csv")
    frames.append(gold[["source_name"]].assign(used_for="gold price", city="all cities"))
    fx = read("fx.csv")
    frames.append(fx.assign(city=fx["currency"].map(CURRENCY_CITIES))[["source_name", "city"]]
                  .assign(used_for="exchange rates"))
    for name, status, use in [("salaries_annual.csv", "status", "net wage"),
                              ("minimum_wage_annual.csv", "status", "minimum wage"),
                              ("inflation_annual.csv", "status", "inflation")]:
        table = read(name)
        used = table.loc[table[status] == "available", ["source_name", "city"]].assign(used_for=use)
        if name == "salaries_annual.csv":
            # A year averaged over months from two tables (e.g. a trailing 12 months) names both, joined by "; ".
            used = used.assign(source_name=used["source_name"].str.split("; ")).explode("source_name")
        frames.append(used)
    uses = pd.concat(frames, ignore_index=True).dropna(subset=["source_name"])
    uses["tier"] = uses["tier"].fillna("official")
    uses = uses.drop_duplicates()
    check(uses["city"].notna().all(), "sources: a source has no city (unknown currency in fx.csv?)")
    return uses


def build() -> pd.DataFrame:
    publishers = pd.read_csv(CURATED_DIR / "source_publishers.csv", dtype=str, keep_default_na=False)
    publishers["sort_order"] = publishers["sort_order"].astype(int)
    publishers = publishers.sort_values("sort_order")
    check(publishers["reuse_terms"].isin(TERMS).all(),
          f"source_publishers.csv: reuse_terms outside {sorted(TERMS)} (unclear terms are never published)")
    check(publishers["terms_url"].str.startswith("https://").all(), "source_publishers.csv: terms_url must be https")

    uses = published_uses()
    patterns = [(row.publisher, re.compile(row.name_pattern)) for row in publishers.itertuples()]

    def publisher_of(name: str) -> str | None:
        return next((publisher for publisher, pattern in patterns if pattern.search(name)), None)

    uses["publisher"] = uses["source_name"].map(publisher_of)
    unmatched = sorted(uses.loc[uses["publisher"].isna(), "source_name"].unique())
    check(not unmatched, f"sources: no publisher (and reuse terms) in source_publishers.csv for {unmatched}")

    cited = set(publishers.loc[publishers["reuse_terms"] == "cited figure", "publisher"])
    misused = sorted(set(uses.loc[uses["publisher"].isin(cited) & (uses["tier"] != CITED_FIGURE_TIER), "publisher"]))
    check(not misused, f"sources: 'cited figure' publishers used outside All data: {misused}")

    rows = []
    for (publisher, tier), group in uses.groupby(["publisher", "tier"]):
        cities = set(group["city"])
        missing = [c for c in CAPITALS if c not in cities]
        if "all cities" in cities or not missing:
            city_text = "all cities"
        elif len(missing) <= 2:  # shorter on page A5 than a list of nine names
            city_text = "all except " + " and ".join(missing)
        else:
            city_text = ", ".join(c for c in CAPITALS if c in cities)
        used = [u for u in USE_ORDER if u in set(group["used_for"])]
        city_sets = {u: [c for c in CAPITALS if c in set(group.loc[group["used_for"] == u, "city"])] for u in used}
        if tier == "all_data" and len(used) > 1 and len({tuple(v) for v in city_sets.values()}) > 1:
            # All data: say which capitals each use covers (Deloitte: levels for some, second source for others).
            used_text = ", ".join(f"{u} ({', '.join(city_sets[u])})" for u in used)
        else:
            used_text = ", ".join(used)
        names = list(group["source_name"].unique())
        if names and all(n.startswith(BIS_PREFIX) for n in names):
            by_city = group.assign(order=group["city"].map(CAPITALS.index)).sort_values("order")
            compilers = []
            for name in by_city["source_name"]:
                short = COMPILER_SHORT.get(name[len(BIS_PREFIX):], name[len(BIS_PREFIX):])
                if short not in compilers:
                    compilers.append(short)
            used_text += f" (based on {', '.join(compilers)})"
        rows.append({"publisher": publisher, "tier": tier,
                     "used_for": used_text,
                     "cities": city_text,
                     "source_names": " | ".join(sorted(group["source_name"].unique()))})
    table = publishers.merge(pd.DataFrame(rows), on="publisher", how="inner")
    unused = sorted(set(publishers["publisher"]) - set(table["publisher"]))
    if unused:
        log.warning("source_publishers.csv: publishers with no published value, left out: %s", unused)
    return table.sort_values(["sort_order", "tier"])[OUTPUT_COLUMNS]


def main() -> int:
    setup_logging()
    try:
        table = build()
    except CheckFailed as failure:
        log.error("Sources build failed, nothing written: %s", failure)
        return 1
    for row in table.itertuples():
        log.info("%-60s %-55s %s", row.publisher, row.used_for, row.cities)
    write_processed({"sources.csv": table})
    return 0


if __name__ == "__main__":
    sys.exit(main())
