"""Shared helpers for the headless previews, and the mirror of Home's first screen (brand, top links, intro).

The HTML Content visuals are rebuilt in Python with the same markup as their DAX measures and filled with the values
qa/check_headlines.py recomputes independently from data/processed. Each block is drawn in the HTML Content visual's
own wrapper (frame()); overflows() fails a render if any element is taller than its box (scrollHeight >
clientHeight) during the fade-in or after it, since that is a scrollbar in Power BI. check_styles() stops the render
if a style of a mirror is missing from powerbi/dax/measures.dax (mirror and measures drifted apart).

The previews themselves are written by powerbi/preview/render_home.py.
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

STYLE = ("<style>.bh-up{transform-origin:0 0;animation:bhUp .7s cubic-bezier(.2,.7,.2,1) both}"
         "@keyframes bhUp{from{opacity:0;transform:scale(.985)}to{opacity:1;transform:none}}"
         "@media (prefers-reduced-motion:reduce){.bh-up{animation:none}}</style>")
RESET = "<style>html,body{margin:0;padding:0;overflow:hidden}#htmlViewer{overflow:hidden}</style>"
ROOT = "font-family:Segoe UI,sans-serif;box-sizing:border-box;height:100vh;overflow:hidden;margin:0;"


def intro() -> str:
    return (STYLE + RESET + f"<div style='{ROOT}background:transparent;'><div class='bh-up'>"
            "<div style='height:16px;line-height:16px;font-size:13px;font-weight:600;letter-spacing:2.5px;color:#B08D57;'>"
            "11 BALKAN CAPITALS · 2010 TO TODAY</div>"
            "<div style='height:144px;margin-top:20px;font-family:Segoe UI Variable Display,Segoe UI,system-ui,sans-serif;font-size:64px;font-weight:600;line-height:1.06;"
            "letter-spacing:-0.5px;color:#1F3A2E;'>What does a Balkan<br>apartment really cost?</div>"
            "<div style='height:54px;margin-top:16px;max-width:560px;font-size:18px;line-height:1.5;"
            "color:#3E4B43;overflow:hidden;'>One 70 m² apartment, priced in gold, in euros and in years of salary, "
            "in 11 capitals. Updated every week.</div>"
            "<div style='display:flex;height:48px;margin-top:28px;'>"
            "<div style='box-sizing:border-box;width:248px;height:48px;display:flex;align-items:center;"
            "justify-content:center;border-radius:24px;background:#1F3A2E;color:#F5F1E8;font-size:16px;font-weight:600;"
            "line-height:1.25;'>Pick your city →</div>"
            "<div style='box-sizing:border-box;width:280px;margin-left:24px;display:flex;align-items:center;"
            "font-size:15px;line-height:1.25;color:#5E6B62;white-space:nowrap;'>"
            "or scroll down for the answers ↓</div></div></div></div>")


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
    plain = "display:flex;align-items:center;justify-content:center;font-size:14px;color:#5E6B62;"
    dot = "width:20px;display:flex;align-items:center;justify-content:center;color:#B9A57E;"
    return (RESET + f"<div style='{ROOT}line-height:1.25;display:flex;background:transparent;'>"
            f"<div style='width:92px;{plain}'>Questions</div><div style='{dot}'>·</div>"
            f"<div style='width:60px;{link}'>Cities</div><div style='{dot}'>·</div>"
            f"<div style='width:56px;{link}'>Sources</div></div>")


# The section header (1000 x 80) and the frame footer (1392 x 24): checked for overflow with every section's real
# eyebrow and question (dax/model-tables.tmdl) and a long answer sentence, which the header cuts with an ellipsis.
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
            "<div style='height:34px;font-family:Segoe UI Variable Display,Segoe UI,system-ui,sans-serif;font-size:26px;font-weight:600;color:#1F3A2E;line-height:1.25;letter-spacing:-0.3px;margin-top:2px;"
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
