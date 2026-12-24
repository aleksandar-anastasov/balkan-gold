"""Reader outputs of the Official data audit: data/processed/audit_summary.csv, the generated blocks of
docs/data-audit.md, and the wording of the report's "Data audit" lines.

The wording here is the reference for the DAX measures [Audit: calculate line], [Audit: footer label] and
[Audit: footer result] (powerbi/dax/measures.dax): qa/build_desktop_check.py and powerbi/preview/render_hidden.py
take their expected text from audit_wording(), so a change to one side without the other fails the desktop check.
"""

from __future__ import annotations

import re
from datetime import date
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
SUMMARY_CSV = ROOT / "data" / "processed" / "audit_summary.csv"
READER_DOC = ROOT / "docs" / "data-audit.md"
SUMMARY_COLUMNS = ["audit_date", "checks", "matches", "not_checked", "mismatches", "explained"]

# Classifications of a check that was not done; every one is a warning, never a failure.
NOT_DONE = ("not machine-readable", "source unavailable", "read error")
CAPITAL_ORDER = ["Skopje", "Belgrade", "Sofia", "Zagreb", "Ljubljana", "Bucharest", "Athens", "Tirana", "Sarajevo",
                 "Podgorica", "Pristina", "(all)"]

# Why a known publisher cannot be checked by script, in readers' words, keyed by (capital, text in the publisher
# label). A check that stops for another reason gets the generic text of its classification.
KNOWN_LIMITS = {
    ("Athens", "Bank of Greece"): "The Bank of Greece's statistics pages refuse automated requests (HTTP 403).",
    ("Belgrade", "RGZ"): "The Republic Geodetic Authority of Serbia publishes its index only in PDF reports from 2024 "
                         "onward, so these quarters cannot be read from it. The latest quarter is checked against its "
                         "report.",
    ("Bucharest", "INS Romania"): "Romania's statistics institute (INS) offers this series in machine-readable form "
                                  "from 2016 only. Later quarters are checked against INS as the change since 2016.",
    ("Skopje", "NBRM"): "NBRM refuses automated requests from GitHub's servers (HTTP 403).",
}
# The sentence added to a limit when every one of its values matched BIS's copy (only then), where it differs from
# the default one in limits_block().
BACKED_BY_BIS = {("Skopje", "NBRM"): "The values match BIS's copy of the series."}
GENERIC_LIMITS = {
    "not machine-readable": "The publisher refuses automated requests or has no machine-readable file for this period.",
    "source unavailable": "The publisher's site did not answer during this run; it is tried again in the next run.",
    "read error": "The publisher's file could not be read, possibly because its layout changed; it is being looked into.",
}


def bucket(classification: str) -> str:
    if classification.startswith("explained"):
        return "explained"
    return "not checked" if classification in NOT_DONE else classification


def counts(results: pd.DataFrame) -> dict:
    """The one row of data/processed/audit_summary.csv. checks = checks done (compared with a publisher figure)."""
    b = results["classification"].map(bucket).value_counts()
    matches, explained, mismatches = int(b.get("match", 0)), int(b.get("explained", 0)), int(b.get("unexplained", 0))
    return {"audit_date": results["date_checked"].max(), "checks": matches + explained + mismatches,
            "matches": matches, "not_checked": int(b.get("not checked", 0)), "mismatches": mismatches,
            "explained": explained}


def long_date(iso: str) -> str:
    d = date.fromisoformat(iso)
    return f"{d.day} {d:%B %Y}"


def short_date(iso: str) -> str:
    d = date.fromisoformat(iso)
    return f"{d.day} {d:%b %Y}"


