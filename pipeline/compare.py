"""Step 4. Compare the team's workbook (checked by people) with the guideline tables, both ways, and list every difference.

    python3 pipeline/compare.py ALL --workbook "ALL_ARIA_Guide_Combined.xlsx" --out FOLDER
"""
import argparse
import csv
import json
import re
from collections import OrderedDict
from pathlib import Path

import plans as resolver
import workbook
from codes import CODES, code_for
from interpret import day_list

ROOT = Path(__file__).resolve().parent.parent
bare = lambda t: re.sub(r"[^a-z0-9<>≥≤%]+", "", t.lower())


def days_text(days):
    out, i = [], 0
    while i < len(days):
        j = i
        while j + 1 < len(days) and days[j + 1] == days[j] + 1:
            j += 1
        out.append(str(days[i]) if i == j else f"{days[i]}-{days[j]}" if j > i + 1 else f"{days[i]}, {days[j]}")
        i = j + 1
    return ", ".join(out)


def unique_plans(book):
    seen = OrderedDict()
    for branch in book["branches"]:
        if not branch["pointer"] and branch["plan"] not in seen:
            seen[branch["plan"]] = dict(branch, backbone="COG" if branch["subtype"].startswith("Ph") else branch["backbone"])
    return seen


def guideline_rows(course, plan):
    """code -> {day: [conditions]}; rows without days keep their wording"""
    out = {}
    rescue = any("5 mg/m2 every 6 hours" in r["text"] for r in course["rows"])
    for row in course["rows"]:
        if row["kind"] != "drug" or (row["drug"] == "calcium-folinate" and "5 mg/m2 every 6 hours" in row["text"]):
            continue
        if row["drug"] == "nelarabine" and course.get("omitNelarabine"):
            continue
        code = code_for(row, plan["age"] == "Infant", rescue) or f"no code: {row['text'][:60]}"
        entry = out.setdefault(code, {"days": {}, "words": [], "text": []})
        condition = " > ".join(row["when"]) or row.get("limit", "")
        entry["text"].append((condition + ": " if row["when"] else "") + row["text"])
        for day in row.get("dayList") or []:
            entry["days"].setdefault(day, []).append(condition)
        if not row.get("dayList"):
            entry["words"].append(row["text"])
        if " or " in row.get("days", ""):
            entry["days"].setdefault(1, []).append(condition)
    return out


def excel_rows(cycle):
    out = {}
    for code, days in cycle["drugs"]:
        entry = out.setdefault("ITMHACOG" if code == "ITMHA" else code, {"days": set(), "raw": []})
        entry["raw"].append(days)
        if re.match(r"^\s*\d", days):
            entry["days"] |= set(day_list(re.sub(r"\(.*?\)|q12h.*|x \d.*", "", days)))
    return out


