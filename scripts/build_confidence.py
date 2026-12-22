"""Rate each city's measures High / Medium / Low and record the rule that set each rating.

One row per city and measure in data/processed/city_confidence.csv. The rating is built in five steps, each
kept in its own column so a rating can be traced (docs/methodology.md, Confidence rating):

    1. source tier     1 official measured (High), 2 official inputs calculated or modelled (Medium),
                       3 listing-based (Low), 4 All data (Low; Medium only when an Official level agrees)
    2. cap             the most the line can be rated (apartment_prices.csv confidence_cap for levels,
                       build.INDEX_CONFIDENCE_CAPS for the index, the anchor's own confidence)
    3. cross-check     one level down if a cross-check differs and the difference is not reviewed
    4. recency         one level down if the latest value is older than RECENT_QUARTERS (prices) or
                       RECENT_YEARS (annual measures)
    5. years covered   one level down if fewer than MIN_YEARS_SHARE of the complete years since 2010 have data

rating = min(tier, cap), lowered one level per failed step, never below Low.
Measures without data (pending, not available, not applicable, or an EUR level on an index-only line) are not
rated: confidence stays empty and the status says why. Combined measures (kg of gold, months of salary) take the
lower rating of their parts; so do price in gold and price in salaries (index ratios, base year = 100). Their step
columns are copied from that weaker part (the price part on a tie), and the rule names it.
Column tier: "official" for every measure above; "all_data" rows rate the All-data price lines (all_data_rows),
which never feed the Official measures.

Inputs (data/processed): apartment_prices.csv, coverage.csv, salaries_annual.csv, minimum_wage_annual.csv,
inflation_annual.csv, net_validation.csv, the cross-check inputs of qa_crosscheck.py, and data/curated/anchors.csv.
Output: data/processed/city_confidence.csv
"""

from __future__ import annotations

import sys

import pandas as pd

from build import ALL_DATA_CAP, INDEX_CONFIDENCE_CAPS
from common import CURATED_DIR, PROCESSED_DIR, UNPUBLISHED_DIR, CheckFailed, check, log, run_date, setup_logging, \
    write_processed
from qa_crosscheck import INDEX_CROSSCHECKS, compare, compare_all_data, index_windows, load_reviewed_windows

CAPITALS = ["Skopje", "Belgrade", "Sofia", "Zagreb", "Ljubljana", "Bucharest", "Athens", "Tirana", "Sarajevo",
            "Podgorica", "Pristina"]
LEVELS = ["Low", "Medium", "High"]
TIER_LEVEL = {1: "High", 2: "Medium", 3: "Low"}
FIRST_YEAR = 2010
RECENT_QUARTERS = 3   # a price older than 3 quarters before the run quarter is stale
RECENT_YEARS = 1      # an annual value older than the year before the run year is stale
MIN_YEARS_SHARE = 0.75
GAP_WARNING = 0.02    # gross-to-net gap counted against the rating (same threshold as the QA warning)
COUNTRY = {"Skopje": "MK", "Belgrade": "RS", "Sofia": "BG", "Zagreb": "HR", "Ljubljana": "SI", "Bucharest": "RO",
           "Athens": "EL", "Tirana": "AL", "Sarajevo": "BA", "Podgorica": "ME", "Pristina": "XK"}
GOLD_RATING = "High"  # BNR daily fixing, complete from 2010
UNRATED = {"pending", "not available", "not applicable", "index only", "under review"}
OUTPUT_COLUMNS = ["city", "measure", "tier", "status", "confidence", "source_tier", "cap", "crosscheck", "recency",
                  "years_covered", "rule"]


def read(name: str) -> pd.DataFrame:
    path = PROCESSED_DIR / name
    check(path.exists(), f"missing data/processed/{name}: run its build step first")
    return pd.read_csv(path, dtype={"period": "string"})


def lower(level: str, steps: int = 1) -> str:
    return LEVELS[max(0, LEVELS.index(level) - steps)]


def weakest(*levels: str) -> str:
    return min(levels, key=LEVELS.index)


