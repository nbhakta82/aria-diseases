"""Step 3. Give every treatment plan its phases from the guideline, and resolve what differs inside one table cell:
age group, age at diagnosis, favorable risk, nelarabine. Nothing is calculated here; text that does not apply is left out."""
import copy
import re

from interpret import interpret

INFANT = "Infant"


def section_of(plan):
    """The guideline section and row of a plan, from its place in the decision tree."""
    stratum, down = plan["stratum"], plan["down"]
    blin = plan["blinatumomab"] == "Available"
    letter = stratum + ("b" if blin else "")
    if plan["subtype"].startswith("Ph"):
        return f"12.3.{'ABCDE'.index(stratum) + 1}", "All"
    lineage = "T-cell" if plan["subtype"] == "T-cell" else "B-cell"
    risk = plan["risk"]
    if plan["backbone"] == "COG":
        if down:
            section = f"12.1.{9 + 'ABCDE'.index(stratum)}"
        else:
            section = {"A": "12.1.1", "B": "12.1.2", "C": "12.1.3", "D": "12.1.4", "E": "12.1.5", "Cb": "12.1.6", "Db": "12.1.7", "Eb": "12.1.8"}[letter]
        return section, lineage if lineage == "T-cell" else ("SR" if risk.startswith("Standard") else "HR") + " B-cell"
    high = risk.startswith("High")
    if down:
        section = f"12.2.{13 + 2 * 'CDE'.index(stratum) + high}"
    else:
        section = {"C": 1, "D": 3, "E": 5, "Cb": 7, "Db": 9, "Eb": 11}[letter]
        section = f"12.2.{section + high}"
    if lineage == "T-cell":
        return section, ("HR" if high else "Non-HR") + " T-cell"
    return section, {"S": "SR", "I": "IR", "H": "HR"}[risk[0]] + " B-cell"


def find_row(tables, plan):
    section, label = section_of(plan)
    for row in tables["rows"]:
        if row["section"] == section and re.sub(r"[\^&]", "", row["row"]).lower() == label.lower():
            return row
    raise LookupError(f"{plan['plan']}: no table row {section} {label}")


def label_of(phase, part):
    name = re.sub(r"\s*(Repeat x|Give between).*", "", phase).strip().replace("Mainten-ance", "Maintenance").replace("IM#", "IM #")
    if name.startswith("Protocol III"):
        return "Protocol " + part if part else "Protocol III"
    if name in ("Interim Maintenance", "IM"):
        name = "IM"
    if not part:
        return name
    if part.startswith("Cycles"):
        return f"{name} – {part.split(' (')[0]}"
    return f"{name} – {part.replace('Part II', 'Part 2').replace('Part I', 'Part 1')}"


def applies(row, plan):
    """False for a line that can never apply to a patient on this plan."""
    when = " | ".join(row["when"] + row["headers"])
    text = row["text"]
    infant, risk = plan["age"] == INFANT, plan["risk"]
    if "Patients ≥10 years" in when and (infant or "<10" in plan["age"] or "Fav" in risk):
        return False
    if "Patients <10 years" in when and "≥10" in plan["age"]:
        return False
    if row.get("drug") == "doxorubicin" and "Omit DOXOrubicin for HRfav" in text and "Fav" in risk:
        return False
    if row["kind"] == "radiotherapy" and "§§" in text and plan["subtype"] == "T-cell" and risk.startswith("Standard") and plan["stratum"] in "DE":
        return False  # footnote §§ (page 147): standard risk T-cell patients in strata D and E do not get preventive radiotherapy; also page 109
    if text.startswith("NO IM #2 FOR HRfav") and "Fav" not in risk:
        return False
    return True


def tidy(row, plan):
    row = copy.deepcopy(row)
    row["when"] = [w for w in row["when"] if not w.startswith("Patients ")]
    row["headers"] = [w for w in row["headers"] if not w.startswith("Patients ")]
    if "Fav" not in plan["risk"]:
        row["text"] = re.sub(r"\s*Omit DOXOrubicin for HRfav¶?( patients)?", "", row["text"])
    return row


def courses_of(tables, plan):
    """-> page, [{label, phase, rows, transfer, omitNelarabine}] in the order of treatment"""
    source = find_row(tables, plan)
    favorable, no_nelarabine = "Fav" in plan["risk"], "nelarabine not available" in plan["risk"]
    out = []
    for phase in source["phases"]:
        parts = interpret(phase["text"])
        flat = [r for p in parts for r in p["rows"]]
        if not flat or all(r["text"] in ("-", "N/A") for r in flat):
            continue
        name = label_of(phase["phase"], None)
        if favorable and name == "IM #2":
            continue  # "NO IM #2 FOR HRfav"
        tail = []  # conditions written under the last part that speak about the whole phase
        if len(parts) > 1:
            tail = [r for r in parts[-1]["rows"] if r["kind"] == "radiotherapy" or "NOT held during concomitant cRT" in r["text"] or "give cRT during" in r["text"]
                    or r["text"].startswith(("Repeat 12-week", "At least 1 week", "After cycle"))]
        if name == "Maintenance" and len(parts) > 1:  # T-cell with nelarabine: two schedules in one cell
            late = parts[-1]["rows"]
            cut = next((i for i, r in enumerate(late) if "If nelarabine NOT available:" in r["when"] + r["headers"]), len(late))
            shared = [r for r in late[cut:] if "If nelarabine NOT available:" not in r["when"]]
            if no_nelarabine:
                extra = [dict(r, when=[], headers=[]) for r in late[cut:] if "If nelarabine NOT available:" in r["when"]]
                parts = [{"part": None, "rows": late[:cut] + extra + shared}]
            else:
                parts = [{"part": parts[0]["part"], "rows": parts[0]["rows"] + shared}, {"part": parts[1]["part"], "rows": late[:cut] + shared}]
            tail = []
        for index, part in enumerate(parts):
            rows = [tidy(r, plan) for r in part["rows"] if applies(r, plan)]
            if tail and index < len(parts) - 1:
                rows += [dict(tidy(r, plan), wholePhase=True) for r in tail if applies(r, plan) and (r["kind"] == "radiotherapy" or "cRT" in r["text"])]
            course = {"label": label_of(phase["phase"], part["part"]), "phase": name, "rows": rows}
            move = next((r for r in rows if r["text"].startswith("MOVE TO COG")), None)
            if move:
                course["transfer"] = move["text"]
                course["rows"] = [r for r in rows if r is not move and r["text"] != "OR"]
                course["choice"] = any(r["text"] == "OR" for r in rows)
            if no_nelarabine and any(r.get("drug") == "nelarabine" for r in rows):
                course["omitNelarabine"] = True
            out.append(course)
    return source, repeat_blocks(out)


def repeat_blocks(courses):
    """BFM high risk: Protocol III is given three times, with interim maintenance between the cycles."""
    three = [c for c in courses if c["label"] in ("Protocol IIIA", "Protocol IIIB")]
    between = [c for c in courses if c["label"] == "IM" and c["phase"] == "IM"]
    if len(three) != 2 or len(between) != 1:
        return courses
    at = courses.index(three[0])
    rest = [c for c in courses if c not in three and c not in between]
    return rest[:at] + three + between + three + between + three + rest[at:]
