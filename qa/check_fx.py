"""Check every conversion to EUR in data/processed against the raw exchange rates, and the rates against the
central banks.

1. Monthly rates (fx.csv): recomputed from the newest raw daily file of each series: mean of the month's days,
   days more than 3% away from both neighbours dropped (the pipeline's rule), HRK cut at 2022-12-31.
2. Fixed rates: BAM 1.95583 (all months), BGN 1.95583 (to 2025-12, euro from 2026-01-01), HRK 7.53450 (euro
   from 2023-01-01), in fx.csv, in the euro conversion rates of scripts/build.py, and in the source files that
   were converted by the publisher (NSI Sofia levels, DZS Zagreb levels and kuna wages).
3. Price indices in EUR terms (apartment_prices.csv index_value): local index / average units per EUR of the
   quarter (mean of its three monthly rates; after the euro, the conversion rate), rebased to the base year.
   Checked as: processed / (local / rate) is the same for every quarter of a line, and the base year averages 100.
4. Measured price levels (apartment_prices.csv eur_per_m2, measured rows): local value / mean monthly rate of the
   period it covers (quarter or half-year).
5. Net wages (salaries_annual.csv): each month / that month's rate, then the mean over the row's basis
   (calendar year, or the trailing 12 months).
6. Spot checks: one day per currency per year (the last day on or before 30 June in the raw file), the raw rate
   against the central bank's published rate for that day: NBRM (MKD), NBS (RSD), BNR (RON), HNB (HRK).
   ALL: the Bank of Albania archive works only through a web form, so the check uses Banca d'Italia, which
   publishes an official ALL rate and is the series the pipeline uses. Different banks fix at different times
   of day, so up to 1% apart counts as a match; the pipeline's own provider (NBRM, BdI) should agree exactly.
   Larger gaps that were looked into are listed in REVIEWED with the reason.

Usage: python qa/check_fx.py [--offline]     (--offline: skip the central-bank spot checks)
Exit code 1 on any mismatch.
"""

from __future__ import annotations

import argparse
import io
import re
import sys
import time
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from build import EURO_CONVERSION_RATES  # noqa: E402
from common import fetch, latest_raw_copy, RAW_DIR  # noqa: E402

P = ROOT / "data" / "processed"
FIXED = {"BAM": 1.95583, "BGN": 1.95583, "HRK": 7.53450}
EURO_FROM = {"BGN": "2026-01", "HRK": "2023-01"}
FLOATING = {  # currency: (raw file, last day used, pipeline provider)
    "MKD": ("frankfurter_nbrm_MKD_daily.csv", None, "NBRM"),
    "RSD": ("frankfurter_bdi_RSD_daily.csv", None, "Banca d'Italia"),
    "ALL": ("frankfurter_bdi_ALL_daily.csv", None, "Banca d'Italia"),
    "RON": ("frankfurter_ecb_RON_daily.csv", None, "ECB"),
    "HRK": ("frankfurter_ecb_HRK_daily.csv", "2022-12-31", "ECB"),
}
# Spot-check gaps over the tolerance that were looked into: not counted as mismatches, listed with the reason.
REVIEWED = {
    ("RSD", "2011-06-30"): "reviewed 2026-12-20: one-day timing gap in a volatile week (BdI 30 June 101.18 lies "
                           "between NBS 29 June 102.02 and 1 July 100.73); June 2011 average BdI 99.93 vs NBS 99.80, 0.14%",
}
SPIKE = 0.03
SPOT_TOLERANCE = 0.01
RATE_TOLERANCE = 1e-6  # fx.csv rounds to 6 decimals
MONEY_TOLERANCE = 0.006  # values rounded to cents

results: list[dict] = []


def record(section: str, item: str, ours, expected, ok: bool, note: str = "") -> None:
    results.append({"section": section, "item": item, "ours": ours, "expected": expected, "ok": ok, "note": note})


def read(name: str) -> pd.DataFrame:
    return pd.read_csv(P / name)


# ---- 1. monthly rates -----------------------------------------------------------------------------------------

def raw_daily(currency: str) -> pd.DataFrame:
    name, last_day, _ = FLOATING[currency]
    path = latest_raw_copy(RAW_DIR, name)
    daily = pd.read_csv(path, parse_dates=["date"]).sort_values("date").reset_index(drop=True)
    if last_day:
        daily = daily[daily["date"] <= last_day].reset_index(drop=True)
    return daily


