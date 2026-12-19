"""Generate powerbi/dax/measures.tmdl from powerbi/dax/measures.dax.

measures.dax is the reviewed source; the TMDL script is derived from it so the two cannot drift apart.
Every "MEASURE _Measures[Name] =" block becomes a measure on the _Measures table, with the format string and
display folder from the "// format: ... | folder: ..." line above it. The script is a createOrReplace of the
_Measures table: pasted into Power BI Desktop's TMDL view and applied, it creates the table and every measure.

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
    return "\n".join(out)


def main() -> int:
    measures = parse(SOURCE.read_text(encoding="utf-8"))
    TARGET.write_text(render(measures), encoding="utf-8", newline="\n")
    print(f"Wrote {TARGET.relative_to(HERE.parent)}: {len(measures)} measures")
    return 0


if __name__ == "__main__":
    sys.exit(main())
