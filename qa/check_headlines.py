"""Recompute every number on dashboard pages A, A3, A4 and A5 from data/processed, and compare with the
expected values (page guides and the smoke-test comment in powerbi/dax/measures.dax) or a DAX export.

The recomputation uses pandas and the written definitions in docs/data-contract.md, not the DAX code:
  price in gold      per quarter (index / base-year index average) / (gold of the quarter / gold of the base year)
                     x 100; gold = average of the monthly eur_per_kg; base year = the price line's first year
  price in salaries  per quarter (index / base-year index average) / (net wage of the quarter's year / net wage of
                     the base year) x 100; base year = the later of the line's first year and the first wage year;
                     latest quarter = the latest index quarter whose year has a wage
  % change           ROUND(value, 0) - 100, rounding halves away from zero (DAX ROUND)
  EUR measures       latest quarter with status "available" on the headline line; Sarajevo uses the annual average
  months of salary   70 m2 cost / the net wage of the quarter's year; latest = latest EUR quarter whose year has one
  ranks              1 + number of cities with a lower value; ties share a rank

Usage:
  python qa/check_headlines.py                 recompute on the working tree's data/processed
  python qa/check_headlines.py --ref 8a2eac0   recompute on data/processed as committed at that ref
  python qa/check_headlines.py --all           also list every value that matches
  python qa/check_headlines.py --dax qa/dax_export.tsv
      compare with the third smoke-test EVALUATE in powerbi/dax/measures.dax, copied from DAX query view and
      pasted as a tab-separated file (header row included)
Exit code 1 when any value differs.
"""

from __future__ import annotations

import argparse
import io
import re
import subprocess
import sys
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CITIES = ["Skopje", "Belgrade", "Sofia", "Zagreb", "Ljubljana", "Bucharest", "Athens", "Tirana", "Sarajevo",
          "Podgorica", "Pristina"]
MINUS = "\u2212"


def read(name: str, ref: str | None) -> pd.DataFrame:
    path = f"data/processed/{name}"
    if ref is None:
        return pd.read_csv(ROOT / path)
    blob = subprocess.run(["git", "-C", str(ROOT), "show", f"{ref}:{path}"], capture_output=True, check=True).stdout
    return pd.read_csv(io.BytesIO(blob))


def dax_round(value: float, places: int = 0) -> float:
    return float(Decimal(str(value)).quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_UP))


def pct(value: float | None) -> str | None:
    """'-47%' style change from an index value, as the HTML measures show it."""
    if value is None:
        return None
    change = int(dax_round(value)) - 100
    return f"{MINUS if change < 0 else '+' if change > 0 else ''}{abs(change)}%"


def quarter_label(start: pd.Timestamp) -> str:
    return f"{start.year} Q{(start.month - 1) // 3 + 1}"


