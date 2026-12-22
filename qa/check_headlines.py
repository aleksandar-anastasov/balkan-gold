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
  Athens anchor      every quarter = Deloitte figure of the anchor year (2025: 4,364) x BoG index / average BoG
                     index of that year (apartment_index.csv, EUR)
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
      compare with EVALUATE results of powerbi/dax/measures.dax, copied from DAX query view and pasted as a
      tab-separated file, each with its header row. Several results may follow one another (a blank line or the
      next header row separates them); each is detected from its header and compared on its own: the first
      (one row per city for the smoke-test year, DimDate[Year] = 2025), the third (latest values per city), or
      a v1.1 result (cities or groups with a Data tier column, joins).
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


def logical_columns() -> dict[str, list[str]]:
    """Columns Power BI types as Boolean, per processed file: the `type logical` columns of powerbi/m/*.pq."""
    found = {}
    for path in (ROOT / "powerbi" / "m").glob("*.pq"):
        text = path.read_text(encoding="utf-8")
        source = re.search(r'fnReadProcessedCsv\("([^"]+)"', text)
        if source:
            found[source[1]] = re.findall(r'\{"([^"]+)",\s*type logical\}', text)
    return found


LOGICAL_COLUMNS = logical_columns()


def as_boolean(column: pd.Series) -> pd.Series:
    """A flag column as Power BI loads it: TRUE, FALSE or blank (pandas' nullable boolean)."""
    words = column.astype("string").str.strip().str.lower()
    unknown = sorted(set(words.dropna()) - {"true", "false", ""})
    if unknown:
        raise ValueError(f"{column.name}: not a Boolean value: {unknown[:3]}")
    return words.map({"true": True, "false": False}).astype("boolean")


def is_true(column: pd.Series) -> pd.Series:
    """Rows where a flag is TRUE (); a blank flag is not, as in a DAX filter."""
    return column.fillna(False).astype(bool)


def read(name: str, ref: str | None) -> pd.DataFrame:
    path = f"data/processed/{name}"
    if ref is None:
        table = pd.read_csv(ROOT / path)
    else:
        blob = subprocess.run(["git", "-C", str(ROOT), "show", f"{ref}:{path}"], capture_output=True, check=True).stdout
        table = pd.read_csv(io.BytesIO(blob))
    for column in LOGICAL_COLUMNS.get(name, []):
        if column in table.columns:
            table[column] = as_boolean(table[column])
    return table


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
    headline = prices[is_true(prices["is_headline"])]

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
    for line in block.splitlines()[2:13]:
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

    # The A5 example quotes Skopje's change in gold twice: "−47% in gold means … costs 47% less gold".
    a5 = re.search(r"−(\d+)% in gold means a 70 m² apartment now costs (\d+)% less gold", dax)
    add("A5 how to read (example)", "Skopje", "% less gold", a5[1])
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
        raise ExportError("measures.dax: the smoke-test EVALUATE with TREATAS ( { <year> }, DimDate[Year] ) not found")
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
        line = prices[(prices["city"] == city) & is_true(prices["is_headline"])]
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


class ExportError(Exception):
    """A pasted DAX result that cannot be compared; the message says why."""


HEADER_CELL = re.compile(r"^(?:'[^']*'|[^\[\]']*)?\[([^\[\]]+)\]$")  # DimCity[city], 'Group'[Group], [Measure]


def header_name(cell: str) -> str:
    """Desktop's column header without its table and brackets: DimCity[city] -> city, [€ per m²] -> € per m²."""
    cell = cell.strip().lstrip("\ufeff").strip()
    match = HEADER_CELL.match(cell)
    return match.group(1).strip() if match else cell


def is_header_row(cells: list[str]) -> bool:
    filled = [c.strip().lstrip("\ufeff") for c in cells if c.strip()]
    return len(filled) >= 2 and all(HEADER_CELL.match(c) for c in filled)


def read_dax_blocks(path: Path) -> list[pd.DataFrame]:
    """Results copied from DAX query view, one or several pasted one after another: tab-separated, each with its
    own header row (Table[Column] or [Measure] names), separated by a blank line or simply by the next header row.
    Blanks are empty cells, dates 'Tue, 30 Jun 2026 00:00:00'. Everything is kept as text."""
    try:
        text = path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError) as error:
        raise ExportError(f"cannot read {path}: {error}") from None
    blocks, header, rows = [], None, []

    def close() -> None:
        if header is not None:
            blocks.append(pd.DataFrame(rows, columns=header, dtype=str) if rows else pd.DataFrame(columns=header))

    for number, line in enumerate(text.splitlines(), start=1):
        cells = line.rstrip("\r").split("\t")
        if not line.strip():
            close()
            header, rows = None, []
        elif is_header_row(cells):
            close()
            header, rows = [header_name(c) for c in cells], []
            if len(set(header)) != len(header):
                raise ExportError(f"line {number}: the header row repeats a column name")
        elif header is None:
            raise ExportError(f"line {number}: data before any header row. Copy each result with its header row.")
        else:
            if len(cells) > len(header):
                raise ExportError(f"line {number}: {len(cells)} cells but the header above has {len(header)}")
            rows.append([c.strip() for c in cells] + [""] * (len(header) - len(cells)))
    close()
    if not blocks:
        raise ExportError(f"{path}: no result found (no header row such as DimCity[city]).")
    return blocks


def same(dax_text: str, ours) -> bool:
    """Blank equals None (the Compare table's "—" is a blank too); dates compare as dates, numbers within 1e-9
    relative (the export has full precision)."""
    dax_text = dax_text.strip()
    if dax_text == "—":
        dax_text = ""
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


def compare_dax(path: Path, ref: str | None) -> tuple[list[dict], list[str]]:
    """Compare every result pasted in the file, block by block; the header tells which EVALUATE each one is (and so
    its filter context). A block that cannot be compared is reported, skipped and returned in the second list, so the
    run cannot pass with part of the file unchecked."""
    rows, skipped = [], []
    for number, export in enumerate(read_dax_blocks(path), start=1):
        label = f"{path.name} block {number}"
        try:
            rows += compare_block(export, label, ref)
        except ExportError as error:
            print(f"{label}: not compared: {error}\n")
            skipped.append(label)
    if not rows:
        raise ExportError(f"{path}: nothing could be compared (see the messages above).")
    return rows, skipped


