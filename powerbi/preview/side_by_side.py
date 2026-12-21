"""Put the approved Home mockup and the current preview side by side, for a visual comparison.

Writes powerbi/preview/home_vs_mockup.png: mockup on the left, the first 1440 × 1320 px of the Home preview
(first screen, strip and questions) on the right, both scaled to 1440 px wide.
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
MOCKUP = HERE / "mockup_home_final.png"
PREVIEW = HERE / "home_desktop.png"
OUT = HERE / "home_vs_mockup.png"
WIDTH, FIRST_SCREENS = 1440, 1320  # page px: first screen + strip + questions
LABEL, GAP = 40, 24


def scaled(image: Image.Image) -> Image.Image:
    return image.resize((WIDTH, round(image.height * WIDTH / image.width)), Image.LANCZOS)


def main() -> int:
    for path in (MOCKUP, PREVIEW):
        if not path.exists():
            print(f"Missing {path.relative_to(HERE.parent.parent)}: nothing to compare.", file=sys.stderr)
            return 2
    mockup = scaled(Image.open(MOCKUP).convert("RGB"))
    preview = scaled(Image.open(PREVIEW).convert("RGB"))
    preview = preview.crop((0, 0, WIDTH, min(preview.height, round(FIRST_SCREENS * preview.width / 1440))))
    height = max(mockup.height, preview.height)
    canvas = Image.new("RGB", (2 * WIDTH + GAP, height + LABEL), "#FFFFFF")
    draw = ImageDraw.Draw(canvas)
    font = ImageFont.truetype("segoeui.ttf", 22) if Path("C:/Windows/Fonts/segoeui.ttf").exists() else ImageFont.load_default()
    draw.text((8, 8), "Mockup (mockup_home_final.png)", fill="#1E2B24", font=font)
    draw.text((WIDTH + GAP + 8, 8), "Preview (home_desktop.png)", fill="#1E2B24", font=font)
    canvas.paste(mockup, (0, LABEL))
    canvas.paste(preview, (WIDTH + GAP, LABEL))
    canvas.save(OUT)
    print(f"Wrote {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
