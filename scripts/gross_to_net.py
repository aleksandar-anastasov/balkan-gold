"""Gross-to-net calculator and its validation against official net figures.

Rules come from data/curated/tax_parameters.csv, the second documented exception to "Nothing manual" (CLAUDE.md):
one row per country per period the rules were in force, each traced to a law, gazette or official ministry or
tax-authority page. Scope: a single employee, no dependants, standard rates, monthly pay. A period without a row
is not calculated: the build shows it as "pending", never a guess.

Calculation for one month (amounts per month, in the row's currency):
    contributions = employee_contribution_rate x gross, the base clamped to [contribution_base_min, _max] if set,
                    less contribution_relief_schedule(gross) (relief for low wages, e.g. Croatia from 2024),
                    plus contribution_fixed (a flat monthly contribution, e.g. Slovenia's health contribution)
    allowance     = personal_allowance + allowance_schedule(gross)       (schedule: allowances that fall with income)
    tax base      = (gross - contributions if tax_base is "gross_less_contributions" else gross) - allowance
    tax           = progressive brackets on the tax base ("0:0.10" or "0:0.10;90000:0.18")
                    - tax_credit_schedule(gross - contributions), not below zero, then plus surtax_rate x tax
    levy          = levy_brackets on gross - contributions (e.g. Greece's solidarity contribution)
    net           = gross - contributions - tax - levy
Schedules are points "income:amount;income:amount", linear between points and flat beyond the ends.
covers_minimum_wage = false marks rows whose rules miss a minimum-wage-only provision: the build leaves the net
minimum wage pending for them, and the legal-minimum check skips them.

Validation (run as a script, after the fetchers and before the builds):
    - average wages: the official gross of each month (fetch_gross_wages.py) is turned into net and the annual
      average compared with the official net annual average (MK, RS, ME, HR, SI; BA has no wage source yet);
    - minimum wages: Eurostat's gross minimum wage (national currency) turned into net and compared with the legally
      set net minimum wage where the tax row gives one (MK, RS, ME);
    - model wages (BG, RO, EL with no official net wage series; HR and SI as a second check): Eurostat's tax-benefit model gross at 100% of the
      average wage (earn_nt_net, national currency) turned into net, month by month, against the model's own net.
Croatia's official average net is compared for information only (OFFICIAL_NET_INFO): it includes dependant
allowances, lower local rates and youth relief, which a single Zagreb earner does not have.
A gap = calculated / official - 1. Above WARN it is listed as a warning in the QA report; above STOP the run stops
(exit 1) and nothing is written. Years or half-years without tax rows are listed as pending.

Output: data/processed/net_validation.csv (one row per country, check and period)
"""

from __future__ import annotations

import re
import sys
from dataclasses import dataclass

import pandas as pd

from common import CURATED_DIR, PROCESSED_DIR, CheckFailed, check, log, run_date, setup_logging, write_processed

TAX_FILE = CURATED_DIR / "tax_parameters.csv"
TAX_COLUMNS = ["country_code", "valid_from", "valid_to", "currency", "employee_contribution_rate",
               "contribution_base_min", "contribution_base_max", "tax_base", "personal_allowance", "tax_brackets",
               "surtax_rate", "allowance_schedule", "tax_credit_schedule", "levy_brackets", "contribution_relief_schedule",
               "contribution_fixed", "covers_minimum_wage",
               "legal_net_minimum_wage", "legal_net_minimum_wage_basis", "legal_source", "source_url",
               "crosscheck_source", "reviewed_on", "notes"]
TAX_BASES = {"gross_less_contributions", "gross"}
BRACKETS = re.compile(r"^\d+(\.\d+)?:0(\.\d+)?(;\d+(\.\d+)?:0(\.\d+)?)*$")
SCHEDULE = re.compile(r"^\d+(\.\d+)?:\d+(\.\d+)?(;\d+(\.\d+)?:\d+(\.\d+)?)*$")
# National currencies that later moved to the euro; Eurostat and DZS state their old years in euro at these rates.
FIXED_RATES = {"HRK": 7.53450, "BGN": 1.95583}
WARN, STOP = 0.02, 0.05
FIRST_YEAR = 2010
GROSS_WAGE_FILES = {"MK": ("gross_wage_north_macedonia.csv", "net_wage_north_macedonia.csv"),
                    "RS": ("gross_wage_serbia.csv", "net_wage_serbia.csv"),
                    "ME": ("gross_wage_montenegro.csv", "net_wage_montenegro.csv"),
                    "HR": ("gross_wage_croatia.csv", "net_wage_croatia.csv"),
                    "SI": ("gross_wage_slovenia.csv", "net_wage_slovenia.csv")}