def compare_block(export: pd.DataFrame, path_label: str, ref: str | None) -> list[dict]:
    path = Path(path_label)  # its .name is the label in the messages below
    v11 = v11_compare_dax(export, path, ref)
    if v11 is not None:
        return v11
    if "city" not in export.columns:
        raise ExportError(f"no DimCity[city] column in the header ({list(export.columns)}). "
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
        raise ExportError(f"none of the columns can be compared ({list(export.columns)[1:]}). "
                         "Paste the first or third EVALUATE of powerbi/dax/measures.dax.")
    rows = []
    for _, line in export.iterrows():
        for column in compared:
            ours = get(line["city"], column)
            if column in LATEST_COLUMNS:  # latest values: rounded tolerance, as before
                tolerance = LATEST_COLUMNS[column][1]
                dax_text = line[column].strip()
                try:
                    match = (dax_text == "" and ours is None) or (
                        ours is not None and dax_text != "" and abs(float(dax_text) - ours) <= tolerance)
                except ValueError:
                    match = False  # not a number where one is expected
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

    # All-data anchors (anchors.csv, tier all_data): each quarter = anchor x EUR-terms index / index of the anchor
    # quarters. Recomputed here from the raw index and monthly FX, independent of build.py.
    fx = read("fx.csv", ref)
    index = pd.concat([read("apartment_index.csv", ref), read("apartment_index_pristina.csv", ref)], ignore_index=True)
    currency = {"Q.MK.2.8.0.0.1.0": "MKD", "Q.GR.3.8.0.0.1.0": "EUR", "ASK.IPBN02.0": "EUR"}
    rates = fx[fx["period_type"] == "month"].assign(
        quarter=lambda f: pd.PeriodIndex(pd.to_datetime(f["period_start"]), freq="Q").astype(str).str.replace("Q", "-Q"))
    anchors = pd.read_csv(ROOT / "data/curated/anchors.csv", dtype=str, keep_default_na=False) if ref is None else \
        pd.read_csv(io.BytesIO(subprocess.run(["git", "-C", str(ROOT), "show", f"{ref}:data/curated/anchors.csv"],
                                              capture_output=True, check=True).stdout), dtype=str, keep_default_na=False)
    for anchor in anchors[anchors["tier"] == "all_data"].itertuples():
        line = all_data[(all_data["city"] == anchor.city) & all_data["method"].isin(["anchor + index", "anchor"])]
        key = line["index_series_key"].dropna().iloc[0]
        series = index[index["series_key"] == key].set_index("period")["index_value"]
        if currency[key] != "EUR":
            per_eur = rates[rates["currency"] == currency[key]].groupby("quarter")["units_per_eur"].mean()
            series = series / per_eur.reindex(series.index)
        year, _, part = anchor.period.partition("-")
        anchor_quarters = [q for q in series.index if q.startswith(year) and (not part or q.endswith(part))]
        base = series[anchor_quarters].mean()
        gaps = [abs(r.eur_per_m2 - float(anchor.eur_per_m2) * series[r.period] / base) for r in line.itertuples()]
        latest = line.iloc[-1]
        add(anchor.city, f"All-data anchor, {latest['period']} € per m²", latest["eur_per_m2"],
            float(anchor.eur_per_m2) * series[latest["period"]] / base)
        add(anchor.city, f"All-data anchor, largest gap over {len(gaps)} quarters", 0, max(gaps))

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
    official = prices[(prices["tier"] == "official") & is_true(prices["is_headline"])
                      & prices["eur_per_m2"].notna()].groupby(["city", "year"])["eur_per_m2"].mean()
    line_ratings = confidence["measure"].str.startswith("price level (all data, ")
    for row in confidence[(confidence["tier"] == "all_data") & line_ratings].itertuples():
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


# ---- version 1.1 -------------------------------------------------------------------------------------------------
# Recomputed from data/processed with the written definitions (docs/data-contract.md, docs/methodology.md "Version
# 1.1 measures"), for both data tiers and every group. Compared with the expected tables in powerbi/smoke-test-v1.1.md
# or with a DAX export of one of the v1.1 EVALUATEs in powerbi/dax/measures.dax.

V11_TIERS = ("Official", "All data")


def v11_inputs(ref: str | None) -> dict:
    prices = read("apartment_prices.csv", ref)
    prices["period_start"] = pd.to_datetime(prices["period_start"])
    prices["year"] = prices["period_start"].dt.year
    gold = read("gold.csv", ref)
    gold["period_start"] = pd.to_datetime(gold["period_start"])
    monthly = gold[gold["period_type"] == "month"].copy()
    monthly["quarter"] = monthly["period_start"].dt.to_period("Q").dt.start_time
    salaries = read("salaries_annual.csv", ref)
    minimum = read("minimum_wage_annual.csv", ref)
    inflation = read("inflation_annual.csv", ref)
    groups = read("city_groups.csv", ref)
    return {
        "prices": prices, "monthly": monthly,
        "gold_quarter": monthly.groupby("quarter")["eur_per_kg"].mean(),
        "gold_year": monthly.groupby(monthly["period_start"].dt.year)["eur_per_kg"].mean(),
        "wages": salaries[salaries["status"] == "available"].set_index(["city", "year"])["net_wage_eur"],
        "minimums": minimum[minimum["net_status"] == "available"].set_index(["city", "year"])["net_eur"],
        "hicp": inflation[inflation["status"] == "available"].set_index(["city", "year"])["hicp_avg_2025_100"],
        "groups": groups,
        "confidence": read("city_confidence.csv", ref),
    }


def series_of(frame: pd.Series, city: str) -> pd.Series:
    return frame[city] if city in frame.index.get_level_values(0) else pd.Series(dtype=float)


def v11_city(data: dict, city: str, tier: str) -> dict:
    prices, gold_quarter, gold_year = data["prices"], data["gold_quarter"], data["gold_year"]
    own = prices[(prices["city"] == city) & (prices["source_role"] == "primary")]
    uses = {"headline"} | ({"gap fill"} if tier == "All data" else set())
    levels = own[own["line_use"].isin(uses) & (own["status"] == "available")].sort_values("period_start")
    headline = own[own["line_use"] == "headline"].sort_values("period_start")
    indexed = headline[headline["index_value"].notna()]
    index_tier = "Official"
    if tier == "All data" and indexed.empty:
        # An All-data index (line_use "index gap fill": Tirana) stands in where the city has no Official index ([Index tier]).
        headline = own[own["line_use"] == "index gap fill"].sort_values("period_start")
        indexed = headline[headline["index_value"].notna()]
        index_tier = "All data"
    wages, minimums = series_of(data["wages"], city), series_of(data["minimums"], city)
    row: dict = {}

    # € level per quarter: Sarajevo's headline is shown as annual averages.
    def level(frame: pd.DataFrame) -> pd.Series:
        annual = frame["display_basis"].eq("annual average")
        return frame["eur_per_m2_year_avg"].where(annual, frame["eur_per_m2"])

    if len(levels):
        levels = levels.assign(eur=level(levels))
        base_year = int(levels["year"].min())
        base_rows = levels[levels["year"] == base_year]
        months = data["monthly"][data["monthly"]["quarter"].isin(base_rows["period_start"])]
        row["level_base_year"] = base_year
        row["kg_base"] = base_rows["eur"].mean() * 70 / months["eur_per_kg"].mean()
        last = levels.iloc[-1]
        row["kg_latest"] = last["eur"] * 70 / gold_quarter[last["period_start"]]
        row["level_latest_quarter"] = f"Q{(last['period_start'].month - 1) // 3 + 1} {last['period_start'].year}"
        row["level_tier"] = "Official" if levels["line_use"].eq("headline").any() else "All data"
        for key, pay in (("avg", wages), ("min", minimums)):
            years = [y for y in sorted(levels["year"].unique()) if y in pay.index]
            if years:
                first = years[0]
                row[f"{key}_base_year"] = int(first)
                row[f"years_{key}_base"] = levels.loc[levels["year"] == first, "eur"].mean() * 70 / pay[first] / 12
                usable = levels[levels["year"] <= pay.index.max()]
                u = usable.iloc[-1]
                row[f"years_{key}_latest"] = u["eur"] * 70 / pay[u["period_start"].year] / 12
                row[f"years_{key}_latest_quarter"] = f"Q{(u['period_start'].month - 1) // 3 + 1} {u['period_start'].year}"

    second = own[(own["line_use"] == "second source") & (own["status"] == "available")]
    if tier == "All data" and len(second):
        latest_second = second[second["period_start"] == second["period_start"].max()]
        second_eur = latest_second["eur_per_m2"].mean()
        start = latest_second["period_start"].iloc[0]
        # The same gold price as the latest dot: second € ÷ the dot's € level × the dot's kg ([Dumbbell second source]).
        if row.get("kg_latest") is not None:
            row["second_kg"] = second_eur / levels.iloc[-1]["eur"] * row["kg_latest"]
        source = latest_second["level_source"].iloc[0].split(" (")[0]
        source = source.replace(", Property Index, ", " Property Index (").replace(" edition", " edition)")
        period = (str(start.year) if latest_second["display_basis"].iloc[0] == "recorded points"
                  else f"Q{(start.month - 1) // 3 + 1} {start.year}")
        row["second_label"] = f"{source}, €{second_eur:,.0f}/m², {period}"
    if len(indexed):
        base = int(headline["index_base_year"].dropna().iloc[0])
        index_q = indexed.set_index("period_start")["index_value"]
        index_y = indexed.groupby("year")["index_value"].mean()

        def in_gold(q):
            return (index_q[q] / index_y[base]) / (gold_quarter[q] / gold_year[base]) * 100

        latest = index_q.index.max()
        year_earlier = latest - pd.DateOffset(months=12)
        # Every quarter's index and price in gold, for the group's common 12-month window (v11_recompute).
        row["_quarters"] = {q: (index_q[q], in_gold(q)) for q in index_q.index}
        row["price_in_gold"] = in_gold(latest)
        row["gold_base_year"] = base
        row["index_tier"] = index_tier
        row["latest_index_quarter"] = latest
        if year_earlier in index_q.index:
            row["change_eur"] = index_q[latest] / index_q[year_earlier] - 1
            row["change_gold"] = in_gold(latest) / in_gold(year_earlier) - 1
            row["change_gold_price"] = gold_quarter[latest] / gold_quarter[year_earlier] - 1
            row["window"] = f"Q{(year_earlier.month - 1) // 3 + 1} {year_earlier.year} to Q{(latest.month - 1) // 3 + 1} {latest.year}"
        if len(wages):
            salary_base = max(base, int(wages.index.min()))

            def in_salaries(q):
                return (index_q[q] / index_y[salary_base]) / (wages[q.year] / wages[salary_base]) * 100

            usable = [q for q in index_q.index if q.year in wages.index and q.year >= salary_base]
            if usable and salary_base in index_y.index:
                q = max(usable)
                row["price_in_salaries"] = in_salaries(q)
                earlier = q - pd.DateOffset(months=12)
                if earlier in usable:
                    row["change_salaries"] = in_salaries(q) / in_salaries(earlier) - 1
                row["salary_base_year"] = salary_base
                row["since_apartments"] = index_q[latest] / index_y[salary_base] * 100
                row["since_wages"] = wages[wages.index.max()] / wages[salary_base] * 100
                hicp = series_of(data["hicp"], city)
                if salary_base in hicp.index:
                    row["since_prices"] = hicp[hicp.index.max()] / hicp[salary_base] * 100
    elif tier == "All data":
        gap = own[own["line_use"] == "gap fill"]
        if len(gap):
            last_year = int(gap["year"].max())
            eur = gap.groupby("year")["eur_per_m2"].mean()
            if last_year - 1 in eur.index:
                change = eur[last_year] / eur[last_year - 1] - 1
                row["change_eur"] = change
                row["change_gold"] = (1 + change) / (gold_year[last_year] / gold_year[last_year - 1]) - 1
                if last_year in wages.index and last_year - 1 in wages.index:
                    row["change_salaries"] = (1 + change) / (wages[last_year] / wages[last_year - 1]) - 1
                row["window"] = f"{last_year - 1} to {last_year} (annual points)"
    return row


def v11_recompute(ref: str | None) -> dict:
    data = v11_inputs(ref)
    result = {"cities": {tier: {city: v11_city(data, city, tier) for city in CITIES} for tier in V11_TIERS},
              "groups": {}, "joins": [], "inputs": data}
    groups = data["groups"]
    members = {g: list(frame["city"]) for g, frame in groups.groupby("group", sort=False)}
    opposite = groups.drop_duplicates("group").set_index("group")["opposite_group"].fillna("").to_dict()

    def median(tier: str, group: str, key: str):
        values = [result["cities"][tier][c][key] for c in members.get(group, []) if key in result["cities"][tier][c]]
        return (float(pd.Series(values).median()), len(values)) if values else (None, 0)

    def common_window(tier: str, group: str) -> dict:
        """One 12-month window per group: the latest quarter every capital with a quarterly 12-month change has.
        Each capital's € and in-gold change over that window, plus All-data annual changes as they are; gold's own
        € price over the same window."""
        rows = {c: result["cities"][tier][c] for c in members.get(group, [])}
        # An All-data index (half-yearly, Tirana) keeps its own latest 12 months and never sets the window.
        quarterly = {c: r for c, r in rows.items() if r.get("change_eur") is not None and "_quarters" in r
                     and r.get("index_tier", "Official") == "Official"}
        if not quarterly:
            changes = {c: r for c, r in rows.items() if r.get("change_eur") is not None}
            return {"end": None, "eur": {c: r["change_eur"] for c, r in changes.items()},
                    "gold": {c: r["change_gold"] for c, r in changes.items()}, "gold_price": None}
        end = min(max(r["_quarters"]) for r in quarterly.values())
        start = end - pd.DateOffset(months=12)
        eur, gold = {}, {}
        for c, r in rows.items():
            if r.get("change_eur") is None:
                continue
            if c in quarterly:
                if end in r["_quarters"] and start in r["_quarters"]:
                    eur[c] = r["_quarters"][end][0] / r["_quarters"][start][0] - 1
                    gold[c] = r["_quarters"][end][1] / r["_quarters"][start][1] - 1
            else:
                eur[c], gold[c] = r["change_eur"], r["change_gold"]
        return {"end": end, "eur": eur, "gold": gold,
                "gold_price": data["gold_quarter"][end] / data["gold_quarter"][start] - 1}

    for tier in V11_TIERS:
        for group in members:
            g = {}
            for key in ("price_in_gold", "price_in_salaries", "kg_latest", "kg_base", "years_avg_latest", "years_avg_base"):
                g[key], g[key + "_n"] = median(tier, group, key)
            window = common_window(tier, group)
            g["window"] = window
            g["change_eur"] = float(pd.Series(window["eur"]).median()) if window["eur"] else None
            g["change_eur_n"] = len(window["eur"])
            g["change_gold"] = float(pd.Series(window["gold"]).median()) if window["gold"] else None
            g["change_gold_n"] = len(window["gold"])
            g["change_gold_price"] = window["gold_price"]
            end = window["end"]
            g["window_label"] = (None if end is None else
                                 f"Q{(end.month - 1) // 3 + 1} {end.year - 1} → Q{(end.month - 1) // 3 + 1} {end.year}")
            cities = [result["cities"][tier][c] for c in members[group]]
            g["cheaper_in_gold"] = sum(dax_round(c["price_in_gold"]) < 100 for c in cities if "price_in_gold" in c)
            g["beat_wages"] = sum(dax_round(c["price_in_salaries"]) > 100 for c in cities if "price_in_salaries" in c)
            other = opposite.get(group, "")
            if other:
                og, _ = median(tier, other, "price_in_gold")
                os_, _ = median(tier, other, "price_in_salaries")
                g["gap_gold"] = g["price_in_gold"] - og if g["price_in_gold"] is not None and og is not None else None
                g["gap_salaries"] = (g["price_in_salaries"] - os_
                                     if g["price_in_salaries"] is not None and os_ is not None else None)
            result["groups"][(tier, group)] = g

    # Before vs after joining: annual averages of the headline € index, up to 3 complete years each side.
    prices = data["prices"]
    headline = prices[(prices["line_use"] == "headline") & prices["index_value"].notna()]
    annual = headline.groupby(["city", "year"])["index_value"].mean()
    joins = groups[groups["group"].isin(["EU", "NATO", "uses the euro"]) & groups["join_date"].notna()].copy()
    joins["join_year"] = pd.to_datetime(joins["join_date"]).dt.year
    for j in joins[joins["join_year"] >= 2010].sort_values("join_date").itertuples():
        city_index = annual[j.city]
        q4 = headline[(headline["city"] == j.city) & (headline["period_start"].dt.month == 10)]
        last_complete = int(q4["year"].max())
        first_year = int(prices.loc[(prices["city"] == j.city) & (prices["line_use"] == "headline"),
                                    "index_base_year"].dropna().iloc[0])
        start = max(j.join_year - 3, first_year)
        entry = {"join": f"{j.country} joins {'the EU' if j.membership_group == 'EU' else 'the euro area' if j.membership_group == 'euro' else 'NATO'} ({j.join_year})",
                 "city": j.city, "join_year": j.join_year}
        if last_complete <= j.join_year:
            entry["note"] = "too recent"
            result["joins"].append(entry)
            continue
        end = min(j.join_year + 3, last_complete)
        cagr = lambda series, a, b: (series[b] / series[a]) ** (1 / (b - a)) - 1  # noqa: E731
        entry.update(start=start, end=end, before=cagr(city_index, start, j.join_year),
                     after=cagr(city_index, j.join_year, end))
        outside = members[opposite[j.group]]
        compared = [c for c in outside if c in annual.index.get_level_values(0)
                    and all(y in annual[c].index for y in (start, j.join_year, end))]
        entry["non_joiners"] = len(compared)
        if compared:
            entry["non_before"] = float(pd.Series([cagr(annual[c], start, j.join_year) for c in compared]).median())
            entry["non_after"] = float(pd.Series([cagr(annual[c], j.join_year, end) for c in compared]).median())
        result["joins"].append(entry)
    return result


def ratio_words(ratio: float) -> str:
    """Ratio words of the Home strip and the page 1 conclusion: halves, thirds and quarters within 0.04, twice within
    0.08, three times within 0.12, otherwise the rounded percentage less or more (DAX: the same SWITCH)."""
    for target, words, tolerance in ((1, "about as much", .04), (.5, "about half as much", .04),
                                     (1 / 3, "about a third as much", .04), (.25, "about a quarter as much", .04),
                                     (2 / 3, "about two thirds as much", .04), (.75, "about three quarters as much", .04),
                                     (2, "about twice as much", .08), (3, "about three times as much", .12)):
        if abs(ratio - target) <= tolerance:
            return words
    return f"{dax_round((1 - ratio) * 100):.0f}% less" if ratio < 1 else f"{dax_round((ratio - 1) * 100):.0f}% more"


def fraction_words(ratio: float) -> str | None:
    """The fraction words of [Answer: gold or apartment]: ratio_words without the percentage fallback or twice/three times."""
    words = ratio_words(ratio)
    return None if words.endswith(("% less", "% more")) or words.startswith(("about twice", "about three times")) else words


def signed_pct(change: float) -> str:
    return ("+" if change > 0 else MINUS if change < 0 else "") + f"{abs(change):.0%}"


def signed_int(value: float) -> str:
    return ("+" if value > 0 else MINUS if value < 0 else "") + f"{abs(value):.0f}"


def v11_home(result: dict) -> dict:
    """Home (the story page): the strip of three medians and the six question lines, Official data for all
    capitals, written independently of the DAX ([Home: …] measures)."""
    cities = result["cities"]["Official"]
    group = result["groups"][("Official", "All capitals")]
    home: dict = {}

    def later(key_value: str, key_year: str) -> str:
        return ", ".join(f"{name} from {cities[name][key_year]}" for name in CITIES
                         if cities[name].get(key_value) is not None and cities[name][key_year] > 2010) or None

    # Strip 1: median kg of gold for 70 m², base year -> latest, over the capitals with a € level.
    home.update(kg_base_median=group["kg_base"], kg_latest_median=group["kg_latest"], kg_cities=group["kg_latest_n"],
                kg_later=later("kg_latest", "level_base_year"))
    if group["kg_base"] is None:
        home.update(strip_number_1="–", strip_line_1="No capital has a € level yet.", strip_note_1=None)
    else:
        words = ratio_words(group["kg_latest"] / group["kg_base"])
        words += " as" if words.endswith("as much") else " than"
        home.update(strip_number_1=f"{dax_round(group['kg_base'], 1):.1f} → {dax_round(group['kg_latest'], 1):.1f} kg",
                    strip_line_1=f"of gold buy 70 m²: {words} in 2010",
                    strip_note_1=f"Median of {group['kg_latest_n']} capitals with a € level"
                                 + (f" · {home['kg_later']}" if home["kg_later"] else ""))
    # Strip 2: median years of average net pay for 70 m².
    home.update(years_base_median=group["years_avg_base"], years_latest_median=group["years_avg_latest"],
                years_cities=group["years_avg_latest_n"], years_later=later("years_avg_latest", "avg_base_year"))
    if group["years_avg_base"] is None:
        home.update(strip_number_2="–", strip_line_2="No capital has a € level and a net wage yet.", strip_note_2=None)
    else:
        change = group["years_avg_latest"] / group["years_avg_base"] - 1
        verdict = ("about as affordable as in 2010, as wages kept pace with prices" if abs(change) < .02 else
                   "more affordable, as wages rose faster" if change <= -.15 else
                   "slightly more affordable, as wages rose faster" if change < 0 else
                   "less affordable, as prices rose faster" if change >= .15 else
                   "slightly less affordable, as prices rose faster")
        home.update(strip_number_2=f"{dax_round(group['years_avg_base'], 1):.1f} → {dax_round(group['years_avg_latest'], 1):.1f} years",
                    strip_line_2=f"of average net pay buy 70 m²: {verdict}",
                    strip_note_2=f"Median of {group['years_avg_latest_n']} capitals with a € level"
                                 + (f" · {home['years_later']}" if home["years_later"] else ""))
    # Strip 3: median 12-month change in € and in gold.
    home.update(change_eur_median=group["change_eur"], change_gold_median=group["change_gold"],
                change_gold_price_median=group["change_gold_price"], change_cities=group["change_eur_n"])
    if group["change_eur"] is None:
        home.update(strip_number_3="–", strip_line_3="No capital has a 12-month change yet.", strip_note_3=None)
    else:
        eur, gold = dax_round(group["change_eur"] * 100), dax_round(group["change_gold"] * 100)
        eur_words = "rose" if eur > 0 else "fell" if eur < 0 else "held level"
        gold_words = "got cheaper" if gold < 0 else "got dearer" if gold > 0 else "cost the same"
        joiner = ", but " if (eur > 0 > gold) or (eur < 0 < gold) else " and "
        home.update(strip_number_3=f"{signed_int(eur)}% € · {signed_int(gold)}% gold",
                    strip_line_3=f"last 12 months: apartments {eur_words} in euros{joiner}{gold_words} in gold",
                    strip_note_3=f"Median of {group['change_eur_n']} capitals · {group['window_label']}")

    # The biggest drop in kg of gold for 70 m² (the Home: kg drop helpers).
    drops = sorted(((c["kg_base"] - c["kg_latest"], name) for name, c in cities.items()
                    if c.get("kg_base") is not None and c.get("kg_latest") is not None), key=lambda t: (-t[0], t[1]))
    if drops:
        name = drops[0][1]
        c = cities[name]
        home.update(kg_city=name, kg_base=c["kg_base"], kg_latest=c["kg_latest"], kg_base_year=c["level_base_year"])
    # The biggest € price rise since page 4's base year, against wages (the Home: price rise helpers).
    rises = sorted(((c["since_apartments"], name) for name, c in cities.items() if c.get("since_apartments") is not None),
                   key=lambda t: (-t[0], t[1]))
    if rises:
        name = rises[0][1]
        c = cities[name]
        home.update(rise_city=name, rise_apartments=c["since_apartments"], rise_wages=c["since_wages"],
                    rise_base_year=c["salary_base_year"])
    return home


ESTIMATE = "<span style='color:#9A7B45;'>{}</span>"


def pct_text(value: float) -> str:
    """A whole-percent change as the questions show it: "+10%", "−70%", "0%"."""
    return signed_int(value) + "%"


def v11_questions(data: dict, result: dict, tier: str, group: str) -> dict:
    """The six answers of "Start with a question" for one tier and group, written independently of the DAX
    ([Q1: opening] ... [Q6: line 2], [Qn: changed by All data])."""
    members = [c for c in CITIES if c in set(data["groups"].loc[data["groups"]["group"] == group, "city"])]
    words = "capitals" if group == "All capitals" else f"capitals in \u201c{group}\u201d"
    tier_phrase = "Official data" if tier == "Official" else "All data"
    official = result["cities"]["Official"]
    shown = result["cities"][tier]
    q: dict = {}
    gap = data["prices"][(data["prices"]["line_use"] == "gap fill") & (data["prices"]["status"] == "available")]
    names = sorted(gap["city"].unique())
    q["estimate_cities"] = names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]
    q["showing"] = f"Showing: {tier_phrase} · {group}"

    # Q1: gold against the median apartment (Official, the group), then the biggest and smallest change in gold.
    p1 = v11_page1(data, result, "Official", group, None)
    gold, apartment = p1.get("gold_latest"), p1.get("apartment_latest")
    if apartment is None:
        q["q1_opening"], q["q1_line1"] = None, "No capital in this group has a price history yet."
    else:
        q["q1_opening"] = ("Gold." if gold > apartment * 1.05 else "Apartments." if apartment > gold * 1.05
                           else "About the same.")
        q["q1_line1"] = (f"Gold ×{dax_round(gold / 100, 1):.1f}, apartments ×{dax_round(apartment / 100, 1):.1f} "
                         "since 2010.")
    changes = {c: dax_round(official[c]["price_in_gold"]) - 100 for c in members if "price_in_gold" in official[c]}
    if not changes:
        q["q1_line2"] = None
    else:
        big = min(changes, key=lambda c: (changes[c], c))
        small = min(changes, key=lambda c: (-changes[c], c))
        if len(changes) == 1:
            q["q1_line2"] = f"Price in gold: {big} {pct_text(changes[big])}."
        else:
            first = ("Fell most in gold: " if changes[big] < 0 else "Rose least in gold: ") + f"{big} {pct_text(changes[big])};"
            second = (("most: " if changes[big] >= 0 else "least: " if changes[small] < 0 else "rose most: ")
                      + f"{small} {pct_text(changes[small])}.")
            q["q1_line2"] = f"{first} {second}" if len(f"{first} {second}") <= 56 else f"{first}<br>{second}"

    def marked(text: str, city: str) -> str:
        return ESTIMATE.format(text + " (estimate)") if shown[city].get("level_tier") == "All data" else text

    # Q2: kilograms of gold for 70 m² today (tier, group).
    kg = {c: shown[c]["kg_latest"] for c in members if shown[c].get("kg_latest") is not None}
    if not kg:
        q["q2_opening"], q["q2_line1"], q["q2_line2"] = None, f"No € level for these {words} in the {tier_phrase}.", None
    else:
        least, most = min(kg, key=lambda c: (kg[c], c)), min(kg, key=lambda c: (-kg[c], c))
        lo, hi = dax_round(kg[least], 1), dax_round(kg[most], 1)
        q["q2_opening"] = f"{lo:.1f} kg." if lo == hi else f"From {lo:.1f} to {hi:.1f} kg."
        q["q2_line1"] = (f"Only {least} has a € level here." if len(kg) == 1 else
                         f"{marked('Least in ' + least, least)}, {marked('most in ' + most, most)}.")
        drops = {c: shown[c]["kg_base"] - shown[c]["kg_latest"] for c in kg if shown[c].get("kg_base") is not None}
        drop = min(drops, key=lambda c: (-drops[c], c))
        d = shown[drop]
        q["q2_line2"] = (f"Biggest drop since {d['level_base_year']}: {drop}, {dax_round(d['kg_base'], 1):.1f} → "
                         f"{dax_round(d['kg_latest'], 1):.1f} kg"
                         + (" " + ESTIMATE.format("(estimate)") if d.get("level_tier") == "All data" else "") + ".")

    # Q3: years of average net pay today (tier, group); line 2 on Official prices in salaries.
    years = {c: shown[c]["years_avg_latest"] for c in members if shown[c].get("years_avg_latest") is not None}
    if not years:
        q["q3_opening"] = None
        q["q3_line1"] = f"No € level and net wage for these {words} in the {tier_phrase}."
    else:
        least, most = min(years, key=lambda c: (years[c], c)), min(years, key=lambda c: (-years[c], c))
        lo, hi = dax_round(years[least]), dax_round(years[most])
        q["q3_opening"] = f"About {lo:.0f} years." if lo == hi else f"From {lo:.0f} to {hi:.0f} years."
        lt, mt = f"{dax_round(years[least], 1):.1f} in {least}", f"{dax_round(years[most], 1):.1f} in {most}"
        q["q3_line1"] = f"Only {least}: {lt}." if len(years) == 1 else f"{marked(lt, least)}, {marked(mt, most)}."
    # Counts on price in salaries, rounded: below 100 wages rose faster, above slower, 100 (0%) about even.
    # The [Q: …] counts follow the tier (Q4: an All-data index adds Tirana); Q3 line 2 reads them Official.
    def counts(shown: dict) -> tuple:
        salaries = {c: dax_round(shown[c]["price_in_salaries"]) for c in members if "price_in_salaries" in shown[c]}
        even = sorted(c for c, v in salaries.items() if v == 100)
        names = None if not even else even[0] if len(even) == 1 else ", ".join(even[:-1]) + " and " + even[-1]
        return (len(salaries), sum(v < 100 for v in salaries.values()), sum(v > 100 for v in salaries.values()),
                even, names)
    total, faster, slower, even, even_names = counts(result["cities"][tier])
    q["salary_cities"], q["wages_faster"], q["wages_slower"], q["even_names"] = total, faster, slower, even_names
    q4_counts = (total, faster, slower, even, even_names)
    total, faster, slower, even, even_names = counts(official)
    plural = lambda n: f"{n} capital" if n == 1 else f"{n} capitals"  # noqa: E731
    main = ((f"More affordable now in {plural(faster)}" if faster else "")
            + ((f", less in {slower}" if faster else f"Less affordable now in {plural(slower)}") if slower else ""))
    q["q3_line2"] = (None if not total else
                     f"More affordable now in all {total} capitals." if faster == total else
                     f"Less affordable now in all {total} capitals." if slower == total else
                     f"{main}." if not even else
                     f"About the same in {even_names}." if not main else
                     f"{main}; about the same in {even_names}.")

    # Q4: did prices rise faster than wages? (tier, group); the opening counts capitals with a clear direction.
    total, faster, slower, even, even_names = q4_counts
    decided = faster + slower
    share = faster / decided if decided else None
    q["q4_opening"] = (None if not total else "About evenly." if not decided else "Mostly not." if share >= 0.6
                       else "Mostly yes." if share <= 0.4 else "About evenly.")
    even_text = f"; about even in {even_names}" if even else ""
    q["q4_line1"] = ("No capital in this group has a price history and a net wage yet." if not total else
                     (f"Prices rose faster in all {total} capitals." if slower == total else
                      f"Prices rose faster in {slower} of {total} capitals" + (f"; wages in {faster}" if faster else "")
                      + f"{even_text}.") if q["q4_opening"] == "Mostly yes." else
                     f"Wages rose faster in all {total} capitals." if faster == total else
                     f"Wages rose faster in none of the {total} capitals{even_text}." if faster == 0 else
                     f"Wages rose faster in {faster} of {total} capitals{even_text}.")
    rises = {c: (dax_round(official[c]["since_apartments"]) - 100, dax_round(official[c]["since_wages"]) - 100,
                 official[c]["salary_base_year"])
             for c in members if official[c].get("since_apartments") is not None
             and official[c].get("since_wages") is not None and official[c].get("salary_base_year") is not None}
    if not rises:
        q["q4_line2"] = None
    else:
        top = min(rises, key=lambda c: (-rises[c][0], c))
        low = min(rises, key=lambda c: (rises[c][0], c))
        since = lambda c: "" if rises[c][2] == 2010 else f" (since {rises[c][2]})"  # noqa: E731
        top_text = f"{top}{since(top)}: apartments {pct_text(rises[top][0])}, wages {pct_text(rises[top][1])}."
        low_text = f"{low}{since(low)}: {pct_text(rises[low][0])} vs {pct_text(rises[low][1])}."
        q["q4_line2"] = top_text if len(rises) == 1 else f"{top_text}<br>{low_text}"

    # Q5: the last 12 months (tier, group).
    g = result["groups"][(tier, group)]
    if g["change_eur"] is None:
        q["q5_opening"], q["q5_line1"], q["q5_line2"] = None, "No capital in this group has a 12-month change yet.", None
    else:
        eur, in_gold = dax_round(g["change_eur"] * 100), dax_round(g["change_gold"] * 100)
        eur_word = "Up" if eur > 0 else "Down" if eur < 0 else "Flat"
        gold_word = "up" if in_gold > 0 else "down" if in_gold < 0 else "flat"
        q["q5_opening"] = (f"{eur_word} in euros and in gold." if eur_word.lower() == gold_word else
                           f"{eur_word} in euros, {gold_word} in gold.")
        gold_price = dax_round(g["change_gold_price"] * 100 / 5) * 5 if g["change_gold_price"] is not None else None
        q["q5_line1"] = (f"Apartments {pct_text(eur)} in euros"
                         + (f"; gold about {pct_text(gold_price)} ({g['window_label']})." if gold_price is not None else "."))
        moves = g["window"]["eur"]

        def span(c: str) -> str:
            window = shown[c]["window"]
            if window.endswith("(annual points)"):
                year = int(window.split(" ")[2])
                return f"{year - 1} → {year}"
            return window.replace(" to ", " → ")
        estimated = {c: span(c) for c in moves if shown[c].get("window", "").endswith("(annual points)")
                     or shown[c].get("index_tier") == "All data"}
        measured = {c: v for c, v in moves.items() if c not in estimated}
        text = ""
        if measured:
            fast = min(measured, key=lambda c: (-measured[c], c))
            slow = min(measured, key=lambda c: (measured[c], c))
            move = lambda c: f"{c} {pct_text(dax_round(measured[c] * 100))}"  # noqa: E731
            text = f"Only {move(fast)}." if len(measured) == 1 else f"Fastest: {move(fast)}; slowest: {move(slow)}."
        if estimated:
            one = len(set(estimated.values())) == 1
            listed = ", ".join(f"{c} {pct_text(dax_round(moves[c] * 100))}" for c in sorted(estimated))
            shared = next(iter(estimated.values()))
            text += (" " if text else "") + ESTIMATE.format(
                f"Estimates: {listed}" + (f" ({shared})" if one else " (latest available periods)") + ".")
        q["q5_line2"] = text or None

    # Q6: EU and NATO against the rest (Official, all capitals, whatever the group).
    def cheaper(name: str):
        v = result["groups"][("Official", name)]["price_in_gold"]
        return None if v is None else dax_round(100 - v)
    eu, non_eu, nato, non_nato = (cheaper(n) for n in ("EU", "non-EU", "NATO", "non-NATO"))
    neg = lambda v: (MINUS if v > 0 else "+" if v < 0 else "") + f"{abs(v):.0f}%"  # noqa: E731
    if eu is None or non_eu is None:
        q["q6_opening"], q["q6_line1"] = None, "Not enough capitals with a price history in both groups yet."
    else:
        diff = abs(eu - non_eu)
        q["q6_opening"] = "Hardly." if diff < 5 else "Only slightly." if diff <= 15 else "Yes."
        q["q6_line1"] = (f"Since 2010, apartments got {eu:.0f}% cheaper in gold in EU capitals, {non_eu:.0f}% outside."
                         if eu > 0 and non_eu > 0 else
                         f"Since 2010, price in gold: EU capitals {neg(eu)}, outside {neg(non_eu)}.")
    if nato is None or non_nato is None:
        q["q6_line2"] = None
    else:
        diff, pair = abs(nato - non_nato), f"({nato:.0f}% vs {non_nato:.0f}%)"
        q["q6_line2"] = (f"NATO capitals: price in gold {neg(nato)}, outside {neg(non_nato)}." if not (nato > 0 and non_nato > 0)
                         else f"NATO made almost no difference {pair}." if diff < 5
                         else f"NATO made a small difference {pair}." if diff <= 15
                         else f"NATO capitals got {nato:.0f}% cheaper in gold, {non_nato:.0f}% outside.")
    return q


