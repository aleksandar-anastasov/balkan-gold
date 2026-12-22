"""Dump the PBIP report definition (powerbi/report) as one readable table per page.

Read-only: lists every visual's position, type, fields, visual-level filters, actions,
alt text, sync groups and interactions, so the Desktop build can be compared with
powerbi/home.md and powerbi/city-profile.md. Usage:

    python qa/audit_pbip.py            # Markdown to stdout
    python qa/audit_pbip.py --json     # the same data as JSON
"""

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFINITION = ROOT / "powerbi" / "report" / "balkan-gold.Report" / "definition"


def literal(node):
    """The plain value of a {"expr": {"Literal": {"Value": ...}}} node, else None."""
    try:
        value = node["expr"]["Literal"]["Value"]
    except (KeyError, TypeError):
        return None
    if isinstance(value, str) and len(value) >= 2 and value[0] == value[-1] == "'":
        return value[1:-1]
    return value


def field_name(field):
    """'Table[Column]' or 'Table.[Measure]' for a query field."""
    for kind, mark in (("Column", "[{}]"), ("Measure", ".[{}]")):
        if kind in field:
            entity = field[kind]["Expression"]["SourceRef"].get("Entity", "?")
            return entity + mark.format(field[kind]["Property"])
    if "Aggregation" in field:
        return "agg(" + field_name(field["Aggregation"]["Expression"]) + ")"
    return json.dumps(field)[:80]


def describe_filter(entry):
    """One visual-level filter as text: field, type and selected values."""
    name = field_name(entry["field"]) if "field" in entry else entry.get("name", "?")
    kind = entry.get("type", "")
    values = []
    condition = (entry.get("filter") or {}).get("Where", [])
    for where in condition:
        cond = where.get("Condition", {})
        for item in cond.get("In", {}).get("Values", []):
            values.extend(str(v.get("Literal", {}).get("Value")) for v in item)
        if "Not" in cond:
            values.append("NOT …")
        if "Comparison" in cond:
            values.append(json.dumps(cond["Comparison"])[:120])
    hidden = " (hidden)" if entry.get("isHiddenInViewMode") else ""
    locked = " (locked)" if entry.get("isLockedInViewMode") else ""
    selected = " = " + ", ".join(values) if values else " (no selection)"
    return f"{name} {kind}{selected}{hidden}{locked}"


def object_props(objects, key):
    """Literal properties of the first entry of objects[key]."""
    out = {}
    for entry in objects.get(key, []):
        for prop, node in entry.get("properties", {}).items():
            value = literal(node)
            if value is not None:
                out.setdefault(prop, value)
    return out


def visual_record(path, page):
    data = json.loads(path.read_text(encoding="utf-8"))
    pos = data.get("position", {})
    visual = data.get("visual", {})
    group = data.get("visualGroup")
    record = {
        "page": page["displayName"],
        "name": data["name"],
        "type": visual.get("visualType") or ("group" if group else "?"),
        "x": pos.get("x"), "y": pos.get("y"), "w": pos.get("width"), "h": pos.get("height"),
        "z": pos.get("z"), "tab": pos.get("tabOrder"),
        "hidden": bool(data.get("isHidden")),
        "parent": data.get("parentGroupName"),
        "fields": {},
        "filters": [],
        "title": None,
        "alt_text": None,
        "action": None,
        "sync": None,
        "html_measure": None,
        "deneb_spec": None,
        "slicer_mode": None,
        "hyperlinks": None,
    }
    for role, state in (visual.get("query", {}).get("queryState") or {}).items():
        record["fields"][role] = [field_name(p["field"]) for p in state.get("projections", [])]
    for entry in (data.get("filterConfig") or {}).get("filters", []):
        record["filters"].append(describe_filter(entry))

    container = visual.get("visualContainerObjects", {})
    title = object_props(container, "title")
    record["title"] = title.get("text") if str(title.get("show", "")).lower() == "true" else None
    general = object_props(container, "general")
    record["alt_text"] = general.get("altText")

    objects = visual.get("objects", {})
    link = object_props(container, "visualLink") or object_props(objects, "visualLink")
    if link:
        action = link.get("type")
        target = link.get("navigationSection") or link.get("webUrl") or link.get("bookmark") or ""
        record["action"] = f"{action} → {target}" if str(link.get("show")).lower() == "true" else f"(off) {action}"
    sync = visual.get("syncGroup")
    if sync:
        record["sync"] = f"{sync.get('groupName')} (filters {sync.get('fieldChanges')}, filter changes {sync.get('filterChanges')})"
    data_props = object_props(objects, "data")
    selection = object_props(objects, "selection")
    if data_props or selection:
        record["slicer_mode"] = ", ".join(
            f"{k}={v}" for k, v in {**data_props, **selection}.items()
        )
    if record["type"].startswith("htmlContent"):
        content = record["fields"].get("content") or record["fields"].get("values") or []
        record["html_measure"] = ", ".join(content) or json.dumps(record["fields"])
        record["hyperlinks"] = object_props(objects, "hyperlinks")
    if record["type"].startswith("deneb"):
        spec = object_props(objects, "vega").get("jsonSpec")
        record["deneb_spec"] = spec
    return record


