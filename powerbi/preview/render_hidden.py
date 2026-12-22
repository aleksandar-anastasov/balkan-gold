"""Render previews of the hidden pages City profile, How we calculate and About this project (city-profile.md,
home.md section 12) in headless Chrome.

Writes:
  city_profile_skopje.png         City profile, Skopje (the default), Official data;
  city_profile_belgrade.png       Belgrade, Official data (every number has a value);
  city_profile_tirana_all-data.png  Tirana with All data (estimates in the estimate colour);
  how_we_calculate.png            How we calculate;
  about.png                       About this project;
  sources.png                     Sources and licences (page A5's blocks, positions as in home.md section 12).

The HTML blocks are not rebuilt by hand: this script evaluates the HTML measures' own DAX text from measures.dax
(literals, VARs, &, IF, COALESCE, UPPER, ISBLANK, NOT and measure references). The page's text measures
([Profile: …]) take the values qa/check_headlines.py recomputes independently from data/processed. The render fails,
writing no image, if any block is taller than its visual or a one-line text is cut, in every capital and both tiers,
or if the chart draws outside its visual.

Usage: python powerbi/preview/render_hidden.py
"""

from __future__ import annotations

import re
import sys

import render_home as rh
import render_page1 as r1
from render_page0 import HERE, ch, frame, overflows

WIDTH = 1440
PROFILE_HEIGHT, CALCULATE_HEIGHT, ABOUT_HEIGHT, SOURCES_HEIGHT = 900, 900, 900, 900

# Positions (x, y, width, height), as in city-profile.md and home.md section 12.
BACK = (56, 24, 200, 32)
PAGE_HEADER = (56, 64, 1328, 80)
PROFILE = {"toggle": (1184, 24, 200, 36), "picker": (56, 152, 1328, 40), "header": (56, 212, 1000, 104),
           "showing": (1040, 236, 344, 32), "numbers": (56, 332, 1328, 128), "chart": (56, 492, 944, 324),
           "chart note": (56, 824, 944, 64), "sources": (1040, 492, 344, 396)}
CALCULATE_CONTENT = (56, 168, 1328, 700)
ABOUT_CONTENT = (56, 168, 1328, 600)
SOURCES = {"back": (24, 16, 200, 32), "page header": (24, 56, 1392, 80), "sources": (24, 148, 936, 710),
           "how to read": (976, 148, 440, 710), "footer": (24, 866, 1392, 32)}
COUNTRIES = {"Skopje": "North Macedonia", "Belgrade": "Serbia", "Sofia": "Bulgaria", "Zagreb": "Croatia",
             "Ljubljana": "Slovenia", "Bucharest": "Romania", "Athens": "Greece", "Tirana": "Albania",
             "Sarajevo": "Bosnia and Herzegovina", "Podgorica": "Montenegro", "Pristina": "Kosovo"}


# ---- A small evaluator for the HTML measures' DAX text ------------------------------------------------------------

def measure_bodies() -> dict[str, str]:
    text = (rh.r0.ROOT_DIR / "powerbi" / "dax" / "measures.dax").read_text(encoding="utf-8")
    parts = re.split(r"\n\s*MEASURE _Measures\[([^\]]+)\] =", text)
    bodies = {}
    for name, body in zip(parts[1::2], parts[2::2]):
        body = re.split(r"\n\s*// format:|\n(?=EVALUATE|DEFINE|// )", body)[0]
        bodies[name] = "\n".join(line for line in body.splitlines() if not line.strip().startswith("//"))
    return bodies


TOKEN = re.compile(r'\s*(?:(?P<str>"(?:[^"]|"")*")|(?P<measure>\[[^\]]+\])|(?P<num>\d+(?:\.\d+)?)|(?P<op><>|[=&(),])'
                   r"|(?P<ident>[A-Za-z_][A-Za-z0-9_]*))")


