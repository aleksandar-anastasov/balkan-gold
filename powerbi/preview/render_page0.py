"""Render previews of page 0 (Home): desktop 1440x810 and phone, in headless Chrome.

The HTML Content visuals are rebuilt in Python with the same markup as their DAX measures and filled with the values
qa/check_headlines.py recomputes independently from data/processed. Each is drawn in its own iframe at its real size,
as the visual draws it, over the canvas background (powerbi/assets/bg_home.png, bg_home_phone.png). The invisible
navigation buttons are not drawn; a second image of each layout outlines them, to check they sit on the text.

Each block sits in the HTML Content visual's own wrapper (see frame()); the render fails, writing no image, if any
element of any block is taller than its box (scrollHeight > clientHeight) during the fade-up or after it, since
that is a scrollbar in Power BI.

Before rendering, every inline style and <style> block used here is looked up in powerbi/dax/measures.dax: one that
is missing means this mirror and the measures have drifted apart, and the script stops.

Usage: python powerbi/preview/render_page0.py   (writes powerbi/preview/page-0_*.png)
"""

from __future__ import annotations

import base64
import html
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT_DIR = HERE.parents[1]
sys.path.insert(0, str(ROOT_DIR / "qa"))
import check_headlines as ch  # noqa: E402

MEASURES = (ROOT_DIR / "powerbi" / "dax" / "measures.dax").read_text(encoding="utf-8")
ASSETS = ROOT_DIR / "powerbi" / "assets"
CHROME_PATHS = [Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
                Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")]

# Positions (x, y, width, height), as in powerbi/page-0.md.
DESKTOP = {"brand": (56, 24, 360, 32), "top links": (1136, 28, 248, 24), "intro": (56, 188, 760, 330), "strip": (56, 626, 1328, 148),
           "footnote": (56, 784, 1328, 18)}
DESKTOP_BUTTONS = {"Questions": (1136, 28, 92, 24), "Cities": (1248, 28, 60, 24), "Sources": (1328, 28, 56, 24),
                   "Explore the answers": (56, 466, 248, 48), "or pick a city": (328, 466, 132, 48),
                   "Answer 1": (56, 750, 140, 24), "Answer 2": (530, 750, 140, 24), "Answer 3": (973, 750, 140, 24)}
# Phone: the brand row on top, the map below it (bg_home_phone_v2.png, the map with a 56 px ivory band above it).
PHONE_WIDTH, PHONE_HEIGHT, PHONE_MAP_HEIGHT = 360, 1096, 381
PHONE = {"brand": (12, 12, 336, 32), "intro": (12, 368, 336, 206), "strip": (12, 598, 336, 432),
         "footnote": (12, 1042, 336, 40)}
PHONE_BUTTONS = {"Explore the answers": (12, 530, 212, 44), "or pick a city": (236, 530, 112, 44),
                 "Answer 1": (12, 706, 140, 24), "Answer 2": (12, 850, 140, 24), "Answer 3": (12, 994, 140, 24)}

STYLE = ("<style>.bh-up{transform-origin:0 0;animation:bhUp .7s cubic-bezier(.2,.7,.2,1) both}"
         "@keyframes bhUp{from{opacity:0;transform:scale(.985)}to{opacity:1;transform:none}}"
         "@media (prefers-reduced-motion:reduce){.bh-up{animation:none}}"
         "@media (max-width:720px){.bh-h1{font-size:28px!important;height:64px!important;margin-top:10px!important;"
         "letter-spacing:-0.3px!important}"
         ".bh-sub{font-size:14px!important;height:44px!important;max-width:none!important;margin-top:12px!important}"
         ".bh-act{margin-top:16px!important;height:44px!important}.bh-pill{width:212px!important;height:44px!important;"
         "font-size:15px!important}"
         ".bh-link{width:112px!important;margin-left:12px!important}"
         ".bh-strip{border-top:0!important}.bh-grid{display:block!important}"
         ".bh-col{height:132px!important;padding:16px 0 0 0!important;border-left:0!important;"
         "border-top:1px solid #D9CFBC!important;margin-bottom:12px!important}"
         ".bh-num{font-size:32px!important;height:39px!important}.bh-arrow{left:0!important}}</style>")
RESET = "<style>html,body{margin:0;padding:0;overflow:hidden}#htmlViewer{overflow:hidden}</style>"
ROOT = "font-family:Segoe UI,sans-serif;box-sizing:border-box;height:100vh;overflow:hidden;margin:0;"


def intro() -> str:
    return (STYLE + RESET + f"<div style='{ROOT}background:transparent;'><div class='bh-up'>"
            "<div style='height:16px;line-height:16px;font-size:13px;font-weight:600;letter-spacing:2.5px;color:#B08D57;'>"
            "11 BALKAN CAPITALS · 2010 TO TODAY</div>"
            "<div class='bh-h1' style='height:144px;margin-top:20px;font-size:64px;font-weight:600;line-height:1.06;"
            "letter-spacing:-1px;color:#1F3A2E;'>What does a Balkan<br>apartment really cost?</div>"
            "<div class='bh-sub' style='height:54px;margin-top:16px;max-width:560px;font-size:18px;line-height:1.5;"
            "color:#3E4B43;overflow:hidden;'>One 70 m² apartment, priced in gold, in euros and in years of salary, "
            "in 11 capitals. Updated every week.</div>"
            "<div class='bh-act' style='display:flex;height:48px;margin-top:28px;'>"
            "<div class='bh-pill' style='box-sizing:border-box;width:248px;height:48px;display:flex;align-items:center;"
            "justify-content:center;border-radius:24px;background:#1F3A2E;color:#F5F1E8;font-size:16px;font-weight:600;"
            "line-height:1.25;'>Explore the answers →</div>"
            "<div class='bh-link' style='box-sizing:border-box;width:132px;margin-left:24px;display:flex;align-items:center;"
            "font-size:15px;line-height:1.25;color:#1F3A2E;text-decoration:underline;text-underline-offset:4px;'>"
            "or pick a city</div></div></div></div>")


def brand(gold_date) -> str:
    """The 2DATAiL mark (powerbi/assets/2datail_mark.svg, its three shapes as drawn), wordmark and updated pill."""
    return (RESET + f"<div style='{ROOT}display:flex;align-items:center;background:transparent;'>"
            "<svg xmlns='http://www.w3.org/2000/svg' viewBox='218 112 322 376' width='24' height='28' "
            "style='display:block;flex:none;'>"
            "<path d='M228,122 H468 Q530,122 530,184 V270 H300 V318 H228 V262 Q228,222 268,222 H470 V170 H228 Z' fill='#1E3A2F'/>"
            "<path d='M228,318 H470 Q530,318 530,378 V418 Q530,478 470,478 H320 V430 H470 V366 H300 V478 H228 Z' fill='#A8864A'/>"
            "<rect x='372' y='222' width='12' height='48' fill='#F6F1E8'/></svg>"
            "<div style='flex:none;margin-left:10px;font-size:18px;font-weight:700;line-height:24px;letter-spacing:0.3px;"
            "white-space:nowrap;'><span style='color:#1E3A2F;'>2DATA</span><span style='color:#A8864A;'>iL</span></div>"
            "<div style='flex:none;box-sizing:border-box;height:26px;margin-left:18px;padding:0 12px 0 10px;display:flex;"
            "align-items:center;border:1px solid #D9CCB2;border-radius:13px;font-size:12px;line-height:16px;color:#3E4B43;"
            "white-space:nowrap;'><span style='width:7px;height:7px;border-radius:50%;background:#2E8B57;margin-right:7px;"
            f"flex:none;'></span>Updated {gold_date.day} {gold_date:%b %Y}</div></div>")


def top_links() -> str:
    link = "display:flex;align-items:center;justify-content:center;font-size:14px;font-weight:600;color:#1F3A2E;"
    dot = "width:20px;display:flex;align-items:center;justify-content:center;color:#B9A57E;"
    return (RESET + f"<div style='{ROOT}line-height:1.25;display:flex;background:transparent;'>"
            f"<div style='width:92px;{link}'>Questions</div><div style='{dot}'>·</div>"
            f"<div style='width:60px;{link}'>Cities</div><div style='{dot}'>·</div>"
            f"<div style='width:56px;{link}'>Sources</div></div>")


def strip(home: dict) -> str:
    # The root's 1 px top line is inside its 148 px, so each column is 147 px and the arrows end on the bottom edge.
    column = ("position:relative;box-sizing:border-box;height:147px;padding:22px 0 0 32px;"
              "border-left:1px solid #D9CFBC;")
    number = ("height:49px;font-size:40px;font-weight:600;line-height:1.1;white-space:nowrap;color:#1F3A2E;"
              "letter-spacing:-0.5px;")
    line = "height:41px;overflow:hidden;font-size:14px;line-height:1.45;color:#3E4B43;margin-top:8px;max-width:380px;"
    arrow = ("position:absolute;left:32px;bottom:0;width:140px;height:24px;display:flex;align-items:center;"
             "font-size:13px;font-weight:600;line-height:1.25;color:#B08D57;")

    def col(n: int, first: bool) -> str:
        extra = "padding-left:0;border-left:0;" if first else ""
        return (f"<div class='bh-col' style='{column}{extra}'><div class='bh-num' style='{number}'>{home[f'number_{n}']}</div>"
                f"<div style='{line}'>{home[f'line_{n}']}</div><div class='bh-arrow' style='{arrow}"
                f"{'left:0;' if first else ''}'>See the answer →</div></div>")

    return (STYLE + RESET + f"<div class='bh-strip' style='{ROOT}border-top:1px solid #D9CFBC;background:transparent;'>"
            "<div class='bh-grid bh-up' style='animation-delay:.25s;display:grid;grid-template-columns:442px 443px 443px;'>"
            + col(1, True) + col(2, False) + col(3, False) + "</div></div>")


def footnote(gold_date) -> str:
    return (RESET + f"<div style='{ROOT}line-height:1.45;display:flex;align-items:center;font-size:11px;color:#7A857D;"
            "background:transparent;'>"
            f"Official data, updated weekly · gold to {gold_date.day} {gold_date:%b %Y} · Gold: National Bank of Romania, "
            "converted to € per kg · Non-commercial project</div>")


# The frame of pages 1-8 (header 1000 x 80 and footer 1392 x 24, as in page-0.md section 6): not drawn, only checked
# for overflow, with every page's real eyebrow and question (dax/model-tables.tmdl) and a long answer sentence, which
# the header cuts to one line with an ellipsis.
FRAME_HEADER, FRAME_FOOTER = (24, 16, 1000, 80), (24, 772, 1392, 24)
LONG_ANSWER = ("In 9 of 9 capitals with a price index, a 70 m² apartment costs less gold than in 2010, and in most of them "
               "it also costs fewer years of net salary, though not everywhere and not by the same margin.")


def frame_questions() -> list[tuple[str, str]]:
    tables = (ROOT_DIR / "powerbi" / "dax" / "model-tables.tmdl").read_text(encoding="utf-8")
    return re.findall(r'\{ \d, "([^"]+)", "([^"]+)" \}', tables)


def frame_header(eyebrow: str, question: str, answer: str = LONG_ANSWER) -> str:
    return ("<style>.bg-in{animation:bgIn .5s ease-out both}@keyframes bgIn{from{opacity:0}to{opacity:1}}"
            "@media (prefers-reduced-motion:reduce){.bg-in{animation:none}}</style>"
            + RESET + f"<div style='{ROOT}display:flex;flex-direction:column;justify-content:center;'><div class='bg-in'>"
            "<div style='height:16px;font-size:12px;font-weight:600;line-height:16px;letter-spacing:2px;color:#B08D57;"
            f"white-space:nowrap;overflow:hidden;'>{eyebrow}</div>"
            "<div style='height:34px;font-size:26px;font-weight:600;color:#1F3A2E;line-height:1.25;margin-top:2px;"
            f"margin-left:-1px;white-space:nowrap;overflow:hidden;'>{question}</div>"
            "<div style='max-height:21px;font-size:14px;color:#5E6B62;line-height:1.45;margin-top:4px;white-space:nowrap;"
            f"overflow:hidden;text-overflow:ellipsis;'>{answer}</div></div></div>")


def frame_footer(gold_date, tier_phrase: str = "Official data") -> str:
    link = "color:#1F3A2E;font-weight:600;text-decoration:none;"
    return ("<style>@media (max-width:720px){.bg-foot{flex-direction:column!important;align-items:flex-start!important;"
            "justify-content:center!important;white-space:normal!important;gap:4px!important}"
            ".bg-foot a{word-break:break-all}}</style>"
            + RESET + f"<div class='bg-foot' style='{ROOT}line-height:1.45;display:flex;justify-content:space-between;"
            "align-items:center;gap:16px;font-size:12px;color:#5E6B62;white-space:nowrap;border-top:1px solid #E3DCCB;'>"
            f"<div>Updated weekly · gold to {gold_date.day} {gold_date:%b %Y} · {tier_phrase}</div>"
            "<div>All values in EUR · Gold: National Bank of Romania, converted to € per kg · Non-commercial project</div>"
            "<div>Sources &amp; methodology: <a href='https://github.com/aleksandar-anastasov/balkan-gold' target='_blank' "
            f"style='{link}'>github.com/aleksandar-anastasov/balkan-gold</a></div></div>")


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


def frame(name: str, rect: tuple[int, int, int, int], inner: str) -> str:
    """One HTML Content visual: an iframe of the visual's size holding the visual's own markup and stylesheet
    (dm-p/powerbi-visuals-html-content: #htmlViewer is 100vw x 100vh with overflow:auto; the body container gets the
    format pane's font; each row sits in div.htmlViewerEntry > div). The visual resets nothing on html or body, so
    the body keeps the browser's default 8 px margin here: the worst case, which the measures' reset must undo."""
    x, y, w, h = rect
    doc = ("<!DOCTYPE html><html><head><meta charset='utf-8'><style>#htmlViewer{width:100vw;height:100vh;overflow:auto}"
           "</style></head><body style='background:transparent'><div id='htmlViewer'><div id='htmlContent' "
           "style='font-family:Segoe UI;font-size:10pt;color:#000000;text-align:left'><div class='htmlViewerEntry'>"
           "<div>" + inner + "</div></div></div></div></body></html>")
    return (f"<iframe data-block='{name}' style='position:absolute;left:{x}px;top:{y}px;width:{w}px;height:{h}px;"
            f"border:0;' allowtransparency='true' srcdoc=\"{html.escape(doc, quote=True)}\"></iframe>")


# Runs in the page after load: in every visual, during the fade-up (0.2 s) and after it (2 s), lists each element
# whose content is taller than its box (scrollHeight > clientHeight), the page itself and #htmlViewer included.
OVERFLOW_CHECK = """<script>
function check(when, finish) {
  const found = [];
  for (const frame of document.querySelectorAll('iframe[data-block]')) {
    const doc = frame.contentDocument;
    if (finish) doc.getAnimations().forEach(a => a.finish());
    const boxes = [doc.scrollingElement, doc.body, ...doc.body.querySelectorAll('*')];
    for (const el of boxes) {
      if (!el || el.tagName === 'STYLE' || el.tagName === 'BR') continue;
      if (el.scrollHeight > el.clientHeight + 0) {
        const tag = el.id ? '#' + el.id : el.tagName.toLowerCase() + (el.className ? '.' + el.className : '');
        if (el.clientHeight === 0 && getComputedStyle(el).display === 'inline') continue;
        found.push(when + ' | ' + frame.dataset.block + ' | ' + tag + ' | ' + el.scrollHeight + ' > ' + el.clientHeight
                   + ' | ' + (el.textContent || '').trim().slice(0, 40));
      }
    }
  }
  return found;
}
window.addEventListener('load', () => {
  setTimeout(() => { window.midResult = check('during fade-up', false); }, 200);
  setTimeout(() => {
    const out = document.createElement('pre');
    out.id = 'overflow-result';
    out.textContent = JSON.stringify([...(window.midResult || ['during fade-up | not run']), ...check('after load', true)]);
    document.body.appendChild(out);
  }, 2000);
});
</script>"""


def outlines(buttons: dict) -> str:
    return "".join(f"<div style='position:absolute;left:{x}px;top:{y}px;width:{w}px;height:{h}px;box-sizing:border-box;"
                   f"border:1.5px dashed #C0392B;'></div>" for x, y, w, h in buttons.values())


def page(width: int, height: int, background: str, parts: str, script: str = "") -> str:
    return ("<!DOCTYPE html><html><head><meta charset='utf-8'><style>html,body{margin:0;padding:0;}</style></head>"
            f"<body>{script}<div style='position:relative;width:{width}px;height:{height}px;background:#F5F1E8 {background};"
            f"overflow:hidden;'>{parts}</div></body></html>")


def chrome() -> Path:
    found = next((p for p in CHROME_PATHS if p.exists()), None)
    if found is None:
        sys.exit("No Chrome or Edge found for the headless render.")
    return found


def overflows(doc: str, size: tuple[int, int]) -> list[str]:
    """Load the page with the overflow check and return what it found (empty: nothing taller than its box)."""
    with tempfile.TemporaryDirectory() as tmp:
        source = Path(tmp) / "page.html"
        source.write_text(doc, encoding="utf-8")
        result = subprocess.run([str(chrome()), "--headless=new", "--disable-gpu", "--force-device-scale-factor=1",
                                 f"--window-size={size[0]},{size[1]}", "--virtual-time-budget=4000",
                                 f"--user-data-dir={tmp}/profile", "--dump-dom", source.as_uri()],
                                check=True, capture_output=True, timeout=120, encoding="utf-8")
    match = re.search(r"<pre id=\"overflow-result\">(.*?)</pre>", result.stdout, re.S)
    if match is None:
        sys.exit("Overflow check did not run (no result in the page).")
    return json.loads(html.unescape(match[1]))


def data_uri(path: Path) -> str:
    return "data:image/png;base64," + base64.b64encode(path.read_bytes()).decode()


def screenshot(doc: str, target: Path, size: tuple[int, int]) -> None:
    with tempfile.TemporaryDirectory() as tmp:
        source = Path(tmp) / "page.html"
        source.write_text(doc, encoding="utf-8")
        # The fade-up ends within 1 s; the virtual time budget lets it finish before the capture.
        subprocess.run([str(chrome()), "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1",
                        f"--window-size={size[0]},{size[1]}", "--virtual-time-budget=3000", f"--user-data-dir={tmp}/profile",
                        f"--screenshot={target}", source.as_uri()], check=True, capture_output=True, timeout=120)
    print(f"Wrote {target}")


def main() -> int:
    home = ch.v11_home(ch.v11_recompute(None))
    gold_date = ch.recompute(None)["gold"]["week_date"]
    blocks = {"brand": brand(gold_date), "top links": top_links(), "intro": intro(), "strip": strip(home), "footnote": footnote(gold_date)}
    headers = {f"frame header, page {n}": frame_header(*q) for n, q in enumerate(frame_questions())}
    check_styles([*blocks.values(), *headers.values(), frame_footer(gold_date)])

    # Frame of pages 1-8: one header per page question, then the footer, each checked alone at its real size.
    failed = []
    for name, fragment, rect in [*((n, f, FRAME_HEADER) for n, f in headers.items()),
                                 ("frame footer", frame_footer(gold_date), FRAME_FOOTER)]:
        failed += [f"frame | {line}" for line in overflows(page(1440, 810, "", frame(name, rect, fragment),
                                                                OVERFLOW_CHECK), (1440, 810))]
    print(f"frame: {len(headers)} headers and the footer in the HTML Content wrapper, "
          + ("no block taller than its visual" if not failed else f"{len(failed)} overflow(s)"))

    layouts = [("desktop", (1440, 810), DESKTOP, DESKTOP_BUTTONS,
                f"url({data_uri(ASSETS / 'bg_home.png')}) 0 0 / 1440px 810px no-repeat"),
               ("phone", (PHONE_WIDTH, PHONE_HEIGHT), PHONE, PHONE_BUTTONS,
                f"url({data_uri(ASSETS / 'bg_home_phone_v2.png')}) 0 0 / {PHONE_WIDTH}px {PHONE_MAP_HEIGHT}px no-repeat")]
    for name, size, rects, buttons, background in layouts:
        parts = "".join(frame(block, rects[block], blocks[block]) for block in rects)
        found = overflows(page(*size, background, parts, OVERFLOW_CHECK), size)
        print(f"{name}: {len(rects)} blocks in the HTML Content wrapper, "
              + ("no block taller than its visual" if not found else f"{len(found)} overflow(s)"))
        failed += [f"{name} | {line}" for line in found]
        if not found:
            for suffix, extra in (("", ""), ("_buttons", outlines(buttons))):
                screenshot(page(*size, background, parts + extra), HERE / f"page-0_{name}{suffix}.png", size)
    if failed:
        sys.exit("Render failed: content taller than its box (scrollHeight > clientHeight):\n  " + "\n  ".join(failed))
    return 0


if __name__ == "__main__":
    sys.exit(main())