def recompute(ref: str | None) -> dict:
    prices = read("apartment_prices.csv", ref)
    gold = read("gold.csv", ref)
    salaries = read("salaries_annual.csv", ref)
    minimum = read("minimum_wage_annual.csv", ref)
    for frame, column in ((prices, "period_start"), (gold, "period_start"), (gold, "value_date")):
        frame[column] = pd.to_datetime(frame[column])

    monthly = gold[gold["period_type"] == "month"].copy()
    monthly["quarter"] = monthly["period_start"].dt.to_period("Q").dt.start_time
    gold_quarter = monthly.groupby("quarter")["eur_per_kg"].mean()
    gold_year = monthly.groupby(monthly["period_start"].dt.year)["eur_per_kg"].mean()
    weeks = gold[gold["period_type"] == "week"].sort_values("period_start")
    week = weeks.iloc[-1]
    result = {"gold": {"week_eur_per_kg": week["eur_per_kg"], "week_date": week["value_date"].date(),
                       "times_2010": week["eur_per_kg"] / gold_year[2010]}, "cities": {}}

    wages = salaries[salaries["status"] == "available"].set_index(["city", "year"])["net_wage_eur"]
    # Latest year averaged over the last 12 published months: page A marks its salary figure with "*".
    trailing = salaries.loc[salaries["basis"].eq("trailing_12m"), "year"] if "basis" in salaries else []
    result["gold"]["trailing_wage_year"] = int(trailing.max()) if len(trailing) else None
    minimums = minimum[minimum["net_status"] == "available"].set_index(["city", "year"])["net_eur"]
    headline = prices[prices["is_headline"].astype(str).str.lower() == "true"]

    for city in CITIES:
        line = headline[headline["city"] == city].sort_values("period_start")
        row = {"status": line["status"].iloc[-1] if len(line) else "no line"}
        indexed = line[line["index_value"].notna()]
        city_wages = wages[city] if city in wages.index.get_level_values(0) else pd.Series(dtype=float)
        city_minimums = minimums[city] if city in minimums.index.get_level_values(0) else pd.Series(dtype=float)
        if len(indexed):
            base = int(line["index_base_year"].dropna().iloc[0])
            index_base = indexed.loc[indexed["period_start"].dt.year == base, "index_value"].mean()
            latest = indexed.iloc[-1]
            in_gold = (latest["index_value"] / index_base) / (gold_quarter[latest["period_start"]] / gold_year[base]) * 100
            row.update(gold_base=base, index_base=base, index_latest=latest["index_value"],
                       index_quarter=quarter_label(latest["period_start"]), price_in_gold=in_gold)
            if len(city_wages):
                salary_base = max(base, int(city_wages.index.min()))
                salary_base_index = indexed.loc[indexed["period_start"].dt.year == salary_base, "index_value"].mean()
                usable = indexed[indexed["period_start"].dt.year <= city_wages.index.max()]
                if len(usable) and salary_base in city_wages.index:
                    q = usable.iloc[-1]
                    year = q["period_start"].year
                    row.update(salary_base=salary_base, salary_quarter=quarter_label(q["period_start"]),
                               price_in_salaries=(q["index_value"] / salary_base_index)
                               / (city_wages[year] / city_wages[salary_base]) * 100)
        levels = line[line["status"] == "available"]
        if len(levels):
            q = levels.iloc[-1]
            annual = q["display_basis"] == "annual average"
            per_m2 = q["eur_per_m2_year_avg"] if annual else q["eur_per_m2"]
            row.update(level_quarter=quarter_label(q["period_start"]), annual_average=annual, eur_per_m2=per_m2,
                       eur_70m2=per_m2 * 70, kg_gold=per_m2 * 70 / gold_quarter[q["period_start"]])
            for key, series in (("months_avg", city_wages), ("months_min", city_minimums)):
                if len(series):
                    usable = levels[levels["period_start"].dt.year <= series.index.max()]
                    if len(usable):
                        u = usable.iloc[-1]
                        value = u["eur_per_m2_year_avg"] if annual else u["eur_per_m2"]
                        row[key] = value * 70 / series[u["period_start"].year]
                        row[key + "_quarter"] = quarter_label(u["period_start"])
        result["cities"][city] = row

    for measure in ("price_in_gold", "price_in_salaries"):
        values = {c: r[measure] for c, r in result["cities"].items() if measure in r}
        for city, value in values.items():
            result["cities"][city]["rank_" + measure] = 1 + sum(v < value for v in values.values())

    from_2010 = [(abs(r["index_latest"] - 100), CITIES.index(c), c) for c, r in result["cities"].items()
                 if "index_latest" in r and r["index_base"] == 2010]
    top = sorted(from_2010, key=lambda t: (-t[0], t[1]))[0][2]
    result["largest"] = {"city": top, "change": pct(result["cities"][top]["index_latest"]),
                         "quarter": result["cities"][top]["index_quarter"], "cities": len(from_2010)}
    return result


