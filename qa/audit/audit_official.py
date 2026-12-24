"""Official data audit: our published numbers against the publishers' own figures.

Runs weekly in GitHub Actions after a data refresh that changed a price or wage file (.github/workflows/weekly.yml),
and by hand. Changes no pipeline or input data. Writes:
    qa/audit/audit_points.csv    A1: every check point, the value the report uses and the publisher table it should match
    qa/audit/audit_results.csv   A2/A3: one row per check (a point can be checked against BIS and the national publisher),
                                 the publisher's figure, the difference and the classification
    qa/audit/audit_summary.md    the summary per capital and every case that is not a plain match
    docs/data-audit.md           the reader version: its generated blocks (audit_report.py)
    data/processed/audit_summary.csv   one row of counts, read by the report's "Data audit" lines

Points: for every capital with Official data, the first quarter of the base year, a middle quarter (2018-Q2) and the
latest quarter shown (the € level, or the € index on an index-only line), the latest net wage (and the gross it is
calculated from, Tirana); gold € per kg in 2010, mid-period and the latest week; and the monthly average rate of every
non-euro currency on two dates.

Every publisher figure is read fresh by this script from the publisher itself (API, CSV, workbook or release PDF),
never from data/raw, never through Frankfurter, and parsed here, not by the pipeline's fetchers. Derived figures are
re-derived here from the raw publisher numbers by the documented method (docs/methodology.md): € from local currency
at the central bank's own monthly average (mean of its daily rates), index lines converted and rebased to the base
year, levels carried by an index (anchor x index(q) / index(anchor)), Tirana's net from INSTAT's gross with Albania's
tax rules coded here from the law (Law 29/2023 arts. 22, 24; contributions 9.5% + 1.7%).

Unpublished sources (RGZ Serbia) and sources whose terms do not allow reuse (INS Romania): only match / mismatch and
the difference in % are written, never their values. Publishers that answer scripts with a bot check, a login or a
web form only are not bypassed: the point is marked "not machine-readable" with the URL.

Classification: match (|difference| <= 0.5%), explained (EXPLAINED below: revision, rounding, basis or conversion,
each with its reason), unexplained (a mismatch), and three ways a check is not done: not machine-readable (bot check,
login, or no machine-readable file for the period), source unavailable (network error, HTTP 5xx) and read error (the
publisher's file could not be parsed). Nothing is fixed here.

Exit code 1 only on an unexplained mismatch, after every output is written, so the result is committed and shown
honestly. Not-done checks are warnings: a source down, or a point that was checkable in the last committed results.

Usage:
    python qa/audit/audit_official.py                 # fetch everything (a few minutes, polite pauses)
    python qa/audit/audit_official.py --cache DIR     # keep fetched files in DIR and reuse them (development)
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import re
import sys
import time
import zipfile
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from urllib.parse import urljoin, urlparse, quote
from xml.etree import ElementTree

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import USER_AGENT  # noqa: E402  (the project's honest User-Agent)
import audit_report  # noqa: E402  (qa/audit: the reader outputs and the report's wording)

PROCESSED = ROOT / "data" / "processed"
OUT = Path(__file__).resolve().parent
TODAY = date.today().isoformat()
MATCH_TOLERANCE = 0.005
PAUSE_SECONDS = 1.0
TIMEOUT = 60
MIDDLE_QUARTER = "2018-Q2"
WITHHELD = {"RGZ Serbia": "unpublished source (RGZ reuse terms unclear)",
            "INS Romania": "INS terms do not allow reuse"}


# ---- HTTP: one request at a time, a pause per host, optional cache -------------------------------------------------

class NotMachineReadable(Exception):
    """The publisher answers scripts with a bot check, a login or a form only."""


class Http:
    def __init__(self, cache: Path | None):
        self.cache = cache
        self.memory: dict[str, bytes] = {}  # a file read twice in one run is downloaded once
        self.last_call: dict[str, float] = {}
        self.session = requests.Session()
        self.session.headers["User-Agent"] = USER_AGENT
        if cache:
            cache.mkdir(parents=True, exist_ok=True)

    def get(self, url: str, *, method: str = "GET", body: dict | None = None, accept: str | None = None) -> bytes:
        key = hashlib.sha1(f"{method} {url} {json.dumps(body, sort_keys=True)}".encode()).hexdigest()
        if key in self.memory:
            return self.memory[key]
        cached = self.cache / key if self.cache else None
        if cached and cached.exists():
            return cached.read_bytes()
        host = urlparse(url).netloc
        wait = PAUSE_SECONDS - (time.monotonic() - self.last_call.get(host, 0))
        if wait > 0:
            time.sleep(wait)
        headers = {"Accept": accept} if accept else {}
        for attempt in range(3):
            try:
                response = self.session.request(method, url, json=body, headers=headers, timeout=TIMEOUT)
            except (requests.ConnectionError, requests.Timeout):
                if attempt == 2:
                    raise
                time.sleep(5 * (attempt + 1))
                continue
            if response.status_code in (429, 500, 502, 503, 504) and attempt < 2:
                time.sleep(5 * (attempt + 1))
                continue
            break
        self.last_call[host] = time.monotonic()
        text = response.content[:4000].decode("utf-8", errors="replace")
        if response.status_code in (401, 403) or any(m in text for m in ("cf-chl", "challenge-platform", "Just a moment")):
            raise NotMachineReadable(f"HTTP {response.status_code} (bot check or login) at {url}")
        response.raise_for_status()
        if cached:
            cached.write_bytes(response.content)
        self.memory[key] = response.content
        return response.content


# ---- Small readers: xlsx without openpyxl, PxWeb, JSON-stat ---------------------------------------------------------

def xlsx_sheets(content: bytes) -> dict[str, dict[tuple[int, int], str]]:
    """Every sheet as {(row, column): text}, 1-based, shared and inline strings resolved."""
    ns = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
    book = zipfile.ZipFile(io.BytesIO(content))
    shared = []
    if "xl/sharedStrings.xml" in book.namelist():
        root = ElementTree.fromstring(book.read("xl/sharedStrings.xml"))
        shared = ["".join(t.text or "" for t in si.iter(f"{{{ns['m']}}}t")) for si in root.findall("m:si", ns)]
    workbook = ElementTree.fromstring(book.read("xl/workbook.xml"))
    rels = ElementTree.fromstring(book.read("xl/_rels/workbook.xml.rels"))
    targets = {r.get("Id"): r.get("Target") for r in rels}
    sheets = {}
    for sheet in workbook.find("m:sheets", ns):
        rid = sheet.get("{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id")
        path = "xl/" + targets[rid].lstrip("/").removeprefix("xl/")
        cells = {}
        for c in ElementTree.fromstring(book.read(path)).iter(f"{{{ns['m']}}}c"):
            ref = re.match(r"([A-Z]+)(\d+)", c.get("r"))
            column = 0
            for letter in ref[1]:
                column = column * 26 + ord(letter) - 64
            v, kind = c.find("m:v", ns), c.get("t")
            if kind == "s" and v is not None:
                text = shared[int(v.text)]
            elif kind == "inlineStr":
                text = "".join(t.text or "" for t in c.iter(f"{{{ns['m']}}}t"))
            else:
                text = v.text if v is not None else ""
            if text not in ("", None):
                cells[(int(ref[2]), column)] = text.strip()
        sheets[sheet.get("name")] = cells
    return sheets


def pxweb(http: Http, url: str, selection: dict[str, list[str]]) -> tuple[dict, list[dict]]:
    """POST a PxWeb query; return the table metadata and the cells as {variable code: value code, 'value': text}."""
    meta = json.loads(http.get(url))
    body = {"query": [{"code": c, "selection": {"filter": "item", "values": v}} for c, v in selection.items()],
            "response": {"format": "json"}}
    data = json.loads(http.get(url, method="POST", body=body))
    columns = [c["code"] for c in data["columns"] if c.get("type") != "c"]
    cells = [{**dict(zip(columns, cell["key"])), "value": cell["values"][0]} for cell in data["data"]]
    return meta, cells


def number(text: str) -> float | None:
    text = str(text).strip().replace("\u00a0", "").replace(" ", "")
    if text in ("", "-", "..", "...", "x", ":"):
        return None
    return float(text.replace(",", ".")) if re.fullmatch(r"-?\d+(,\d+)?", text) else float(text)


# ---- Central banks: monthly averages of the published daily rates (units per EUR) -----------------------------------

FIXED = {"BAM": 1.95583, "BGN": 1.95583}


class Rates:
    """units per EUR by month, read from each currency's own central bank, cached per year."""

    def __init__(self, http: Http):
        self.http = http
        self.years: dict[tuple[str, int], dict[str, float]] = {}
        self.sources: dict[str, str] = {}

    def month(self, currency: str, month: str) -> float:
        if currency == "EUR":
            return 1.0
        if currency in FIXED:
            return FIXED[currency]
        if currency == "HRK" and month >= "2023-01":
            return 7.53450
        year = int(month[:4])
        if (currency, year) not in self.years:
            self.years[(currency, year)] = READERS[currency](self, year)
        values = self.years[(currency, year)]
        if month not in values:
            raise KeyError(f"{currency}: no published rates for {month}")
        return values[month]

    def mean(self, currency: str, months: list[str]) -> float:
        return sum(self.month(currency, m) for m in months) / len(months)

    def quarter(self, currency: str, quarter: str) -> float:
        return self.mean(currency, months_of(quarter))


def monthly_mean(daily: dict[str, float]) -> dict[str, float]:
    by_month: dict[str, list[float]] = {}
    for day, value in daily.items():
        by_month.setdefault(day[:7], []).append(value)
    return {m: sum(v) / len(v) for m, v in by_month.items()}


