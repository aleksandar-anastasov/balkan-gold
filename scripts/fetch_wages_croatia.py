"""Fetch the average monthly net wage for Croatia from the DZS "Statistika u nizu" workbook (place.xlsx).

The workbook's URL holds a random folder, so it is read from the statistika-u-nizu page on every run.
    sheet 9.3.2.  monthly net wage, total, NKD 2007, old method      2010-01 to 2015-12   -> used to 2014-12
    sheet 9.3.1.  monthly net wage, total, NKD 2007, JOPPD forms      2015-01 to 2025-12   -> used from 2015-01
2015-01 is flagged is_break (JOPPD method, about -2% against the old method over 2015).

DZS states every figure in euro, kuna years included, converted at the fixed rate 7.53450 and rounded to whole
euros. For months before 2023-01 the kuna value is rebuilt (euro x 7.53450), flagged is_reconstructed, and
converted later at the period's average rate like every other currency.

Cross-check (fails soft): the DZS PxWeb tables T2_Eng (to 2013, kuna) and T01 (2025 onward, euro) are compared
month by month where they overlap; a gap above CROSSCHECK_TOLERANCE is listed in the QA report.
Extension: months after the workbook's last month come from T01 (JOPPD forms, same basis as sheet 9.3.1), noted
"T01, same basis as workbook 9.3.1". Once the workbook covers a month, the workbook value is used. If PxWeb
cannot be reached, the run publishes the workbook months only and notes a soft failure.

Outputs: data/processed/net_wage_croatia.csv, data/processed/net_wage_croatia_crosscheck.csv
"""

from __future__ import annotations

import io
import re
import sys
import zipfile
from urllib.parse import urljoin

import pandas as pd

from common import (CheckFailed, check, clear_soft_failure, fetch, fetch_shared, find_period_jumps, log,
                    record_period_jumps, record_soft_failure, run_date, setup_logging, write_processed)
from fetch_wages_pxweb import CROATIA_TABLES, query

INDEX_PAGE = "https://podaci.dzs.hr/hr/statistika-u-nizu/"
WORKBOOK_LINK = re.compile(r'href="([^"]*/place\.xlsx)"')
OLD_SHEET, JOPPD_SHEET = "9.3.2.", "9.3.1."
JOPPD_FROM = pd.Period("2015-01", freq="M")
FIRST_MONTH = pd.Period("2010-01", freq="M")
LAST_MONTH_AT_LEAST = pd.Period("2025-12", freq="M")  # the NKD 2007 series ends with 2025
EURO_FROM = pd.Period("2023-01", freq="M")
HRK_PER_EUR = 7.53450
RECONSTRUCTED_NOTE = "kuna rebuilt from DZS euro figures at 7.53450; rounding error under 0.1%"
EXTENSION_NOTE = "T01, same basis as workbook 9.3.1"
EXTENSION_TABLE = "dzs_T01"
PLAUSIBLE_EUR = (400, 4000)
CROSSCHECK_TOLERANCE = 0.01
JUMP_WARN, JUMP_FAIL = 0.20, 0.50
ROMAN = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII"]
MONTH_LABEL = re.compile(r"^([IVX]+)\. (\d{4})\.$")


def workbook_url() -> str:
    page = fetch(INDEX_PAGE).text
    links = sorted(set(WORKBOOK_LINK.findall(page)))
    check(len(links) == 1, f"Croatia wages: expected one place.xlsx link on {INDEX_PAGE}, found {links}")
    return urljoin(INDEX_PAGE, links[0])


def read_sheet(book: zipfile.ZipFile, name: str, label: str = "Croatia wages") -> dict[tuple[str, int], str]:
    """Cells of one sheet as {(column, row): text}, shared strings resolved. Empty cells (<c .../>) are skipped."""
    strings = [" ".join(re.sub(r"<[^>]+>", "", s).split()) for s in
               re.findall(r"<si>(.*?)</si>", book.read("xl/sharedStrings.xml").decode("utf-8"), re.S)]
    sheets = dict(re.findall(r'<sheet [^>]*name="([^"]+)"[^>]*r:id="([^"]+)"', book.read("xl/workbook.xml").decode()))
    check(name in sheets, f"{label}: sheet {name} missing (sheets: {sorted(sheets)})")
    rels = dict(re.findall(r'Id="([^"]+)"[^>]*Target="([^"]+)"', book.read("xl/_rels/workbook.xml.rels").decode()))
    xml = book.read("xl/" + rels[sheets[name]].removeprefix("/xl/")).decode("utf-8")
    cells = {}
    for attributes, body in re.findall(r"<c ([^>]*?)(?:/>|>(.*?)</c>)", xml, re.S):
        ref, value = re.search(r'r="([A-Z]+)(\d+)"', attributes), re.search(r"<v>(.*?)</v>", body)
        if value:
            cells[(ref[1], int(ref[2]))] = strings[int(value[1])] if 't="s"' in attributes else value[1]
    return cells