class Evaluator:
    """Evaluates one measure's text: blanks are None, and a blank joined with & reads as an empty string, as in DAX."""

    def __init__(self, bodies: dict[str, str], values: dict):
        self.bodies, self.values = bodies, values

    def measure(self, name: str):
        if name in self.values:
            return self.values[name]
        if name not in self.bodies:
            raise KeyError(f"[{name}]: no value given and no measure text to evaluate")
        return Evaluator(self.bodies, self.values).run(self.bodies[name])

    def run(self, text: str):
        self.tokens, self.pos, scopes = [], 0, {}
        position = 0
        while position < len(text.rstrip()):
            match = TOKEN.match(text, position)
            if match is None or match.end() == position:
                raise SyntaxError(f"cannot read {text[position:position + 40]!r}")
            kind = match.lastgroup
            self.tokens.append((kind, match.group(kind)))
            position = match.end()
        self.scope = scopes
        while self.peek() == ("ident", "VAR"):
            self.pos += 1
            name = self.take("ident")
            self.expect("=")
            scopes[name] = self.comparison()
        if self.peek() == ("ident", "RETURN"):
            self.pos += 1
        value = self.comparison()
        if self.pos != len(self.tokens):
            raise SyntaxError(f"unexpected {self.tokens[self.pos]}")
        return value

    def peek(self):
        return self.tokens[self.pos] if self.pos < len(self.tokens) else (None, None)

    def take(self, kind: str):
        token = self.peek()
        if token[0] != kind:
            raise SyntaxError(f"expected {kind}, got {token}")
        self.pos += 1
        return token[1]

    def expect(self, op: str):
        if self.peek() != ("op", op):
            raise SyntaxError(f"expected {op!r}, got {self.peek()}")
        self.pos += 1

    def comparison(self):
        left = self.concat()
        if self.peek() in (("op", "="), ("op", "<>")):
            op = self.take("op")
            right = self.concat()
            equal = (left if left is not None else "") == (right if right is not None else "") \
                if isinstance(left, str) or isinstance(right, str) else left == right
            return equal if op == "=" else not equal
        return left

    def concat(self):
        value = self.term()
        while self.peek() == ("op", "&"):
            self.pos += 1
            right = self.term()
            value = text_of(value) + text_of(right)
        return value

    def term(self):
        kind, token = self.peek()
        self.pos += 1
        if kind == "str":
            return token[1:-1].replace('""', '"')
        if kind == "num":
            return float(token) if "." in token else int(token)
        if kind == "measure":
            return self.measure(token[1:-1])
        if kind == "op" and token == "(":
            value = self.comparison()
            self.expect(")")
            return value
        if kind == "ident":
            if token in self.scope:
                return self.scope[token]
            if token == "NOT":
                return not self.term()
            if token in ("IF", "COALESCE", "UPPER", "ISBLANK", "TRUE"):
                self.expect("(")
                args = []
                while self.peek() != ("op", ")"):
                    args.append(self.comparison())
                    if self.peek() == ("op", ","):
                        self.pos += 1
                self.expect(")")
                if token == "IF":
                    return args[1] if args[0] else (args[2] if len(args) > 2 else None)
                if token == "COALESCE":
                    return next((a for a in args if a is not None and a != ""), None)
                if token == "UPPER":
                    return text_of(args[0]).upper()
                if token == "ISBLANK":
                    return args[0] is None or args[0] == ""
                return True
        raise SyntaxError(f"unexpected {(kind, token)}")


def text_of(value) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return "TRUE" if value else "FALSE"
    return str(value)


# ---- Pages -----------------------------------------------------------------------------------------------------------

def stand_in(rect, inner: str, style: str = "") -> str:
    return r1.placeholder(rect, inner, style)


def back_button() -> str:
    return stand_in(BACK, "← Back to the story", "display:flex;align-items:center;font-size:13px;font-weight:600;color:#1F3A2E;")


def toggle(tier: str) -> str:
    def half(label: str, on: bool) -> str:
        colours = "background:#1E3A2F;color:#FFFDF8;" if on else "color:#1E3A2F;"
        return (f"<div style='flex:1;display:flex;align-items:center;justify-content:center;font-size:14px;"
                f"font-weight:600;border-radius:18px;{colours}'>{label}</div>")
    return stand_in(PROFILE["toggle"], half("Official", tier == "Official") + half("All data", tier == "All data"),
                    "display:flex;overflow:hidden;border:1px solid #1E3A2F;border-radius:18px;background:#FFFDF8;")


def picker(city: str) -> str:
    """Stand-in for the button slicer on HighlightCity[city]: 11 pills in city order, the chosen one filled."""
    pills = "".join(
        f"<div style='flex:1;display:flex;align-items:center;justify-content:center;font-size:13px;font-weight:600;"
        f"border-radius:18px;{'background:#1E3A2F;color:#FFFDF8;' if name == city else 'color:#1E3A2F;border:1px solid #D9CFBC;background:#FFFDF8;'}'>"
        f"{name}</div>" for name in COUNTRIES)
    return stand_in(PROFILE["picker"], pills, "display:flex;gap:8px;")


