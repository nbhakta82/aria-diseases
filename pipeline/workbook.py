"""Reads the team's combined workbook (plans, decision branches, courses). The workbook itself is not published."""
import re
import warnings
from collections import OrderedDict

warnings.filterwarnings("ignore")
clean = lambda v: re.sub(r"\s+", " ", str(v)).strip() if v is not None else ""


def plain_risk(text):
    """"All (one regimen) (<10 years)" -> "<10 years": one regimen for everybody is no risk group."""
    text = re.sub(r"^(—|All \(one regimen\))\s*", "", text)
    return text.strip("()") if re.match(r"^\([<≥]10 years\)$", text) else text


def read(path):
    import openpyxl

    book = openpyxl.load_workbook(path, data_only=True)
    rows = list(book["All plans (flat)"].iter_rows(values_only=True))
    head = [clean(h) for h in rows[0]]
    branches = []
    for values in rows[1:]:
        r = dict(zip(head, map(clean, values)))
        if not r["Treatment plan"]:
            continue
        category = r["Category"]
        branches.append({
            "plan": r["Treatment plan"], "regimen": r["Plan ID"], "stratum": r["Stratum"],
            "backbone": "BFM" if " BFM " in f" {r['Tab']} " else "COG", "imatinib": "imatinib" in r["Backbone"],
            "age": "Infant" if category == "Infant" else category.replace("Child/Adolescent", "").strip() or "Child",
            "down": r["Down syndrome"] == "Yes", "subtype": r["Subtype"],
            "blinatumomab": r["Blinatumomab"] if r["Blinatumomab"] != "—" else "", "risk": plain_risk(r["Risk"]),
            "pointer": r["Row type"] == "Pointer", "title": r["Regimen title (AMG)"], "tab": r["Tab"]})
    tcs = {}
    for sheet in book:
        if "Child-Adol" in sheet.title or "Infant" in sheet.title:
            table = [[clean(v) for v in r] for r in sheet.iter_rows(values_only=True)]
            top = next(i for i, r in enumerate(table) if "Plan ID" in r)
            column = {h: i for i, h in enumerate(table[top]) if h}
            for r in table[top + 1:]:
                if r[column["Treatment plan"]].startswith("ALL-"):
                    tcs[(sheet.title, plain_risk(r[column["Risk"]]), r[column["Treatment plan"]], sum(k[:3] == (sheet.title, plain_risk(r[column["Risk"]]), r[column["Treatment plan"]]) for k in tcs))] = r[column["TCS"]]
    cycles = OrderedDict()
    for r in book["Chemo Cycle_data"].iter_rows(min_row=2, values_only=True):
        if r[3]:
            c = cycles.setdefault(clean(r[3]), {"name": clean(r[2]), "drugs": [], "comments": [], "criteria": [], "length": ""})
            if r[4]:
                c["drugs"].append((clean(r[4]), clean(r[5])))
            if r[11]:
                c["comments"].append(str(r[11]).strip())
            if r[7]:
                c["criteria"].append(clean(r[7]))
            c["length"] = c["length"] or clean(r[10])
    plans = OrderedDict()
    for r in book["Plan ID Map"].iter_rows(min_row=2, values_only=True):
        if r[2]:
            plans[clean(r[2])] = [tuple(clean(x) for x in str(c).split("\n", 1)) for c in r[4:] if c]
    return {"branches": branches, "tcs": tcs, "cycles": cycles, "plans": plans}
