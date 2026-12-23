"""Compare each price line's primary source with its cross-check source and write qa/crosscheck_<date>.md.

For every city, price type and quarter where both a primary and a cross-check value exist, the gap is
crosscheck / primary - 1. Gaps above THRESHOLD are flagged in the report. Flags do not fail the run:
a cross-check is evidence for review, not a gate.

Unpublished sources (reuse terms unclear) take part in the comparison, but the report, which is committed,
shows only whether each quarter is flagged: neither their EUR/m2 values nor the size of the gap, so their
figures cannot be worked out from it. Cross-check sources that failed in this run are listed as warnings,
and daily spikes in gold and exchange rates (fetch_gold_fx.py) not yet in qa/reviewed_spikes.csv are listed
first, with both neighbouring days; reviewed spikes appear only as a count. Review only changes the report:
the spike rule itself (drop for exchange rates, keep for gold) is applied in fetch_gold_fx.py either way.
A missing or malformed reviewed_spikes.csv is a warning, not a failure: every spike is then shown as new.
Period-on-period jumps in wages, minimum wages and inflation (common.find_period_jumps) work the same way
against qa/reviewed_jumps.csv: new ones in full, reviewed ones as a count. Values are never changed by review.
Wage cross-checks (net_wage_<country>_crosscheck.csv, e.g. Croatia's PxWeb tables against the DZS workbook)
list every month whose gap is above the fetcher's tolerance.
Index cross-checks (INDEX_CROSSCHECKS) compare a measured level line with an index that does not feed it, by
cumulative change over rolling INDEX_WINDOW_YEARS years: the change in the source's annual average from year Y-3 to
year Y against the change in the index's annual average (complete years of four quarters) over the same span.
A window is flagged when the two changes differ by more than INDEX_THRESHOLD (percentage points).

All-data points (apartment_points_deloitte.csv) are compared, year by year, with the city's Official headline
level (annual average of its quarters): gap = all data / official - 1, agreeing when within THRESHOLD. Only
Official lines take part in the primary vs cross-check comparison above.

Input:  data/processed/apartment_prices.csv and data/unpublished/apartment_prices_unpublished.csv (build.py),
        data/processed/apartment_points_deloitte.csv
Output: qa/crosscheck_<run date>.md
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

from common import (PROCESSED_DIR, ROOT, UNPUBLISHED_DIR, CheckFailed, check, daily_spikes, log, period_jumps,
                    refreshed_this_run, run_date, setup_logging, soft_failures)

THRESHOLD = 0.10
REVIEWED_SPIKES_FILE = ROOT / "qa" / "reviewed_spikes.csv"
REVIEWED_COLUMNS = ["date", "series", "value", "decision", "note"]
DECISION_FOR_ACTION = {"dropped": "dropped", "flagged": "kept"}  # what the rule did -> decision in the file
VALUE_TOLERANCE = 1e-6  # relative; a revised source value makes the spike unreviewed again
KEY = ["city", "price_type", "period"]
REVIEWED_JUMPS_FILE = ROOT / "qa" / "reviewed_jumps.csv"
REVIEWED_JUMP_COLUMNS = ["dataset", "series", "period", "value", "note"]
# Index cross-check windows checked by hand; one stays reviewed while its difference moves less than 1 point.
REVIEWED_WINDOWS_FILE = ROOT / "qa" / "reviewed_index_windows.csv"
REVIEWED_WINDOW_COLUMNS = ["city", "years", "difference", "note"]
WINDOW_TOLERANCE_POINTS = 1.0
INDEX_THRESHOLD = 0.15
INDEX_WINDOW_YEARS = 3
# city: (level file with period_type "year" rows, index series that does not feed the published line)
INDEX_CROSSCHECKS = {"Zagreb": ("apartment_level_zagreb.csv", "Q.HR.2.1.0.1.6.0")}
# Level cross-checks whose gap is a known difference of basis, not a disagreement (decision 2026-12-20). They stay
# flagged in the report, but do not lower confidence. (city, price type, cross-check level_source prefix): reason.
BASIS_DIFFERENCES = {
    ("Zagreb", "sales", "Ministry of Physical Planning"):
        "MPGI is the median of all flats sold; DZS is the average of new flats sold",
}


def official(prices: pd.DataFrame) -> pd.DataFrame:
    """Official-tier rows (files written before the tier column count as Official)."""
    return prices[prices["tier"] == "official"] if "tier" in prices else prices


def compare(prices: pd.DataFrame) -> pd.DataFrame:
    """One row per city, price type and quarter that has both a primary and a cross-check value (Official tier)."""
    prices = official(prices)
    columns = KEY + ["eur_per_m2", "is_estimated", "level_source", "is_published"]
    primary = prices.loc[prices["source_role"] == "primary", columns]
    crosscheck = prices.loc[prices["source_role"] == "crosscheck", columns]
    pairs = primary.merge(crosscheck, on=KEY, suffixes=("_primary", "_crosscheck"))
    pairs["gap"] = pairs["eur_per_m2_crosscheck"] / pairs["eur_per_m2_primary"] - 1
    pairs["flagged"] = pairs["gap"].abs() > THRESHOLD
    pairs["basis_difference"] = False
    for (city, price_type, prefix) in BASIS_DIFFERENCES:
        pairs.loc[(pairs["city"] == city) & (pairs["price_type"] == price_type)
                  & pairs["level_source_crosscheck"].fillna("").str.startswith(prefix), "basis_difference"] = True
    return pairs.sort_values(KEY).reset_index(drop=True)


ALL_DATA_POINTS_FILE = "apartment_points_deloitte.csv"


def compare_all_data(prices: pd.DataFrame) -> pd.DataFrame:
    """Each All-data point against the city's Official headline level of the same year (annual average).

    published: the point is in apartment_prices.csv (All-data tier). For an anchored All-data line, the points of
    other years are also compared with the anchored series (comparison "anchored series").
    """
    path = PROCESSED_DIR / ALL_DATA_POINTS_FILE
    if not path.exists():
        return pd.DataFrame()
    points = pd.read_csv(path, dtype={"period": str}, keep_default_na=False)
    prices = prices.assign(year=prices["period"].str[:4])
    headline = official(prices)
    headline = headline[(headline["is_headline"].astype(str).str.lower() == "true") & headline["eur_per_m2"].notna()]
    levels = headline.groupby(["city", "year"]).agg(official=("eur_per_m2", "mean"),
                                                    badge=("price_badge", "first"),
                                                    estimated=("is_estimated", lambda s: s.astype(str).str.lower()
                                                               .eq("true").all()))
    all_data = prices[prices["tier"] == "all_data"] if "tier" in prices else prices.iloc[0:0]
    published = set(zip(all_data.loc[all_data["method"].str.startswith(("recorded point", "anchor")), "city"],
                        all_data.loc[all_data["method"].str.startswith(("recorded point", "anchor")), "year"]))
    anchored = all_data[all_data["method"] == "anchor + index"].groupby(["city", "year"])["eur_per_m2"].mean()
    rows = []
    for point in points.itertuples():
        base = {"city": point.city, "year": point.period, "all_data": float(point.eur_per_m2),
                "basis": f"{point.price_basis}, {point.dwelling_scope}", "edition": point.edition,
                "published": (point.city, point.period) in published}
        if (point.city, point.period) in levels.index:
            level = levels.loc[(point.city, point.period)]
            rows.append({**base, "comparison": "official level", "other": level["official"],
                         "other_basis": level["badge"] + (" (estimated)" if level["estimated"] else "")})
        anchor_years = set(all_data.loc[(all_data["city"] == point.city) & (all_data["method"] == "anchor"), "year"])
        if (point.city, point.period) in anchored.index and point.period not in anchor_years:
            rows.append({**base, "comparison": "anchored series", "other": anchored[(point.city, point.period)],
                         "other_basis": "All-data anchor carried by the official index"})
    table = pd.DataFrame(rows)
    if table.empty:
        return table
    table["gap"] = table["all_data"] / table["other"] - 1
    table["agrees"] = table["gap"].abs() <= THRESHOLD
    return table.sort_values(["city", "year", "comparison"]).reset_index(drop=True)


def all_data_section(prices: pd.DataFrame) -> list[str]:
    table = compare_all_data(prices)
    lines = ["## All data vs Official", ""]
    if table.empty:
        return lines + ["No All-data points to compare.", ""]
    lines += [f"Deloitte Property Index figures (as published) against the city's Official headline level, annual "
              f"average of its quarters (or the anchored All-data series). Gap = all data / other - 1; agrees "
              f"within {THRESHOLD:.0%}. Published = shown in the All-data tier of apartment_prices.csv.", ""]
    shown = pd.DataFrame({
        "city": table["city"], "year": table["year"], "all data (EUR/m2)": table["all_data"].map("{:,.0f}".format),
        "basis": table["basis"], "compared with": table["comparison"] + ": " + table["other_basis"],
        "other (EUR/m2)": table["other"].map("{:,.0f}".format), "gap": table["gap"].map("{:+.1%}".format),
        "agrees": table["agrees"].map({True: "yes", False: "no"}),
        "published": table["published"].map({True: "yes", False: "no"})})
    return lines + [markdown_table(shown), ""]


def line_summary(prices: pd.DataFrame, pairs: pd.DataFrame) -> pd.DataFrame:
    """Per city and price type: which roles exist, how many quarters overlap, how many are flagged."""
    prices = official(prices)
    rows = []
    for (city, price_type), group in prices.groupby(["city", "price_type"], sort=True):
        roles = set(group["source_role"])
        crosscheck = group[group["source_role"] == "crosscheck"]
        overlap = pairs[(pairs["city"] == city) & (pairs["price_type"] == price_type)]
        rows.append({
            "city": city, "price_type": price_type,
            "primary": "yes" if "primary" in roles else "no",
            "crosscheck": ("no" if crosscheck.empty else
                           "yes" if crosscheck["is_published"].all() else "yes (not published)"),
            "overlapping quarters": len(overlap),
            "flagged": int(overlap["flagged"].sum()),
            "largest gap": ("-" if overlap.empty else
                            "not shown (unpublished)" if not overlap["is_published_crosscheck"].all() else
                            f"{overlap['gap'].abs().max():.1%}"),
        })
    return pd.DataFrame(rows)


def markdown_table(frame: pd.DataFrame) -> str:
    header = "| " + " | ".join(frame.columns) + " |"
    rule = "|" + "|".join("---" for _ in frame.columns) + "|"
    body = ["| " + " | ".join(str(value) for value in row) + " |" for row in frame.itertuples(index=False)]
    return "\n".join([header, rule, *body])


def spike_label(spike: dict) -> str:
    return f"{spike['series']} ({spike['provider']})"


def load_reviewed_spikes() -> pd.DataFrame:
    check(REVIEWED_SPIKES_FILE.exists(), "reviewed_spikes.csv: file missing")
    reviewed = pd.read_csv(REVIEWED_SPIKES_FILE, dtype={"date": "string", "series": "string", "decision": "string",
                                                         "note": "string"})
    check(list(reviewed.columns) == REVIEWED_COLUMNS, f"reviewed_spikes.csv: columns must be {REVIEWED_COLUMNS}")
    check(reviewed["decision"].isin(set(DECISION_FOR_ACTION.values())).all(),
          "reviewed_spikes.csv: decision must be 'dropped' or 'kept'")
    check(reviewed["note"].fillna("").str.strip().ne("").all(), "reviewed_spikes.csv: every row needs a note")
    check(not reviewed.duplicated(["date", "series"]).any(), "reviewed_spikes.csv: duplicate date and series")
    pd.to_datetime(reviewed["date"], format="%Y-%m-%d")  # raises on a malformed date
    return reviewed


def is_reviewed(spike: dict, reviewed: pd.DataFrame) -> bool:
    """Reviewed = same day, series and source value, and the decision matches what the rule did."""
    match = reviewed[(reviewed["date"] == spike["date"]) & (reviewed["series"] == spike_label(spike))]
    if match.empty:
        return False
    row = match.iloc[0]
    return (abs(row["value"] / spike["value"] - 1) <= VALUE_TOLERANCE
            and row["decision"] == DECISION_FOR_ACTION[spike["action"]])


def load_reviewed_jumps() -> pd.DataFrame:
    check(REVIEWED_JUMPS_FILE.exists(), "reviewed_jumps.csv: file missing")
    reviewed = pd.read_csv(REVIEWED_JUMPS_FILE, dtype={c: "string" for c in REVIEWED_JUMP_COLUMNS if c != "value"})
    check(list(reviewed.columns) == REVIEWED_JUMP_COLUMNS, f"reviewed_jumps.csv: columns must be {REVIEWED_JUMP_COLUMNS}")
    check(reviewed["note"].fillna("").str.strip().ne("").all(), "reviewed_jumps.csv: every row needs a note")
    check(not reviewed.duplicated(["dataset", "series", "period"]).any(),
          "reviewed_jumps.csv: duplicate dataset, series and period")
    return reviewed


def jump_is_reviewed(jump: dict, reviewed: pd.DataFrame) -> bool:
    """Reviewed = same dataset, series, period and value (a revised value makes it new again)."""
    match = reviewed[(reviewed["dataset"] == jump["dataset"]) & (reviewed["series"] == jump["series"])
                     & (reviewed["period"] == jump["period"])]
    return not match.empty and abs(match.iloc[0]["value"] / jump["value"] - 1) <= VALUE_TOLERANCE


def jumps_section(jumps: list[dict]) -> list[str]:
    lines = ["## New period-on-period jumps (not yet reviewed)", "",
             "A change from one period to the next above the source's review threshold (20% for wages and minimum "
             "wages, 3% a month for inflation). Values are kept as published. Once checked, add each jump to "
             "`qa/reviewed_jumps.csv`.", ""]
    if not jumps:
        return lines + ["None."]
    table = pd.DataFrame({
        "dataset": [j["dataset"] for j in jumps], "series": [j["series"] for j in jumps],
        "from": [f"{j['previous_period']}: {j['previous']:,.2f}" for j in jumps],
        "to": [f"{j['period']}: {j['value']:,.2f}" for j in jumps],
        "change": [f"{j['change']:+.1%}" for j in jumps],
    })
    return lines + [markdown_table(table)]


def wage_crosscheck_section() -> tuple[str, list[str]]:
    """Summary line and section for the wage cross-check files written by the fetchers this run."""
    lines = ["## Wage cross-checks", ""]
    files = sorted(PROCESSED_DIR.glob("net_wage_*_crosscheck.csv"))
    if not files:
        return "none", lines + ["None."]
    summaries, flagged_tables = [], []
    for path in files:
        country = path.stem.removeprefix("net_wage_").removesuffix("_crosscheck")
        frame = pd.read_csv(path, dtype={"period": "string"})
        if frame.empty or not refreshed_this_run(path.name):
            summaries.append(f"{country}: not checked this run")
            continue
        flagged = frame[frame["flagged"]]
        summaries.append(f"{country}: {len(frame)} months compared, {len(flagged)} flagged")
        if not flagged.empty:
            flagged_tables.append(markdown_table(pd.DataFrame({
                "country": country, "period": flagged["period"], "table": flagged["table"],
                "currency": flagged["currency"], "cross-check": flagged["pxweb_net_wage"],
                "published": flagged["published_net_wage"], "gap": flagged["gap"].map("{:+.2%}".format)})))
    return "; ".join(summaries), lines + [f"- {s}" for s in summaries] + [""] + (flagged_tables or ["Flagged: none."])


def net_validation_section() -> tuple[str, list[str]]:
    """Gross-to-net validation (gross_to_net.py): calculated vs official net; every comparison, warnings in bold."""
    lines = ["## Gross-to-net validation", "",
             "Net calculated from official gross with `data/curated/tax_parameters.csv`, against the official net "
             "(average wage: annual average of the months; minimum wage: the legally set net). Gap = calculated / "
             "official - 1; above 2% is a warning, above 5% stops the run. Countries without an official net average "
             "(BG, RO, EL) are checked against Eurostat's tax-benefit model net at 100% of the average wage.", ""]
    path = PROCESSED_DIR / "net_validation.csv"
    if not path.exists():
        return "not run", lines + ["Not run."]
    frame = pd.read_csv(path, dtype={"period": "string"}, keep_default_na=False)
    if not refreshed_this_run(path.name):
        return "not run this run", lines + ["Not run this run."]
    compared = frame[frame["status"] == "compared"].copy()
    compared["gap"] = compared["gap"].astype(float)
    warnings = compared[compared["flag"].isin(["warn", "stop"])]
    info = compared[compared["flag"] == "info"]
    pending = frame[frame["status"] == "pending"]
    summary = f"{len(compared)} compared, {len(warnings)} above 2%, {len(pending)} pending"
    groups = []
    for (code, check_), group in compared.groupby(["country_code", "check"], sort=True):
        worst = group.loc[group["gap"].abs().idxmax()]
        groups.append({"country": code, "check": check_, "periods": f"{group['period'].min()} to {group['period'].max()}",
                       "compared": len(group), "largest gap": f"{worst['gap']:+.2%} ({worst['period']})",
                       "above 2%": int(group["flag"].isin(["warn", "stop"]).sum()) or
                                   (f"{int((group['flag'] == 'info').sum())} (info only)" if (group["flag"] == "info").any() else 0)})
    for (code, check_), group in pending.groupby(["country_code", "check"], sort=True):
        groups.append({"country": code, "check": check_, "periods": f"{group['period'].min()} to {group['period'].max()}",
                       "compared": 0, "largest gap": f"pending ({len(group)}): {group['note'].iloc[0]}", "above 2%": 0})
    for row in frame[frame["status"] == "not compared"].itertuples():
        groups.append({"country": row.country_code, "check": row.check, "periods": "", "compared": 0,
                       "largest gap": f"not compared: {row.note}", "above 2%": 0})
    lines += [markdown_table(pd.DataFrame(groups)), ""]
    if warnings.empty:
        lines.append("Above 2%: none.")
    else:
        lines.append(markdown_table(pd.DataFrame({
            "country": warnings["country_code"], "check": warnings["check"], "period": warnings["period"],
            "calculated": warnings["calculated_net"], "official": warnings["official_net"],
            "currency": warnings["currency"], "gap": warnings["gap"].map("{:+.2%}".format)})))
    for (code, check_), group in info.groupby(["country_code", "check"], sort=True):
        lines += ["", f"{code} {check_}: {len(group)} periods above 2%, for information only ({group['note'].iloc[0]})."]
    return summary, lines


def load_reviewed_windows() -> pd.DataFrame:
    check(REVIEWED_WINDOWS_FILE.exists(), "reviewed_index_windows.csv: file missing")
    reviewed = pd.read_csv(REVIEWED_WINDOWS_FILE, dtype={"city": "string", "years": "string", "note": "string"})
    check(list(reviewed.columns) == REVIEWED_WINDOW_COLUMNS,
          f"reviewed_index_windows.csv: columns must be {REVIEWED_WINDOW_COLUMNS}")
    check(reviewed["note"].fillna("").str.strip().ne("").all(), "reviewed_index_windows.csv: every row needs a note")
    check(not reviewed.duplicated(["city", "years"]).any(), "reviewed_index_windows.csv: duplicate city and years")
    return reviewed


def window_is_reviewed(city: str, years: str, difference_points: float, reviewed: pd.DataFrame) -> bool:
    match = reviewed[(reviewed["city"] == city) & (reviewed["years"] == years)]
    return not match.empty and abs(match.iloc[0]["difference"] - difference_points) < WINDOW_TOLERANCE_POINTS


def index_windows(city: str, levels: pd.DataFrame, index: pd.DataFrame, series_key: str,
                  reviewed: pd.DataFrame) -> pd.DataFrame:
    """Rolling-window changes of an annual level against an index: one row per window, flagged and reviewed."""
    years = levels[levels["period_type"] == "year"].assign(year=lambda f: f["period"].astype(int))
    level = years.set_index("year")["eur_per_m2"]
    index = index[index["series_key"] == series_key].assign(year=lambda f: f["period"].str[:4].astype(int))
    counts = index.groupby("year")["index_value"].size()
    index_avg = index.groupby("year")["index_value"].mean()[counts == 4]
    common = sorted(set(level.index) & set(index_avg.index))
    back = INDEX_WINDOW_YEARS
    rows = [{"years": f"{y - back}-{y}", "level change": level[y] / level[y - back] - 1,
             "index change": index_avg[y] / index_avg[y - back] - 1}
            for y in common if y - back in common]
    frame = pd.DataFrame(rows)
    frame["difference"] = frame["index change"] - frame["level change"]
    frame["flagged"] = frame["difference"].abs() > INDEX_THRESHOLD
    frame["reviewed"] = [flag and window_is_reviewed(city, years, diff * 100, reviewed)
                         for flag, years, diff in zip(frame["flagged"], frame["years"], frame["difference"])]
    return frame


def index_crosscheck_section() -> tuple[str, list[str]]:
    """Rolling multi-year change of each measured level against the index that does not feed it."""
    reviewed = load_reviewed_windows()
    lines = ["## Index cross-checks", "",
             f"Cumulative change over rolling {INDEX_WINDOW_YEARS} years of the published level against an index that "
             f"does not feed it; flagged when the two changes differ by more than {INDEX_THRESHOLD:.0%} points. "
             "Annual averages, complete years only.", ""]
    summaries, tables = [], []
    for city, (level_file, series_key) in INDEX_CROSSCHECKS.items():
        level_path, index_path = PROCESSED_DIR / level_file, PROCESSED_DIR / "apartment_index.csv"
        if not level_path.exists() or not index_path.exists():
            summaries.append(f"{city}: inputs missing")
            continue
        levels = pd.read_csv(level_path, dtype={"period": "string"})
        if not refreshed_this_run(level_path.name):
            summaries.append(f"{city}: not checked this run")
            continue
        frame = index_windows(city, levels, pd.read_csv(index_path, dtype={"period": "string"}), series_key, reviewed)
        back = INDEX_WINDOW_YEARS
        new = int((frame["flagged"] & ~frame["reviewed"]).sum())
        summaries.append(f"{city}: {len(frame)} {back}-year windows compared, {int(frame['flagged'].sum())} flagged "
                         f"({new} new, {int(frame['reviewed'].sum())} reviewed in `qa/reviewed_index_windows.csv`)")
        tables.append(f"**{city}**: {level_file} (annual) against index `{series_key}`")
        tables.append("")
        tables.append(markdown_table(pd.DataFrame({
            "years": frame["years"],
            "level change": frame["level change"].map("{:+.1%}".format),
            "index change": frame["index change"].map("{:+.1%}".format),
            "difference (points)": frame["difference"].map(lambda d: f"{d * 100:+.1f}"),
            "flagged": ["reviewed" if r else "yes" if f else "" for f, r in zip(frame["flagged"], frame["reviewed"])],
        })))
        tables.append("")
    return "; ".join(summaries) or "none configured", lines + [f"- {s}" for s in summaries] + [""] + tables


def spikes_section(spikes: list[dict] | None) -> list[str]:
    """New (unreviewed) spikes, in full; placed at the top of the report."""
    lines = ["## New daily spikes in gold and exchange rates (not yet reviewed)", "",
             "A day more than 3% away from both neighbouring days: dropped before averaging for exchange rates "
             "(treated as a publication error), flagged only for gold (real moves can be that large). "
             "Once checked, add each day to `qa/reviewed_spikes.csv`.", ""]
    if spikes is None:
        return lines + ["Not checked: the gold and exchange-rate fetch did not run today."]
    if not spikes:
        return lines + ["None."]
    table = pd.DataFrame({
        "series": [spike_label(s) for s in spikes],
        "action": [s["action"] for s in spikes],
        "date": [s["date"] for s in spikes],
        "value": [f"{s['value']:,.4f}" for s in spikes],
        "previous day": [f"{s['previous_date']}: {s['previous']:,.4f}" for s in spikes],
        "next day": [f"{s['next_date']}: {s['next']:,.4f}" for s in spikes],
        "unit": ["EUR per troy oz" if s["unit"] == "eur_per_troy_oz" else f"{s['series']} per EUR" for s in spikes],
    })
    return lines + [markdown_table(table)]


def spike_summary(spikes: list[dict] | None, new: list[dict] | None) -> str:
    if spikes is None:
        return "not checked"
    old = [s for s in spikes if s not in new]
    counts = lambda group: (f"{sum(s['action'] == 'dropped' for s in group)} dropped, "
                            f"{sum(s['action'] == 'flagged' for s in group)} flagged")
    return f"{len(new)} new ({counts(new)}); {len(old)} reviewed ({counts(old)}, see `qa/reviewed_spikes.csv`)"


def latest_report(before: Path) -> Path | None:
    """The newest earlier qa/crosscheck_<date>.md, so a run with nothing new adds no dated copy of the same report."""
    earlier = sorted(path for path in before.parent.glob("crosscheck_*.md") if path.name < before.name)
    return earlier[-1] if earlier else None


def report(prices: pd.DataFrame, pairs: pd.DataFrame, date: str, failures: list[dict],
           spikes: list[dict] | None, reviewed: pd.DataFrame, jumps: list[dict], reviewed_jumps: pd.DataFrame,
           warnings: list[str]) -> str:
    flagged = pairs[pairs["flagged"]]
    new_spikes = None if spikes is None else [s for s in spikes if not is_reviewed(s, reviewed)]
    new_jumps = [j for j in jumps if not jump_is_reviewed(j, reviewed_jumps)]
    wage_summary, wage_section = wage_crosscheck_section()
    index_summary, index_section = index_crosscheck_section()
    net_summary, net_section = net_validation_section()
    lines = [
        f"# Cross-check report, {date}",
        "",
        f"Primary vs cross-check source per city, price type and quarter. Gap = crosscheck / primary - 1; "
        f"flagged when the absolute gap is above {THRESHOLD:.0%}. Built from `data/processed/apartment_prices.csv`; "
        "for unpublished sources (reuse terms unclear) only flagged / not flagged is shown.",
        "",
        f"- Quarters compared: {len(pairs)}",
        f"- Flagged: {len(flagged)}, of which {int(flagged['basis_difference'].sum())} a reviewed difference of basis "
        f"(does not lower confidence: {'; '.join(BASIS_DIFFERENCES.values()) or 'none'})",
        f"- Cross-check sources failed this run: {len(failures)}",
        f"- Daily spikes: {spike_summary(spikes, new_spikes)}",
        f"- Wage cross-checks: {wage_summary}",
        f"- Index cross-checks: {index_summary}",
        f"- Gross-to-net validation: {net_summary}",
        f"- Period jumps: {len(new_jumps)} new; {len(jumps) - len(new_jumps)} reviewed (see `qa/reviewed_jumps.csv`)",
        "",
        *spikes_section(new_spikes),
        "",
        *jumps_section(new_jumps),
        "",
        *wage_section,
        "",
        *index_section,
        "",
        *net_section,
        "",
        "## Warnings",
        "",
        *([f"- **{note['source']}** failed and was skipped this run; published data is unaffected. {note['message']}"
           for note in failures] + [f"- {warning}" for warning in warnings] or ["None."]),
        "",
        "## Price lines",
        "",
        markdown_table(line_summary(prices, pairs)),
        "",
        "## Flagged quarters",
        "",
    ]
    if flagged.empty:
        lines.append("None." if len(pairs) else "None: no line has both a primary and a cross-check source yet.")
    else:
        shown = pd.DataFrame({
            "city": flagged["city"], "price_type": flagged["price_type"], "period": flagged["period"],
            "primary EUR/m2": flagged["eur_per_m2_primary"].map("{:,.0f}".format),
            "crosscheck EUR/m2": [f"{value:,.0f}" if shown else "not published" for value, shown in
                                  zip(flagged["eur_per_m2_crosscheck"], flagged["is_published_crosscheck"])],
            "gap": [f"{gap:+.1%}" if shown else "flagged" for gap, shown in
                    zip(flagged["gap"], flagged["is_published_crosscheck"])],
            "estimated (primary / crosscheck)": [f"{p} / {c}" for p, c in
                                                 zip(flagged["is_estimated_primary"], flagged["is_estimated_crosscheck"])],
            "basis difference": flagged["basis_difference"].map({True: "reviewed", False: ""}),
        })
        lines.append(markdown_table(shown))
    return "\n".join(lines) + "\n"


def main() -> int:
    setup_logging()
    try:
        path = PROCESSED_DIR / "apartment_prices.csv"
        check(path.exists(), "missing apartment_prices.csv: run build.py first")
        frames = [pd.read_csv(path, dtype={"period": "string"}).assign(is_published=True)]
        unpublished = UNPUBLISHED_DIR / "apartment_prices_unpublished.csv"
        if unpublished.exists():
            frames.append(pd.read_csv(unpublished, dtype={"period": "string"}).assign(is_published=False))
        prices = pd.concat(frames, ignore_index=True)
        check({"price_type", "source_role"} <= set(prices.columns),
              "apartment_prices.csv has no price_type/source_role columns: rerun build.py")
    except CheckFailed as failure:
        log.error("Cross-check failed: %s", failure)
        return 1

    warnings = []
    try:
        reviewed = load_reviewed_spikes()
    except (CheckFailed, ValueError, pd.errors.ParserError) as problem:
        # A curated QA file must not block publishing: warn and treat every spike as unreviewed.
        log.warning("qa/reviewed_spikes.csv ignored this run: %s", problem)
        warnings.append(f"**qa/reviewed_spikes.csv** could not be used ({problem}); every spike is listed as new.")
        reviewed = pd.DataFrame(columns=REVIEWED_COLUMNS)
    try:
        reviewed_jumps = load_reviewed_jumps()
    except (CheckFailed, ValueError, pd.errors.ParserError) as problem:
        log.warning("qa/reviewed_jumps.csv ignored this run: %s", problem)
        warnings.append(f"**qa/reviewed_jumps.csv** could not be used ({problem}); every jump is listed as new.")
        reviewed_jumps = pd.DataFrame(columns=REVIEWED_JUMP_COLUMNS)

    pairs = compare(prices)
    date = run_date()
    target = ROOT / "qa" / f"crosscheck_{date}.md"
    target.parent.mkdir(exist_ok=True)
    failures = soft_failures()
    for note in failures:
        log.warning("Cross-check source %s failed this run: %s", note["source"], note["message"])
    text = (report(prices, pairs, date, failures, daily_spikes(), reviewed, period_jumps(), reviewed_jumps, warnings)
            + "\n" + "\n".join(all_data_section(prices)))
    previous = latest_report(before=target)
    if previous is not None and previous.read_text(encoding="utf-8").replace(previous.stem[-10:], date) == text:
        log.info("Cross-check unchanged since %s: no new report written", previous.relative_to(ROOT))
        return 0
    target.write_text(text, encoding="utf-8", newline="\n")
    log.info("Compared %d quarters, %d flagged above %.0f%%; wrote %s", len(pairs), int(pairs["flagged"].sum()),
             THRESHOLD * 100, target.relative_to(ROOT))
    return 0


if __name__ == "__main__":
    sys.exit(main())