def profile_values(result: dict, tier: str, city: str) -> dict:
    view = ch.v11_profile(result["inputs"], result, tier, city)
    return {"Profile city": city, "Profile country": COUNTRIES[city], "All data selected": tier == "All data",
            "Profile: sentence": view["sentence"], "Profile: kg value": view["kg_value"], "Profile: kg note": view["kg_note"],
            "Profile: years value": view["years_value"], "Profile: years note": view["years_note"],
            "Profile: 12-month value": view["change_value"], "Profile: 12-month note": view["change_note"],
            "Profile: rank value": view["rank_value"], "Profile: rank note": view["rank_note"],
            "Profile: chart note": view["chart_note"], "Profile: chart how to read": view["chart_how_to_read"],
            "Profile: price source": view["price_source"], "Profile: wage source": view["wage_source"],
            "Profile: confidence": view["confidence"], "Profile: is estimate": int(view["estimate"]),
            "Profile: 12-month is estimate": int(view["change_estimate"])}


def profile_blocks(bodies: dict, result: dict, tier: str, city: str) -> dict:
    run = Evaluator(bodies, profile_values(result, tier, city)).measure
    return {"page header": (PAGE_HEADER, run("HTML page city profile")), "header": (PROFILE["header"], run("HTML profile header")),
            "showing": (PROFILE["showing"], run("HTML profile showing")), "numbers": (PROFILE["numbers"], run("HTML profile numbers")),
            "chart note": (PROFILE["chart note"], run("HTML profile chart note")),
            "sources": (PROFILE["sources"], run("HTML profile sources"))}


def a5_sources(bodies: dict) -> str:
    """[HTML A5 sources]: its table rows come from CONCATENATEX over Sources, which the evaluator cannot run, so they
    are built here from sources.csv with the measure's own styles and order; the rest is the measure's text."""
    import pandas as pd
    body = bodies["HTML A5 sources"]
    styles_text = body[:body.index("VAR OfficialPublishers")]
    style = {name: Evaluator(bodies, {}).run(styles_text + f"RETURN {name}") for name in ("CellStyle", "GroupStyle")}
    table = pd.read_csv(rh.r0.ROOT_DIR / "data" / "processed" / "sources.csv")
    official = set(table.loc[table["tier"] == "official", "publisher"])
    shown = table[(table["tier"] == "official") | ~table["publisher"].isin(official)]
    shown = shown.sort_values(["tier", "sort_order"], ascending=[False, True])
    first_all_data = shown.loc[shown["tier"] == "all_data", "sort_order"].min()
    amp = lambda text: str(text).replace("&", "&amp;")
    cell = style["CellStyle"]
    rows = ""
    for row in shown.itertuples():
        if row.tier == "all_data" and row.sort_order == first_all_data:
            rows += f"<tr><td colspan='4' style='{style['GroupStyle']}'>ALL DATA (ESTIMATES, CITED FIGURES)</td></tr>"
        rows += (f"<tr><td style='{cell}width:30%;'><a href='{amp(row.publisher_url)}' target='_blank' "
                 f"style='color:#1F3A2E;font-weight:600;text-decoration:none;'>{amp(row.publisher)}</a></td>"
                 f"<td style='{cell}width:27%;'>{row.used_for}</td>"
                 f"<td style='{cell}width:21%;color:#5E6B62;'>{row.cities}</td>"
                 f"<td style='{cell}width:22%;'><a href='{amp(row.terms_url)}' target='_blank' style='color:#5E6B62;'>"
                 f"{row.reuse_short}</a></td></tr>")
    text = styles_text + "VAR SourceRows = [A5 rows]\nRETURN" + body[body.index("RETURN") + len("RETURN"):]
    return Evaluator(bodies, {"A5 rows": rows}).run(text)


def html_parts(blocks: dict) -> str:
    return "".join(frame(name, rect, fragment) for name, (rect, fragment) in blocks.items())


def page_doc(parts: str, height: int, script: str = "") -> str:
    return ("<!DOCTYPE html><html><head><meta charset='utf-8'><style>html,body{margin:0;padding:0;}</style></head>"
            f"<body>{script}<div style='position:relative;width:{WIDTH}px;height:{height}px;background:#F5F1E8;"
            f"overflow:hidden;'>{parts}</div></body></html>")


