"""Spot-check one price figure and the latest net wage per city against the source they came from.

Also one figure per new source (2026-12-20): a Deloitte Property Index figure for each city with an All-data line,
MPGI's Zagreb median (Official cross-check) and INSTAT's gross wage behind Tirana's calculated net.

For each figure: our value (data/processed, in the source's own unit), the value read again from the newest raw
copy in data/raw, and the value the publisher serves now. The readers here are small and generic (CSV column,
PxWeb key, JSON-stat index, spreadsheet cell by label) and do not reuse the fetchers' parsing. Requests reuse the
fetchers' URLs and query bodies, so the live column is the same publication read again today.

Usage: python qa/spot_check_sources.py [--offline]     (--offline: skip the live column)
Exit code 1 when any available value differs (a live value newer than ours is reported, not counted).
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import re
import sys
import zipfile
from pathlib import Path

import pandas as pd
import pdfplumber
import xlrd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from common import fetch, latest_raw_copy, RAW_DIR  # noqa: E402
from fetch_wages_croatia import read_sheet  # noqa: E402  (generic xlsx cell reader)
import fetch_kosovo  # noqa: E402
import fetch_wages_pxweb as pxweb  # noqa: E402

P = ROOT / "data" / "processed"


def processed(name: str) -> pd.DataFrame:
    return pd.read_csv(P / name)


def raw(name: str) -> bytes:
    path = latest_raw_copy(RAW_DIR, name)
    if path is None:
        raise FileNotFoundError(name)
    return path.read_bytes()


def raw_glob(pattern: str) -> bytes:
    """Newest raw file matching a glob (for files named after their release, e.g. FZS)."""
    paths = sorted(RAW_DIR.glob(f"*/{pattern}"), key=lambda p: (p.parent.name, p.name))
    return paths[-1].read_bytes()


# ---- readers ----------------------------------------------------------------------------------------------------

def bis(content: bytes, period: str) -> float:
    rows = csv.DictReader(io.StringIO(content.decode("utf-8-sig")))
    return next(float(r["OBS_VALUE"]) for r in rows if r["TIME_PERIOD"] == period)


def pxweb_json(content: bytes, *codes: str) -> float:
    """The value whose key holds every code given."""
    data = json.loads(content.decode("utf-8-sig"))["data"]
    return next(float(d["values"][0]) for d in data if all(c in d["key"] for c in codes))


def kas_index(content: bytes, period: str) -> float:
    rows = list(csv.reader(io.StringIO(content.decode("cp1252"))))
    return next(float(v) for label, v in rows[1:] if label == period.replace("-", ""))


def sors(content: bytes, year: str, month: str) -> float:
    rows = csv.DictReader(io.StringIO(content.decode("utf-8-sig")))
    return next(float(r["vrednost"]) for r in rows if r["god"] == year and r["mes"] == month and r["IDTer"] == "RS")


def json_stat(content: bytes, geo: str, time: str) -> float:
    doc = json.loads(content)
    ids, sizes = doc["id"], doc["size"]
    position = {d: 0 for d in ids}
    position["geo"] = doc["dimension"]["geo"]["category"]["index"][geo]
    position["time"] = doc["dimension"]["time"]["category"]["index"][time]
    flat = 0
    for d, size in zip(ids, sizes):
        flat = flat * size + position[d]
    return float(doc["value"][str(flat)])


def monstat_wage(content: bytes, year: str) -> float:
    text = content.decode("utf-8", errors="replace")
    neto = json.loads(re.search(r"const NETO\s*=\s*(\{.*?\});", text, re.S)[1])
    return float(neto[year][0])  # first sector = Total


def monstat_price(content: bytes, label: str) -> float:
    sheet = xlrd.open_workbook(file_contents=content).sheet_by_name("PricesOfDwellingsInNewResBuildi")
    header = next(r for r in range(10) if str(sheet.cell_value(r, 1)).strip() == "Period")
    column = next(c for c in range(sheet.ncols) if "Podgorica" in str(sheet.cell_value(header, c)))
    row = next(r for r in range(sheet.nrows)
               if re.sub(r"\s*\(p\)|\[\d+\]", "", str(sheet.cell_value(r, 1))).strip() == label)
    return float(sheet.cell_value(row, column))


def fzs_price(content: bytes) -> float:
    sheet = xlrd.open_workbook(file_contents=content).sheet_by_index(0)
    total = next((r, c) for r in range(sheet.nrows) for c in range(sheet.ncols)
                 if str(sheet.cell_value(r, c)).strip() == "ukupno")
    row = next(r for r in range(total[0], sheet.nrows) if str(sheet.cell_value(r, 0)).strip() == "Sarajevo")
    return float(sheet.cell_value(row, total[1]))


def xlsx_cells(content: bytes, sheet: str | None = None) -> dict:
    book = zipfile.ZipFile(io.BytesIO(content))
    names = re.findall(r'<sheet [^>]*name="([^"]+)"', book.read("xl/workbook.xml").decode("utf-8"))
    return read_sheet(book, sheet or names[0], "spot check")


def fzs_wage(content: bytes, header: str) -> float:
    cells = xlsx_cells(content)
    head = next((col, row) for (col, row), text in cells.items() if " ".join(text.split()) == header)
    total = next(row for (col, row), text in cells.items() if text.strip().upper() == "UKUPNO")
    return float(cells[(head[0], total)])


def dzs_zagreb(content: bytes, year: str, half: str) -> float:
    cells = xlsx_cells(content, "3.1.8.")
    zagreb = min(row for (col, row), text in cells.items() if col == "A" and text.strip() == "Zagreb")
    year_cell = next((col, row) for (col, row), text in cells.items() if text.strip().rstrip(".") == year and row < zagreb)
    columns = sorted({col for (col, row), text in cells.items() if row == year_cell[1] + 1 and text.strip() == half},
                     key=lambda c: (len(c), c))
    column = next(c for c in columns if (len(c), c) >= (len(year_cell[0]), year_cell[0]))
    return float(cells[(column, zagreb)])


def gurs_median(content: bytes) -> float:
    with pdfplumber.open(io.BytesIO(content)) as pdf:
        for page in pdf.pages:
            text = page.extract_text() or ""
            if "sekundarnem trgu" in text and "(mediana)" in text:
                row = re.search(r"^(?:TAO )?LJUBLJANA [\d.]+ [\d.]+ ([\d.]+) [\d.]+", text, re.M)
                if row:
                    return float(row[1].replace(".", ""))
    raise ValueError("no Ljubljana row")


def deloitte_figure(content: bytes, label: str) -> float:
    """The EUR/sqm printed right of a city label (after its country code) on the same baseline of a chart page."""
    with pdfplumber.open(io.BytesIO(content)) as pdf:
        for page in pdf.pages:
            words = page.extract_words()
            for word in words:
                if word["text"].rstrip("*#") != label:
                    continue
                after = sorted((w for w in words if abs(w["top"] - word["top"]) < 3 and w["x0"] > word["x1"]),
                               key=lambda w: w["x0"])[:2]
                texts = [w["text"] for w in after]
                if texts and re.fullmatch(r"\(?[A-Z]{2}\)?[*#]*", texts[0]):
                    texts = texts[1:]
                if texts and re.fullmatch(r"\d,\d{3}", texts[0]):
                    return float(texts[0].replace(",", ""))
    raise ValueError(f"{label} not found")


def mpgi_median(content: bytes) -> float:
    """Grad Zagreb's median for the edition year (second median in the table 3.2 row)."""
    with pdfplumber.open(io.BytesIO(content)) as pdf:
        for page in pdf.pages:
            row = re.search(r"^Grad Zagreb [\d.]+ [\d.]+ -?[\d,]+% [\d.]+ ([\d.]+) -?[\d,]+%$", page.extract_text() or "", re.M)
            if row:
                return float(row[1].replace(".", ""))
    raise ValueError("no Grad Zagreb row")


