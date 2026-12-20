"""Render previews of page 0 (Home): desktop 1440x810 and phone, in headless Chrome.

The HTML Content visuals are rebuilt in Python with the same markup as their DAX measures and filled with the values
qa/check_headlines.py recomputes independently from data/processed. Each is drawn in its own iframe at its real size,
as the visual draws it, over the canvas background (powerbi/assets/bg_home.png, bg_home_phone.png). The invisible
navigation buttons are not drawn; a second image of each layout outlines them, to check they sit on the text.

Before rendering, every inline style and <style> block used here is looked up in powerbi/dax/measures.dax: one that
is missing means this mirror and the measures have drifted apart, and the script stops.

Usage: python powerbi/preview/render_page0.py   (writes powerbi/preview/page-0_*.png)
"""

from __future__ import annotations

import base64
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
ASSETS = ROOT / "powerbi" / "assets"
CHROME_PATHS = [Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
                Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")]

# Positions (x, y, width, height), as in powerbi/page-0.md.
DESKTOP = {"top links": (1136, 28, 248, 24), "intro": (56, 188, 760, 330), "strip": (56, 626, 1328, 148),
           "footnote": (56, 784, 1328, 18)}
DESKTOP_BUTTONS = {"Questions": (1136, 28, 92, 24), "Cities": (1248, 28, 60, 24), "Sources": (1328, 28, 56, 24),
                   "Explore the answers": (56, 466, 248, 48), "or pick a city": (328, 466, 132, 48),
                   "Answer 1": (56, 750, 140, 24), "Answer 2": (530, 750, 140, 24), "Answer 3": (973, 750, 140, 24)}
PHONE_WIDTH, PHONE_HEIGHT, PHONE_MAP_HEIGHT = 360, 1040, 325
PHONE = {"intro": (12, 312, 336, 206), "strip": (12, 542, 336, 432), "footnote": (12, 986, 336, 40)}
PHONE_BUTTONS = {"Explore the answers": (12, 474, 212, 44), "or pick a city": (236, 474, 112, 44),
                 "Answer 1": (12, 650, 140, 24), "Answer 2": (12, 794, 140, 24), "Answer 3": (12, 938, 140, 24)}

STYLE = ("<style>.bh-up{animation:bhUp .7s cubic-bezier(.2,.7,.2,1) both}"
         "@keyframes bhUp{from{opacity:0;transform:translateY(12px)}to{opacity:1;transform:none}}"
         "@media (prefers-reduced-motion:reduce){.bh-up{animation:none}}"
         "@media (max-width:720px){.bh-h1{font-size:28px!important;height:62px!important;margin-top:12px!important;"
         "letter-spacing:-0.3px!important}"
         ".bh-sub{font-size:14px!important;height:44px!important;max-width:none!important;margin-top:12px!important}"
         ".bh-act{margin-top:16px!important;height:44px!important}.bh-pill{width:212px!important;height:44px!important;"
         "font-size:15px!important}"
         ".bh-link{width:112px!important;margin-left:12px!important}"
         ".bh-strip{display:block!important;border-top:0!important}"
         ".bh-col{height:132px!important;padding:16px 0 0 0!important;border-left:0!important;"
         "border-top:1px solid #D9CFBC!important;margin-bottom:12px!important}"
         ".bh-num{font-size:32px!important}.bh-arrow{left:0!important}}</style>")


def intro() -> str:
    return (STYLE + "<div class='bh-up' style='font-family:Segoe UI,sans-serif;box-sizing:border-box;min-height:100vh;"
            "background:transparent;'>"
            "<div style='height:16px;line-height:16px;font-size:13px;font-weight:600;letter-spacing:2.5px;color:#B08D57;'>"
            "11 BALKAN CAPITALS · 2010 TO TODAY</div>"
            "<div class='bh-h1' style='height:136px;margin-top:20px;font-size:64px;font-weight:600;line-height:1.06;"
            "letter-spacing:-1px;color:#1F3A2E;'>What does a Balkan<br>apartment really cost?</div>"
            "<div class='bh-sub' style='height:54px;margin-top:20px;max-width:560px;font-size:18px;line-height:1.5;"
            "color:#3E4B43;'>One 70 m² apartment, priced in gold, in euros and in years of salary, in 11 capitals. "
            "Updated every week.</div>"
            "<div class='bh-act' style='display:flex;height:48px;margin-top:32px;'>"
            "<div class='bh-pill' style='box-sizing:border-box;width:248px;height:48px;display:flex;align-items:center;"
            "justify-content:center;border-radius:24px;background:#1F3A2E;color:#F5F1E8;font-size:16px;font-weight:600;'>"
            "Explore the answers →</div>"
            "<div class='bh-link' style='box-sizing:border-box;width:132px;margin-left:24px;display:flex;align-items:center;"
            "font-size:15px;color:#1F3A2E;text-decoration:underline;text-underline-offset:4px;'>or pick a city</div>"
            "</div></div>")


def top_links() -> str:
    link = "display:flex;align-items:center;justify-content:center;font-size:14px;font-weight:600;color:#1F3A2E;"
    dot = "width:20px;display:flex;align-items:center;justify-content:center;color:#B9A57E;"
    return ("<div style='font-family:Segoe UI,sans-serif;box-sizing:border-box;min-height:100vh;display:flex;"
            "background:transparent;'>"
            f"<div style='width:92px;{link}'>Questions</div><div style='{dot}'>·</div>"
            f"<div style='width:60px;{link}'>Cities</div><div style='{dot}'>·</div>"
            f"<div style='width:56px;{link}'>Sources</div></div>")


def strip(home: dict) -> str:
    column = ("position:relative;box-sizing:border-box;height:148px;padding:22px 0 0 32px;"
              "border-left:1px solid #D9CFBC;")
    number = "font-size:40px;font-weight:600;line-height:1.1;color:#1F3A2E;letter-spacing:-0.5px;"
    line = "font-size:14px;line-height:1.45;color:#3E4B43;margin-top:8px;max-width:380px;"
    arrow = ("position:absolute;left:32px;bottom:0;width:140px;height:24px;display:flex;align-items:center;"
             "font-size:13px;font-weight:600;color:#B08D57;")

    def col(n: int, first: bool) -> str:
        extra = "padding-left:0;border-left:0;" if first else ""
        return (f"<div class='bh-col' style='{column}{extra}'><div class='bh-num' style='{number}'>{home[f'number_{n}']}</div>"
                f"<div style='{line}'>{home[f'line_{n}']}</div><div class='bh-arrow' style='{arrow}"
                f"{'left:0;' if first else ''}'>See the answer →</div></div>")

    return (STYLE + "<div class='bh-strip bh-up' style='animation-delay:.25s;font-family:Segoe UI,sans-serif;"
            "box-sizing:border-box;min-height:100vh;display:grid;grid-template-columns:442px 443px 443px;"
            "border-top:1px solid #D9CFBC;background:transparent;'>" + col(1, True) + col(2, False) + col(3, False)
            + "</div>")


def footnote(gold_date) -> str:
    return ("<div style='font-family:Segoe UI,sans-serif;box-sizing:border-box;min-height:100vh;display:flex;"
            "align-items:center;font-size:11px;color:#7A857D;background:transparent;'>"
            f"Official data, updated weekly · gold to {gold_date.day} {gold_date:%b %Y} · Gold: National Bank of Romania, "
            "converted to € per kg · Non-commercial project</div>")


def check_styles(fragments: list[str]) -> None:
    """Every inline style and <style> block of the mirror must exist in measures.dax, read with its string
    concatenations joined; style values built from a VAR are checked declaration by declaration."""
    joined = re.sub(r'"\s*&\s*"', "", MEASURES)
    missing = [block for fragment in fragments for block in re.findall(r"<style>.*?</style>", fragment)
               if block not in joined]
    for fragment in fragments:
        for style in re.findall(r"style='([^']*)'", fragment):
            pieces = [p + ";" for p in style.split(";") if p and not p.startswith("animation-delay")]
            missing += [f"{piece} (in {style})" for piece in pieces if piece not in joined]
    if missing:
        sys.exit("Not found in measures.dax (mirror and measures differ):\n  " + "\n  ".join(sorted(set(missing))))


def frame(rect: tuple[int, int, int, int], inner: str) -> str:
    x, y, w, h = rect
    doc = ("<!DOCTYPE html><html><head><meta charset='utf-8'><style>html,body{margin:0;padding:0;overflow:hidden;"
           "background:transparent;}</style></head><body>" + inner + "</body></html>")
    return (f"<iframe style='position:absolute;left:{x}px;top:{y}px;width:{w}px;height:{h}px;border:0;' "
            f"allowtransparency='true' srcdoc=\"{html.escape(doc, quote=True)}\"></iframe>")


def outlines(buttons: dict) -> str:
    return "".join(f"<div style='position:absolute;left:{x}px;top:{y}px;width:{w}px;height:{h}px;box-sizing:border-box;"
                   f"border:1.5px dashed #C0392B;'></div>" for x, y, w, h in buttons.values())


def page(width: int, height: int, background: str, parts: str) -> str:
    return ("<!DOCTYPE html><html><head><meta charset='utf-8'><style>html,body{margin:0;padding:0;}</style></head>"
            f"<body><div style='position:relative;width:{width}px;height:{height}px;background:#F5F1E8 {background};"
            f"overflow:hidden;'>{parts}</div></body></html>")


def data_uri(path: Path) -> str:
    return "data:image/png;base64," + base64.b64encode(path.read_bytes()).decode()


def screenshot(doc: str, target: Path, size: tuple[int, int]) -> None:
    chrome = next((p for p in CHROME_PATHS if p.exists()), None)
    if chrome is None:
        sys.exit("No Chrome or Edge found for the headless render.")
    with tempfile.TemporaryDirectory() as tmp:
        source = Path(tmp) / "page.html"
        source.write_text(doc, encoding="utf-8")
        # The fade-up ends within 1 s; the virtual time budget lets it finish before the capture.
        subprocess.run([str(chrome), "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1",
                        f"--window-size={size[0]},{size[1]}", "--virtual-time-budget=3000", f"--user-data-dir={tmp}/profile",
                        f"--screenshot={target}", source.as_uri()], check=True, capture_output=True, timeout=120)
    print(f"Wrote {target}")


def main() -> int:
    home = ch.v11_home(ch.v11_recompute(None))
    gold_date = ch.recompute(None)["gold"]["week_date"]
    blocks = {"top links": top_links(), "intro": intro(), "strip": strip(home), "footnote": footnote(gold_date)}
    check_styles(list(blocks.values()))

    desktop = "".join(frame(DESKTOP[name], fragment) for name, fragment in blocks.items())
    background = f"url({data_uri(ASSETS / 'bg_home.png')}) 0 0 / 1440px 810px no-repeat"
    for suffix, extra in (("", ""), ("_buttons", outlines(DESKTOP_BUTTONS))):
        screenshot(page(1440, 810, background, desktop + extra), HERE / f"page-0_desktop{suffix}.png", (1440, 810))

    phone = "".join(frame(PHONE[name], blocks[name]) for name in PHONE)
    background = f"url({data_uri(ASSETS / 'bg_home_phone.png')}) 0 0 / {PHONE_WIDTH}px {PHONE_MAP_HEIGHT}px no-repeat"
    for suffix, extra in (("", ""), ("_buttons", outlines(PHONE_BUTTONS))):
        screenshot(page(PHONE_WIDTH, PHONE_HEIGHT, background, phone + extra), HERE / f"page-0_phone{suffix}.png",
                   (PHONE_WIDTH, PHONE_HEIGHT))
    return 0


if __name__ == "__main__":
    sys.exit(main())