def v11_questions_view(data: dict, result: dict, tier: str, group: str) -> dict:
    """v11_questions plus the "changed by All data" tags: All data on, and the answer differs from the Official one."""
    q = v11_questions(data, result, tier, group)
    if tier == "All data":
        base = v11_questions(data, result, "Official", group)
        for n in (2, 3, 4, 5):
            keys = [f"q{n}_opening", f"q{n}_line1", f"q{n}_line2"]
            q[f"q{n}_tag"] = "changed by All data" if [q[k] for k in keys] != [base[k] for k in keys] else None
    return q


# Page 1 views checked by the "v1.1 page 1" EVALUATE: (label, tier, group, highlighted city or None).
V11_PAGE1_VIEWS = [("Official · All capitals", "Official", "All capitals", None),
                   ("All data · EU", "All data", "EU", None),
                   ("Official · All capitals · Skopje", "Official", "All capitals", "Skopje"),
                   ("Official · All capitals · Tirana", "Official", "All capitals", "Tirana"),
                   ("All data · All capitals", "All data", "All capitals", None),
                   ("All data · All capitals · Tirana", "All data", "All capitals", "Tirana")]


def v11_page1(data: dict, result: dict, tier: str, group: str, city: str | None) -> dict:
    """Page 1 (gold or apartment), written independently of the DAX ([P1 …], [Answer: gold or apartment],
    [How to read: gold or apartment]): the chart series, the side panel and the sentences for one view."""
    prices, gold_quarter, gold_year = data["prices"], data["gold_quarter"], data["gold_year"]
    members = list(data["groups"].loc[data["groups"]["group"] == group, "city"])
    headline = prices[(prices["source_role"] == "primary") & (prices["line_use"] == "headline")
                      & prices["index_value"].notna()]
    if tier == "All data":  # an All-data index for a city with no Official one ([Index tier])
        gap = prices[(prices["line_use"] == "index gap fill") & prices["index_value"].notna()]
        headline = pd.concat([headline, gap[~gap["city"].isin(headline["city"])]])
    index = {c: frame.set_index("period_start")["index_value"] for c, frame in headline.groupby("city")}
    base_of = {c: int(frame["index_base_year"].dropna().iloc[0]) for c, frame in headline.groupby("city")}
    g = result["groups"][(tier, group)]
    cities = result["cities"][tier]
    ranked, cheaper, median = g["price_in_gold_n"], g["cheaper_in_gold"], g["price_in_gold"]
    words = "capitals" if group == "All capitals" else f"capitals in \u201c{group}\u201d"
    in_median = [c for c in members if c in index]

    if city is not None:
        base = base_of.get(city)
        apartment = index.get(city, pd.Series(dtype=float))
        gold = pd.Series({q: gold_quarter[q] / gold_year[base] * 100 for q in apartment.index}, dtype=float)
        series_name = city
    else:
        base = 2010
        last_common = min(index[c].index.max() for c in in_median) if in_median else None
        quarters = sorted({q for c in in_median for q in index[c].index if q <= last_common}) if in_median else []
        apartment = pd.Series({q: float(pd.Series([index[c][q] for c in in_median if q in index[c].index]).median())
                               for q in quarters}, dtype=float)
        gold = pd.Series({q: gold_quarter[q] / gold_year[2010] * 100 for q in quarters}, dtype=float)
        series_name = "Median of all capitals" if group == "All capitals" else f"Median of {words}"

    page: dict = {"ranked": ranked, "cheaper": cheaper, "median": median, "series": series_name,
                  "apartment": apartment, "gold": gold, "base_year": base}
    later = [c for c in CITIES if c in members and cities[c].get("price_in_gold") is not None
             and cities[c]["gold_base_year"] > 2010]
    page["later"] = (" and ".join([", ".join(later[:-1]), later[-1]]) if len(later) > 1 else later[0]) if later else None
    count = (f"In all {ranked}" if cheaper == ranked else f"In none of the {ranked}" if cheaper == 0
             else f"In {cheaper} of {ranked}")
    page["answer"] = (f"No price history for these {words} yet." if not ranked else
                      f"{count} {words}, a 70 m² apartment now costs less gold than in its base year"
                      + (f": {fraction_words(dax_round(median) / 100)}" if fraction_words(dax_round(median) / 100) else "")
                      + f" (median {signed_int(dax_round(median) - 100)}%).")
    coverage = read("coverage.csv", None)
    price_status = coverage[coverage["measure"] == "price"].set_index("city")["status"]
    reasons = {"under review": "under review", "not available": "no source"}
    page["not_ranked"] = ", ".join(f"{c} ({reasons.get(price_status.get(c), 'no price history')})" for c in CITIES
                                   if c in members and cities[c].get("price_in_gold") is None) or None
    if city is not None and base is None:
        page["how_to_read"] = f"No lines for {city}: it has no apartment price history. Clear the highlight to see the median."
    elif city is not None:
        page["how_to_read"] = (f"Both lines = 100 in {city}\u2019s {base} average. Gold above the apartment line: the "
                               "apartment costs less gold than then. Clear the highlight to see the median.")
    else:
        page["how_to_read"] = ("Both lines = 100 in the 2010 average. The apartment line is the median of the capitals\u2019 "
                               "€ indices" + (f" ({page['later']} from their own later base year)" if later else "")
                               + ". Gold above the apartment line: the apartment costs less gold than then. Pick a capital "
                               "to see its own lines.")

    def move(change: float) -> str:
        return f"rose {change:.0f}%" if change > 0 else f"fell {-change:.0f}%" if change < 0 else "stayed level"

    if len(apartment):
        last = apartment.index.max()
        a, gl = apartment[last], gold[last]
        page.update(last_quarter=f"Q{(last.month - 1) // 3 + 1} {last.year}", apartment_latest=a, gold_latest=gl)
        a_change, g_change = dax_round(a) - 100, dax_round(gl) - 100
        ending = f", so the same apartment now costs {ratio_words(dax_round(a / gl * 100) / 100)} gold."
        span = f"From {base} to {page['last_quarter']}, "
        if city is not None:
            page["conclusion"] = f"{span}apartment prices in {city} {move(a_change)} in euros and gold {move(g_change)}{ending}"
        else:
            page["conclusion"] = (f"{span}the median apartment price of the {ranked} {words} {move(a_change)} in euros "
                                  f"and gold {move(g_change)}{ending}")
    elif city is not None:
        page["conclusion"] = (f"{city} has no apartment price history, so there is nothing to set against gold. Clear the "
                              "highlight to see the median.")
    else:
        page["conclusion"] = f"No price history for these {words} yet."
    if city is not None:
        c = cities[city]
        page["city_value"] = dax_round(c["price_in_gold"]) if c.get("price_in_gold") is not None else None
        page["city_base"] = f"{c['gold_base_year']} average = 100" if c.get("price_in_gold") is not None else None
        ratings = data["confidence"]
        rows = ratings[(ratings["city"] == city) & (ratings["measure"] == "price in gold, 2010 = 100")]
        pick = rows[rows["tier"] == "all_data"] if tier == "All data" else rows.iloc[0:0]
        pick = pick if len(pick) and pick["confidence"].notna().any() else rows[rows["tier"] == "official"]
        page["city_confidence"] = pick["confidence"].iloc[0] if len(pick) else None
    return page


