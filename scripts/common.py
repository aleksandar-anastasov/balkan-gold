"""Shared helpers for the fetch scripts: HTTP with retries, raw snapshots, checked CSV output."""

from __future__ import annotations

import datetime as dt
import logging
import os
import time
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
PROCESSED_DIR = ROOT / "data" / "processed"
CURATED_DIR = ROOT / "data" / "curated"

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


def save_raw(name: str, content: bytes) -> Path:
    """Store a response byte-for-byte under data/raw/<run date>/.

    data/raw is append-only: if the name is already taken today, the new snapshot gets a UTC time
    suffix instead of replacing the earlier one.
    """
    folder = RAW_DIR / run_date()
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


def write_processed(frames: dict[str, pd.DataFrame]) -> None:
    """Write all outputs of one script together, only after every check has passed.

    Each file goes to a temporary name first and is then swapped in, so an error mid-way never
    leaves a half-written CSV behind.
    """
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    staged = []
    for name, frame in frames.items():
        target = PROCESSED_DIR / name
        temporary = target.with_suffix(target.suffix + ".tmp")
        frame.to_csv(temporary, index=False, lineterminator="\n")
        staged.append((temporary, target))
    for temporary, target in staged:
        temporary.replace(target)
        log.info("Wrote %s (%d rows)", target.relative_to(ROOT), len(frames[target.name]))
