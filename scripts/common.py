"""Shared helpers for the fetch scripts: HTTP with retries, raw snapshots, checked CSV output."""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import logging
import os
import re
import sys
import time
import traceback
from pathlib import Path
from typing import Callable

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
PROCESSED_DIR = ROOT / "data" / "processed"
CURATED_DIR = ROOT / "data" / "curated"
# Sources whose published reuse terms are unclear: fetched and checked, used for QA only, never committed
# (data/unpublished is gitignored) and never in data/processed. Move a source out of this set only
# once its terms allow republishing (docs/sources.md, reuse terms).
UNPUBLISHED_DIR = ROOT / "data" / "unpublished"
UNPUBLISHED_SOURCES = {"belgrade_rgz"}
# Per-run notes for the QA report (gitignored): soft failures of cross-check sources, one JSON file per
# source, and the daily spikes found in gold and exchange rates.
RUN_STATUS_DIR = ROOT / "data" / "run_status"
SOFT_FAILURE_DIR = RUN_STATUS_DIR / "soft_failures"
DAILY_SPIKES_FILE = RUN_STATUS_DIR / "daily_spikes.json"
PERIOD_JUMPS_DIR = RUN_STATUS_DIR / "period_jumps"  # one JSON file per source
# Files downloaded in this run that a later fetcher of the same run reads instead of downloading again.
# Shared only within one workflow run (BALKAN_GOLD_RUN_ID, set by the workflow); a local run without it shares nothing.
SHARED_DOWNLOADS_FILE = RUN_STATUS_DIR / "shared_downloads.json"

USER_AGENT = "balkan-gold/0.1 (+https://github.com/aleksandar-anastasov/balkan-gold)"
TIMEOUT_SECONDS = 60
RETRY_DELAYS_SECONDS = (5, 15)  # waits between the 3 attempts; statistics servers sometimes drop connections
RETRY_STATUS = {429, 500, 502, 503, 504}
# Temporary network errors: a dropped or refused connection, a broken or incomplete download, a timeout.
# SSLError is a ConnectionError too, but a certificate problem does not fix itself, so it is never retried.
TRANSIENT_ERRORS = (requests.ConnectionError, requests.Timeout, requests.exceptions.ChunkedEncodingError,
                    requests.exceptions.ContentDecodingError)
_last_url: str | None = None  # the URL being fetched, for the one-line failure message

log = logging.getLogger("balkan-gold")


class CheckFailed(RuntimeError):
    """A sanity check failed: the run must stop before anything is written to data/processed."""


class FetchFailed(RuntimeError):
    """A request still failed after every retry."""


class IncompleteDownload(RuntimeError):
    """The body is shorter or longer than the Content-Length the server announced."""


def setup_logging() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    sys.excepthook = _log_unexpected_error


def short_error(error: BaseException, limit: int = 200) -> str:
    """An error's message on one line. requests and urllib3 wrap the cause (sometimes twice) and repeat it in a
    tuple, so the innermost first argument is kept."""
    while error.args and isinstance(error.args[0], BaseException):
        error = error.args[0]
    first = error.args[0] if error.args and isinstance(error.args[0], str) else str(error)
    return " ".join(first.split())[:limit]


def _log_unexpected_error(kind, error, trace) -> None:
    """End a fetcher that hit an unexpected error with one line instead of a traceback.

    Nothing has been written to data/processed at that point (write_processed is each script's last step),
    so the last good data stays. The line names the source, the URL being fetched, the error type, a short
    message and where in our code it happened.
    """
    if issubclass(kind, KeyboardInterrupt):
        sys.__excepthook__(kind, error, trace)
        return
    ours = [frame for frame in traceback.extract_tb(trace) if Path(frame.filename).parent == ROOT / "scripts"]
    callers = [frame for frame in ours if Path(frame.filename).name != "common.py"] or ours  # the fetcher's line
    where = f"{Path(callers[-1].filename).name}:{callers[-1].lineno}" if callers else "unknown location"
    message = short_error(error, 300)
    url = "" if _last_url and _last_url in message else f"URL {_last_url or 'none'}, "
    source = Path(sys.argv[0]).stem
    line = f"{source} failed, last good data kept: {kind.__name__}: {message} ({url}at {where})"
    log.error(line)
    if os.environ.get("GITHUB_ACTIONS") == "true":
        print(f"::error title={source} failed::{line}", flush=True)