def rate(tier: tuple[int, str], cap: tuple[str, str] | None, crosscheck: tuple[bool, str],
         recency: tuple[bool, str], years: tuple[bool, str]) -> dict:
    """Apply the five steps; each argument carries (outcome, text for the rule)."""
    level, steps = TIER_LEVEL[tier[0]], [f"tier {tier[0]}, {tier[1]} ({TIER_LEVEL[tier[0]]})"]
    if cap is not None and LEVELS.index(cap[0]) < LEVELS.index(level):
        level = cap[0]
        steps.append(f"capped {cap[0]}: {cap[1]}")
    for (ok, text), name in [(crosscheck, "cross-check"), (recency, "recency"), (years, "years covered")]:
        if not ok:
            level = lower(level)
            steps.append(f"down one for {name}: {text}")
    return {"confidence": level, "source_tier": f"{tier[0]} ({tier[1]})", "cap": "" if cap is None else cap[0],
            "crosscheck": crosscheck[1], "recency": recency[1], "years_covered": years[1],
            "rule": "; ".join(steps) + f" = {level}"}


def unrated(status: str, note: str) -> dict:
    return {"confidence": "", "source_tier": "", "cap": "", "crosscheck": "", "recency": "", "years_covered": "",
            "rule": "not rated: " + (note if note.startswith(status) else f"{status} ({note})" if note else status)}


STEP_COLUMNS = ["source_tier", "cap", "crosscheck", "recency", "years_covered"]


def combine(parts: list[tuple[str, dict]], extra: list[tuple[str, str]] = ()) -> dict:
    """Lower rating of rated parts, with steps 1-5 copied from the weakest part.

    parts: (name, rated row); the price part comes first so it wins a tie. extra: (text, level) for inputs that
    have no row of their own (gold, rated GOLD_RATING); they count for the rating but never supply the steps.
    """
    name, weakest_part = min(parts, key=lambda part: LEVELS.index(part[1]["confidence"]))
    level = weakest(weakest_part["confidence"], *[lvl for _, lvl in extra])
    texts = [f"{n} {part['confidence']}" for n, part in parts] + [f"{text} {lvl}" for text, lvl in extra]
    return {"confidence": level, **{column: weakest_part[column] for column in STEP_COLUMNS},
            "rule": f"lower of {', '.join(texts)} = {level}; steps from {name}"}


def complete_years() -> list[int]:
    return list(range(FIRST_YEAR, int(run_date()[:4])))


def years_step(years_with_data: set[int]) -> tuple[bool, str]:
    expected = complete_years()
    covered = len(years_with_data & set(expected))
    share = covered / len(expected)
    return share >= MIN_YEARS_SHARE, f"{covered} of {len(expected)} complete years since {FIRST_YEAR}"


# ---- prices -------------------------------------------------------------------------------------------------

def price_crosschecks(prices: pd.DataFrame) -> dict[tuple[str, str], dict[str, tuple[bool, str]]]:
    """Per city and price type, for the "level" and the "index" rating: result of the cross-checks.

    The level counts every cross-check (quarter-by-quarter levels and rolling index windows). The index counts the
    rolling-window cross-check where one is configured (it compares trends), otherwise the level comparison.
    """
    frames = [prices.assign(is_published=True)]
    unpublished = UNPUBLISHED_DIR / "apartment_prices_unpublished.csv"
    if unpublished.exists():
        frames.append(pd.read_csv(unpublished, dtype={"period": "string"}).assign(is_published=False))
    pairs = compare(pd.concat(frames, ignore_index=True))
    results = {}
    for (city, price_type), group in pairs.groupby(["city", "price_type"]):
        flagged = int(group["flagged"].sum())
        basis = int((group["flagged"] & group["basis_difference"]).sum())
        result = (flagged == basis, f"{len(group)} quarters compared, {flagged} above 10%"
                  + (f" ({basis} a reviewed difference of basis)" if basis else ""))
        results[(city, price_type)] = {"level": result, "index": result}
    reviewed = load_reviewed_windows()
    index = read("apartment_index.csv")
    for city, (level_file, series_key) in INDEX_CROSSCHECKS.items():
        levels = read(level_file)
        windows = index_windows(city, levels, index, series_key, reviewed)
        new = int((windows["flagged"] & ~windows["reviewed"]).sum())
        text = (f"{len(windows)} 3-year windows against {series_key}, {int(windows['flagged'].sum())} above 15 points"
                f" ({int(windows['reviewed'].sum())} reviewed, {new} not)")
        level_ok, level_text = results.get((city, "sales"), {"level": (True, None)})["level"]
        results[(city, "sales")] = {"level": (level_ok and new == 0, "; ".join(filter(None, [level_text, text]))),
                                    "index": (new == 0, text)}
    return results


