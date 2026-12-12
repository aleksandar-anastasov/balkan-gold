"""Fetch gold and exchange rates from Frankfurter, one official provider per series.

Outputs (all values per 1 EUR, monthly averages since 2010 plus weekly closes since WEEKLY_FROM):
    data/processed/gold.csv   EUR per troy ounce and per kg of gold (National Bank of Romania)
    data/processed/fx.csv     currency units per EUR (each central bank's own rate, plus fixed pegs)

Daily rates are fetched and averaged here rather than with Frankfurter's group=month, which
rounds the average, and because gold must be averaged as a price (EUR/oz), not as a rate (oz/EUR).

Daily spike test: a day more than SPIKE_THRESHOLD away from both neighbouring days is treated as a
publication error in an exchange rate and dropped before averaging. Gold can genuinely move that much in a
day, so a gold spike is only flagged. Both kinds go to the cross-check report (qa/crosscheck_<date>.md).
"""

from __future__ import annotations

import io
import sys
from dataclasses import dataclass

import pandas as pd

from common import (CURATED_DIR, ROOT, CheckFailed, check, check_no_month_gaps, fetch, log, record_daily_spikes,
                    run_date, save_raw, setup_logging, write_processed)

HISTORY_FROM = "2010-01-01"
WEEKLY_FROM = "2026-12-01"  # weekly closes start shortly before launch (2026-12-26)
FRANKFURTER = "https://api.frankfurter.dev/v2/rates.csv?base=EUR&quotes={quote}&providers={provider}&from={start}"

GRAMS_PER_TROY_OUNCE = 31.1034768
TROY_OUNCES_PER_KG = 1000 / GRAMS_PER_TROY_OUNCE

GOLD_2010_EUR_PER_KG = 29_738  # BNR 2010 average, docs/sources.md
GOLD_2010_TOLERANCE = 0.01
GOLD_REFERENCE_FILE = ROOT / "qa" / "reference" / "2026-12-11" / "gold_bnr_monthly.csv"
GOLD_REFERENCE_TOLERANCE = 0.005  # reference holds Frankfurter's rounded monthly rates
GOLD_MAX_MONTHLY_CHANGE = 0.25
FX_MAX_MONTHLY_CHANGE = 0.10
MAX_STALENESS_DAYS = 10
SPIKE_THRESHOLD = 0.03  # a day this far from both neighbours: dropped for FX, flagged for gold


@dataclass(frozen=True)
class Series:
    quote: str
    provider: str
    source_name: str
    valid_to: str | None = None  # last day the currency existed

    @property
    def url(self) -> str:
        return FRANKFURTER.format(quote=self.quote, provider=self.provider, start=HISTORY_FROM)


GOLD = Series("XAU", "bnr", "National Bank of Romania gold price, via Frankfurter")
FX_SERIES = [
    Series("MKD", "nbrm", "National Bank of the Republic of North Macedonia, via Frankfurter"),
    # Banca d'Italia, not the National Bank of Serbia: NBS reuse needs prior written consent (docs/sources.md).
    Series("RSD", "bdi", "Banca d'Italia official exchange rate, via Frankfurter"),
    # Bank of Albania is not a Frankfurter provider; Banca d'Italia publishes an official ALL rate.
    Series("ALL", "bdi", "Banca d'Italia official exchange rate, via Frankfurter"),
    Series("RON", "ecb", "European Central Bank reference rate, via Frankfurter"),
    Series("HRK", "ecb", "European Central Bank reference rate, via Frankfurter", valid_to="2022-12-31"),
]


def find_spikes(daily: pd.DataFrame, value: str) -> pd.Series:
    """True for a day more than SPIKE_THRESHOLD away from both its neighbouring days (first and last day: never)."""
    previous, following = daily[value].shift(1), daily[value].shift(-1)
    return ((daily[value] / previous - 1).abs() > SPIKE_THRESHOLD) & \
           ((daily[value] / following - 1).abs() > SPIKE_THRESHOLD)


def spike_records(series: Series, daily: pd.DataFrame, value: str, action: str) -> list[dict]:
    """One record per spike, with the source value and both neighbours, for the QA report."""
    spikes = find_spikes(daily, value)
    records = []
    for position in [daily.index.get_loc(i) for i in daily.index[spikes]]:
        before, day, after = daily.iloc[position - 1], daily.iloc[position], daily.iloc[position + 1]
        records.append({"series": series.quote, "provider": series.provider, "unit": value, "action": action,
                        "date": str(day["date"].date()), "value": round(float(day[value]), 6),
                        "previous_date": str(before["date"].date()), "previous": round(float(before[value]), 6),
                        "next_date": str(after["date"].date()), "next": round(float(after[value]), 6)})
        log.warning("%s (%s): %s %s on %s (%s before, %s after)", series.quote, series.provider, action,
                    records[-1]["value"], records[-1]["date"], records[-1]["previous"], records[-1]["next"])
    return records


