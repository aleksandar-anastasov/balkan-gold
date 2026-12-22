"""Check that every public link on the dashboard answers: the publisher and terms URLs in
data/processed/sources.csv, and every URL in the DAX measures (footer, About, Sources page).

One polite request per URL (HEAD, then GET when a site refuses HEAD), the project's
User-Agent, a short pause between hosts. Prints one line per URL and exits 1 when a link
is broken (HTTP 404/410, 5xx, no answer). Sites that refuse scripts (LinkedIn's 999, a 403
from a bot shield) are listed as "check in a browser", not as failures.

    python qa/check_urls.py
"""

import re
import sys
import time
from pathlib import Path
from urllib.parse import urlparse

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from common import USER_AGENT  # noqa: E402

SOURCES = ROOT / "data" / "processed" / "sources.csv"
MEASURES = ROOT / "powerbi" / "dax" / "measures.dax"
URL_COLUMNS = ("publisher_url", "terms_url")
URL_IN_TEXT = re.compile(r"https?://[^\s\"'<>)]+")
IGNORED = {"http://www.w3.org/2000/svg"}  # an SVG namespace, not a link
BLOCKED = {401, 403, 429, 999}  # the site answers but refuses scripts
TIMEOUT = 20
PAUSE = 1.0


def collect() -> dict[str, list[str]]:
    """URL → where it appears."""
    found: dict[str, list[str]] = {}
    sources = pd.read_csv(SOURCES, dtype=str).fillna("")
    for _, row in sources.iterrows():
        for column in URL_COLUMNS:
            if row[column]:
                found.setdefault(row[column], []).append(f"sources.csv {row['publisher']} ({column})")
    current = "?"
    for line in MEASURES.read_text(encoding="utf-8").splitlines():
        if match := re.match(r"\s*MEASURE _Measures\[([^\]]+)\]", line):
            current = match[1]
        for url in URL_IN_TEXT.findall(line):
            if url not in IGNORED:
                found.setdefault(url, []).append(f"measure {current}")
    return found


def check(session: requests.Session, url: str) -> tuple[str, str]:
    """(verdict, detail) for one URL: ok, blocked or broken."""
    try:
        response = session.head(url, allow_redirects=True, timeout=TIMEOUT)
        if response.status_code >= 400:  # some servers refuse or mishandle HEAD
            response = session.get(url, allow_redirects=True, timeout=TIMEOUT, stream=True)
            response.close()
    except requests.RequestException as error:
        return "broken", f"{type(error).__name__}: {str(error)[:120]}"
    status = response.status_code
    moved = f" → {response.url}" if response.url.rstrip("/") != url.rstrip("/") else ""
    if status < 400:
        return "ok", f"{status}{moved}"
    if status in BLOCKED:
        return "blocked", f"{status} (refuses scripts: check in a browser){moved}"
    return "broken", f"{status}{moved}"


def main() -> int:
    urls = collect()
    session = requests.Session()
    session.headers["User-Agent"] = USER_AGENT
    results, last_host = [], None
    for url in sorted(urls, key=lambda u: (urlparse(u).netloc, u)):
        host = urlparse(url).netloc
        if host == last_host:
            time.sleep(PAUSE)
        last_host = host
        verdict, detail = check(session, url)
        results.append((verdict, url, detail, urls[url]))
        print(f"{verdict:8s} {url}  {detail}  [{'; '.join(dict.fromkeys(urls[url]))}]", flush=True)
    counts = {v: sum(r[0] == v for r in results) for v in ("ok", "blocked", "broken")}
    print(f"\n{len(results)} URLs: {counts['ok']} ok, {counts['blocked']} check in a browser, {counts['broken']} broken")
    return 1 if counts["broken"] else 0


if __name__ == "__main__":
    sys.exit(main())
