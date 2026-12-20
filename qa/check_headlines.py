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

New rows (2026-12-20), recomputed from their inputs and compared with the processed files (source "new rows"):
  All-data points    each recorded point = the Deloitte figure as published (apartment_points_deloitte.csv)
  Athens anchor      every quarter = 4,098 x BoG index / average BoG index of 2024 (apartment_index.csv, EUR)
  Zagreb MPGI        EUR = HRK median / average of the year's monthly HRK rates (2019-2021), euros as published after
  Tirana net wage    month by month from INSTAT gross: 11.2% contributions, allowance 50,000 / 35,000 / 30,000 by
                     gross, 13% to 170,000 then 23% on gross less allowance; EUR at the month's rate; annual mean,
                     the latest year as its last 12 months
  Tirana net minimum Eurostat gross EUR x net/gross of the national-currency gross, average of the half-years
  All-data rating    Medium if the Official headline level (annual average) is within 10% in every year compared
                     and the latest point is no older than the year before the run year, otherwise Low

Usage:
  python qa/check_headlines.py                 recompute on the working tree's data/processed
  python qa/check_headlines.py --ref 8a2eac0   recompute on data/processed as committed at that ref
  python qa/check_headlines.py --all           also list every value that matches
  python qa/check_headlines.py --dax qa/dax_result.tsv
      compare with an EVALUATE of powerbi/dax/measures.dax, copied from DAX query view and pasted as a
      tab-separated file (header row included). The header says which one it is: the first (one row per city
      for the smoke-test year, DimDate[Year] = 2025) or the third (latest values per city).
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


def smoke_test_year() -> int:
    """The year the first smoke-test EVALUATE filters on (TREATAS ( { 2025 }, DimDate[Year] ))."""
    dax = (ROOT / "powerbi" / "dax" / "measures.dax").read_text(encoding="utf-8")
    match = re.search(r"TREATAS \( \{ (\d{4}) \}, DimDate\[Year\] \)", dax)
    if match is None:
        raise SystemExit("measures.dax: the smoke-test EVALUATE with TREATAS ( { <year> }, DimDate[Year] ) not found")
    return int(match[1])


