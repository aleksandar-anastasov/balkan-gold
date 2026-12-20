"""Draws the Home page background: a dot-matrix map of Southeast Europe with the 11 capitals.

Data: Natural Earth 1:110m countries (public domain). No internal borders are drawn.
Writes powerbi/assets/bg_home.png (2880x1620, for a 1440x810 canvas)
and powerbi/assets/bg_home_phone.png (crop for the phone layout).
"""
import json, math, sys, urllib.request
from pathlib import Path
from shapely.geometry import shape, Point
from shapely.ops import unary_union
from shapely.prepared import prep
import cairosvg

NE_URL = "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_110m_admin_0_countries.geojson"
OUT = Path(__file__).resolve().parents[1] / "powerbi" / "assets"
REGION = {"Bulgaria", "Greece", "Albania", "Croatia", "Slovenia", "Bosnia and Herz.", "North Macedonia",
          "Serbia", "Montenegro", "Kosovo", "Romania"}
CAPITALS = {  # lon, lat, label dx, label dy
    "Ljubljana": (14.51, 46.06, -84, 0), "Zagreb": (15.98, 45.81, 12, -8), "Belgrade": (20.46, 44.82, 12, 4),
    "Bucharest": (26.10, 44.43, 12, 4), "Sarajevo": (18.41, 43.86, -76, 4), "Podgorica": (19.26, 42.44, -86, 12),
    "Pristina": (21.17, 42.67, 12, -10), "Sofia": (23.32, 42.70, 12, 4), "Skopje": (21.43, 42.00, 10, 20),
    "Tirana": (19.82, 41.33, -58, 12), "Athens": (23.73, 37.98, 12, 4)}
W, H, STEP = 1440, 810, 10
LON0, LON1, LAT0, LAT1 = -11, 33.4, 32.3, 50.6
IVORY, FOREST = "#F6F1E8", "#1E3A2F"
FONT = "Segoe UI, Inter, DejaVu Sans"
STRIP_TOP = 610  # the map fades out above the number strip

def main():
    gj = json.load(urllib.request.urlopen(NE_URL, timeout=60))
    region, other = [], []
    for f in gj["features"]:
        (region if f["properties"]["NAME"] in REGION else other).append(shape(f["geometry"]))
    reg, oth = prep(unary_union(region)), prep(unary_union(other))
    k = math.cos(math.radians((LAT0 + LAT1) / 2))
    s = min(W / ((LON1 - LON0) * k), H / (LAT1 - LAT0))
    to_xy = lambda lon, lat: ((lon - LON0) * k * s, (LAT1 - lat) * s)
    to_ll = lambda x, y: (LON0 + x / (k * s), LAT1 - y / s)
    parts = []
    for y in range(5, H, STEP):
        vfade = 1.0 if y < STRIP_TOP - 60 else max(0.0, (STRIP_TOP - y) / 60)
        for x in range(5, W, STEP):
            hfade = min(1, max(0, (x - 430) / 420))
            p = Point(*to_ll(x, y))
            if reg.contains(p):
                op = (0.12 + 0.33 * hfade) * vfade; r, col = 2.4, "#B8924A"
            elif oth.contains(p):
                op = (0.06 + 0.22 * hfade) * vfade; r, col = 1.8, "#B9A57E"
            else:
                continue
            if op > 0.01:
                parts.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{col}" opacity="{op:.2f}"/>')
    for name, (lon, lat, dx, dy) in CAPITALS.items():
        x, y = to_xy(lon, lat)
        parts.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="5.5" fill="{FOREST}" stroke="{IVORY}" stroke-width="2"/>')
        for fill, extra in ((IVORY, f' stroke="{IVORY}" stroke-width="6" stroke-linejoin="round"'), (FOREST, "")):
            parts.append(f'<text x="{x+dx:.0f}" y="{y+dy:.0f}" font-size="16" font-weight="600" fill="{fill}"{extra} font-family="{FONT}">{name}</text>')
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">'
           f'<rect width="{W}" height="{H}" fill="{IVORY}"/>' + "".join(parts) + "</svg>")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "bg_home.svg").write_text(svg, encoding="utf-8")
    cairosvg.svg2png(bytestring=svg.encode(), write_to=str(OUT / "bg_home.png"), output_width=W * 2)
    phone = svg.replace(f'viewBox="0 0 {W} {H}" width="{W}" height="{H}"', 'viewBox="720 90 620 560" width="620" height="560"')
    cairosvg.svg2png(bytestring=phone.encode(), write_to=str(OUT / "bg_home_phone.png"), output_width=1240)
    print("written:", *(p.name for p in OUT.glob("bg_home*")))

if __name__ == "__main__":
    sys.exit(main())