V11_SECTION2_VIEWS = [("Official · All capitals", "Official", "All capitals"),
                      ("All data · All capitals", "All data", "All capitals"), ("Official · EU", "Official", "EU")]


def v11_section2(data: dict, result: dict, tier: str, group: str) -> dict:
    """Home section 2 (kilograms of gold), written independently of the DAX ([Answer: kilograms of gold],
    [S2: …], [How to read: kilograms of gold]): counts, medians and sentences for one tier and group."""
    members = list(data["groups"].loc[data["groups"]["group"] == group, "city"])
    words = "capitals" if group == "All capitals" else f"capitals in \u201c{group}\u201d"
    tier_phrase = "Official data" if tier == "Official" else "All data"
    g = result["groups"][(tier, group)]
    kg = {c: result["cities"][tier][c] for c in CITIES if c in members
          and result["cities"][tier][c].get("kg_base") is not None and result["cities"][tier][c].get("kg_latest") is not None}
    ranked = g["kg_latest_n"]
    fewer = sum(dax_round(v["kg_latest"], 2) < dax_round(v["kg_base"], 2) for v in kg.values())
    out = {"ranked": ranked, "fewer": fewer, "base_median": g["kg_base"], "latest_median": g["kg_latest"],
           "cities": kg}
    # Capitals of the group without a value: the dumbbell's quiet bottom rows ([Dumbbell missing note]).
    out["missing"] = {c: "no official € level (see All data)" if tier == "Official" else "no € level yet"
                      for c in CITIES if c in members and c not in kg}
    # The headline facts (biggest drop, least and most gold) use Official levels only, in both tiers.
    kg = {c: result["cities"]["Official"][c] for c in CITIES if c in members
          and result["cities"]["Official"][c].get("kg_base") is not None and result["cities"]["Official"][c].get("kg_latest") is not None}
    count = (f"In all {ranked}" if fewer == ranked else f"In none of the {ranked}" if fewer == 0 else f"In {fewer} of {ranked}")
    out["answer"] = (f"No € level for these {words} in the {tier_phrase}." if not ranked else
                     f"{count} {words} with a € level, 70 m² now cost fewer kilograms of gold than in their first year "
                     f"(median {dax_round(g['kg_base'], 1):.1f} → {dax_round(g['kg_latest'], 1):.1f} kg).")
    if kg:
        drop = min(kg, key=lambda c: (-(kg[c]["kg_base"] - kg[c]["kg_latest"]), c))
        least = min(kg, key=lambda c: (kg[c]["kg_latest"], c))
        most = min(kg, key=lambda c: (-kg[c]["kg_latest"], c))
        d = kg[drop]
        change = dax_round(d["kg_latest"] / d["kg_base"] - 1, 2)
        out["conclusion"] = (f"Biggest drop: {drop}, {dax_round(d['kg_base'], 1):.1f} → {dax_round(d['kg_latest'], 1):.1f} kg "
                             f"({signed_pct(change)}). Least gold today: {least}, "
                             f"{dax_round(kg[least]['kg_latest'], 1):.1f} kg; most: {most}, "
                             f"{dax_round(kg[most]['kg_latest'], 1):.1f} kg.")
    else:
        out["conclusion"] = f"No official € level for these {words}, so no kilograms of gold to compare."
    out["how_to_read"] = ("Left dot: first year with a € level; right dot: latest quarter; pointing left: cheaper in gold."
                          + (" Hollow dots: estimates, only where no official level exists. Diamonds: a second source, "
                             "for comparison only." if tier == "All data" else
                             " Capitals without an official € level are listed at the bottom.")
                          + bases_clause(data, out["cities"]))
    return out


def bases_clause(data: dict, cities: dict) -> str:
    """[S2: bases]: the Official price badge of each capital in the chart, plus "asking prices (estimates)"."""
    prices = data["prices"]
    badge = (prices[(prices["line_use"] == "headline") & (prices["tier"] == "official")]
             .groupby("city")["price_badge"].max())
    official = sorted(c for c, v in cities.items() if v.get("level_tier") == "Official")
    sold = [c for c in official if badge.get(c) == "sales"]
    new = [c for c in official if badge.get(c) == "new-build sales"]
    other = [f"{c} ({badge.get(c)})" for c in official if badge.get(c) not in ("sales", "new-build sales")]
    parts = ([f"sold flats ({', '.join(sold)})"] if sold else []) + ([f"new-builds ({', '.join(new)})"] if new else []) \
        + other + (["asking prices (estimates)"] if any(v.get("level_tier") == "All data" for v in cities.values()) else [])
    return f" Bases differ: {', '.join(parts)}." if len(parts) > 1 else ""


def merged_answer(opening: str | None, line: str | None) -> str | None:
    """Sections 4-6: "Mostly not." + "Wages rose …" → "Mostly not: wages rose …"."""
    if opening is None:
        return line
    return f"{opening[:-1]}: {line[:1].lower()}{line[1:]}"


def median_of(values: list) -> float | None:
    return float(pd.Series(values).median()) if values else None


V11_SECTION_VIEWS = [(f"{tier} · {group}", "Official" if tier == "Official" else "All data", group)
                     for group in ("All capitals", "EU", "non-EU") for tier in ("Official", "All data")]


def change_text(change: float | None) -> str:
    """Section 3's header: the median of each capital's change in years ([S3: median change])."""
    rounded = dax_round(change, 1)
    if rounded == 0:
        return "median change: about the same"
    return f"median change: {'+' if rounded > 0 else '−'}{abs(rounded):.1f} years"