def bnr_year(http: Http, year: int) -> dict[str, dict[str, float]]:
    """BNR yearly XML: {date: {currency: RON per unit}} (EUR, and XAU in RON per gram)."""
    xml = http.get(f"https://curs.bnr.ro/files/xml/years/nbrfxrates{year}.xml").decode("utf-8")
    days = {}
    for day, body in re.findall(r'<Cube date="(\d{4}-\d{2}-\d{2})">(.*?)</Cube>', xml, re.DOTALL):
        rates = {}
        for cur, mult, value in re.findall(r'<Rate currency="([A-Z]{3})"(?: multiplier="(\d+)")?>([\d.]+)</Rate>', body):
            rates[cur] = float(value) / (int(mult) if mult else 1)
        days[day] = rates
    return days


def read_ron(rates: Rates, year: int) -> dict[str, float]:
    rates.sources["RON"] = "https://curs.bnr.ro/files/xml/years/nbrfxratesYYYY.xml (one file per year used)"
    return monthly_mean({d: r["EUR"] for d, r in bnr_year(rates.http, year).items() if "EUR" in r})


def read_mkd(rates: Rates, year: int) -> dict[str, float]:
    """NBRM rate lists for the year: mean of the distinct published lists (datum_f) per month, EUR middle rate."""
    url = ("https://www.nbrm.mk/KLServiceNOV/GetExchangeRate?StartDate=01.01.{y}&EndDate=31.12.{y}&format=json"
           .format(y=year))
    rates.sources["MKD"] = url.replace(str(year), "YYYY") + " (one call per year used)"
    lists = {}
    for row in json.loads(rates.http.get(url).decode("utf-8")):
        if row["oznaka"] == "EUR":
            day = pd.Timestamp(row["datum_f"]).strftime("%Y-%m-%d")
            lists[day] = float(row["sreden"])
    return monthly_mean({d: v for d, v in lists.items() if d.startswith(str(year))})


NBS_AVERAGES = "https://www.nbs.rs/export/sites/NBS_site/documents/statistika/ino_ekonomski_odnosi/SBEOI11.xlsx"
MONTH_NAMES = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
               "November", "December"]


def read_rsd(rates: Rates, year: int) -> dict[str, float]:
    """NBS table 1.3.14, sheet Eng: official monthly average RSD per EUR (column C), months from row 35 (2002-01)."""
    rates.sources["RSD"] = NBS_AVERAGES
    cells = xlsx_sheets(rates.http.get(NBS_AVERAGES))["Eng"]
    values, current_year = {}, None
    for row in range(35, max(r for r, _ in cells) + 1):
        if re.fullmatch(r"\d{4}(\.0)?", cells.get((row, 1), "")):
            current_year = int(float(cells[(row, 1)]))
        month = cells.get((row, 2), "").strip()
        names = [m[:3] for m in MONTH_NAMES]
        if current_year and month[:3] in names and len(month) <= 9 and number_or_none(cells.get((row, 3), "")) is not None:
            values[f"{current_year}-{names.index(month[:3]) + 1:02d}"] = number(cells[(row, 3)])
    return values


def read_hrk(rates: Rates, year: int) -> dict[str, float]:
    """HNB rate lists: each list (broj_tecajnice) once, on its first application day; mean per month, EUR middle."""
    url = f"https://api.hnb.hr/tecajn/v2?datum-primjene-od={year}-01-01&datum-primjene-do={year}-12-31&valuta=EUR"
    rates.sources["HRK"] = url.replace(str(year), "YYYY") + " (one call per year used)"
    lists: dict[str, tuple[str, float]] = {}
    for row in json.loads(rates.http.get(url)):
        key, day = row["broj_tecajnice"], row["datum"]
        if key not in lists or day < lists[key][0]:
            lists[key] = (day, float(row["srednji_tecaj"].replace(",", ".")))
    return monthly_mean(dict(lists.values()))


BOA_ARCHIVE = "https://www.bankofalbania.org/Markets/Official_exchange_rate/Exchage_rate_archive/"
BOA_MONTHS = ["Janar", "Shkurt", "Mars", "Prill", "Maj", "Qershor", "Korrik", "Gusht", "Shtator", "Tetor", "Nëntor",
              "Dhjetor"]


def read_all(rates: Rates, year: int) -> dict[str, float]:
    """Bank of Albania yearly archive: one sheet per month, the EUR row ends with the official monthly average.
    Years without an archive file yet (the current year) come from Banca d'Italia's monthly averages."""
    page = rates.http.get(BOA_ARCHIVE).decode("utf-8", errors="replace")
    links = [l for l in re.findall(r'href="([^"]+\.xlsx?)"', page, re.IGNORECASE)
             if re.search(rf"(?<![\d]){year}(?![\d])", l.rsplit("/", 1)[-1])]
    if not links:
        rates.sources[f"ALL {year}"] = BDI_MONTHLY.format(month=1, year=year) + " (no Bank of Albania file yet)"
        values = {}
        for m in range(1, 13):
            month = f"{year}-{m:02d}"
            if month < TODAY[:7]:
                try:
                    values[month] = bdi_month(rates.http, month, "ALL")[0]
                except StopIteration:  # no average published for that month yet
                    pass
        return values
    url = urljoin(BOA_ARCHIVE, links[0].replace(" ", "%20"))
    rates.sources["ALL"] = url
    content = rates.http.get(url)
    if content[:2] == b"PK":
        sheets = {name: cells for name, cells in xlsx_sheets(content).items()}
    else:
        import xlrd
        book = xlrd.open_workbook(file_contents=content)
        sheets = {s.name: {(r + 1, c + 1): str(s.cell_value(r, c)).strip() for r in range(s.nrows) for c in range(s.ncols)
                           if str(s.cell_value(r, c)).strip()} for s in book.sheets()}
    values = {}
    for name, cells in sheets.items():
        month = next((i for i, m in enumerate(BOA_MONTHS) if name.strip().lower().startswith(m.lower()[:4])), None)
        if month is None:
            continue
        eur_row = next((r for (r, c), t in cells.items() if re.sub(r"\s", "", t).upper() == "EURO"), None)
        if eur_row is None:
            continue
        numbers = [number(t) for (r, c), t in sorted(cells.items()) if r == eur_row and number_or_none(t) is not None]
        if numbers:
            values[f"{year}-{month + 1:02d}"] = numbers[-1]
    return values


def number_or_none(text: str) -> float | None:
    try:
        return number(text)
    except ValueError:
        return None


BDI_MONTHLY = ("https://tassidicambio.bancaditalia.it/terzevalute-wf-web/rest/v1.0/monthlyAverageRates"
               "?month={month}&year={year}&currencyIsoCode=EUR&lang=en")


def bdi_month(http: Http, month: str, currency: str) -> tuple[float, str]:
    url = BDI_MONTHLY.format(month=int(month[5:]), year=month[:4])
    rates = json.loads(http.get(url, accept="application/json"))["rates"]
    return next(float(r["avgRate"]) for r in rates if r["isoCode"] == currency), url


def ecb_month(http: Http, month: str, currency: str) -> tuple[float, str]:
    url = (f"https://data-api.ecb.europa.eu/service/data/EXR/M.{currency}.EUR.SP00.A?format=csvdata"
           f"&startPeriod={month}&endPeriod={month}")
    frame = pd.read_csv(io.BytesIO(http.get(url)))
    return float(frame["OBS_VALUE"].iloc[0]), url


READERS: dict = {"RON": read_ron, "MKD": read_mkd, "RSD": read_rsd, "HRK": read_hrk, "ALL": read_all}
ALTERNATES = {"RSD": ("Banca d'Italia", lambda http, m: bdi_month(http, m, "RSD")),
              "ALL": ("Banca d'Italia", lambda http, m: bdi_month(http, m, "ALL")),
              "RON": ("ECB", lambda http, m: ecb_month(http, m, "RON"))}


def fixed_rate(http: Http, check, currency: str) -> None:
    """BAM: CBBH's daily list for the month (EUR middle). BGN: BNB publishes no file stating the rate, so the ECB's
    monthly series (4 decimals) is the script-readable check."""
    month = check.point.period
    if currency == "BAM":
        start = pd.Timestamp(f"{month}-01")
        end = start + pd.offsets.MonthEnd(0)
        fmt = "%a, %d %b %Y 00:00:00 GMT"
        url = (f"https://www.cbbh.ba/CurrencyExchange/GetJsonForPeriod?dateFrom={quote(start.strftime(fmt))}"
               f"&dateTo={quote(end.strftime(fmt))}")
        days = json.loads(http.get(url))
        values = [float(i["Middle"]) for d in days for i in d["CurrencyExchangeItems"] if i["AlphaCode"] == "EUR"]
        check.value, check.urls, check.method = sum(values) / len(values), [url], "api"
        check.note = f"CBBH daily lists, {len(values)} days, EUR middle rate"
    else:
        check.publisher = "ECB (BNB publishes no machine-readable statement of the rate)"
        check.value, url = ecb_month(http, month, "BGN")
        check.urls, check.method, check.note = [url], "api", "ECB monthly average, published to 4 decimals (1.9558)"


def months_of(period: str) -> list[str]:
    """2018-Q2 -> 2018-04..06; 2019-H1 -> 2019-01..06; 2025 -> 2025-01..12; 2026-10 -> itself."""
    if re.fullmatch(r"\d{4}-\d{2}", period):
        return [period]
    year = int(period[:4])
    if "-Q" in period:
        q = int(period[-1])
        return [f"{year}-{m:02d}" for m in range(3 * q - 2, 3 * q + 1)]
    if "-H" in period:
        h = int(period[-1])
        return [f"{year}-{m:02d}" for m in range(6 * h - 5, 6 * h + 1)]
    return [f"{year}-{m:02d}" for m in range(1, 13)]


