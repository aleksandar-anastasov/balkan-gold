"""Render previews of page 1 (Gold or apartment?) at 1440x810 in headless Chrome.

Three views: Official data for all capitals, All data for the EU, and Official data with Skopje highlighted. The
HTML blocks (frame header and footer, side panel, conclusion) are rebuilt in Python with the same markup as their DAX
measures and filled with the values qa/check_headlines.py recomputes independently from data/processed (v11_page1).
Each sits in the HTML Content visual's own wrapper, as in render_page0.py, and the render fails, writing no image, if
an element is taller than its box or a one-line text is cut short. The chart is powerbi/deneb/lines-gold-or-apartment.json
drawn with Vega-Lite (loaded from jsDelivr, as Deneb bundles it) on the same rows Deneb receives. The native slicers
are drawn as placeholders.

Usage: python powerbi/preview/render_page1.py   (writes powerbi/preview/page-1_*.png)
"""

from __future__ import annotations

import html
import json
import sys

import render_page0 as r0
from render_page0 import HERE, ROOT, RESET, ch, frame, page, overflows, screenshot, check_styles

SPEC = json.loads((r0.ROOT_DIR / "powerbi" / "deneb" / "lines-gold-or-apartment.json").read_text(encoding="utf-8"))

# Positions (x, y, width, height), as in powerbi/page-1.md.
HEADER, TOGGLE, GROUP, FOOTER = (24, 16, 1000, 80), (1048, 34, 200, 36), (1264, 34, 152, 36), (24, 772, 1392, 24)
CHART, CONCLUSION = (24, 120, 1000, 544), (24, 672, 1000, 88)
CITY_SLICER, PANEL = (1064, 120, 352, 64), (1064, 200, 352, 560)

VIEWS = [("official_all-capitals", "Official", "All capitals", None),
         ("all-data_eu", "All data", "EU", None),
         ("official_skopje", "Official", "All capitals", "Skopje")]

# A one-line text cut with an ellipsis loses words: fail on it too.
STRICT_CHECK = r0.OVERFLOW_CHECK.replace(
    "      if (el.scrollHeight > el.clientHeight + 0) {",
    "      const cut = getComputedStyle(el).textOverflow === 'ellipsis' && el.scrollWidth > el.clientWidth;\n"
    "      if (cut || el.scrollHeight > el.clientHeight + 0) {")


def conclusion(view: dict) -> str:
    return (RESET + f"<div style='{ROOT}background:transparent;'>"
            "<div style='height:46px;overflow:hidden;font-size:16px;line-height:1.45;font-weight:600;color:#1E2B24;'>"
            f"{view['conclusion']}</div>"
            "<div style='height:35px;overflow:hidden;margin-top:6px;font-size:12px;line-height:1.45;color:#5E6B62;'>"
            f"{view['how_to_read']}</div></div>")


def panel(view: dict, tier: str, group: str, city: str | None) -> str:
    eyebrow = ("height:16px;font-size:12px;font-weight:600;line-height:16px;letter-spacing:2px;color:#B08D57;"
               "white-space:nowrap;overflow:hidden;")
    number = "height:66px;font-size:52px;font-weight:600;line-height:1.1;letter-spacing:-0.5px;white-space:nowrap;"
    text = "height:62px;overflow:hidden;margin-top:6px;font-size:14px;line-height:1.45;color:#3E4B43;"
    rule = "height:0;border-top:1px solid #D9CFBC;margin:18px 0;"
    words = "capitals" if group == "All capitals" else f"capitals in \u201c{group}\u201d"
    median = None if view["median"] is None else int(ch.dax_round(view["median"]))
    lead = "median price in gold now, base year = 100: "
    median_text = ("No median yet: no capital of the group has a price index." if median is None else
                   f"{lead}the typical apartment costs {100 - median}% less gold than then." if median < 100 else
                   f"{lead}the typical apartment costs {median - 100}% more gold than then." if median > 100 else
                   f"{lead}as much gold as then.")
    city_block = ""
    if city is not None:
        value = view["city_value"]
        city_block = (f"<div style='{rule}'></div><div style='{eyebrow}'>HIGHLIGHTED · {city.upper()}</div>"
                      "<div style='height:36px;margin-top:6px;font-size:14px;line-height:36px;color:#3E4B43;"
                      "white-space:nowrap;overflow:hidden;'>"
                      + ("No price index" if value is None else
                         f"<span style='font-size:26px;font-weight:600;line-height:1;color:#1F3A2E;'>{value:.0f}</span>&nbsp; price in gold now")
                      + "</div><div style='height:18px;font-size:12px;line-height:18px;color:#5E6B62;white-space:nowrap;"
                      "overflow:hidden;'>"
                      + ("" if value is None else f"{view['city_base']} · {view['city_confidence']} confidence") + "</div>")
    tier_phrase = "OFFICIAL DATA" if tier == "Official" else "ALL DATA"
    count = "–" if not view["ranked"] else f"{view['cheaper']} of {view['ranked']}"
    return (RESET + f"<div style='{ROOT}padding-top:8px;background:transparent;'>"
            f"<div style='{eyebrow}'>{group.upper()} · {tier_phrase}</div>"
            f"<div style='{number}margin-top:10px;color:#1F3A2E;'>{count}</div>"
            f"<div style='{text}'>{words} with a price index, where a 70 m² apartment now costs less gold than in its base year.</div>"
            f"<div style='{rule}'></div>"
            f"<div style='{number}color:#B08D57;'>{'–' if median is None else median}</div>"
            f"<div style='{text}'>{median_text}</div>"
            + city_block +
            f"<div style='{rule}'></div>"
            "<div style='height:62px;overflow:hidden;font-size:12px;line-height:1.45;color:#5E6B62;'>"
            "<b style='color:#1E2B24;font-weight:600;'>How to read.</b> Price in gold = the apartment\u2019s € index ÷ gold\u2019s € index. "
            "Below 100, the apartment costs less gold than in its base year.</div></div>")