def monthly_from_raw(daily: pd.DataFrame) -> pd.Series:
    previous, following = daily["rate"].shift(1), daily["rate"].shift(-1)
    spike = ((daily["rate"] / previous - 1).abs() > SPIKE) & ((daily["rate"] / following - 1).abs() > SPIKE)
    kept = daily[~spike & (daily["date"] >= "2010-01-01")]
    return kept.groupby(kept["date"].dt.to_period("M"))["rate"].mean()


def check_monthly(fx: pd.DataFrame) -> dict[str, pd.Series]:
    rates = {}
    for currency in FLOATING:
        expected = monthly_from_raw(raw_daily(currency))
        ours = fx[(fx["currency"] == currency) & (fx["period_type"] == "month")]
        ours = ours.set_index(pd.PeriodIndex(ours["period_start"], freq="M"))["units_per_eur"]
        missing = expected.index.symmetric_difference(ours.index)
        joined = pd.concat([ours, expected], axis=1, keys=["ours", "raw"]).dropna()
        worst = (joined["ours"] - joined["raw"]).abs().max()
        ok = len(missing) == 0 and worst <= RATE_TOLERANCE
        record("1 monthly rates", f"{currency}, {len(joined)} months {joined.index.min()}..{joined.index.max()}",
               f"max gap {worst:.1e}", "≤ 1e-6", ok,
               "" if not len(missing) else f"months only on one side: {[str(m) for m in missing[:6]]}")
        rates[currency] = expected
    for currency, value in FIXED.items():
        months = fx[(fx["currency"] == currency) & (fx["period_type"] == "month")]
        if currency in FLOATING:
            continue
        rates[currency] = pd.Series(value, index=pd.PeriodIndex(months["period_start"], freq="M"))
    return rates


# ---- 2. fixed rates -------------------------------------------------------------------------------------------

def check_fixed(fx: pd.DataFrame) -> None:
    for currency in ("BAM", "BGN"):
        months = fx[(fx["currency"] == currency) & (fx["period_type"] == "month")]
        periods = pd.PeriodIndex(months["period_start"], freq="M")
        values = set(months["units_per_eur"].round(6))
        last = str(periods.max())
        expected_last = str(pd.Period(EURO_FROM[currency], freq="M") - 1) if currency in EURO_FROM else "current month"
        ok = values == {FIXED[currency]} and str(periods.min()) == "2010-01" and \
            (last == expected_last if currency in EURO_FROM else True) and periods.is_unique and \
            len(periods) == (periods.max() - periods.min()).n + 1
        record("2 fixed rates", f"{currency} in fx.csv, {periods.min()}..{last}", sorted(values), FIXED[currency], ok,
               f"expected last month {expected_last}")
    hrk_last = str(pd.PeriodIndex(fx.loc[(fx["currency"] == "HRK") & (fx["period_type"] == "month"), "period_start"],
                                  freq="M").max())
    record("2 fixed rates", "HRK in fx.csv ends before the euro", hrk_last, "2022-12", hrk_last == "2022-12")
    for currency in ("HRK", "BGN"):
        record("2 fixed rates", f"{currency} euro conversion rate in scripts/build.py",
               EURO_CONVERSION_RATES[currency], FIXED[currency], EURO_CONVERSION_RATES[currency] == FIXED[currency])

    sofia = read("apartment_level_sofia.csv")
    ratio = sofia["bgn_per_m2"] / sofia["eur_per_m2"]
    worst = (ratio - FIXED["BGN"]).abs().max()
    record("2 fixed rates", f"Sofia levels (NSI, {len(sofia)} quarters): BGN / EUR", f"{ratio.min():.5f}..{ratio.max():.5f}",
           FIXED["BGN"], worst < 0.0005, "NSI publishes BGN; EUR = BGN / 1.95583 (rounded to cents)")
    zagreb = read("apartment_level_zagreb.csv").dropna(subset=["hrk_per_m2"])
    ratio = zagreb["hrk_per_m2"] / zagreb["eur_per_m2"]
    record("2 fixed rates", f"Zagreb levels (DZS, {len(zagreb)} kuna half-years): HRK / EUR column",
           f"{ratio.min():.5f}..{ratio.max():.5f}", FIXED["HRK"], (ratio - FIXED["HRK"]).abs().max() < 1e-6,
           "DZS's euro column (fixed rate); the pipeline converts the kuna column at the period's rate instead")
    wages = read("net_wage_croatia.csv")
    rebuilt = wages[wages["is_reconstructed"].astype(str) == "True"]
    notes = set(rebuilt["note"])
    record("2 fixed rates", f"Zagreb kuna wages rebuilt from DZS euro figures ({len(rebuilt)} months)",
           "; ".join(notes)[:60], "at 7.53450", all("7.53450" in n for n in notes))