def month_range(first: str, last: str) -> list[str]:
    return [str(p) for p in pd.period_range(first, last, freq="M")]


def quarters_of_year(year: int) -> list[str]:
    return [f"{year}-Q{q}" for q in range(1, 5)]


# ---- Publisher readers (each returns the publisher's own figures, parsed here) ------------------------------------

BIS_URL = "https://stats.bis.org/api/v1/data/{flow}/{key}/all?format=csv"


BIS_BULK = "https://data.bis.org/static/bulk/{flow}_csv_flat.zip"


def bis_series(http: Http, key: str) -> tuple[dict[str, float], str]:
    """BIS property price series {quarter 'YYYY-Qn': value}; the flow is WS_SPP for national, WS_DPP otherwise.
    The API first; when it is down (HTTP 5xx), BIS's own bulk file of the same dataflow on data.bis.org."""
    flow = "WS_SPP" if key.startswith("Q.RS.N") else "WS_DPP"
    url = BIS_URL.format(flow=flow, key=key)
    try:
        frame = pd.read_csv(io.BytesIO(http.get(url)), dtype=str)
        rows = [(r.TIME_PERIOD, r.OBS_VALUE) for r in frame.itertuples()]
    except requests.HTTPError as error:
        if error.response is None or error.response.status_code < 500:
            raise
        url = BIS_BULK.format(flow=flow)
        if ("bulk", flow) not in _bis_bulk:
            archive = zipfile.ZipFile(io.BytesIO(http.get(url)))
            _bis_bulk[("bulk", flow)] = pd.read_csv(archive.open(archive.namelist()[0]), dtype=str)
        frame = _bis_bulk[("bulk", flow)]
        columns = list(frame.columns)
        dims = columns[columns.index("ACTION") + 1:next(i for i, c in enumerate(columns) if c.startswith("TIME_PERIOD"))]
        series_key = frame[dims].apply(lambda r: ".".join(str(v).split(":")[0] for v in r), axis=1)
        part = frame[series_key == key]
        time_col = next(c for c in columns if c.startswith("TIME_PERIOD"))
        value_col = next(c for c in columns if c.startswith("OBS_VALUE"))
        rows = list(zip(part[time_col], part[value_col]))
        url += f" (series {key}; the API answered HTTP {error.response.status_code})"
    values = {re.sub(r"^(\d{4})-?Q(\d)$", r"\1-Q\2", str(period)): float(value)
              for period, value in rows if isinstance(value, str) and value.strip()}
    return values, url


_bis_bulk: dict = {}


KAS_INDEX_URL = ("https://askdata.rks-gov.net/api/v1/en/ASKdata/Prices/"
                 "Indeksi%20i%20%C3%87mimeve%20t%C3%AB%20Pron%C3%ABs%20Banesore/IPBN02.px")


def kas_index(http: Http) -> tuple[dict[str, float], str]:
    meta, cells = pxweb(http, KAS_INDEX_URL, {"Variables": ["0"]})
    time_var = next(v for v in meta["variables"] if v["code"] != "Variables")
    labels = dict(zip(time_var["values"], time_var["valueTexts"]))
    values = {}
    for cell in cells:
        code = cell[time_var["code"]]
        label = labels.get(code, code)
        if (m := re.fullmatch(r"(\d{4})Q([1-4])", label)) and number(cell["value"]) is not None:
            values[f"{m[1]}-Q{m[2]}"] = number(cell["value"])
    return values, KAS_INDEX_URL


SORS_CSV = "https://opendata.stat.gov.rs/data/WcfJsonRestService.Service1.svc/dataset/{id}/3/csv"


def sors_dataset(http: Http, dataset: str) -> tuple[pd.DataFrame, str]:
    url = SORS_CSV.format(id=dataset)
    frame = pd.read_csv(io.StringIO(http.get(url).decode("utf-8-sig")), dtype=str, keep_default_na=False)
    return frame, url


def sors_belgrade_level(http: Http) -> tuple[dict[str, float], str]:
    """SORS 05010107IND02: average price per m2 of new dwellings, City of Belgrade, RSD; {'2019-H1': value}."""
    frame, url = sors_dataset(http, "05010107IND02")
    values = {}
    for row in frame.itertuples():
        if row.IDTer != "79014" or row.mes not in ("P1", "P2") or not row.vrednost:  # 79014 = Grad Beograd
            continue
        values[f"{row.god}-H{row.mes[-1]}"] = float(row.vrednost)
    return values, url


def sors_net_wage(http: Http) -> tuple[dict[str, float], str]:
    frame, url = sors_dataset(http, "2403040101IND01")
    frame = frame[(frame["IDTer"] == "RS") & (frame["idJedinicaMere"] == "RSD")]
    return {f"{r.god}-{int(r.mes):02d}": float(r.vrednost) for r in frame.itertuples() if r.vrednost}, url


MONSTAT_PRICES_PAGE = "https://monstat.org/eng/page.php?id=320&page_id=320"


def monstat_podgorica(http: Http) -> tuple[dict[str, float], str]:
    """MONSTAT workbook, English sheet: Podgorica average price per m2 (EUR) by half-year, quarter and year."""
    import xlrd
    page = http.get(MONSTAT_PRICES_PAGE).decode("utf-8", errors="replace")
    links = sorted(set(re.findall(r'href="([^"]*baza-podataka[^"]*\.xls)"', page, re.IGNORECASE)))
    url = urljoin(MONSTAT_PRICES_PAGE, links[0].replace(" ", "%20"))
    book = xlrd.open_workbook(file_contents=http.get(url))
    sheet = next(book.sheet_by_name(n) for n in book.sheet_names() if n.startswith("PricesOf"))
    header = next(r for r in range(10) if str(sheet.cell_value(r, 1)).strip() == "Period")
    column = next(c for c in range(sheet.ncols) if "Podgorica" in str(sheet.cell_value(header, c)))
    values, kind = {}, ""
    for r in range(header + 1, sheet.nrows):
        first, label = str(sheet.cell_value(r, 0)).strip(), str(sheet.cell_value(r, 1)).strip()
        if first:
            kind = first
        if kind and not kind.lower().startswith("average") and int(re.search(r"\d{4}", label)[0] if re.search(r"\d{4}", label) else 0) >= 2017:
            continue  # from 2017 each period has three rows; only "Average price" is the level
        label = re.sub(r"\s+", " ", re.sub(r"\[\d+\]|\(p\)", "", label)).strip()
        value = sheet.cell_value(r, column)
        if not isinstance(value, float):
            continue
        if m := re.fullmatch(r"(I|II|III|IV)Q (\d{4})", label):
            values[f"{m[2]}-Q{['I', 'II', 'III', 'IV'].index(m[1]) + 1}"] = value
        elif m := re.fullmatch(r"(I|II) semester (\d{4})", label):
            values[f"{m[2]}-H{1 if m[1] == 'I' else 2}"] = value
    return values, url


def fzs_level(http: Http, url: str) -> float:
    """FZS release xls (one period): the Sarajevo row of the first table; the value under 'ukupno' (total) if the
    table has that heading, otherwise the first value under a 'KM' heading (average price per m2, KM)."""
    import xlrd
    sheet = xlrd.open_workbook(file_contents=http.get(url)).sheet_by_index(0)
    cells = [[str(v).strip() for v in sheet.row_values(r)] for r in range(sheet.nrows)]
    row = next(r for r, values in enumerate(cells) if "Sarajevo" in values[:3])
    for wanted in ("ukupno", "km"):
        for c in range(sheet.ncols):
            if any(cells[r][c].lower() == wanted for r in range(row)) and number_or_none(cells[row][c]) is not None:
                return float(cells[row][c])
    raise ValueError(f"no price column for Sarajevo in {url}")


def nsi_sofia(http: Http, url: str, quarter: str) -> float:
    """NSI HFund release PDF, Table 1: the capital's row gives (previous quarter, this quarter, index) in BGN/m2."""
    import pdfplumber
    with pdfplumber.open(io.BytesIO(http.get(url))) as pdf:
        text = "\n".join(page.extract_text() or "" for page in pdf.pages)
    row = re.search(r"(?:София-столица|София \(столица\)|Sofia cap\.|Sofia \(stolitsa\))\s+(\d{3,4}\.\d{2})\s+(\d{3,4}\.\d{2})", text)
    release_q = re.search(r"(\d{4})q(\d)", url, re.IGNORECASE)
    this_q = f"{release_q[1]}-Q{release_q[2]}"
    return float(row[2]) if quarter == this_q else float(row[1])


DZS_INDEX = "https://podaci.dzs.hr/hr/statistika-u-nizu/"


def dzs_workbook(http: Http, name: str) -> tuple[dict, str]:
    page = http.get(DZS_INDEX).decode("utf-8", errors="replace")
    link = re.findall(rf'href="([^"]*/{re.escape(name)})"', page)[0]
    url = urljoin(DZS_INDEX, link)
    return xlsx_sheets(http.get(url)), url


