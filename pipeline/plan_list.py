"""Step 2. Derive the list of treatment plans from the guideline's own regimen tables.

    python3 pipeline/plan_list.py ALL            # the list
    python3 pipeline/plan_list.py ALL --check    # compare with sources/<CODE>/plans.json, both directions

One plan for each row of a regimen table, and one more wherever the text of the row divides patients: under 12 months,
under or over 10 years, nelarabine, favorable risk. No list from the content experts is needed for this. If they
have one, it is a check made by people.
"""
import argparse
import json
import re
from collections import namedtuple
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
Plan = namedtuple("Plan", "stratum backbone down subtype blinatumomab age risk nelarabine")
RISKS = {"SR": "Standard", "HR": "High", "IR": "Intermediate", "Non-HR": "Non-High"}


def plans_of(row, notes):
    title, name = row["title"], re.sub(r"[\^&]", "", row["row"])
    text = "\n".join(p["text"] for p in row["phases"])
    stratum = re.search(r"Stratum ([A-E])", title).group(1)
    down = "(Down Syndrome)" in title
    if "Philadelphia" in title:
        backbone, subtype, risk = "", "Ph positive", ""
    else:
        backbone = title.split()[0]
        subtype = "T-cell" if "t-cell" in name.lower() else "B-cell"
        risk = RISKS.get(name.split()[0], "")
    blinatumomab = ""
    if subtype == "B-cell" and not down:
        blinatumomab = "Available" if "[blinatumomab available" in title else "Not available"

    risks = [risk]
    if backbone == "COG" and subtype == "T-cell":
        divided = re.search(r"T-cell SR|SR T-cell|SR patients|HR patients", text + "\n".join(notes))
        risks = ["Standard", "High"] if divided else [""]
    nelarabine = ["not available", "available"] if "elarabine" in text else [""]
    ages = ["<10 years", "≥10 years"] if re.search(r"Patients ≥\s*10 years", text) else ["Child"]

    found = [Plan(stratum, backbone, down, subtype, blinatumomab, a, r, n) for a in ages for r in risks for n in nelarabine]
    if "HRfav" in text and risk == "High":
        found.append(Plan(stratum, backbone, down, subtype, blinatumomab, "Child", "High Fav", ""))
    if re.search(r"age <\s*12 months", text):
        infant_risk = "" if backbone == "COG" and subtype == "T-cell" else risk
        found += [Plan(stratum, backbone, down, subtype, blinatumomab, "Infant", infant_risk, n) for n in nelarabine]
    return found


def derive(code):
    tables = json.loads((ROOT / "sources" / code / "amg-tables.json").read_text(encoding="utf-8"))
    found = {}
    for row in tables["rows"]:
        for plan in plans_of(row, tables["notes"].get(row["section"], [])):
            found.setdefault(plan, row)  # T-cell rows are printed again under "blinatumomab available": the first one counts, as in plans.py
    return found


def of_team(branch):
    risk = branch["risk"]
    nelarabine = re.search(r"nelarabine (not available|available)", risk)
    risk = re.sub(r"\(.*?\)|\b(All|Risk)\b|[<≥]\s*10 years", "", risk).strip()
    ph = branch["subtype"].startswith("Ph")
    return Plan(branch["stratum"], "" if ph else branch["backbone"], branch["down"], "Ph positive" if ph else branch["subtype"],
                branch["blinatumomab"] if branch["subtype"] == "B-cell" and not branch["down"] else "",
                branch["age"], risk, nelarabine.group(1) if nelarabine else "")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("code")
    parser.add_argument("--check", action="store_true")
    options = parser.parse_args()
    import cycle_build
    import words_build
    if words_build.in_words(options.code):
        return words_build.check_plans(options.code)
    if cycle_build.is_cycle_layout(options.code):
        return cycle_build.check_plans(options.code)
    ours = derive(options.code)
    if not options.check:
        for plan, row in ours.items():
            print(row["section"], *(str(v) for v in plan if v != ""), sep=" | ")
        print(len(ours), "plans")
        return 0
    team = {}
    for branch in json.loads((ROOT / "sources" / options.code / "plans.json").read_text(encoding="utf-8"))["branches"]:
        if not branch["pointer"]:
            team.setdefault(of_team(branch), []).append(branch["plan"])
    for plan in sorted(set(team) - set(ours)):
        print("only in the team's list:", team[plan], plan)
    for plan in sorted(set(ours) - set(team)):
        print("only from the guideline:", ours[plan]["section"], ours[plan]["row"], plan)
    print(f"{len(ours)} from the guideline, {len(team)} in the list, {len(set(ours) & set(team))} the same")
    return 0 if set(ours) == set(team) else 1


if __name__ == "__main__":
    raise SystemExit(main())
