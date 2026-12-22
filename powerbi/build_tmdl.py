"""Generate powerbi/dax/measures.tmdl from powerbi/dax/measures.dax.

measures.dax is the reviewed source; the TMDL script is derived from it so the two cannot drift apart.
Every "MEASURE _Measures[Name] =" block becomes a measure on the _Measures table, with the format string and
display folder from the "// format: ... | folder: ..." line above it. It stops, writing nothing, if a variable
in measures.dax or price-view.tmdl is a single word (VAR Drop) or named like a DAX function or keyword
(VAR Value, VAR Year, ...), if a measure aggregates a Boolean column with MAX, MIN, SUM, AVERAGE and the like
(Power BI refuses: "The function MAX cannot work with values of type Boolean"; the column types come from the
`type logical` columns in powerbi/m/*.pq), or if an HTML
block's root element could grow past its visual (see check_html_roots). The script is a createOrReplace of the
_Measures table: pasted into Power BI Desktop's TMDL view and applied, it creates the table and every measure.
dax/model-tables.tmdl (HighlightCity, the 'Index view' field parameter) is appended to the same script.

Usage: python powerbi/build_tmdl.py
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCE = HERE / "dax" / "measures.dax"
TARGET = HERE / "dax" / "measures.tmdl"
TABLE = "_Measures"
HEADER = re.compile(rf"^\s*MEASURE {TABLE}\[(?P<name>[^\]]+)\]\s*=\s*$")
META = re.compile(r"^\s*// format:(?P<format>[^|]*)\|\s*folder:(?P<folder>.*)$")
BLOCK_END = re.compile(r"^\s*(// format:|// ----|MEASURE |EVALUATE)")
VAR_NAME = re.compile(r"\bVAR\s+([A-Za-z_][A-Za-z0-9_]*)", re.IGNORECASE)
MODEL_TABLES = HERE / "dax" / "model-tables.tmdl"  # hand-written tables the measures read, appended to the script
HAND_WRITTEN = [HERE / "dax" / "price-view.tmdl", MODEL_TABLES]  # checked too, not generated
M_QUERIES = HERE / "m"  # one query per file, named as the model table: the source of each column's type
LOGICAL_COLUMN = re.compile(r'\{"(?P<column>[^"]+)",\s*type logical\}')
# Aggregations that take numbers, dates or text but not Booleans. The X forms are caught when their expression is
# the bare column. COUNTROWS with a "= TRUE ()" filter is the way to ask "is any row flagged?".
NUMERIC_AGGREGATES = "MAX|MIN|SUM|AVERAGE|MEDIAN|PRODUCT"
ITERATOR_AGGREGATES = "MAXX|MINX|SUMX|AVERAGEX|MEDIANX|PRODUCTX"

# DAX function names and keywords. A variable with one of these names fails in Power BI ("The syntax for 'Value'
# is incorrect"; also ROWS, a reserved word with no function), so the generator refuses it. Names with a dot (STDEV.S) cannot be variable names anyway.
RESERVED = frozenset("""
    ABS ACCRINT ACCRINTM ACOS ACOSH ACOT ACOTH ADDCOLUMNS ADDMISSINGITEMS ALL ALLCROSSFILTERED ALLEXCEPT
    ALLNOBLANKROW ALLSELECTED AMORDEGRC AMORLINC AND APPROXIMATEDISTINCTCOUNT ASC ASIN ASINH AT ATAN ATANH AVERAGE
    AVERAGEA AVERAGEX BITAND BITLSHIFT BITOR BITRSHIFT BITXOR BLANK BOOLEAN BY CALCULATE CALCULATETABLE CALENDAR
    CALENDARAUTO CEILING CLOSINGBALANCEMONTH CLOSINGBALANCEQUARTER CLOSINGBALANCEYEAR COALESCE COLLAPSE COLLAPSEALL
    COLUMN COLUMNSTATISTICS COMBIN COMBINA COMBINEVALUES CONCATENATE CONCATENATEX CONTAINS CONTAINSROW
    CONTAINSSTRING CONTAINSSTRINGEXACT CONVERT COS COSH COT COTH COUNT COUNTA COUNTAX COUNTBLANK COUNTROWS COUNTX
    COUPDAYBS COUPDAYS COUPDAYSNC COUPNCD COUPNUM COUPPCD CROSSFILTER CROSSJOIN CUMIPMT CUMPRINC CURRENCY
    CURRENTGROUP CUSTOMDATA DATATABLE DATE DATEADD DATEDIFF DATESBETWEEN DATESINPERIOD DATESMTD DATESQTD DATESYTD
    DATETIME DATEVALUE DAY DB DDB DECIMAL DEFINE DEGREES DESC DETAILROWS DISC DISTINCT DISTINCTCOUNT
    DISTINCTCOUNTNOBLANK DIVIDE DOLLARDE DOLLARFR DOUBLE DURATION EARLIER EARLIEST EDATE EFFECT ENDOFMONTH
    ENDOFQUARTER ENDOFYEAR EOMONTH ERROR EVALUATE EVALUATEANDLOG EVEN EXACT EXCEPT EXP EXPAND EXPANDALL
    EXTERNALMEASURE FACT FALSE FILTER FILTERS FIND FIRST FIRSTDATE FIRSTNONBLANK FIRSTNONBLANKVALUE FIXED FLOOR
    FORMAT FUNCTION FV GCD GENERATE GENERATEALL GENERATESERIES GEOMEAN GEOMEANX GROUPBY HASONEFILTER HASONEVALUE
    HOUR IF IFERROR IGNORE IN INDEX INT INT64 INTEGER INTERSECT INTRATE IPMT ISAFTER ISBLANK ISCROSSFILTERED
    ISEMPTY ISERROR ISEVEN ISFILTERED ISINSCOPE ISLOGICAL ISNONTEXT ISNUMBER ISODD ISONORAFTER ISPMT
    ISSELECTEDMEASURE ISSUBTOTAL ISTEXT KEEPFILTERS KEYWORDMATCH LAST LASTDATE LASTNONBLANK LASTNONBLANKVALUE LCM
    LEFT LEN LINEST LINESTX LN LOG LOG10 LOOKUP LOOKUPVALUE LOOKUPWITHTOTALS LOWER MATCHBY MAX MAXA MAXX MDURATION
    MEASURE MEDIAN MEDIANX MID MIN MINA MINUTE MINX MOD MONTH MOVINGAVERAGE MROUND NATURALINNERJOIN
    NATURALLEFTOUTERJOIN NETWORKDAYS NEXT NEXTDAY NEXTMONTH NEXTQUARTER NEXTYEAR NOMINAL NONVISUAL NOT NOW NPER ODD
    ODDFPRICE ODDFYIELD ODDLPRICE ODDLYIELD OFFSET OPENINGBALANCEMONTH OPENINGBALANCEQUARTER OPENINGBALANCEYEAR OR
    ORDER ORDERBY PARALLELPERIOD PARTITIONBY PATH PATHCONTAINS PATHITEM PATHITEMREVERSE PATHLENGTH PDURATION PERMUT
    PI PMT POWER PPMT PREVIOUS PREVIOUSDAY PREVIOUSMONTH PREVIOUSQUARTER PREVIOUSYEAR PRICE PRICEDISC PRICEMAT
    PRODUCT PRODUCTX PV QUARTER QUOTIENT RADIANS RAND RANDBETWEEN RANGE RANK RANKX RATE RECEIVED RELATED
    RELATEDTABLE REMOVEFILTERS REPLACE REPT RETURN RIGHT ROLLUP ROLLUPADDISSUBTOTAL ROLLUPGROUP ROLLUPISSUBTOTAL
    ROUND ROUNDDOWN ROUNDUP ROW ROWS ROWNUMBER RRI RUNNINGSUM SAMEPERIODLASTYEAR SAMPLE SAMPLEAXISWITHLOCALMINMAX SEARCH
    SECOND SELECTCOLUMNS SELECTEDMEASURE SELECTEDMEASUREFORMATSTRING SELECTEDMEASURENAME SELECTEDVALUE SIGN SIN
    SINH SLN SQRT SQRTPI START STARTOFMONTH STARTOFQUARTER STARTOFYEAR STRING SUBSTITUTE SUBSTITUTEWITHINDEX SUM
    SUMMARIZE SUMMARIZECOLUMNS SUMX SWITCH SYD TABLE TAN TANH TBILLEQ TBILLPRICE TBILLYIELD TIME TIMEVALUE TOCSV
    TODAY TOJSON TOPN TOPNPERLEVEL TOPNSKIP TOTALMTD TOTALQTD TOTALYTD TREATAS TRIM TRUE TRUNC UNICHAR UNICODE
    UNION UPPER USERCULTURE USERELATIONSHIP USERNAME USEROBJECTID USERPRINCIPALNAME UTCNOW UTCTODAY VALUE VALUES
    VAR VARIANT VDB WEEKDAY WEEKNUM WINDOW XIRR XNPV YEAR YEARFRAC YIELD YIELDDISC YIELDMAT