def dzs_zagreb_prices(http: Http) -> tuple[dict[str, dict[str, float]], str]:
    """Sheet 3.1.8: {'EUR'|'HRK': {'2010-H1': value}} from the first Zagreb row of each block (euro first, then kuna)."""
    sheets, url = dzs_workbook(http, "msi-gradevinarstvo.xlsx")
    cells = sheets[next(n for n in sheets if n.strip().startswith("3.1.8"))]
    year_row = next(r for (r, c), t in sorted(cells.items()) if re.fullmatch(r"20\d{2}\.?", t))
    years = {c: int(t[:4]) for (r, c), t in cells.items() if r == year_row and re.fullmatch(r"20\d{2}\.?", t)}
    half_row = year_row + 1
    zagreb_rows = sorted(r for (r, c), t in cells.items() if c == 1 and t.startswith("Zagreb"))
    footnote = min(r for (r, c), t in cells.items() if c == 1 and t.startswith("1)"))
    # Euro block first (under the half-year header), kuna block after the footnotes; in each, the first Zagreb row is
    # all sellers (the rows below it are trade companies and POS).
    blocks = [next(r for r in zagreb_rows if r > half_row), next(r for r in zagreb_rows if r > footnote)]
    result = {}
    for currency, row in zip(("EUR", "HRK"), blocks[:2]):
        values = {}
        for (r, c), t in cells.items():
            if r != row or c == 1:
                continue
            start = max((col for col in years if col <= c), default=None)
            if start is None:
                continue
            half = cells.get((half_row, c), "")
            # "I. – VI." is the first half, "VII. – XII." the second; "I. – XII." is the year total, not used
            compact = half.replace(" ", "")
            label = "H1" if compact == "I.–VI." else "H2" if compact == "VII.–XII." else None
            value = number(t)
            if label and value is not None:
                values[f"{years[start]}-{label}"] = value
        result[currency] = values
    return result, url


def gurs_ljubljana_median(http: Http, url: str) -> float:
    """GURS half-year report: the LJUBLJANA row of the used-flats table; median price per m2 (EUR)."""
    import pdfplumber
    with pdfplumber.open(io.BytesIO(http.get(url))) as pdf:
        text = "\n".join(page.extract_text() or "" for page in pdf.pages)
    caption = re.search(r"Preglednica \d+: Cene in lastnosti prodanih stanovanj na sekundarnem trgu", text)
    after = text[caption.end():] if caption else text
    row = re.search(r"^(?:TAO )?LJUBLJANA (\d{1,3}(?:\.\d{3})*) (\d{1,2}\.\d{3}) (\d{1,2}\.\d{3}) (\d{1,2}\.\d{3})", after,
                    re.MULTILINE)
    return float(row[3].replace(".", ""))


MAKSTAT_NET = ("https://makstat.stat.gov.mk/PXWeb/api/v1/en/MakStat/PazarNaTrud/Plati/MesecnaBrutoNeto/"
               "175_PazTrud_Mk_neto_ml.px")
SISTAT_NET = "https://pxweb.stat.si/SiStatData/api/v1/en/Data/0701015S.px"
DZS_T01 = ("https://web.dzs.hr/PxWeb/api/v1/en/Tr%C5%BEi%C5%A1te%20rada/"
           "Zaposlenost%20i%20pla%C4%87e%20-%20administrativni%20izvori/Od%202025/T01.px")
KAS_WAGES = "https://askdata.rks-gov.net/api/v1/en/ASKdata/Labour%20market/Niveli%20i%20Pagave/tab01.px"


def pxweb_monthly(http: Http, url: str, selection: dict[str, list[str]]) -> dict[str, float]:
    """A PxWeb table with months as one code (2026M10) or as a year and a month variable: {'YYYY-MM': value}."""
    meta, cells = pxweb(http, url, selection)
    values = {}
    for cell in cells:
        free = [v for k, v in cell.items() if k not in selection and k != "value"]
        value = number(cell["value"])
        if value is None:
            continue
        if len(free) == 1 and re.fullmatch(r"\d{4}M?\d{2}", free[0]):
            values[f"{free[0][:4]}-{free[0][-2:]}"] = value
        elif len(free) == 2 and re.fullmatch(r"\d{4}", free[0]) and free[1].isdigit() and 1 <= int(free[1]) <= 12:
            values[f"{free[0]}-{int(free[1]):02d}"] = value
    return values


def kas_net_wage(http: Http) -> dict[str, float]:
    meta, cells = pxweb(http, KAS_WAGES, {"Variabla": ["0"], "Bruto/neto": ["1"]})
    years = next(v for v in meta["variables"] if v["code"] == "Viti")
    labels = dict(zip(years["values"], years["valueTexts"]))
    out = {}
    for cell in cells:
        if number(cell["value"]) is not None:
            out[labels[cell["Viti"]]] = number(cell["value"])
    return out


MONSTAT_WAGES = "https://monstat.org/DS/ZARADE/Zarade_podaci.html?lang=en"


def monstat_net_wage(http: Http) -> dict[str, float]:
    page = http.get(MONSTAT_WAGES).decode("utf-8", errors="replace")
    sectors = json.loads(re.search(r"^const SEC=(\[.*\]);$", page, re.MULTILINE)[1])
    net = json.loads(re.search(r"^const NETO=(\{.*\});$", page, re.MULTILINE)[1])
    assert "Total" in sectors[0] or "Ukupno" in sectors[0], "first sector is not the total"
    return {year: float(values[0]) for year, values in net.items()}


EUROSTAT_NET = ("https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/earn_nt_net?format=JSON&lang=EN"
                "&currency=EUR&estruct=NET&ecase=P1_NCH_AW100&geo={geo}&sinceTimePeriod=2020")


def eurostat_net(http: Http, geo: str) -> tuple[dict[str, float], str]:
    url = EUROSTAT_NET.format(geo=geo)
    data = json.loads(http.get(url))
    times = data["dimension"]["time"]["category"]["index"]
    by_position = {pos: year for year, pos in times.items()}
    return {by_position[int(pos)]: float(v) for pos, v in data["value"].items()}, url


FZS_POSTS = ("https://fzs.ba/?rest_route=/wp/v2/posts&search=" + quote("ISPLAĆENA NETO")
             + "&per_page=100&page={page}&_fields=date,title,content")
ROMAN = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII"]


def fzs_net_wages(http: Http, months: list[str]) -> tuple[dict[str, float], list[str]]:
    """FZS monthly releases: the UKUPNO row of the first sheet, columns labelled '<roman month> <year>' (KM)."""
    posts, page = [], 1
    while page <= 3:
        batch = json.loads(http.get(FZS_POSTS.format(page=page)))
        posts += batch
        if len(batch) < 100:
            break
        page += 1
    wanted, values, urls = set(months), {}, []
    for post in sorted(posts, key=lambda p: p["date"], reverse=True):
        if not re.search(r"PROSJE[ČC]NA MJESE[ČC]NA ISPLA[ĆC]ENA NETO", post["title"]["rendered"], re.IGNORECASE):
            continue
        if post["date"][:7] < min(months):
            break
        for link in sorted(set(re.findall(r'href="([^"]+\.xlsx)"', post["content"]["rendered"]))):
            cells = next(iter(xlsx_sheets(http.get(link)).values()))
            labels = {}
            for (r, c), t in cells.items():
                if m := re.fullmatch(r"([IVX]+) (\d{4})\.?", t):
                    labels[c] = f"{m[2]}-{ROMAN.index(m[1]) + 1:02d}"
            total_row = next(r for (r, c), t in cells.items() if t.upper().startswith("UKUPNO"))
            found = False
            for c, month in labels.items():
                if month in wanted and month not in values and (total_row, c) in cells:
                    values[month] = number(cells[(total_row, c)])
                    found = True
            if found:
                urls.append(link)
        if wanted <= set(values):
            break
    return values, urls


INSTAT_PAGE = "https://www.instat.gov.al/en/themes/labour-market-and-education/wages/"


def instat_gross(http: Http) -> tuple[dict[str, float], str]:
    """INSTAT workbook: average monthly gross wage per employee (ALL), quarters labelled 'IV/25'."""
    page = http.get(INSTAT_PAGE).decode("utf-8", errors="replace")
    link = sorted(set(re.findall(r'href="(/media/[^"]+/paga-tatime-trm\d_\d{4}_trm\d_\d{4}\.xlsx)"', page)))[0]
    url = urljoin(INSTAT_PAGE, link)
    sheets = xlsx_sheets(http.get(url))
    cells = sheets[next(n for n in sheets if n.strip().lower().startswith("paga_mesat"))]
    row = next(r for (r, c), t in cells.items() if t.strip() == "Average monthly wage gross per employee")
    header = {c: t for (r, c), t in cells.items() if re.fullmatch(r"(I|II|III|IV)/\d{2}", t.strip())}
    values = {}
    for c, label in header.items():
        roman, yy = label.strip().split("/")
        if (row, c) in cells:
            values[f"20{yy}-Q{['I', 'II', 'III', 'IV'].index(roman) + 1}"] = number(cells[(row, c)])
    return values, url


def albania_net(gross: float) -> float:
    """Net monthly wage, single employee, from 2025-01 (Law 29/2023 arts. 22(1), 24(1); Law 7703/1993 art. 9;
    Law 10383/2011 art. 8): contributions 9.5% + 1.7% of gross; allowance 50,000 / 35,000 / 30,000 by gross;
    13% on (gross - allowance) up to 170,000 a month, 23% above."""
    allowance = 50_000 if gross <= 50_000 else 35_000 if gross <= 60_000 else 30_000
    taxable = max(0.0, gross - allowance)
    tax = 0.13 * min(taxable, 170_000) + 0.23 * max(0.0, taxable - 170_000)
    return gross - 0.112 * gross - tax


# ---- A1: the points -------------------------------------------------------------------------------------------------

@dataclass
class Point:
    point_id: str
    capital: str
    measure: str
    period: str
    our_value: float
    unit: str
    report_file: str
    report_column: str
    derivation: str
    publisher: str
    publisher_table: str
    also_checked_against: str = ""