def anchor_caps() -> dict[tuple[str, str], str]:
    anchors = pd.read_csv(CURATED_DIR / "anchors.csv", dtype=str, keep_default_na=False)
    anchors = anchors[anchors["tier"] == "official"]  # All-data anchors are rated on their own line (cap Low)
    return {(row.city, row.price_type): row.confidence for row in anchors.itertuples()}


def price_rows(prices: pd.DataFrame, coverage: pd.DataFrame) -> list[dict]:
    run_quarter = pd.Period(run_date(), freq="Q")
    crosschecks = price_crosschecks(prices)
    anchors = anchor_caps()
    rows = []
    primary = prices[(prices["source_role"] == "primary") & (prices["tier"] == "official")]
    for city in CAPITALS:
        lines = primary[primary["city"] == city]
        cover = coverage[(coverage["city"] == city) & coverage["measure"].str.startswith("price")]
        if lines.empty:
            row = cover[cover["measure"] == "price"].iloc[0]
            for measure in ["price level", "price index since 2010"]:
                rows.append({"city": city, "measure": measure, "status": row["status"],
                             **unrated(row["status"], row["note"])})
            continue
        for (price_type,), line in lines.groupby(["price_type"]):
            headline = bool(line["is_headline"].iloc[0])
            badge = line["price_badge"].iloc[0]
            measure_name = "price" if headline else f"price ({badge})"
            status = cover.loc[cover["measure"] == measure_name, "status"].iloc[0]
            tier = (3, "listing-based") if price_type == "asking" else (1, "official statistics or register")
            crosscheck = crosschecks.get((city, price_type), {"level": (True, "none"), "index": (True, "none")})
            year = line["period"].str[:4].astype(int)

            level = line[line["eur_per_m2"].notna()]
            last = pd.Period(level["period"].max(), freq="Q") if not level.empty else None
            level_name = "price level" if headline else f"price level ({badge})"
            if level.empty:
                rows.append({"city": city, "measure": level_name, "status": line["status"].iloc[0],
                             **unrated(line["status"].iloc[0], line["note"].iloc[0])})
            else:
                cap = line["confidence_cap"].dropna()
                cap = (cap.iloc[0], "line cap in apartment_prices.csv") if not cap.empty else None
                if (city, price_type) in anchors:
                    anchor_cap = (anchors[(city, price_type)], "anchor confidence in anchors.csv")
                    cap = anchor_cap if cap is None else min(cap, anchor_cap, key=lambda c: LEVELS.index(c[0]))
                recent = (run_quarter - last).n <= RECENT_QUARTERS
                rows.append({"city": city, "measure": level_name, "status": status,
                             **rate(tier, cap, crosscheck["level"], (recent, f"latest {last}"),
                                    years_step(set(year[line["eur_per_m2"].notna()])))})
            if not headline:
                continue  # the index since 2010 is shown for the headline line only

            indexed = line[line["index_value"].notna()]
            if indexed.empty:  # under review: no index published
                rows.append({"city": city, "measure": "price index since 2010", "status": line["status"].iloc[0],
                             **unrated(line["status"].iloc[0], line["note"].iloc[0])})
                continue
            last = pd.Period(indexed["period"].max(), freq="Q")
            cap = INDEX_CONFIDENCE_CAPS.get((city, price_type))
            index_status = "partial" if indexed["index_base_year"].iloc[0] > FIRST_YEAR else "available"
            rows.append({"city": city, "measure": "price index since 2010", "status": index_status,
                         **rate(tier, None if cap is None else (cap, "index cap in build.py"), crosscheck["index"],
                                ((run_quarter - last).n <= RECENT_QUARTERS, f"latest {last}"),
                                years_step(set(year[line["index_value"].notna()])))})
    return rows


