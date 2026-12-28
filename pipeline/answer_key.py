"""Test children with their right doses, for a pharmacist to sign.

    python3 pipeline/answer_key.py ALL

The doses are worked out here from the guideline's own words, by other code than the one behind the pages (src/disease/engine/dose.js).
tests/answer-key.test.js compares the two. Signatures are kept when the file is written again, as long as the row is the same.
"""
import csv
import json
import math
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FIELDS = ["child", "age_years", "age_months", "height_cm", "weight_kg", "bsa_m2", "plan", "course_number", "course", "drug", "guideline_words", "guideline_page", "right_dose", "times_a_day", "signed_by", "signed_on", "note"]
#        name, years, months, cm, kg
INFANTS = [("Infant of 2 months", 0, 2, 57, 5), ("Infant of 7 months", 0, 7, 68, 8), ("Infant of 11 months", 0, 11, 74, 9.3)]
CHILDREN = [("Child of 14 months", 1, 2, 77, 9.8), ("Child of 3 years", 3, 0, 95, 14), ("Child of 6 years", 6, 0, 115, 20.5), ("Child of 10 years", 10, 0, 138, 32),
            ("Adolescent of 16 years", 16, 0, 175, 78)]
AMOUNT = r"(\d+(?:\.\d+)?)(?:-(\d+(?:\.\d+)?))? ?(mg|mcg|IU)/(m2|kg)"
BY_BSA = ("blinatumomab", "imatinib")
IT = {"it-methotrexate": [(1, "6 mg"), (2, "8 mg"), (3, "10 mg"), (9, "12 mg"), (99, "15 mg")], "it-cytarabine-high": [(1, "20 mg"), (2, "30 mg"), (3, "50 mg"), (99, "70 mg")],
      "it-cytarabine-low": [(1, "12 mg"), (2, "20 mg"), (3, "30 mg"), (99, "40 mg")],
      "it-triple": [(1, "6 mg, 12 mg, 18 mg"), (2, "8 mg, 16 mg, 24 mg"), (3, "10 mg, 20 mg, 30 mg"), (99, "12 mg, 24 mg, 36 mg")]}


def right_dose(words, drug, infant, months, cm, kg):
    """One dose in the guideline's unit, before any rounding to tablets or vials."""
    if drug in IT:
        return next(d for limit, d in IT[drug] if months < limit * 12)
    bsa = round(math.sqrt(cm * kg / 3600) + 1e-9, 2)
    bracket = re.search(r"\[[^\]]*?" + AMOUNT + r"[^\]]*\]", words)
    plain = re.search(AMOUNT, re.sub(r"\[[^\]]*\]", " ", words))
    share = 1
    if infant and drug == "pegaspargase":
        share = 0.7 if months < 6 else 0.8
    elif infant and drug not in BY_BSA:
        # The expert's answers, worked out here by this code too (sources/<CODE>/decisions.json)
        if drug == "calcium-folinate" or drug == "dexamethasone" and "START of BLIN" in words:
            pass  # questions 26 and 28: by body surface area, as printed
        elif drug == "cytarabine" and not bracket:
            plain = re.search(AMOUNT, "2.5 mg/kg")  # question 10
        elif drug == "mercaptopurine" and bracket and bracket.group(1) == "0.83":
            plain = re.search(AMOUNT, "0.8 mg/kg")  # question 11
        else:
            plain = bracket
    if not plain:
        return None
    amounts = [float(x) * share * (bsa if plain.group(4) == "m2" else kg) for x in plain.groups()[:2] if x]
    limit = re.search(r"\(maximum dose ([\d.]+) (?:mg|mcg)(/day)?\)", words, re.I)
    if limit:
        times = 2 if limit.group(2) and "twice daily" in words.split(". If dose")[0] else 1
        amounts = [min(a, float(limit.group(1)) / times) for a in amounts]
    return "-".join(f"{a:.4g}" for a in amounts) + " " + plain.group(3)


def schedule(words, drug, dose):
    """(dose, times a day). "340 mg/m2 daily. If dose is above 600 mg, divide dose into twice daily": one daily amount, divided when it is large."""
    first = words.split(". If dose")[0]
    divide = re.search(r"If dose is above (\d+) mg, divide dose into twice daily", words)
    if divide:
        amount, unit = dose.split(" ")
        return (f"{float(amount) / 2:.4g} {unit}", 2) if float(amount) > int(divide.group(1)) else (dose, 1)
    return dose, 2 if re.search("twice daily|every 12 hours", first) else 1


def main(code):
    import cycle_answer_key
    from cycle_build import is_cycle_layout
    if is_cycle_layout(code):
        return cycle_answer_key.write(code, FIELDS)
    body = lambda n: next(v for v in json.loads((ROOT / f"content/{code}/{code}_{n}.json").read_text(encoding="utf-8")).values() if isinstance(v, list))[0]
    cycles, cards = body("CHEMOTHERAPY_CYCLES"), body("TREATMENT_BUNDLE_CARDS")
    rows = {}
    for sub in cycles["diseaseSubCodes"]:
        for r in sub["chemoCycles"]:
            rows.setdefault(r["cycle"], []).append(r)
    path, out, seen = ROOT / f"sources/{code}/answer-key.csv", [], {}
    for plan, courses in cards["planCourses"].items():
        if plan in cards.get("retiredPlans", {}):
            continue  # no doses are given from a plan that is not to be used
        for number, info in enumerate(courses, 1):
            infant = cycles["courses"][info["id"]]["infant"]
            for r in rows[info["id"]]:
                if r["drug"] == "crt" or r.get("omit") or "2/3 MTD" in r["guidelineText"]:
                    continue
                words = r["guidelineText"].split(" | ")[0]
                kind = (r["drug"], infant, re.sub(r"\s*(on )?Days? .*$", "", words))
                seen[kind] = seen.get(kind, 0) + 1
                group = INFANTS if infant else CHILDREN
                if seen[kind] > (len(group) if "maximum" in words or "divide" in words or r["drug"].startswith("it-") else 2):
                    continue
                name, years, months, cm, kg = group[-1] if "maximum" in words and seen[kind] == 1 else group[(seen[kind] + len(out)) % len(group)]
                dose = right_dose(words, r["drug"], infant, years * 12 + months, cm, kg)
                if dose:
                    dose, times = schedule(words, r["drug"], dose)
                    out.append({"times_a_day": times, "child": name, "age_years": years, "age_months": months, "height_cm": cm, "weight_kg": kg, "bsa_m2": round(math.sqrt(cm * kg / 3600) + 1e-9, 2), "plan": plan,
                                "course_number": number, "course": r["cycleName"], "drug": r["drugName"], "guideline_words": words, "guideline_page": cycles["courses"][info["id"]]["guidelinePages"][0],
                                "right_dose": dose, "signed_by": "", "signed_on": "", "note": ""})
    unique = {tuple(str(x[k]) for k in FIELDS[:14]): x for x in out}
    if path.exists():
        for old in csv.DictReader(path.open(encoding="utf-8")):
            row = unique.get(tuple(old[k] for k in FIELDS[:14]))
            if row:
                row.update({k: old[k] for k in FIELDS[14:]})
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(unique.values())
    print(f"{len(unique)} doses for {len(INFANTS) + len(CHILDREN)} test children, {sum(bool(x['signed_by']) for x in unique.values())} signed")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit("Say which disease: python3 pipeline/answer_key.py <CODE>")
    main(sys.argv[1])