NOT_COMPARED = {"BA": "no official Sarajevo wage source yet (fetcher #9)",
                "AL": "no official net wage to compare (INSTAT publishes gross only; Eurostat earn_nt_net has no "
                      "Albanian data): Tirana's net stays is_calculated"}
MODEL_COUNTRIES = ("BG", "RO", "EL", "HR", "SI")  # validated against Eurostat model net (earn_nt_net)
# Official average-wage nets that cannot match a single-earner calculation; compared for information only (flag "info",
# no warning or stop). The Eurostat model check stays binding for these countries.
OFFICIAL_NET_INFO = {"HR": "official net includes dependant allowances, lower local rates and youth relief; "
                           "single-earner Zagreb net runs 3-6% below it from 2015 (binding check: Eurostat model)"}
# Why a country or check has no tax rows yet; shown with its pending periods.
PENDING_REASONS = {
    ("ME", "average wage"): "Montenegro rules history 2010-2025 not yet sourced to consolidated official texts",
    ("ME", "legal net minimum wage"): "Montenegro rules history 2010-2025 not yet sourced to consolidated official texts",
    ("RS", "average wage"): "Serbia 2010-2017 rules deferred until after launch",
    ("RS", "legal net minimum wage"): "Serbia 2010-2019 rules deferred until after launch",
    ("RO", "model wage (Eurostat)"): "the Eurostat model net differs about 7% from the statutory calculation in 2018-2023; not entered until explained",
    ("EL", "model wage (Eurostat)"): "Greek rules (tax credit with phase-out, solidarity levy, 14 salaries) not yet built",
    ("MK", "legal net minimum wage"): "the dated legal net minimum wage amounts are not yet sourced to an official page (ministry table unreachable)",
}
LEGAL_NET_MINIMUM = ("MK", "RS", "ME")  # minimum wage set in net terms by law
# Countries whose Eurostat national-currency minimum wage is stated in euro (euro users, and years before adoption).
NAC_IN_EUR = {"ME", "HR", "BG", "EL", "SI"}  # also earn_nt_net
VALIDATION_COLUMNS = ["country_code", "check", "period", "status", "gross", "calculated_net", "official_net",
                      "currency", "gap", "flag", "note", "run_date"]


@dataclass(frozen=True)
class Rules:
    country_code: str
    valid_from: pd.Timestamp
    valid_to: pd.Timestamp | None
    currency: str
    contribution_rate: float
    base_min: float | None
    base_max: float | None
    tax_base: str
    allowance: float
    brackets: tuple[tuple[float, float], ...]
    surtax_rate: float
    legal_net_minimum_wage: float | None
    allowance_schedule: tuple[tuple[float, float], ...] = ()
    tax_credit_schedule: tuple[tuple[float, float], ...] = ()
    levy_brackets: tuple[tuple[float, float], ...] = ()
    contribution_relief: tuple[tuple[float, float], ...] = ()
    contribution_fixed: float = 0.0
    covers_minimum_wage: bool = True

    def net(self, gross: float) -> float:
        base = gross
        if self.base_min is not None:
            base = max(base, self.base_min)
        if self.base_max is not None:
            base = min(base, self.base_max)
        contributions = (max(self.contribution_rate * base - interpolate(self.contribution_relief, gross), 0)
                         + self.contribution_fixed)
        allowance = self.allowance + interpolate(self.allowance_schedule, gross)
        taxable = max((gross - contributions if self.tax_base == "gross_less_contributions" else gross) - allowance, 0)
        tax = progressive(self.brackets, taxable)
        tax = max(tax - interpolate(self.tax_credit_schedule, gross - contributions), 0)
        tax *= 1 + self.surtax_rate
        levy = progressive(self.levy_brackets, gross - contributions)
        return gross - contributions - tax - levy


def interpolate(points: tuple[tuple[float, float], ...], x: float) -> float:
    """Piecewise-linear schedule, flat beyond its ends; 0 when empty."""
    if not points:
        return 0.0
    if x <= points[0][0]:
        return points[0][1]
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        if x <= x1:
            return y0 + (y1 - y0) * (x - x0) / (x1 - x0)
    return points[-1][1]