def load():
    pages_meta = json.loads((DEFINITION / "pages" / "pages.json").read_text(encoding="utf-8"))
    result = []
    for page_id in pages_meta["pageOrder"]:
        page_dir = DEFINITION / "pages" / page_id
        page = json.loads((page_dir / "page.json").read_text(encoding="utf-8"))
        visuals = [visual_record(p, page) for p in sorted(page_dir.glob("visuals/*/visual.json"))]
        result.append({
            "id": page_id,
            "displayName": page["displayName"],
            "width": page.get("width"), "height": page.get("height"),
            "displayOption": page.get("displayOption"),
            "visibility": page.get("visibility", "visible"),
            "interactions": page.get("visualInteractions", []),
            "visuals": visuals,
        })
    return result


def markdown(pages):
    lines = []
    for page in pages:
        lines.append(f"## {page['displayName']} ({page['width']}×{page['height']}, "
                     f"{page['displayOption']}, {page['visibility']})\n")
        lines.append("| name | type | x | y | w | h | z | tab | content / fields | filters | action | alt | sync |")
        lines.append("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
        for v in sorted(page["visuals"], key=lambda r: (r["y"] or 0, r["x"] or 0)):
            content = v["html_measure"] or "; ".join(
                f"{role}: {', '.join(f)}" for role, f in v["fields"].items()
            )
            if v["deneb_spec"] is not None:
                content += " · spec " + str(len(v["deneb_spec"])) + " chars"
            lines.append("| " + " | ".join(str(x if x is not None else "") for x in (
                v["name"][:8], v["type"][:14] + (" (HIDDEN)" if v["hidden"] else ""),
                v["x"], v["y"], v["w"], v["h"], v["z"], v["tab"], content,
                "; ".join(v["filters"]), v["action"], "yes" if v["alt_text"] else "", v["sync"],
            )) + " |")
        if page["interactions"]:
            names = {v["name"]: v for v in page["visuals"]}
            lines.append("\nInteractions set:\n")
            for i in page["interactions"]:
                s, t = names.get(i["source"], {}), names.get(i["target"], {})
                lines.append(f"- {i['source'][:8]} ({s.get('html_measure') or s.get('type')}) → "
                             f"{i['target'][:8]} ({t.get('html_measure') or t.get('type')}): {i['type']}")
        lines.append("")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--json", action="store_true", help="print JSON instead of Markdown")
    args = parser.parse_args()
    if not DEFINITION.exists():
        sys.exit(f"No PBIP report definition at {DEFINITION}")
    pages = load()
    print(json.dumps(pages, indent=1, ensure_ascii=False) if args.json else markdown(pages))


if __name__ == "__main__":
    main()