def v11_section3(data: dict, result: dict, tier: str, group: str) -> dict:
    """Home section 3 (years of salary), written independently of the DAX ([Answer: years of salary], [S3: …],
    [How to read: years of salary])."""
    members = list(data["groups"].loc[data["groups"]["group"] == group, "city"])
    words = "capitals" if group == "All capitals" else f"capitals in \u201c{group}\u201d"
    tier_phrase = "Official data" if tier == "Official" else "All data"
    shown = result["cities"][tier]
    cities = {c: shown[c] for c in CITIES if c in members and shown[c].get("years_avg_latest") is not None}
    ranked = len(cities)
    fewer = sum(dax_round(v["years_avg_latest"], 1) < dax_round(v["years_avg_base"], 1) for v in cities.values())
    pick = lambda key: [shown[c][key] for c in CITIES if c in members and shown[c].get(key) is not None]  # noqa: E731
    out = {"ranked": ranked, "fewer": fewer, "base_median": median_of(pick("years_avg_base")),
           "latest_median": median_of(pick("years_avg_latest")), "min_base": median_of(pick("years_min_base")),
           "min_latest": median_of(pick("years_min_latest")), "cities": cities,
           "median_change": median_of([v["years_avg_latest"] - v["years_avg_base"] for v in cities.values()])}
    count = (f"In all {ranked}" if fewer == ranked else f"In none of the {ranked}" if fewer == 0 else f"In {fewer} of {ranked}")
    out["answer"] = (f"No € level and net wage for these {words} in the {tier_phrase}." if not ranked else
                     f"{count} {words} with a € level and a wage, 70 m² now take fewer years of average net pay than then "
                     f"({change_text(out['median_change'])}).")
    if cities:
        least = min(cities, key=lambda c: (cities[c]["years_avg_latest"], c))
        most = min(cities, key=lambda c: (-cities[c]["years_avg_latest"], c))
        fall = min(cities, key=lambda c: (-(cities[c]["years_avg_base"] - cities[c]["years_avg_latest"]), c))
        f = cities[fall]

        def mark(text: str, city: str) -> str:
            return ESTIMATE.format(text + " (estimate)") if cities[city].get("level_tier") == "All data" else text
        size = dax_round(f["years_avg_base"], 1) - dax_round(f["years_avg_latest"], 1)
        fall_text = mark(f"{fall}, {dax_round(f['years_avg_base'], 1):.1f} → {dax_round(f['years_avg_latest'], 1):.1f} years", fall)
        least_text = mark(f"{least}, {dax_round(cities[least]['years_avg_latest'], 1):.1f}", least)
        most_text = mark(f"{most}, {dax_round(cities[most]['years_avg_latest'], 1):.1f}", most)
        out["conclusion"] = (f"Fewest years today: {least_text}; most: {most_text}. "
                             + (f"Biggest fall: {fall_text}." if size > 0 else "No capital needs fewer years than then."))
    else:
        out["conclusion"] = f"No € level and net wage for these {words} in the {tier_phrase}."
    out["how_to_read"] = ("Left dot: first year with a € level and a wage; right dot: now (wages: the last 12 published months); "
                          "pointing left: more affordable."
                          + (" Hollow dots: estimates, only where no official level exists. Diamonds: a second source, for "
                             "comparison only." if tier == "All data" else
                             " Capitals without an official € level are listed at the bottom."))
    out["missing"] = {c: ("no wage data yet" if shown[c].get("kg_latest") is not None else
                          "no official € level (see All data)" if tier == "Official" else "no € level yet")
                      for c in CITIES if c in members and c not in cities}
    return out


def v11_section4(data: dict, result: dict, tier: str, group: str) -> dict:
    """Home section 4 (prices since 2010 vs wages and inflation) ([S4: …], [Answer: prices since 2010]). The chart rows
    and the header counts follow the tier (an All-data index adds Tirana, as an estimate); medians and the conclusion
    stay Official."""
    members = list(data["groups"].loc[data["groups"]["group"] == group, "city"])

    def with_rise(shown: dict) -> dict:
        return {c: shown[c] for c in CITIES if c in members and shown[c].get("since_apartments") is not None
                and shown[c].get("since_wages") is not None and shown[c].get("salary_base_year") is not None}
    rises = with_rise(result["cities"]["Official"])
    rows = with_rise(result["cities"][tier])
    q = v11_questions(data, result, tier, group)
    out: dict = {"answer": merged_answer(q["q4_opening"], q["q4_line1"])}
    out["apartments_median"] = median_of([v["since_apartments"] for v in rises.values()])
    out["wages_median"] = median_of([v["since_wages"] for v in rises.values()])
    out["prices_median"] = median_of([v["since_prices"] for v in rises.values() if v.get("since_prices") is not None])
    def label(c: str, v: dict) -> str:
        since = "" if v["salary_base_year"] == 2010 else f"since {v['salary_base_year']}"
        if v.get("index_tier") == "All data":
            return c + (f", {since}" if since else "") + " (estimate)"
        return c + (f" ({since})" if since else "")
    out["cities"] = {c: {"label": label(c, v),
                         "apartments": (dax_round(v["since_apartments"]) - 100) / 100,
                         "wages": (dax_round(v["since_wages"]) - 100) / 100,
                         "prices": None if v.get("since_prices") is None else (dax_round(v["since_prices"]) - 100) / 100,
                         "estimate": int(v.get("index_tier") == "All data")}
                     for c, v in rows.items()}
    coverage = read("coverage.csv", None)
    status = coverage[coverage["measure"] == "price"].set_index("city")["status"]
    reasons = {"under review": "price under review", "not available": "no price source"}
    out["missing"] = {c: reasons.get(status.get(c), "no price history or net wage") for c in CITIES if c in members and c not in rows}
    if not rises:
        out["conclusion"] = "No capital in this group has a price history and a net wage yet."
    else:
        move = {c: (dax_round(v["since_apartments"]) - 100, dax_round(v["since_wages"]) - 100) for c, v in rises.items()}
        top = min(move, key=lambda c: (-move[c][0], c))
        low = min(move, key=lambda c: (move[c][0], c))
        name = lambda c: c + ("" if rises[c]["salary_base_year"] == 2010 else f" (since {rises[c]['salary_base_year']})")  # noqa: E731
        top_text = f"Biggest rise: {name(top)}, apartments {pct_text(move[top][0])} vs wages {pct_text(move[top][1])}."
        low_text = f" Smallest: {name(low)}, {pct_text(move[low][0])} vs {pct_text(move[low][1])}."
        out["conclusion"] = top_text if len(rises) == 1 else top_text + low_text
    out["how_to_read"] = ("Each capital from the first year with both a price history and a net wage (2010 unless named): green dot "
                          "apartment prices in euros, blue dot net wages, grey tick consumer prices. Green right of blue: apartments "
                          "rose faster than pay." + (" Hollow dots: estimates (All data)." if tier == "All data" else ""))
    return out


def v11_section5(data: dict, result: dict, tier: str, group: str) -> dict:
    """Home section 5 (the last 12 months, the group's common window) ([S5: …], [Answer: last 12 months])."""
    members = list(data["groups"].loc[data["groups"]["group"] == group, "city"])
    shown = result["cities"][tier]
    g = result["groups"][(tier, group)]
    q = v11_questions(data, result, tier, group)
    out: dict = {"answer": merged_answer(q["q5_opening"], q["q5_line1"]), "conclusion": q["q5_line2"],
                 "eur": g["change_eur"], "gold": g["change_gold"], "count": g["change_eur_n"],
                 "gold_price": g["change_gold_price"], "window_label": g["window_label"]}
    estimates = {c for c in g["window"]["eur"] if shown[c].get("window", "").endswith("(annual points)")
                 or shown[c].get("index_tier") == "All data"}
    out["cities"] = {c: {"eur": dax_round(g["window"]["eur"][c] * 100) / 100,
                         "gold": dax_round(g["window"]["gold"][c] * 100) / 100,
                         "estimate": c in estimates} for c in CITIES if c in g["window"]["eur"]}
    out["missing"] = {c: "no 12-month change" if tier == "All data" else "no 12-month change in Official data (see All data)"
                      for c in CITIES if c in members and c not in out["cities"]}
    out["how_to_read"] = (f"One 12-month window for every capital: {g['window_label'] or ''}, the latest quarter all of them have. "
                          "Green: the apartment price in euros; gold: the same price measured in gold (below zero: cheaper in gold)."
                          + (" Hollow bars: estimates (All data), each over its own period (see the tooltip)." if tier == "All data" else ""))
    return out


S6_GROUPS = [("EU", "EU membership", 1), ("non-EU", "EU membership", 0), ("NATO", "NATO membership", 1),
             ("non-NATO", "NATO membership", 0), ("uses the euro", "The euro", 1), ("non-euro", "The euro", 0)]


def v11_section6(data: dict, result: dict, tier: str, group: str) -> dict:
    """Home section 6 (groups), Official data for all capitals whatever the filters ([S6: …], [Answer: groups])."""
    q = v11_questions(data, result, tier, group)
    out: dict = {"answer": merged_answer(q["q6_opening"], q["q6_line1"])}
    groups = {}
    for name, block, member in S6_GROUPS:
        g = result["groups"][("Official", name)]
        count = g["price_in_gold_n"]
        groups[name] = {"block": block, "member": member, "label": f"{name} · {count} capital{'' if count == 1 else 's'}",
                        "gold": None if g["price_in_gold"] is None else (dax_round(g["price_in_gold"]) - 100) / 100,
                        "salaries": None if g["price_in_salaries"] is None else (dax_round(g["price_in_salaries"]) - 100) / 100}
    out["groups"] = groups
    euro, non_euro = (result["groups"][("Official", n)]["price_in_gold"] for n in ("uses the euro", "non-euro"))
    euro_line = None
    if euro is not None and non_euro is not None:
        a, b = dax_round(100 - euro), dax_round(100 - non_euro)
        neg = lambda v: (MINUS if v > 0 else "+" if v < 0 else "") + f"{abs(v):.0f}%"  # noqa: E731
        diff, pair = abs(a - b), f"({a:.0f}% vs {b:.0f}%)"
        euro_line = (f"Euro capitals: price in gold {neg(a)}, outside {neg(b)}." if not (a > 0 and b > 0)
                     else f"The euro made almost no difference {pair}." if diff < 5
                     else f"The euro made a small difference {pair}." if diff <= 15
                     else f"Euro capitals got {a:.0f}% cheaper in gold, {b:.0f}% outside.")
    out["euro_line"] = euro_line
    out["conclusion"] = (q["q6_line2"] or "") + (f" {euro_line}" if euro_line else "")
    out["how_to_read"] = ("Medians of each group\u2019s capitals, by membership today (Official data, whatever the filters say): the "
                          "change in gold and in salaries since the base year. Uses the euro: members and unilateral users "
                          "(Montenegro, Kosovo). A few cities each: a difference, not proof of cause.")
    out["joins"] = result["joins"]
    return out


V11_PROFILE_COLUMNS = [
    ("Profile: sentence", "sentence", "text"), ("Profile: kg value", "kg_value", "text"), ("Profile: kg note", "kg_note", "text"),
    ("Profile: years value", "years_value", "text"), ("Profile: years note", "years_note", "text"),
    ("Profile: 12-month value", "change_value", "text"), ("Profile: 12-month note", "change_note", "text"),
    ("Profile: rank value", "rank_value", "text"), ("Profile: rank note", "rank_note", "text"),
    ("Profile: chart note", "chart_note", "text"), ("Profile: wage source", "wage_source", "text"),
    ("Profile: confidence", "confidence", "text"),
]


def ordinal(n: int) -> str:
    return {1: "1st", 2: "2nd", 3: "3rd"}.get(n, f"{n}th")


def fraction_pct_text(value: float) -> str:
    """A change rounded to a whole percent: "+6%", "−21%", "0%" (no sign at zero)."""
    pct = dax_round(value * 100)
    return f"+{pct:.0f}%" if pct > 0 else f"{MINUS}{-pct:.0f}%" if pct < 0 else "0%"


