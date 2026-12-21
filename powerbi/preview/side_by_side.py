"""Put each approved Home mockup next to the matching part of the current preview, for a visual comparison.

Writes, mockup on the left and preview on the right, both 1440 px wide:
  home_vs_mockup.png                 first screen (y 0 to 810) against mockup_home_final.png;
  home_vs_mockup_questions_official.png  the questions section (y 810 to 1510), Official, against
                                     mockup_questions_official.png;
  home_vs_mockup_questions_alldata.png   the same with All data (home_questions_all-data.png) against
                                     mockup_questions_alldata.png.

Run after render_home.py.
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
WIDTH, LABEL, GAP = 1440, 40, 24
# (output, mockup, preview, crop of the preview in page px or None for the whole image)
PAIRS = [
    ("home_vs_mockup.png", "mockup_home_final.png", "home_desktop.png", (0, 810)),
    ("home_vs_mockup_questions_official.png", "mockup_questions_official.png", "home_desktop.png", (810, 1510)),
    ("home_vs_mockup_questions_alldata.png", "mockup_questions_alldata.png", "home_questions_all-data.png", None),
]


def scaled(image: Image.Image) -> Image.Image:
    return image.resize((WIDTH, round(image.height * WIDTH / image.width)), Image.LANCZOS)


def pair(output: str, mockup_name: str, preview_name: str, band: tuple[int, int] | None) -> bool:
    mockup_path, preview_path = HERE / mockup_name, HERE / preview_name
    for path in (mockup_path, preview_path):
        if not path.exists():
            print(f"Missing powerbi/preview/{path.name}: {output} not written.", file=sys.stderr)
            return False
    mockup = scaled(Image.open(mockup_path).convert("RGB"))
    preview = scaled(Image.open(preview_path).convert("RGB"))
    if band:
        preview = preview.crop((0, band[0], WIDTH, band[1]))
    else:
        mockup = mockup.crop((0, 0, WIDTH, min(mockup.height, preview.height)))
    if band and mockup.height > band[1] - band[0]:
        mockup = mockup.crop((0, 0, WIDTH, band[1] - band[0]))
    height = max(mockup.height, preview.height)
    canvas = Image.new("RGB", (2 * WIDTH + GAP, height + LABEL), "#FFFFFF")
    draw = ImageDraw.Draw(canvas)
    font_path = Path("C:/Windows/Fonts/segoeui.ttf")
    font = ImageFont.truetype(str(font_path), 22) if font_path.exists() else ImageFont.load_default()
    draw.text((8, 8), f"Mockup ({mockup_name})", fill="#1E2B24", font=font)
    draw.text((WIDTH + GAP + 8, 8), f"Preview ({preview_name}" + (f", y {band[0]} to {band[1]})" if band else ")"),
              fill="#1E2B24", font=font)
    canvas.paste(mockup, (0, LABEL))
    canvas.paste(preview, (WIDTH + GAP, LABEL))
    canvas.save(HERE / output)
    print(f"Wrote {HERE / output}")
    return True


def main() -> int:
    written = [pair(*spec) for spec in PAIRS]
    return 0 if all(written) else 2


if __name__ == "__main__":
    sys.exit(main())
