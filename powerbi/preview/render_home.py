"""Render previews of Home, the long story page (1440 wide, powerbi/home.md), in headless Chrome.

Writes:
  home_desktop.png          the whole page at 1440 x 6690, Official data for all capitals, no capital highlighted;
  home_questions_all-data.png  the questions section (y 810 to 1510) with the toggle on All data;
  home_desktop_buttons.png  the same, with the invisible buttons outlined in red dashes;
  home_section1_skopje.png  section 1 with Skopje highlighted (a click on its bar in the ranked list);
  home_section1_all-data_eu.png  section 1 with the toggle on All data and the group on EU;
  home_section2_all-data.png  section 2 with All data (hollow gap fills, second-source diamonds);
  home_section3_all-data.png  section 3 (years of salary) with All data;
  home_section4_eu.png      section 4 (prices since 2010 vs wages) for the EU group;
  home_section5_all-data.png  section 5 (the last 12 months) with All data (hollow estimate bars);
  home_phone.png            what a phone shows: Publish to web has no mobile layout, so with Fit to width the page is
                            scaled to the phone's width (390 px here) and scrolls.

The HTML blocks are rebuilt in Python with the same markup as their DAX measures (render_page0.py, render_page1.py
and below) and filled with the values qa/check_headlines.py recomputes independently from data/processed. Each sits
in the HTML Content visual's own wrapper; the render fails, writing no image, if any element is taller than its box
or a one-line text is cut with an ellipsis. Native visuals (slicers, the ranked bar chart, the map image) are drawn as
stand-ins with the same values.

Usage: python powerbi/preview/render_home.py
"""

from __future__ import annotations

import html
import re
import json
import subprocess
import sys
import tempfile
from datetime import date
from pathlib import Path

import render_page0 as r0
import render_page1 as r1
from render_page0 import ASSETS, HERE, RESET, ROOT, STYLE, ch, check_styles, data_uri, frame, overflows

WIDTH, HEIGHT = 1440, 6690
PHONE_WIDTH = 390
SECTION_1 = 1450
SECTION_HEIGHT = 810
SECTION_2 = SECTION_1 + SECTION_HEIGHT
FOOTER_TOP = SECTION_1 + SECTION_HEIGHT * 6

# Positions (x, y, width, height), as in powerbi/home.md.
FIRST_SCREEN = {"brand": (56, 24, 360, 32), "top links": (1150, 28, 182, 24), "intro": (56, 180, 760, 360),
                "strip": (56, 626, 1328, 176), "questions": (56, 860, 1328, 572)}
# The one Data tier toggle and Group filter of the story, over the questions block's top right.
Q_TOGGLE, Q_GROUP = (1012, 886, 200, 36), (1220, 882, 178, 36)
QUESTIONS_BAND = (810, 1510)  # the part of the page the questions mockups show
S = SECTION_1
SECTION = {"header": (56, S + 40, 1000, 80), "chart": (56, S + 136, 944, 520), "conclusion": (56, S + 664, 944, 88),
           "panel": (1040, S + 136, 344, 216), "list note": (1040, S + 664, 344, 88), "showing": (1040, S + 64, 344, 32)}
SHOWING, BAR_LIST = (1040, S + 64, 344, 32), (1040, S + 360, 344, 296)
T = SECTION_2
SECTION2 = {"header": (56, T + 40, 1000, 80), "chart": (56, T + 136, 944, 520), "conclusion": (56, T + 664, 944, 88),
            "panel": (1040, T + 136, 344, 216), "legend": (1040, T + 376, 344, 160), "showing": (1040, T + 64, 344, 32)}
FOOTER = (0, FOOTER_TOP + 30, WIDTH, 350)  # as built in Desktop
DUMBBELL = json.loads((r0.ROOT_DIR / "powerbi" / "deneb" / "dumbbell.json").read_text(encoding="utf-8"))
BUTTONS = {"Questions": (1150, 28, 72, 24), "Cities": (1226, 28, 44, 24),
           "Sources": (1274, 28, 58, 24), "Pick your city": (56, 480, 188, 52),
           "City profile": (700, FOOTER_TOP + 120, 78, 24), "Compare all capitals": (700, FOOTER_TOP + 148, 134, 24),
           "Questions & answers": (700, FOOTER_TOP + 176, 140, 24), "Sources and licences": (916, FOOTER_TOP + 121, 140, 24),
           "How we calculate": (916, FOOTER_TOP + 148, 124, 25), "About this project": (1134, FOOTER_TOP + 120, 129, 24)}


def strip(home: dict) -> str:
    first, column = "box-sizing:border-box;height:172px;padding-top:26px;", "box-sizing:border-box;height:172px;padding:26px 0 0 27px;background:linear-gradient(#EAE1D2,#EAE1D2) 0 24px/2px 108px no-repeat;"
    number = "height:49px;font-family:Segoe UI Variable Display,Segoe UI,system-ui,sans-serif;font-size:40px;font-weight:700;line-height:1.1;white-space:nowrap;letter-spacing:-0.3px;"
    line = "height:40px;overflow:hidden;font-size:15px;line-height:20px;color:#3E4B43;max-width:262px;"
    cue = "height:18px;margin-top:11px;font-size:13px;font-weight:600;line-height:18px;color:#7A857D;white-space:nowrap;"
    note = "height:16px;margin-top:8px;font-size:11px;line-height:16px;color:#7A857D;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;"
    colours = {1: "#A8864A", 2: "#1E3A2F", 3: "#3E6A8A"}
    cues = {1: "↓ Kilograms of gold", 2: "↓ Years of salary", 3: "↓ Last 12 months"}

    def col(n: int) -> str:
        return (f"<div style='{first if n == 1 else column}'><div style='{number}color:{colours[n]};'>{home[f'strip_number_{n}']}</div>"
                f"<div style='{line}'>{home[f'strip_line_{n}']}</div><div style='{cue}'>{cues[n]}</div>"
                f"<div style='{note}'>{home[f'strip_note_{n}'] or ''}</div></div>")

    return (STYLE + RESET + f"<div style='{ROOT}border-top:2px solid #EAE1D2;background:transparent;'>"
            "<div class='bh-up' style='animation-delay:.25s;display:grid;grid-template-columns:425px 452px 451px;'>"
            + col(1) + col(2) + col(3) + "</div></div>")