def v11_profile(data: dict, result: dict, tier: str, city: str) -> dict:
    """The City profile page for one capital ([Profile: …]), written independently of the DAX. The group is always
    All capitals: the 12-month change uses the window all capitals share, ranks count every capital with a value."""
    cities = result["cities"][tier]
    c = cities[city]
    one = lambda v: f"{dax_round(v, 1):.1f}"  # noqa: E731
    estimate = c.get("level_tier") == "All data"
    missing = "no € level yet" if tier == "All data" else "no official € level (see All data)"
    out: dict = {"city": city, "estimate": estimate}

    if c.get("kg_latest") is not None:
        kb, kl = dax_round(c["kg_base"], 1), dax_round(c["kg_latest"], 1)
        direction = (f"down from {one(c['kg_base'])} kg in {c['level_base_year']}" if kl < kb
                     else f"up from {one(c['kg_base'])} kg in {c['level_base_year']}" if kl > kb
                     else f"the same as in {c['level_base_year']}")
        years = (f", and {one(c['years_avg_latest'])} years of average net pay ({one(c['years_avg_base'])} in {c['avg_base_year']})"
                 if c.get("years_avg_latest") is not None else "")
        sentence = f"A 70 m² apartment costs {one(c['kg_latest'])} kg of gold today, {direction}{years}."
        out["sentence"] = sentence + (" <span style='color:#9A7B45;'>(estimate)</span>" if estimate else "")
    elif c.get("price_in_gold") is not None:
        def words(index: float) -> str:
            change = dax_round(index) - 100
            return f"{-change:.0f}% less than" if change < 0 else f"{change:.0f}% more than" if change > 0 else "about the same as"
        sentence = f"In gold, a 70 m² apartment costs {words(c['price_in_gold'])} in {c['gold_base_year']}"
        if c.get("price_in_salaries") is not None:
            sentence += f"; in years of average net pay, {words(c['price_in_salaries'])} in {c['salary_base_year']}"
        sentence += ". No € level with a matching basis, so no kilograms."
        out["sentence"] = sentence + (" <span style='color:#9A7B45;'>(estimate)</span>" if c.get("index_tier") == "All data" else "")
    elif tier == "All data":
        out["sentence"] = f"No price data for {city} yet."
    else:
        out["sentence"] = f"No official price data for {city} that may be reused: switch to All data for estimates."

    has_kg = c.get("kg_latest") is not None
    out["kg_value"] = f"{one(c['kg_base'])} → {one(c['kg_latest'])}" if has_kg else "—"
    out["kg_note"] = (f"kg of gold for 70 m², {c['level_base_year']} → {c['level_latest_quarter']}" + (" (estimate)" if estimate else "")
                      if has_kg else missing)
    has_years = has_kg and c.get("years_avg_latest") is not None
    out["years_value"] = f"{one(c['years_avg_base'])} → {one(c['years_avg_latest'])}" if has_years else "—"
    if not has_kg:
        out["years_note"] = missing
    elif not has_years:
        out["years_note"] = "no wage data yet"
    else:
        note = f"years of average net pay for 70 m², {c['avg_base_year']} → {c['years_avg_latest_quarter']}"
        if c.get("years_min_latest") is not None:
            note += f" · minimum wage {one(c['years_min_base'])} → {one(c['years_min_latest'])}"
        out["years_note"] = note + (" (estimate)" if estimate else "")

    s5 = v11_section5(data, result, tier, "All capitals")
    row5 = s5["cities"].get(city)
    if row5 is None:
        out["change_value"] = "—"
        out["change_note"] = "no 12-month change" if tier == "All data" else "no 12-month change in Official data (see All data)"
        out["change_estimate"] = False
    else:
        if c.get("window", "").endswith("(annual points)"):
            year = int(c["window"].split(" to ")[1][:4])
            window = f"{year - 1} → {year} · estimate (All data), annual points"
        elif c.get("index_tier") == "All data":
            window = c["window"].replace(" to ", " → ") + " · estimate (All data), half-yearly survey index"
        else:
            window = s5["window_label"]
        out["change_value"] = fraction_pct_text(row5["eur"])
        out["change_note"] = f"in euros, {fraction_pct_text(row5['gold'])} in gold · {window}"
        out["change_estimate"] = bool(row5["estimate"])

    def rank(key: str) -> tuple[int | None, int]:
        values = {name: r[key] for name, r in cities.items() if r.get(key) is not None}
        own = values.get(city)
        return (None if own is None else sum(v < own for v in values.values()) + 1), len(values)

    kg_rank, kg_n = rank("kg_latest")
    years_rank, years_n = rank("years_avg_latest")
    out["rank_value"] = ordinal(kg_rank) if kg_rank else "—"
    out["rank_note"] = (f"not ranked: {missing}" if not kg_rank else f"least gold today, of {kg_n} capitals"
                        + (f" · {ordinal(years_rank)} of {years_n} in years of pay" if years_rank else ""))

    page = v11_page1(data, result, tier, "All capitals", city)
    if c.get("price_in_gold") is None:
        out["chart_note"] = f"{city} has no apartment price history in {'All data' if tier == 'All data' else 'Official data'}, so there is no line."
        out["chart_how_to_read"] = None
    else:
        out["chart_note"] = page["conclusion"]
        out["chart_how_to_read"] = (f"Both lines = 100 in {city}\u2019s {c['gold_base_year']} average. Gold above the apartment "
                                    "line: the apartment costs less gold than then.")

    salaries = read("salaries_annual.csv", None)
    wage_rows = salaries[(salaries["city"] == city) & (salaries["status"] == "available")]
    if len(wage_rows):
        latest_wage = wage_rows.loc[wage_rows["year"].idxmax()]
        # As [Profile: wage source]: any row of the latest year flagged is_calculated.
        calculated = bool(is_true(wage_rows.loc[wage_rows["year"] == latest_wage["year"], "is_calculated"]).any())
        out["wage_source"] = latest_wage["source_name"].split("; ")[-1] + ("; net calculated from gross" if calculated else "")
    else:
        out["wage_source"] = None

    ratings = data["confidence"]

    def rating(measure: str) -> str:
        rows = ratings[(ratings["city"] == city) & (ratings["measure"] == measure)]
        pick = rows[rows["tier"] == "all_data"] if tier == "All data" else rows.iloc[0:0]
        pick = pick if len(pick) and pick["confidence"].notna().any() else rows[rows["tier"] == "official"]
        value = pick["confidence"].iloc[0] if len(pick) else None
        return value if isinstance(value, str) and value else "not rated"

    out["confidence"] = (f"Price in gold: {rating('price in gold, 2010 = 100')}<br>Kg of gold: {rating('kg of gold per 70 m2')}"
                         f"<br>Years of pay: {rating('months of average net salary')}")

    # The price source, its type and basis ([Profile: price source]); for the preview, not in the EVALUATE.
    prices = data["prices"]
    own = prices[(prices["city"] == city) & (prices["source_role"] == "primary")]
    uses = {"headline"} | ({"gap fill"} if tier == "All data" else set())
    levels = own[own["line_use"].isin(uses) & (own["status"] == "available")]
    source = None
    if len(levels):
        latest = levels["period_start"].max()
        source = levels.loc[levels["period_start"] == latest, "level_source"].dropna()
        source = source.iloc[0] if len(source) else None
    index_uses = {"headline"} | ({"index gap fill"} if tier == "All data" else set())
    indexed = own[own["line_use"].isin(index_uses) & own["index_value"].notna()]
    basis, index_source = None, None
    if len(indexed):
        last = indexed[indexed["period_start"] == indexed["period_start"].max()].iloc[0]
        index_source = last["index_source"]
        source = source or index_source
        note = last["note"] if isinstance(last["note"], str) else ""
        basis = note.split("; index: ", 1)[1] if "; index: " in note else None
    badge_rows = own[is_true(own["is_headline"])]
    badge = "estimate (All data)" if estimate else (badge_rows["price_badge"].dropna().iloc[0] if len(badge_rows["price_badge"].dropna()) else "")
    out["price_source"] = (f"{source}<br>Type: {badge}" + (f"; {basis}" if basis else "")
                           + (f"<br>Index: {index_source}" if index_source and index_source != source else "")) if source else None
    return out


def v11_profile_rows(result: dict) -> dict[str, dict]:
    return {f"{tier} · {city}": v11_profile(result["inputs"], result, tier, city) for tier in V11_TIERS for city in CITIES}


# ---- Compare all capitals (hidden page, compare.md) ------------------------------------------------------------------

def headline_rating(ratings: pd.DataFrame, city: str, tier: str) -> str | None:
    """[Confidence] with no CityConfidence[measure] in context: price in gold, or the price index where price in gold
    has no Official rating; the All-data rating where All data is selected and one exists."""
    rows = ratings[ratings["city"] == city]

    def rating(measure: str, row_tier: str) -> str | None:
        found = rows.loc[(rows["measure"] == measure) & (rows["tier"] == row_tier), "confidence"].dropna()
        return found.iloc[0] if len(found) and isinstance(found.iloc[0], str) and found.iloc[0] else None

    measure = ("price index since 2010" if rating("price in gold, 2010 = 100", "official") is None
               and rating("price index since 2010", "official") is not None else "price in gold, 2010 = 100")
    return (rating(measure, "all_data") if tier == "All data" else None) or rating(measure, "official")


def change_from_index(index: float) -> float:
    """A change as the page shows it: the rounded index minus 100, as a fraction (53.1 → −0.47)."""
    return (dax_round(index) - 100) / 100


def compare_legend(result: dict, tier: str, city: str | None) -> str:
    """[Compare chart: legend] with the capital chosen in the page's picker."""
    if city is None:
        text = "Grey lines: every capital with a price history."
    elif result["cities"][tier][city].get("price_in_gold") is not None:
        estimate = " (estimate)" if result["cities"][tier][city].get("index_tier") == "All data" else ""
        text = f"Gold line: {city}{estimate}. Grey lines: the other capitals."
    else:
        text = f"{city} has no price history in {'All data' if tier == 'All data' else 'Official data'}; grey lines: the other capitals."
    return text + (" Dashed: estimate (All data)." if tier == "All data" else "")


def v11_compare(data: dict, result: dict, tier: str, highlight: str | None = "Skopje") -> dict:
    """The Compare all capitals page for one tier ([Compare: …], [Compare table: …]), all capitals, no group;
    the chart legend with `highlight` chosen in the picker (Skopje, its default)."""
    cities = result["cities"][tier]
    ranked = {c: dax_round(r["price_in_gold"]) for c, r in cities.items() if r.get("price_in_gold") is not None}
    estimate = ESTIMATE.format("(estimate)")

    def named(city: str) -> str:
        return city + (" " + estimate if cities[city].get("index_tier") == "All data" else "")

    out: dict = {"ranked": len(ranked)}
    if not ranked:
        out["answer"] = "No capital has a price history yet."
    else:
        order = list(ranked)  # city order breaks ties, as TOPN on city_sort does
        most = min(order, key=lambda c: (ranked[c], order.index(c)))
        least = max(order, key=lambda c: (ranked[c], -order.index(c)))
        cheaper = sum(v < 100 for v in ranked.values())
        most_text = f"{named(most)} most ({fraction_pct_text(change_from_index(ranked[most]))})"
        if cheaper == len(ranked):
            out["answer"] = (f"All {len(ranked)} capitals got cheaper in gold since their base year; {most_text}, "
                             f"{named(least)} least ({fraction_pct_text(change_from_index(ranked[least]))}).")
        else:
            rise = (f", biggest rise: {named(least)} ({fraction_pct_text(change_from_index(ranked[least]))})"
                    if ranked[least] > 100 else "")
            out["answer"] = (f"{cheaper} of {len(ranked)} capitals got cheaper in gold since their base year; "
                             f"biggest drop: {named(most)} ({fraction_pct_text(change_from_index(ranked[most]))}){rise}.")
    page = v11_page1(data, result, tier, "All capitals", None)
    not_ranked = page["not_ranked"]
    out["showing"] = ("Showing: " + ("All data (estimates marked)" if tier == "All data" else "Official data") + " · "
                      + (f"not shown: {not_ranked}" if not_ranked else f"all {len(ranked)} capitals"))
    later = page["later"]
    out["chart_base"] = "2010 average = 100" + (f" (later for {later})" if later else "")
    out["legend"] = compare_legend(result, tier, highlight)

    s5 = v11_section5(data, result, tier, "All capitals")["cities"]
    kg_later = [f"{c} {r['level_base_year']}" for c, r in cities.items()
                if r.get("kg_latest") is not None and r["level_base_year"] != 2010]
    years_later = [f"{c} {r['avg_base_year']}" for c, r in cities.items()
                   if r.get("kg_latest") is not None and r.get("years_avg_latest") is not None
                   and r["avg_base_year"] != r["level_base_year"]]
    window = result["groups"][(tier, "All capitals")]["window_label"]
    out["table_note"] = ("Then: the first year with a € level, " + (f"2010 unless noted ({', '.join(kg_later)})" if kg_later else "2010")
                         + (f"; for years of salary, the first year with a wage as well ({', '.join(years_later)})" if years_later else "")
                         + f". Last 12 months: {window}, the window all capitals share"
                         + (", estimates over their own period" if tier == "All data" else "")
                         + ". Click a column header to sort.")

    rows = {}
    for city, r in cities.items():
        has_kg = r.get("kg_latest") is not None
        row5 = s5.get(city)
        rows[city] = {
            "kg_then": r["kg_base"] if has_kg else None, "kg_now": r.get("kg_latest"),
            "years_then": r.get("years_avg_base") if has_kg and r.get("years_avg_latest") is not None else None,
            "years_now": r.get("years_avg_latest") if has_kg else None,
            "eur_12m": row5["eur"] if row5 else None, "gold_12m": row5["gold"] if row5 else None,
            "gold_since": change_from_index(r["price_in_gold"]) if r.get("price_in_gold") is not None else None,
            "confidence": headline_rating(data["confidence"], city, tier),
            "label": (f"{city} {fraction_pct_text(change_from_index(r['price_in_gold']))}"
                      if r.get("price_in_gold") is not None else None),
            "level_estimate": int(r.get("level_tier") == "All data"),
            "index_estimate": int(r.get("index_tier") == "All data"),
            "estimate_12m": int(bool(row5["estimate"])) if row5 else 0,
        }
    out["cities"] = rows
    return out


def v11_compare_chart_rows(result: dict, tier: str, highlight: str | None) -> list[dict]:
    """The rows the Compare chart's Deneb visual receives: one per capital and quarter with a price in gold."""
    rows = []
    for city, r in result["cities"][tier].items():
        if r.get("price_in_gold") is None:
            continue
        label = f"{city} {fraction_pct_text(change_from_index(r['price_in_gold']))}"
        base = f"{r['gold_base_year']} average = 100" + (" · estimate (All data)" if r.get("index_tier") == "All data" else "")
        for quarter, (_, in_gold) in sorted(r["_quarters"].items()):
            rows.append({"city": city, "QuarterStart": quarter.strftime("%Y-%m-%d"),
                         "Compare chart: price in gold": round(float(in_gold), 4),
                         "Compare chart: highlight": int(city == highlight),
                         "Compare chart: estimate": int(r.get("index_tier") == "All data"),
                         "Compare chart: label": label, "Compare chart: base label": base,
                         "Confidence": headline_rating(result["inputs"]["confidence"], city, tier)})
    return rows


def v11_compare_rows(result: dict) -> dict[str, dict]:
    return {f"{tier} · {city}": values for tier in V11_TIERS
            for city, values in v11_compare(result["inputs"], result, tier)["cities"].items()}


# ---- FAQ (hidden page Questions & answers, faq.md) -----------------------------------------------------------------