def main() -> int:
    bodies = measure_bodies()
    result = ch.v11_recompute(None)
    failed = []

    # Every capital in both tiers: no block may be taller than its visual, no one-line text cut.
    for tier in ch.V11_TIERS:
        for city in COUNTRIES:
            blocks = profile_blocks(bodies, result, tier, city)
            failed += [f"profile {tier} · {city} | {line}"
                       for line in overflows(page_doc(html_parts(blocks), PROFILE_HEIGHT, r1.STRICT_CHECK), (WIDTH, PROFILE_HEIGHT))]
    print(f"City profile in {2 * len(COUNTRIES)} tier and capital views: " + ("no text cut" if not failed else f"{len(failed)} problem(s)"))

    static = {"how we calculate": (CALCULATE_HEIGHT, [(PAGE_HEADER, "HTML page how we calculate"),
                                                      (CALCULATE_CONTENT, "HTML page how we calculate content")]),
              "about": (ABOUT_HEIGHT, [(PAGE_HEADER, "HTML page about"), (ABOUT_CONTENT, "HTML page about content")])}
    static_parts = {}
    for slug, (height, items) in static.items():
        run = Evaluator(bodies, {}).measure
        blocks = {f"{slug} {n}": (rect, run(name)) for n, (rect, name) in enumerate(items)}
        found = overflows(page_doc(html_parts(blocks), height, r1.STRICT_CHECK), (WIDTH, height))
        print(f"{slug}: " + ("no text cut" if not found else f"{len(found)} problem(s)"))
        failed += [f"{slug} | {line}" for line in found]
        static_parts[slug] = html_parts(blocks)

    run = Evaluator(bodies, {}).measure
    sources_blocks = {"sources page header": (SOURCES["page header"], run("HTML page sources")),
                      "a5 sources": (SOURCES["sources"], a5_sources(bodies)),
                      "a5 how to read": (SOURCES["how to read"], run("HTML A5 how to read")),
                      "a5 footer": (SOURCES["footer"], run("HTML footer A5"))}
    found = overflows(page_doc(html_parts(sources_blocks), SOURCES_HEIGHT, r1.STRICT_CHECK), (WIDTH, SOURCES_HEIGHT))
    print("sources and licences: " + ("no text cut" if not found else f"{len(found)} problem(s)"))
    failed += [f"sources | {line}" for line in found]
    sources_parts = (stand_in(SOURCES["back"], "← Back to the story",
                              "display:flex;align-items:center;font-size:13px;font-weight:600;color:#1F3A2E;")
                     + html_parts(sources_blocks))

    views = [("city_profile_skopje", "Official", "Skopje"), ("city_profile_belgrade", "Official", "Belgrade"),
             ("city_profile_tirana_all-data", "All data", "Tirana")]
    profile_parts = {}
    for slug, tier, city in views:
        page = ch.v11_page1(result["inputs"], result, tier, "All capitals", city)
        chart = rh.vega(PROFILE["chart"], r1.SPEC, r1.chart_rows(page, tier))
        profile_parts[slug] = (back_button() + toggle(tier) + picker(city)
                               + html_parts(profile_blocks(bodies, result, tier, city)) + chart)
    fit = rh.deneb_fit()
    print("Chart: " + ("inside its visual" if not fit else f"{len(fit)} problem(s)"))
    failed += fit
    if failed:
        sys.exit("Render failed:\n  " + "\n  ".join(failed))

    for slug, parts in profile_parts.items():
        rh.r0.screenshot(page_doc(parts, PROFILE_HEIGHT), HERE / f"{slug}.png", (WIDTH, PROFILE_HEIGHT))
    rh.r0.screenshot(page_doc(back_button() + static_parts["how we calculate"], CALCULATE_HEIGHT),
                     HERE / "how_we_calculate.png", (WIDTH, CALCULATE_HEIGHT))
    rh.r0.screenshot(page_doc(back_button() + static_parts["about"], ABOUT_HEIGHT), HERE / "about.png", (WIDTH, ABOUT_HEIGHT))
    rh.r0.screenshot(page_doc(sources_parts, SOURCES_HEIGHT), HERE / "sources.png", (WIDTH, SOURCES_HEIGHT))
    return 0


if __name__ == "__main__":
    sys.exit(main())