def questions(q: dict) -> str:
    item, number_row, number, tag = "box-sizing:border-box;height:187px;padding-top:18px;border-top:2px solid #ECE5D7;", "display:flex;justify-content:space-between;align-items:center;height:20px;line-height:20px;padding-right:16px;", "font-size:14px;font-weight:600;letter-spacing:0.3px;color:#A8864A;", "display:inline-block;height:20px;margin-left:12px;padding:0 10px;border-radius:10px;background:#F1E6CF;font-size:11px;font-weight:600;line-height:20px;color:#9A7B45;"
    cue, question, line_one = "font-size:13px;color:#5E6B62;", "height:30px;margin-top:11px;overflow:hidden;font-family:Segoe UI Variable Display,Segoe UI,system-ui,sans-serif;font-size:22px;font-weight:700;line-height:30px;color:#1E3A2F;white-space:nowrap;", "max-height:52px;margin-top:9px;overflow:hidden;font-size:16px;line-height:26px;color:#3E4B43;"
    opening, line_two = "font-weight:700;color:#1E3A2F;", "max-height:44px;max-width:390px;margin-top:1px;overflow:hidden;font-size:15px;line-height:22px;color:#4A574F;"

    def one(n: int, text: str) -> str:
        badge = f"<span style='{tag}'>{q[f'q{n}_tag']}</span>" if q.get(f"q{n}_tag") else ""
        lead = f"<span style='{opening}'>{q[f'q{n}_opening']}</span> " if q.get(f"q{n}_opening") else ""
        return (f"<div style='{item}'><div style='{number_row}'><span style='display:flex;align-items:center;'><span style='{number}'>Question {n}</span>{badge}</span>"
                f"<span style='{cue}'>↓ below</span></div><div style='{question}'>{text}</div>"
                f"<div style='{line_one}'>{lead}{q[f'q{n}_line1']}</div><div style='{line_two}'>{q.get(f'q{n}_line2') or ''}</div></div>")

    items = "".join(one(n, text) for n, (_, text) in enumerate(r0.frame_questions()[1:7], start=1))
    return (STYLE + RESET + f"<div style='{ROOT}background:transparent;'>"
            "<div style='display:flex;justify-content:space-between;height:110px;'><div>"
            "<div style='height:18px;margin-top:4px;font-size:14px;font-weight:600;line-height:18px;letter-spacing:2.8px;color:#A8864A;'>SIX QUESTIONS, ANSWERED WITH DATA</div>"
            "<div style='height:52px;margin-top:5px;font-family:Segoe UI Variable Display,Segoe UI,system-ui,sans-serif;font-size:40px;font-weight:700;line-height:48px;letter-spacing:-0.5px;color:#1E3A2F;'>Start with a question</div></div>"
            f"<div style='box-sizing:border-box;width:372px;padding-top:73px;'><div style='width:372px;font-size:12px;line-height:17px;color:#5E6B62;'>All data adds unofficial estimates for {q['estimate_cities']}"
            " (marked \u201cestimate\u201d).</div></div></div>"
            f"<div class='bh-up' style='display:grid;grid-template-columns:repeat(3,1fr);column-gap:32px;row-gap:53px;margin-top:29px;'>{items}</div></div>")


def section_showing(q: dict) -> str:
    return RESET + f"<div style='{ROOT}display:flex;align-items:center;justify-content:flex-end;font-size:13px;line-height:1.2;color:#5E6B62;background:transparent;'><div style='min-width:0;text-align:right;white-space:normal;'>{q['showing']}</div></div>"


def footer_url(name: str) -> str:
    """The URL in measures.dax's [Footer: <name>] measure (a plain text literal; empty leaves the link out)."""
    text = (r0.ROOT_DIR / "powerbi" / "dax" / "measures.dax").read_text(encoding="utf-8")
    match = re.search(rf"MEASURE _Measures\[Footer: {re.escape(name)}\] =\n(?:\s*//[^\n]*\n)*\s*\"([^\"]*)\"", text)
    if match is None:
        raise SystemExit(f"measures.dax: [Footer: {name}] is not a text literal")
    return match[1]


def footer(gold_date, post_url: str | None = None, linkedin_url: str | None = None) -> str:
    post_url = footer_url("first post URL") if post_url is None else post_url
    linkedin_url = footer_url("LinkedIn URL") if linkedin_url is None else linkedin_url
    head = "height:16px;font-size:12px;font-weight:600;line-height:16px;letter-spacing:2px;color:#C9A96E;"
    link = ("display:block;height:28px;font-size:14px;line-height:28px;color:#F5F1E8;text-decoration:none;"
            "white-space:nowrap;")
    column = "position:absolute;top:56px;width:200px;"
    post = f"<a href='{post_url}' target='_blank' style='{link}'>The first post (Dec 2025) ↗</a>" if post_url else ""
    linkedin = f"<a href='{linkedin_url}' target='_blank' style='{link}'>2DATAiL on LinkedIn ↗</a>" if linkedin_url else ""
    return (RESET + f"<div style='{ROOT}position:relative;background:#1F3A2E;color:#F5F1E8;'>"
            "<div style='position:absolute;left:56px;top:56px;width:460px;'>"
            "<div style='display:flex;align-items:center;height:32px;'>"
            "<svg xmlns='http://www.w3.org/2000/svg' viewBox='218 112 322 376' width='24' height='28' "
            "style='display:block;flex:none;'>"
            "<path d='M228,122 H468 Q530,122 530,184 V270 H300 V318 H228 V262 Q228,222 268,222 H470 V170 H228 Z' fill='#F5F1E8'/>"
            "<path d='M228,318 H470 Q530,318 530,378 V418 Q530,478 470,478 H320 V430 H470 V366 H300 V478 H228 Z' fill='#C9A96E'/>"
            "<rect x='372' y='222' width='12' height='48' fill='#1F3A2E'/></svg>"
            "<div style='flex:none;margin-left:10px;font-size:18px;font-weight:700;line-height:24px;letter-spacing:0.3px;"
            "white-space:nowrap;'><span style='color:#F5F1E8;'>2DATA</span><span style='color:#C9A96E;'>iL</span></div></div>"
            "<div style='height:63px;margin-top:16px;overflow:hidden;font-size:14px;line-height:1.5;color:#C8CFC6;'>What a 70 m² "
            "apartment really costs in 11 Balkan capitals, in gold, euros and years of salary. Updated every week.</div>"
            "<div style='display:inline-flex;align-items:center;box-sizing:border-box;height:26px;margin-top:20px;"
            "padding:0 12px 0 10px;border:1px solid rgba(245,241,232,0.35);border-radius:13px;font-size:12px;"
            "line-height:16px;white-space:nowrap;'><span style='width:7px;height:7px;border-radius:50%;background:#6FCF97;"
            f"margin-right:7px;flex:none;'></span>Data as of {gold_date.day} {gold_date:%b %Y}</div></div>"
            f"<div style='{column}left:704px;'><div style='{head}'>EXPLORE</div><div style='margin-top:16px;'>"
            f"<span style='{link}'>City profile</span><span style='{link}'>Compare all capitals</span>"
            f"<span style='{link}'>Questions &amp; answers</span></div></div>"
            f"<div style='{column}left:924px;'><div style='{head}'>ABOUT THE DATA</div><div style='margin-top:16px;'>"
            f"<span style='{link}'>Sources and licences</span><span style='{link}'>How we calculate</span>"
            f"<a href='https://github.com/aleksandar-anastasov/balkan-gold/blob/main/docs/methodology.md' target='_blank' style='{link}'>Full methodology ↗</a></div></div>"
            f"<div style='{column}left:1144px;'><div style='{head}'>PROJECT</div><div style='margin-top:16px;'>"
            f"<span style='{link}'>About this project</span>"
            f"<a href='https://github.com/aleksandar-anastasov/balkan-gold' target='_blank' style='{link}'>Code and data on GitHub ↗</a>"
            f"{post}{linkedin}</div></div>"
            "<div style='position:absolute;left:56px;right:56px;top:300px;box-sizing:border-box;height:50px;padding-top:16px;"
            "border-top:1px solid rgba(245,241,232,0.2);font-size:12px;line-height:1.5;color:#AEB8AE;white-space:nowrap;'>"
            f"© {date.today().year} 2DATAiL · Non-commercial project · All values in EUR · Gold: National Bank of Romania, "
            "converted to € per kg</div></div>")