# ---- 3. indices -----------------------------------------------------------------------------------------------

def quarter_rate(rates: dict[str, pd.Series], currency: str, quarter: pd.Period) -> float:
    if currency == "EUR":
        return 1.0
    monthly = rates[currency]
    months = monthly[(monthly.index >= quarter.asfreq("M", "s")) & (monthly.index <= quarter.asfreq("M", "e"))]
    if len(months) == 3:
        return months.mean()
    if currency in EURO_FROM and quarter.asfreq("M", "s") >= pd.Period(EURO_FROM[currency], freq="M"):
        return FIXED[currency]
    raise ValueError(f"no {currency} rate for {quarter}")


def check_indices(rates: dict[str, pd.Series]) -> None:
    from build import INDEX_CURRENCY
    local = pd.concat([read(p.name) for p in sorted(P.glob("apartment_index*.csv")) if "series" not in p.name])
    local["quarter"] = pd.PeriodIndex(local["period_start"], freq="Q")
    local = local.set_index(["series_key", "quarter"])["index_value"]
    prices = read("apartment_prices.csv")
    prices = prices[prices["index_value"].notna()].copy()
    prices["quarter"] = pd.PeriodIndex(prices["period_start"], freq="Q")
    # A line can carry its index in segments, each scaled to a different measured level (Belgrade: from 2019-H1
    # for 2017-2018); the ratio is constant within a segment (series and method).
    for (city, price_type, role, _tier, key, method), line in prices.groupby(
            ["city", "price_type", "source_role", "tier", "index_series_key", "method"]):
        currency = INDEX_CURRENCY[key]
        if currency == "EUR":
            continue
        eur = [local[(key, q)] / quarter_rate(rates, currency, q) for q in line["quarter"]]
        ratio = line["index_value"].to_numpy() / pd.Series(eur).to_numpy()
        spread = ratio.max() / ratio.min() - 1
        allowed = (0.005 / line["index_value"]).max() * 2 + 1e-9  # index_value is rounded to 2 decimals
        euro_note = f"; from {EURO_FROM[currency]}: {FIXED[currency]}" if currency in EURO_FROM else ""
        record("3 indices in EUR", f"{city} {price_type} ({role}), {key}, {currency}, {len(line)} quarters",
               f"spread {spread:.1e}", f"≤ {allowed:.0e}", spread <= allowed,
               f"{method}: quarterly mean of monthly rates{euro_note}")
    for (city, price_type, role, tier), line in prices.groupby(["city", "price_type", "source_role", "tier"]):
        role = role if tier == "official" else f"{role}, {tier}"
        base = int(line["index_base_year"].iloc[0])
        in_base = line.loc[line["quarter"].dt.year == base, "index_value"]
        if len(in_base) == 4:
            record("3 indices in EUR", f"{city} {price_type} ({role}): base year", f"{base} average {in_base.mean():.3f}",
                   "100", abs(in_base.mean() - 100) < 0.01)


# ---- 4. measured levels ---------------------------------------------------------------------------------------

LEVELS = {"Belgrade": ("belgrade", "RSD"), "Sarajevo": ("sarajevo", "BAM"), "Zagreb": ("zagreb", "HRK")}
MEASURED = {"measured", "measured half-year", "half-year average"}