def progressive(brackets: tuple[tuple[float, float], ...], base: float) -> float:
    upper_bounds = [b[0] for b in brackets[1:]] + [float("inf")]
    return sum(rate * max(min(base, upper) - lower, 0) for (lower, rate), upper in zip(brackets, upper_bounds))


def parse_points(text: str, label: str, column: str, pattern: re.Pattern) -> tuple[tuple[float, float], ...]:
    if not text.strip():
        return ()
    check(pattern.match(text) is not None, f"{label}: {column} must look like 0:500;1000:0")
    points = tuple((float(a), float(b)) for a, b in (part.split(":") for part in text.split(";")))
    check(all(x[0] < y[0] for x, y in zip(points, points[1:])), f"{label}: {column} thresholds must rise")
    return points


def optional(value: str) -> float | None:
    return float(value) if value.strip() else None


def load_rules() -> list[Rules]:
    """Read and check tax_parameters.csv; any problem stops the run."""
    check(TAX_FILE.exists(), f"{TAX_FILE.name}: file missing")
    table = pd.read_csv(TAX_FILE, dtype=str, keep_default_na=False)
    check(list(table.columns) == TAX_COLUMNS, f"{TAX_FILE.name}: columns must be {TAX_COLUMNS}")
    rules = []
    for number, row in enumerate(table.itertuples(index=False), start=2):
        label = f"{TAX_FILE.name} line {number} ({row.country_code} {row.valid_from})"
        check(re.fullmatch(r"[A-Z]{2}", row.country_code) is not None, f"{label}: country_code must be two letters")
        check(re.fullmatch(r"[A-Z]{3}", row.currency) is not None, f"{label}: currency must be an ISO code")
        check(row.tax_base in TAX_BASES, f"{label}: tax_base must be one of {sorted(TAX_BASES)}")
        check(BRACKETS.match(row.tax_brackets) is not None and row.tax_brackets.startswith("0:"),
              f"{label}: tax_brackets must look like 0:0.10;90000:0.18")
        brackets = parse_points(row.tax_brackets, label, "tax_brackets", BRACKETS)
        levy = parse_points(row.levy_brackets, label, "levy_brackets", BRACKETS)
        check(not levy or levy[0][0] == 0, f"{label}: levy_brackets must start at 0")
        allowance_schedule = parse_points(row.allowance_schedule, label, "allowance_schedule", SCHEDULE)
        credit_schedule = parse_points(row.tax_credit_schedule, label, "tax_credit_schedule", SCHEDULE)
        relief = parse_points(row.contribution_relief_schedule, label, "contribution_relief_schedule", SCHEDULE)
        check(row.covers_minimum_wage in ("true", "false"), f"{label}: covers_minimum_wage must be true or false")
        rate = float(row.employee_contribution_rate)
        fixed = optional(row.contribution_fixed) or 0.0
        check(0 <= fixed < 500, f"{label}: implausible contribution_fixed")
        check(0 <= rate < 0.5 and all(0 <= b[1] < 0.6 for b in brackets + levy), f"{label}: implausible rate")
        surtax = optional(row.surtax_rate) or 0.0
        check(0 <= surtax < 0.5, f"{label}: implausible surtax_rate")
        for column in ("legal_source", "source_url", "reviewed_on"):
            check(getattr(row, column).strip() != "", f"{label}: {column} is required")
        check(row.source_url.startswith("https://") or row.source_url.startswith("http://"), f"{label}: source_url")
        pd.Timestamp(row.reviewed_on)
        legal_net = optional(row.legal_net_minimum_wage)
        check(legal_net is None or row.legal_net_minimum_wage_basis.strip() != "",
              f"{label}: legal_net_minimum_wage needs legal_net_minimum_wage_basis")
        valid_to = pd.Timestamp(row.valid_to) if row.valid_to.strip() else None
        valid_from = pd.Timestamp(row.valid_from)
        check(valid_to is None or valid_to >= valid_from, f"{label}: valid_to before valid_from")
        rules.append(Rules(row.country_code, valid_from, valid_to, row.currency, rate, optional(row.contribution_base_min),
                           optional(row.contribution_base_max), row.tax_base, optional(row.personal_allowance) or 0.0,
                           brackets, surtax, legal_net, allowance_schedule, credit_schedule, levy, relief, fixed,
                           row.covers_minimum_wage == "true"))
    for code in {r.country_code for r in rules}:
        own = sorted((r for r in rules if r.country_code == code), key=lambda r: r.valid_from)
        for earlier, later in zip(own, own[1:]):
            check(earlier.valid_to is not None and earlier.valid_to < later.valid_from,
                  f"{TAX_FILE.name}: {code} rows overlap at {later.valid_from.date()}")
    return rules