def slicers(tier: str, group: str) -> str:
    """The one Data tier toggle and Group filter (native slicers), as styled in home.md."""
    def half(label: str, on: bool) -> str:
        colours = "background:#1E3A2F;color:#FFFDF8;" if on else "color:#1E3A2F;"
        return (f"<div style='flex:1;display:flex;align-items:center;justify-content:center;font-size:14px;"
                f"font-weight:600;border-radius:18px;{colours}'>{label}</div>")
    toggle = r1.placeholder(Q_TOGGLE, half("Official", tier == "Official") + half("All data", tier == "All data"),
                            "display:flex;overflow:hidden;border:1px solid #1E3A2F;border-radius:18px;background:#FFFDF8;")
    dropdown = ("display:flex;align-items:center;justify-content:space-between;padding:0 18px;font-size:14px;"
                "color:#1E3A2F;background:#FFFDF8;border:1px solid #E6DDCB;border-radius:18px;")
    return toggle + r1.placeholder(Q_GROUP, f"<span>{group}</span><span style='color:#5E6B62'>▾</span>", dropdown)


def bar_list(result: dict, tier: str, group: str, city: str | None) -> str:
    """Stand-in for the native bar chart (HighlightCity[city], P1 list: price in gold), sorted ascending; a selected
    bar keeps its colour and the others fade, as Power BI draws a selection."""
    members = set(result["inputs"]["groups"].loc[result["inputs"]["groups"]["group"] == group, "city"])
    rows = sorted(((v["price_in_gold"], name) for name, v in result["cities"][tier].items()
                   if name in members and v.get("price_in_gold") is not None))
    x, y, w, h = BAR_LIST
    step = min(30, h // max(len(rows), 1))
    bars = []
    for i, (value, name) in enumerate(rows):
        opacity = 1 if city in (None, name) else .35
        bars.append(f"<div style='position:absolute;left:0;top:{i * step}px;width:{w}px;height:{step}px;display:flex;"
                    f"align-items:center;opacity:{opacity};'><div style='width:84px;font-size:12px;color:#1E2B24;'>{name}</div>"
                    f"<div style='height:16px;width:{value / 100 * (w - 130):.0f}px;background:#B08D57;'></div>"
                    f"<div style='margin-left:6px;font-size:12px;color:#1E2B24;'>{ch.dax_round(value):.0f}</div></div>")
    return r1.placeholder(BAR_LIST, "".join(bars), "font-family:Segoe UI,sans-serif;")


def section2_panel(view: dict, tier: str, group: str) -> str:
    eyebrow = ("height:16px;font-size:12px;font-weight:600;line-height:16px;letter-spacing:2px;color:#B08D57;"
               "white-space:nowrap;overflow:hidden;")
    tier_phrase = "OFFICIAL DATA" if tier == "Official" else "ALL DATA"
    number = ("–" if view["base_median"] is None else
              f"{ch.dax_round(view['base_median'], 1):.1f} → {ch.dax_round(view['latest_median'], 1):.1f} kg")
    count = "–" if not view["ranked"] else f"{view['fewer']} of {view['ranked']}"
    return (RESET + f"<div style='{ROOT}padding-top:4px;background:transparent;'>"
            f"<div style='{eyebrow}'>{group.upper()} · {tier_phrase}</div>"
            "<div style='height:49px;margin-top:8px;font-family:Segoe UI Variable Display,Segoe UI,system-ui,sans-serif;"
            "font-size:40px;font-weight:600;line-height:1.1;letter-spacing:-0.3px;white-space:nowrap;color:#A8864A;'>"
            f"{number}</div>"
            "<div style='height:41px;margin-top:4px;overflow:hidden;font-size:14px;line-height:1.45;color:#3E4B43;'>"
            "median kg of gold for 70 m², each capital\u2019s first year with a € level → now.</div>"
            "<div style='height:0;border-top:1px solid #D9CFBC;margin:14px 0;'></div>"
            "<div style='height:28px;font-size:14px;line-height:28px;color:#3E4B43;white-space:nowrap;overflow:hidden;'>"
            "<span style='font-family:Segoe UI Variable Display,Segoe UI,system-ui,sans-serif;font-size:20px;font-weight:600;"
            f"line-height:1;color:#1F3A2E;'>{count}</span>&nbsp; need fewer kilograms than then</div></div>")


def section2_legend(tier: str) -> str:
    row = "display:flex;align-items:center;height:26px;font-size:12px;line-height:1.45;color:#3E4B43;white-space:nowrap;"
    mark = ("<svg xmlns='http://www.w3.org/2000/svg' width='22' height='14' viewBox='0 0 22 14' "
            "style='flex:none;width:22px;height:14px;margin-right:8px;'>")
    all_data = ("" if tier == "Official" else
                f"<div style='{row}'>{mark}<circle cx='11' cy='7' r='5' fill='#FFFDF8' stroke='#B08D57' stroke-width='2'/></svg>"
                "latest, estimate (All data)</div>"
                f"<div style='{row}'>{mark}<path d='M11 1 L17 7 L11 13 L5 7 Z' fill='none' stroke='#5E6B62' stroke-width='1.5'/>"
                "</svg>second source, for comparison only</div>")
    return (RESET + f"<div style='{ROOT}background:transparent;'>"
            "<div style='height:16px;margin-bottom:6px;font-size:12px;font-weight:600;line-height:16px;letter-spacing:2px;"
            "color:#B08D57;white-space:nowrap;'>READING THE DOTS</div>"
            f"<div style='{row}'>{mark}<circle cx='11' cy='7' r='5' fill='none' stroke='#5E6B62' stroke-width='2'/></svg>"
            "first year with a € level</div>"
            f"<div style='{row}'>{mark}<circle cx='11' cy='7' r='6' fill='#B08D57'/></svg>latest quarter, Official data</div>"
            + all_data +
            f"<div style='{row}'>{mark}<line x1='1' y1='7' x2='21' y2='7' stroke='#B08D57' stroke-width='3' "
            "stroke-opacity='0.5'/></svg>the change between them</div></div>")


def dumbbell(rect: tuple[int, int, int, int], view: dict, tier: str) -> str:
    """The Deneb dumbbell drawn with Vega-Lite on the rows Deneb receives (one per capital of the group)."""
    rows = [{"city": c, "In selected group": 1, "Dumbbell base": v["kg_base"], "Dumbbell latest": v["kg_latest"],
             "Dumbbell base year": v["level_base_year"], "Dumbbell latest period": v.get("level_latest_quarter"),
             "Dumbbell unit": "kg of gold", "Dumbbell change": v["kg_latest"] / v["kg_base"] - 1, "Source label": "",
             "€ level tier": v["level_tier"], "Dumbbell confidence": "", "Dumbbell second source": v.get("second_kg"),
             "Dumbbell second source label": v.get("second_label"), "Is highlight city": 0} for c, v in view["cities"].items()]
    rows += [{"city": c, "In selected group": 1, "Dumbbell unit": "kg of gold", "Dumbbell missing note": note}
             for c, note in view["missing"].items()]
    return vega(rect, DUMBBELL, rows)


def section_2(result: dict, tier: str, group: str) -> tuple[dict, str]:
    view = ch.v11_section2(result["inputs"], result, tier, group)
    eyebrow, question = r0.frame_questions()[2]
    blocks = {"header": r0.frame_header(eyebrow, question, view["answer"]), "panel": section2_panel(view, tier, group),
              "conclusion": r1.conclusion({"conclusion": view["conclusion"], "how_to_read": view["how_to_read"]}),
              "legend": section2_legend(tier),
              "showing": section_showing(ch.v11_questions(result["inputs"], result, tier, group))}
    extra = dumbbell(SECTION2["chart"], view, tier)
    return {f"s2 {name}": (SECTION2[name], fragment) for name, fragment in blocks.items()}, extra


DENEB = r0.ROOT_DIR / "powerbi" / "deneb"
EYEBROW = "height:16px;font-size:12px;font-weight:600;line-height:16px;letter-spacing:2px;color:#B08D57;white-space:nowrap;overflow:hidden;"
BIG = ("height:49px;margin-top:8px;font-family:Segoe UI Variable Display,Segoe UI,system-ui,sans-serif;font-size:40px;"
       "font-weight:600;line-height:1.1;letter-spacing:-0.3px;white-space:nowrap;")
SUBLINE = "height:41px;margin-top:4px;overflow:hidden;font-size:14px;line-height:1.45;color:#3E4B43;"
RULE = "<div style='height:0;border-top:1px solid #D9CFBC;margin:14px 0;'></div>"
ROW = "height:28px;font-size:14px;line-height:28px;color:#3E4B43;white-space:nowrap;overflow:hidden;"
NUMBER = "font-family:Segoe UI Variable Display,Segoe UI,system-ui,sans-serif;font-size:20px;font-weight:600;line-height:1;color:#1F3A2E;"
LEGEND_ROW = "display:flex;align-items:center;height:26px;font-size:12px;line-height:1.45;color:#3E4B43;white-space:nowrap;"
LEGEND_MARK = ("<svg xmlns='http://www.w3.org/2000/svg' width='22' height='14' viewBox='0 0 22 14' "
               "style='flex:none;width:22px;height:14px;margin-right:8px;'>")
LEGEND_TITLE = ("<div style='height:16px;margin-bottom:6px;font-size:12px;font-weight:600;line-height:16px;letter-spacing:2px;"
                "color:#B08D57;white-space:nowrap;'>{}</div>")


def section_rects(top: int, tall_panel: bool = False) -> dict:
    """The layout every section shares (home.md): header, showing, chart, panel and legend, conclusion."""
    rects = {"header": (56, top + 40, 1000, 80), "showing": (1040, top + 64, 344, 32), "chart": (56, top + 136, 944, 520),
             "panel": (1040, top + 136, 344, 216), "legend": (1040, top + 376, 344, 160), "conclusion": (56, top + 664, 944, 88)}
    if tall_panel:
        rects["panel"] = (1040, top + 136, 344, 400)
        del rects["legend"]
    return rects


def signed(value: float) -> str:
    return ch.signed_int(value) + "%"


# Every Deneb chart drawn for a preview, by its Vega document: (box width, box height, label). deneb_fit() checks
# that each one draws inside its visual, as Power BI shows a scrollbar for anything wider or taller.
CHARTS: dict[str, tuple[int, int, str]] = {}
# The drawing must stay this far inside the visual: Deneb's own container is smaller than the visual box. A chart with
# width "container" resizes to it; a fixed-width one (section 6, side-by-side panels) does not: drawn 921 px wide in a
# 944 px visual, it scrolled in Desktop (2026-12-22), so it must leave more than 23 px: 40 px, with room to spare.
DENEB_MARGIN = 8
DENEB_FIXED_MARGIN = 40
FIT_CHECK = ("<script>window.addEventListener('load',()=>setTimeout(()=>{{const out=[];const svg=document.querySelector('#v svg');"
             "if(!svg){{out.push('no chart drawn');}}else{{const box=svg.getBoundingClientRect();"
             "if(box.width>{w}||box.height>{h})out.push('chart '+Math.ceil(box.width)+' x '+Math.ceil(box.height)"
             "+' > {w} x {h}');}}const pre=document.createElement('pre');pre.id='overflow-result';"
             "pre.textContent=JSON.stringify(out);document.body.appendChild(pre);}},2500));</script>")


def vega_doc(spec: dict, rows: list[dict], check: str = "") -> str:
    """The page Deneb draws: the spec on the rows it receives, Vega-Lite 5, SVG."""
    spec = dict(spec, data={"values": rows})
    return ("<!DOCTYPE html><html><head><meta charset='utf-8'>"
            "<script src='https://cdn.jsdelivr.net/npm/vega@5'></script>"
            "<script src='https://cdn.jsdelivr.net/npm/vega-lite@5'></script>"
            "<script src='https://cdn.jsdelivr.net/npm/vega-embed@6'></script>"
            "<style>html,body{margin:0;height:100%;background:transparent}#v{width:100%;height:100%}</style></head>"
            f"<body><div id='v'></div><script>vegaEmbed('#v', {json.dumps(spec)}, {{actions:false, renderer:'svg'}});"
            f"</script>{check}</body></html>")


def deneb_fit() -> list[str]:
    """Each Deneb chart drawn so far, alone at its visual's size: the drawing must fit inside it (DENEB_MARGIN)."""
    problems = []
    for key, (w, h, label) in CHARTS.items():
        spec, rows = json.loads(key)
        margin = DENEB_MARGIN if spec.get("width") == "container" else DENEB_FIXED_MARGIN
        doc = vega_doc(spec, rows, FIT_CHECK.format(w=w - margin, h=h - margin))
        problems += [f"{label} | {line}" for line in overflows(doc, (w, h))]
    return problems


def vega(rect: tuple[int, int, int, int], spec: dict, rows: list[dict]) -> str:
    """A Deneb visual drawn with Vega-Lite on the rows Deneb receives."""
    x, y, w, h = rect
    doc = vega_doc(spec, rows)
    CHARTS.setdefault(json.dumps([spec, rows], sort_keys=True, default=str), (w, h, spec.get("description", "")[:40]))
    return (f"<iframe style='position:absolute;left:{x}px;top:{y}px;width:{w}px;height:{h}px;border:0;' "
            f"allowtransparency='true' srcdoc=\"{html.escape(doc, quote=True)}\"></iframe>")


def showing_html(text: str) -> str:
    return RESET + f"<div style='{ROOT}display:flex;align-items:center;justify-content:flex-end;font-size:13px;line-height:1.2;color:#5E6B62;background:transparent;'><div style='min-width:0;text-align:right;white-space:normal;'>{text}</div></div>"


def section_3(result: dict, tier: str, group: str) -> tuple[dict, str]:
    view = ch.v11_section3(result["inputs"], result, tier, group)
    eyebrow, question = r0.frame_questions()[3]
    tier_phrase = "OFFICIAL DATA" if tier == "Official" else "ALL DATA"
    base = view["base_median"]
    big = "–" if base is None else f"{ch.dax_round(base, 1):.1f} → {ch.dax_round(view['latest_median'], 1):.1f}"
    minimum = ("–" if view["min_base"] is None else
               f"{ch.dax_round(view['min_base'], 1):.1f} → {ch.dax_round(view['min_latest'], 1):.1f}")
    count = "–" if not view["ranked"] else f"{view['fewer']} of {view['ranked']}"
    panel = (RESET + f"<div style='{ROOT}padding-top:4px;background:transparent;'>"
             f"<div style='{EYEBROW}'>{group.upper()} · {tier_phrase}</div>"
             f"<div style='{BIG}color:#3E6A8A;'>{big}</div>"
             f"<div style='{SUBLINE}'>median years of average net pay for 70 m², first year with a € level and a wage → now.</div>"
             f"{RULE}<div style='{ROW}'><span style='{NUMBER}'>{count}</span>&nbsp; need fewer years than then</div>"
             f"<div style='{ROW}margin-top:8px;'><span style='{NUMBER}'>{minimum}</span>&nbsp; at the minimum wage (median)</div></div>")
    all_data = ("" if tier == "Official" else
                f"<div style='{LEGEND_ROW}'>{LEGEND_MARK}<circle cx='11' cy='7' r='5' fill='#FFFDF8' stroke='#3D6A8A' stroke-width='2'/></svg>now, estimate (All data)</div>"
                f"<div style='{LEGEND_ROW}'>{LEGEND_MARK}<path d='M11 1 L17 7 L11 13 L5 7 Z' fill='none' stroke='#5E6B62' stroke-width='1.5'/></svg>second source, for comparison only</div>")
    legend = (RESET + f"<div style='{ROOT}background:transparent;'>" + LEGEND_TITLE.format("READING THE DOTS")
              + f"<div style='{LEGEND_ROW}'>{LEGEND_MARK}<circle cx='11' cy='7' r='5' fill='none' stroke='#5E6B62' stroke-width='2'/></svg>first year with a € level and a wage</div>"
              f"<div style='{LEGEND_ROW}'>{LEGEND_MARK}<circle cx='11' cy='7' r='6' fill='#3D6A8A'/></svg>now, Official data</div>"
              + all_data
              + f"<div style='{LEGEND_ROW}'>{LEGEND_MARK}<line x1='1' y1='7' x2='21' y2='7' stroke='#3D6A8A' stroke-width='3' stroke-opacity='0.5'/></svg>the change between them</div></div>")
    rects = section_rects(SECTION_1 + SECTION_HEIGHT * 2)
    blocks = {"header": r0.frame_header(eyebrow, question, view["answer"]), "showing": showing_html(f"Showing: {'Official data' if tier == 'Official' else 'All data'} · {group}"),
              "panel": panel, "legend": legend, "conclusion": r1.conclusion(view)}
    rows = []
    for c, v in view["cities"].items():
        second = v.get("second_kg")
        rows.append({"city": c, "In selected group": 1, "Dumbbell base": v["years_avg_base"], "Dumbbell latest": v["years_avg_latest"],
                     "Dumbbell base year": v.get("avg_base_year"), "Dumbbell unit": "years of average net pay",
                     "Dumbbell change": v["years_avg_latest"] / v["years_avg_base"] - 1, "€ level tier": v["level_tier"],
                     "Dumbbell second source": None if second is None else second / v["kg_latest"] * v["years_avg_latest"],
                     "Dumbbell second source label": v.get("second_label"), "Is highlight city": 0})
    rows += [{"city": c, "In selected group": 1, "Dumbbell unit": "years of average net pay", "Dumbbell missing note": note}
             for c, note in view["missing"].items()]
    spec = json.loads((DENEB / "dumbbell-years.json").read_text(encoding="utf-8"))
    return {f"s3 {k}": (rects[k], v) for k, v in blocks.items()}, vega(rects["chart"], spec, rows)


def section_4(result: dict, tier: str, group: str) -> tuple[dict, str]:
    view = ch.v11_section4(result["inputs"], result, tier, group)
    eyebrow, question = r0.frame_questions()[4]
    a, w, c = view["apartments_median"], view["wages_median"], view["prices_median"]
    big = ("–" if a is None else
           f"<span style='color:#1F3A2E;'>{signed(ch.dax_round(a) - 100)}</span><span style='font-size:20px;color:#5E6B62;'> vs </span>"
           f"<span style='color:#3E6A8A;'>{signed(ch.dax_round(w) - 100)}</span>")
    panel = (RESET + f"<div style='{ROOT}padding-top:4px;background:transparent;'>"
             f"<div style='{EYEBROW}'>{group.upper()} · OFFICIAL DATA</div><div style='{BIG}'>{big}</div>"
             f"<div style='{SUBLINE}'>median rise since the base year: apartment prices in euros vs net wages.</div>{RULE}"
             f"<div style='{ROW}'><span style='font-family:Segoe UI Variable Display,Segoe UI,system-ui,sans-serif;font-size:20px;font-weight:600;line-height:1;color:#5E6B62;'>"
             f"{'–' if c is None else signed(ch.dax_round(c) - 100)}</span>&nbsp; consumer prices over the same years</div></div>")
    legend = (RESET + f"<div style='{ROOT}background:transparent;'>" + LEGEND_TITLE.format("READING THE DOTS")
              + f"<div style='{LEGEND_ROW}'>{LEGEND_MARK}<circle cx='11' cy='7' r='6' fill='#1F3A2E'/></svg>apartment prices, in euros</div>"
              + ("" if tier == "Official" else
                 f"<div style='{LEGEND_ROW}'>{LEGEND_MARK}<circle cx='11' cy='7' r='5' fill='#FFFDF8' stroke='#1F3A2E' stroke-width='2'/></svg>apartment prices, estimate (All data)</div>")
              + f"<div style='{LEGEND_ROW}'>{LEGEND_MARK}<circle cx='11' cy='7' r='6' fill='#3D6A8A'/></svg>net wages</div>"
              f"<div style='{LEGEND_ROW}'>{LEGEND_MARK}<line x1='11' y1='1' x2='11' y2='13' stroke='#5E6B62' stroke-width='2'/></svg>consumer prices</div>"
              f"<div style='{LEGEND_ROW}'>{LEGEND_MARK}<line x1='1' y1='7' x2='21' y2='7' stroke='#8C9A90' stroke-width='3' stroke-opacity='0.5'/></svg>the gap between apartments and wages</div></div>")
    rects = section_rects(SECTION_1 + SECTION_HEIGHT * 3)
    blocks = {"header": r0.frame_header(eyebrow, question, view["answer"]), "showing": showing_html(f"Showing: {'Official data' if tier == 'Official' else 'All data'} · {group}"),
              "panel": panel, "legend": legend, "conclusion": r1.conclusion(view)}
    rows = [{"city": c, "In selected group": 1, "S4: city label": v["label"], "S4: apartments change": v["apartments"],
             "S4: wages change": v["wages"], "S4: consumer prices change": v["prices"], "S4: is estimate": v["estimate"]}
            for c, v in view["cities"].items()]
    rows += [{"city": c, "In selected group": 1, "S4: city label": c, "S4: missing note": note} for c, note in view["missing"].items()]
    spec = json.loads((DENEB / "dots-since-base.json").read_text(encoding="utf-8"))
    return {f"s4 {k}": (rects[k], v) for k, v in blocks.items()}, vega(rects["chart"], spec, rows)


def section_5(result: dict, tier: str, group: str) -> tuple[dict, str]:
    view = ch.v11_section5(result["inputs"], result, tier, group)
    eyebrow, question = r0.frame_questions()[5]
    tier_phrase = "OFFICIAL DATA" if tier == "Official" else "ALL DATA"
    eur, gold, price = view["eur"], view["gold"], view["gold_price"]
    big = ("–" if eur is None else
           f"<span style='color:#1F3A2E;'>{signed(ch.dax_round(eur * 100))}</span><span style='font-size:20px;color:#5E6B62;'> € · </span>"
           f"<span style='color:#A8864A;'>{signed(ch.dax_round(gold * 100))}</span><span style='font-size:20px;color:#5E6B62;'> gold</span>")
    count = view["count"]
    panel = (RESET + f"<div style='{ROOT}padding-top:4px;background:transparent;'>"
             f"<div style='{EYEBROW}'>{group.upper()} · {tier_phrase}</div><div style='{BIG}'>{big}</div>"
             f"<div style='{SUBLINE}'>median change of the apartment price, {view['window_label'] or ''}.</div>{RULE}"
             f"<div style='{ROW}'><span style='{NUMBER}color:#A8864A;'>"
             f"{'–' if price is None else 'about ' + signed(ch.dax_round(price * 100 / 5) * 5)}</span>&nbsp; gold itself, in euros</div>"
             f"<div style='{ROW}margin-top:8px;'><span style='{NUMBER}'>{count}</span>&nbsp; {'capital' if count == 1 else 'capitals'} with a 12-month change</div></div>")
    estimate = ("" if tier == "Official" else
                f"<div style='{LEGEND_ROW}'>{LEGEND_MARK}<rect x='1.5' y='3.5' width='19' height='7' fill='#FFFDF8' stroke='#1F3A2E' stroke-width='1.5'/></svg>estimate (All data), own latest period</div>")
    legend = (RESET + f"<div style='{ROOT}background:transparent;'>" + LEGEND_TITLE.format("READING THE BARS")
              + f"<div style='{LEGEND_ROW}'>{LEGEND_MARK}<rect x='1' y='3' width='20' height='8' fill='#1F3A2E'/></svg>apartment price, in euros</div>"
              f"<div style='{LEGEND_ROW}'>{LEGEND_MARK}<rect x='1' y='3' width='20' height='8' fill='#B08D57'/></svg>the same price, in gold</div>"
              + estimate
              + f"<div style='{LEGEND_ROW}'>{LEGEND_MARK}<line x1='11' y1='1' x2='11' y2='13' stroke='#5E6B62' stroke-width='1.5'/></svg>0 = no change; left of it, cheaper</div></div>")
    rects = section_rects(SECTION_1 + SECTION_HEIGHT * 4)
    blocks = {"header": r0.frame_header(eyebrow, question, view["answer"]),
              "showing": showing_html(f"Showing: {'Official data' if tier == 'Official' else 'All data'} · {group}"),
              "panel": panel, "legend": legend, "conclusion": r1.conclusion({**view, "conclusion": view["conclusion"] or ""})}
    rows = [{"city": c, "In selected group": 1, "S5: € change": v["eur"], "S5: gold change": v["gold"],
             "S5: is estimate": int(v["estimate"]), "€ level tier": "All data" if v["estimate"] else "Official"}
            for c, v in view["cities"].items()]
    rows += [{"city": c, "In selected group": 1, "S5: missing note": note} for c, note in view["missing"].items()]
    spec = json.loads((DENEB / "diverging-bars.json").read_text(encoding="utf-8"))
    return {f"s5 {k}": (rects[k], v) for k, v in blocks.items()}, vega(rects["chart"], spec, rows)


def section_6(result: dict) -> tuple[dict, str]:
    view = ch.v11_section6(result["inputs"], result, "Official", "All capitals")
    eyebrow, question = r0.frame_questions()[6]
    title = "height:20px;margin-top:12px;font-size:14px;font-weight:600;line-height:20px;color:#1E2B24;white-space:nowrap;overflow:hidden;"
    line = "height:18px;font-size:12px;line-height:18px;color:#3E4B43;white-space:nowrap;overflow:hidden;"
    pct1 = lambda v: (ch.MINUS if v < 0 else "+") + f"{abs(ch.dax_round(v * 100, 1)):.1f}%"  # noqa: E731
    joins = ""
    for j in view["joins"]:
        joins += f"<div style='{title}'>{j['join']}</div><div style='{line}'>"
        joins += ("Too recent: no complete year after joining yet." if j.get("after") is None else
                  f"{j['city']} {pct1(j['before'])} a year before, {pct1(j['after'])} after") + "</div>"
        if j.get("non_before") is not None:
            joins += (f"<div style='{line}color:#5E6B62;'>Outside ({j['non_joiners']}): {pct1(j['non_before'])} before, "
                      f"{pct1(j['non_after'])} after</div>")
    panel = (RESET + f"<div style='{ROOT}padding-top:4px;background:transparent;'><div style='{EYEBROW}'>BEFORE VS AFTER JOINING</div>"
             "<div style='height:36px;margin-top:6px;font-size:12px;line-height:18px;color:#5E6B62;overflow:hidden;'>Average yearly € price "
             "growth, up to 3 years before and after; outside = capitals still outside.</div>" + joins + "</div>")
    rects = section_rects(SECTION_1 + SECTION_HEIGHT * 5, tall_panel=True)
    blocks = {"header": r0.frame_header(eyebrow, question, view["answer"]), "showing": showing_html("Showing: Official data · every group"),
              "panel": panel, "conclusion": r1.conclusion(view)}
    order = result["inputs"]["groups"].drop_duplicates("group").set_index("group")["group_sort"].to_dict()
    rows = [{"Group": name, "Group order": int(order[name]), "S6: block": v["block"], "S6: row label": v["label"],
             "S6: is member": v["member"], "S6: gold change": v["gold"], "S6: salaries change": v["salaries"]}
            for name, v in view["groups"].items()]
    spec = json.loads((DENEB / "bars-groups.json").read_text(encoding="utf-8"))
    return {f"s6 {k}": (rects[k], v) for k, v in blocks.items()}, vega(rects["chart"], spec, rows)


def map_image() -> str:
    """The map (Image visual) and the band behind the questions (native rectangle, 0, 810, 1440 x SECTION_1 - 810, #FBF8F2)."""
    return (f"<div style='position:absolute;left:0;top:810px;width:1440px;height:{SECTION_1 - 810}px;background:#FBF8F2;'></div>"
            f"<img src='{data_uri(ASSETS / 'bg_home.png')}' style='position:absolute;left:0;top:0;width:1440px;"
            "height:810px;'>")


def section_1(result: dict, gold_date, tier: str, group: str, city: str | None) -> tuple[dict, str]:
    view = ch.v11_page1(result["inputs"], result, tier, group, city)
    eyebrow, question = r0.frame_questions()[1]
    blocks = {"header": r0.frame_header(eyebrow, question, view["answer"]), "panel": r1.panel(view, tier, group),
              "conclusion": r1.conclusion(view), "list note": r1.list_note(view),
              "showing": section_showing(ch.v11_questions(result["inputs"], result, tier, group))}
    extra = r1.chart(SECTION["chart"], r1.chart_rows(view, tier)) + bar_list(result, tier, group, city)
    return {name: (SECTION[name], fragment) for name, fragment in blocks.items()}, extra


def document(parts: str, height: int, script: str = "") -> str:
    return ("<!DOCTYPE html><html><head><meta charset='utf-8'><style>html,body{margin:0;padding:0;}</style></head>"
            f"<body>{script}<div style='position:relative;width:{WIDTH}px;height:{height}px;background:#F5F1E8;"
            f"overflow:hidden;'>{parts}</div></body></html>")


def screenshot(doc: str, target: Path, height: int) -> None:
    with tempfile.TemporaryDirectory() as tmp:
        source = Path(tmp) / "page.html"
        source.write_text(doc, encoding="utf-8")
        subprocess.run([str(r0.chrome()), "--headless=new", "--disable-gpu", "--hide-scrollbars",
                        "--force-device-scale-factor=1", f"--window-size={WIDTH},{height}", "--virtual-time-budget=6000",
                        f"--user-data-dir={tmp}/profile", f"--screenshot={target}", source.as_uri()],
                       check=True, capture_output=True, timeout=180)
    print(f"Wrote {target}")


def main() -> int:
    result = ch.v11_recompute(None)
    home = ch.v11_home(result)
    gold_date = ch.recompute(None)["gold"]["week_date"]
    questions_all = r0.frame_questions()

    first = {"brand": r0.brand(gold_date), "top links": r0.top_links(), "intro": r0.intro(), "strip": strip(home),
             "questions": questions(ch.v11_questions_view(result["inputs"], result, "Official", "All capitals"))}
    blocks = {name: (FIRST_SCREEN[name], fragment) for name, fragment in first.items()}
    section, section_extra = section_1(result, gold_date, "Official", "All capitals", None)
    blocks.update(section)
    section2_blocks, section2_extra = section_2(result, "Official", "All capitals")
    blocks.update(section2_blocks)
    section_extra += section2_extra + slicers("Official", "All capitals")
    for build in (lambda: section_3(result, "Official", "All capitals"), lambda: section_4(result, "Official", "All capitals"),
                  lambda: section_5(result, "Official", "All capitals"), lambda: section_6(result)):
        more_blocks, more_extra = build()
        blocks.update(more_blocks)
        section_extra += more_extra
    blocks["footer"] = (FOOTER, footer(gold_date))
    check_styles([fragment for _, fragment in blocks.values()])

    failed = []
    # Every section header the page can show (questions 1-6, a long answer cut with an ellipsis) and the frame footer.
    for n, (eyebrow, question) in enumerate(questions_all):
        doc = r0.page(1440, 810, "", frame(f"header {n}", r0.FRAME_HEADER, r0.frame_header(eyebrow, question)),
                      r0.OVERFLOW_CHECK)
        failed += [f"header {n} | {line}" for line in overflows(doc, (1440, 810))]

    # The whole page, then section 1 in two more views.
    views = [("desktop", "Official", "All capitals", None), ("section1_skopje", "Official", "All capitals", "Skopje"),
             ("section1_all-data_eu", "All data", "EU", None), ("section2_all-data", "All data", "All capitals", "s2"),
             ("questions_all-data", "All data", "All capitals", "questions"),
             ("section3_all-data", "All data", "All capitals", "s3"), ("section4_eu", "Official", "EU", "s4"),
             ("section5_all-data", "All data", "All capitals", "s5")]
    parts = {}
    for slug, tier, group, city in views:
        if slug == "desktop":
            view_blocks, extra = blocks, section_extra
        elif city == "questions":
            view_blocks = {"questions": (FIRST_SCREEN["questions"],
                                         questions(ch.v11_questions_view(result["inputs"], result, tier, group)))}
            extra = slicers(tier, group)
            check_styles([fragment for _, fragment in view_blocks.values()])
        elif city in ("s2", "s3", "s4", "s5"):
            build = {"s2": section_2, "s3": section_3, "s4": section_4, "s5": section_5}[city]
            view_blocks, extra = build(result, tier, group)
            check_styles([fragment for _, fragment in view_blocks.values()])
        else:
            view_blocks, extra = section_1(result, gold_date, tier, group, city)
            check_styles([fragment for _, fragment in view_blocks.values()])
        html_parts = "".join(frame(name, rect, fragment) for name, (rect, fragment) in view_blocks.items())
        found = overflows(document(html_parts, HEIGHT, r1.STRICT_CHECK), (WIDTH, HEIGHT))
        print(f"{slug}: {len(view_blocks)} HTML blocks, " + ("none taller than its visual, no text cut" if not found
                                                              else f"{len(found)} problem(s)"))
        failed += [f"{slug} | {line}" for line in found]
        parts[slug] = (map_image() if slug in ("desktop", "questions_all-data") else "") + html_parts + extra

    # The questions block in every tier and group, overflow check only (no image): no answer may be cut.
    groups = sorted({group for _, group in result["groups"]})
    cut = []
    for tier in ("Official", "All data"):
        for group in groups:
            fragment = questions(ch.v11_questions_view(result["inputs"], result, tier, group))
            found = overflows(document(frame("questions", FIRST_SCREEN["questions"], fragment), HEIGHT, r1.STRICT_CHECK),
                              (WIDTH, HEIGHT))
            cut += [f"questions {tier} · {group} | {line}" for line in found]
    print(f"questions in {2 * len(groups)} tier and group views: " + ("no text cut" if not cut else f"{len(cut)} problem(s)"))
    sections_cut = []
    for tier in ("Official", "All data"):
        for group in groups:
            for n, build in ((2, section_2), (3, section_3), (4, section_4), (5, section_5)):
                view_blocks, _ = build(result, tier, group)
                html_parts = "".join(frame(name, rect, fragment) for name, (rect, fragment) in view_blocks.items())
                sections_cut += [f"section {n} {tier} · {group} | {line}"
                                 for line in overflows(document(html_parts, HEIGHT, r1.STRICT_CHECK), (WIDTH, HEIGHT))]
    print(f"sections 2-5 in {2 * len(groups)} tier and group views: " + ("no text cut" if not sections_cut
                                                                       else f"{len(sections_cut)} problem(s)"))
    cut += sections_cut
    fit = deneb_fit()
    print(f"Deneb charts ({len(CHARTS)} drawn): " + ("all inside their visuals" if not fit else f"{len(fit)} problem(s)"))
    cut += fit
    failed += cut
    if failed:
        sys.exit("Render failed:\n  " + "\n  ".join(failed))

    screenshot(document(parts["desktop"], HEIGHT), HERE / "home_desktop.png", HEIGHT)
    screenshot(document(parts["desktop"] + r0.outlines(BUTTONS), HEIGHT), HERE / "home_desktop_buttons.png", HEIGHT)
    from PIL import Image  # noqa: PLC0415 (Pillow: only for cropping and scaling the previews)
    full = Image.open(HERE / "home_desktop.png")
    for slug, top in (("section1_skopje", SECTION_1), ("section1_all-data_eu", SECTION_1), ("section2_all-data", SECTION_2),
                      ("section3_all-data", SECTION_1 + SECTION_HEIGHT * 2), ("section4_eu", SECTION_1 + SECTION_HEIGHT * 3),
                      ("section5_all-data", SECTION_1 + SECTION_HEIGHT * 4)):
        target = HERE / f"home_{slug}.png"
        screenshot(document(parts[slug], HEIGHT), target, HEIGHT)
        Image.open(target).crop((0, top, WIDTH, top + SECTION_HEIGHT)).save(target)
    target = HERE / "home_questions_all-data.png"
    screenshot(document(parts["questions_all-data"], HEIGHT), target, HEIGHT)
    Image.open(target).crop((0, QUESTIONS_BAND[0], WIDTH, QUESTIONS_BAND[1])).save(target)
    phone = full.resize((PHONE_WIDTH, round(full.height * PHONE_WIDTH / WIDTH)), Image.LANCZOS)
    phone.save(HERE / "home_phone.png")
    print(f"Wrote {HERE / 'home_phone.png'} ({phone.width} x {phone.height}: the page at Fit to width on a phone)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
