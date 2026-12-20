"""Render a preview of page 0 (Home) at 1440x810 in headless Chrome.

The HTML Content visuals are rebuilt in Python with the same markup as their DAX measures and filled with the values
qa/check_headlines.py recomputes independently from data/processed (the values verified against Desktop). Each one
is drawn in its own iframe at its real size, as the visual draws it, so min-height:100vh fills the box. Native
slicers and buttons are drawn as placeholders (dashed outline, "native" tag) in the style page-0.md sets for them.

Before rendering, every inline style used here is looked up in powerbi/dax/measures.dax: a style that is missing
there means this mirror and the measures have drifted apart, and the script stops.

Usage: python powerbi/preview/render_page0.py   (writes powerbi/preview/page-0_*.png)
"""

from __future__ import annotations

import html
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "qa"))
import check_headlines as ch  # noqa: E402

MEASURES = (ROOT / "powerbi" / "dax" / "measures.dax").read_text(encoding="utf-8")
CHROME_PATHS = [Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
                Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")]
CONTEXTS = [("Official", "All capitals"), ("All data", "EU")]

# Positions on the 1440x810 canvas (x, y, width, height), as in powerbi/page-0.md.
FRAME_HEADER = (24, 16, 1000, 80)
TIER_SLICER = (1048, 34, 200, 36)
GROUP_SLICER = (1264, 34, 152, 36)
HERO = (24, 112, 1392, 248)
CARDS = [(24, 380, 448, 224), (496, 380, 448, 224), (968, 380, 448, 224)]
MENU_LABEL = (24, 624, 900, 20)
LINK_PROFILE = (1124, 622, 128, 24)
LINK_SOURCES = (1264, 622, 152, 24)
BUTTONS = [(24 + i * 236, 656, 212, 92) for i in range(6)]
FRAME_FOOTER = (24, 772, 1392, 24)
QUESTIONS = ["Gold or apartment: which kept its value?", "How many kilograms of gold buy 70 m²?",
             "How many years of salary buy 70 m²?", "Prices since 2010: faster than wages and inflation?",
             "What changed in the last 12 months?", "Do EU, NATO and euro capitals differ?"]

MOTION = ("<style>.bg-up{animation:bgUp .6s cubic-bezier(.2,.7,.2,1) both}.bg-grow{transform-origin:left center;"
          "animation:bgGrow .9s cubic-bezier(.2,.7,.2,1) .25s both}"
          "@keyframes bgUp{from{opacity:0;transform:translateY(10px)}to{opacity:1;transform:none}}"
          "@keyframes bgGrow{from{transform:scaleX(0)}to{transform:scaleX(1)}}"
          "@media (prefers-reduced-motion:reduce){.bg-up,.bg-grow{animation:none}}"
          "@media (max-width:720px){.bg-hero{flex-direction:column!important;gap:20px!important;padding:22px 24px!important}"
          ".bg-bars{flex:1 1 auto!important;align-self:stretch!important}.bg-h1{font-size:26px!important}.bg-sub{font-size:14px!important}.bg-big{font-size:30px!important}}</style>")
FADE = ("<style>.bg-in{animation:bgIn .5s ease-out both}@keyframes bgIn{from{opacity:0}to{opacity:1}}"
        "@media (prefers-reduced-motion:reduce){.bg-in{animation:none}}</style>")
MINUS = ch.MINUS
ch_phrase = ch.tier_phrase


def one(value: float) -> str:
    return f"{ch.dax_round(value, 1):.1f}"


def signed(value: float) -> str:
    rounded = ch.dax_round(value, 2)
    return "0%" if rounded == 0 else f"{'+' if rounded > 0 else MINUS}{abs(rounded) * 100:.0f}%"


def frame_header() -> str:
    tagline = "What one 70 m² apartment costs in 11 Balkan capitals, measured in gold, euros and years of net pay."
    return (FADE + "<div class='bg-in' style='font-family:Segoe UI,sans-serif;box-sizing:border-box;min-height:100vh;"
            "display:flex;flex-direction:column;justify-content:center;'>"
            "<div style='font-size:12px;font-weight:600;letter-spacing:2px;color:#B08D57;'>BALKAN CAPITALS · 2010 TO TODAY</div>"
            "<div style='font-size:26px;font-weight:600;color:#1F3A2E;line-height:1.2;margin-top:4px;margin-left:-1px;'>"
            "Balkan apartments, priced in gold and salaries</div>"
            f"<div style='font-size:14px;color:#5E6B62;line-height:1.4;margin-top:4px;'>{tagline}</div></div>")


def frame_footer(tier: str, gold_date) -> str:
    link = "color:#1F3A2E;font-weight:600;text-decoration:none;"
    return ("<style>@media (max-width:720px){.bg-foot{flex-direction:column!important;align-items:flex-start!important;"
            "justify-content:center!important;white-space:normal!important;gap:4px!important}.bg-foot a{word-break:break-all}}</style>"
            "<div class='bg-foot' style='font-family:Segoe UI,sans-serif;box-sizing:border-box;min-height:100vh;display:flex;"
            "justify-content:space-between;align-items:center;gap:16px;font-size:12px;color:#5E6B62;white-space:nowrap;"
            "border-top:1px solid #E3DCCB;'>"
            f"<div>Updated weekly · gold to {gold_date.day} {gold_date:%b %Y} · {ch_phrase(tier)}</div>"
            "<div>All values in EUR · Gold: National Bank of Romania, converted to € per kg · Non-commercial project</div>"
            "<div>Sources &amp; methodology: <a href='https://github.com/aleksandar-anastasov/balkan-gold' target='_blank' "
            f"style='{link}'>github.com/aleksandar-anastasov/balkan-gold</a></div></div>")


def hero(g: dict) -> str:
    headline = g["hero_headline"].replace("Gold beat", "<span style='color:#C9A96E;'>Gold</span> beat").replace(
        "beat gold", "beat <span style='color:#C9A96E;'>gold</span>")
    bars = ""
    if g["price_in_gold"] is not None:
        shown = ch.dax_round(g["price_in_gold"])
        scale = max(100, shown)
        base_width, now_width = f"{ch.dax_round(100 / scale * 100, 1):.1f}", f"{ch.dax_round(shown / scale * 100, 1):.1f}"
        bars = ("<div class='bg-bars' style='flex:0 0 340px;align-self:center;'>"
                "<div style='font-size:12px;font-weight:600;letter-spacing:1.5px;color:#9FB3A6;'>70 m² IN GOLD, MEDIAN</div>"
                "<div style='display:flex;align-items:center;gap:12px;margin-top:16px;'><div style='flex:1;'>"
                "<div style='height:14px;border-radius:7px;border:1px solid #C9A96E;box-sizing:border-box;width:"
                f"{base_width}%;'></div></div><div style='width:96px;font-size:13px;color:#C9D3CC;'>base year "
                "<b style='color:#F5F1E8;'>100</b></div></div>"
                "<div style='display:flex;align-items:center;gap:12px;margin-top:12px;'><div style='flex:1;'>"
                "<div class='bg-grow' style='height:14px;border-radius:7px;background:#C9A96E;width:"
                f"{now_width}%;'></div></div><div style='width:96px;font-size:13px;color:#C9D3CC;'>now "
                f"<b style='color:#F5F1E8;font-size:22px;'>{shown:.0f}</b></div></div></div>")
    return (MOTION + "<div class='bg-hero' style='font-family:Segoe UI,sans-serif;box-sizing:border-box;min-height:100vh;display:flex;"
            "gap:56px;align-items:stretch;padding:30px 44px;background:#1F3A2E;border-radius:16px;'>"
            "<div class='bg-up' style='flex:1;display:flex;flex-direction:column;justify-content:center;'>"
            "<div style='font-size:12px;font-weight:600;letter-spacing:2px;color:#C9A96E;'>QUESTION 1 · GOLD OR APARTMENT: "
            "WHICH KEPT ITS VALUE?</div>"
            "<div class='bg-h1' style='font-size:42px;font-weight:600;line-height:1.12;color:#F5F1E8;margin-top:14px;letter-spacing:-0.5px;'>"
            f"{headline}</div>"
            "<div class='bg-sub' style='font-size:16px;line-height:1.5;color:#C9D3CC;margin-top:14px;max-width:760px;'>"
            f"{g['hero_subline'] or ''}</div></div>{bars}</div>")


def card(delay: str, dot: str, label: str, big: str, sentence: str, count_text: str) -> str:
    return (MOTION + f"<div class='bg-up' style='animation-delay:{delay};font-family:Segoe UI,sans-serif;box-sizing:border-box;"
            "min-height:100vh;padding:22px 26px;background:#FFFDF8;border:1px solid #E3DCCB;border-radius:14px;display:flex;"
            "flex-direction:column;'>"
            "<div style='font-size:12px;font-weight:600;letter-spacing:1.5px;color:#5E6B62;'><span style='display:inline-block;"
            f"width:8px;height:8px;border-radius:4px;background:{dot};margin-right:8px;'></span>{label}</div>"
            f"<div class='bg-big' style='font-size:40px;font-weight:600;color:#1E2B24;line-height:1.1;margin-top:12px;'>{big}</div>"
            f"<div style='font-size:14px;line-height:1.45;color:#1E2B24;margin-top:10px;flex:1;'>{sentence}</div>"
            f"<div style='font-size:12px;color:#5E6B62;margin-top:10px;'>{count_text}</div></div>")


def count_line(count: int, g_cities: int, noun: str, tier: str) -> str:
    return (f"Behind the median: {count} of {g_cities} {noun} · {ch_phrase(tier)}"
            + (" · few cities" if 0 < count < 5 else ""))


def cards(g: dict, in_group: int, noun: str, tier: str) -> list[str]:
    arrow = "<span style='color:#B9BFB8;font-weight:400;'> → </span>"
    unit = "<span style='font-size:16px;font-weight:400;color:#5E6B62;'> {}</span>"
    gold = (f"{one(g['kg_base'])}{arrow}<span style='color:#B08D57;'>{one(g['kg_latest'])}</span>{unit.format('kg')}"
            if g["kg_latest_n"] else "–")
    pay = (f"{one(g['years_avg_base'])}{arrow}<span style='color:#3D6A8A;'>{one(g['years_avg_latest'])}</span>"
           f"{unit.format('years')}" if g["years_avg_latest_n"] else "–")
    change = (f"{signed(g['change_eur'])}{unit.format('in €')}<span style='color:#B9BFB8;font-weight:400;'> · </span>"
              f"<span style='color:#B08D57;'>{signed(g['change_gold'])}</span>{unit.format('in gold')}"
              if g["change_eur_n"] else "–")
    return [
        card(".10s", "#B08D57", "GOLD · KG FOR 70 M², THEN → NOW", gold, g["card_gold"],
             count_line(g["kg_latest_n"], in_group, noun, tier)),
        card(".20s", "#3D6A8A", "SALARIES · YEARS OF AVERAGE PAY, THEN → NOW", pay, g["card_salaries"],
             count_line(g["years_avg_latest_n"], in_group, noun, tier)),
        card(".30s", "#1F3A2E", "LAST 12 MONTHS · APARTMENTS IN € AND IN GOLD", change, g["card_12m"],
             count_line(g["change_eur_n"], in_group, noun, tier)),
    ]


def menu_label() -> str:
    return ("<div style='font-family:Segoe UI,sans-serif;box-sizing:border-box;min-height:100vh;display:flex;"
            "align-items:center;font-size:12px;font-weight:600;letter-spacing:2px;color:#5E6B62;'>EXPLORE THE QUESTIONS</div>")


def check_styles(fragments: list[str]) -> None:
    """Every inline style and <style> block of the mirror must exist in measures.dax (dynamic widths and delays cut
    at the value); the DAX text is read with its string concatenations joined."""
    joined = re.sub(r'"\s*&\s*"', "", MEASURES)
    missing = [block for fragment in fragments for block in re.findall(r"<style>.*?</style>", fragment)
               if block not in joined]
    for fragment in fragments:
        for style in re.findall(r"style='([^']*)'", fragment):
            fixed = re.split(r"(?:width:\d+(?:\.\d+)?%|animation-delay:)", style)[0] if re.search(
                r"width:\d+(?:\.\d+)?%;?$|^animation-delay:", style) else style
            if fixed and fixed not in joined:
                missing.append(style)
    if missing:
        sys.exit("Styles not found in measures.dax (mirror and measures differ):\n  " + "\n  ".join(sorted(set(missing))))


def box(rect: tuple[int, int, int, int], inner: str) -> str:
    x, y, w, h = rect
    doc = ("<!DOCTYPE html><html><head><meta charset='utf-8'><style>html,body{margin:0;padding:0;overflow:hidden;"
           "background:transparent;}</style></head><body>" + inner + "</body></html>")
    return (f"<iframe style='position:absolute;left:{x}px;top:{y}px;width:{w}px;height:{h}px;border:0;' "
            f"srcdoc=\"{html.escape(doc, quote=True)}\"></iframe>")


def native(rect: tuple[int, int, int, int], inner: str, style: str = "") -> str:
    x, y, w, h = rect
    return (f"<div style='position:absolute;left:{x}px;top:{y}px;width:{w}px;height:{h}px;box-sizing:border-box;"
            f"outline:1px dashed #B08D57;outline-offset:2px;font-family:Segoe UI,sans-serif;{style}'>{inner}"
            "<span style='position:absolute;right:2px;bottom:-15px;font-size:9px;color:#B08D57;'>native</span></div>")


def slicers(tier: str, group: str) -> str:
    return slicers_at(TIER_SLICER, GROUP_SLICER, tier, group)


def slicers_at(tier_rect, group_rect, tier: str, group: str) -> str:
    def segment(label: str) -> str:
        on = label == tier
        return (f"<div style='flex:1;display:flex;align-items:center;justify-content:center;font-size:13px;"
                f"font-weight:{600 if on else 400};background:{'#1F3A2E' if on else '#FFFDF8'};"
                f"color:{'#F5F1E8' if on else '#1E2B24'};'>{label}</div>")
    toggle = "" if tier_rect is None else native(tier_rect, "<div style='display:flex;height:100%;border:1px solid #1F3A2E;border-radius:18px;"
                    "overflow:hidden;'>" + segment("Official") + segment("All data") + "</div>")
    dropdown = "" if group_rect is None else native(group_rect, f"<div style='display:flex;align-items:center;justify-content:space-between;height:100%;"
                      f"padding:0 12px;border:1px solid #E3DCCB;border-radius:18px;background:#FFFDF8;font-size:13px;"
                      f"color:#1E2B24;box-sizing:border-box;'><span>{group}</span><span style='color:#5E6B62;'>▾</span></div>")
    return toggle + dropdown


def button_html(number: int, question: str) -> str:
    return ("<div style='box-sizing:border-box;height:100%;padding:16px 18px;background:#FFFDF8;border:1px solid #E3DCCB;"
            f"border-radius:12px;font-size:15px;font-weight:600;line-height:1.35;color:#1F3A2E;'>{number} · {question}</div>")


def buttons() -> str:
    out = [native(rect, button_html(number, question))
           for number, (rect, question) in enumerate(zip(BUTTONS, QUESTIONS), start=1)]
    link = "display:flex;align-items:center;justify-content:flex-end;height:100%;font-size:13px;font-weight:600;color:#1F3A2E;"
    out.append(native(LINK_PROFILE, f"<div style='{link}'>City profile →</div>"))
    out.append(native(LINK_SOURCES, f"<div style='{link}'>Sources &amp; how to read →</div>"))
    return "".join(out)


def page(tier: str, group: str, result: dict, gold_date) -> tuple[str, list[str]]:
    g = result["groups"][(tier, group)]
    groups = ch.v11_inputs(None)["groups"]
    in_group = int((groups["group"] == group).sum())
    noun = ch.GROUP_NOUNS.get(group, "capitals")
    fragments = [frame_header(), hero(g), *cards(g, in_group, noun, tier), menu_label(), frame_footer(tier, gold_date)]
    rects = [FRAME_HEADER, HERO, *CARDS, MENU_LABEL, FRAME_FOOTER]
    body = "".join(box(r, f) for r, f in zip(rects, fragments)) + slicers(tier, group) + buttons()
    doc = ("<!DOCTYPE html><html><head><meta charset='utf-8'><style>html,body{margin:0;padding:0;}</style></head>"
           "<body><div style='position:relative;width:1440px;height:810px;background:#F5F1E8;overflow:hidden;'>"
           + body + "</div></body></html>")
    return doc, fragments


# Phone layout (page-0.md, section 6): order and heights on a 360 px wide canvas, visuals 336 px wide.
PHONE_WIDTH, PHONE_X, PHONE_W = 360, 12, 336


def phone_page(tier: str, group: str, result: dict, gold_date) -> str:
    g = result["groups"][(tier, group)]
    groups = ch.v11_inputs(None)["groups"]
    in_group = int((groups["group"] == group).sum())
    noun = ch.GROUP_NOUNS.get(group, "capitals")
    gold, pay, change = cards(g, in_group, noun, tier)
    parts, y = [], 12

    def place(height: int, html_fragment: str | None = None, native_html: str | None = None, x: int = PHONE_X,
              w: int = PHONE_W, advance: bool = True) -> None:
        nonlocal y
        rect = (x, y, w, height)
        parts.append(box(rect, html_fragment) if html_fragment is not None else native_html(rect))
        if advance:
            y += height + 12

    place(132, frame_header())
    tier_rect = lambda r: slicers_at(r, None, tier, group)  # noqa: E731
    group_rect = lambda r: slicers_at(None, r, tier, group)  # noqa: E731
    place(36, native_html=tier_rect, w=196, advance=False)
    place(36, native_html=group_rect, x=PHONE_X + 208, w=128)
    place(440, hero(g))
    for fragment in (gold, pay, change):
        place(236, fragment)
    place(20, menu_label())
    for number, question in enumerate(QUESTIONS, start=1):
        place(60, native_html=lambda r, n=number, q=question: native(r, button_html(n, q)))
    link = "display:flex;align-items:center;height:100%;font-size:13px;font-weight:600;color:#1F3A2E;"
    place(24, native_html=lambda r: native(r, f"<div style='{link}'>City profile →</div>"), w=160, advance=False)
    place(24, native_html=lambda r: native(r, f"<div style='{link}justify-content:flex-end;'>Sources &amp; how to read →</div>"),
          x=PHONE_X + 160, w=176)
    place(96, frame_footer(tier, gold_date))
    return ("<!DOCTYPE html><html><head><meta charset='utf-8'><style>html,body{margin:0;padding:0;}</style></head>"
            f"<body><div style='position:relative;width:{PHONE_WIDTH}px;height:{y}px;background:#F5F1E8;overflow:hidden;'>"
            + "".join(parts) + "</div></body></html>"), y


def screenshot(doc: str, target: Path, size: tuple[int, int] = (1440, 810)) -> None:
    chrome = next((p for p in CHROME_PATHS if p.exists()), None)
    if chrome is None:
        sys.exit("No Chrome or Edge found for the headless render.")
    with tempfile.TemporaryDirectory() as tmp:
        source = Path(tmp) / "page.html"
        source.write_text(doc, encoding="utf-8")
        # The animations finish within 1.2 s; the virtual time budget lets them end before the capture.
        subprocess.run([str(chrome), "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1",
                        f"--window-size={size[0]},{size[1]}", "--virtual-time-budget=3000", f"--user-data-dir={tmp}/profile",
                        f"--screenshot={target}", source.as_uri()], check=True, capture_output=True, timeout=120)
    print(f"Wrote {target}")


def main() -> int:
    result = ch.v11_recompute(None)
    gold_date = ch.recompute(None)["gold"]["week_date"]
    for tier, group in CONTEXTS:
        doc, fragments = page(tier, group, result, gold_date)
        check_styles(fragments)
        name = f"page-0_{tier.lower().replace(' ', '-')}_{group.lower().replace(' ', '-')}"
        screenshot(doc, HERE / f"{name}.png")
    doc, height = phone_page(*CONTEXTS[0], result, gold_date)
    screenshot(doc, HERE / "page-0_phone_official_all-capitals.png", (PHONE_WIDTH, height))
    return 0


if __name__ == "__main__":
    sys.exit(main())
