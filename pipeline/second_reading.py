"""Step 7. Rule R8: a second reader took a sample of plans from the guideline without seeing ours. This compares the two, row by row.

    python3 pipeline/second_reading.py ALL

Input: sources/<CODE>/second-reading.json and the documents in content/<CODE>/. Differences that were looked up on the page and
explained stand in sources/<CODE>/second-reading-settled.json; every other difference makes the run fail.
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DRUGS = {"it cytarabine": "it-cytarabine-high", "cranial radiotherapy": "crt", "methotrexate high dose": "methotrexate-iv", "methotrexate oral": "methotrexate-po"}
COURSES = [("Interim Maintenance", "IM"), ("Delayed Intensification", "DI"), ("Blinatumomab", "BLIN"), ("Protocol III Part A (IIIA)", "Protocol IIIA"),
           ("Protocol III Part B (IIIB)", "Protocol IIIB"), (" cycles 1-3", " Cycles 1-3"), (" cycles 4 and later", " Cycles ≥4")]


def course_name(text):
    for a, b in COURSES:
        text = text.replace(a, b)
    return re.sub(r"[ –]+", " ", text)


def days_of(days, words):
    if re.search(r"Day 0 or|^0 or 1", words or "") or days in ([0], [0, 1]):
        return "0 or 1"
    if days:
        return ",".join(map(str, days))
    return "in words"  # read by eye: imatinib "daily", folinate after each dose, twice weekly until the CSF is negative


def often(text):
    """How many times on a day of giving. The amount alone is not enough: imatinib once stood on the pages twice a day instead of once."""
    first = re.split(r"[;.] ", text or "")[0]
    return "x2" if re.search(r"twice daily|every 12 hours", first) else "x1"


WHO = r"CNS ?[1-3]|cRT|radiother|age ?(?:>=|≥|<) ?2|triple|option [AB]|WBC ?(?:>=|≥|<)"  # conditions that decide who gets the drug


def theirs(drug):
    amount = drug["dose"]
    amount = "age" if "age" in str(amount) else "-".join(f"{float(x):g}" for x in re.findall(r"[\d.]+", str(amount)))
    amount = "age" if drug["drug"].startswith("it ") else amount
    return DRUGS.get(drug["drug"], drug["drug"].replace(" ", "-")), amount + " " + re.sub(r"/day$", "", drug["unit"]) if amount != "age" else "age", days_of(drug["days"], drug.get("days_text")), often(drug.get("schedule")), "if" if re.search(WHO, drug.get("condition") or "", re.I) else ""


def ours(row, infant):
    dose = row.get("infantDose") if infant and row.get("infantDose") and not row["infantDose"].get("table") else row.get("dose") or {}
    if row["drug"].startswith("it-"):
        words = "age"
    elif row["drug"] == "crt":
        words = re.sub(r" ?cGy", "", row["drugdose"]) + " cGy"
    else:
        amounts = dose.get("amount")
        words = "-".join(f"{a:g}" for a in (amounts if isinstance(amounts, list) else [amounts] if amounts else [])) + f" {dose.get('unit')}/{dose.get('per')}"
    return row["drug"], words, days_of(row.get("dayList"), row["days"]), often(row.get("frequency")), "if" if re.search(WHO, " ".join([*row.get("when", []), row.get("omitIf", ""), row.get("limit", "")]), re.I) else ""


def main(code):
    import cycle_second_reading
    from cycle_build import is_cycle_layout
    import words_build
    if words_build.in_words(code):
        import words_second_reading
        return words_second_reading.compare(code)
    if is_cycle_layout(code):
        return cycle_second_reading.compare(code)
    body = lambda name: next(v for v in json.loads((ROOT / "content" / code / f"{code}_{name}.json").read_text(encoding="utf-8")).values() if isinstance(v, list))[0]
    cycles, cards = body("CHEMOTHERAPY_CYCLES"), body("TREATMENT_BUNDLE_CARDS")
    rows = {}
    for sub in cycles["diseaseSubCodes"]:
        for r in sub["chemoCycles"]:
            rows.setdefault(r["cycle"], []).append(r)
    path = ROOT / "sources" / code / "second-reading-settled.json"
    settled = json.loads(path.read_text(encoding="utf-8"))["settled"] if path.exists() else []
    compared = equal = 0
    open_points, used = [], Counter()
    reading = json.loads((ROOT / "sources" / code / "second-reading.json").read_text(encoding="utf-8"))["plans"]
    for plan in reading:
        mine = cards["planCourses"][plan["plan"]]
        names = [(re.sub(r"[ –]+", " ", rows[m["id"]][0]["cycleName"]), m) for m in mine]
        found = [course_name(c["name"]) for c in plan["courses"]]
        lines = []
        rows_before = compared
        if [n for n, _ in names] != found:
            lines.append(("courses", "", ", ".join(n for n, _ in names), ", ".join(found)))
        for (name, info), course in zip(names, plan["courses"]):
            infant = cycles["courses"][info["id"]]["infant"]
            a = Counter(ours(r, infant) for r in rows[info["id"]])
            b = Counter(theirs(d) for d in course["drugs"])
            compared += sum((a | b).values())
            equal += sum((a & b).values())
            lines += [(name, "only ours", *x) for x in (a - b).elements()] + [(name, "only second reader", *x) for x in (b - a).elements()]
            day = re.search(r"[Ff]rom Day (\d+) of", " ".join(course["notes"])) or re.match(r"Day (\d+) (?:of )?", course.get("start") or "")
            if day:
                compared += 1
                if f"Day {day.group(1)} of" in info.get("criteria", ""):
                    equal += 1
                else:
                    lines.append((name, "start", info.get("criteria", ""), " ".join(course["notes"])[:120]))
        if compared == rows_before:  # not to be explained away: an empty reading is no reading
            open_points.append(f"{plan['plan']}: nothing was compared")
        for line in lines:
            text = " | ".join(map(str, (plan["plan"], *line)))
            why = next((k for k, s in enumerate(settled) if re.search(s["match"], text)), None)
            if why is None:
                open_points.append(text)
            else:
                used[why] += 1
    print(f"{len(reading)} plans read twice: {compared} rows compared, {equal} equal, {sum(used.values())} explained, {len(open_points)} open")
    for k, s in enumerate(settled):
        print(f"   {used[k]:3}  {s['why']}")
    print("\n".join(open_points))
    return 1 if open_points else 0


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit("Say which disease: python3 pipeline/second_reading.py <CODE>")
    sys.exit(main(sys.argv[1]))