def guide_tables() -> list[dict]:
    """Expected values from the page guides and the smoke-test comment, one dict per (city, metric)."""
    expected = []

    def add(source, city, metric, value):
        if value not in ("", None):
            expected.append({"source": source, "city": city, "metric": metric, "expected": value.strip()})

    dax = (ROOT / "powerbi/dax/measures.dax").read_text(encoding="utf-8")
    block = dax[dax.index("// Pages A3 and A4: latest values per city. Expected"):]
    for line in block.splitlines()[2:12]:
        parts = line.lstrip("/ ").split()
        if len(parts) < 9 or parts[0] == "city":
            continue
        city, gold, salaries, index, per_m2, kg, months_avg, months_min = parts[:8]
        ranks = parts[8] + parts[9] + parts[10] if len(parts) > 10 else parts[8]
        for metric, value in (("price in gold", gold), ("price in salaries", salaries), ("EUR index", index),
                              ("€ per m²", per_m2), ("kg of gold", kg), ("months avg", months_avg),
                              ("months min", months_min), ("ranks", ranks.replace("/", " / "))):
            add("measures.dax smoke test", city, metric, value if value != "-" else "–")

    a3 = (ROOT / "powerbi/page-a3.md").read_text(encoding="utf-8")
    for city, g, s, e, base in re.findall(r"^\| (\w+) \| ([^|]+) \| ([^|]+) \| ([^|]+) \| ([^|]*) \|$",
                                          a3[a3.index("## 6. Expected values"):], re.M):
        if city == "City":
            continue
        add("page-a3.md", city, "% in gold", g)
        add("page-a3.md", city, "% in salaries", s)
        add("page-a3.md", city, "% in EUR", e)
        add("page-a3.md", city, "base years", base)

    a4 = (ROOT / "powerbi/page-a4.md").read_text(encoding="utf-8")
    section = a4[a4.index("## 5. Expected values"):]
    scatter, four = section.split("**Four prices**")
    for city, g, s in re.findall(r"^\| (\w+)\*? \| (\d+) \| (\d+) \|", scatter, re.M):
        add("page-a4.md scatter", city, "price in gold, rounded", g)
        add("page-a4.md scatter", city, "price in salaries, rounded", s)
    for cells in re.findall(r"^\| (\w+) \| ([^|]*) \| ([^|]*) \| ([^|]*) \| ([^|]*) \| ([^|]*) \| ([^|]*) \|$", four, re.M):
        city = cells[0]
        if city == "City":
            continue
        for metric, value in zip(("€ per m² (period)", "70 m²", "kg of gold", "months avg", "months min",
                                  "ranks"), cells[1:]):
            add("page-a4.md four prices", city, metric, value)

    a = (ROOT / "powerbi/page-a.md").read_text(encoding="utf-8")
    section = a[a.index("## 6. Expected values"):]
    kpis = dict((k, (v, d)) for k, v, d in re.findall(r"^\| ([^|]+?) \| ([^|]+?) \| ([^|]+?) \|$", section, re.M))
    add("page-a.md", "–", "gold latest week", kpis["Gold, latest week"][0] + " · " + kpis["Gold, latest week"][1])
    add("page-a.md", "Skopje", "KPI in gold", kpis["Skopje, price in gold"][0] + " · " + kpis["Skopje, price in gold"][1])
    add("page-a.md", "Skopje", "KPI in salaries",
        kpis["Skopje, price in salaries"][0] + " · " + kpis["Skopje, price in salaries"][1])
    add("page-a.md", "–", "largest change", kpis["Largest price change since 2010"][0] + " · "
        + kpis["Largest price change since 2010"][1])
    ranking = re.search(r"Ranking \(price in gold, latest quarter\): (.*)\.", section)[1]
    add("page-a.md", "–", "ranking", ranking)

    a5 = re.search(r"a value of (\d+) means the apartment now costs (\d+)% less gold", dax)
    add("A5 how to read (example)", "Skopje", "price in gold, rounded", a5[1])
    add("A5 how to read (example)", "Skopje", "% less gold", a5[2])
    return expected