@dataclass
class Check:
    point: Point
    publisher: str
    kind: str  # direct | re-derived | national original
    value: float | None = None
    note: str = ""
    urls: list[str] = field(default_factory=list)
    method: str = ""
    status: str = ""  # "" = compare; otherwise why it was not done (NOT_DONE in audit_report.py)
    withheld: str = ""  # the reason, when the publisher's values must not appear in committed files
    ours: float | None = None  # our side of the comparison when it is not the point's value (a change, not a level)


INDEX_CURRENCY = {"Athens": "EUR", "Skopje": "MKD", "Bucharest": "RON", "Pristina": "EUR", "Ljubljana": "EUR",
                  "Sofia": "BGN", "Belgrade": "RSD"}
BIS_KEYS = {"Athens": "Q.GR.3.8.0.0.1.0", "Skopje": "Q.MK.2.8.0.0.1.0", "Bucharest": "Q.RO.2.8.1.1.6.0",
            "Ljubljana": "Q.SI.2.8.1.1.6.0", "Sofia": "Q.BG.2.1.0.1.1.0", "Belgrade": "Q.RS.6.8.0.3.6.0",
            "Serbia": "Q.RS.N.628"}
NATIONAL = {"Athens": "Bank of Greece", "Skopje": "NBRM", "Bucharest": "INS Romania", "Ljubljana": "SURS",
            "Sofia": "NSI Bulgaria", "Belgrade": "RGZ Serbia"}


def official_lines() -> pd.DataFrame:
    prices = pd.read_csv(PROCESSED / "apartment_prices.csv")
    return prices[(prices["tier"] == "official") & (prices["source_role"] == "primary") & prices["is_headline"]]


def build_points() -> list[Point]:
    points: list[Point] = []
    lines = official_lines()
    for city, rows in lines.groupby("city"):
        rows = rows.sort_values("period")
        base_year = int(rows["index_base_year"].iloc[0])
        index_only = rows["status"].iloc[0] == "index only"
        chosen = [("base year", rows[rows["period"].str.startswith(str(base_year))].iloc[0]),
                  ("middle", rows[rows["period"] == MIDDLE_QUARTER].iloc[0]),
                  ("latest", rows.iloc[-1])]
        for role, row in chosen:
            if index_only:
                value, unit, column = row["index_value"], f"index in EUR terms, {base_year} = 100", "index_value"
                derivation = (f"publisher index / {INDEX_CURRENCY[city]} per EUR of the quarter (central bank monthly "
                              f"averages), rebased to the {base_year} average" if INDEX_CURRENCY[city] != "EUR"
                              else f"publisher index rebased to the {base_year} average")
            else:
                value, unit, column = row["eur_per_m2"], "EUR per m2", "eur_per_m2"
                derivation = str(row["method"])
            source = row["index_source"] if index_only else row["level_source"]
            if pd.isna(source) or not isinstance(source, str):
                source = row["index_source"] if isinstance(row["index_source"], str) else row["level_source"]
            also = NATIONAL.get(city, "") if (index_only or isinstance(row["index_source"], str)) and city in NATIONAL else ""
            points.append(Point(f"{city}-price-{role.replace(' ', '-')}", city, f"apartment price ({role})",
                                row["period"], float(value), unit, "apartment_prices.csv", column, derivation,
                                str(source).split(",")[0], str(source), also))
    salaries = pd.read_csv(PROCESSED / "salaries_annual.csv")
    latest = salaries[salaries["status"] == "available"].sort_values("year").groupby("city").tail(1)
    for row in latest.itertuples():
        basis = f"{row.basis} {row.basis_start}..{row.basis_end}"
        points.append(Point(f"{row.city}-net-wage-latest", row.city, "average net wage (latest)", str(row.year),
                            float(row.net_wage_eur), f"EUR per month ({basis})", "salaries_annual.csv", "net_wage_eur",
                            "calculated from gross with the tax rules, each month at its own rate" if row.is_calculated
                            else "Eurostat model net, annual / 12" if row.is_model
                            else "monthly values at each month's own rate, averaged over the basis",
                            str(row.source_name).split(",")[0], str(row.source_name)))
    gross = pd.read_csv(PROCESSED / "gross_wage_albania.csv").iloc[-1]
    points.append(Point("Tirana-gross-wage-latest", "Tirana", "average gross wage (latest quarter, input to net)",
                        gross["period"][:4] + "-Q" + gross["period"][-1], float(gross["gross_wage"]), "ALL per month",
                        "gross_wage_albania.csv", "gross_wage", "as published", "INSTAT", gross["source_name"]))
    gold = pd.read_csv(PROCESSED / "gold.csv")
    months = gold[gold["period_type"] == "month"]
    picks = [months[months["period_start"] == "2010-01-01"].iloc[0], months[months["period_start"] == "2018-06-01"].iloc[0],
             gold[gold["period_type"] == "week"].iloc[-1]]
    for row in picks:
        period = (row["period_start"][:7] if row["period_type"] == "month"
                  else f"week {row['period_start']}..{row['value_date']} (weekly close)")
        points.append(Point(f"gold-{row['period_start']}", "(all)", "gold price", period, float(row["eur_per_kg"]),
                            "EUR per kg (" + ("monthly mean of daily fixings" if row["period_type"] == "month"
                                              else "weekly close: last fixing") + ")", "gold.csv", "eur_per_kg",
                            "BNR gold fixing (RON per gram) / BNR EUR rate, daily, averaged",
                            "National Bank of Romania", "BNR daily fixings (nbrfxrates XML: XAU, EUR)"))
    fx = pd.read_csv(PROCESSED / "fx.csv")
    dates = {"MKD": ["2010-01", "2018-06"], "RSD": ["2010-01", "2018-06"], "ALL": ["2010-01", "2018-06"],
             "RON": ["2010-01", "2018-06"], "BGN": ["2010-01", "2025-12"], "BAM": ["2010-01", "2025-12"]}
    banks = {"MKD": "NBRM", "RSD": "NBS", "ALL": "Bank of Albania", "RON": "BNR", "BGN": "BNB", "BAM": "CBBH"}
    for currency, months_ in dates.items():
        for month in months_:
            row = fx[(fx["currency"] == currency) & (fx["period_type"] == "month") & (fx["period_start"] == f"{month}-01")].iloc[0]
            points.append(Point(f"fx-{currency}-{month}", "(all)", f"exchange rate {currency}", month,
                                float(row["units_per_eur"]), f"{currency} per EUR, monthly average", "fx.csv",
                                "units_per_eur", "fixed rate" if row["is_fixed_peg"] else "mean of daily rates",
                                banks[currency], str(row["source_name"])))
    return points


# ---- A2: the checks -------------------------------------------------------------------------------------------------

def rebased(values: dict[str, float], currency: str, base_year: int, rates: Rates):
    """index(q) in EUR terms, rebased to the base-year average: (I(q) / rate(q)) / mean over the base year x 100."""
    def eur(q: str) -> float:
        return values[q] / rates.quarter(currency, q)
    base = sum(eur(q) for q in quarters_of_year(base_year)) / 4
    return lambda q: eur(q) / base * 100


def eur_ratio(values: dict[str, float], currency: str, rates: Rates, quarter: str, reference: list[str]) -> float:
    """index(q) / mean index over the reference quarters, both in EUR terms."""
    def eur(q: str) -> float:
        return values[q] / rates.quarter(currency, q)
    return eur(quarter) / (sum(eur(q) for q in reference) / len(reference))


def level_rows(name: str) -> pd.DataFrame:
    return pd.read_csv(PROCESSED / f"apartment_level_{name}.csv", dtype=str)


