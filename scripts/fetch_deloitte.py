"""Fetch the Deloitte Property Index: published EUR/m2 of new dwellings in European cities (All-data tier).

Deloitte publishes one edition a year (August to October) as a PDF, with a chart of average prices of new
dwellings per city in EUR/sqm for the previous year. Basis per edition, from the chart title: "Average
Transaction Price" (editions 12-13) or "Average Bid Prices" (from edition 14). Markers next to a city or its
country code change the basis for that row (bid price, transaction price, all dwellings, older dwellings,
median of secondary-market apartments, flats only); they are read from the legend on the same pages.

Every edition the script can reach is parsed: the known URLs below plus any PDF linked from Deloitte
Luxembourg's Property Index page. Editions are told apart by the number on the cover ("15th edition, October
2026"); the data year is the year in the chart title and must be the edition year minus one. The figures are
stored as published (no conversion, no rounding): Deloitte's terms allow copying and distribution with
attribution, not modification.

Strict checks (any failure writes nothing, so the last good file stays): cover, chart title and data year found;
every marker on a capital explained by the legend; a capital at most once per edition with one value; values
within PLAUSIBLE_EUR_PER_M2; at least MIN_CAPITALS capitals per edition; the newest known edition reached.

Attribution: "Deloitte, Property Index, <n>th edition (<month year>)".

Output: data/processed/apartment_points_deloitte.csv (one row per capital and edition)
"""

from __future__ import annotations

import io
import re
import sys
from urllib.parse import urljoin

import pandas as pd
import pdfplumber
import requests

from common import (CheckFailed, check, fetch, fetch_unless_unchanged, log, run_date, setup_logging, store_raw,
                    write_processed)

# Editions found in the All-data search (docs/all_data_sources.md). A known URL that has gone is skipped with a
# warning; the newest one must still be reachable (directly or through the Luxembourg page).
KNOWN_EDITIONS = [
    "https://www2.deloitte.com/content/dam/Deloitte/il/Documents/realestate/property-index-2023.pdf",
    "https://www.deloitte.com/content/dam/assets-zone2/de/de/docs/industries/real-estate/property-index-2024.pdf",
    "https://www.deloitte.com/content/dam/assets-zone2/at/de/docs/presse/2025/Deloitte%20Property%20Index%202025.pdf",
    "https://www.deloitte.com/content/dam/assets-zone2/at/de/docs/studien/2026/deloitte-property-index-2026.pdf",
]
NEWEST_KNOWN_EDITION = 15
# Links on the discovery page that duplicate a known edition (checked 2026-12-20: Luxembourg's copy of edition 15,
# 56 MB). Not downloaded again.
KNOWN_DUPLICATES = {
    "https://www.deloitte.com/content/dam/assets-zone2/lu/en/docs/industries/real-estate/property-index-15-edition.pdf",
}
DISCOVERY_PAGE = "https://www.deloitte.com/lu/en/Industries/real-estate/research/property-index.html"
DISCOVERY_LINK = re.compile(r'href="([^"]*property-index[^"]*\.pdf)"', re.I)

# Label in the chart -> capital, and the country code Deloitte prints next to it.
CAPITAL_LABELS = {"Skopje": "Skopje", "Belgrade": "Belgrade", "Sofia": "Sofia", "Zagreb": "Zagreb",
                  "Ljubljana": "Ljubljana", "Ljublana": "Ljubljana", "Bucharest": "Bucharest", "Athens": "Athens",
                  "Tirana": "Tirana", "Sarajevo": "Sarajevo", "Podgorica": "Podgorica", "Pristina": "Pristina",
                  "Prishtina": "Pristina"}
COUNTRY_CODES = {"Skopje": {"MK"}, "Belgrade": {"RS", "SR"}, "Sofia": {"BG"}, "Zagreb": {"HR"},
                 "Ljubljana": {"SI"}, "Bucharest": {"RO"}, "Athens": {"GR"}, "Tirana": {"AL"},
                 "Sarajevo": {"BA"}, "Podgorica": {"ME"}, "Pristina": {"XK"}}
CODE_TOKEN = re.compile(r"^\(?([A-Z]{2})\)?([*#]*)$")
VALUE_TOKEN = re.compile(r"^\d{1,2},\d{3}$")
COVER = re.compile(r"(\d{1,2})(?:st|nd|rd|th) edition,? (January|February|March|April|May|June|July|August|"
                   r"September|October|November|December) (20\d\d)")
CHART_TITLE = re.compile(r"Average (Transaction|Bid) Prices? of (?:a|the) New Dwelling", re.I)
TITLE_YEAR = re.compile(r"\((?:EUR|€)/sqm\),?\s*(20\d\d)")

