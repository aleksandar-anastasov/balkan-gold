"""Write qa/desktop_check.dax: one DAX query that checks the dashboard's key values in Power BI Desktop at a glance.

Paste the file into DAX query view and run it. It returns ONE table, one row per check (n, check, desktop value,
expected, ok), and a last row "FAILED" with the number of checks that failed (0 = all good). The expected values are
recomputed here by qa/check_headlines.py from data/processed, the same values as powerbi/smoke-test-v1.1.md, so
rebuild the file whenever the data or the measures change:

    python qa/build_desktop_check.py

Texts are compared exactly (EXACT, case and markup included). Numbers are compared within half of the last decimal
the page shows (0.05 for one decimal, 0.05 percentage points for a percentage), so a value that would read the same
on the page passes. A blank measure is shown as "(blank)" and matches an expected blank only.

Covered: the Home strip; Q1–Q6 (opening, lines 1 and 2) in Official / All data × All capitals / EU; the headers and
conclusions of sections 1–6 with their key medians; the section 5 chart against the common window; the City
profile for Skopje and Belgrade (Official) and Tirana (All data); the Compare all capitals page (header texts in both
tiers, eight table cells); every live number in the FAQ answers; the links to the full methodology (How we calculate,
Sources and licences, Home's footer); the data audit lines, word for word from data/processed/audit_summary.csv
(qa/audit/audit_report.py), and their links.
"""

from __future__ import annotations

import sys
from pathlib import Path

import check_headlines as ch

sys.path.insert(0, str(Path(__file__).resolve().parent / "audit"))
import audit_report  # noqa: E402  (the audit lines' wording)

TARGET = Path(__file__).resolve().parent / "desktop_check.dax"
METHODOLOGY_URL = "https://github.com/aleksandar-anastasov/balkan-gold/blob/main/docs/methodology.md"
METHODOLOGY_LINK_MEASURES = ["HTML page how we calculate content", "HTML footer A5", "HTML story footer"]
AUDIT_URL = "https://github.com/aleksandar-anastasov/balkan-gold/blob/main/docs/data-audit.md"
# Where each audit line appears, and the measure that holds its live wording.
AUDIT_LINK_MEASURES = {"HTML page how we calculate content": "Audit: calculate line", "HTML footer A5": "Audit: footer result"}
PROFILE_VIEWS = [("Official", "Skopje"), ("Official", "Belgrade"), ("All data", "Tirana")]
PROFILE_FIELDS = ["Profile: sentence", "Profile: kg value", "Profile: years value", "Profile: 12-month value",
                  "Profile: rank value"]
QUESTION_FIELDS = [f"Q{n}: {part}" for n in range(1, 7) for part in ("opening", "line 1", "line 2")]
HOME_FIELDS = [f"Home: strip {part} {n}" for n in (1, 2, 3) for part in ("number", "line", "note")]
COMPARE_CELLS = [("Official", "Belgrade", "Compare table: kg now"), ("Official", "Skopje", "Compare table: kg now"),
                 ("Official", "Bucharest", "Compare table: in gold since base year"),
                 ("Official", "Sarajevo", "Compare table: 12 months in €"), ("Official", "Tirana", "Compare table: confidence"),
                 ("All data", "Tirana", "Compare table: 12 months in €"), ("All data", "Pristina", "Compare table: kg now"),
                 ("All data", "Athens", "Compare table: years now")]


def dax_string(text: str) -> str:
    return '"' + str(text).replace('"', '""') + '"'


def tolerance(kind) -> float:
    """Half of the last decimal shown: the same value on the page passes."""
    if kind == "year":
        return 0.0
    if kind == "pct":  # percentages are fractions: half a whole percent
        return 0.005
    if kind == "pct1":
        return 0.0005
    return 0.5 * 10 ** -int(kind)


def filters(tier: str | None = None, group: str | None = None, highlight: str | None = None) -> list[str]:
    found = []
    if tier:
        found.append(f"TREATAS ( {{ {dax_string(tier)} }}, 'Data tier'[Data tier] )")
    if group:
        found.append(f"TREATAS ( {{ {dax_string(group)} }}, 'Group'[Group] )")
    if highlight:
        found.append(f"TREATAS ( {{ {dax_string(highlight)} }}, HighlightCity[city] )")
    return found