def run_date() -> str:
    """Folder name for this run's raw snapshots (UTC, so local and GitHub runs agree)."""
    return os.environ.get("BALKAN_GOLD_RUN_DATE") or dt.datetime.now(dt.timezone.utc).date().isoformat()


def _check_complete(response: requests.Response) -> None:
    announced = response.headers.get("Content-Length")
    if response.request.method == "HEAD" or not announced or "Content-Encoding" in response.headers:
        return  # a compressed body is decoded, so its length cannot be compared
    if len(response.content) != int(announced):
        raise IncompleteDownload(f"received {len(response.content)} of {announced} bytes")


def fetch(url: str, *, method: str = "GET", json_body: dict | None = None) -> requests.Response:
    """Request a URL; temporary failures are retried (3 attempts, waiting 5 s then 15 s), each retry logged.

    Retried: network errors (TRANSIENT_ERRORS), incomplete bodies, HTTP 429 and 5xx. Not retried: other
    4xx (raised at once as HTTPError) and TLS errors. Certificates are always verified.
    """
    global _last_url
    _last_url = url
    attempts = len(RETRY_DELAYS_SECONDS) + 1
    for attempt in range(1, attempts + 1):
        try:
            response = requests.request(method, url, json=json_body, timeout=TIMEOUT_SECONDS,
                                        headers={"User-Agent": USER_AGENT})
            if response.status_code not in RETRY_STATUS:
                response.raise_for_status()
                _check_complete(response)
                return response
            problem = f"HTTP {response.status_code}"
        except requests.exceptions.SSLError:
            raise
        except (*TRANSIENT_ERRORS, IncompleteDownload) as exc:
            problem = f"{type(exc).__name__}: {short_error(exc)}"
        if attempt == attempts:
            raise FetchFailed(f"{method} {url} failed after {attempts} attempts: {problem}")
        delay = RETRY_DELAYS_SECONDS[attempt - 1]
        log.warning("Attempt %d/%d for %s failed (%s); retrying in %gs", attempt, attempts, url, problem, delay)
        time.sleep(delay)
    raise AssertionError("unreachable")


CHALLENGE_MARKERS = ("cf-chl", "challenge-platform", "Just a moment", "Attention Required", "cf-turnstile",
                     "Enable JavaScript and cookies")


def describe_response(response: requests.Response) -> str:
    """What a server actually returned, for the error message when a page fails its layout check.

    Names the status, final URL (after redirects), size, content type, page title and any bot-challenge markers,
    so a log tells a layout change from a moved URL, an error page or a block without the raw file at hand.
    """
    text = response.content[:200_000].decode("utf-8", errors="replace")
    title = re.search(r"<title[^>]*>(.*?)</title>", text, re.IGNORECASE | re.DOTALL)
    markers = [marker for marker in CHALLENGE_MARKERS if marker in text]
    parts = [f"HTTP {response.status_code}"]
    if response.history:
        parts.append("after redirects " + " -> ".join(str(r.status_code) for r in response.history))
    parts += [response.url, f"{len(response.content)} bytes", response.headers.get("Content-Type", "no content type"),
              f"title {title[1].strip()[:80]!r}" if title else "no title",
              f"bot-challenge markers {markers}" if markers else "no bot-challenge markers"]
    if "cf-mitigated" in response.headers:
        parts.append(f"cf-mitigated: {response.headers['cf-mitigated']}")
    return ", ".join(parts)


def latest_raw_copy(base: Path, name: str) -> Path | None:
    """The newest saved copy of a raw file across run dates: <date>/<name> or <date>/<stem>_<HHMMSS><suffix>."""
    stem, suffix = Path(name).stem, Path(name).suffix
    pattern = re.compile(rf"^{re.escape(stem)}(?:_(\d{{6}}))?{re.escape(suffix)}$")
    copies = []
    for path in base.glob(f"*/{stem}*{suffix}"):
        match = pattern.match(path.name)
        if match:
            copies.append(((path.parent.name, match[1] or ""), path))
    return max(copies)[1] if copies else None