""".split()) | frozenset("""
    ADD ALTER ASC AT BY CALCULATION CASE COLUMN COLUMNS CREATE DEFINE DELETE DESC DROP ELSE END EVALUATE FALSE FROM
    FUNCTION GROUP HIGH IN INSERT INTO IS KEY LOW MEASURE MEASURES NOT NULL OR ORDER PARTITION RETURN RELATIONSHIP
    REPLACE ROW ROWS SELECT SET SKIP START TABLE THEN TO TOP TRUE UPDATE VAR WHERE WITH
""".split())  # DAX query, TMDL and DDL keywords, some of them not functions (DROP, TOP, LOW, ORDER, ...)

# A variable name must be at least two words (BiggestDrop, KgBase, EurChange): a single word can become a keyword in
# a future engine version even when it isn't one today. Words are split at capitals, underscores and digits.
VAR_WORDS = re.compile(r"[A-Z]+(?![a-z])|[A-Z]?[a-z]+|\d+")


def parse(text: str) -> list[dict]:
    lines = text.splitlines()
    measures, meta = [], None
    i = 0
    while i < len(lines):
        if match := META.match(lines[i]):
            meta = {"format": match["format"].strip(), "folder": match["folder"].strip()}
            i += 1
            continue
        if match := HEADER.match(lines[i]):
            if meta is None:
                sys.exit(f"measures.dax: no '// format: | folder:' line above {match['name']}")
            body = []
            i += 1
            while i < len(lines) and not BLOCK_END.match(lines[i]):
                body.append(lines[i])
                i += 1
            # Trailing blank and comment lines belong to what follows (section headers, the smoke test).
            while body and (not body[-1].strip() or body[-1].lstrip().startswith("//")):
                body.pop()
            if not body:
                sys.exit(f"measures.dax: {match['name']} has no expression")
            measures.append({"name": match["name"], "body": body, **meta})
            meta = None
            continue
        if lines[i].lstrip().startswith("MEASURE "):
            sys.exit(f"measures.dax: measure not on {TABLE}: {lines[i].strip()}")
        i += 1
    names = [m["name"] for m in measures]
    if len(names) != len(set(names)):
        sys.exit("measures.dax: duplicate measure names")
    return measures


def reserved_variables(text: str) -> list[tuple[int, str]]:
    """(line number, name) of every VAR whose name is one word or a DAX function or keyword, comments skipped."""
    found = []
    for number, line in enumerate(text.splitlines(), start=1):
        code = line.split("//", 1)[0]
        found += [(number, name) for name in VAR_NAME.findall(code)
                  if name.upper() in RESERVED or len(VAR_WORDS.findall(name)) < 2]
    return found


def check_variables(path: Path) -> None:
    found = reserved_variables(path.read_text(encoding="utf-8"))
    if found:
        listed = "; ".join(f"line {number}: VAR {name}" for number, name in found)
        sys.exit(f"{path.name}: variable named with a single word or like a DAX function or keyword ({listed}). Use a two-word name.")


# HTML measures that are pieces of other HTML measures, not visuals of their own.
HTML_FRAGMENTS = {"HTML reset", "HTML header pills", "HTML footer sources"}
ROOT_STYLE = "box-sizing:border-box;height:100vh;overflow:hidden;margin:0;"
ROOT = re.compile(r"""\[HTML reset\] & "<div(?P<attrs>[^>]*)>""")