def all_data_rows(prices: pd.DataFrame) -> list[dict]:
    """All-data price lines: tier 4 (Low); Medium only when a second source agrees, i.e. the city's Official level
    is within 10% in every year compared (qa_crosscheck.compare_all_data), then lowered for recency as usual."""
    comparison = compare_all_data(prices)
    lines = prices[prices["tier"] == "all_data"]
    rows = []
    for (city, price_type), line in lines.groupby(["city", "price_type"]):
        if (line["method"] == "index only").all():
            continue  # an All-data index has no € level: rated in index_gap_fill_rows
        badge = line["price_badge"].iloc[0]
        years = set(line["period"].str[:4])
        own = comparison[(comparison["city"] == city) & comparison["year"].isin(years)
                         & (comparison["comparison"] == "official level")] if not comparison.empty else comparison
        if own.empty:
            agrees, text = False, "no Official level to compare"
        else:
            agreeing = int(own["agrees"].sum())
            agrees = agreeing == len(own)
            text = f"Official level within 10% in {agreeing} of {len(own)} years"
        last = int(line["period"].max()[:4])
        recent = last >= int(run_date()[:4]) - RECENT_YEARS  # annual points: as for annual measures
        level = "Medium" if agrees else "Low"
        steps = ["tier 4, All data (Low)", f"raised to Medium: second source agrees ({text})" if agrees
                 else f"stays Low: {text}"]
        if not recent and level != "Low":
            level = lower(level)
            steps.append(f"down one for recency: latest {last}")
        rows.append({"city": city, "measure": f"price level (all data, {badge})", "status": "available",
                     "confidence": level, "source_tier": "4 (All data)", "cap": ALL_DATA_CAP, "crosscheck": text,
                     "recency": f"latest {last}", "years_covered": f"{len(years)} years ({min(years)}-{max(years)})",
                     "rule": "; ".join(steps) + f" = {level}", "tier": "all_data"})
    return rows


def gap_fill_rows(prices: pd.DataFrame, official_rows: list[dict], all_data: list[dict]) -> list[dict]:
    """All-data view of a city whose € level comes from All data (line_use "gap fill": Athens, Bucharest, Tirana):
    price level = the All-data line's rating; kg of gold and months of salary = the lower of it and the official
    wage (or gold), as for the Official view. The dashboard reads these rows only when All data is selected."""
    by_key = {(row["city"], row["measure"]): row for row in official_rows}
    gap = prices[prices["line_use"] == "gap fill"].groupby("city")["price_badge"].first()
    rows = []
    for city, badge in gap.items():
        level = next(row for row in all_data if row["city"] == city
                     and row["measure"] == f"price level (all data, {badge})")
        level = {**level, "measure": "price level"}
        rows.append(level)
        level_rows = {(city, "price level"): level}
        for row in combined_rows_for(city, {**by_key, **level_rows}):
            rows.append({**row, "tier": "all_data"})
    return rows


def index_gap_fill_rows(prices: pd.DataFrame, official_rows: list[dict]) -> list[dict]:
    """All-data view of a city whose price index comes from All data (line_use "index gap fill": Tirana, Bank of
    Albania survey): the index is tier 4 (Low), with no Official index to compare; price in gold and in salaries are
    the lower of it and gold or the net wage, as for the Official view. Read only when All data is selected."""
    lines = prices[(prices["line_use"] == "index gap fill") & prices["index_value"].notna()]
    rows = []
    for city, line in lines.groupby("city"):
        years = set(line["period"].str[:4])
        last = int(line["period"].max()[:4])
        base_year = int(line["index_base_year"].iloc[0])
        index = {"city": city, "measure": "price index since 2010",
                 "status": "partial" if base_year > FIRST_YEAR else "available", "confidence": "Low",
                 "source_tier": "4 (All data)", "cap": ALL_DATA_CAP, "crosscheck": "no Official index to compare",
                 "recency": f"latest {last}", "years_covered": f"{len(years)} years ({min(years)}-{max(years)})",
                 "rule": f"tier 4, All data (Low), {line['price_badge'].iloc[0]} index; stays Low: no Official index "
                         "to compare = Low"}
        rows.append(index)
        by_key = {(r["city"], r["measure"]): r for r in official_rows if r["city"] == city}
        by_key[(city, "price index since 2010")] = index
        rows += relative_index_rows(list(by_key.values()), prices, lines[lines["city"] == city])
    return [{**row, "tier": "all_data"} for row in rows]


