"""Render previews of Home, the long story page (1440 wide, powerbi/home.md), in headless Chrome.

Writes:
  home_desktop.png          the whole page at 1440 x 6560, Official data for all capitals, no capital highlighted;
  home_desktop_buttons.png  the same, with the invisible buttons outlined in red dashes;
  home_section1_skopje.png  section 1 with Skopje highlighted (a click on its bar in the ranked list);
  home_section1_all-data_eu.png  section 1 with the toggle on All data and the group on EU;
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

import subprocess
import sys
import tempfile
from pathlib import Path

import render_page0 as r0
import render_page1 as r1
from render_page0 import ASSETS, HERE, RESET, ROOT, STYLE, ch, check_styles, data_uri, frame, overflows

WIDTH, HEIGHT = 1440, 6560
PHONE_WIDTH = 390
SECTION_1 = 1320
SECTION_HEIGHT = 810
PLACEHOLDER_TOPS = [SECTION_1 + SECTION_HEIGHT * k for k in range(1, 6)]  # sections 2-6
FOOTER_TOP = SECTION_1 + SECTION_HEIGHT * 6

# Positions (x, y, width, height), as in powerbi/home.md.
FIRST_SCREEN = {"brand": (56, 24, 360, 32), "top links": (1136, 28, 248, 24), "intro": (56, 188, 760, 330),
                "strip": (56, 626, 1328, 148), "questions": (56, 860, 1328, 424)}
S = SECTION_1
SECTION = {"header": (56, S + 40, 1000, 80), "chart": (56, S + 136, 944, 520), "conclusion": (56, S + 664, 944, 88),
           "panel": (1040, S + 136, 344, 216), "list note": (1040, S + 664, 344, 88)}
TOGGLE, GROUP, BAR_LIST = (1080, S + 64, 168, 32), (1264, S + 64, 120, 32), (1040, S + 360, 344, 296)
FOOTER = (0, FOOTER_TOP, WIDTH, 380)
BUTTONS = {"Cities": (1248, 28, 60, 24), "Sources": (1328, 28, 56, 24), "or pick a city": (328, 466, 132, 48),
           "City profile": (704, FOOTER_TOP + 88, 200, 28), "Sources and licences": (924, FOOTER_TOP + 88, 200, 28),
           "How we calculate": (924, FOOTER_TOP + 116, 200, 28), "About this project": (1144, FOOTER_TOP + 88, 200, 28)}


def strip(home: dict) -> str:
    column = "box-sizing:border-box;height:147px;padding:22px 0 0 32px;border-left:1px solid #D9CFBC;"
    number = ("height:49px;font-size:40px;font-weight:600;line-height:1.1;white-space:nowrap;color:#1F3A2E;"
              "letter-spacing:-0.5px;")
    line = "height:41px;overflow:hidden;font-size:14px;line-height:1.45;color:#3E4B43;margin-top:8px;max-width:380px;"
    note = ("height:17px;margin-top:10px;font-size:11px;line-height:1.5;color:#7A857D;white-space:nowrap;overflow:hidden;"
            "text-overflow:ellipsis;")

    def col(n: int, first: bool) -> str:
        extra = "padding-left:0;border-left:0;" if first else ""
        return (f"<div style='{column}{extra}'><div style='{number}'>{home[f'strip_number_{n}']}</div>"
                f"<div style='{line}'>{home[f'strip_line_{n}']}</div><div style='{note}'>{home[f'strip_note_{n}'] or ''}</div></div>")

    return (STYLE + RESET + f"<div style='{ROOT}border-top:1px solid #D9CFBC;background:transparent;'>"
            "<div class='bh-up' style='animation-delay:.25s;display:grid;grid-template-columns:442px 443px 443px;'>"
            + col(1, True) + col(2, False) + col(3, False) + "</div></div>")


def questions(home: dict) -> str:
    item = "box-sizing:border-box;height:150px;padding-top:16px;border-top:1px solid #D9CFBC;"
    number_row = "display:flex;justify-content:space-between;height:18px;line-height:18px;"
    number = "font-size:13px;font-weight:600;letter-spacing:2px;color:#B08D57;"
    cue = "font-size:12px;color:#7A857D;"
    question = "height:54px;margin-top:8px;overflow:hidden;font-size:20px;font-weight:600;line-height:1.3;color:#1F3A2E;"
    answer = "height:44px;margin-top:8px;overflow:hidden;font-size:15px;line-height:1.45;color:#3E4B43;"
    items = "".join(
        f"<div style='{item}'><div style='{number_row}'><span style='{number}'>{n:02d}</span><span style='{cue}'>↓ below</span></div>"
        f"<div style='{question}'>{text}</div><div style='{answer}'>{home[f'question_{n}']}</div></div>"
        for n, (_, text) in enumerate(r0.frame_questions()[1:7], start=1))
    return (STYLE + RESET + f"<div style='{ROOT}background:transparent;'>"
            "<div style='height:40px;font-size:30px;font-weight:600;line-height:40px;letter-spacing:-0.3px;color:#1F3A2E;'>"
            "Start with a question</div>"
            "<div style='height:22px;margin-top:4px;font-size:15px;line-height:22px;color:#5E6B62;'>Six questions, each "
            "answered in its own section further down this page.</div>"
            "<div class='bh-up' style='display:grid;grid-template-columns:repeat(3,1fr);column-gap:32px;row-gap:28px;"
            f"margin-top:28px;'>{items}</div></div>")


def section_placeholder(eyebrow: str, question: str) -> str:
    return (RESET + f"<div style='{ROOT}display:flex;flex-direction:column;background:transparent;'>"
            "<div style='flex:none;height:16px;font-size:12px;font-weight:600;line-height:16px;letter-spacing:2px;"
            f"color:#B08D57;white-space:nowrap;overflow:hidden;'>{eyebrow}</div>"
            "<div style='flex:none;height:34px;margin-top:2px;font-size:26px;font-weight:600;line-height:1.25;color:#1F3A2E;"
            f"white-space:nowrap;overflow:hidden;'>{question}</div>"
            "<div style='flex:1;margin-top:24px;box-sizing:border-box;border:1px dashed #D9CFBC;border-radius:8px;display:flex;"
            "align-items:center;justify-content:center;font-size:14px;line-height:1.45;color:#7A857D;'>This section is being "
            "built.</div></div>")


def footer(gold_date, post_url: str = "", linkedin_url: str = "") -> str:
    head = "height:16px;font-size:12px;font-weight:600;line-height:16px;letter-spacing:2px;color:#C9A96E;"
    link = ("display:block;height:28px;font-size:14px;line-height:28px;color:#F5F1E8;text-decoration:none;"
            "white-space:nowrap;")
    column = "position:absolute;top:56px;width:200px;"
    post = f"<a href='{post_url}' target='_blank' style='{link}'>The first post ↗</a>" if post_url else ""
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
            "<div style='height:63px;margin-top:16px;overflow:hidden;font-size:14px;line-height:1.5;color:#C8CFC6;'>What one "
            "70 m² apartment costs in 11 Balkan capitals, in gold, in euros and in years of net pay, since 2010. Official "
            "statistics, refreshed every week.</div>"
            "<div style='display:inline-flex;align-items:center;box-sizing:border-box;height:26px;margin-top:20px;"
            "padding:0 12px 0 10px;border:1px solid rgba(245,241,232,0.35);border-radius:13px;font-size:12px;"
            "line-height:16px;white-space:nowrap;'><span style='width:7px;height:7px;border-radius:50%;background:#6FCF97;"
            f"margin-right:7px;flex:none;'></span>Data as of {gold_date.day} {gold_date:%b %Y}</div></div>"
            f"<div style='{column}left:704px;'><div style='{head}'>EXPLORE</div><div style='margin-top:16px;'>"
            f"<span style='{link}'>City profile</span></div></div>"
            f"<div style='{column}left:924px;'><div style='{head}'>ABOUT THE DATA</div><div style='margin-top:16px;'>"
            f"<span style='{link}'>Sources and licences</span><span style='{link}'>How we calculate</span></div></div>"
            f"<div style='{column}left:1144px;'><div style='{head}'>PROJECT</div><div style='margin-top:16px;'>"
            f"<span style='{link}'>About this project</span>"
            f"<a href='https://github.com/aleksandar-anastasov/balkan-gold' target='_blank' style='{link}'>GitHub ↗</a>"
            f"{post}{linkedin}</div></div>"
            "<div style='position:absolute;left:56px;right:56px;top:300px;box-sizing:border-box;height:52px;padding-top:16px;"
            "border-top:1px solid rgba(245,241,232,0.2);font-size:12px;line-height:1.5;color:#AEB8AE;white-space:nowrap;'>"
            "© 2026 2DATAiL · Non-commercial project: no ads, paywall or sponsorship · Gold: National Bank of Romania, "
            "converted to € per kg</div></div>")


def slicers(tier: str, group: str) -> str:
    def half(label: str, on: bool) -> str:
        colours = "background:#1F3A2E;color:#F5F1E8;font-weight:600;" if on else "color:#1E2B24;"
        return (f"<div style='flex:1;display:flex;align-items:center;justify-content:center;font-size:12px;{colours}'>"
                f"{label}</div>")
    toggle = r1.placeholder(TOGGLE, half("Official", tier == "Official") + half("All data", tier == "All data"),
                            "display:flex;overflow:hidden;border:1px solid #1F3A2E;border-radius:16px;background:#FFFDF8;")
    dropdown = ("display:flex;align-items:center;justify-content:space-between;padding:0 12px;font-size:12px;"
                "color:#1E2B24;background:#FFFDF8;border:1px solid #E3DCCB;border-radius:16px;")
    return toggle + r1.placeholder(GROUP, f"<span>{group}</span><span style='color:#5E6B62'>▾</span>", dropdown)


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


def map_image() -> str:
    return (f"<img src='{data_uri(ASSETS / 'bg_home.png')}' style='position:absolute;left:0;top:0;width:1440px;"
            "height:810px;'>")


def section_1(result: dict, gold_date, tier: str, group: str, city: str | None) -> tuple[dict, str]:
    view = ch.v11_page1(result["inputs"], result, tier, group, city)
    eyebrow, question = r0.frame_questions()[1]
    blocks = {"header": r0.frame_header(eyebrow, question, view["answer"]), "panel": r1.panel(view, tier, group),
              "conclusion": r1.conclusion(view), "list note": r1.list_note(view)}
    extra = (r1.chart(SECTION["chart"], r1.chart_rows(view, tier)) + slicers(tier, group)
             + bar_list(result, tier, group, city))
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
             "questions": questions(home)}
    placeholders = {f"section {n}": ((56, top + 40, 1328, 730), section_placeholder(*questions_all[n]))
                    for n, top in zip(range(2, 7), PLACEHOLDER_TOPS)}
    blocks = {name: (FIRST_SCREEN[name], fragment) for name, fragment in first.items()}
    section, section_extra = section_1(result, gold_date, "Official", "All capitals", None)
    blocks.update(section)
    blocks.update(placeholders)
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
             ("section1_all-data_eu", "All data", "EU", None)]
    parts = {}
    for slug, tier, group, city in views:
        if slug == "desktop":
            view_blocks, extra = blocks, section_extra
        else:
            view_blocks, extra = section_1(result, gold_date, tier, group, city)
            check_styles([fragment for _, fragment in view_blocks.values()])
        html_parts = "".join(frame(name, rect, fragment) for name, (rect, fragment) in view_blocks.items())
        found = overflows(document(html_parts, HEIGHT, r1.STRICT_CHECK), (WIDTH, HEIGHT))
        print(f"{slug}: {len(view_blocks)} HTML blocks, " + ("none taller than its visual, no text cut" if not found
                                                              else f"{len(found)} problem(s)"))
        failed += [f"{slug} | {line}" for line in found]
        parts[slug] = (map_image() if slug == "desktop" else "") + html_parts + extra
    if failed:
        sys.exit("Render failed:\n  " + "\n  ".join(failed))

    screenshot(document(parts["desktop"], HEIGHT), HERE / "home_desktop.png", HEIGHT)
    screenshot(document(parts["desktop"] + r0.outlines(BUTTONS), HEIGHT), HERE / "home_desktop_buttons.png", HEIGHT)
    from PIL import Image  # noqa: PLC0415 (Pillow: only for cropping and scaling the previews)
    full = Image.open(HERE / "home_desktop.png")
    for slug in ("section1_skopje", "section1_all-data_eu"):
        target = HERE / f"home_{slug}.png"
        screenshot(document(parts[slug], HEIGHT), target, HEIGHT)
        Image.open(target).crop((0, SECTION_1, WIDTH, SECTION_1 + SECTION_HEIGHT)).save(target)
    phone = full.resize((PHONE_WIDTH, round(full.height * PHONE_WIDTH / WIDTH)), Image.LANCZOS)
    phone.save(HERE / "home_phone.png")
    print(f"Wrote {HERE / 'home_phone.png'} ({phone.width} x {phone.height}: the page at Fit to width on a phone)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