def instat_gross(content: bytes, header: str) -> float:
    cells = xlsx_cells(content)
    column = next(col for (col, row), text in cells.items() if text.strip() == header)
    row = next(row for (col, row), text in cells.items() if text.strip() == "Average monthly wage gross per employee")
    return float(cells[(column, row)])


# ---- checks -----------------------------------------------------------------------------------------------------

def our(name: str, **match) -> tuple[float, str]:
    frame = processed(name)
    for key, value in match.items():
        frame = frame[frame[key].astype(str) == str(value)]
    row = frame.iloc[-1]
    return row, row["source_url"] if "source_url" in row else ""


def series_url(key: str) -> str:
    frame = pd.concat([processed("apartment_index_series.csv"), processed("apartment_index_series_pristina.csv")])
    return frame.loc[frame["series_key"] == key, "source_url"].iloc[0]


def pxweb_table(name: str):
    tables = pxweb.CROATIA_TABLES + [t for country in pxweb.COUNTRIES for t in country.tables]
    table = next(t for t in tables if t.name == name)
    body = {"query": [{"code": c, "selection": {"filter": "item", "values": v}} for c, v in table.selection.items()],
            "response": {"format": "json"}}
    return table, lambda: fetch(table.url, method="POST", json_body=body).content


def kas_year_code(year: int) -> str:
    """tab01 codes years from the newest down (0 = the latest year); read the mapping from the metadata."""
    table, _ = pxweb_table("kas_tab01")
    meta = fetch(table.url).json()
    years = next(v for v in meta["variables"] if v["code"] == "Viti")
    return years["values"][years["valueTexts"].index(str(year))]