class Auditor:
    def __init__(self, http: Http):
        self.http = http
        self.rates = Rates(http)
        self.memo: dict = {}

    def once(self, key, function, *args):
        if key not in self.memo:
            self.memo[key] = function(*args)
        return self.memo[key]

    def bis(self, key: str):
        return self.once(("bis", key), bis_series, self.http, key)

    def national(self, city: str):
        return self.once(("national", city), national_index, self.http, city)

    # -- prices --

    def index_series(self, city: str, publisher: str):
        """(values, url, currency) for the index a city's line uses: BIS, or the original national publisher."""
        if city == "Pristina":
            values, url = self.once("kas", kas_index, self.http)
            return values, url, "EUR"
        if publisher == "BIS":
            values, url = self.bis(BIS_KEYS[city])
            return values, url, INDEX_CURRENCY[city]
        values, url, currency = self.national(city)
        return values, url, currency

    def price_checks(self, point: Point) -> list[Check]:
        city, q = point.capital, point.period
        line = official_lines()
        line = line[line["city"] == city]
        base_year = int(line["index_base_year"].iloc[0])
        checks = []
        if city in ("Athens", "Skopje", "Bucharest", "Pristina"):
            publishers = ["KAS"] if city == "Pristina" else ["BIS", NATIONAL[city]]
            for publisher in publishers:
                check = Check(point, publisher if publisher != "BIS" else f"BIS, based on {NATIONAL[city]}",
                              "re-derived" if INDEX_CURRENCY[city] != "EUR" or publisher != "KAS" else "re-derived",
                              method="api" if publisher in ("BIS", "KAS") else "")
                checks.append(self.guard(check, lambda p=publisher, c=check: self.index_only(c, city, q, base_year, p)))
            return checks
        if city == "Ljubljana":
            for publisher in ("BIS", "SURS"):
                check = Check(point, "GURS anchor x " + ("BIS (SURS)" if publisher == "BIS" else "SURS index"),
                              "re-derived" if publisher == "BIS" else "national original", method="pdf + api")
                checks.append(self.guard(check, lambda p=publisher, c=check: self.ljubljana(c, q, p)))
            return checks
        if city == "Sofia":
            if q < "2015":
                check = Check(point, "NSI Bulgaria", "direct", method="pdf")
                return [self.guard(check, lambda c=check: self.sofia_measured(c, q))]
            for publisher in ("BIS", "NSI Bulgaria"):
                check = Check(point, "NSI 2014-Q4 level x " + ("BIS (NSI)" if publisher == "BIS" else "NSI index"),
                              "re-derived" if publisher == "BIS" else "national original", method="pdf + api")
                checks.append(self.guard(check, lambda p=publisher, c=check: self.sofia_chained(c, q, p)))
            return checks
        if city == "Belgrade":
            for publisher in ("BIS", "RGZ Serbia"):
                check = Check(point, "SORS level x " + ("BIS (RGZ, Serbia national)" if publisher == "BIS" else "RGZ index"),
                              "re-derived" if publisher == "BIS" else "national original", method="csv + api")
                checks.append(self.guard(check, lambda p=publisher, c=check: self.belgrade(c, q, p)))
            return checks
        if city == "Zagreb":
            check = Check(point, "DZS", "re-derived" if q < "2023" else "direct", method="xlsx")
            return [self.guard(check, lambda c=check: self.zagreb(c, q))]
        if city == "Podgorica":
            check = Check(point, "MONSTAT", "direct", method="xls")
            return [self.guard(check, lambda c=check: self.podgorica(c, q))]
        if city == "Sarajevo":
            check = Check(point, "FZS", "re-derived", method="xls")
            return [self.guard(check, lambda c=check: self.sarajevo(c, q))]
        raise ValueError(city)

    def guard(self, check: Check, body) -> Check:
        try:
            body()
        except NotMachineReadable as blocked:
            check.status, check.note = "not machine-readable", str(blocked)
        except requests.RequestException as down:  # network error or HTTP error after the retries: try next run
            check.status, check.note = "source unavailable", f"{type(down).__name__}: {str(down)[:200]}"
        except Exception as error:  # noqa: BLE001  (an audit records failures instead of stopping)
            check.status, check.note = "read error", f"{type(error).__name__}: {str(error)[:200]}"
        return check

    def index_only(self, check: Check, city: str, q: str, base_year: int, publisher: str) -> None:
        values, url, currency = self.index_series(city, "BIS" if publisher in ("BIS", "KAS") else publisher)
        if not all(b in values for b in quarters_of_year(base_year)):
            # The publisher's machine-readable series starts after the base year (INS Tempo: 2016): compare the
            # change since its first quarter instead of the rebased level.
            first = min(values)
            if q <= first:
                raise NotMachineReadable(f"{check.publisher} publishes this series in machine-readable form from {first} "
                                         f"only ({url})")
            line = official_lines().set_index(["city", "period"])["index_value"]
            check.ours = line[(city, q)] / line[(city, first)]
            check.value = eur_ratio(values, currency, self.rates, q, [first])
            check.urls = [url, self.rates.sources.get(currency, "")]
            self.withheld(check, publisher)
            check.note = f"compared as the change {first} -> {q} in EUR terms (the series starts {first})"
            check.method = "api"
            return
        check.value = rebased(values, currency, base_year, self.rates)(q)
        check.urls = [url] + ([self.rates.sources.get(currency, "")] if currency != "EUR" else [])
        check.note = (f"index {values[q]:g} for {q}" if not self.withheld(check, publisher) else "index as published (withheld)") \
            + (f", / {currency} per EUR (central bank monthly averages)" if currency != "EUR" else "") \
            + f", rebased to the {base_year} average"
        check.method = check.method or ("api" if url.startswith("http") and "api" in url else "file")

    @staticmethod
    def withheld(check: Check, source: str) -> bool:
        """Withhold by the source actually read: the original publisher, never BIS's republication of it."""
        check.withheld = WITHHELD.get(source, "")
        return bool(check.withheld)

    def ljubljana(self, check: Check, q: str, publisher: str) -> None:
        anchor = level_rows("ljubljana") if False else pd.read_csv(PROCESSED / "apartment_anchor_ljubljana.csv", dtype=str)
        anchor = anchor[anchor["period"] == "2026-H1"].iloc[0]
        median = gurs_ljubljana_median(self.http, anchor["source_url"])
        values, url, currency = self.index_series("Ljubljana", publisher)
        check.value = median * eur_ratio(values, currency, self.rates, q, months_to_quarters("2026-H1"))
        check.urls = [anchor["source_url"], url]
        check.note = f"GURS median 2026-H1 EUR {median:,.0f} x index({q}) / mean index 2026-Q1..Q2"

    def sofia_measured(self, check: Check, q: str) -> None:
        row = level_rows("sofia").set_index("period").loc[q]
        bgn = nsi_sofia(self.http, row["source_url"], q)
        check.value = bgn / FIXED["BGN"]
        check.urls = [row["source_url"]]
        check.note = f"BGN {bgn:,.2f} per m2 / 1.95583"

    def sofia_chained(self, check: Check, q: str, publisher: str) -> None:
        row = level_rows("sofia").set_index("period").loc["2014-Q4"]
        level = nsi_sofia(self.http, row["source_url"], "2014-Q4") / FIXED["BGN"]
        values, url, currency = self.index_series("Sofia", publisher)
        check.value = level * eur_ratio(values, currency, self.rates, q, ["2015-Q1"])
        check.urls = [row["source_url"], url]
        check.note = f"NSI 2014-Q4 EUR {level:,.2f} x index({q}) / index(2015-Q1) (no change assumed across the gap)"

    def belgrade(self, check: Check, q: str, publisher: str) -> None:
        levels, sors_url = self.once("sors_level", sors_belgrade_level, self.http)
        if publisher == "BIS":
            city_index, city_url = self.bis(BIS_KEYS["Belgrade"])
            national, national_url = self.bis(BIS_KEYS["Serbia"])
            index = dict(city_index)
            for quarter, value in national.items():  # national index chained at 2017-Q1 before the city series
                if quarter < "2017-Q1":
                    index[quarter] = value / national["2017-Q1"] * city_index["2017-Q1"]
            urls = [sors_url, city_url, national_url]
        else:
            index, url, _ = self.national("Belgrade")
            urls = [sors_url, url]
        measured = sorted(levels)
        anchor = measured[0] if q < measured[0] else measured[-1]
        needed = [q] + months_to_quarters(anchor)
        if publisher != "BIS" and not all(n in index for n in needed):
            if q not in index:
                raise NotMachineReadable(f"RGZ publishes its index in PDF reports from 2024 only, and states the Belgrade "
                                         f"value in {len(index)} of them; {q} not available ({RGZ_PAGE})")
            # The anchor quarters are not stated: compare the index we use (BIS, RGZ's series) with RGZ's own figure.
            city_index, city_url = self.bis(BIS_KEYS["Belgrade"])
            check.ours, check.value, check.urls = city_index[q], index[q], [city_url, url]
            check.kind = "national original (index as BIS republishes it vs RGZ's report, 2019-Q1 = 100)"
            self.withheld(check, publisher)
            check.note = f"index for {q} only: the RGZ reports do not state the {anchor} anchor quarters"
            return
        level_eur = levels[anchor] / self.rates.mean("RSD", months_of(anchor))
        check.value = level_eur * eur_ratio(index, "RSD", self.rates, q, months_to_quarters(anchor))
        check.urls = urls + [self.rates.sources.get("RSD", "")]
        check.note = (f"SORS {anchor} RSD level (withheld index) carried" if self.withheld(check, publisher) else
                      f"SORS {anchor} RSD {levels[anchor]:,.0f} / NBS mean rate, x index({q}) / mean index {anchor} (EUR terms)")

    def zagreb(self, check: Check, q: str) -> None:
        half = f"{q[:4]}-H{1 if int(q[-1]) <= 2 else 2}"
        blocks, url = self.once("dzs_prices", dzs_zagreb_prices, self.http)
        if half in blocks["HRK"] and q < "2023":
            hrk = blocks["HRK"][half]
            check.value = hrk / self.rates.mean("HRK", months_of(half))
            check.note = f"DZS {half} HRK {hrk:,.0f} / HNB mean rate of the half-year"
            check.urls = [url, self.rates.sources.get("HRK", "")]
        else:
            check.value = blocks["EUR"][half]
            check.note = f"DZS {half} EUR as published"
            check.urls = [url]

    def podgorica(self, check: Check, q: str) -> None:
        values, url = self.once("monstat_prices", monstat_podgorica, self.http)
        key = q if q in values else f"{q[:4]}-H{1 if int(q[-1]) <= 2 else 2}"
        check.value = values[key]
        check.urls = [url]
        check.note = f"MONSTAT {key}, EUR as published"

    def sarajevo(self, check: Check, q: str) -> None:
        rows = level_rows("sarajevo")
        key = q if q in set(rows["period"]) else f"{q[:4]}-H{1 if int(q[-1]) <= 2 else 2}"
        url = rows.set_index("period").loc[key, "source_url"]
        bam = fzs_level(self.http, url)
        check.value = bam / FIXED["BAM"]
        check.urls = [url]
        check.note = f"FZS {key} KM {bam:,.0f} / 1.95583"

    # -- wages --

    def wage_checks(self, point: Point) -> list[Check]:
        city = point.capital
        if point.point_id == "Tirana-gross-wage-latest":
            check = Check(point, "INSTAT", "direct", method="xlsx")
            return [self.guard(check, lambda: self.tirana_gross(check))]
        publisher = {"Skopje": "MakStat", "Belgrade": "SORS", "Zagreb": "DZS", "Ljubljana": "SURS", "Sarajevo": "FZS",
                     "Podgorica": "MONSTAT", "Pristina": "KAS", "Sofia": "Eurostat", "Athens": "Eurostat",
                     "Bucharest": "Eurostat", "Tirana": "INSTAT (gross) + tax rules"}[city]
        check = Check(point, publisher, "re-derived" if city in ("Skopje", "Belgrade", "Sarajevo", "Tirana", "Zagreb",
                                                                  "Ljubljana", "Sofia", "Athens", "Bucharest") else "direct")
        return [self.guard(check, lambda: self.wage(check))]

    def wage(self, check: Check) -> None:
        point, city = check.point, check.point.capital
        salaries = pd.read_csv(PROCESSED / "salaries_annual.csv", dtype=str)
        row = salaries[(salaries["city"] == city) & (salaries["year"] == point.period)].iloc[0]
        months = month_range(row["basis_start"], row["basis_end"])
        if city in ("Sofia", "Athens", "Bucharest"):
            values, url = eurostat_net(self.http, {"Sofia": "BG", "Athens": "EL", "Bucharest": "RO"}[city])
            check.value, check.urls, check.method = values[point.period] / 12, [url], "api"
            check.note = f"Eurostat earn_nt_net {point.period} EUR {values[point.period]:,.2f} / 12"
            return
        if city == "Podgorica":
            values = monstat_net_wage(self.http)
            check.value, check.urls, check.method = values[point.period], [MONSTAT_WAGES], "html"
            check.note = "MONSTAT annual average net, EUR"
            return
        if city == "Pristina":
            values = kas_net_wage(self.http)
            check.value, check.urls, check.method = values[point.period], [KAS_WAGES], "api"
            check.note = "KAS tab01 annual average net, EUR"
            return
        if city == "Tirana":
            gross, url = self.once("instat", instat_gross, self.http)
            monthly = {}
            for m in months:
                quarter = f"{m[:4]}-Q{(int(m[5:]) - 1) // 3 + 1}"
                monthly[m] = albania_net(gross[quarter]) / self.rates.month("ALL", m)
            check.value = sum(monthly.values()) / len(monthly)
            check.urls, check.method = [url, self.rates.sources.get("ALL", "")], "xlsx + api"
            check.note = (f"INSTAT gross by quarter -> net (Law 29/2023 rules coded here) / ALL per EUR, "
                          f"months {months[0]}..{months[-1]}")
            return
        if city == "Skopje":
            local, currency, url, method = pxweb_monthly(self.http, MAKSTAT_NET, {"Сектори": ["100"]}), "MKD", MAKSTAT_NET, "api"
        elif city == "Belgrade":
            (local, url), currency, method = sors_net_wage(self.http), "RSD", "csv"
        elif city == "Zagreb":
            local, currency, url, method = pxweb_monthly(self.http, DZS_T01, {"DJELATNOST": ["000"], "PLAĆA": ["2"]}), "EUR", DZS_T01, "api"
        elif city == "Ljubljana":
            local, currency, url, method = pxweb_monthly(self.http, SISTAT_NET, {"SEKTOR": ["TOT"], "PLAČE": ["2"], "MERITVE": ["1"]}), "EUR", SISTAT_NET, "api"
        elif city == "Sarajevo":
            local, urls = fzs_net_wages(self.http, months)
            currency, url, method = "BAM", " ".join(urls), "xlsx"
        missing = [m for m in months if m not in local]
        if missing:
            raise KeyError(f"publisher has no value for {', '.join(missing)}")
        check.value = sum(local[m] / self.rates.month(currency, m) for m in months) / len(months)
        check.urls = url.split(" ") + ([self.rates.sources.get(currency, "")] if currency not in ("EUR", "BAM") else [])
        check.method = method
        check.note = (f"{len(months)} months {months[0]}..{months[-1]} in {currency}"
                      + (" / central bank monthly average" if currency not in ("EUR",) else ""))

    def tirana_gross(self, check: Check) -> None:
        gross, url = self.once("instat", instat_gross, self.http)
        check.value, check.urls = gross[check.point.period], [url]
        check.note = "INSTAT average monthly gross wage per employee, ALL"

    # -- gold and exchange rates --

    def gold_check(self, point: Point) -> list[Check]:
        check = Check(point, "National Bank of Romania", "re-derived", method="xml")

        def body() -> None:
            if point.period.startswith("week"):  # a weekly close: the last fixing of the week so far
                first = last = re.findall(r"\d{4}-\d{2}-\d{2}", point.period)[1]
            else:
                first, last = f"{point.period}-01", f"{point.period}-31"
            days = bnr_year(self.http, int(first[:4]))
            ratios = [r["XAU"] / r["EUR"] * 1000 for d, r in days.items() if first <= d <= last and "XAU" in r and "EUR" in r]
            check.value = sum(ratios) / len(ratios)
            check.urls = [f"https://curs.bnr.ro/files/xml/years/nbrfxrates{first[:4]}.xml"]
            check.note = (f"BNR fixing of {last}" if first == last else f"mean of {len(ratios)} BNR fixings") + \
                ": XAU (RON per gram) / EUR (RON) x 1000"
        return [self.guard(check, body)]

    def fx_checks(self, point: Point) -> list[Check]:
        currency, month = point.measure.split()[-1], point.period
        checks = []
        if currency in FIXED:
            check = Check(point, point.publisher, "direct", method="html")
            checks.append(self.guard(check, lambda: fixed_rate(self.http, check, currency)))
            return checks
        check = Check(point, point.publisher, "re-derived", method="api")

        def body() -> None:
            check.value = self.rates.month(currency, month)
            check.urls = [self.rates.sources.get(currency, "")]
            check.note = "mean of the central bank's published daily rates in the month"
        checks.append(self.guard(check, body))
        if currency in ALTERNATES:
            name, reader = ALTERNATES[currency]
            alt = Check(point, name, "re-derived (series the pipeline uses)", method="api")

            def alt_body() -> None:
                alt.value, url = reader(self.http, month)
                alt.urls = [url]
                alt.note = "monthly average as published"
            checks.append(self.guard(alt, alt_body))
        return checks