def check_levels(rates: dict[str, pd.Series]) -> None:
    prices = read("apartment_prices.csv")
    prices = prices[prices["method"].isin(MEASURED)].copy()
    prices["quarter"] = pd.PeriodIndex(prices["period_start"], freq="Q")
    for city, (source, currency) in LEVELS.items():
        levels = read(f"apartment_level_{source}.csv")
        levels = levels[levels["period_type"].isin(["quarter", "half_year"])]
        column = f"{currency.lower()}_per_m2"
        expected = {}
        for row in levels.sort_values("period_type", ascending=False).itertuples():  # quarters overwrite halves
            if pd.isna(getattr(row, column)):
                continue
            months = pd.period_range(row.period_start, row.period_end, freq="M")
            monthly = rates[currency]
            window = monthly[monthly.index.isin(months)]
            if len(window) != len(months):
                continue  # euro-period rows carry a published EUR value; not a conversion
            value = getattr(row, column) / window.mean()
            for q in pd.period_range(row.period_start, row.period_end, freq="Q"):
                if row.period_type == "quarter" or q not in expected:
                    expected[q] = (value, row.period)
        line = prices[prices["city"] == city]
        checked = line[line["quarter"].isin(expected.keys())]
        gaps = [(r.period, r.eur_per_m2, expected[r.quarter]) for r in checked.itertuples()
                if abs(r.eur_per_m2 - expected[r.quarter][0]) > MONEY_TOLERANCE + 1e-6 * r.eur_per_m2]
        sample = checked.iloc[-1]
        record("4 measured levels", f"{city}, {currency}, {len(checked)} quarters converted",
               f"latest {sample['period']}: €{sample['eur_per_m2']:,.2f}",
               f"€{expected[sample['quarter']][0]:,.2f} ({expected[sample['quarter']][1]})", not gaps,
               f"{len(gaps)} differ, e.g. {gaps[:2]}" if gaps else "mean of the period's monthly rates")


# ---- 5. wages -------------------------------------------------------------------------------------------------

WAGES = {"Skopje": "net_wage_north_macedonia.csv", "Belgrade": "net_wage_serbia.csv",
         "Zagreb": "net_wage_croatia.csv", "Sarajevo": "net_wage_fbih.csv"}


def check_wages(rates: dict[str, pd.Series]) -> None:
    salaries = read("salaries_annual.csv")
    salaries = salaries[salaries["status"] == "available"]
    for city, name in WAGES.items():
        monthly = read(name)
        monthly["month"] = pd.PeriodIndex(monthly["period"], freq="M")
        monthly = monthly[monthly["month"].dt.year >= 2010].set_index("month")

        def eur(row) -> float:
            return row.net_wage if row.currency == "EUR" else row.net_wage / rates[row.currency][row.Index]

        monthly["eur"] = [eur(r) for r in monthly.itertuples()]
        currencies = sorted(set(monthly["currency"]) - {"EUR"})
        gaps, rows = [], salaries[salaries["city"] == city]
        for row in rows.itertuples():
            span = monthly.loc[pd.Period(row.basis_start, freq="M"):pd.Period(row.basis_end, freq="M"), "eur"]
            value = round(span.mean(), 2)
            if abs(value - row.net_wage_eur) > MONEY_TOLERANCE:
                gaps.append((row.year, row.net_wage_eur, value))
        latest = rows.iloc[-1]
        record("5 net wages", f"{city}, {'/'.join(currencies)}, {len(rows)} years",
               f"{latest['year']} ({latest['basis']} {latest['basis_start']}..{latest['basis_end']}): €{latest['net_wage_eur']:,.2f}",
               "recomputed", not gaps, f"{len(gaps)} differ: {gaps[:3]}" if gaps else "each month at its own rate")


# ---- 6. central banks -----------------------------------------------------------------------------------------

def nbrm(day: pd.Timestamp) -> float:
    d = day.strftime("%d.%m.%Y")
    data = fetch(f"https://www.nbrm.mk/KLServiceNOV/GetExchangeRate?StartDate={d}&EndDate={d}&format=json").json()
    return next(float(r["sreden"]) for r in data if r["oznaka"] == "EUR")


def nbs(day: pd.Timestamp) -> float:
    url = ("https://webappcenter.nbs.rs/ExchangeRateWebApp/ExchangeRate/IndexByDate?isSearchExecuted=true"
           f"&Date={day.strftime('%d.%m.%Y')}&ExchangeRateListTypeID=3")
    text = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", fetch(url).text))
    match = re.search(r"EUR 978 \S+ 1 (\d+,\d+)", text)
    if match is None:
        raise ValueError("EUR row not found on the NBS page")
    return float(match[1].replace(",", "."))