def v11_faq(result: dict) -> dict:
    """The live numbers in the FAQ answers ([FAQ: …]): always Official data, all capitals."""
    data = result["inputs"]
    cities = result["cities"]["Official"]
    gold = read("gold.csv", None)
    weeks = gold[gold["period_type"] == "week"].sort_values("period_start")
    week = weeks.iloc[-1]
    as_of = pd.Timestamp(gold["value_date"].max())
    gold_2010 = data["gold_year"][2010]
    signed = lambda index: fraction_pct_text(change_from_index(index))  # noqa: E731
    one = lambda value: f"{dax_round(value, 1):.1f}"  # noqa: E731
    quarter = lambda start: f"Q{(start.month - 1) // 3 + 1} {start.year}"  # noqa: E731

    page = v11_page1(data, result, "Official", "All capitals", None)
    group = result["groups"][("Official", "All capitals")]
    out = {
        "gold_2010": f"€{dax_round(gold_2010 / 100) * 100:,.0f}",
        "gold_week": f"€{dax_round(week['eur_per_kg'] / 100) * 100:,.0f}",
        "gold_as_of": f"{as_of.day} {as_of:%b %Y}",
        "gold_multiple": one(week["eur_per_kg"] / gold_2010),
        "median_in_gold": signed(group["price_in_gold"]),
        "cheaper": (f"all {group['price_in_gold_n']}" if group["cheaper_in_gold"] == group["price_in_gold_n"]
                    else f"{group['cheaper_in_gold']} of {group['price_in_gold_n']}"),
        "median_rise": signed(page["apartment_latest"]),
        "gold_rise": signed(page["gold_latest"]),
        "median_period": page["last_quarter"],
        "window": group["window_label"],
    }
    bucharest = cities["Bucharest"]
    latest = bucharest["latest_index_quarter"]
    bucharest_eur = bucharest["_quarters"][latest][0]
    out["bucharest_question"] = ("Why is Bucharest down in euros?" if dax_round(bucharest_eur) < 100
                                 else "Why has Bucharest risen so little in euros?")
    out["bucharest_eur"] = signed(bucharest_eur)
    out["bucharest_gold"] = signed(bucharest["price_in_gold"])
    out["bucharest_quarter"] = quarter(latest)

    prices = data["prices"]
    levels = {}
    for city, r in cities.items():
        if r.get("kg_latest") is None:
            continue
        own = prices[(prices["city"] == city) & (prices["line_use"] == "headline") & (prices["status"] == "available")]
        last = own.sort_values("period_start").iloc[-1]
        annual = last["display_basis"] == "annual average"
        levels[city] = (last["eur_per_m2_year_avg"] if annual else last["eur_per_m2"], last["period_start"])
    eur, start = levels["Ljubljana"]
    rank = sum(v > eur for v, _ in levels.values()) + 1
    out["ljubljana_eur"] = f"€{dax_round(eur):,.0f}"
    out["ljubljana_quarter"] = quarter(start)
    out["ljubljana_rank"] = "the highest" if rank == 1 else f"the {ordinal(rank)} highest"
    out["ljubljana_kg"] = one(cities["Ljubljana"]["kg_latest"])
    out["ljubljana_years"] = one(cities["Ljubljana"]["years_avg_latest"])

    later = [f"{c} {r['gold_base_year']}" for c, r in cities.items()
             if r.get("price_in_gold") is not None and r["gold_base_year"] > 2010]
    out["later_bases"] = later[0] if len(later) == 1 else ", ".join(later[:-1]) + " and " + later[-1] if later else ""

    gap = prices[(prices["line_use"] == "gap fill") & (prices["status"] == "available")]
    names = sorted(gap["city"].unique())
    out["estimate_cities"] = names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]

    ratings = {c: headline_rating(data["confidence"], c, "Official") for c in CITIES}
    counts = {level: sum(v == level for v in ratings.values()) for level in ("High", "Medium", "Low")}
    out["confidence_counts"] = f"{counts['High']} High, {counts['Medium']} Medium and {counts['Low']} Low"
    out["rated"] = str(sum(counts.values()))

    sources = read("sources.csv", None)
    # As the Sources query in Power Query: cross-check-only publishers (MPGI) are not shown, so not counted.
    sources = sources[sources["used_for"] != "price cross-check"]
    official = set(sources.loc[sources["tier"] == "official", "publisher"])
    out["official_publishers"] = str(len(official))
    out["all_data_publishers"] = str(len(set(sources.loc[sources["tier"] == "all_data", "publisher"]) - official))
    out["latest_quarter"] = quarter(max(r["latest_index_quarter"] for r in cities.values() if "latest_index_quarter" in r))
    return out


V11_FAQ_COLUMNS = [
    ("FAQ: gold 2010", "gold_2010", "text"), ("FAQ: gold latest week", "gold_week", "text"),
    ("FAQ: gold as of", "gold_as_of", "text"), ("FAQ: gold multiple", "gold_multiple", "text"),
    ("FAQ: median in gold", "median_in_gold", "text"), ("FAQ: cheaper in gold", "cheaper", "text"),
    ("FAQ: median apartment rise", "median_rise", "text"), ("FAQ: gold rise", "gold_rise", "text"),
    ("FAQ: median period", "median_period", "text"), ("FAQ: 12-month window", "window", "text"),
    ("FAQ: Bucharest question", "bucharest_question", "text"), ("FAQ: Bucharest in euros", "bucharest_eur", "text"),
    ("FAQ: Bucharest in gold", "bucharest_gold", "text"), ("FAQ: Bucharest quarter", "bucharest_quarter", "text"),
    ("FAQ: Ljubljana € per m²", "ljubljana_eur", "text"), ("FAQ: Ljubljana quarter", "ljubljana_quarter", "text"),
    ("FAQ: Ljubljana rank", "ljubljana_rank", "text"), ("FAQ: Ljubljana kg", "ljubljana_kg", "text"),
    ("FAQ: Ljubljana years", "ljubljana_years", "text"), ("FAQ: later base cities", "later_bases", "text"),
    ("FAQ: estimate cities", "estimate_cities", "text"), ("FAQ: confidence counts", "confidence_counts", "text"),
    ("FAQ: rated capitals", "rated", "text"), ("FAQ: official publishers", "official_publishers", "text"),
    ("FAQ: all-data publishers", "all_data_publishers", "text"), ("FAQ: latest price quarter", "latest_quarter", "text"),
]
V11_COMPARE_COLUMNS = [("Compare: answer", "answer", "text"), ("Compare: showing", "showing", "text"),
                       ("Compare chart: base", "chart_base", "text"), ("Compare: table note", "table_note", "text"),
                       ("Compare chart: legend", "legend", "text")]
V11_COMPARE_CITY_COLUMNS = [
    ("Compare table: kg then", "kg_then", 1), ("Compare table: kg now", "kg_now", 1),
    ("Compare table: years then", "years_then", 1), ("Compare table: years now", "years_now", 1),
    ("Compare table: 12 months in €", "eur_12m", "pct"), ("Compare table: 12 months in gold", "gold_12m", "pct"),
    ("Compare table: in gold since base year", "gold_since", "pct"), ("Compare table: confidence", "confidence", "text"),
    ("Compare chart: label", "label", "text"), ("Compare table: level is estimate", "level_estimate", 0),
    ("Compare table: index is estimate", "index_estimate", 0), ("Compare table: 12 months is estimate", "estimate_12m", 0),
]


V11_SECTION3_COLUMNS = [
    ("S3: cities with years", "ranked", 0), ("S3: cities with fewer years", "fewer", 0),
    ("S3: years base median", "base_median", 1), ("S3: median change", "median_change", 1), ("Years of average salary (latest), group median", "latest_median", 1),
    ("S3: minimum base median", "min_base", 1), ("S3: minimum latest median", "min_latest", 1),
    ("Answer: years of salary", "answer", "text"), ("S3: conclusion", "conclusion", "text"),
    ("How to read: years of salary", "how_to_read", "text"),
]
V11_SECTION4_COLUMNS = [
    ("S4: apartments median", "apartments_median", 1), ("S4: wages median", "wages_median", 1),
    ("S4: consumer prices median", "prices_median", 1), ("Answer: prices since 2010", "answer", "text"),
    ("S4: conclusion", "conclusion", "text"),
]
V11_SECTION5_COLUMNS = [
    ("12-month change in €, group median", "eur", "pct"), ("12-month change in gold, group median", "gold", "pct"),
    ("Cities with 12-month change", "count", 0), ("12-month common window", "window_label", "text"),
    ("Answer: last 12 months", "answer", "text"), ("Q5: line 2", "conclusion", "text"),
    ("How to read: last 12 months", "how_to_read", "text"),
]
V11_SECTION6_COLUMNS = [("Answer: groups", "answer", "text"), ("S6: conclusion", "conclusion", "text"),
                        ("How to read: groups", "how_to_read", "text")]
V11_SECTION6_GROUP_COLUMNS = [("S6: row label", "label", "text"), ("S6: gold change", "gold", "pct"),
                              ("S6: salaries change", "salaries", "pct")]
V11_SECTION4_CITY_COLUMNS = [("S4: city label", "label", "text"), ("S4: apartments change", "apartments", "pct"),
                             ("S4: wages change", "wages", "pct"), ("S4: consumer prices change", "prices", "pct"),
                             ("S4: is estimate", "estimate", 0)]
V11_SECTION5_CITY_COLUMNS = [("S5: € change", "eur", "pct"), ("S5: gold change", "gold", "pct"), ("S5: is estimate", "estimate", 0),
                             ("S5 check: matches common window", "matches", 0)]
V11_SECTION6_VIEWS = [("Official · All capitals", "Official", "All capitals"), ("All data · EU", "All data", "EU")]
V11_SECTION5_CITY_VIEWS = [("Official · All capitals", "Official", "All capitals"), ("All data · All capitals", "All data", "All capitals")]
SECTION_FUNCTIONS = {3: v11_section3, 4: v11_section4, 5: v11_section5, 6: v11_section6}
SECTION_COLUMNS = {3: V11_SECTION3_COLUMNS, 4: V11_SECTION4_COLUMNS, 5: V11_SECTION5_COLUMNS, 6: V11_SECTION6_COLUMNS}
SECTION_VIEWS = {3: V11_SECTION_VIEWS, 4: V11_SECTION_VIEWS, 5: V11_SECTION_VIEWS, 6: V11_SECTION6_VIEWS}


def v11_section_city_rows(result: dict, kind: str) -> dict[str, dict]:
    """Per-city chart values, All capitals in both tiers ("Official · Belgrade"): section 4 or section 5."""
    data = result["inputs"]
    rows = {}
    if kind == "section 4 cities":
        for tier in ("Official", "All data"):
            for city, values in v11_section4(data, result, tier, "All capitals")["cities"].items():
                rows[f"{tier} · {city}"] = values
        return rows
    for label, tier, group in V11_SECTION5_CITY_VIEWS:
        for city, values in v11_section5(data, result, tier, group)["cities"].items():
            # The chart must show the common-window change: the DAX check column is 1 on every row.
            rows[f"{tier} · {city}"] = {**values, "estimate": int(values["estimate"]), "matches": 1}
    return rows



V11_SECTION2_COLUMNS = [
    ("Cities with kg of gold", "ranked", 0), ("S2: cities with fewer kg", "fewer", 0),
    ("Kg of gold (base year), group median", "base_median", 2), ("Kg of gold (latest), group median", "latest_median", 2),
    ("Answer: kilograms of gold", "answer", "text"), ("S2: conclusion", "conclusion", "text"),
    ("How to read: kilograms of gold", "how_to_read", "text"),
]


V11_CITY_COLUMNS = [  # (EVALUATE column, key, decimals or "pct"/"text")
    ("Level base year", "level_base_year", "year"), ("Kg of gold per 70 m² (base year)", "kg_base", 2),
    ("Kg of gold per 70 m² (latest)", "kg_latest", 2),
    ("Years of average net salary per 70 m² (base year)", "years_avg_base", 1),
    ("Years of average net salary per 70 m² (latest)", "years_avg_latest", 1),
    ("Years of minimum net salary per 70 m² (base year)", "years_min_base", 1),
    ("Years of minimum net salary per 70 m² (latest)", "years_min_latest", 1),
    ("12-month change in €", "change_eur", "pct"), ("12-month change in gold", "change_gold", "pct"),
    ("12-month change in salaries", "change_salaries", "pct"), ("€ level tier", "level_tier", "text"),
    ("Dumbbell second source", "second_kg", 2), ("Dumbbell second source label", "second_label", "text"),
]
V11_GROUP_COLUMNS = [
    ("Price in gold (latest), group median", "price_in_gold", 1), ("Price in salaries (latest), group median", "price_in_salaries", 1),
    ("Kg of gold (latest), group median", "kg_latest", 2), ("Years of average salary (latest), group median", "years_avg_latest", 1),
    ("12-month change in €, group median", "change_eur", "pct"), ("Cities cheaper in gold", "cheaper_in_gold", 0),
    ("Cities where apartments beat wages", "beat_wages", 0), ("Group gap in gold", "gap_gold", 1),
    ("Group gap in salaries", "gap_salaries", 1),
]
V11_HOME_COLUMNS = [
    ("Home: kg drop city", "kg_city", "text"), ("Home: kg drop base", "kg_base", 2), ("Home: kg drop latest", "kg_latest", 2),
    ("Home: kg drop base year", "kg_base_year", "year"), ("Home: price rise city", "rise_city", "text"),
    ("Home: price rise apartments", "rise_apartments", 1), ("Home: price rise wages", "rise_wages", 1),
    ("Home: price rise base year", "rise_base_year", "year"),
    ("Home: kg base median", "kg_base_median", 2), ("Home: kg latest median", "kg_latest_median", 2),
    ("Home: kg cities", "kg_cities", 0), ("Home: kg later base", "kg_later", "text"),
    ("Home: years base median", "years_base_median", 1), ("Home: years latest median", "years_latest_median", 1),
    ("Home: years cities", "years_cities", 0), ("Home: years later base", "years_later", "text"),
    ("Home: 12-month € median", "change_eur_median", "pct"), ("Home: 12-month gold median", "change_gold_median", "pct"),
    ("Home: 12-month gold price median", "change_gold_price_median", "pct"), ("Home: 12-month cities", "change_cities", 0),
    *((f"Home: strip {part} {n}", f"strip_{part}_{n}", "text") for n in (1, 2, 3) for part in ("number", "line", "note")),
]
V11_QUESTIONS_VIEWS = [("Official · All capitals", "Official", "All capitals"), ("All data · All capitals", "All data", "All capitals"),
                       ("Official · EU", "Official", "EU"), ("All data · EU", "All data", "EU")]
V11_QUESTIONS_COLUMNS = [
    ("Q: estimate cities", "estimate_cities", "text"), ("Section showing", "showing", "text"),
    ("Q: cities with price in salaries", "salary_cities", 0), ("Q: cities where wages rose faster", "wages_faster", 0),
    ("Q: cities where wages rose slower", "wages_slower", 0), ("Q: cities about even", "even_names", "text"),
    *((column, key, "text") for n in range(1, 7) for column, key in
      ((f"Q{n}: opening", f"q{n}_opening"), (f"Q{n}: line 1", f"q{n}_line1"), (f"Q{n}: line 2", f"q{n}_line2"),
       *(((f"Q{n}: changed by All data", f"q{n}_tag"),) if n in (2, 3, 4, 5) else ()))),
]
V11_PAGE1_COLUMNS = [
    ("Cities with price in gold", "ranked", 0), ("Cities cheaper in gold", "cheaper", 0),
    ("Price in gold (latest), group median", "median", 1), ("P1: last quarter label", "last_quarter", "text"),
    ("P1: apartment latest", "apartment_latest", 1), ("P1: gold latest", "gold_latest", 1),
    ("P1 chart: series", "series", "text"), ("P1: later base cities", "later", "text"),
    ("Answer: gold or apartment", "answer", "text"), ("P1: conclusion", "conclusion", "text"),
    ("How to read: gold or apartment", "how_to_read", "text"), ("P1: not ranked", "not_ranked", "text"),
]
V11_JOIN_COLUMNS = [
    ("Join growth before", "before", "pct1"), ("Join growth after", "after", "pct1"),
    ("Non-joiners growth before", "non_before", "pct1"), ("Non-joiners growth after", "non_after", "pct1"),
    ("Non-joiners compared", "non_joiners", 0),
]


