"""Shared helpers for the fetch scripts: HTTP with retries, raw snapshots, checked CSV output."""

from __future__ import annotations

import datetime as dt
import json
import logging
import os
import re
import time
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

USER_AGENT = "balkan-gold/0.1 (+https://github.com/aleksandar-anastasov/balkan-gold)"
TIMEOUT_SECONDS = 60
RETRY_DELAYS_SECONDS = (5, 15, 45, 120)  # some statistics servers drop connections from cloud runners
RETRY_STATUS = {429, 500, 502, 503, 504}

log = logging.getLogger("balkan-gold")


class CheckFailed(RuntimeError):
    """A sanity check failed: the run must stop before anything is written to data/processed."""


def setup_logging() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")


def run_date() -> str:
    """Folder name for this run's raw snapshots (UTC, so local and GitHub runs agree)."""
    return os.environ.get("BALKAN_GOLD_RUN_DATE") or dt.datetime.now(dt.timezone.utc).date().isoformat()


def fetch(url: str, *, method: str = "GET", json_body: dict | None = None) -> requests.Response:
    """Request a URL, retrying with backoff on network errors and temporary HTTP errors."""
    attempts = len(RETRY_DELAYS_SECONDS) + 1
    for attempt in range(1, attempts + 1):
        try:
            response = requests.request(method, url, json=json_body, timeout=TIMEOUT_SECONDS,
                                        headers={"User-Agent": USER_AGENT})
            if response.status_code not in RETRY_STATUS:
                response.raise_for_status()
                return response
            problem = f"HTTP {response.status_code}"
        except (requests.ConnectionError, requests.Timeout) as exc:
            problem = f"{type(exc).__name__}: {exc}"
        if attempt == attempts:
            raise RuntimeError(f"{url} failed after {attempts} attempts: {problem}")
        delay = RETRY_DELAYS_SECONDS[attempt - 1]
        log.warning("Attempt %d/%d for %s failed (%s); retrying in %ds", attempt, attempts, url, problem, delay)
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


def save_raw(name: str, content: bytes, *, unpublished: bool = False) -> Path:
    """Store a response byte-for-byte under data/raw/<run date>/ (data/unpublished/raw/ if unpublished).

    data/raw is append-only: if the name is already taken today, the new snapshot gets a UTC time
    suffix instead of replacing the earlier one.
    """
    folder = (UNPUBLISHED_DIR / "raw" if unpublished else RAW_DIR) / run_date()
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / name
    if path.exists():
        stamp = dt.datetime.now(dt.timezone.utc).strftime("%H%M%S")
        path = folder / f"{path.stem}_{stamp}{path.suffix}"
        check(not path.exists(), f"raw snapshot {path.name} already exists")
    path.write_bytes(content)
    log.info("Saved raw %s (%d bytes)", path.relative_to(ROOT), len(content))
    return path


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
        temporary.replace(target)
        log.info("Wrote %s (%d rows)", target.relative_to(ROOT), len(frames[target.name]))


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