def save_raw(name: str, content: bytes, *, unpublished: bool = False) -> Path:
    """Store a response byte-for-byte under data/raw/<run date>/ (data/unpublished/raw/ if unpublished).

    Only changed content is stored: if the newest saved copy of this file has the same SHA-256, nothing is
    written and that copy is returned, so an unchanged source adds nothing to the repository.
    data/raw is append-only: if the name is already taken today, the new snapshot gets a UTC time
    suffix instead of replacing the earlier one.
    """
    base = UNPUBLISHED_DIR / "raw" if unpublished else RAW_DIR
    previous = latest_raw_copy(base, name)
    if previous and hashlib.sha256(previous.read_bytes()).digest() == hashlib.sha256(content).digest():
        log.info("Raw %s unchanged since %s; not saved again", name, previous.relative_to(ROOT).as_posix())
        return previous
    folder = base / run_date()
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / name
    if path.exists():
        stamp = dt.datetime.now(dt.timezone.utc).strftime("%H%M%S")
        path = folder / f"{path.stem}_{stamp}{path.suffix}"
        check(not path.exists(), f"raw snapshot {path.name} already exists")
    path.write_bytes(content)
    log.info("Saved raw %s (%d bytes)", path.relative_to(ROOT), len(content))
    return path


def store_raw(name: str, content: bytes) -> Path:
    """Keep a raw copy only if no earlier copy of this file has the same bytes; return the copy kept."""
    digest = hashlib.sha256(content).hexdigest()
    stem = name.rsplit(".", 1)[0]
    for earlier in sorted(RAW_DIR.glob(f"*/{stem}*")):
        if hashlib.sha256(earlier.read_bytes()).hexdigest() == digest:
            return earlier
    return save_raw(name, content)


def fetch_shared(url: str, raw_name: str) -> requests.Response:
    """Fetch a URL once per workflow run and save it once; later fetchers in the same run read the saved copy.

    For a file several fetchers parse (the DZS wage workbook, the MONSTAT earnings page). A reused copy comes
    back as a Response with status 200, the original URL and Content-Type, and the saved bytes.
    """
    run_id = os.environ.get("BALKAN_GOLD_RUN_ID")
    shared = {}
    if run_id and SHARED_DOWNLOADS_FILE.exists():
        note = json.loads(SHARED_DOWNLOADS_FILE.read_text(encoding="utf-8"))
        shared = note["downloads"] if note["run_id"] == run_id else {}
    entry = shared.get(url)
    if entry and (ROOT / entry["copy"]).exists():
        reused = requests.Response()
        reused._content = (ROOT / entry["copy"]).read_bytes()
        reused.status_code, reused.url = 200, url
        reused.headers["Content-Type"] = entry["content_type"]
        log.info("Reusing %s from this run's download (%s)", url, entry["copy"])
        return reused
    response = fetch(url)
    copy = save_raw(raw_name, response.content)
    if run_id:
        shared[url] = {"copy": copy.relative_to(ROOT).as_posix(),
                       "content_type": response.headers.get("Content-Type", "")}
        RUN_STATUS_DIR.mkdir(parents=True, exist_ok=True)
        SHARED_DOWNLOADS_FILE.write_text(json.dumps({"run_id": run_id, "downloads": shared}, indent=1) + "\n",
                                         encoding="utf-8")
    return response


