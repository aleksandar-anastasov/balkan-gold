"""Text audit of everything a reader sees: the string literals of the DAX measures the report
shows (with the measures they call), the texts of the parameter tables and the Deneb specs.

Prints, per rule, every hit with the measure it comes from and where it is shown
(Home first screen and questions, Home sections, hidden pages). Read-only. Usage:

    python qa/audit_text.py            # rule hits
    python qa/audit_text.py --words    # also every distinct word, for a spelling read
"""

import argparse
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "powerbi"))
sys.path.insert(0, str(ROOT / "qa"))
from audit_pbip import load  # noqa: E402
from build_tmdl import parse  # noqa: E402

MEASURES = ROOT / "powerbi" / "dax" / "measures.dax"
TABLES = ROOT / "powerbi" / "report" / "balkan-gold.SemanticModel" / "definition" / "tables"
PARAMETER_TABLES = ("Page question", "Group", "Data tier", "Dumbbell measure", "Price view", "Index view")
DENEB = ROOT / "powerbi" / "deneb"

FIRST_SCREEN = {"HTML home brand", "HTML home top links", "HTML home intro", "HTML home strip", "HTML home questions"}

# (rule, pattern, note). Patterns run on visible text, case-sensitive unless (?i).
RULES = [
    ("index wording", r"(?i)\bindex(es|ed)?\b|=\s?100\b|\bpoints?\b|\bpp\b|\brebas", "Home: none on the first screen and questions"),
    ("estimate wording", r"(?i)\bestimat(ed|es|ion)\b|\best\.|\(est\b|\bEstimate\b", "canonical: “(estimate)”, “estimates”"),
    ("pay / salary / wage", r"(?i)\bnet (pay|salar(y|ies)|wages?)\b|\baverage (pay|salary|wage)\b", "one term per idea"),
    ("All data spelling", r"\bAll-data\b|\ball data\b|\bAll Data\b|\ball-data\b", "canonical: “All data” (tier name)"),
    ("Official spelling", r"\bofficial data\b|\bOfficial Data\b", "canonical: “Official data”"),
    ("square metres", r"\bm2\b|\bsqm\b|\bm\^2\b|\d m²|\dm²|€/m²", "canonical: “70 m²”, “€ per m²”"),
    ("kilograms", r"\bkilos?\b|\bKgs?\b(?! of gold)|\bkgs\b", "canonical: “kg”, “kilograms”"),
    ("US spelling", r"(?i)\blicense\b|\bcenter\b|\bprogram\b|\bcolor\b(?!:)|\banalyze\b|\bbehavior\b|\bmeter(s)?\b", "British English: licence, centre, metre"),
    ("hyphen as minus", r"(?<![\w-])-\d", "use U+2212 “−” for negatives"),
    ("hyphen as dash", r"\w - \w", "use an en or em dash"),
    ("spacing", r"(?<=\w)  (?=\w)|(?<=\w) [,.;:!?](?!\d)|\( |(?<=\w) \)", "double space or space before punctuation"),
    ("base year label", r"\b(19|20)\d\d\s?=\s?100\b", "canonical: “2010 average = 100”"),
    ("percent word", r"(?i)\bper ?cent\b", "canonical: “%”"),
    ("jargon", r"(?i)\bYoY\b|\bQoQ\b|\bCAGR\b|\bmedian of medians\b|\bnominal\b|\bdeflat", "plain words for a LinkedIn reader"),
]

TAG = re.compile(r"<[^>]*>")
OPEN_TAG_TAIL = re.compile(r"<[a-zA-Z/][^>]*$")
ATTRIBUTE_HEAD = re.compile(r"^[^<>]*?['\"]\s*/?>")
PURE_CSS = re.compile(r"^([a-z-]+\s*:[^;]+;?\s*)+$")
BLOCK_TAG = re.compile(r"</?(div|p|br|td|th|tr|li|table|h\d)\b[^>]*>", re.I)
LITERAL = re.compile(r'"((?:[^"]|"")*)"')


def visible(literal: str) -> str:
    """The reader-visible part of one DAX string literal."""
    text = literal.replace('""', '"')
    if PURE_CSS.match(text.strip()) or text.lstrip().startswith(("html,", "@keyframes", ".")) and "{" in text:
        return ""
    text = BLOCK_TAG.sub(" | ", text)  # a block boundary: text on either side is not one sentence
    text = TAG.sub("", text)
    text = OPEN_TAG_TAIL.sub("", text)
    if "='" in literal or "style" in literal or literal.lstrip().startswith(("'", ";")):
        text = ATTRIBUTE_HEAD.sub("", text)
    text = re.sub(r"&[a-z]+;|&#\d+;", " ", text)
    return text if re.search(r"[A-Za-z]{2}", text) else ""


def strip_comments(body: str) -> str:
    return "\n".join(line.split("//")[0] if '"' not in line.split("//")[0][-1:] else line
                     for line in body.splitlines() if not line.lstrip().startswith("//"))