def load_daily(series: Series) -> pd.DataFrame:
    """Fetch one daily series, keep the raw response, return date + rate from HISTORY_FROM on."""
    response = fetch(series.url)
    save_raw(f"frankfurter_{series.provider}_{series.quote}_daily.csv", response.content)
    daily = pd.read_csv(io.BytesIO(response.content), dtype={"base": "string", "quote": "string", "rate": "float64"},
                        parse_dates=["date"])
    check(list(daily.columns) == ["date", "base", "quote", "rate"], f"{series.quote}: unexpected columns {list(daily.columns)}")
    check(not daily.empty, f"{series.quote}: empty response")
    check((daily["base"] == "EUR").all() and (daily["quote"] == series.quote).all(), f"{series.quote}: wrong base/quote")
    check(daily["rate"].notna().all() and (daily["rate"] > 0).all(), f"{series.quote}: missing or non-positive rates")
    check(daily["date"].is_unique, f"{series.quote}: duplicate dates")
    if series.valid_to:
        daily = daily[daily["date"] <= series.valid_to]
    # Kept before HISTORY_FROM for now, so the first day of 2010 has a neighbour in the spike test.
    return daily[["date", "rate"]].sort_values("date").reset_index(drop=True)


def from_history_start(daily: pd.DataFrame) -> pd.DataFrame:
    return daily[daily["date"] >= HISTORY_FROM].reset_index(drop=True)


def summarise(daily: pd.DataFrame, value: str, as_of: pd.Timestamp) -> pd.DataFrame:
    """Monthly averages for all months, weekly closes (last trading day) from WEEKLY_FROM."""
    monthly = (daily.assign(period=daily["date"].dt.to_period("M"))
               .groupby("period")
               .agg(value=(value, "mean"), observations=(value, "size"), value_date=("date", "max"))
               .reset_index())
    monthly["period_type"] = "month"

    recent = daily[daily["date"] >= WEEKLY_FROM]
    weekly = (recent.assign(period=recent["date"].dt.to_period("W-SUN"))
              .sort_values("date")
              .groupby("period")
              .agg(value=(value, "last"), observations=(value, "size"), value_date=("date", "max"))
              .reset_index())
    weekly["period_type"] = "week"

    out = pd.concat([monthly, weekly], ignore_index=True)
    out["period_start"] = out["period"].map(lambda p: p.start_time.date())
    out["period_end"] = out["period"].map(lambda p: p.end_time.date())
    out["is_complete"] = out["period"].map(lambda p: p.end_time.normalize() < as_of)
    out["value_date"] = out["value_date"].dt.date
    return out.drop(columns="period")


def check_monthly_moves(monthly: pd.DataFrame, column: str, limit: float, label: str) -> None:
    change = monthly[column].pct_change().abs()
    worst = change.max()
    check(worst <= limit, f"{label}: month-on-month change of {worst:.1%} exceeds ±{limit:.0%} "
                          f"(at {monthly.loc[change.idxmax(), 'period_start']})")


def build_gold(as_of: pd.Timestamp, spikes: list[dict]) -> pd.DataFrame:
    daily = load_daily(GOLD)
    daily["eur_per_troy_oz"] = 1 / daily["rate"]
    spikes += [s for s in spike_records(GOLD, daily, "eur_per_troy_oz", "flagged") if s["date"] >= HISTORY_FROM]
    daily = from_history_start(daily)
    check((pd.Timestamp(as_of) - daily["date"].max()).days <= MAX_STALENESS_DAYS,
          f"gold: latest value {daily['date'].max().date()} is older than {MAX_STALENESS_DAYS} days")

    gold = summarise(daily, "eur_per_troy_oz", as_of).rename(columns={"value": "eur_per_troy_oz"})
    gold["eur_per_kg"] = gold["eur_per_troy_oz"] * TROY_OUNCES_PER_KG
    monthly = gold[gold["period_type"] == "month"]
    check_no_month_gaps(monthly["period_start"], "gold")
    check(str(monthly["period_start"].min()) == HISTORY_FROM, "gold: history does not start in January 2010")
    check_monthly_moves(monthly, "eur_per_kg", GOLD_MAX_MONTHLY_CHANGE, "gold")

    avg_2010 = monthly.loc[pd.to_datetime(monthly["period_start"]).dt.year == 2010, "eur_per_kg"].mean()
    deviation = avg_2010 / GOLD_2010_EUR_PER_KG - 1
    check(abs(deviation) <= GOLD_2010_TOLERANCE,
          f"gold: 2010 average EUR {avg_2010:,.0f}/kg is {deviation:+.2%} off the expected EUR {GOLD_2010_EUR_PER_KG:,}/kg")
    log.info("Gold 2010 average: EUR %s/kg (%+.2f%% vs %s)", f"{avg_2010:,.0f}", deviation * 100, GOLD_2010_EUR_PER_KG)

    check_gold_reference(monthly)
    gold["source_name"] = GOLD.source_name
    gold["source_url"] = GOLD.url
    columns = ["period_type", "period_start", "period_end", "value_date", "eur_per_troy_oz", "eur_per_kg",
               "observations", "is_complete", "source_name", "source_url"]
    return gold[columns].round({"eur_per_troy_oz": 2, "eur_per_kg": 2})