def fetch_unless_unchanged(url: str, raw_name: str) -> tuple[bytes, str | None]:
    """A large file's bytes and Last-Modified, downloaded only when the server says it changed.

    A HEAD request is compared with the validators saved after the last download (data/raw/<date>/
    <raw_name>.headers.json: ETag, Last-Modified, size and SHA-256 of the raw copy). The saved copy is reused
    only if the size matches Content-Length and every validator the server sends matches; otherwise (no
    record yet, a validator differs, or HEAD is refused) the file is downloaded and stored as usual.
    """
    try:
        head = fetch(url, method="HEAD")
    except requests.HTTPError as error:
        log.info("HEAD refused for %s (%s); downloading", url, error.response.status_code)
        head = None
    if head is not None:
        validators = {"etag": head.headers.get("ETag"), "last_modified": head.headers.get("Last-Modified")}
        records = sorted(RAW_DIR.glob(f"*/{raw_name}.headers*.json"))
        record = json.loads(records[-1].read_text(encoding="utf-8")) if records else None
        copy = ROOT / record["copy"] if record else None
        if (record and copy.exists() and any(validators.values())
                and all(value == record[key] for key, value in validators.items() if value)
                and head.headers.get("Content-Length") == str(record["bytes"]) == str(copy.stat().st_size)):
            content = copy.read_bytes()
            check(hashlib.sha256(content).hexdigest() == record["sha256"], f"{copy.name}: saved copy is corrupt")
            log.info("Unchanged since the last download (%s, %d bytes): reusing %s",
                     validators["etag"] or validators["last_modified"], len(content), record["copy"])
            return content, validators["last_modified"]
    response = fetch(url)
    copy = store_raw(raw_name, response.content)
    record = {"url": url, "copy": copy.relative_to(ROOT).as_posix(), "bytes": len(response.content),
              "sha256": hashlib.sha256(response.content).hexdigest(),
              "etag": response.headers.get("ETag"), "last_modified": response.headers.get("Last-Modified")}
    save_raw(f"{raw_name}.headers.json", (json.dumps(record, indent=1) + "\n").encode("utf-8"))
    return response.content, record["last_modified"]


def check(condition: bool, message: str) -> None:
    if not condition:
        raise CheckFailed(message)


def check_no_month_gaps(months: pd.Series, label: str) -> None:
    """Every calendar month between the first and last one must be present exactly once."""
    periods = pd.PeriodIndex(months, freq="M")
    check(periods.is_unique, f"{label}: duplicate months")
    expected = pd.period_range(periods.min(), periods.max(), freq="M")
    missing = expected.difference(periods)
    check(missing.empty, f"{label}: missing months {', '.join(map(str, missing[:12]))}")


def write_processed(frames: dict[str, pd.DataFrame], folder: Path = PROCESSED_DIR) -> None:
    """Write all outputs of one script together, only after every check has passed.

    Each file goes to a temporary name first and is then swapped in, so an error mid-way never
    leaves a half-written CSV behind. Unpublished outputs pass folder=UNPUBLISHED_DIR.
    """
    folder.mkdir(parents=True, exist_ok=True)
    staged = []
    for name, frame in frames.items():
        target = folder / name
        temporary = target.with_suffix(target.suffix + ".tmp")
        frame.to_csv(temporary, index=False, lineterminator="\n")
        staged.append((temporary, target))
    for temporary, target in staged:
        mark_refreshed(target)
        if same_apart_from_run_dates(temporary, target):
            temporary.unlink()
            log.info("Unchanged %s (%d rows): kept as it is", target.relative_to(ROOT), len(frames[target.name]))
            continue
        temporary.replace(target)
        log.info("Wrote %s (%d rows)", target.relative_to(ROOT), len(frames[target.name]))


# Columns that only say when a run happened. A file whose other values are unchanged is not rewritten, so a weekly
# run with nothing new commits nothing; retrieved_date then reads "last retrieval that changed this file".
RUN_DATE_COLUMNS = ("retrieved_date", "run_date")


REFRESHED_DIR = RUN_STATUS_DIR / "refreshed"  # one marker per output: the run date its script last produced it


def mark_refreshed(target: Path) -> None:
    REFRESHED_DIR.mkdir(parents=True, exist_ok=True)
    (REFRESHED_DIR / f"{target.name}.txt").write_text(run_date(), encoding="utf-8")


def refreshed_this_run(name: str) -> bool:
    """True when the script behind this output ran and passed its checks in this run, changed or not."""
    marker = REFRESHED_DIR / f"{name}.txt"
    return marker.exists() and marker.read_text(encoding="utf-8").strip() == run_date()


def same_apart_from_run_dates(new: Path, old: Path) -> bool:
    if not old.exists():
        return False
    if new.read_bytes() == old.read_bytes():
        return True
    read = dict(dtype=str, keep_default_na=False)
    new_frame, old_frame = pd.read_csv(new, **read), pd.read_csv(old, **read)
    if list(new_frame.columns) != list(old_frame.columns):
        return False
    keep = [column for column in new_frame.columns if column not in RUN_DATE_COLUMNS]
    return new_frame[keep].equals(old_frame[keep])