# ---- annual measures ------------------------------------------------------------------------------------------

def binding_validation(validation: pd.DataFrame, city: str, checks: list[str]) -> tuple[bool, str]:
    """Gross-to-net validation for the city's country: the first check in `checks` with compared rows."""
    own = validation[(validation["country_code"] == COUNTRY[city]) & (validation["status"] == "compared")]
    for name in checks:
        rows = own[own["check"] == name]
        if rows.empty:
            continue
        over = int((rows["gap"].abs() > GAP_WARNING).sum())
        return over == 0, f"{name}: {len(rows)} compared, max gap {rows['gap'].abs().max():.2%}, {over} above 2%"
    return True, "none"


def annual_rows(coverage: pd.DataFrame, validation: pd.DataFrame) -> list[dict]:
    run_year = int(run_date()[:4])
    salaries, minimum, inflation = (read("salaries_annual.csv"), read("minimum_wage_annual.csv"),
                                    read("inflation_annual.csv"))
    specs = [
        # measure, coverage measure, table, status column, value column, flag columns -> tier 2
        ("average net wage", "average net wage", salaries, "status", "net_wage_eur", ["is_calculated", "is_model"]),
        ("minimum wage (net)", "minimum wage (net)", minimum, "net_status", "net_eur", ["is_calculated"]),
        ("cumulative inflation since 2010", "cumulative inflation since 2010", inflation, "cumulative_status",
         "cumulative_since_2010", []),
    ]
    rows = []
    for city in CAPITALS:
        for measure, cover_name, table, status_column, value_column, flags in specs:
            cover = coverage[(coverage["city"] == city) & (coverage["measure"] == cover_name)].iloc[0]
            if cover["status"] in UNRATED:
                rows.append({"city": city, "measure": measure, "status": cover["status"],
                             **unrated(cover["status"], cover["note"])})
                continue
            own = table[(table["city"] == city) & (table[status_column] == "available")]
            derived = [flag for flag in flags if own[flag].fillna(False).astype(bool).any()]
            if "is_model" in derived:
                tier = (2, "Eurostat model net")
            elif derived:
                tier = (2, "net calculated from gross")
            else:
                tier = (1, "official statistics")
            if measure == "average net wage" and tier[1] == "net calculated from gross":
                crosscheck = binding_validation(validation, city, ["model wage (Eurostat)", "average wage"])
            elif measure == "minimum wage (net)":
                crosscheck = binding_validation(validation, city, ["legal net minimum wage", "model wage (Eurostat)",
                                                                   "average wage"])
            else:
                crosscheck = (True, "none")
            last = int(own["year"].max())
            rows.append({"city": city, "measure": measure, "status": cover["status"],
                         **rate(tier, None, crosscheck, (last >= run_year - RECENT_YEARS, f"latest {last}"),
                                years_step(set(own["year"].astype(int))))})
    return rows


# ---- combined measures ---------------------------------------------------------------------------------------

def combined_rows(rows: list[dict]) -> list[dict]:
    """kg of gold and months of salary: the lower rating of their parts; unrated if a part is unrated."""
    by_key = {(row["city"], row["measure"]): row for row in rows}
    return [row for city in CAPITALS for row in combined_rows_for(city, by_key)]


def combined_rows_for(city: str, by_key: dict) -> list[dict]:
    specs = [("kg of gold per 70 m2", "average net wage", False),
             ("months of average net salary", "average net wage", True),
             ("months of minimum net salary", "minimum wage (net)", True)]
    combined = []
    price = by_key[(city, "price level")]
    for measure, other_name, uses_other in specs:
        parts = [("price level", price)] + ([(other_name, by_key[(city, other_name)])] if uses_other else [])
        missing = [(name, part) for name, part in parts if not part["confidence"]]
        if missing:
            name, part = missing[0]
            combined.append({"city": city, "measure": measure, "status": part["status"],
                             **unrated(part["status"], f"{part['status']}: {name} not rated")})
            continue
        statuses = {part["status"] for _, part in parts}
        combined.append({"city": city, "measure": measure,
                         "status": "partial" if "partial" in statuses else "available",
                         **combine(parts, [] if uses_other else [("gold (BNR fixing)", GOLD_RATING)])})
    return combined


