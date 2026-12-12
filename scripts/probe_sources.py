"""Probe candidate data sources: can a script reach them, and is the figure machine-readable?

Usage:
    python scripts/probe_sources.py --env local     # run from this PC
    python scripts/probe_sources.py --env github    # run inside GitHub Actions
    python scripts/probe_sources.py --report-only   # rebuild the markdown from saved results
    python scripts/probe_sources.py --pull-github <commit sha>   # fetch a GitHub run's result

Each run saves qa/probe/source_probe_<date>_<env>.json, then rebuilds qa/source_probe_<date>.md
from every saved result of that date, so the report shows local and GitHub reachability side by side.
On GitHub the result is also published as a check-run annotation: annotations of a public repo can be
read without a login, unlike artifacts and logs, so --pull-github needs no token.
Unreachable sources are findings, not errors: the run exits 0 unless the script itself breaks.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import time
from dataclasses import dataclass
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
PROBE_DIR = ROOT / "qa" / "probe"
USER_AGENT = "balkan-gold-probe/0.1 (+https://github.com/aleksandar-anastasov/balkan-gold)"
TIMEOUT_SECONDS = 60
PAUSE_SECONDS = 1  # be polite: one request at a time, short pause between hosts
GITHUB_REPO = "aleksandar-anastasov/balkan-gold"
ANNOTATION_TITLE = "source-probe-result"
ANNOTATION_CHUNK = 8  # results per annotation; keeps each message under GitHub's 4096-character cut

# Rank per CLAUDE.md: 1 API/CSV feed, 2 structured file at a stable URL, 3 PDF parsed by script,
# 4 needs a login or a person (excluded).
RANK_LABELS = {1: "1 API/CSV", 2: "2 structured file", 3: "3 PDF", 4: "4 excluded"}

BIS_DPP = "https://stats.bis.org/api/v1/data/WS_DPP/{key}/all?format=csv"
BIS_CSV_PATTERN = r"TIME_PERIOD.*OBS_VALUE"


@dataclass(frozen=True)
class Source:
    source_id: str
    city: str
    measure: str  # what we would take from it: level (EUR/m2), trend (index), gold, fx
    name: str
    url: str
    rank: int
    expect: str  # "text:<regex>" must match the body; "bytes:<hex prefix>" must start the body
    note: str = ""


SOURCES = [
    Source("frankfurter_fx", "All", "fx", "Frankfurter v2, EUR rates (MKD, RSD, ALL, RON)",
           "https://api.frankfurter.dev/v2/rates?base=EUR&quotes=MKD,RSD,ALL,RON", 1, r"text:MKD"),
    Source("frankfurter_gold_bnr", "All", "gold", "Frankfurter v2, gold monthly, National Bank of Romania",
           "https://api.frankfurter.dev/v2/rates.csv?base=EUR&quotes=XAU&providers=bnr&from=2010-01-01&group=month",
           1, r"text:XAU"),
    Source("bis_spp_mk", "Skopje", "trend", "BIS selected property prices, North Macedonia (2010=100)",
           "https://stats.bis.org/api/v1/data/WS_SPP/Q.MK.N.628/all?format=csv", 1, f"text:{BIS_CSV_PATTERN}"),
    Source("fred_qmkn628bis", "Skopje", "trend", "FRED mirror of BIS QMKN628BIS",
           "https://fred.stlouisfed.org/graph/fredgraph.csv?id=QMKN628BIS", 1, r"text:QMKN628BIS",
           "Cross-check only; BIS is the primary."),
    Source("bis_dpp_athens", "Athens", "trend", "BIS detailed, Athens + suburbs, flats, per m2 (Bank of Greece)",
           BIS_DPP.format(key="Q.GR.3.8.0.0.1.0"), 1, f"text:{BIS_CSV_PATTERN}"),
    Source("bis_dpp_sofia", "Sofia", "trend", "BIS detailed, Sofia, all dwellings, per m2 (NSI)",
           BIS_DPP.format(key="Q.BG.2.1.0.1.1.0"), 1, f"text:{BIS_CSV_PATTERN}", "Starts 2015-Q1."),
    Source("bis_dpp_bucharest", "Bucharest", "trend", "BIS detailed, Bucharest, existing flats (INS)",
           BIS_DPP.format(key="Q.RO.2.8.1.1.6.0"), 1, f"text:{BIS_CSV_PATTERN}"),
    Source("bis_dpp_zagreb", "Zagreb", "trend", "BIS detailed, Zagreb, all dwellings (DZS)",
           BIS_DPP.format(key="Q.HR.2.1.0.1.6.0"), 1, f"text:{BIS_CSV_PATTERN}"),
    Source("bis_dpp_ljubljana", "Ljubljana", "trend", "BIS detailed, Ljubljana, existing flats (SURS)",
           BIS_DPP.format(key="Q.SI.2.8.1.1.6.0"), 1, f"text:{BIS_CSV_PATTERN}"),
    Source("bis_dpp_skopje", "Skopje", "trend", "BIS detailed, Skopje, flats, per m2 (NBRM, asking prices)",
           BIS_DPP.format(key="Q.MK.2.8.0.0.1.0"), 1, f"text:{BIS_CSV_PATTERN}"),
    Source("arec_register", "Skopje", "level", "Real Estate Cadastre Agency, Register of Prices and Rents",
           "https://www.katastar.gov.mk/registar-ceni-zakupnini-nedviznostite/", 3, r"text:\.pdf",
           "Server omits the Sectigo intermediate certificate (local: SSL error). Report PDFs on an HTML page."),
    Source("rzs_05010105", "Belgrade", "level", "RZS dissemination database, new dwellings RSD/m2, 2011-2018",
           "https://data.stat.gov.rs/Home/Result/05010105?languageCode=en-US", 2,
           r"text:Beogradska oblast.{0,200}RSD/m2",
           "Data embedded as JSON in the HTML page. Belgrade region, not city. 2019+ table still to locate."),
    Source("nsi_infostat_1434", "Sofia", "level", "NSI Infostat, average market prices of dwellings, district centres",
           "https://www.nsi.bg/en/infostat/1434", 2,
           r"text:Sofia \(stolitsa\)\s*</t[dh]>\s*<td[^>]*>\s*[\d][\d ,.]{2,}",  # a table cell, not the menu
           "No API. Infostat renders the table server-side after a form POST; its CSV/Excel export is built "
           "in the browser from that table. data.egov.bg API returns 403 to scripts."),
    Source("dzs_pxweb_me_ps14", "Zagreb", "trend", "DZS PxWeb API, house price indices quarterly (City of Zagreb)",
           "https://web.dzs.hr/PxWeb/api/v1/en/Cijene/Indeksi%20cijena%20stambenih%20objekata/ME_PS14.px",
           1, r"text:City of Zagreb", "Metadata via GET; data via PxWeb POST query."),
    Source("dzs_release_xlsx", "Zagreb", "trend", "DZS house price indices Q1 2026, release tables (xlsx)",
           "https://podaci.dzs.hr/media/uv5fzfgg/cij-2026-2-1_1_tablice-eng.xlsx", 2, "bytes:504b0304",
           "URL changes per release; PxWeb API preferred."),
    Source("surs_0419001s", "Ljubljana", "trend", "SiStat API, house price indices, existing flats Ljubljana",
           "https://pxweb.stat.si/SiStatData/api/v1/en/Data/0419001S.px", 1, r"text:Ljubljana municipality",
           "Metadata via GET; data via PxWeb POST query."),
    Source("gurs_report_2023", "Ljubljana", "level", "GURS annual real-estate market report 2023 (PDF)",
           "https://www.e-prostor.gov.si/fileadmin/Podrocja/Trg_vrednosti_nep/Trg_nepremicnin/"
           "Porocila_o_trgu_nepremicnin/2023/The_2023_annual_report.pdf", 3, "bytes:25504446",
           "One PDF per year, ~18 MB."),
    Source("monstat_q3_2026", "Podgorica", "level", "MONSTAT prices of new dwellings, Q3 2026 (xls)",
           "https://monstat.org/uploads/files/gradjevinarstvo/Cijene%20stanova%20u%20novogradnji/2026/3/"
           "price_of_dwellings_in_new_residential_buildings_iii_quarter_2026.xls", 2, "bytes:d0cf11e0",
           "One xls per quarter at a predictable path. Parsed with xlrd (adopted)."),
    Source("rgz_reports_page", "Belgrade", "level", "RGZ quarterly, half-year and annual market reports (listing)",
           "https://www.rgz.gov.rs/kvartalni-polugodi%C5%A1nji-i-godi%C5%A1nji-izve%C5%A1taji", 3,
           r"text:href=\"[^\"]*\.pdf\"",
           "File names are irregular (Cyrillic, suffixes like 'n'); a script must read links from this page."),
    Source("rgz_q3_2026", "Belgrade", "level", "RGZ quarterly market report Q3 2026 (PDF, Table 10 BEOGRAD*)",
           "https://www.rgz.gov.rs/content/docs/000/000/007/"
           "%D0%9A%D0%B2%D0%B0%D1%80%D1%82%D0%B0%D0%BB%D0%BD%D0%B8%20%D0%B8%D0%B7%D0%B2%D0%B5%D1%88%D1%82%D0%B0%D1%98"
           "%20III%202026.pdf", 3, "bytes:25504446",
           "2026 layout: inner urban area of Belgrade, median and average EUR/m2, existing/new/total."),
    Source("bis_dpp_belgrade", "Belgrade", "trend", "BIS detailed, Belgrade, all flats (RGZ index, 2019-Q1=100)",
           BIS_DPP.format(key="Q.RS.6.8.0.3.6.0"), 1, f"text:{BIS_CSV_PATTERN}", "Starts 2017-Q1."),
    Source("bis_spp_rs", "Belgrade", "trend", "BIS selected property prices, Serbia, whole country (2010=100)",
           "https://stats.bis.org/api/v1/data/WS_SPP/Q.RS.N.628/all?format=csv", 1, f"text:{BIS_CSV_PATTERN}",
           "National, not Belgrade. Covers 2010-2016 where the Belgrade index has no data."),
    Source("boa_survey", "Tirana", "level", "Bank of Albania real-estate market survey page",
           "https://www.bankofalbania.org/Financial_Stability/Analysis_and_studies/Surveys/"
           "Survey_on_the_developments_in_the_real_estate_market_in_Albania.html", 3, r"text:\.pdf",
           "Survey results as PDF; no time-series file found yet."),
    Source("bhas_q2_2026", "Sarajevo", "level", "BHAS new dwellings sold, Q2 2026 release (PDF)",
           "https://bhas.gov.ba/data/Publikacije/Saopstenja/2026/CON_05_2026_Q2_1_HR.pdf", 3, "bytes:25504446",
           "BiH total only, no Sarajevo figure."),
    Source("bog_real_estate", "Athens", "level", "Bank of Greece real-estate statistics page",
           "https://www.bankofgreece.gr/en/statistics/real-estate-market", 2, r"text:xls",
           "Akamai returns 403 to scripts. Athens trend available via BIS instead."),
    Source("ins_ippr102", "Bucharest", "trend", "INS Tempo API, residential property price index (IPPR102)",
           "http://statistici.insse.ro:8077/tempo-ins/matrix/IPPR102", 1, r"text:Bucuresti",
           "Plain HTTP only. Index from 2016."),
    Source("ask_ipbn02", "Pristina", "trend", "Kosovo Agency of Statistics PxWeb, HPI Prishtina region (2018=100)",
           "https://askdata.rks-gov.net/api/v1/en/ASKdata/Prices/"
           "Indeksi%20i%20%C3%87mimeve%20t%C3%AB%20Pron%C3%ABs%20Banesore/IPBN02.px", 1, r"text:Prisht",
           "Metadata via GET; data via PxWeb POST query. Starts 2018."),
]


def probe(source: Source) -> dict:
    """Request one source and record what came back. Never raises for network problems."""
    result = {"source_id": source.source_id, "status": None, "content_type": None, "bytes": 0,
              "seconds": None, "figure_found": False, "error": None}
    started = time.monotonic()
    try:
        response = requests.get(source.url, headers={"User-Agent": USER_AGENT}, timeout=TIMEOUT_SECONDS)
    except requests.RequestException as exc:
        result["error"] = f"{type(exc).__name__}: {str(exc)[:200]}"
        result["seconds"] = round(time.monotonic() - started, 1)
        return result

    result.update(status=response.status_code, content_type=response.headers.get("content-type"),
                  bytes=len(response.content), seconds=round(time.monotonic() - started, 1))
    if response.ok:
        kind, _, pattern = source.expect.partition(":")
        if kind == "bytes":
            result["figure_found"] = response.content.startswith(bytes.fromhex(pattern))
        else:
            result["figure_found"] = re.search(pattern, response.text, re.IGNORECASE | re.DOTALL) is not None
    return result


def run_probe(env: str, run_date: str) -> Path:
    results = []
    for source in SOURCES:
        outcome = probe(source)
        print(f"{source.source_id:24} status={outcome['status']} found={outcome['figure_found']} "
              f"{outcome['error'] or ''}", flush=True)
        results.append(outcome)
        time.sleep(PAUSE_SECONDS)

    payload = {"env": env, "run_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
               "results": results}
    if env == "github":
        print_annotation(payload)
    return save_results(payload, run_date)


def save_results(payload: dict, run_date: str) -> Path:
    PROBE_DIR.mkdir(parents=True, exist_ok=True)
    path = PROBE_DIR / f"source_probe_{run_date}_{payload['env']}.json"
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return path


def print_annotation(payload: dict) -> None:
    """Emit the result as GitHub Actions notices (workflow-command escaping: % CR LF).

    GitHub cuts an annotation message at 4096 characters, so the results go out in chunks,
    each one a complete JSON document that pull_github merges back together.
    """
    results = payload["results"]
    for start in range(0, len(results), ANNOTATION_CHUNK):
        chunk = {**payload, "results": results[start:start + ANNOTATION_CHUNK]}
        message = json.dumps(chunk, separators=(",", ":"))
        if len(message) > 4000:
            raise SystemExit(f"Annotation chunk is {len(message)} characters; lower ANNOTATION_CHUNK")
        message = message.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")
        print(f"::notice title={ANNOTATION_TITLE}::{message}", flush=True)


def pull_github(commit_sha: str) -> Path:
    """Read the probe annotation of the GitHub run for a commit and save it like a local run."""
    api = f"https://api.github.com/repos/{GITHUB_REPO}"
    headers = {"User-Agent": USER_AGENT, "Accept": "application/vnd.github+json"}
    runs = requests.get(f"{api}/commits/{commit_sha}/check-runs", headers=headers, timeout=TIMEOUT_SECONDS)
    runs.raise_for_status()
    for check_run in runs.json()["check_runs"]:
        notes = requests.get(f"{api}/check-runs/{check_run['id']}/annotations?per_page=100", headers=headers,
                             timeout=TIMEOUT_SECONDS)
        notes.raise_for_status()
        chunks = [json.loads(note["message"]) for note in notes.json() if note.get("title") == ANNOTATION_TITLE]
        if chunks:
            payload = {**chunks[0], "results": [r for chunk in chunks for r in chunk["results"]]}
            expected = {source.source_id for source in SOURCES}
            missing = expected - {r["source_id"] for r in payload["results"]}
            if missing:
                raise SystemExit(f"GitHub probe results incomplete; missing: {sorted(missing)}")
            return save_results(payload, payload["run_at_utc"][:10])
    raise SystemExit(f"No '{ANNOTATION_TITLE}' annotation found for commit {commit_sha}")


def describe(outcome: dict | None) -> str:
    if outcome is None:
        return "not run"
    if outcome["error"]:
        return "no: " + outcome["error"].split(":")[0]
    if outcome["status"] != 200:
        return f"no: HTTP {outcome['status']}"
    return "yes" if outcome["figure_found"] else "yes, figure not found"


def write_report(run_date: str) -> Path:
    runs = {}
    for env in ("local", "github"):
        path = PROBE_DIR / f"source_probe_{run_date}_{env}.json"
        if path.exists():
            data = json.loads(path.read_text(encoding="utf-8"))
            runs[env] = (data["run_at_utc"], {r["source_id"]: r for r in data["results"]})

    lines = [
        f"# Source probe, {run_date}",
        "",
        "Generated by `scripts/probe_sources.py`. A source is **usable** only if GitHub Actions reaches it,",
        "the expected figure is in the response, and its rank is 1 to 3.",
        "",
        "Runs: " + ", ".join(f"{env} at {at}" for env, (at, _) in runs.items()),
        "",
        "| Source | City | Measure | Rank | Reachable from local PC | Reachable from GitHub Actions "
        "| Format (content type) | Usable | Notes |",
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for source in SOURCES:
        local = runs.get("local", (None, {}))[1].get(source.source_id)
        github = runs.get("github", (None, {}))[1].get(source.source_id)
        seen = github or local
        content_type = (seen or {}).get("content_type") or "-"
        usable = bool(github and github["status"] == 200 and github["figure_found"] and source.rank <= 3)
        lines.append(
            f"| [{source.name}]({source.url}) | {source.city} | {source.measure} | {RANK_LABELS[source.rank]} "
            f"| {describe(local)} | {describe(github)} | {content_type.split(';')[0]} "
            f"| {'yes' if usable else 'no'} | {source.note} |"
        )
    path = ROOT / "qa" / f"source_probe_{run_date}.md"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--env", choices=["local", "github"], help="where this probe runs")
    parser.add_argument("--date", default=dt.date.today().isoformat(), help="report date (default: today)")
    parser.add_argument("--report-only", action="store_true", help="rebuild the markdown from saved results")
    parser.add_argument("--pull-github", metavar="COMMIT_SHA", help="save the GitHub run result for a commit")
    args = parser.parse_args()
    if not (args.report_only or args.pull_github or args.env):
        parser.error("give --env, --pull-github or --report-only")

    if args.pull_github:
        saved = pull_github(args.pull_github)
        print(f"Saved {saved.relative_to(ROOT)}")
        args.date = saved.stem.split("_")[2]
    elif not args.report_only:
        print(f"Saved {run_probe(args.env, args.date).relative_to(ROOT)}")
    print(f"Wrote {write_report(args.date).relative_to(ROOT)}")


if __name__ == "__main__":
    main()
