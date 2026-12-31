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


def weeks_in(text):
    """"1, 3, 5", "1-6", "2, 5,\n8" -> the weeks as numbers."""
    out = []
    for part in re.sub(r"[^\d,\-]", "", text or "").split(","):
        if part:
            a, _, b = part.partition("-")
            out += range(int(a), int(b or a) + 1)
    return out


def cycle_tables(chapter, entry):
    """A regimen of cycles that differ (regimens.json, cycles): the rows of the guideline's table that have a dose in the weeks of each cycle;
    cycles with the same rows (counted from the cycle's first week) are one course. Its own reading, not the builder's."""
    length, seen, out = entry.get("cycleWeeks", 3), {}, []
    for cycle in entry["cycles"]:
        table, first = chapter["tables"][cycle["table"]], cycle["start"]
        rows = [r for r in table["rows"] if not r["week"].strip() or any(first <= w < first + length for w in weeks_in(r["week"]))]
        sign = tuple((flat(r["drug"]), r["route"], r["dose"], r["day"], tuple(w - first + 1 for w in weeks_in(r["week"]) if first <= w < first + length)) for r in rows)
        if sign not in seen:
            seen[sign] = True
            out.append({**table, "rows": rows})
    return out


def reduced_table(tables, words, drug, months, kg):
    """"<12 kg: Refer to Appendix II for SIOP weight-based dose reductions. ≥12 kg: ..." -> (the dose of a child below the limit, or the words above it)."""
    found = re.match(r"<([\d.]+) (kg|years? of age): Refer to Appendix II for (SIOP|COG|AHOPCA) weight-based dose reductions\.?[*†‡§¶#|]*\s*≥([\d.]+) (?:kg|years? of age):\s*(.*)$", " ".join(words.split()))
    if not found:
        return None
    limit, unit, approach, rest = float(found.group(1)), found.group(2), found.group(3), found.group(5)
    measure, below = (kg, kg < limit) if unit == "kg" else (months, months < limit * 12)
    if not below:
        return "above", rest
    same = lambda x: re.sub(r"[*†‡§¶#|\s]", "", x).lower()  # the signs of a variant stay: "(V)" is not "(V+)", "(D)" is not "(D-)"
    name = same(drug)
    for given in tables.get("reducedDoseInstead", []):  # the guideline's figure replaced by the content expert, with a named source
        if given["for"][0] == approach and same(given["for"][1]) == name:
            step = next(x for x in given["steps"] if kg < x["below"])
            return "dose", (step["amount"] * kg, step["unit"])
    for table in (t for t in tables.get("reductions", []) if t["approach"].startswith(approach)):
        row = next((r for r in table["rows"] if same(r[0]) == name), None)
        if not row:
            continue
        if approach == "SIOP":
            cell = row[1] if kg < 5 else row[2]
        elif approach == "COG":
            cell = row[2]
        elif (table["title"].strip() == "<1 year") == (months < 12):
            cell = row[1]
        else:
            continue
        got = re.search(r"([\d.]+) (mg|mcg)/(kg|m²)", cell)
        return ("dose", None) if not got else ("dose", (float(got.group(1)) * (kg if got.group(3) == "kg" else 0), got.group(2)))
    for given in tables.get("reducedDoseFrom", []):  # a dose that the content expert took from a named source (regimens.json, confirmed)
        if given["for"][0] == approach and same(given["for"][1]) == name:
            step = next(x for x in given["steps"] if kg < x["below"])
            return "dose", (step["amount"] * kg, step["unit"])
    return "none", None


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