def compare_course(course, cycle, plan):
    ours, theirs, found = guideline_rows(course, plan), excel_rows(cycle), []
    comment = bare(" ".join(cycle["comments"] + cycle["criteria"]))
    for code in ours:
        if code == "ITM" and code not in theirs and "Intrathecal" in theirs:
            continue  # the information text of this code holds the days for every CNS status
        if code in ("ITMHACOG", "ldITA") and "Intrathecal" in theirs:
            continue
        if code not in theirs:
            conditional = all(all(c) for c in ours[code]["days"].values()) and ours[code]["days"]
            said = all(bare(t.split(": ")[-1])[:18] in comment for t in ours[code]["text"])
            level = "note" if said else ("condition" if conditional else "drug")
            found.append((level, "In the guideline, no row in the Excel" + (" (it is in the comments)" if said else ""), code, "; ".join(ours[code]["text"]), ""))
            continue
        a, b = set(ours[code]["days"]), theirs[code]["days"]
        if a and b and a != b:
            always = {d for d, c in ours[code]["days"].items() if "" in c}
            if always <= b <= a:
                extra = sorted(a - b)
                if extra:
                    found.append(("condition", f"Days {days_text(extra)} apply only under a condition and are not in the Excel row", code, "; ".join(ours[code]["text"]), "; ".join(theirs[code]["raw"])))
            else:
                found.append(("days", "Other days", code, "; ".join(ours[code]["text"]), "; ".join(theirs[code]["raw"])))
        elif a and not b:
            found.append(("days", "Days cannot be read in the Excel", code, "; ".join(ours[code]["text"]), "; ".join(theirs[code]["raw"])))
        conditional = sorted(d for d, c in ours[code]["days"].items() if "" not in c and d in b)
        if conditional and b:
            words = {c for d in conditional for c in ours[code]["days"][d]}
            if not any(bare(w.split(" > ")[0])[:14] in comment for w in words):
                found.append(("condition", f"Days {days_text(conditional)} are only for: {' / '.join(sorted(words))[:200]}. The Excel comment does not say so", code, "; ".join(ours[code]["text"]), "; ".join(theirs[code]["raw"])))
    for code in theirs:
        if code not in ours and code != "Intrathecal":
            meaning = CODES.get(code)
            found.append(("drug", "In the Excel, not in the guideline table", code, "", f"{code} days {'; '.join(theirs[code]['raw'])}" + (f" = {meaning[0]} {meaning[1]}/{meaning[2]}" if meaning else "")))
    counts = " ".join(cycle["criteria"])
    if re.search(r"ANC ?≥ ?1000", counts) and course["phase"] not in ("Induction", "Induction (IA)"):
        found.append(("counts", "Counts to start the course", "", "ANC ≥750/µL and plt ≥75k/µL (text under the regimen tables)", counts))
    for row in course["rows"]:
        if row["kind"] == "note" and re.search(r"Omit [Dd]ay|Also give|count-?\s?dependent", row["text"]):
            if bare(row["text"])[:40] not in comment:
                found.append(("note", "Sentence of the guideline is not in the Excel comments", "", row["text"], ""))
    return found


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("code")
    parser.add_argument("--workbook", required=True)
    parser.add_argument("--out", required=True)
    options = parser.parse_args()
    tables = json.loads((ROOT / "sources" / options.code / "amg-tables.json").read_text(encoding="utf-8"))
    book = workbook.read(options.workbook)
    grouped, compared, clean_ones, rows_checked, unpaired, names = OrderedDict(), 0, 0, 0, [], {}
    for name, plan in unique_plans(book).items():
        source, courses = resolver.courses_of(tables, plan)
        theirs = book["plans"][name]
        if len(courses) != len(theirs):
            unpaired.append((name, source["page"], [c["label"] for c in courses], [n for _, n in theirs]))
        pool = list(theirs)
        for course in courses:
            key = lambda n: re.sub(r"[^a-z0-9]", "", n.lower().replace("capizzi mtx", "protocol m").replace("part 1/2", ""))
            label = key(course["label"])
            match = next((t for t in pool if key(t[1]) == label), None) or next((t for t in pool if key(t[1]).startswith(label) or label.startswith(key(t[1]))), None)
            if not match:
                continue
            pool.remove(match) if len(courses) == len(theirs) else None
            arm = "-GE10" if "≥10" in plan["age"] else "-LT10"
            cycle = book["cycles"].get(match[0]) or book["cycles"].get(match[0] + arm)
            if match[0] not in book["cycles"] and cycle:
                names.setdefault(match[0], set()).add(match[0] + arm)
            if not cycle:
                grouped.setdefault(("missing", "The plan names a course that is not defined in the Excel", match[0], course["label"], "", "", ""), []).append((name, source["page"]))
                compared += 1
                continue
            if course.get("transfer"):
                continue
            compared += 1
            rows_checked += len(guideline_rows(course, plan))
            result = compare_course(course, cycle, plan)
            clean_ones += not result
            for level, what, code, ours, excel in result:
                grouped.setdefault((level, what, match[0], course["label"], code, ours, excel), []).append((name, source["page"]))
    out = Path(options.out)
    out.mkdir(parents=True, exist_ok=True)
    with open(out / "differences.csv", "w", newline="", encoding="utf-8-sig") as file:
        writer = csv.writer(file)
        writer.writerow(["Kind", "What", "Excel course", "Phase", "Drug code", "Guideline says", "Excel says", "Guideline page (PDF)", "Plans"])
        for (level, what, cc, label, code, ours, excel), where in grouped.items():
            writer.writerow([level, what, cc, label, code, ours, excel, ", ".join(map(str, sorted({p for _, p in where}))), ", ".join(dict.fromkeys(n for n, _ in where))])
    kinds = {}
    for k in grouped:
        kinds[k[0]] = kinds.get(k[0], 0) + 1
    summary = {"plans": len(book["plans"]), "coursesCompared": compared, "identical": clean_ones, "drugRowsCompared": rows_checked, "differences": kinds,
               "otherCourseSplit": unpaired, "splitByAge": {k: sorted(v) for k, v in names.items()}}
    (out / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({k: v for k, v in summary.items() if k != "otherCourseSplit"}, indent=1), len(unpaired))


if __name__ == "__main__":
    main()