def column_order(column: str) -> tuple[int, str]:
    return len(column), column


def monthly_total(book: zipfile.ZipFile, name: str) -> pd.Series:
    """The 'Ukupno' row under the month headers: one unbroken run of months, in EUR."""
    cells = read_sheet(book, name)
    headers = {}
    for (column, row), text in cells.items():
        match = MONTH_LABEL.match(text.strip())
        if match and match[1] in ROMAN:
            headers.setdefault(row, []).append((column, pd.Period(f"{match[2]}-{ROMAN.index(match[1]) + 1:02d}", freq="M")))
    check(headers, f"Croatia wages: no month headers in sheet {name}")
    header_row = max(headers, key=lambda row: len(headers[row]))
    totals = [row for (column, row), text in cells.items() if column == "A" and text.strip() == "Ukupno" and row > header_row]
    check(totals, f"Croatia wages: no 'Ukupno' row under the headers in sheet {name}")
    total_row = min(totals)

    months = sorted(headers[header_row], key=lambda item: column_order(item[0]))
    run, skipped = [months[0]], []
    for column, month in months[1:]:
        if not skipped and month == run[-1][1] + 1:
            run.append((column, month))
        else:
            skipped.append(f"{column}={month}")
    if skipped:
        log.warning("Croatia wages: sheet %s, columns after %s ignored (not the next month): %s", name, run[-1][1],
                    ", ".join(skipped))
    values = {}
    for column, month in run:
        text = cells.get((column, total_row), "")
        check(re.fullmatch(r"\d+(\.\d+)?", text) is not None, f"Croatia wages: sheet {name} {month} value {text!r}")
        values[month] = float(text)
    return pd.Series(values).sort_index()


def splice(old: pd.Series, joppd: pd.Series) -> pd.DataFrame:
    check(old.index.min() == FIRST_MONTH, f"Croatia wages: sheet {OLD_SHEET} starts {old.index.min()}")
    check(old.index.max() >= JOPPD_FROM - 1, f"Croatia wages: sheet {OLD_SHEET} ends {old.index.max()}")
    check(joppd.index.min() <= JOPPD_FROM, f"Croatia wages: sheet {JOPPD_SHEET} starts {joppd.index.min()}")
    check(joppd.index.max() >= LAST_MONTH_AT_LEAST, f"Croatia wages: sheet {JOPPD_SHEET} ends {joppd.index.max()}")
    overlap = old.index.intersection(joppd.index)
    if len(overlap):
        log.info("Croatia wages: JOPPD vs old method over %d overlapping months: %+.2f%%", len(overlap),
                 (joppd[overlap].mean() / old[overlap].mean() - 1) * 100)
    eur = pd.concat([old[old.index < JOPPD_FROM], joppd[joppd.index >= JOPPD_FROM]])
    frame = pd.DataFrame({"period": eur.index, "eur": eur.values})
    check(frame["eur"].between(*PLAUSIBLE_EUR).all(), f"Croatia wages: values outside {PLAUSIBLE_EUR} EUR")
    gaps = pd.period_range(FIRST_MONTH, frame["period"].max(), freq="M").difference(pd.PeriodIndex(frame["period"]))
    check(gaps.empty, f"Croatia wages: missing months {', '.join(map(str, gaps[:6]))}")
    kuna = frame["period"] < EURO_FROM
    frame["net_wage"] = frame["eur"].where(~kuna, (frame["eur"] * HRK_PER_EUR).round(2))
    frame["currency"] = kuna.map({True: "HRK", False: "EUR"})
    frame["is_reconstructed"] = kuna
    frame["is_break"] = frame["period"] == JOPPD_FROM
    return frame


def pxweb_months() -> dict[str, list[tuple[pd.Period, float]]]:
    return {table.name: query(table, fetch(table.url).json()) for table in CROATIA_TABLES}


def extension(frame: pd.DataFrame, pxweb: dict) -> pd.DataFrame:
    """T01 months after the workbook's last month, in EUR."""
    last = frame["period"].max()
    months = [(month, value) for month, value in pxweb[EXTENSION_TABLE] if month > last]
    if not months:
        return frame.iloc[0:0]
    extra = pd.DataFrame({"period": [m for m, _ in months], "eur": [v for _, v in months]})
    check(extra["period"].min() == last + 1, f"Croatia wages: T01 does not continue from {last}")
    check(extra["eur"].between(*PLAUSIBLE_EUR).all(), f"Croatia wages: T01 values outside {PLAUSIBLE_EUR} EUR")
    return extra.assign(net_wage=extra["eur"], currency="EUR", is_reconstructed=False, is_break=False)