def shown(result: dict, city: str, metric: str) -> str:
    """The recomputed value, formatted as the guide writes it."""
    r = result["cities"].get(city, {})
    status = {"under review": "under review", "not available": "no source"}.get(r.get("status"), "")

    def num(key, places, prefix=""):
        if key not in r:
            return status or "–"
        return f"{prefix}{r[key]:,.{places}f}"

    note_q = lambda key: f" ({r[key]})" if r.get(key) and r[key] != r.get("level_quarter") else ""  # noqa: E731
    if metric == "price in gold":
        return num("price_in_gold", 1)
    if metric == "price in salaries":
        return num("price_in_salaries", 1)
    if metric == "EUR index":
        return num("index_latest", 1)
    if metric == "€ per m²":
        return num("eur_per_m2", 0)
    if metric == "kg of gold":
        return num("kg_gold", 2)
    if metric in ("months avg", "months min"):
        key = "months_avg" if metric == "months avg" else "months_min"
        if key not in r:
            return "–"
        return f"{r[key]:,.0f}"
    if metric == "ranks":
        if "rank_price_in_gold" not in r:
            return "–"
        return f"{r['rank_price_in_gold']} / {r.get('rank_price_in_salaries', '–')}"
    if metric in ("% in gold", "% in salaries", "% in EUR"):
        key = {"% in gold": "price_in_gold", "% in salaries": "price_in_salaries", "% in EUR": "index_latest"}[metric]
        if key not in r:
            return status or "–"
        text = pct(r[key])
        if key == "price_in_salaries" and r["salary_quarter"] != r["index_quarter"]:
            text += f" ({r['salary_quarter']})"
        return text
    if metric == "base years":
        if "gold_base" not in r:
            return ""
        years = [r["gold_base"], r.get("salary_base", r["gold_base"]), r["index_base"]]
        return str(years[0]) if len(set(years)) == 1 else " / ".join(map(str, years))
    if metric == "price in gold, rounded":
        return f"{dax_round(r['price_in_gold']):.0f}" if "price_in_gold" in r else "–"
    if metric == "price in salaries, rounded":
        return f"{dax_round(r['price_in_salaries']):.0f}" if "price_in_salaries" in r else "–"
    if metric == "% less gold":
        return f"{100 - int(dax_round(r['price_in_gold']))}"
    if metric == "€ per m² (period)":
        if "eur_per_m2" not in r:
            return "index only" if r.get("status") == "index only" else status
        period = f"{r['level_quarter'][:4]}, annual average" if r["annual_average"] else r["level_quarter"]
        return f"€{r['eur_per_m2']:,.0f} ({period})"
    if metric == "70 m²":
        return f"€{r['eur_70m2']:,.0f}" if "eur_70m2" in r else ""
    if metric == "kg of gold":
        return num("kg_gold", 2)
    raise KeyError(metric)


def shown_four(result: dict, city: str, metric: str) -> str:
    """Four-prices panel cells, which add the quarter where it differs from the level's quarter."""
    r = result["cities"].get(city, {})
    if "eur_per_m2" not in r:
        if metric == "ranks":
            return shown(result, city, "ranks") if "rank_price_in_gold" in r else "–"
        return ""
    if metric in ("months avg", "months min"):
        key = "months_avg" if metric == "months avg" else "months_min"
        if key not in r:
            return {"Sarajevo": "no national minimum wage"}.get(city, "pending")
        extra = f" ({r[key + '_quarter']})" if r[key + "_quarter"] != r["level_quarter"] else ""
        return f"{r[key]:,.0f}{extra}"
    return shown(result, city, metric)


def page_a(result: dict, metric: str) -> str:
    g, c = result["gold"], result["cities"]
    if metric == "gold latest week":
        return (f"€{g['week_eur_per_kg']:,.0f} / kg · {g['week_date'].day} {g['week_date']:%b %Y} close, "
                f"×{dax_round(g['times_2010'], 1):.1f} the 2010 average")
    if metric == "KPI in gold":
        return f"{pct(c['Skopje']['price_in_gold'])} · {c['Skopje']['index_quarter']} vs {c['Skopje']['gold_base']} average"
    if metric == "KPI in salaries":
        s = c["Skopje"]
        mark = "*" if s["salary_quarter"][:4] == str(g["trailing_wage_year"]) else ""
        return f"{pct(s['price_in_salaries'])} · {s['salary_quarter']}{mark} vs {s['salary_base']} average"
    if metric == "largest change":
        L = result["largest"]
        return f"{L['change']} {L['city']} · {L['quarter']} vs 2010 average, {L['cities']} cities"
    if metric == "ranking":
        ranked = sorted((r["price_in_gold"], city) for city, r in c.items() if "price_in_gold" in r)
        parts = [f"{city} {dax_round(v):.0f}" + (f" ({c[city]['gold_base']} average = 100)" if c[city]["gold_base"] != 2010 else "")
                 for v, city in ranked]
        parts += [f"{city} {'under review' if r['status'] == 'under review' else 'no source'}"
                  for city, r in c.items() if "price_in_gold" not in r]
        return ", ".join(parts)
    raise KeyError(metric)