def audit_wording(row: dict | None) -> dict[str, str]:
    """The text of the three audit measures for one audit_summary.csv row (None: no audit loaded)."""
    if row is None:
        return {"Audit: calculate line": "Data audit", "Audit: footer label": "Data audit:",
                "Audit: footer result": "latest results"}
    checks, matches, mismatches, explained = (int(row[k]) for k in ("checks", "matches", "mismatches", "explained"))
    when = short_date(str(row["audit_date"]))
    if checks == 0:
        result = long_result = "no checks could be run"
    elif mismatches > 0:
        result = f"{mismatches} of {checks} checks {'does' if mismatches == 1 else 'do'} not match"
        long_result = f"{result} the publishers"
    elif explained > 0:
        result = f"{matches} of {checks} checks match, {explained} explained"
        long_result = f"{matches} of {checks} checks match the publishers, {explained} differ for documented reasons"
    else:
        result = f"all {checks} checks match"
        long_result = f"{result} the publishers"
    return {"Audit: calculate line": f"Data audit: {long_result} ({when})",
            "Audit: footer label": f"Data audit ({when}):", "Audit: footer result": result}


def read_summary() -> dict | None:
    if not SUMMARY_CSV.exists():
        return None
    frame = pd.read_csv(SUMMARY_CSV, dtype=str)
    return frame.iloc[0].to_dict() if len(frame) else None


def write_summary(row: dict) -> None:
    pd.DataFrame([row], columns=SUMMARY_COLUMNS).to_csv(SUMMARY_CSV, index=False, lineterminator="\n")


# ---- docs/data-audit.md: blocks between <!-- audit:NAME --> and <!-- /audit:NAME --> are rewritten each run --------

def per_capital_table(results: pd.DataFrame) -> list[str]:
    results = results.assign(bucket=results["classification"].map(bucket))
    lines = ["| Capital | Values | Checks | Match | Explained | Unexplained | Not checked by script |",
             "|---|---|---|---|---|---|---|"]

    def row(label: str, part: pd.DataFrame, bold: bool = False) -> str:
        c = part["bucket"].value_counts()
        cells = [label, part["point_id"].nunique(), len(part), c.get("match", 0), c.get("explained", 0),
                 c.get("unexplained", 0), c.get("not checked", 0)]
        return "| " + " | ".join(f"**{v}**" if bold else str(v) for v in cells) + " |"

    for capital in CAPITAL_ORDER:
        part = results[results["capital"] == capital]
        if not part.empty:
            lines.append(row("Gold and exchange rates" if capital == "(all)" else capital, part))
    lines.append(row("Total", results, bold=True))
    return lines


def lead_block(results: pd.DataFrame, row: dict) -> list[str]:
    when = long_date(row["audit_date"])
    text = f"On {when} we checked the numbers in the [live report]({LIVE_REPORT}) against the figures the publishers " \
           "release themselves. "
    checks, matches, mismatches, explained, not_checked = (row[k] for k in
                                                          ("checks", "matches", "mismatches", "explained", "not_checked"))
    if mismatches:
        text += (f"**{matches} of {checks} checks match their publisher within 0.5%; {mismatches} "
                 f"{'differs' if mismatches == 1 else 'differ'} by more and {'is' if mismatches == 1 else 'are'} "
                 "not yet explained** (see [Differences found](#differences-found)).")
    elif explained:
        text += (f"**{matches} of {checks} checks match their publisher within 0.5%; {explained} "
                 f"{'differs' if explained == 1 else 'differ'} for a documented reason** "
                 "(see [Differences found](#differences-found)).")
    else:
        text += f"**Every value we could check ({checks} of {checks}) matches its publisher within 0.5%.**"
    if not_checked:
        text += f" {not_checked} {'check' if not_checked == 1 else 'checks'} could not be done by script"
        if all_backed_by_bis(results):
            text += (": they compare a value with its original national publisher, and each of those values matched "
                     "the same series as BIS republishes it")
        text += " (see [Limits of this audit](#limits-of-this-audit))."
    return [text]


def all_backed_by_bis(results: pd.DataFrame) -> bool:
    """True when every check not done has a matching BIS check on the same value."""
    not_done = results[results["classification"].isin(NOT_DONE)]
    for r in not_done.itertuples():
        siblings = results[(results["point_id"] == r.point_id) & results["publisher"].str.contains("BIS")
                           & (results["classification"] == "match")]
        if siblings.empty:
            return False
    return True


def points_block(results: pd.DataFrame) -> list[str]:
    return [f"{results['point_id'].nunique()} values, chosen to cover the start, the middle and the end of each series:"]