def logical_columns() -> dict[str, list[str]]:
    """Boolean columns per model table, read from the Power Query files that type them."""
    found = {}
    for path in sorted(M_QUERIES.glob("*.pq")):
        columns = LOGICAL_COLUMN.findall(path.read_text(encoding="utf-8"))
        if columns:
            found[path.stem] = columns
    return found


def boolean_aggregates(text: str, columns: dict[str, list[str]]) -> list[tuple[int, str]]:
    """(line, call) for every MAX/MIN/SUM/AVERAGE/... over a Boolean column, as Power BI would reject them."""
    hits = []
    for table, names in columns.items():
        for name in names:
            column = rf"'?{re.escape(table)}'?\s*\[\s*{re.escape(name)}\s*\]"
            patterns = [rf"\b(?:{NUMERIC_AGGREGATES})\s*\(\s*{column}\s*\)",
                        rf"\b(?:{ITERATOR_AGGREGATES})\s*\((?:[^()]|\([^()]*\))*?,\s*{column}\s*\)"]
            for pattern in patterns:
                for match in re.finditer(pattern, text, re.IGNORECASE):
                    hits.append((text.count("\n", 0, match.start()) + 1, " ".join(match.group(0).split())))
    return sorted(hits)


def check_boolean_aggregates(path: Path, columns: dict[str, list[str]]) -> None:
    hits = boolean_aggregates(path.read_text(encoding="utf-8"), columns)
    if hits:
        listed = "\n  ".join(f"line {line}: {call}" for line, call in hits)
        sys.exit(f"{path.name}: aggregation over a Boolean column (Power BI: \"cannot work with values of type Boolean\"). "
                 f"Count the flagged rows instead, e.g. CALCULATE ( COUNTROWS ( T ), T[flag] = TRUE () ) > 0:\n  {listed}")