def measure_texts() -> dict[str, list[str]]:
    texts = {}
    for m in parse(MEASURES.read_text(encoding="utf-8")):
        body = "\n".join(line for line in m["body"] if not line.lstrip().startswith("//"))
        body = re.sub(r"(?m)\s//[^\"\n]*$", "", body)
        shown = []
        for match in LITERAL.finditer(body):
            before = body[:match.start()].rstrip()
            # A literal compared with a column or variable (= "x", <> "x", IN { "x", … }) is a value, not text.
            if before.endswith(("=", "<>", "{")) or (before.endswith(",") and before.rfind("{") > before.rfind("}")):
                continue
            after = body[match.end():].lstrip()
            if after.startswith(("=", "<>")) or re.search(r"(SELECTEDVALUE|SWITCH|CONTAINSSTRING|SEARCH)\s*\([^()]*$", before[-60:]):
                continue
            text = visible(match[1])
            if text.strip():
                shown.append(text)
        texts[m["name"]] = shown
    return texts


def dependencies(bodies: dict[str, str]) -> dict[str, set[str]]:
    direct = {n: {r for r in re.findall(r"\[([^\]]+)\]", b) if r in bodies and r != n} for n, b in bodies.items()}
    closure = {}

    def walk(name, seen):
        for ref in direct.get(name, ()):
            if ref not in seen:
                seen.add(ref)
                walk(ref, seen)
        return seen
    for name in bodies:
        closure[name] = walk(name, set())
    return closure


# Pages whose kit exists but which the saved report may not have yet: their measures are audited as if shown.
PLANNED = {
    "FAQ": ["HTML page faq", "HTML page faq content"],
    "Compare all capitals": ["HTML page compare", "HTML compare answer", "HTML compare showing", "HTML compare chart header",
                             "HTML compare table header", "HTML compare table note", "Compare chart: label",
                             "Compare chart: base label", "Compare table: confidence"],
}


def reach() -> dict[str, set[str]]:
    """measure → the places it is shown (the report's pages, plus PLANNED pages not in the report yet)."""
    bodies = {m["name"]: "\n".join(m["body"]) for m in parse(MEASURES.read_text(encoding="utf-8"))}
    deps = dependencies(bodies)
    shown = defaultdict(set)
    for page in load():
        for v in page["visuals"]:
            fields = [f for role in v["fields"].values() for f in role]
            names = [re.search(r"\.\[(.+)\]$", f)[1] for f in fields if ".[" in f]
            if page["displayName"] == "Home":
                place = "Home first screen" if any(n in FIRST_SCREEN for n in names) else "Home sections"
            else:
                place = page["displayName"]
            for n in names:
                for m in {n} | deps.get(n, set()):
                    shown[m].add(place)
    built = {page["displayName"] for page in load()}
    for place, names in PLANNED.items():
        if place not in built:
            for n in names:
                for m in {n} | deps.get(n, set()):
                    shown[m].add(f"{place} (kit)")
    return shown


def table_texts() -> dict[str, list[str]]:
    out = {}
    for name in PARAMETER_TABLES:
        path = TABLES / f"{name}.tmdl"
        if path.exists():
            out[f"table {name}"] = [t for t in LITERAL.findall(path.read_text(encoding="utf-8"))
                                    if re.search(r"[A-Za-z]{2}", t) and "[" not in t]
    return out


def deneb_texts() -> dict[str, list[str]]:
    out = {}
    keys = ("title", "text", "subtitle", "description_shown")

    def walk(node, found):
        if isinstance(node, dict):
            for k, v in node.items():
                if k in keys and isinstance(v, str) and not v.startswith("datum"):
                    found.append(v)
                walk(v, found)
        elif isinstance(node, list):
            for item in node:
                walk(item, found)
        return found
    for path in sorted(DENEB.glob("*.json")):
        spec = json.loads(path.read_text(encoding="utf-8"))
        spec.pop("description", None)
        found = walk(spec, [])
        exprs = re.findall(r"'([^']*[A-Za-z]{3}[^']*)'", json.dumps(spec))
        out[f"deneb {path.name}"] = found + [e for e in exprs if " " in e and "datum" not in e]
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--words", action="store_true", help="list every distinct word")
    args = parser.parse_args()
    shown = reach()
    texts = {n: t for n, t in measure_texts().items() if n in shown}
    texts.update(table_texts())
    texts.update(deneb_texts())

    for rule, pattern, note in RULES:
        hits = []
        for name, items in texts.items():
            for text in items:
                for match in re.finditer(pattern, text):
                    start = max(0, match.start() - 40)
                    snippet = " ".join(text[start:match.end() + 40].split())
                    where = ", ".join(sorted(shown.get(name, {"(model / chart)"})))
                    hits.append(f"  [{where}] {name}: …{snippet}…")
        print(f"\n## {rule} ({note}): {len(hits)}")
        print("\n".join(sorted(set(hits))))

    if args.words:
        counts = defaultdict(int)
        for items in texts.values():
            for text in items:
                for word in re.findall(r"[A-Za-zÀ-žé’']+", text):
                    counts[word.strip("'’")] += 1
        print("\n## words\n" + " ".join(sorted(w for w in counts if len(w) > 2)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