def results_block(results: pd.DataFrame) -> list[str]:
    gaps = pd.to_numeric(results.loc[results["classification"] == "match", "difference_pct"], errors="coerce").abs()
    largest = f" The largest difference among the matches is {gaps.max():.2f}%." if gaps.notna().any() else ""
    return per_capital_table(results) + [
        "",
        "A value has more than one check when it was compared with both BIS and the national publisher, or with two "
        f"exchange-rate series.{largest} Every check, with its source link and the publisher's figure, is in "
        "[audit_results.csv](../qa/audit/audit_results.csv). The list of values and the publisher table each should "
        "match is in [audit_points.csv](../qa/audit/audit_points.csv)."]


def differences_block(results: pd.DataFrame) -> list[str]:
    part = results[results["classification"].map(bucket).isin(["unexplained", "explained"])]
    if part.empty:
        return ["None: every check that ran matched within 0.5%."]
    lines = ["| Capital | Value | Publisher | Ours | Publisher's | Difference | Status |", "|---|---|---|---|---|---|---|"]
    for r in part.itertuples():
        status = "not yet explained" if r.classification == "unexplained" else f"{r.classification}: {r.explanation}"
        theirs = "withheld (see below)" if r.publisher_value == "withheld" else r.publisher_value
        lines.append(f"| {r.capital} | {r.measure}, {r.period} | {r.publisher} | {r.our_value} | {theirs} | "
                     f"{float(r.difference_pct):+.2f}% | {status} |")
    return lines


def limits_block(results: pd.DataFrame) -> list[str]:
    part = results[results["classification"].isin(NOT_DONE)]
    if part.empty:
        return ["None: every check ran."]
    lines = [f"{len(part)} {'check' if len(part) == 1 else 'checks'} could not be done automatically. We do not get "
             "around bot checks or logins, so a publisher that blocks scripts stays unchecked.", "",
             "| Capital | Value | Why it was not checked |", "|---|---|---|"]
    groups: dict[tuple[str, str, tuple | None], list] = {}
    for r in part.itertuples():
        known = next((key for key in KNOWN_LIMITS if key[0] == r.capital and key[1] in r.publisher), None)
        reason = KNOWN_LIMITS[known] if known else GENERIC_LIMITS[r.classification]
        groups.setdefault((r.capital, reason, known), []).append(r)
    for (capital, reason, known), rows in groups.items():
        periods = ", ".join(r.period for r in rows)
        backed = [r for r in rows if not results[(results["point_id"] == r.point_id)
                                                 & results["publisher"].str.contains("BIS")
                                                 & (results["classification"] == "match")].empty]
        if len(backed) == len(rows):
            reason += " " + BACKED_BY_BIS.get(known, "The same index as BIS republishes it matched"
                                              + (" in every one of these periods." if len(rows) > 1 else "."))
        lines.append(f"| {capital} | {periods} | {reason} |")
    return lines


LIVE_REPORT = ("https://app.powerbi.com/view?r=eyJrIjoiNzRkNWE0YTAtOGJjMy00ZDg5LWI4YjEtMDhhZjI3MzlmMWMxIiwidCI6IjEzMjV"
               "iNTdhLTFjZmItNGFhZC04YTZkLTNkYmRiNWJjYjQyZCIsImMiOjl9")


def write_reader_doc(results: pd.DataFrame, row: dict) -> None:
    text = READER_DOC.read_text(encoding="utf-8")
    blocks = {"lead": lead_block(results, row), "points": points_block(results), "results": results_block(results),
              "differences": differences_block(results), "limits": limits_block(results)}
    for name, lines in blocks.items():
        pattern = re.compile(rf"(<!-- audit:{name} -->\n).*?(\n<!-- /audit:{name} -->)", re.DOTALL)
        if not pattern.search(text):
            raise ValueError(f"docs/data-audit.md has no <!-- audit:{name} --> block")
        text = pattern.sub(lambda m: m.group(1) + "\n".join(lines) + m.group(2), text)
    READER_DOC.write_text(text, encoding="utf-8", newline="\n")