def relative_index_rows(rows: list[dict], prices: pd.DataFrame, lines: pd.DataFrame | None = None) -> list[dict]:
    """Price in gold / in salaries: apartment index over a gold or net-wage index, both = 100 in the base year.

    Base year = the first year where both series exist: the price line's first year for gold (gold starts 2010),
    the later of that and the first year with an available net wage for salaries (Podgorica 2012, Sarajevo 2016).
    Rated the lower of the price index and gold or the average net wage.
    """
    by_key = {(row["city"], row["measure"]): row for row in rows}
    salaries = read("salaries_annual.csv")
    headline = prices[prices["is_headline"] & prices["index_value"].notna()] if lines is None else lines
    base_years = headline.groupby("city")["index_base_year"].first().astype(int).to_dict()
    result = []
    for city in (CAPITALS if lines is None else [c for c in CAPITALS if c in base_years]):
        index = by_key[(city, "price index since 2010")]
        for measure, other_name in [("price in gold, 2010 = 100", None),
                                    ("price in salaries, 2010 = 100", "average net wage")]:
            if not index["confidence"]:
                result.append({"city": city, "measure": measure, "status": index["status"],
                               **unrated(index["status"], f"{index['status']}: price index since 2010 not rated")})
                continue
            base_year = base_years[city]
            statuses = {index["status"]}
            if other_name is None:
                base_text = "" if base_year == FIRST_YEAR else f"; base year {base_year} (first year of the price line)"
                rating = combine([("price index since 2010", index)], [("gold (BNR fixing)", GOLD_RATING)])
            else:
                other = by_key[(city, other_name)]
                if not other["confidence"]:
                    result.append({"city": city, "measure": measure, "status": other["status"],
                                   **unrated(other["status"], f"{other['status']}: {other_name} not rated")})
                    continue
                wage_years = salaries.loc[(salaries["city"] == city) & (salaries["status"] == "available"), "year"]
                base_year = max(base_year, int(wage_years.min()))
                if base_year != FIRST_YEAR:
                    base_text = f"; base year {base_year} (first year with both the price line and the net wage)"
                else:
                    base_text = ""
                statuses.add(other["status"])
                rating = combine([("price index since 2010", index), (other_name, other)])
            rating["rule"] += base_text
            result.append({"city": city, "measure": measure,
                           "status": "partial" if "partial" in statuses or base_text else "available", **rating})
    return result


def build() -> pd.DataFrame:
    prices, coverage, validation = read("apartment_prices.csv"), read("coverage.csv"), read("net_validation.csv")
    rows = price_rows(prices, coverage) + annual_rows(coverage, validation)
    rows += combined_rows(rows) + relative_index_rows(rows, prices)
    official_rows = [{"tier": "official", **row} for row in rows]
    all_data = all_data_rows(prices)
    rows = official_rows + all_data + gap_fill_rows(prices, official_rows, all_data) \
        + index_gap_fill_rows(prices, official_rows)
    table = pd.DataFrame(rows)[OUTPUT_COLUMNS]
    check(not table.duplicated(["city", "measure", "tier"]).any(), "city_confidence: duplicate city, measure, tier")
    rated = table["confidence"] != ""
    check(table.loc[rated, "confidence"].isin(LEVELS).all(), "city_confidence: rating outside High/Medium/Low")
    check(~table.loc[rated, "status"].isin(UNRATED).any(), "city_confidence: rated row with an unrated status")
    check(table["rule"].str.strip().ne("").all(), "city_confidence: row without a rule")
    check(table.loc[rated, "source_tier"].ne("").all(), "city_confidence: rated row without its step columns")
    return table.sort_values(["city", "measure"], key=lambda s: s.map(CAPITALS.index) if s.name == "city" else s)


def main() -> int:
    setup_logging()
    try:
        table = build()
    except CheckFailed as failure:
        log.error("Confidence build failed, nothing written: %s", failure)
        return 1
    for row in table.itertuples():
        log.info("%-10s %-38s %-12s %-7s %s", row.city, row.measure, row.status, row.confidence, row.rule)
    write_processed({"city_confidence.csv": table})
    return 0


if __name__ == "__main__":
    sys.exit(main())