def record_soft_failure(source: str, message: str) -> None:
    """Note a cross-check failure for this run's QA report; the run itself carries on."""
    SOFT_FAILURE_DIR.mkdir(parents=True, exist_ok=True)
    note = {"source": source, "run_date": run_date(), "message": message}
    (SOFT_FAILURE_DIR / f"{source}.json").write_text(json.dumps(note) + "\n", encoding="utf-8")


def clear_soft_failure(source: str) -> None:
    (SOFT_FAILURE_DIR / f"{source}.json").unlink(missing_ok=True)


def soft_failures() -> list[dict]:
    """Cross-check failures recorded on today's run date."""
    notes = [json.loads(path.read_text(encoding="utf-8")) for path in sorted(SOFT_FAILURE_DIR.glob("*.json"))]
    return [note for note in notes if note["run_date"] == run_date()]


def run_source(source: str, body: Callable[[], None], *, soft: bool) -> int:
    """Run one fetch and return the exit code.

    A primary source fails hard: a failed check exits 1 and nothing is written. A cross-check source
    fails soft: the failure is logged as a warning and noted for the QA report, and the run carries on.
    """
    try:
        body()
    except CheckFailed as failure:
        if not soft:
            log.error("Sanity check failed, nothing written: %s", failure)
            return 1
        log.warning("Cross-check source %s failed, skipped this run: %s", source, failure)
        record_soft_failure(source, f"check failed: {failure}")
        return 0
    except Exception as failure:  # network, PDF or parsing errors: hard for primaries, soft for cross-checks
        if not soft:
            raise
        log.warning("Cross-check source %s failed, skipped this run: %s: %s", source, type(failure).__name__, failure)
        record_soft_failure(source, f"{type(failure).__name__}: {failure}")
        return 0
    clear_soft_failure(source)
    return 0


def record_daily_spikes(spikes: list[dict]) -> None:
    """Replace this run's list of daily spikes (dropped or flagged) for the QA report."""
    RUN_STATUS_DIR.mkdir(parents=True, exist_ok=True)
    note = {"run_date": run_date(), "spikes": spikes}
    DAILY_SPIKES_FILE.write_text(json.dumps(note, indent=1) + "\n", encoding="utf-8")


def daily_spikes() -> list[dict] | None:
    """Spikes recorded on today's run date, or None if the gold/FX fetch has not run today."""
    if not DAILY_SPIKES_FILE.exists():
        return None
    note = json.loads(DAILY_SPIKES_FILE.read_text(encoding="utf-8"))
    return note["spikes"] if note["run_date"] == run_date() else None


def find_period_jumps(dataset: str, series: str, periods: list[str], values: list[float], *,
                      warn: float, fail: float) -> list[dict]:
    """Changes from one period to the next above `warn` (for review); a change above `fail` stops the run.

    `periods` and `values` must be in time order. Each jump names the dataset, the series (country code),
    both periods and both values, so the QA report can match it against qa/reviewed_jumps.csv.
    """
    jumps = []
    for (before, previous), (period, value) in zip(zip(periods, values), list(zip(periods, values))[1:]):
        change = value / previous - 1
        if abs(change) <= warn:
            continue
        message = f"{dataset} {series}: {before} {previous:g} -> {period} {value:g} ({change:+.1%})"
        check(abs(change) <= fail, message)
        log.warning("Review: %s", message)
        jumps.append({"dataset": dataset, "series": series, "period": period, "value": value,
                      "previous_period": before, "previous": previous, "change": change})
    return jumps


def record_period_jumps(source: str, jumps: list[dict]) -> None:
    """Replace this run's list of period-on-period jumps for one source, for the QA report."""
    PERIOD_JUMPS_DIR.mkdir(parents=True, exist_ok=True)
    note = {"run_date": run_date(), "jumps": jumps}
    (PERIOD_JUMPS_DIR / f"{source}.json").write_text(json.dumps(note, indent=1) + "\n", encoding="utf-8")


def period_jumps() -> list[dict]:
    """Jumps recorded on today's run date, across all sources."""
    notes = [json.loads(path.read_text(encoding="utf-8")) for path in sorted(PERIOD_JUMPS_DIR.glob("*.json"))]
    return [jump for note in notes if note["run_date"] == run_date() for jump in note["jumps"]]