def recompute_year(year: int, ref: str | None) -> dict[str, dict]:
    """Every city's values for one calendar year, as the first smoke-test EVALUATE shows them (DimDate[Year] = year).

    Year measures average the year's quarters: EUR levels over the headline line's available quarters (Sarajevo: its
    annual average), gold over the months of those quarters, price in gold and in salaries per quarter then averaged
    (salaries: quarters whose year has a wage). Wages, minimum wages and inflation are the year's own row.
    Labels, status, data-as-of and confidence ignore the year.
    """
    prices = read("apartment_prices.csv", ref)
    gold = read("gold.csv", ref)
    salaries, minimum = read("salaries_annual.csv", ref), read("minimum_wage_annual.csv", ref)
    inflation, coverage = read("inflation_annual.csv", ref), read("coverage.csv", ref)
    confidence = read("city_confidence.csv", ref)
    for column in ("period_start", "period_end"):
        prices[column] = pd.to_datetime(prices[column])
    monthly = gold[gold["period_type"] == "month"].copy()
    monthly["period_start"] = pd.to_datetime(monthly["period_start"])
    gold_quarter = monthly.groupby(monthly["period_start"].dt.to_period("Q").dt.start_time)["eur_per_kg"].mean()
    gold_year = monthly.groupby(monthly["period_start"].dt.year)["eur_per_kg"].mean()

    def value(table: pd.DataFrame, city: str, column: str, status_column: str, y: int):
        row = table[(table["city"] == city) & (table["year"] == y) & (table[status_column] == "available")]
        return float(row[column].iloc[0]) if len(row) else None

    out = {}
    for city in CITIES:
        line = prices[(prices["city"] == city) & (prices["is_headline"].astype(str).str.lower() == "true")]
        in_year = line[line["period_start"].dt.year == year]
        indexed = in_year[in_year["index_value"].notna()]
        row: dict = {}
        available = in_year[in_year["status"] == "available"]
        if len(available):
            annual = set(available["display_basis"]) == {"annual average"}
            per_m2 = available["eur_per_m2_year_avg" if annual else "eur_per_m2"].mean()
            cost = per_m2 * 70
            row["€ per m²"] = per_m2
            row["Kg of gold per 70 m²"] = cost / gold_quarter[available["period_start"].unique()].mean()
            wage = value(salaries, city, "net_wage_eur", "status", year)
            low = value(minimum, city, "net_eur", "net_status", year)
            row["Months of average net salary"] = cost / wage if wage else None
            row["Months of minimum net salary"] = cost / low if low else None
        if len(indexed):
            row["Index since 2010"] = indexed["index_value"].mean()
        if len(line) and line["index_base_year"].notna().any():
            base = int(line["index_base_year"].dropna().iloc[0])
            index_base = line.loc[line["period_start"].dt.year == base, "index_value"].mean()
            row["Gold base"] = f"{base} average = 100"
            if len(indexed):
                row["Price in gold"] = ((indexed["index_value"] / index_base)
                                        / (indexed["period_start"].map(gold_quarter) / gold_year[base]) * 100).mean()
            wage_years = salaries.loc[(salaries["city"] == city) & (salaries["status"] == "available"), "year"]
            if len(wage_years):
                salary_base = max(base, int(wage_years.min()))
                row["Salary base"] = f"{salary_base} average = 100"
                base_wage = value(salaries, city, "net_wage_eur", "status", salary_base)
                salary_index_base = line.loc[line["period_start"].dt.year == salary_base, "index_value"].mean()
                ratios = []
                for q in indexed.itertuples():
                    wage = value(salaries, city, "net_wage_eur", "status", q.period_start.year)
                    if wage and q.period_start.year >= salary_base:
                        ratios.append((q.index_value / salary_index_base) / (wage / base_wage) * 100)
                if ratios and base_wage:
                    row["Price in salaries"] = sum(ratios) / len(ratios)
        row["Cumulative inflation since 2010"] = value(inflation, city, "cumulative_since_2010", "cumulative_status", year)
        price = coverage[(coverage["city"] == city) & (coverage["measure"] == "price")]
        status, note = (price["status"].iloc[0], price["note"].iloc[0]) if len(price) else (None, None)
        line_note = line["note"].dropna().iloc[0] if line["note"].notna().any() else ""
        row["Price status"] = {"index only": f"Index only: {line_note}", "under review": "Under review",
                               "pending": "Pending", "not available": f"Not available: {note}"}.get(status)
        row["Data as of"] = line["period_end"].max().date() if len(line) else None
        ratings = confidence[confidence["city"] == city].set_index("measure")["confidence"].dropna()
        measure = ("price index since 2010" if "price in gold, 2010 = 100" not in ratings
                   and "price index since 2010" in ratings else "price in gold, 2010 = 100")
        row["Confidence"] = ratings.get(measure)
        out[city] = row
    return out


# DAX export columns of the third EVALUATE (latest values) -> recompute() key and tolerance
LATEST_COLUMNS = {"Price in gold (latest)": ("price_in_gold", 0.05), "Price in salaries (latest)": ("price_in_salaries", 0.05),
                  "Index (latest)": ("index_latest", 0.05), "€ per m² (latest)": ("eur_per_m2", 0.5),
                  "Kg of gold (latest)": ("kg_gold", 0.005), "Months avg (latest)": ("months_avg", 0.05),
                  "Months min (latest)": ("months_min", 0.05), "Rank in gold": ("rank_price_in_gold", 0),
                  "Rank in salaries": ("rank_price_in_salaries", 0)}
YEAR_COLUMNS = ["€ per m²", "Kg of gold per 70 m²", "Months of average net salary", "Months of minimum net salary",
                "Index since 2010", "Price in gold", "Price in salaries", "Gold base", "Salary base",
                "Cumulative inflation since 2010", "Price status", "Data as of", "Confidence"]


def read_dax_export(path: Path) -> pd.DataFrame:
    """A result copied from DAX query view: tab-separated, header row, names like DimCity[city] or [€ per m²],
    blanks as empty cells, dates as 'Tue, 30 Jun 2026 00:00:00'. Everything is kept as text."""
    export = pd.read_csv(path, sep="\t", dtype=str, keep_default_na=False, encoding="utf-8-sig")
    export.columns = [re.sub(r"^[^\[]*\[(.*)\]$", r"\1", c.strip()) for c in export.columns]
    return export


def same(dax_text: str, ours) -> bool:
    """Blank equals None; dates compare as dates, numbers within 1e-9 relative (the export has full precision)."""
    dax_text = dax_text.strip()
    if dax_text == "" or ours is None or (isinstance(ours, float) and pd.isna(ours)):
        return dax_text == "" and (ours is None or (isinstance(ours, float) and pd.isna(ours)))
    if hasattr(ours, "year"):
        return pd.to_datetime(dax_text, format="%a, %d %b %Y %H:%M:%S").date() == ours
    if isinstance(ours, str):
        return dax_text == ours
    try:
        number = float(dax_text)
    except ValueError:
        return False
    return abs(number - float(ours)) <= 1e-9 * max(1.0, abs(float(ours)))