def months_to_quarters(period: str) -> list[str]:
    months = months_of(period)
    return sorted({f"{m[:4]}-Q{(int(m[5:]) - 1) // 3 + 1}" for m in months})


# ---- A3: classification ---------------------------------------------------------------------------------------------

# Differences over 0.5% that were looked into, keyed by (point_id, publisher): (kind, reason). Kinds: revision,
# rounding, basis, conversion. Filled from the investigation of the first run; a key that no longer differs is ignored.
EXPLAINED: dict[tuple[str, str], tuple[str, str]] = {}


def classify(check: Check) -> tuple[str, str]:
    if check.status:
        return check.status, check.note
    ours = check.ours if check.ours is not None else check.point.our_value
    gap = ours / check.value - 1
    if abs(gap) <= MATCH_TOLERANCE:
        return "match", ""
    for (point_id, publisher), (kind, reason) in EXPLAINED.items():
        if point_id == check.point.point_id and publisher in check.publisher:
            return f"explained: {kind}", reason
    return "unexplained", ""


def result_rows(checks: list[Check]) -> pd.DataFrame:
    rows = []
    for check in checks:
        p = check.point
        classification, reason = classify(check)
        has_value = check.value is not None and not check.status
        ours = check.ours if check.ours is not None else p.our_value
        gap = (ours / check.value - 1) * 100 if has_value else None
        rows.append({
            "point_id": p.point_id, "capital": p.capital, "measure": p.measure, "period": p.period,
            "our_value": round(p.our_value, 4),
            "publisher_value": "" if not has_value else ("withheld" if check.withheld else round(check.value, 4)),
            "difference_pct": "" if gap is None else round(gap, 3),
            "unit_basis_note": f"{p.unit}; {check.note}".strip("; ") if not check.withheld
                               else f"{p.unit}; {check.withheld}: only the difference is shown",
            "source_url": " ".join(u for u in check.urls if u),
            "date_checked": TODAY, "method": check.method, "publisher": check.publisher, "check_kind": check.kind,
            "classification": classification, "explanation": reason,
        })
    return pd.DataFrame(rows)


def summary(results: pd.DataFrame, seconds: float, cached: bool, warnings: list[str]) -> str:
    results = results.assign(bucket=results["classification"].map(audit_report.bucket))
    lines = [f"# Official data audit, {TODAY}", "",
             "Our published values against the publishers' own figures. Generated by `qa/audit/audit_official.py`; "
             "details in `audit_results.csv`, points in `audit_points.csv`, the reader version in `docs/data-audit.md`.",
             ""] + audit_report.per_capital_table(results)
    lines += ["", "A point can have more than one check (BIS and the original national publisher). Match: within 0.5%.", ""]
    if warnings:
        lines += ["## Warnings", ""] + [f"- {w}" for w in warnings] + [""]
    sections = [("Unexplained", ["unexplained"]), ("Explained", ["explained"])] + \
               [(kind.capitalize(), [kind]) for kind in audit_report.NOT_DONE]
    for title, wanted in sections:
        part = results[results["bucket"].isin(wanted) | results["classification"].isin(wanted)]
        if part.empty:
            continue
        lines += [f"## {title}", "", "| Point | Publisher | Ours | Publisher | Difference | Note |", "|---|---|---|---|---|---|"]
        for r in part.itertuples():
            diff = "" if r.difference_pct == "" else f"{float(r.difference_pct):+.2f}%"
            note = r.explanation or r.unit_basis_note
            lines.append(f"| {r.point_id} ({r.period}) | {r.publisher} | {r.our_value:g} | {r.publisher_value} | {diff} | {note} |")
        lines.append("")
    how = ("from a local cache of earlier downloads" if cached
           else "all publishers fetched fresh, about one request per second per host")
    lines.append(f"Run time: {seconds / 60:.1f} minutes ({how}).")
    return "\n".join(lines) + "\n"


