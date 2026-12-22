"""Mirror of Home's section 1 (Gold or apartment?): the side panel, the note under the ranked list, the conclusion,
and the Deneb chart (powerbi/deneb/lines-gold-or-apartment.json drawn with Vega-Lite from jsDelivr, as Deneb bundles
it, on the rows Deneb receives). Used by powerbi/preview/render_home.py.
"""

from __future__ import annotations

import html
import json
import sys

import render_page0 as r0
from render_page0 import ROOT, RESET, ch

SPEC = json.loads((r0.ROOT_DIR / "powerbi" / "deneb" / "lines-gold-or-apartment.json").read_text(encoding="utf-8"))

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


def panel(view: dict, tier: str, group: str) -> str:
    eyebrow = ("height:16px;font-size:12px;font-weight:600;line-height:16px;letter-spacing:2px;color:#B08D57;"
               "white-space:nowrap;overflow:hidden;")
    words = "capitals" if group == "All capitals" else f"capitals in \u201c{group}\u201d"
    median = None if not view["ranked"] else ch.signed_int(ch.dax_round(view["median"]) - 100) + "%"
    tier_phrase = "OFFICIAL DATA" if tier == "Official" else "ALL DATA"
    count = "–" if not view["ranked"] else f"{view['cheaper']} of {view['ranked']}"
    return (RESET + f"<div style='{ROOT}padding-top:4px;background:transparent;'>"
            f"<div style='{eyebrow}'>{group.upper()} · {tier_phrase}</div>"
            "<div style='height:49px;margin-top:8px;font-family:Segoe UI Variable Display,Segoe UI,system-ui,sans-serif;font-size:40px;font-weight:600;line-height:1.1;letter-spacing:-0.3px;"
            f"white-space:nowrap;color:#1F3A2E;'>{count}</div>"
            "<div style='height:41px;margin-top:4px;overflow:hidden;font-size:14px;line-height:1.45;color:#3E4B43;'>"
            f"{words} where a 70 m² apartment now costs less gold than in its base year.</div>"
            "<div style='height:0;border-top:1px solid #D9CFBC;margin:14px 0;'></div>"
            "<div style='height:28px;font-size:14px;line-height:28px;color:#3E4B43;white-space:nowrap;overflow:hidden;'>"
            "<span style='font-family:Segoe UI Variable Display,Segoe UI,system-ui,sans-serif;font-size:20px;font-weight:600;line-height:1;color:#B08D57;'>"
            f"{'–' if median is None else median}</span>&nbsp; median change in gold since the base year</div>"
            f"<div style='{eyebrow}margin-top:14px;'>PRICE IN GOLD BY CAPITAL</div></div>")


def list_note(view: dict) -> str:
    not_ranked = view.get("not_ranked")
    return (RESET + f"<div style='{ROOT}font-size:12px;line-height:1.45;color:#5E6B62;background:transparent;'>"
            "<div><b style='color:#1E2B24;font-weight:600;'>Click a capital</b> to highlight it; click it again for the median.</div>"
            + (f"<div style='margin-top:4px;'>Not ranked: {not_ranked}.</div>" if not_ranked else "")
            + "<div style='margin-top:4px;'>Below 100: the apartment costs less gold than in its base year.</div></div>")


def chart_rows(view: dict, tier: str) -> list[dict]:
    """The rows Deneb receives: one per quarter, with the measures of the spec's description."""
    rows = []
    for quarter, apartment in view["apartment"].items():
        rows.append({"QuarterStart": quarter.strftime("%Y/%m/%d"),  # local midnight, as Deneb passes Power BI dates
                     "P1 chart: apartment": float(apartment),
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