def compare_dax(path: Path, ref: str | None) -> list[dict]:
    """Compare a pasted EVALUATE result; the header tells which EVALUATE it is (and so its filter context)."""
    export = read_dax_export(path)
    if "city" not in export.columns:
        raise SystemExit(f"{path}: no DimCity[city] column in the header ({list(export.columns)}). "
                         "Copy the whole result table from DAX query view, header row included.")
    year_columns = [c for c in YEAR_COLUMNS if c in export.columns]
    latest_columns = [c for c in LATEST_COLUMNS if c in export.columns]
    if year_columns:
        year = smoke_test_year()
        print(f"{path.name}: first smoke-test EVALUATE (filter DimDate[Year] = {year}); "
              f"{len(year_columns)} columns compared with pandas values for {year}.\n")
        values = recompute_year(year, ref)
        get = lambda city, column: values.get(city, {}).get(column)  # noqa: E731
        compared = year_columns
    elif latest_columns:
        print(f"{path.name}: third smoke-test EVALUATE (latest quarter per city, no date filter); "
              f"{len(latest_columns)} columns compared.\n")
        result = recompute(ref)
        get = lambda city, column: result["cities"].get(city, {}).get(LATEST_COLUMNS[column][0])  # noqa: E731
        compared = latest_columns
    else:
        raise SystemExit(f"{path}: none of the columns can be compared ({list(export.columns)[1:]}). "
                         "Paste the first or third EVALUATE of powerbi/dax/measures.dax.")
    rows = []
    for _, line in export.iterrows():
        for column in compared:
            ours = get(line["city"], column)
            if column in LATEST_COLUMNS:  # latest values: rounded tolerance, as before
                tolerance = LATEST_COLUMNS[column][1]
                dax_text = line[column].strip()
                match = (dax_text == "" and ours is None) or (
                    ours is not None and dax_text != "" and abs(float(dax_text) - ours) <= tolerance)
            else:
                match = same(line[column], ours)
            rows.append({"source": path.name, "city": line["city"], "metric": column,
                         "expected": line[column] or "blank",
                         "recomputed": "blank" if ours is None else (round(ours, 6) if isinstance(ours, float) else ours),
                         "match": match})
    return rows


def albania_net(gross: float) -> float:
    """Law 29/2023 as written (arts. 22, 24, 69(2)), independent of gross_to_net.py."""
    allowance = 50_000 if gross <= 50_000 else 35_000 if gross <= 60_000 else 30_000
    taxable = max(gross - allowance, 0)
    tax = 0.13 * min(taxable, 170_000) + 0.23 * max(taxable - 170_000, 0)
    return gross - 0.112 * gross - tax


