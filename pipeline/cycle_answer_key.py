"""The answer key for a guideline with one table for each kind of cycle. Run through answer_key.py.

Works from the words of sources/<CODE>/amg-tables.json, with other code than the builder (cycle_build.py) and the page (dose.js):
it looks up the row of the band table that holds the child's body surface area, or multiplies, and applies the printed maximum.
"""
import csv
import json
import math
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
#         name, years, months, cm, kg. Each plan takes the children whose age it allows
CHILDREN = [("Infant of 3 months", 0, 3, 60, 5.8), ("Infant of 5 months", 0, 5, 65, 7), ("Infant of 6 months", 0, 6, 67, 7.6), ("Child of 14 months", 1, 2, 77, 9.8), ("Child of 2 years", 2, 6, 90, 13),
            ("Child of 3 years", 3, 0, 94, 13.2), ("Child of 6 years", 6, 0, 115, 20.5), ("Child of 10 years", 10, 0, 138, 32), ("Adolescent of 17 years", 17, 0, 180, 84)]


NEWBORNS = [("Infant of 1 month", 0, 1, 54, 4.2), ("Infant of 2 months", 0, 2, 57, 5)]  # only where a regimen gives doses by weight to infants
flat = lambda name: re.sub(r"\W", "", name).lower()


def top_age(regimen):
    """"≤2 months" in the name of a regimen, "younger or equal to 3 months" in its first lines: the first month of age that is too old."""
    found = re.search(r"(?:≤|younger or equal to )\s*(\d+) months", " ".join([regimen["name"], *regimen["tables"][0]["before"]]))
    return int(found.group(1)) + 1 if found else 10**6


def by_age(words, months):
    for line in words.split("\n")[1:]:
        age, dose = line.split(": ")
        year = 12 if "year" in age else 1
        first, last = (re.findall(r"\d+", age) * 2)[:2]
        if age.startswith("<") and months < int(first) * year or age.startswith(">") and months > int(first) or "-" in age and int(first) * year <= months and (months < int(last) * year if year == 12 else months <= int(last)):
            return dose
    return None


def rounding(row, bands, notes):
    """The step a dose is rounded to, where the words about this drug state one, and the direction. Its own reading, not the builder's."""
    name = flat(re.sub(r"[*†‡§]", "", row["drug"]))
    words = [row["dose"], row["notes"], *(n for n in notes if name in flat(n))]
    words += [" ".join(r) for b in bands if flat(b["drug"]) == name and f"{b['amount']:g} mg" in row["dose"] for r in b["rows"]]
    for sentence in re.split(r"(?<=[.;])\s+", " ".join(" ".join(words).split())):
        found = re.search(r"(?i)round(?:ed)?\b.*?(?:(up|down) )?to (?:the )?nearest (\d+(?:\.\d+)?) ?(mg|mcg)\b", sentence)
        if found and not re.search(r"(?i)\bmay\b.*round", sentence):
            return float(found.group(2)), {"up": math.ceil, "down": math.floor}.get((found.group(1) or "").lower(), lambda x: math.floor(x + 0.5))
    return None


def right_dose(row, months, bsa, kg, bands, notes=()):
    words = row["dose"]
    step = rounding(row, bands, notes)
    rounded = (lambda v: step[1](v / step[0] + (1e-9 if step[1] is math.floor else -1e-9 if step[1] is math.ceil else 0)) * step[0]) if step else (lambda v: v)
    if words.startswith("Age-based"):
        return by_age(words, months), 1
    times = 4 if re.search("every 6 hours", words + row["notes"]) else 2 if "twice daily" in words else 1
    weight = re.search(r"Weight >(\d+) kg: ([\d.]+) mg/m²/day\s+Weight ≤\1 kg: ([\d.]+) mg/kg/day", words)
    if weight:
        return f"{rounded(float(weight.group(2)) * bsa if kg > int(weight.group(1)) else float(weight.group(3)) * kg):.4g} mg", times
    small = re.search(r"<([\d.]+) BSA: (?:See|Refer to) ", words)
    amount = re.search(r"(\d[\d.]*)(?: to (\d+))? (mg|mcg)/(m²|kg)", words)
    if not amount:
        return None, times
    if small and bsa < float(small.group(1)):
        name = flat(re.sub(r"[*†‡§]", "", row["drug"]))
        table = next(b for b in bands if flat(b["drug"]) == name and b["amount"] == float(amount.group(1)))
        for size, dose in (r for r in table["rows"] if re.match(r"\d", r[0])):
            low, high = size.replace(" m²", "").split("-")
            if float(low) - 1e-9 <= bsa <= float(high) + 1e-9:
                return dose.replace(" twice daily", ""), times
        return None, times
    size = bsa if amount.group(4) == "m²" else kg
    values = [rounded(float(a) * size) for a in amount.groups()[:2] if a]
    top = re.search(r"Maximum dose:\s*(\d+) (mg|grams)", words)
    if top:
        values = [min(v, int(top.group(1)) * (1000 if top.group(2) == "grams" else 1)) for v in values]
    return "-".join(f"{v:.4g}" if v < 10000 else f"{v:.0f}" for v in values) + " " + amount.group(3), times