# Legend phrases and what they change. A marker whose meaning is not listed here stops the run if it is on a
# capital; "reject" meanings (houses, a different measure) stop it too.
LEGEND = {
    "bid price": {"price_basis": "bid price"},
    "transaction price": {"price_basis": "transaction price"},
    "all dwellings (new + older)": {"dwelling_scope": "all dwellings (new and older)"},
    "older dwellings": {"dwelling_scope": "older dwellings"},
    "older dwelling": {"dwelling_scope": "older dwellings"},
    "flat units included only": {"dwelling_scope": "new flats only"},
    "median sales price of apartments on the secondary market": {
        "price_basis": "median transaction price", "dwelling_scope": "apartments, secondary market"},
    "limited number of new dwellings": {"note": "limited number of new dwellings"},
    "detached houses": "reject",
    "average new house price divided by 120 sq": "reject",
    "1st district of vienna is not considered": {"note": "not a Balkan capital"},
}
LEGEND_ENTRY = re.compile(r"(?<![*#\w])(\*{1,3}|#{1,2})\s*-?\s*(" + "|".join(re.escape(p) for p in LEGEND) + ")",
                          re.I)
BASIS_PRICE_TYPE = {"bid price": "asking", "transaction price": "sales", "median transaction price": "sales"}
PLAUSIBLE_EUR_PER_M2 = (500, 15_000)
MIN_CAPITALS = 3
SOURCE_NAME = "Deloitte, Property Index, {edition}th edition ({month} {year})"
OUTPUT_COLUMNS = ["city", "period", "eur_per_m2", "price_type", "price_basis", "dwelling_scope", "markers", "note",
                  "edition", "edition_month", "page", "source_name", "source_url", "retrieved_date"]


def discovered_urls() -> list[str]:
    """PDF links on the discovery page that are neither a known edition nor a known duplicate."""
    try:
        page = fetch(DISCOVERY_PAGE).text
    except requests.RequestException as error:  # discovery is a bonus; the known editions still run
        log.warning("Deloitte: discovery page unavailable (%s)", error)
        return []
    found = [urljoin(DISCOVERY_PAGE, link) for link in DISCOVERY_LINK.findall(page)]
    new = [url for url in dict.fromkeys(found) if url not in KNOWN_EDITIONS and url not in KNOWN_DUPLICATES]
    log.info("Deloitte: %d PDF links on the discovery page, %d not known yet", len(found), len(new))
    return new


def words_by_row(page) -> list[list[dict]]:
    """Words grouped by baseline (within 3 pt), left to right."""
    rows: list[list[dict]] = []
    for word in sorted(page.extract_words(), key=lambda w: ((w["top"] + w["bottom"]) / 2, w["x0"])):
        middle = (word["top"] + word["bottom"]) / 2
        if rows and abs(rows[-1][0]["middle"] - middle) < 3:
            rows[-1].append({**word, "middle": rows[-1][0]["middle"]})
        else:
            rows.append([{**word, "middle": middle}])
    return [sorted(row, key=lambda w: w["x0"]) for row in rows]


def capital_rows(page) -> list[dict]:
    """Capital label, then an optional country code with markers, then a value: the next one or two tokens."""
    found = []
    for row in words_by_row(page):
        texts = [w["text"] for w in row]
        for i, text in enumerate(texts):
            label = text.rstrip("*#")
            if label not in CAPITAL_LABELS:
                continue
            city, markers, code, rest = CAPITAL_LABELS[label], text[len(label):], None, texts[i + 1:i + 3]
            if rest and CODE_TOKEN.match(rest[0]) and CODE_TOKEN.match(rest[0])[1] in COUNTRY_CODES[city]:
                code, markers = CODE_TOKEN.match(rest[0])[1], markers + CODE_TOKEN.match(rest[0])[2]
                rest = rest[1:]
            if rest and VALUE_TOKEN.match(rest[0]):
                found.append({"city": city, "value": int(rest[0].replace(",", "")), "markers": markers,
                              "has_code": code is not None})
    return found


def country_markers(pages: list, city: str) -> str:
    """Markers printed next to the capital's country code elsewhere in the chart (editions 12-13 mark a country
    once, on its first city)."""
    seen = set()
    for page in pages:
        for word in page.extract_words():
            match = CODE_TOKEN.match(word["text"])
            if match and match[1] in COUNTRY_CODES[city]:
                seen.add(match[2])
    marked = {m for m in seen if m}
    check(len(marked) <= 1, f"{city}: its country code carries different markers {sorted(marked)}; basis unclear")
    return marked.pop() if marked else ""