class Checks:
    def __init__(self):
        self.rows: list[str] = []

    def add(self, label: str, measure: str, context: list[str], value, kind) -> None:
        expression = f"CALCULATE ( [{measure}]{''.join(', ' + f for f in context)} )"
        self.add_expression(label, expression, value, kind)

    def add_expression(self, label: str, expression: str, value, kind) -> None:
        n = len(self.rows) + 1
        blank = value is None or (isinstance(value, float) and ch.pd.isna(value))
        if kind == "text":
            expected = "(blank)" if blank or value == "" else str(value)
            shown = f'VAR ShownText = {expression} RETURN IF ( LEN ( ShownText ) = 0, "(blank)", ShownText )'
            row = (f'ROW ( "n", {n}, "check", {dax_string(label)}, "desktop value", {shown_var(shown)}, '
                   f'"expected", {dax_string(expected)}, "ok", EXACT ( {shown_var(shown)}, {dax_string(expected)} ) )')
        else:
            number = None if blank else float(value)
            expected = "(blank)" if number is None else repr(round(number, 6))
            got = f"( {expression} )"
            shown = f'IF ( ISBLANK ( {got} ), "(blank)", FORMAT ( {got}, "0.0000" ) )'
            ok = (f"ISBLANK ( {got} )" if number is None
                  else f"NOT ISBLANK ( {got} ) && ABS ( {got} - {number!r} ) <= {tolerance(kind)!r}")
            row = (f'ROW ( "n", {n}, "check", {dax_string(label)}, "desktop value", {shown}, '
                   f'"expected", {dax_string(expected)}, "ok", {ok} )')
        self.rows.append(row)


def shown_var(body: str) -> str:
    return f"( {body} )"


