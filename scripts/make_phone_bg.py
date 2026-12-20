"""Phone background for Home with room for the brand row: bg_home_phone.png under an ivory band.

The phone layout puts the 2DATAiL mark and the "Updated" pill above the map. Power BI draws a mobile background
image from the top of the canvas and cannot offset it, so the band is part of the image: 56 px of the 360 px phone
canvas (193 px at the image's 1240 px width), in the map's own ivory. Run by hand after scripts/make_map.py, like it;
not part of the weekly run. Pillow comes with cairosvg (requirements.txt).

Writes powerbi/assets/bg_home_phone_v2.png.
"""
import sys
from pathlib import Path

from PIL import Image

ASSETS = Path(__file__).resolve().parents[1] / "powerbi" / "assets"
PHONE_WIDTH, BAND = 360, 56  # canvas px
IVORY = (246, 241, 232)  # #F6F1E8, the map's ground


def main() -> int:
    source = Image.open(ASSETS / "bg_home_phone.png").convert("RGB")
    band = round(BAND * source.width / PHONE_WIDTH)
    target = Image.new("RGB", (source.width, source.height + band), IVORY)
    target.paste(source, (0, band))
    target.save(ASSETS / "bg_home_phone_v2.png", optimize=True)
    print(f"Wrote bg_home_phone_v2.png: {target.width} x {target.height} ({band} px band)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