def check_gold_reference(monthly: pd.DataFrame) -> None:
    """Compare complete months with the reference series saved on 2026-12-11."""
    reference = pd.read_csv(GOLD_REFERENCE_FILE, parse_dates=["date"])
    reference["ref_eur_per_kg"] = TROY_OUNCES_PER_KG / reference["rate"]
    reference["period_start"] = reference["date"].dt.date
    joined = monthly[monthly["is_complete"]].merge(reference[["period_start", "ref_eur_per_kg"]], on="period_start")
    check(len(joined) >= 12 * 16, f"gold reference: only {len(joined)} months overlap")
    worst = (joined["eur_per_kg"] / joined["ref_eur_per_kg"] - 1).abs().max()
    check(worst <= GOLD_REFERENCE_TOLERANCE, f"gold reference: max deviation {worst:.2%} over {len(joined)} months")
    log.info("Gold matches the 2026-12-11 reference over %d months (max deviation %.3f%%)", len(joined), worst * 100)


def build_fx(as_of: pd.Timestamp, spikes: list[dict]) -> pd.DataFrame:
    frames = []
    for series in FX_SERIES:
        daily = load_daily(series)
        spiked = find_spikes(daily, "rate")
        spikes += [s for s in spike_records(series, daily, "rate", "dropped") if s["date"] >= HISTORY_FROM]
        daily = from_history_start(daily[~spiked])
        if series.valid_to is None:
            check((as_of - daily["date"].max()).days <= MAX_STALENESS_DAYS,
                  f"{series.quote}: latest value {daily['date'].max().date()} is older than {MAX_STALENESS_DAYS} days")
        summary = summarise(daily, "rate", as_of).rename(columns={"value": "units_per_eur"})
        monthly = summary[summary["period_type"] == "month"]
        check_no_month_gaps(monthly["period_start"], series.quote)
        check(str(monthly["period_start"].min()) == HISTORY_FROM, f"{series.quote}: history does not start in January 2010")
        check_monthly_moves(monthly, "units_per_eur", FX_MAX_MONTHLY_CHANGE, series.quote)
        summary["currency"] = series.quote
        summary["is_fixed_peg"] = False
        summary["source_name"] = series.source_name
        summary["source_url"] = series.url
        frames.append(summary)

    frames.append(expand_pegs(as_of))
    fx = pd.concat(frames, ignore_index=True)
    columns = ["period_type", "period_start", "period_end", "value_date", "currency", "units_per_eur",
               "observations", "is_complete", "is_fixed_peg", "source_name", "source_url"]
    return fx[columns].round({"units_per_eur": 6})


def expand_pegs(as_of: pd.Timestamp) -> pd.DataFrame:
    """Turn data/curated/fx_pegs.csv into one row per month the peg was in force."""
    pegs = pd.read_csv(CURATED_DIR / "fx_pegs.csv", dtype={"currency": "string", "units_per_eur": "float64",
                                                             "source_name": "string", "source_url": "string"},
                       parse_dates=["valid_from", "valid_to", "retrieved_date"])
    required = ["source_name", "source_url", "retrieved_date", "confidence"]
    check(pegs[required].notna().all().all(), "fx_pegs.csv: every row needs a source, URL, retrieved date and confidence")
    rows = []
    for peg in pegs.itertuples():
        last = peg.valid_to if pd.notna(peg.valid_to) else as_of
        for period in pd.period_range(peg.valid_from, last, freq="M"):
            rows.append({"period_type": "month", "period_start": period.start_time.date(),
                         "period_end": period.end_time.date(), "value_date": None, "currency": peg.currency,
                         "units_per_eur": peg.units_per_eur, "observations": None,
                         "is_complete": period.end_time.normalize() < as_of, "is_fixed_peg": True,
                         "source_name": peg.source_name, "source_url": peg.source_url})
    return pd.DataFrame(rows)


def main() -> int:
    setup_logging()
    as_of = pd.Timestamp(run_date())
    spikes: list[dict] = []
    try:
        outputs = {"gold.csv": build_gold(as_of, spikes), "fx.csv": build_fx(as_of, spikes)}
    except CheckFailed as failure:
        log.error("Sanity check failed, nothing written: %s", failure)
        return 1
    write_processed(outputs)
    record_daily_spikes(spikes)
    return 0


if __name__ == "__main__":
    sys.exit(main())