def new_rows(ref: str | None) -> list[dict]:
    rows = []

    def add(city: str, metric: str, expected, ours, places: int = 2) -> None:
        rows.append({"source": "new rows", "city": city, "metric": metric, "expected": f"{expected:,.{places}f}",
                     "recomputed": f"{ours:,.{places}f}",
                     "match": abs(float(expected) - float(ours)) <= 0.5 * 10 ** -places + 1e-9})

    prices = read("apartment_prices.csv", ref)
    prices["year"] = prices["period"].str[:4]
    points = read("apartment_points_deloitte.csv", ref)
    points["period"] = points["period"].astype(str)
    all_data = prices[prices["tier"] == "all_data"]
    for (city, year), group in all_data[all_data["method"].str.startswith("recorded point")].groupby(["city", "year"]):
        published = points[(points["city"] == city) & (points["period"] == year)]["eur_per_m2"]
        add(city, f"All data {year}, € per m² (as published)", group["eur_per_m2"].iloc[0], published.iloc[0], 0)

    index = read("apartment_index.csv", ref)
    bog = index[index["series_key"] == "Q.GR.3.8.0.0.1.0"].set_index("period")["index_value"]
    anchor = points[(points["city"] == "Athens") & (points["period"] == "2024")]["eur_per_m2"].iloc[0]
    base = bog[[p for p in bog.index if p.startswith("2024")]].mean()
    athens = all_data[all_data["method"].isin(["anchor + index", "anchor"]) & (all_data["city"] == "Athens")]
    gaps = [abs(r.eur_per_m2 - anchor * bog[r.period] / base) for r in athens.itertuples()]
    latest = athens.iloc[-1]
    add("Athens", f"All-data anchor, {latest['period']} € per m²", latest["eur_per_m2"],
        anchor * bog[latest["period"]] / base)
    add("Athens", f"All-data anchor, largest gap over {len(gaps)} quarters", 0, max(gaps))

    fx = read("fx.csv", ref)
    monthly = fx[fx["period_type"] == "month"].assign(month=lambda f: f["period_start"].str[:7])
    mpgi = read("apartment_level_zagreb_mpgi.csv", ref)
    cross = prices[(prices["city"] == "Zagreb") & (prices["source_role"] == "crosscheck")]
    for row in mpgi.itertuples():
        year = str(row.period)
        if pd.notna(row.hrk_per_m2):
            rate = monthly[(monthly["currency"] == "HRK") & monthly["month"].str.startswith(year)]["units_per_eur"]
            ours = row.hrk_per_m2 / rate.mean()
        else:
            ours = row.eur_per_m2
        add("Zagreb", f"MPGI {year}, € per m²", cross[cross["year"] == year]["eur_per_m2"].iloc[0], ours)

    gross = read("gross_wage_albania.csv", ref)
    all_rates = monthly[monthly["currency"] == "ALL"].set_index("month")["units_per_eur"]
    months = []
    for row in gross.itertuples():
        for month in pd.period_range(row.period_start, row.period_end, freq="M"):
            if month >= pd.Period("2023-06", freq="M"):
                months.append((month, albania_net(row.gross_wage) / all_rates[str(month)]))
    net = pd.Series(dict(months)).sort_index()
    salaries = read("salaries_annual.csv", ref)
    tirana = salaries[(salaries["city"] == "Tirana") & (salaries["status"] == "available")]
    for row in tirana.itertuples():
        year_months = net[[m.year == row.year for m in net.index]]
        span = year_months if len(year_months) == 12 else net.tail(12)
        add("Tirana", f"net wage {row.year} ({row.basis}), €", row.net_wage_eur, span.mean())

    nac = read("minimum_wage_eurostat_nac.csv", ref)
    eur = read("minimum_wage_eurostat.csv", ref)
    halves = nac[nac["country_code"] == "AL"].merge(eur[eur["country_code"] == "AL"][["period", "eur_per_month_gross"]],
                                                   on="period")
    halves["net_eur"] = [e * albania_net(g) / g for e, g in zip(halves["eur_per_month_gross"], halves["nac_per_month_gross"])]
    minimum = read("minimum_wage_annual.csv", ref)
    for row in minimum[(minimum["city"] == "Tirana") & minimum["net_eur"].notna()].itertuples():
        own = halves[halves["period"].str.startswith(str(row.year))]
        add("Tirana", f"net minimum wage {row.year}, €", row.net_eur, own["net_eur"].mean())

    confidence = read("city_confidence.csv", ref)
    run_year = int(read("gold.csv", ref)["period_end"].max()[:4])  # the year of the latest gold week
    official = prices[(prices["tier"] == "official") & (prices["is_headline"].astype(str) == "True")
                      & prices["eur_per_m2"].notna()].groupby(["city", "year"])["eur_per_m2"].mean()
    for row in confidence[confidence["tier"] == "all_data"].itertuples():
        badge = row.measure.removeprefix("price level (all data, ").removesuffix(")")
        line = all_data[(all_data["city"] == row.city) & (all_data["price_badge"] == badge)]
        years = sorted(set(line["year"]))
        compared = [(y, points[(points["city"] == row.city) & (points["period"] == y)]["eur_per_m2"].iloc[0]
                     / official[(row.city, y)] - 1) for y in years if (row.city, y) in official.index]
        agrees = bool(compared) and all(abs(gap) <= 0.10 for _, gap in compared)
        ours = "Medium" if agrees and int(years[-1]) >= run_year - 1 else "Low"
        rows.append({"source": "new rows", "city": row.city, "metric": f"confidence, {row.measure}",
                     "expected": row.confidence, "recomputed": ours, "match": row.confidence == ours})
    return rows


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--ref", help="read data/processed as committed at this git ref")
    parser.add_argument("--dax", type=Path, help="TSV pasted from the first or third smoke-test EVALUATE (header row included)")
    parser.add_argument("--all", action="store_true", help="list every value, not only the mismatches")
    args = parser.parse_args()
    if args.dax:
        rows = compare_dax(args.dax, args.ref)
    else:
        result = recompute(args.ref)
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
        if args.ref is None or "tier" in read("apartment_prices.csv", args.ref):
            rows += new_rows(args.ref)

    if not rows:
        raise SystemExit("Nothing to compare: no values were read.")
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