def check_html_roots(measures: list[dict]) -> None:
    """Every HTML block (a measure named "HTML ..." that is not a fragment) must start each of its roots with
    [HTML reset], and each root must be exactly the visual's height: border-box, 100vh, overflow hidden, no margin,
    and no animation class (a transform on the root overflows the visual's scroll container)."""
    problems = []
    for measure in measures:
        if not measure["name"].startswith("HTML ") or measure["name"] in HTML_FRAGMENTS:
            continue
        code = re.sub(r'"\s*&\s*"', "", "\n".join(line.split("//", 1)[0] if '"' not in line else line
                                                     for line in measure["body"]))
        roots = ROOT.findall(code)
        if not roots:
            problems.append(f"{measure['name']}: no root after [HTML reset]")
        for attrs in roots:
            if ROOT_STYLE not in attrs:
                problems.append(f"{measure['name']}: root style lacks {ROOT_STYLE}")
            if re.search(r"class='[^']*\b(bh-up|bg-in)\b", attrs):
                problems.append(f"{measure['name']}: animation class on the root")
        if "min-height:100vh" in code or code.count("100vh") != len(roots):
            problems.append(f"{measure['name']}: 100vh used outside a root")
    if problems:
        sys.exit("measures.dax: HTML block roots:\n  " + "\n  ".join(problems))


def quoted(name: str) -> str:
    return "'" + name.replace("'", "''") + "'"


def render(measures: list[dict]) -> str:
    # TMDL has no comment syntax outside expressions: the "generated, do not edit" note is in powerbi/README.md.
    out = ["createOrReplace", "", f"\ttable {TABLE}", ""]
    for measure in measures:
        indent = min(len(line) - len(line.lstrip()) for line in measure["body"] if line.strip())
        out.append(f"\t\tmeasure {quoted(measure['name'])} =")
        out.extend("\t\t\t\t" + line[indent:] if line.strip() else "" for line in measure["body"])
        if measure["format"]:
            out.append(f"\t\t\tformatString: {measure['format']}")
        out.append(f"\t\t\tdisplayFolder: {measure['folder']}")
        out.append("")
    # A measures table needs a column; this hidden one comes from a one-row calculated table.
    out += ["\t\tcolumn Value", "\t\t\tdataType: string", "\t\t\tisHidden", "\t\t\tsummarizeBy: none",
            "\t\t\tisNameInferred", "\t\t\tsourceColumn: [Value]", "",
            f"\t\tpartition {TABLE} = calculated", "\t\t\tmode: import", "\t\t\tsource = ROW ( \"Value\", \"\" )", ""]
    # HighlightCity and the 'Index view' field parameter: in the same script, so the measures that read them never
    # meet a model without them.
    out.append(MODEL_TABLES.read_text(encoding="utf-8").rstrip("\n") + "\n")
    return "\n".join(out)


def main() -> int:
    columns = logical_columns()
    for path in [SOURCE, *HAND_WRITTEN]:
        check_variables(path)
        check_boolean_aggregates(path, columns)
    measures = parse(SOURCE.read_text(encoding="utf-8"))
    check_html_roots(measures)
    TARGET.write_text(render(measures), encoding="utf-8", newline="\n")
    blocks = sum(m["name"].startswith("HTML ") and m["name"] not in HTML_FRAGMENTS for m in measures)
    flags = sum(len(names) for names in columns.values())
    print(f"Wrote {TARGET.relative_to(HERE.parent)}: {len(measures)} measures; {blocks} HTML block roots checked; "
          f"no aggregation over the {flags} Boolean columns")
    return 0


if __name__ == "__main__":
    sys.exit(main())