def rules_on(rules: list[Rules], code: str, day: pd.Timestamp) -> Rules | None:
    for r in rules:
        if r.country_code == code and r.valid_from <= day and (r.valid_to is None or day <= r.valid_to):
            return r
    return None


def to_currency(value: float, currency: str, target: str, day: pd.Timestamp) -> float:
    """Euro figures for years before a country's euro adoption back to its currency at the fixed rate."""
    if currency == target:
        return value
    if currency == "EUR" and target in FIXED_RATES:
        return value * FIXED_RATES[target]
    if target == "EUR" and currency in FIXED_RATES:
        return value / FIXED_RATES[currency]
    raise CheckFailed(f"cannot convert {currency} to {target} on {day.date()}")


def net_in(rules: list[Rules], code: str, day: pd.Timestamp, gross: float, currency: str) -> tuple[float, str] | None:
    """Net pay for a month starting on `day`, in the rules' currency; None if no rules are in force."""
    r = rules_on(rules, code, day)
    if r is None:
        return None
    return r.net(to_currency(gross, currency, r.currency, day)), r.currency


def minimum_wage_net(rules: list[Rules], code: str, day: pd.Timestamp,
                     nac_gross: float) -> tuple[Rules, float, float] | None:
    """(rules, gross, net) of the minimum wage in the rules' currency, from Eurostat's national-currency gross for a
    half-year starting on day; None if no rules are in force."""
    r = rules_on(rules, code, day)
    if r is None or not r.covers_minimum_wage:
        return None
    gross = to_currency(nac_gross, "EUR" if code in NAC_IN_EUR else r.currency, r.currency, day)
    return r, gross, r.net(gross)


def flag(gap: float) -> str:
    return "stop" if abs(gap) > STOP else "warn" if abs(gap) > WARN else ""


def wage_validation(rules: list[Rules]) -> list[dict]:
    rows = []
    for code, (gross_file, net_file) in GROSS_WAGE_FILES.items():
        gross = pd.read_csv(PROCESSED_DIR / gross_file, dtype={"period": "string"})
        net = pd.read_csv(PROCESSED_DIR / net_file, dtype={"period": "string"})
        merged = gross.merge(net[["period", "net_wage", "currency"]], on="period", suffixes=("", "_net"))
        merged["year"] = merged["period"].str[:4].astype(int)
        monthly = (merged["period_type"] == "month").all()
        for year, group in merged[merged["year"] >= FIRST_YEAR].groupby("year"):
            if monthly and len(group) < 12:
                continue  # incomplete year
            days = ([pd.Timestamp(f"{p}-01") for p in group["period"]] if monthly else
                    [pd.Timestamp(year, m, 1) for m in range(1, 13)])
            grosses = list(group["gross_wage"]) if monthly else [group["gross_wage"].iloc[0]] * 12
            currencies = list(group["currency"]) if monthly else [group["currency"].iloc[0]] * 12
            results = [net_in(rules, code, d, g, c) for d, g, c in zip(days, grosses, currencies)]
            base = {"country_code": code, "check": "average wage", "period": str(year)}
            if any(r is None for r in results):
                rows.append({**base, "status": "pending", "note": PENDING_REASONS.get((code, base["check"]), "no tax rows for every month of the year")})
                continue
            target = results[0][1]
            check(all(r[1] == target for r in results), f"{code} {year}: rules change currency within the year")
            calculated = sum(r[0] for r in results) / 12
            official = sum(to_currency(v, c, target, d) for v, c, d in
                           zip(list(group["net_wage"]) * (1 if monthly else 12),
                               list(group["currency_net"]) * (1 if monthly else 12), days)) / 12
            gross_avg = sum(to_currency(g, c, target, d) for g, c, d in zip(grosses, currencies, days)) / 12
            gap = calculated / official - 1
            info = OFFICIAL_NET_INFO.get(code)
            rows.append({**base, "status": "compared", "gross": round(gross_avg, 2), "calculated_net": round(calculated, 2),
                         "official_net": round(official, 2), "currency": target, "gap": round(gap, 5),
                         "flag": ("info" if abs(gap) > WARN else "") if info else flag(gap), "note": info or ""})
    for code, note in NOT_COMPARED.items():
        rows.append({"country_code": code, "check": "average wage", "period": "", "status": "not compared", "note": note})
    return rows