def parse(content: bytes, url: str) -> list[dict]:
    with pdfplumber.open(io.BytesIO(content)) as pdf:
        texts = [page.extract_text() or "" for page in pdf.pages]
        cover = COVER.search(" ".join(texts[0].split()))
        check(cover is not None, f"Deloitte {url}: cover without 'nth edition, <month> <year>'")
        edition, month, edition_year = int(cover[1]), cover[2], int(cover[3])
        label = f"Deloitte edition {edition}"
        chart = [i for i, text in enumerate(texts) if len(capital_rows(pdf.pages[i])) >= 2]
        check(chart, f"{label}: no page with capital rows (layout changed?)")
        titles = [CHART_TITLE.search(texts[i]) or (CHART_TITLE.search(texts[i - 1]) if i else None) for i in chart]
        check(all(titles), f"{label}: chart pages {[i + 1 for i in chart]} without an 'Average ... Price of a New "
                           "Dwelling' title on the page or the one before")
        bases = {t[1].lower() for t in titles}
        check(len(bases) == 1, f"{label}: chart titles disagree on the basis {sorted(bases)}")
        default_basis = "transaction price" if bases.pop() == "transaction" else "bid price"
        years = {int(y) for i in chart for j in (i - 1, i) if j >= 0 for y in TITLE_YEAR.findall(texts[j])}
        check(years == {edition_year - 1}, f"{label}: data year in the chart titles {sorted(years)}, "
                                           f"expected {edition_year - 1}")
        legend: dict[str, list[str]] = {}  # a page can carry two legends; a marker used on a capital must be unambiguous
        for i in chart:
            for marker, phrase in LEGEND_ENTRY.findall(texts[i]):
                if phrase.lower() not in legend.setdefault(marker, []):
                    legend[marker].append(phrase.lower())
        rows = {}
        for i in chart:
            for found in capital_rows(pdf.pages[i]):
                city = found["city"]
                markers = found["markers"] if found["has_code"] or found["markers"] else \
                    country_markers([pdf.pages[j] for j in chart], city)
                check(city not in rows or rows[city]["eur_per_m2"] == found["value"],
                      f"{label}: {city} appears twice with different values")
                rows[city] = {"city": city, "eur_per_m2": found["value"], "markers": markers, "page": i + 1}
    check(len(rows) >= MIN_CAPITALS, f"{label}: only {len(rows)} capitals found ({sorted(rows)})")
    out = []
    for city, row in rows.items():
        basis = {"price_basis": default_basis, "dwelling_scope": "new dwellings", "note": ""}
        for marker in filter(None, re.findall(r"\*+|#+", row["markers"])):
            phrases = legend.get(marker, [])
            check(len(phrases) == 1, f"{label}: {city} carries marker {marker}, which the legend explains "
                                     f"{len(phrases)} ways {phrases}")
            meaning = LEGEND[phrases[0]]
            check(meaning != "reject", f"{label}: {city} carries marker {marker}, a measure this project does not use")
            basis.update(meaning)
        low, high = PLAUSIBLE_EUR_PER_M2
        check(low <= row["eur_per_m2"] <= high, f"{label}: {city} {row['eur_per_m2']} EUR/sqm implausible")
        out.append({**row, **basis, "period": str(edition_year - 1),
                    "price_type": BASIS_PRICE_TYPE[basis["price_basis"]], "edition": edition,
                    "edition_month": f"{month} {edition_year}",
                    "source_name": SOURCE_NAME.format(edition=edition, month=month, year=edition_year),
                    "source_url": url, "retrieved_date": run_date()})
    log.info("%s (%s %d): %s", label, month, edition_year,
             ", ".join(f"{r['city']} {r['eur_per_m2']:,} ({r['price_basis']}, {r['dwelling_scope']})" for r in out))
    return out


def raw_name(url: str) -> str:
    return "deloitte_" + re.sub(r"[^A-Za-z0-9._-]+", "_", url.rsplit("/", 1)[-1].replace("%20", "_"))


def main() -> int:
    setup_logging()
    try:
        editions: dict[int, list[dict]] = {}
        for url in KNOWN_EDITIONS + discovered_urls():
            known = url in KNOWN_EDITIONS
            try:
                # known editions are 3-27 MB and never change: skipped when HEAD says the saved copy is current
                content = fetch_unless_unchanged(url, raw_name(url))[0] if known else fetch(url).content
            except requests.HTTPError as error:
                log.warning("Deloitte: %s unavailable (%s), skipped", url, error.response.status_code)
                continue
            rows = parse(content, url)
            edition = rows[0]["edition"]
            if edition in editions:  # the same edition under another URL must say the same
                same = {(r["city"], r["eur_per_m2"]) for r in rows} == \
                       {(r["city"], r["eur_per_m2"]) for r in editions[edition]}
                check(same, f"Deloitte edition {edition}: two copies with different figures")
                log.warning("Deloitte: %s duplicates edition %d; add it to KNOWN_DUPLICATES", url, edition)
                continue
            if not known:
                store_raw(raw_name(url), content)
                log.warning("Deloitte: new edition %d at %s; add it to KNOWN_EDITIONS", edition, url)
            editions[edition] = rows
        check(editions, "Deloitte: no edition reachable")
        check(max(editions) >= NEWEST_KNOWN_EDITION,
              f"Deloitte: newest edition reached is {max(editions)}, expected {NEWEST_KNOWN_EDITION} or later")
    except CheckFailed as failure:
        log.error("Sanity check failed, nothing written: %s", failure)
        return 1
    points = pd.DataFrame([row for rows in editions.values() for row in rows])
    points = points.sort_values(["city", "period"]).reset_index(drop=True)[OUTPUT_COLUMNS]
    write_processed({"apartment_points_deloitte.csv": points})
    return 0


if __name__ == "__main__":
    sys.exit(main())