def normalise(text: str) -> str:
    return re.sub(r"\s+", " ", str(text).replace("−", MINUS).replace("-", MINUS) if re.match(r"^-\d", str(text))
                  else str(text)).strip()


def compare_dax(result: dict, path: Path) -> list[dict]:
    """Compare with the third smoke-test EVALUATE, pasted from DAX query view as TSV."""
    export = pd.read_csv(path, sep="\t")
    export.columns = [re.sub(r"^.*\[(.*)\]$", r"\1", c) for c in export.columns]
    columns = {"Price in gold (latest)": ("price_in_gold", 0.05), "Price in salaries (latest)": ("price_in_salaries", 0.05),
               "Index (latest)": ("index_latest", 0.05), "€ per m² (latest)": ("eur_per_m2", 0.5),
               "Kg of gold (latest)": ("kg_gold", 0.005), "Months avg (latest)": ("months_avg", 0.05),
               "Months min (latest)": ("months_min", 0.05), "Rank in gold": ("rank_price_in_gold", 0),
               "Rank in salaries": ("rank_price_in_salaries", 0)}
    rows = []
    for _, line in export.iterrows():
        r = result["cities"].get(line["city"], {})
        for column, (key, tolerance) in columns.items():
            if column not in export.columns:
                continue
            dax_value = line[column]
            ours = r.get(key)
            same = (pd.isna(dax_value) and ours is None) or (
                ours is not None and not pd.isna(dax_value) and abs(float(dax_value) - ours) <= tolerance)
            rows.append({"source": path.name, "city": line["city"], "metric": column,
                         "expected": "blank" if pd.isna(dax_value) else dax_value,
                         "recomputed": "blank" if ours is None else round(ours, 3), "match": same})
    return rows


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--ref", help="read data/processed as committed at this git ref")
    parser.add_argument("--dax", type=Path, help="TSV pasted from the third smoke-test EVALUATE")
    parser.add_argument("--all", action="store_true", help="list every value, not only the mismatches")
    args = parser.parse_args()
    result = recompute(args.ref)

    if args.dax:
        rows = compare_dax(result, args.dax)
    else:
        rows = []
        for item in guide_tables():
            source, city, metric = item["source"], item["city"], item["metric"]
            if source == "page-a.md":
                ours = page_a(result, metric)
            elif source == "page-a4.md four prices":
                ours = shown_four(result, city, metric)
            else:
                ours = shown(result, city, metric)
            rows.append({**item, "recomputed": ours, "match": normalise(ours) == normalise(item["expected"])})

    table = pd.DataFrame(rows)
    mismatches = table[~table["match"]]
    print(f"Data: data/processed at {args.ref or 'working tree'}; {len(table)} values checked, "
          f"{len(table) - len(mismatches)} match, {len(mismatches)} differ.\n")
    print("Per source (match / checked):")
    for source, group in table.groupby("source", sort=False):
        print(f"  {source:28} {int(group['match'].sum()):3} / {len(group)}")
    if len(mismatches):
        print("\nMismatches (expected -> recomputed):")
        for _, row in mismatches.iterrows():
            print(f"  {row['source']} | {row['city']} | {row['metric']}: {row['expected']} -> {row['recomputed']}")
    if args.all:
        print("\nAll values:")
        for _, row in table.iterrows():
            print(f"  {'ok ' if row['match'] else 'DIFF'} {row['source']} | {row['city']} | {row['metric']}: "
                  f"{row['expected']} | {row['recomputed']}")
    return 1 if len(mismatches) else 0


if __name__ == "__main__":
    sys.exit(main())