def build() -> str:
    result = ch.v11_recompute(None)
    data = result["inputs"]
    checks = Checks()

    home = ch.v11_home(result)
    home_spec = {column: (key, kind) for column, key, kind in ch.V11_HOME_COLUMNS}
    for field in HOME_FIELDS:
        key, kind = home_spec[field]
        checks.add(f"Home · {field}", field, [], home.get(key), kind)

    question_spec = {column: (key, kind) for column, key, kind in ch.V11_QUESTIONS_COLUMNS}
    for label, tier, group in ch.V11_QUESTIONS_VIEWS:
        view = ch.v11_questions_view(data, result, tier, group)
        for field in QUESTION_FIELDS:
            key, kind = question_spec[field]
            checks.add(f"{label} · {field}", field, filters(tier, group), view.get(key), kind)

    # Section 1: the header answer, the median and the conclusion, without and with a highlighted capital.
    page1_spec = {column: (key, kind) for column, key, kind in ch.V11_PAGE1_COLUMNS}
    for label, tier, group, city in ch.V11_PAGE1_VIEWS[:3]:
        view = ch.v11_page1(data, result, tier, group, city)
        for field in ("Answer: gold or apartment", "Price in gold (latest), group median", "P1: conclusion"):
            key, kind = page1_spec[field]
            checks.add(f"S1 {label} · {field}", field, filters(tier, group, city), view.get(key), kind)

    sections = [
        (2, ch.V11_SECTION2_VIEWS, ch.v11_section2, ch.V11_SECTION2_COLUMNS),
        *((n, [v for v in ch.SECTION_VIEWS[n] if v[2] != "non-EU"], ch.SECTION_FUNCTIONS[n], ch.SECTION_COLUMNS[n])
          for n in (3, 4, 5)),
        (6, ch.V11_SECTION6_VIEWS[:1], ch.SECTION_FUNCTIONS[6], ch.SECTION_COLUMNS[6]),
    ]
    for n, views, function, spec in sections:
        wanted = [(column, key, kind) for column, key, kind in spec
                  if column.startswith("Answer:") or column.endswith("conclusion") or column == "Q5: line 2"
                  or "median" in column]
        for label, tier, group in views:
            view = function(data, result, tier, group)
            for column, key, kind in wanted:
                checks.add(f"S{n} {label} · {column}", column, filters(tier, group), view.get(key), kind)

    # Section 5: every capital in the chart on the group's common window, in the chart's own context (city and
    # city_sort, as DimCity[city] is sorted by city_sort). "+ 0": COUNTROWS of no rows is blank, and the check wants 0.
    cities5 = ch.v11_section_city_rows(result, "section 5 cities")
    for tier in ch.V11_TIERS:
        count = sum(key.startswith(f"{tier} · ") for key in cities5)
        rows = "SUMMARIZE ( DimCity, DimCity[city], DimCity[city_sort] )"
        context = ", ".join(filters(tier, "All capitals"))
        checks.add_expression(f"S5 chart {tier} · capitals with a bar",
                              f"CALCULATE ( COUNTROWS ( FILTER ( {rows}, NOT ISBLANK ( [S5: € change] ) ) ), {context} ) + 0",
                              count, 0)
        checks.add_expression(f"S5 chart {tier} · capitals off the common window",
                              f"CALCULATE ( COUNTROWS ( FILTER ( {rows}, NOT ISBLANK ( [S5: € change] ) "
                              f"&& [S5 check: matches common window] <> 1 ) ), {context} ) + 0",
                              0, 0)

    profiles = ch.v11_profile_rows(result)
    profile_spec = {column: (field, kind) for column, field, kind in ch.V11_PROFILE_COLUMNS}
    for tier, city in PROFILE_VIEWS:
        values = profiles[f"{tier} · {city}"]
        for column in PROFILE_FIELDS:
            field, kind = profile_spec[column]
            checks.add(f"Profile {tier} · {city} · {column}", column, filters(tier, highlight=city),
                       values.get(field), kind)

    # Compare all capitals: the header texts in both tiers (Skopje chosen, the picker's default), and a few table cells,
    # numbers and the "—" of a missing value.
    for tier in ch.V11_TIERS:
        view = ch.v11_compare(data, result, tier)
        for column, key, kind in ch.V11_COMPARE_COLUMNS:
            checks.add(f"Compare {tier} · {column}", column, filters(tier, highlight="Skopje"), view.get(key), kind)
    compare_rows = ch.v11_compare_rows(result)
    compare_spec = {column: (field, kind) for column, field, kind in ch.V11_COMPARE_CITY_COLUMNS}
    for tier, city, column in COMPARE_CELLS:
        field, kind = compare_spec[column]
        value = compare_rows[f"{tier} · {city}"].get(field)
        city_filter = f"TREATAS ( {{ {dax_string(city)} }}, DimCity[city] )"
        checks.add(f"Compare table {tier} · {city} · {column}", column, filters(tier) + [city_filter],
                   "—" if value is None else value, "text" if value is None else kind)

    # Links to the full methodology: How we calculate (last line), the Sources and licences footer, Home's footer.
    for measure in METHODOLOGY_LINK_MEASURES:
        checks.add_expression(f"Link · {measure} · full methodology",
                              f'IF ( CONTAINSSTRING ( [{measure}], {dax_string(METHODOLOGY_URL)} ), "link present", "link missing" )',
                              "link present", "text")
    # Data audit: the three measures word for word, then each block carries the link and its live line.
    audit_wording = audit_report.audit_wording(audit_report.read_summary())
    for measure, value in audit_wording.items():
        checks.add(f"Data audit · {measure}", measure, [], value, "text")
    for measure, wording_measure in AUDIT_LINK_MEASURES.items():
        wording = audit_wording[wording_measure] + " ↗"
        checks.add_expression(f"Link · {measure} · data audit",
                              f'IF ( CONTAINSSTRING ( [{measure}], {dax_string(AUDIT_URL)} ) '
                              f'&& CONTAINSSTRING ( [{measure}], {dax_string(wording)} ), "link present", "link missing" )',
                              "link present", "text")

    # Questions & answers: every live number in the answers (always Official data).
    faq = ch.v11_faq(result)
    for column, key, kind in ch.V11_FAQ_COLUMNS:
        checks.add(f"FAQ · {column}", column, [], faq.get(key), kind)

    union = ",\n        ".join(checks.rows)
    return (
        "// Desktop check: paste into DAX query view and run. One table: every key value of the dashboard, the value\n"
        "// expected from data/processed (qa/check_headlines.py), and ok. The last row, FAILED, counts the failures.\n"
        "// Generated by qa/build_desktop_check.py: rebuild it after a data or measure change; do not edit by hand.\n"
        "DEFINE\n"
        "    VAR CheckRows =\n"
        f"        UNION (\n        {union}\n        )\n"
        "EVALUATE\n"
        "VAR FailedChecks = COUNTROWS ( FILTER ( CheckRows, NOT [ok] ) ) + 0\n"
        "RETURN\n"
        "    UNION (\n"
        "        CheckRows,\n"
        f'        ROW ( "n", {len(checks.rows) + 1}, "check", "FAILED", "desktop value", FORMAT ( FailedChecks, "0" ), '
        '"expected", "0", "ok", FailedChecks = 0 )\n'
        "    )\n"
        "ORDER BY [n]\n"
    ), len(checks.rows)


def main() -> int:
    text, count = build()
    TARGET.write_text(text, encoding="utf-8", newline="\n")
    print(f"Wrote {TARGET.relative_to(TARGET.parents[1])}: {count} checks and the FAILED row")
    return 0


if __name__ == "__main__":
    sys.exit(main())