def v11_text(value, kind) -> str:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return "-"
    if kind == "text":
        return str(value)
    if kind == "year":
        return str(int(value))
    if kind in ("pct", "pct1"):
        places = 0 if kind == "pct" else 1
        rounded = dax_round(value * 100, places)
        return "0%" if rounded == 0 else f"{rounded:+.{places}f}%".replace("-", MINUS)
    return f"{dax_round(value, kind):,.{kind}f}"


def v11_tables(result: dict) -> dict[str, list[tuple[str, str, str]]]:
    """(row key, column, shown value) per expected table: cities per tier, groups per tier, joins."""
    tables: dict[str, list] = {}
    for tier in V11_TIERS:
        tables[f"v1.1 cities, {tier}"] = [(city, column, v11_text(result["cities"][tier][city].get(key), kind))
                                          for city in CITIES for column, key, kind in V11_CITY_COLUMNS]
        tables[f"v1.1 groups, {tier}"] = [(group, column, v11_text(g.get(key), kind))
                                          for (t, group), g in result["groups"].items() if t == tier
                                          for column, key, kind in V11_GROUP_COLUMNS]
    home = v11_home(result)
    tables["v1.1 home"] = [("Home", column, v11_text(home.get(key), kind)) for column, key, kind in V11_HOME_COLUMNS]
    data = result["inputs"]
    tables["v1.1 page 1"] = [(label, column, v11_text(v11_page1(data, result, tier, group, city).get(key), kind))
                             for label, tier, group, city in V11_PAGE1_VIEWS for column, key, kind in V11_PAGE1_COLUMNS]
    tables["v1.1 questions"] = [(label, column, v11_text(v11_questions_view(data, result, tier, group).get(key), kind))
                                for label, tier, group in V11_QUESTIONS_VIEWS for column, key, kind in V11_QUESTIONS_COLUMNS]
    tables["v1.1 section 2"] = [(label, column, v11_text(v11_section2(data, result, tier, group).get(key), kind))
                                for label, tier, group in V11_SECTION2_VIEWS for column, key, kind in V11_SECTION2_COLUMNS]
    for n, function in SECTION_FUNCTIONS.items():
        tables[f"v1.1 section {n}"] = [(label, column, v11_text(function(data, result, tier, group).get(key), kind))
                                       for label, tier, group in SECTION_VIEWS[n] for column, key, kind in SECTION_COLUMNS[n]]
    tables["v1.1 section 4 cities"] = [(city, column, v11_text(values.get(key), kind))
                                       for city, values in v11_section_city_rows(result, "section 4 cities").items()
                                       for column, key, kind in V11_SECTION4_CITY_COLUMNS]
    tables["v1.1 section 5 cities"] = [(city, column, v11_text(values.get(key), kind))
                                       for city, values in v11_section_city_rows(result, "section 5 cities").items()
                                       for column, key, kind in V11_SECTION5_CITY_COLUMNS]
    tables["v1.1 section 6 groups"] = [(name, column, v11_text(values.get(key), kind))
                                       for name, values in v11_section6(data, result, "Official", "All capitals")["groups"].items()
                                       for column, key, kind in V11_SECTION6_GROUP_COLUMNS]
    tables["v1.1 city profile"] = [(key, column, v11_text(values.get(field), kind))
                                   for key, values in v11_profile_rows(result).items()
                                   for column, field, kind in V11_PROFILE_COLUMNS]
    tables["v1.1 compare"] = [(tier, column, v11_text(v11_compare(data, result, tier).get(key), kind))
                              for tier in V11_TIERS for column, key, kind in V11_COMPARE_COLUMNS]
    tables["v1.1 compare cities"] = [(key, column, v11_text(values.get(field), kind))
                                     for key, values in v11_compare_rows(result).items()
                                     for column, field, kind in V11_COMPARE_CITY_COLUMNS]
    faq = v11_faq(result)
    tables["v1.1 faq"] = [("FAQ", column, v11_text(faq.get(key), kind)) for column, key, kind in V11_FAQ_COLUMNS]
    tables["v1.1 joins"] = [(j["join"], column, v11_text(j.get(key), kind))
                            for j in result["joins"] for column, key, kind in V11_JOIN_COLUMNS]
    return tables


def v11_compare_dax(export: pd.DataFrame, path: Path, ref: str | None) -> list[dict] | None:
    """A v1.1 EVALUATE (cities with a "Data tier" column, groups, or joins), compared at full precision.
    Returns None when the export is not one of them."""
    columns = set(export.columns)
    if "Data tier" in columns and "city" in columns:
        kind, key_column, spec = "cities", "city", V11_CITY_COLUMNS
    elif "Page" in columns and "Home: strip number 1" in columns:
        kind, key_column, spec = "home", "Page", V11_HOME_COLUMNS
    elif "Page 1 view" in columns:
        kind, key_column, spec = "page 1", "Page 1 view", V11_PAGE1_COLUMNS
    elif "Questions view" in columns:
        kind, key_column, spec = "questions", "Questions view", V11_QUESTIONS_COLUMNS
    elif "Section 2 view" in columns:
        kind, key_column, spec = "section 2", "Section 2 view", V11_SECTION2_COLUMNS
    elif any(f"Section {n} view" in columns for n in SECTION_FUNCTIONS):
        number = next(n for n in SECTION_FUNCTIONS if f"Section {n} view" in columns)
        kind, key_column, spec = f"section {number}", f"Section {number} view", SECTION_COLUMNS[number]
    elif "Section 4 city" in columns:
        kind, key_column, spec = "section 4 cities", "Section 4 city", V11_SECTION4_CITY_COLUMNS
    elif "Section 5 city" in columns:
        kind, key_column, spec = "section 5 cities", "Section 5 city", V11_SECTION5_CITY_COLUMNS
    elif "Compare view" in columns:
        kind, key_column, spec = "compare", "Compare view", V11_COMPARE_COLUMNS
    elif "Compare city" in columns:
        kind, key_column, spec = "compare cities", "Compare city", V11_COMPARE_CITY_COLUMNS
    elif "FAQ" in columns and "FAQ: gold 2010" in columns:
        kind, key_column, spec = "faq", "FAQ", V11_FAQ_COLUMNS
    elif "Profile city" in columns:
        kind, key_column, spec = "city profile", "Profile city", V11_PROFILE_COLUMNS
    elif "Section 6 group" in columns:
        kind, key_column, spec = "section 6 groups", "Section 6 group", V11_SECTION6_GROUP_COLUMNS
    elif "Data tier" in columns and "Group" in columns:
        kind, key_column, spec = "groups", "Group", V11_GROUP_COLUMNS
    elif "Join" in columns:
        kind, key_column, spec = "joins", "Join", V11_JOIN_COLUMNS
    else:
        return None
    result = v11_recompute(ref)
    compared = [(column, key) for column, key, _ in spec if column in columns]
    if not compared:
        raise ExportError(f"v1.1 {kind} result without any column to compare ({sorted(columns)})")
    if kind not in ("joins", "home", "page 1", "questions", "city profile", "compare", "compare cities", "faq") \
            and not kind.startswith("section"):
        unknown = sorted(set(export["Data tier"]) - set(V11_TIERS))
        if unknown:
            raise ExportError(f"unknown Data tier {unknown}; expected {list(V11_TIERS)}")
    print(f"{path.name}: v1.1 {kind} EVALUATE; {len(compared)} columns compared at full precision.\n")
    rows = []
    for _, line in export.iterrows():
        if kind == "cities":
            ours_row = result["cities"][line["Data tier"]].get(line["city"], {})
        elif kind == "home":
            ours_row = v11_home(result)
        elif kind == "page 1":
            view = next((v for v in V11_PAGE1_VIEWS if v[0] == line["Page 1 view"]), None)
            if view is None:
                raise ExportError(f"unknown Page 1 view {line['Page 1 view']!r}; expected {[v[0] for v in V11_PAGE1_VIEWS]}")
            ours_row = v11_page1(result["inputs"], result, *view[1:])
        elif kind == "questions":
            view = next((v for v in V11_QUESTIONS_VIEWS if v[0] == line["Questions view"]), None)
            if view is None:
                raise ExportError(f"unknown Questions view {line['Questions view']!r}; expected {[v[0] for v in V11_QUESTIONS_VIEWS]}")
            ours_row = v11_questions_view(result["inputs"], result, *view[1:])
        elif kind == "section 2":
            view = next((v for v in V11_SECTION2_VIEWS if v[0] == line["Section 2 view"]), None)
            if view is None:
                raise ExportError(f"unknown Section 2 view {line['Section 2 view']!r}; expected {[v[0] for v in V11_SECTION2_VIEWS]}")
            ours_row = v11_section2(result["inputs"], result, *view[1:])
        elif kind in ("section 3", "section 4", "section 5", "section 6"):
            number = int(kind[-1])
            view = next((v for v in SECTION_VIEWS[number] if v[0] == line[key_column]), None)
            if view is None:
                raise ExportError(f"unknown {key_column} {line[key_column]!r}; expected {[v[0] for v in SECTION_VIEWS[number]]}")
            ours_row = SECTION_FUNCTIONS[number](result["inputs"], result, *view[1:])
        elif kind in ("section 4 cities", "section 5 cities"):
            ours_row = v11_section_city_rows(result, kind).get(line[key_column], {})
        elif kind == "city profile":
            ours_row = v11_profile_rows(result).get(line[key_column], {})
        elif kind == "compare":
            if line[key_column] not in V11_TIERS:
                raise ExportError(f"unknown Compare view {line[key_column]!r}; expected {list(V11_TIERS)}")
            ours_row = v11_compare(result["inputs"], result, line[key_column])
        elif kind == "compare cities":
            ours_row = v11_compare_rows(result).get(line[key_column], {})
        elif kind == "faq":
            ours_row = v11_faq(result)
        elif kind == "section 6 groups":
            ours_row = v11_section6(result["inputs"], result, "Official", "All capitals")["groups"].get(line[key_column], {})
        elif kind == "groups":
            ours_row = result["groups"].get((line["Data tier"], line["Group"]), {})
        else:
            ours_row = next((j for j in result["joins"] if j["join"] == line["Join"]), {})
        for column, key in compared:
            ours = ours_row.get(key)
            rows.append({"source": f"{path.name} ({line.get('Data tier', kind)})", "city": line[key_column],
                         "metric": column, "expected": line[column] or "blank",
                         "recomputed": "blank" if ours is None else ours, "match": same(line[column], ours)})
    return rows


V11_EXPECTED_FILE = ROOT / "powerbi" / "smoke-test-v1.1.md"


def v11_expected() -> dict[str, dict[tuple[str, str], str]]:
    """Expected tables from powerbi/smoke-test-v1.1.md: a '## <table>' heading, then a markdown table whose first
    column is the row key (city, group or join)."""
    found: dict[str, dict] = {}
    if not V11_EXPECTED_FILE.exists():
        return found
    table, header = None, None
    for line in V11_EXPECTED_FILE.read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            table, header = line[3:].strip(), None
        elif table and line.startswith("|"):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if header is None:
                header = cells
            elif not set("".join(cells)) <= set("-: "):
                found.setdefault(table, {}).update({(cells[0], column): value
                                                    for column, value in zip(header[1:], cells[1:])})
    return found


def v11_rows(ref: str | None) -> list[dict]:
    expected = v11_expected()
    rows = []
    for table, values in v11_tables(v11_recompute(ref)).items():
        for key, column, ours in values:
            want = expected.get(table, {}).get((key, column), "(not in smoke-test-v1.1.md)")
            rows.append({"source": table, "city": key, "metric": column, "expected": want, "recomputed": ours,
                         "match": normalise(want) == normalise(ours)})
    return rows


def v11_expected_markdown(ref: str | None) -> str:
    """The expected tables for powerbi/smoke-test-v1.1.md (python qa/check_headlines.py --print-v11)."""
    out = []
    for table, values in v11_tables(v11_recompute(ref)).items():
        keys = list(dict.fromkeys(key for key, _, _ in values))
        columns = list(dict.fromkeys(column for _, column, _ in values))
        cell = {(key, column): value for key, column, value in values}
        first = ("tier" if table == "v1.1 compare" else "page" if table == "v1.1 faq" else "join" if "joins" in table else "group" if "groups" in table else "page" if "home" in table
                 else "group" if "section 6 groups" in table else "city" if table.endswith("cities")
                 else "view" if ("page 1" in table or "section" in table or "questions" in table) else "city")
        out += [f"## {table}", "", "| " + " | ".join([first, *columns]) + " |",
                "|" + "---|" * (len(columns) + 1)]
        out += ["| " + " | ".join([key, *(cell[(key, c)] for c in columns)]) + " |" for key in keys]
        out.append("")
    return "\n".join(out)

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--ref", help="read data/processed as committed at this git ref")
    parser.add_argument("--dax", type=Path, help="TSV with one or more EVALUATE results pasted from DAX query view, each with its header row")
    parser.add_argument("--all", action="store_true", help="list every value, not only the mismatches")
    parser.add_argument("--print-v11", action="store_true",
                        help="print the v1.1 expected tables (for powerbi/smoke-test-v1.1.md) and stop")
    args = parser.parse_args()
    if args.print_v11:
        print(v11_expected_markdown(args.ref))
        return 0
    if args.dax:
        try:
            rows, skipped = compare_dax(args.dax, args.ref)
        except ExportError as error:
            print(f"Not compared: {error}")
            return 2
    else:
        skipped = []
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
        if args.ref is None or "line_use" in read("apartment_prices.csv", args.ref):
            rows += v11_rows(args.ref)

    if not rows:
        print("Nothing to compare: no values were read.")
        return 2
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
    if skipped:
        print(f"\nNot compared: {', '.join(skipped)} (see the messages above).")
        return 2
    return 1 if len(mismatches) else 0


if __name__ == "__main__":
    sys.exit(main())