def run_warnings(results: pd.DataFrame, previous: pd.DataFrame | None) -> list[str]:
    """Checks not done this run. A known not-machine-readable check (the same in the last committed results) is not
    repeated as a warning; a source down, a read error or a newly blocked check is."""
    known = set()
    if previous is not None and {"point_id", "publisher", "classification"} <= set(previous.columns):
        known = {(r.point_id, r.publisher) for r in previous.itertuples() if r.classification == "not machine-readable"}
    warnings = []
    for r in results[results["classification"].isin(audit_report.NOT_DONE)].itertuples():
        if r.classification == "not machine-readable" and (r.point_id, r.publisher) in known:
            continue
        new = " (new)" if r.classification == "not machine-readable" else ""
        warnings.append(f"{r.point_id} ({r.period}), {r.publisher}: {r.classification}{new}. {r.unit_basis_note}")
    return warnings


def github_report(summary_text: str, warnings: list[str], result: str) -> None:
    """In GitHub Actions: the summary on the run page, one annotation per warning, and the result as a step output."""
    import os
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as handle:
            handle.write(summary_text)
    if os.environ.get("GITHUB_ACTIONS"):
        for warning in warnings:
            print(f"::warning title=Data audit::{warning[:900]}")
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as handle:
            handle.write(f"result={result}\n")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--cache", type=Path, help="keep fetched files here and reuse them (development)")
    args = parser.parse_args()
    started = time.monotonic()
    previous_file = OUT / "audit_results.csv"
    previous = pd.read_csv(previous_file, dtype=str) if previous_file.exists() else None
    points = build_points()
    pd.DataFrame([p.__dict__ for p in points]).to_csv(OUT / "audit_points.csv", index=False, lineterminator="\n")
    auditor = Auditor(Http(args.cache))
    checks: list[Check] = []
    for point in points:
        if point.measure.startswith("apartment price"):
            checks += auditor.price_checks(point)
        elif "wage" in point.measure:
            checks += auditor.wage_checks(point)
        elif point.measure == "gold price":
            checks += auditor.gold_check(point)
        else:
            checks += auditor.fx_checks(point)
        last = checks[-1]
        print(f"{point.point_id:38} {last.publisher[:34]:34} "
              f"{last.status or ('withheld' if last.withheld else f'{last.value:.4f}' if last.value is not None else '')}",
              flush=True)
    results = result_rows(checks)
    results.to_csv(OUT / "audit_results.csv", index=False, lineterminator="\n")
    row = audit_report.counts(results)
    audit_report.write_summary(row)
    audit_report.write_reader_doc(results, row)
    warnings = run_warnings(results, previous)
    text = summary(results, time.monotonic() - started, args.cache is not None, warnings)
    (OUT / "audit_summary.md").write_text(text, encoding="utf-8", newline="\n")
    result = "mismatch" if row["mismatches"] else "ok"
    github_report(text, warnings, result)
    print(results["classification"].value_counts().to_string())
    print(f"{row['matches']} of {row['checks']} checks match, {row['mismatches']} mismatches, "
          f"{row['not_checked']} not checked, {len(warnings)} warnings")
    return 1 if row["mismatches"] else 0


# ---- Original national publishers of the indices ------------------------------------------------------------------

NBRM_INDEX = "https://www.nbrm.mk/content/statistika/pokazateli/Residential_real_estate_prices.xlsx"
SURS_HPI = "https://pxweb.stat.si/SiStatData/api/v1/en/Data/0419001S.px"
NSI_HPI = "https://www.nsi.bg/sites/default/files/files/data/timeseries/HPI_2.4-en.xlsx"
INS_META = "http://statistici.insse.ro:8077/tempo-ins/matrix/IPPR102"
INS_PIVOT = "http://statistici.insse.ro:8077/tempo-ins/pivot"
RGZ_PAGE = "https://www.rgz.gov.rs/rgz-indeks-cena-stanova"
BOG_PAGE = "https://www.bankofgreece.gr/en/statistics/real-estate-market"


def national_index(http: Http, city: str) -> tuple[dict[str, float], str, str]:
    """{quarter: index} as the original national publisher prints it, the URL, and the index currency."""
    if city == "Athens":
        http.get(BOG_PAGE)  # raises NotMachineReadable on the bot shield (HTTP 403)
        raise NotMachineReadable(f"no script-readable file found at {BOG_PAGE}")
    if city == "Skopje":
        cells = next(iter(xlsx_sheets(http.get(NBRM_INDEX)).values()))
        values, year = {}, None
        for row in sorted({r for r, _ in cells}):
            label = cells.get((row, 2), "").strip()
            if m := re.match(r"(\d{4})\s*Q([1-4])", label):
                year, q = m[1], m[2]
            elif m := re.fullmatch(r"Q([1-4])", label):
                q = m[1]
            else:
                continue
            if year and number_or_none(cells.get((row, 3), "")) is not None:
                values[f"{year}-Q{q}"] = number(cells[(row, 3)])
        return values, NBRM_INDEX, "MKD"
    if city == "Ljubljana":
        meta = json.loads(http.get(SURS_HPI))
        codes = {v["code"]: v for v in meta["variables"]}
        dwelling = next(c for c in codes if c.startswith("STANOVANJSKE"))
        quarter = next(c for c in codes if "ETRTLETJE" in c)
        index = next(c for c in codes if c.startswith("INDEKS"))
        body = {"query": [{"code": dwelling, "selection": {"filter": "item", "values": ["1.2.1.1"]}},
                          {"code": index, "selection": {"filter": "item", "values": ["35"]}}],
                "response": {"format": "json"}}
        data = json.loads(http.get(SURS_HPI, method="POST", body=body))
        position = [c["code"] for c in data["columns"]].index(quarter)
        values = {}
        for cell in data["data"]:
            q = cell["key"][position]
            if number_or_none(cell["values"][0]) is not None:
                values[f"{q[:4]}-Q{q[-1]}"] = number(cell["values"][0])
        return values, SURS_HPI, "EUR"
    if city == "Sofia":
        sheets = xlsx_sheets(http.get(NSI_HPI))
        cells = sheets[next(n for n in sheets if n.startswith("2025=100"))]
        sofia = next(r for (r, c), t in sorted(cells.items()) if t.strip() == "Sofia")
        years = {c: int(re.match(r"20\d{2}", t)[0]) for (r, c), t in cells.items() if r == 4 and re.match(r"20\d{2}", t)}
        values = {}
        for (r, c), t in cells.items():
            if r != sofia or c < min(years):
                continue
            start = max(col for col in years if col <= c)
            q = c - start + 1
            if 1 <= q <= 4 and number_or_none(t) is not None:
                values[f"{years[start]}-Q{q}"] = number(t)
        return values, NSI_HPI, "BGN"
    if city == "Bucharest":
        meta = json.loads(http.get(INS_META))
        dims = meta["dimensionsMap"]
        time_dim = next(d for d in dims if "Trimestre" in d["label"] or "trimestr" in d["label"].lower())
        quarters = {o["label"].strip(): o["nomItemId"] for o in time_dim["options"]}
        ids = {}
        for label, item in quarters.items():
            if m := re.search(r"Trimestrul (I{1,3}|IV)(?: anul)? (\d{4})", label):
                ids[f"{m[2]}-Q{['I', 'II', 'III', 'IV'].index(m[1]) + 1}"] = item
        query = "102840:" + ",".join(str(v) for v in ids.values()) + ":10225"
        body = {"language": "ro", "encQuery": query, "matCode": "IPPR102", "matMaxDim": 3, "matUMSpec": 0, "matRegJ": 0}
        text = http.get(INS_PIVOT, method="POST", body=body).decode("utf-8")
        values = {}
        for line in text.splitlines():
            if m := re.search(r"Trimestrul (I{1,3}|IV)(?: anul)? (\d{4}).*?[,;]\s*\"?([\d.]+)\"?\s*$", line):
                values[f"{m[2]}-Q{['I', 'II', 'III', 'IV'].index(m[1]) + 1}"] = float(m[3])
        return values, INS_PIVOT + " (IPPR102)", "RON"
    if city == "Belgrade":
        page = http.get(RGZ_PAGE).decode("utf-8", errors="replace")
        values, urls = {}, []
        for link in re.findall(r'href="([^"]*\.pdf)"', page, re.IGNORECASE):
            name = link.rsplit("/", 1)[-1]
            if m := re.search(r"T([1-4])[ _](\d{4})", name):
                quarter = f"{m[2]}-Q{m[1]}"
            elif m := re.search(r"први квартал (\d{4})", name):
                quarter = f"{m[1]}-Q1"
            else:
                continue
            url = urljoin(RGZ_PAGE, quote(link, safe="/:()"))
            import pdfplumber
            with pdfplumber.open(io.BytesIO(http.get(url))) as pdf:
                text = " ".join((page_.extract_text() or "") for page_ in pdf.pages[:5])
            text = re.sub(r"\s+", " ", text)
            found = re.search(r"(?:региону Града Београда|[Гг]раду Београду|regionu Grada Beograda|[Gg]radu Beogradu)"
                              r" \((?:вредност индекса|vrednost indeksa) (\d+,\d+)\)", text)
            if found and quarter not in values:
                values[quarter] = float(found[1].replace(",", "."))
                urls.append(url)
        return values, RGZ_PAGE, "RSD"
    raise ValueError(city)


if __name__ == "__main__":
    sys.exit(main())