def crosscheck(published: pd.DataFrame, pxweb: dict) -> pd.DataFrame:
    """PxWeb values against the published workbook series, in the same currency, for every overlapping month."""
    rows = []
    for table in CROATIA_TABLES:
        for month, value in pxweb[table.name]:
            match = published[published["period"] == month]
            if match.empty:
                continue
            ours = match.iloc[0]
            check(ours["currency"] == table.currency, f"Croatia cross-check: {month} currency differs")
            rows.append({"period": str(month), "table": table.name, "currency": table.currency,
                         "pxweb_net_wage": value, "published_net_wage": ours["net_wage"],
                         "gap": value / ours["net_wage"] - 1})
    check(rows, "Croatia cross-check: no overlapping months")
    frame = pd.DataFrame(rows)
    frame["flagged"] = frame["gap"].abs() > CROSSCHECK_TOLERANCE
    frame["retrieved_date"] = run_date()
    log.info("Croatia cross-check: %d months compared, %d above %.0f%%", len(frame), int(frame["flagged"].sum()),
             CROSSCHECK_TOLERANCE * 100)
    return frame


def main() -> int:
    setup_logging()
    try:
        url = workbook_url()
        response = fetch_shared(url, "dzs_statistika_u_nizu_place.xlsx")  # fetch_gross_wages.py reads the same file
        book = zipfile.ZipFile(io.BytesIO(response.content))
        frame = splice(monthly_total(book, OLD_SHEET), monthly_total(book, JOPPD_SHEET))
        frame["from_t01"] = False
        try:
            pxweb = pxweb_months()
            clear_soft_failure("croatia_wages_pxweb")
        except Exception as failure:  # PxWeb only extends and cross-checks: fail soft
            log.warning("Croatia PxWeb failed, workbook months only this run: %s: %s", type(failure).__name__, failure)
            record_soft_failure("croatia_wages_pxweb", f"{type(failure).__name__}: {failure}")
            pxweb = None
        workbook = frame.copy()
        if pxweb is not None:
            extra = extension(frame, pxweb)
            frame = pd.concat([frame, extra.assign(from_t01=True)], ignore_index=True)
            log.info("Croatia wages: %d months from T01 after the workbook (%s)", len(extra),
                     f"{extra['period'].min()} to {extra['period'].max()}" if len(extra) else "none")
        jumps = []
        for _, rows in frame.groupby("currency", sort=False):  # no jump test across the HRK -> EUR switch
            jumps += find_period_jumps("dzs_place_9_3", "HR", [str(p) for p in rows["period"]],
                                       rows["net_wage"].tolist(), warn=JUMP_WARN, fail=JUMP_FAIL)
    except CheckFailed as failure:
        log.error("Sanity check failed, nothing written: %s", failure)
        return 1

    out = pd.DataFrame({
        "city": "Zagreb",
        "country_code": "HR",
        "period_type": "month",
        "period": frame["period"].astype(str),
        "period_start": frame["period"].map(lambda p: p.start_time.date()),
        "period_end": frame["period"].map(lambda p: p.end_time.date()),
        "net_wage": frame["net_wage"],
        "currency": frame["currency"],
        "obs_status": "",
        "is_break": frame["is_break"],
        "is_reconstructed": frame["is_reconstructed"],
        "note": [EXTENSION_NOTE if t01 else RECONSTRUCTED_NOTE if rebuilt else ""
                 for t01, rebuilt in zip(frame["from_t01"], frame["is_reconstructed"])],
        "source_name": [next(t.source_name for t in CROATIA_TABLES if t.name == EXTENSION_TABLE) if t01 else
                        "Croatian Bureau of Statistics (DZS), Statistika u nizu, "
                        + ("table 9.3.2 (old method)" if p < JOPPD_FROM else "table 9.3.1 (JOPPD forms)")
                        + ", average monthly paid net earnings, total"
                        for p, t01 in zip(frame["period"], frame["from_t01"])],
        "source_url": [next(t.url for t in CROATIA_TABLES if t.name == EXTENSION_TABLE) if t01 else url
                       for t01 in frame["from_t01"]],
        "retrieved_date": run_date(),
    })
    outputs = {"net_wage_croatia.csv": out}
    if pxweb is not None:
        try:
            outputs["net_wage_croatia_crosscheck.csv"] = crosscheck(workbook, pxweb)
        except CheckFailed as failure:  # cross-check fails soft
            log.warning("Croatia cross-check failed, skipped this run: %s", failure)
            record_soft_failure("croatia_wages_pxweb", str(failure))
    log.info("Croatia wages: %d months %s to %s (%d rebuilt from euro)", len(out), out["period"].iloc[0],
             out["period"].iloc[-1], int(out["is_reconstructed"].sum()))
    write_processed(outputs)
    record_period_jumps("wages_croatia", jumps)
    return 0


if __name__ == "__main__":
    sys.exit(main())