_bnr_years: dict[int, str] = {}


def bnr(day: pd.Timestamp) -> float:
    if day.year not in _bnr_years:
        _bnr_years[day.year] = fetch(f"https://curs.bnr.ro/files/xml/years/nbrfxrates{day.year}.xml").text
    xml = _bnr_years[day.year]
    match = re.search(rf'<Cube date="{day.date()}">(.*?)</Cube>', xml, re.DOTALL)
    rate = re.search(r'<Rate currency="EUR">([\d.]+)</Rate>', match[1]) if match else None
    if rate is None:
        raise ValueError(f"no EUR rate for {day.date()} in the BNR file")
    return float(rate[1])


def hnb(day: pd.Timestamp) -> float:
    data = fetch(f"https://api.hnb.hr/tecajn/v2?datum-primjene={day.date()}&valuta=EUR").json()
    if not data or data[0]["datum"] != str(day.date()):
        raise ValueError(f"HNB returned {data[0]['datum'] if data else 'nothing'} for {day.date()}")
    return float(data[0]["srednji_tecaj"].replace(",", "."))


def bdi(day: pd.Timestamp) -> float:
    url = ("https://tassidicambio.bancaditalia.it/terzevalute-wf-web/rest/v1.0/dailyRates"
           f"?referenceDate={day.date()}&currencyIsoCode=EUR&lang=en")
    # BdI answers JSON only when asked for it (common.fetch sends no Accept header)
    response = requests.get(url, headers={"Accept": "application/json"}, timeout=60)
    response.raise_for_status()
    rates = response.json()["rates"]
    return next(float(r["avgRate"]) for r in rates if r["isoCode"] == "ALL")


BANKS = {"MKD": ("NBRM", nbrm), "RSD": ("NBS", nbs), "RON": ("BNR", bnr), "HRK": ("HNB", hnb),
         "ALL": ("Banca d'Italia (BoA not script-readable)", bdi)}


def check_central_banks() -> None:
    for currency, (bank, reader) in BANKS.items():
        daily = raw_daily(currency).set_index("date")["rate"]
        for year in range(2010, daily.index.max().year + 1):
            days = daily[(daily.index <= f"{year}-06-30") & (daily.index.year == year)]
            if days.empty:
                continue
            day, ours = days.index[-1], days.iloc[-1]
            try:
                theirs = reader(day)
            except Exception as error:  # noqa: BLE001 (reported, counted as a mismatch)
                record("6 central banks", f"{currency} {day.date()}", ours, bank, False, f"{type(error).__name__}: {error}")
                continue
            gap = ours / theirs - 1
            same_provider = bank.startswith(FLOATING[currency][2])
            reviewed = REVIEWED.get((currency, str(day.date())), "")
            record("6 central banks", f"{currency} {day.date()}", ours, f"{theirs} ({bank})",
                   abs(gap) <= SPOT_TOLERANCE or bool(reviewed),
                   f"{gap:+.3%}" + (" (same provider)" if same_provider else f" (ours: {FLOATING[currency][2]})")
                   + (f"; {reviewed}" if reviewed else ""))
            time.sleep(0.3)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--offline", action="store_true", help="skip the central-bank spot checks")
    args = parser.parse_args()

    fx = read("fx.csv")
    rates = check_monthly(fx)
    check_fixed(fx)
    check_indices(rates)
    check_levels(rates)
    check_wages(rates)
    if not args.offline:
        check_central_banks()

    table = pd.DataFrame(results)
    with pd.option_context("display.max_rows", None, "display.max_colwidth", 70, "display.width", 250):
        for section, group in table.groupby("section", sort=False):
            print(f"\n== {section}: {group['ok'].sum()}/{len(group)} match")
            print(group.drop(columns="section").assign(ok=group["ok"].map({True: "ok", False: "MISMATCH"}))
                  .to_string(index=False))
    bad = table[~table["ok"]]
    print(f"\n{len(table) - len(bad)}/{len(table)} checks match" + (f", {len(bad)} mismatches" if len(bad) else ""))
    return 1 if len(bad) else 0


if __name__ == "__main__":
    sys.exit(main())