def model_validation(rules: list[Rules]) -> list[dict]:
    gross = pd.read_csv(PROCESSED_DIR / "model_earnings_gross_eurostat_nac.csv", dtype={"period": "string"})
    net = pd.read_csv(PROCESSED_DIR / "model_earnings_net_eurostat_nac.csv", dtype={"period": "string"})
    merged = gross.merge(net[["country_code", "period", "nac_per_year_net"]], on=["country_code", "period"])
    rows = []
    for row in merged[merged["country_code"].isin(MODEL_COUNTRIES)].itertuples():
        year = int(row.period)
        if year < FIRST_YEAR:
            continue
        base = {"country_code": row.country_code, "check": "model wage (Eurostat)", "period": row.period}
        # Eurostat states BG's lev years in euro at the fixed rate; EL is in euro throughout.
        currency = "EUR" if row.country_code in NAC_IN_EUR else None
        results = []
        for month in range(1, 13):
            day = pd.Timestamp(year, month, 1)
            r = rules_on(rules, row.country_code, day)
            results.append(None if r is None else
                           (r.net(to_currency(row.nac_per_year_gross / 12, currency or r.currency, r.currency, day)),
                            r.currency, day))
        if any(r is None for r in results):
            rows.append({**base, "status": "pending", "note": PENDING_REASONS.get((row.country_code, base["check"]), "no tax rows for every month of the year")})
            continue
        target = results[0][1]
        calculated = sum(r[0] for r in results) / 12
        official = to_currency(row.nac_per_year_net / 12, currency or target, target, results[0][2])
        gross_month = to_currency(row.nac_per_year_gross / 12, currency or target, target, results[0][2])
        gap = calculated / official - 1
        rows.append({**base, "status": "compared", "gross": round(gross_month, 2), "calculated_net": round(calculated, 2),
                     "official_net": round(official, 2), "currency": target, "gap": round(gap, 5), "flag": flag(gap)})
    return rows


def minimum_wage_validation(rules: list[Rules]) -> list[dict]:
    data = pd.read_csv(PROCESSED_DIR / "minimum_wage_eurostat_nac.csv", dtype={"period": "string"})
    rows = []
    for row in data[data["country_code"].isin(LEGAL_NET_MINIMUM)].itertuples():
        if int(row.period[:4]) < FIRST_YEAR:
            continue
        day = pd.Timestamp(row.period_start)
        base = {"country_code": row.country_code, "check": "legal net minimum wage", "period": row.period}
        result = minimum_wage_net(rules, row.country_code, day, row.nac_per_month_gross)
        if result is None or result[0].legal_net_minimum_wage is None:
            rows.append({**base, "status": "pending", "note": PENDING_REASONS.get((row.country_code, base["check"]), "no tax row with a legal net minimum wage")})
            continue
        r, _, calculated = result
        gap = calculated / r.legal_net_minimum_wage - 1
        rows.append({**base, "status": "compared", "gross": row.nac_per_month_gross, "calculated_net": round(calculated, 2),
                     "official_net": r.legal_net_minimum_wage, "currency": r.currency, "gap": round(gap, 5),
                     "flag": flag(gap)})
    return rows


def main() -> int:
    setup_logging()
    try:
        rules = load_rules()
        table = pd.DataFrame(wage_validation(rules) + model_validation(rules) + minimum_wage_validation(rules), columns=VALIDATION_COLUMNS)
        table["run_date"] = run_date()
        compared = table[table["status"] == "compared"]
        for row in compared.itertuples():
            level = log.warning if row.flag in ("warn", "stop") else log.info
            level("%s %s %s: calculated %.2f vs official %.2f %s (%+.2f%%)", row.country_code, row.check, row.period,
                  row.calculated_net, row.official_net, row.currency, row.gap * 100)
        stops = compared[compared["flag"] == "stop"]
        check(stops.empty, f"gross-to-net gaps above {STOP:.0%}: " +
              ", ".join(f"{r.country_code} {r.check} {r.period} {r.gap:+.1%}" for r in stops.itertuples()))
    except CheckFailed as failure:
        log.error("Gross-to-net validation failed, nothing written: %s", failure)
        return 1
    log.info("Gross-to-net validation: %d compared (%d above %.0f%%), %d pending", len(compared),
             int((compared["flag"] == "warn").sum()), WARN * 100, int((table["status"] == "pending").sum()))
    write_processed({"net_validation.csv": table})
    return 0


if __name__ == "__main__":
    sys.exit(main())