def chart_rows(view: dict, tier: str) -> list[dict]:
    """The rows Deneb receives: one per quarter, with the measures of the spec's description."""
    rows = []
    for quarter, apartment in view["apartment"].items():
        rows.append({"QuarterStart": int(quarter.timestamp() * 1000), "P1 chart: apartment": float(apartment),
                     "P1 chart: gold": float(view["gold"][quarter]), "P1 chart: series": view["series"],
                     "P1 chart: title": f"Apartment € index vs gold € index · {view['series']} · {view['base_year']} average = 100",
                     "P1 chart: source": view.get("source", ""), "P1 chart: confidence": view.get("confidence", ""),
                     "Data tier label": tier})
    return rows


def chart(rect: tuple[int, int, int, int], rows: list[dict]) -> str:
    spec = dict(SPEC, data={"values": rows})
    x, y, w, h = rect
    doc = ("<!DOCTYPE html><html><head><meta charset='utf-8'>"
           "<script src='https://cdn.jsdelivr.net/npm/vega@5'></script>"
           "<script src='https://cdn.jsdelivr.net/npm/vega-lite@5'></script>"
           "<script src='https://cdn.jsdelivr.net/npm/vega-embed@6'></script>"
           "<style>html,body{margin:0;height:100%;background:transparent}#v{width:100%;height:100%}</style></head>"
           f"<body><div id='v'></div><script>vegaEmbed('#v', {json.dumps(spec)}, {{actions:false, renderer:'svg'}});"
           "</script></body></html>")
    return (f"<iframe style='position:absolute;left:{x}px;top:{y}px;width:{w}px;height:{h}px;border:0;' "
            f"allowtransparency='true' srcdoc=\"{html.escape(doc, quote=True)}\"></iframe>")


def placeholder(rect, inner: str, style: str = "") -> str:
    x, y, w, h = rect
    return (f"<div style='position:absolute;left:{x}px;top:{y}px;width:{w}px;height:{h}px;box-sizing:border-box;"
            f"font-family:Segoe UI,sans-serif;{style}'>{inner}</div>")


def slicers(tier: str, group: str, city: str | None) -> str:
    def half(label: str, on: bool) -> str:
        colours = "background:#1F3A2E;color:#F5F1E8;font-weight:600;" if on else "color:#1E2B24;"
        return (f"<div style='flex:1;display:flex;align-items:center;justify-content:center;font-size:13px;{colours}'>"
                f"{label}</div>")
    toggle = placeholder(TOGGLE, half("Official", tier == "Official") + half("All data", tier == "All data"),
                         "display:flex;overflow:hidden;border:1px solid #1F3A2E;border-radius:18px;background:#FFFDF8;")
    dropdown = ("display:flex;align-items:center;justify-content:space-between;padding:0 14px;font-size:13px;"
                "color:#1E2B24;background:#FFFDF8;border:1px solid #E3DCCB;border-radius:18px;")
    group_box = placeholder(GROUP, f"<span>{group}</span><span style='color:#5E6B62'>▾</span>", dropdown)
    x, y, w, _ = CITY_SLICER
    city_box = (placeholder((x, y, w, 20), "Highlight a capital", "font-size:12px;color:#5E6B62;line-height:20px;")
                + placeholder((x, y + 26, w, 36), f"<span>{city or 'All'}</span><span style='color:#5E6B62'>▾</span>",
                              dropdown))
    return toggle + group_box + city_box


def main() -> int:
    data_result = ch.v11_recompute(None)
    gold_date = ch.recompute(None)["gold"]["week_date"]
    eyebrow, question = r0.frame_questions()[1]
    failed = []
    for slug, tier, group, city in VIEWS:
        view = ch.v11_page1(data_result["inputs"], data_result, tier, group, city)
        blocks = {"header": (HEADER, r0.frame_header(eyebrow, question, view["answer"])),
                  "panel": (PANEL, panel(view, tier, group, city)),
                  "conclusion": (CONCLUSION, conclusion(view)),
                  "footer": (FOOTER, r0.frame_footer(gold_date, "Official data" if tier == "Official" else "All data"))}
        check_styles([fragment for _, fragment in blocks.values()])
        parts = "".join(frame(name, rect, fragment) for name, (rect, fragment) in blocks.items())
        found = overflows(page(1440, 810, "", parts, STRICT_CHECK), (1440, 810))
        print(f"{slug}: {len(blocks)} HTML blocks, " + ("none taller than its visual, no text cut" if not found
                                                         else f"{len(found)} problem(s)"))
        failed += [f"{slug} | {line}" for line in found]
        if not found:
            full = parts + chart(CHART, chart_rows(view, tier)) + slicers(tier, group, city)
            screenshot(page(1440, 810, "", full), HERE / f"page-1_{slug}.png", (1440, 810))
    if failed:
        sys.exit("Render failed:\n  " + "\n  ".join(failed))
    return 0


if __name__ == "__main__":
    sys.exit(main())