def right_dose(row, months, bsa, kg, bands, notes=(), tables=None, young=None):
    words = row["dose"]
    cut = reduced_table(tables or {}, words, row["drug"], months, kg) if tables else None
    if cut and cut[0] == "dose":  # a child below the weight or age: the dose of the guideline's table of reduced doses, or none
        if cut[1] is None:
            return None, 1
        return f"{cut[1][0]:.4g} {cut[1][1]}", 1
    if cut and cut[0] == "none":
        return None, 1
    if cut:
        words = cut[1]
    step = rounding(row, bands, notes)
    rounded = (lambda v: step[1](v / step[0] + (1e-9 if step[1] is math.floor else -1e-9 if step[1] is math.ceil else 0)) * step[0]) if step else (lambda v: v)
    if words.startswith("Age-based"):
        return by_age(words, months), 1
    times = 4 if re.search("every 6 hours", words + row["notes"]) else 2 if "twice daily" in words else 1
    weight = re.search(r"Weight >(\d+) kg: ([\d.]+) mg/m²/day\s+Weight ≤\1 kg: ([\d.]+) mg/kg/day", words)
    if weight:
        return f"{rounded(float(weight.group(2)) * bsa if kg > int(weight.group(1)) else float(weight.group(3)) * kg):.4g} mg", times
    small = re.search(r"<([\d.]+)(?: m²)? BSA: (?:See|Refer to) ", row["dose"]) or re.search(r"Refer to Appendix II for COG dosing of children with BSA <([\d.]+) m²", words)
    half = young is not None and months < young["below"] and flat(re.sub(r"[*†‡§]", "", row["drug"])) in young["drugs"] and bool(small)  # vincristine of a dose band, under 1 year
    amount = re.search(r"(\d[\d.]*)(?: to (\d+))? (mg|mcg)/(m²|kg)", words)
    if not amount:
        return None, times
    if small and bsa < float(small.group(1)):
        name = flat(re.sub(r"[*†‡§]", "", row["drug"]))
        table = next(b for b in bands if flat(b["drug"]) == name and b["amount"] == float(amount.group(1)))
        for size, dose in (r for r in table["rows"] if re.match(r"\d", r[0])):
            low, high = size.replace(" m²", "").split("-")
            if float(low) - 1e-9 <= bsa <= float(high) + 1e-9:
                got = dose.replace(" twice daily", "")
                return (f"{float(re.sub(r'[^\d.]', '', got)) * young['factor']:.4g} {re.sub(r'[\d. ]', '', got)}" if half else got), times
        return None, times
    size = bsa if amount.group(4) == "m²" else kg
    values = [rounded(float(a) * size * (young["factor"] if half else 1)) for a in amount.groups()[:2] if a]
    top = re.search(r"Maximum dose:\s*(\d+(?:\.\d+)?) (mg|grams)", words)
    if top:
        values = [min(v, float(top.group(1)) * (1000 if top.group(2) == "grams" else 1)) for v in values]
    return "-".join(f"{v:.4g}" if v < 10000 else f"{v:.0f}" for v in values) + " " + amount.group(3), times


def write(code, fields):
    body = lambda n: next(v for v in json.loads((ROOT / f"content/{code}/{code}_{n}.json").read_text(encoding="utf-8")).values() if isinstance(v, list))[0]
    tables = json.loads((ROOT / f"sources/{code}/amg-tables.json").read_text(encoding="utf-8"))
    courses, cards = body("CHEMOTHERAPY_CYCLES")["courses"], body("TREATMENT_BUNDLE_CARDS")
    settings = json.loads((ROOT / f"sources/{code}/regimens.json").read_text(encoding="utf-8"))
    tables = {**tables, "reducedDoseFrom": settings.get("confirmed", {}).get("reducedDoseFrom", []), "reducedDoseInstead": settings.get("confirmed", {}).get("reducedDoseInstead", [])}
    young = None
    disease = json.loads((ROOT / f"content/{code}/disease.json").read_text(encoding="utf-8"))
    if disease.get("ageReductions"):  # a dose by body surface area, of some drugs, for children below an age (the guideline's own sentence is in disease.json)
        rule = disease["ageReductions"][0]
        young = {"below": rule["below"], "drugs": {flat(d) for d in rule["drugs"]}, "factor": rule["factor"][0] / rule["factor"][1]}
    if any(e.get("cycles") for e in settings["regimens"]):  # the courses stand in the order of regimens.json; a regimen of cycles has one course for each different cycle
        order = []
        for e in settings["regimens"]:
            chapter = next(x for x in tables["regimens"] if re.search(e["match"], x["name"]))
            order += [{**t, "tooOld": top_age(chapter)} for t in (cycle_tables(chapter, e) if e.get("cycles") else [chapter["tables"][k] for k in e["tables"]])]
    else:
        order = [{**t, "tooOld": top_age(r)} for r in tables["regimens"] for t in r["tables"]]  # the courses stand in the order of the guideline's tables
    if len(order) != len(courses):
        raise SystemExit(f"Another number of tables than courses: {len(order)} and {len(courses)}")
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
                    dose, times = right_dose(row, years * 12 + months, bsa, kg, tables["bands"], table["notes"], tables, young)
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