def checks() -> list[dict]:
    items = []

    def add(city, figure, period, unit, ours, source, reader, raw_bytes, live_bytes):
        items.append(dict(city=city, figure=figure, period=period, unit=unit, ours=ours, source=source,
                          reader=reader, raw=raw_bytes, live=live_bytes))

    index = processed("apartment_index.csv")
    for city, key, period in (("Skopje", "Q.MK.2.8.0.0.1.0", "2026-Q3"), ("Belgrade", "Q.RS.6.8.0.3.6.0", "2026-Q2"),
                              ("Sofia", "Q.BG.2.1.0.1.1.0", "2026-Q2"), ("Athens", "Q.GR.3.8.0.0.1.0", "2026-Q2"),
                              ("Bucharest", "Q.RO.2.8.1.1.6.0", "2026-Q2")):
        ours = index.loc[(index["series_key"] == key) & (index["period"] == period), "index_value"].iloc[0]
        url = series_url(key)
        name = f"bis_dpp_{key.replace('.', '_')}.csv"
        add(city, f"BIS price index {key}", period, "index, national currency", ours, url,
            lambda c, p=period: bis(c, p), lambda n=name: raw(n), lambda u=url: fetch(u).content)

    ours = processed("apartment_index_pristina.csv").set_index("period").loc["2026-Q3", "index_value"]
    add("Pristina", "KAS price index IPBN02, Pristina region", "2026-Q3", "index, 2018 = 100", ours,
        fetch_kosovo.TABLE_URL, lambda c: kas_index(c, "2026-Q3"), lambda: raw("ask_ipbn02_pristina_index.csv"),
        lambda: fetch(fetch_kosovo.TABLE_URL, method="POST", json_body=fetch_kosovo.QUERY).content)

    row, url = our("apartment_level_podgorica.csv", period="2026-Q3")
    add("Podgorica", "MONSTAT €/m², new dwellings, Podgorica", "2026-Q3 (preliminary)", "€/m²", row["eur_per_m2"], url,
        lambda c: monstat_price(c, "IIIQ 2026"), lambda: raw("monstat_dwelling_prices_new_buildings.xls"),
        lambda u=url: fetch(u).content)

    row, url = our("apartment_level_sarajevo.csv", period="2026-Q3")
    add("Sarajevo", "FZS KM/m², sold new dwellings, Sarajevo", "2026-Q3 (first results)", "KM/m²", row["bam_per_m2"],
        url, fzs_price, lambda: raw_glob("fzs_2026_11_2.3.3.xls"), lambda u=url: fetch(u).content)

    row, url = our("apartment_level_zagreb.csv", period="2026-H1")
    add("Zagreb", "DZS €/m², new dwellings sold, Zagreb (table 3.1.8)", "2026-H1", "€/m²", row["eur_per_m2"], url,
        lambda c: dzs_zagreb(c, "2026", "I. – VI."), lambda: raw("dzs_statistika_u_nizu_msi_gradevinarstvo.xlsx"),
        lambda u=url: fetch(u).content)

    anchors = processed("apartment_anchor_ljubljana.csv")
    row = anchors[anchors["period"] == "2026-H1"].iloc[0]
    add("Ljubljana", "GURS median €/m², used flats, Ljubljana (level anchor)", "2026-H1", "€/m²", row["eur_per_m2"],
        row["source_url"], gurs_median, lambda: raw("gurs_Polletno_porocilo_za_leto_2026.pdf"),
        lambda u=row["source_url"]: fetch(u).content)

    for city, file, name, codes in (("Skopje", "net_wage_north_macedonia.csv", "makstat_175_neto", ("100", "202609")),
                                     ("Ljubljana", "net_wage_slovenia.csv", "sistat_0701015S", ("2026M09",)),
                                     ("Zagreb", "net_wage_croatia.csv", "dzs_T01", ("2026", "9"))):
        row, url = our(file, period="2026-09")
        table, live = pxweb_table(name)
        add(city, "Net wage, " + row["source_name"].split(",")[0], "2026-09", row["currency"], row["net_wage"],
            table.url, lambda c, k=codes: pxweb_json(c, *k), lambda n=name: raw(f"{n}.json"), live)

    row, url = our("net_wage_serbia.csv", period="2026-09")
    add("Belgrade", "Net wage, SORS (Republic of Serbia)", "2026-09", "RSD", row["net_wage"], url,
        lambda c: sors(c, "2026", "09"), lambda: raw("sors_2403040101IND01_net_wage.csv"), lambda u=url: fetch(u).content)

    row, url = our("net_wage_fbih.csv", period="2026-10")
    add("Sarajevo", "Net wage, FZS (Federation of BiH)", "2026-10", "KM", row["net_wage"], url,
        lambda c: fzs_wage(c, "X 2026"), lambda: raw_glob("fzs_2026_12_8.1.10.xlsx"), lambda u=url: fetch(u).content)

    row, url = our("net_wage_montenegro.csv", period="2025")
    add("Podgorica", "Net wage, MONSTAT (Montenegro), annual average", "2025", "EUR", row["net_wage"], url,
        lambda c: monstat_wage(c, "2025"), lambda: raw("monstat_zarade_podaci.html"), lambda u=url: fetch(u).content)

    row, url = our("net_wage_kosovo.csv", period="2025")
    table, live = pxweb_table("kas_tab01")
    add("Pristina", "Net wage, KAS (Kosovo), annual", "2025", "EUR", row["net_wage"], table.url,
        lambda c: pxweb_json(c, kas_year_code(2025)), lambda: raw("kas_tab01.json"), live)

    points = processed("apartment_points_deloitte.csv")
    for city, label, year, raw_name in (
            ("Athens", "Athens", 2024, "deloitte_Deloitte_Property_Index_2025.pdf"),
            ("Tirana", "Tirana", 2024, "deloitte_Deloitte_Property_Index_2025.pdf"),
            ("Bucharest", "Bucharest", 2024, "deloitte_Deloitte_Property_Index_2025.pdf"),
            ("Ljubljana", "Ljublana", 2024, "deloitte_Deloitte_Property_Index_2025.pdf"),
            ("Sarajevo", "Sarajevo", 2024, "deloitte_Deloitte_Property_Index_2025.pdf"),
            ("Belgrade", "Belgrade", 2025, "deloitte_deloitte-property-index-2026.pdf")):
        row = points[(points["city"] == city) & (points["period"] == year)].iloc[0]
        add(city, f"All data: Deloitte Property Index, {row['price_basis']}, {row['dwelling_scope']}", str(year),
            "€/m²", row["eur_per_m2"], row["source_url"], lambda c, l=label: deloitte_figure(c, l),
            lambda n=raw_name: raw(n), lambda u=row["source_url"]: fetch(u).content)

    row, url = our("apartment_level_zagreb_mpgi.csv", period="2025")
    add("Zagreb", "MPGI median €/m², all flats sold, Grad Zagreb (cross-check)", "2025", "€/m²", row["eur_per_m2"], url,
        mpgi_median, lambda: raw("mpgi_Pregled-trzista-nekretnina-2025.pdf"), lambda u=url: fetch(u).content)

    row, url = our("gross_wage_albania.csv", period="2026Q3")
    add("Tirana", "Gross wage, INSTAT (Albania), input to the calculated net", "2026-Q3", "ALL", row["gross_wage"], url,
        lambda c: instat_gross(c, "III/26"), lambda n=url.rsplit("/", 1)[-1]: raw(f"instat_{n}"),
        lambda u=url: fetch(u).content)

    eurostat = processed("net_earnings_eurostat.csv")
    for city, geo in (("Sofia", "BG"), ("Athens", "EL"), ("Bucharest", "RO")):
        row = eurostat[(eurostat["city"] == city) & (eurostat["period"].astype(str) == "2025")].iloc[0]
        add(city, "Eurostat model net earnings (earn_nt_net, 100% AW, single)", "2025", "EUR per year",
            row["eur_per_year_net"], row["source_url"], lambda c, g=geo: json_stat(c, g, "2025"),
            lambda: raw("eurostat_earn_nt_net_eur_net.json"), lambda u=row["source_url"]: fetch(u).content)
    return items


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--offline", action="store_true", help="skip the live column")
    args = parser.parse_args()
    rows, failures = [], 0
    for item in checks():
        values = {}
        for column in ("raw", "live"):
            if column == "live" and args.offline:
                values[column] = "skipped"
                continue
            try:
                values[column] = item["reader"](item[column]())
            except Exception as error:  # report and carry on: one unreadable source must not hide the others
                values[column] = f"error: {type(error).__name__}: {str(error)[:80]}"
        ours = float(item["ours"])
        same = lambda v: isinstance(v, float) and abs(v - ours) <= max(0.005, abs(ours) * 1e-6)  # noqa: E731
        status = "ok" if same(values["raw"]) and (same(values["live"]) or values["live"] == "skipped") else "DIFF"
        failures += status == "DIFF"
        rows.append({**{k: item[k] for k in ("city", "figure", "period", "unit")}, "ours": ours,
                     "raw": values["raw"], "live": values["live"], "status": status, "source": item["source"]})
    print(f"{len(rows)} figures checked, {len(rows) - failures} agree, {failures} differ.\n")
    show = lambda v: f"{v:g}" if isinstance(v, float) else v  # noqa: E731
    for r in rows:
        print(f"{r['status']:4} {r['city']:10} {r['figure']} ({r['period']}, {r['unit']}): "
              f"ours {show(r['ours'])} | raw {show(r['raw'])} | live {show(r['live'])}")
        print(f"     {r['source']}")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