def write(code, fields):
    body = lambda n: next(v for v in json.loads((ROOT / f"content/{code}/{code}_{n}.json").read_text(encoding="utf-8")).values() if isinstance(v, list))[0]
    tables = json.loads((ROOT / f"sources/{code}/amg-tables.json").read_text(encoding="utf-8"))
    courses, cards = body("CHEMOTHERAPY_CYCLES")["courses"], body("TREATMENT_BUNDLE_CARDS")
    order = [{**t, "tooOld": top_age(r)} for r in tables["regimens"] for t in r["tables"]]  # the courses stand in the order of the guideline's tables
    if len(order) != len(courses):
        raise SystemExit("Another number of tables than courses")
    limits = {r["bundle"]: r.get("ageLimits", {}) for sub in body("TREATMENT_STRATUM")["diseaseSubCodes"] for r in sub["stratumTable"]}
    children = (NEWBORNS if any(t["tooOld"] < 12 for t in order) else []) + CHILDREN
    out, seen, left = [], set(), set()
    for (cid, course), table in zip(courses.items(), order):
        for plan in {json.dumps(limits[p], sort_keys=True): p for p in reversed(course["usedBy"])}.values():
            number = next(n for n, i in enumerate(cards["planCourses"][plan], 1) if i["id"] == cid)
            fits = [c for c in children if limits[plan].get("from", 0) <= c[1] * 12 + c[2] < min(limits[plan].get("below", 10**6), table["tooOld"])]
            for row in table["rows"]:
                kind = (limits[plan].get("from"), limits[plan].get("below"), re.sub(r"\W", "", row["drug"]).lower(), row["route"], re.sub(r"\s|/dose|[‡§]", "", row["dose"]).replace("SeeA", "RefertoA"), "every 6 hours" in row["notes"])
                if kind in seen:
                    continue
                seen.add(kind)
                for name, years, months, cm, kg in fits:
                    bsa = round(math.sqrt(cm * kg / 3600) + 1e-9, 2)
                    dose, times = right_dose(row, years * 12 + months, bsa, kg, tables["bands"], table["notes"])
                    if not dose:
                        left.add(row["drug"])
                        continue
                    words = "; ".join(filter(None, (" ".join(row[k].split("\n")) for k in ("drug", "route", "dose", "day", "notes"))))
                    out.append({"child": name, "age_years": years, "age_months": months, "height_cm": cm, "weight_kg": kg, "bsa_m2": bsa, "plan": plan, "course_number": number, "course": course["cycleName"],
                                "drug": re.sub(r"[*†‡§]", "", row["drug"]), "guideline_words": words, "guideline_page": table["page"], "right_dose": dose, "times_a_day": times, "signed_by": "", "signed_on": "", "note": ""})
    if (ROOT / "sources" / code / "layout.json").exists() and json.loads((ROOT / "sources" / code / "layout.json").read_text(encoding="utf-8")).get("treatmentInWords"):
        # Many plans share a cycle: the same dose for the same child is signed once
        out = list({(x["child"], x["guideline_words"], x["right_dose"]): x for x in reversed(out)}.values())[::-1]
    path = ROOT / f"sources/{code}/answer-key.csv"
    unique = {tuple(str(x[k]) for k in fields[:14]): x for x in out}
    if path.exists():
        for old in csv.DictReader(path.open(encoding="utf-8")):
            row = unique.get(tuple(old[k] for k in fields[:14]))
            if row:
                row.update({k: old[k] for k in fields[14:]})
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(unique.values())
    print(f"{len(unique)} doses for {len(children)} test children, {sum(bool(x['signed_by']) for x in unique.values())} signed. Left out, because they are not a dose of a drug: {', '.join(sorted(left)) or 'none'}")
