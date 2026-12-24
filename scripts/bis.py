"""BIS property price series, read the same way by the pipeline (fetch_bis_capitals.py) and the data audit
(qa/audit/audit_official.py): from the BIS data API, or, when the API is unavailable, from BIS's own bulk file of
the same dataflow on data.bis.org. Both are published by BIS under the same terms. A bulk-file series is returned in
the API's CSV layout (plain column names, codes in coded columns), so every check on the API data applies to it too.
The result records which one was read and its URL.

The caller supplies the HTTP layer: get(url) -> bytes, and unavailable(error) -> bool, which decides whether an API
error means "unavailable" (temporary failure: falls back to the bulk file) or a real error (raised). A bulk-file
failure is always raised, so a step that can read neither still fails.
"""

from __future__ import annotations

import io
import re
import zipfile
from dataclasses import dataclass
from functools import lru_cache
from typing import Callable

import pandas as pd

API_URL = "https://stats.bis.org/api/v1/data/{dataflow}/{key}/all?format=csv"
BULK_URL = "https://data.bis.org/static/bulk/{dataflow}_csv_flat.zip"

# Bulk-file columns whose values are "code: label" (the API gives the code alone). Text attributes (titles,
# coverage, compilation notes) are kept as they are: they can contain ": " themselves.
CODED_ATTRIBUTES = {"FREQ", "UNIT_MEASURE", "UNIT_MULT", "OBS_STATUS", "OBS_CONF", "AVAILABILITY", "DECIMALS",
                    "COLLECTION", "TIME_FORMAT"}


@dataclass(frozen=True)
class BisSeries:
    frame: pd.DataFrame  # one row per period, the API's CSV layout
    method: str          # "api" or "bulk file"
    url: str             # the file actually read
    note: str            # why the bulk file was read; "" for the API


def api_url(key: str, dataflow: str) -> str:
    return API_URL.format(dataflow=dataflow, key=key)


def bulk_url(dataflow: str) -> str:
    return BULK_URL.format(dataflow=dataflow)


def parse_api(content: bytes) -> pd.DataFrame:
    return pd.read_csv(io.BytesIO(content), dtype=str)


@lru_cache(maxsize=4)
def _bulk_table(content: bytes) -> pd.DataFrame:
    """The whole bulk file, parsed once per content (several series come from one file)."""
    archive = zipfile.ZipFile(io.BytesIO(content))
    names = [n for n in archive.namelist() if n.endswith(".csv")]
    if len(names) != 1:
        raise ValueError(f"BIS bulk file: expected one CSV, found {names}")
    return pd.read_csv(archive.open(names[0]), dtype=str)


def parse_bulk(content: bytes, key: str) -> pd.DataFrame:
    """One series from a BIS bulk file ("csv_flat"), in the API's layout.

    The key dimensions are the columns between ACTION and TIME_PERIOD, in key order. Observation rows carry the
    period and value; series attributes (unit, title, coverage) sit on a row without a period and are copied onto
    every observation, as the API repeats them. An empty frame (with the API's columns) means the series is absent.
    """
    table = _bulk_table(content)
    columns = list(table.columns)
    time_column = next(c for c in columns if c.split(":")[0] == "TIME_PERIOD")
    dims = columns[columns.index("ACTION") + 1:columns.index(time_column)]
    parts = key.split(".")
    if len(parts) != len(dims):
        raise ValueError(f"BIS bulk file: key {key} has {len(parts)} parts, the file {len(dims)} dimensions")
    codes = table[dims].apply(lambda column: column.str.split(":").str[0].str.strip())
    on_key = pd.Series(True, index=table.index)
    for dim, part in zip(dims, parts):
        # attribute rows leave some dimensions (FREQ) blank: blank counts as matching
        on_key &= codes[dim].isna() | (codes[dim] == part)
    has_period = table[time_column].notna()
    full_key = codes[dims].notna().all(axis=1)
    observations = table[on_key & has_period & full_key].copy()
    attributes = table[on_key & ~has_period]
    if not attributes.empty:
        for column in columns:
            known = attributes[column].dropna()
            if not known.empty:
                observations[column] = observations[column].fillna(known.iloc[0])
    observations.columns = [c.split(":")[0] for c in columns]
    for column in set(dims) | CODED_ATTRIBUTES:
        if column in observations.columns:
            observations[column] = observations[column].str.replace(r"^([^:\s]+): .*$", r"\1", regex=True)
    observations = observations.drop(columns=["STRUCTURE", "STRUCTURE_ID", "ACTION"])
    return observations.sort_values("TIME_PERIOD").reset_index(drop=True)


def short_error(error: BaseException) -> str:
    return re.sub(r"\s+", " ", f"{type(error).__name__}: {error}")[:200]


def read_series(key: str, dataflow: str, get: Callable[[str], bytes],
                unavailable: Callable[[BaseException], bool]) -> BisSeries:
    """The series from the API; from the bulk file only when the API is unavailable."""
    url = api_url(key, dataflow)
    try:
        return BisSeries(parse_api(get(url)), "api", url, "")
    except Exception as error:  # noqa: BLE001  (the caller's unavailable() decides; anything else is raised)
        if not unavailable(error):
            raise
        reason = short_error(error)
    bulk = bulk_url(dataflow)
    return BisSeries(parse_bulk(get(bulk), key), "bulk file", bulk, f"the BIS data API was unavailable ({reason})")
