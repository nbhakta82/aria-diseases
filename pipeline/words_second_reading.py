"""Rule R8 for a guideline whose tables of patients give the treatment as sentences. Run through second_reading.py.

The blind reader reads everything: every row of patients with what its sentences and footnotes mean, every cycle, every dose band.
Compared are survival group, risk, stage and age; every chemotherapy with the most cycles it can have and whether it is given to all;
surgery, radiotherapy, transplant; and each drug, dose, unit, times a day, days, maximum and band. What differs is looked up on the
page and explained in second-reading-settled.json, or repaired. The reading keeps its own words; "row" is table.row of the guideline.
"""
import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
plain = lambda t: re.sub(r"[^a-z0-9<>≥≤.]+", "", re.sub(r"\([^)]*\)|(?i:bolus)", "", str(t or "")).lower().replace("²", "2"))
drug = lambda t: re.sub(r"[^a-z0-9]+", "", re.sub(r"\([^)]*\)|[*†‡§]", "", str(t)).lower())
number = lambda x: None if x in (None, "") else float(x)


def compare(code, root=ROOT):
    root = Path(root)
    load = lambda p: json.loads(p.read_text(encoding="utf-8"))
    body = lambda n: next(v for v in load(root / "content" / code / f"{code}_{n}.json").values() if isinstance(v, list))[0]
    base = root / "sources" / code
    reading, settings, tables, ids = load(base / "second-reading.json"), load(base / "regimens.json"), load(base / "amg-tables.json"), load(base / "plans.json")["plans"]
    path = base / "second-reading-settled.json"
    settled = load(path)["settled"] if path.exists() else []
    cards, cycles = body("TREATMENT_BUNDLE_CARDS"), body("CHEMOTHERAPY_CYCLES")
    branches = {r["bundle"]: r for sub in body("TREATMENT_STRATUM")["diseaseSubCodes"] for r in sub["stratumTable"]}
    plans, rows = {}, {}
    for sub in cards["diseaseSubCodes"]:
        for c in sub["treatmentBundleCards"]:
            plans.setdefault(c["bundle"], []).append(c)
    for sub in cycles["diseaseSubCodes"]:
        for r in sub["chemoCycles"]:
            rows.setdefault(r["cycle"], []).append(r)
    lines, done = [], Counter()

    def same(where, what, ours, theirs):
        done["all"] += 1
        if ours == theirs:
            done["equal"] += 1
        else:
            lines.append(f"{where} | {what} | ours {ours} | second reader {theirs}")

    # ---- patients: the plans stand in plans.json in the order of the guideline's rows
    order, count = {}, Counter()
    for p in ids:
        table = p["patients"].split(" | ")[0].split()[1]
        count[table] += 1
        order[f"{table}.{count[table]}"] = p["plan"]
    read = {p["row"]: p for p in reading["plans"]}
    same("plans", "rows", sorted(order), sorted(read))
    groups = settings["readerRegimens"]  # {our group: {"courses": pattern, "names": [...]}}
    group_of = lambda name: next((g for g, v in groups.items() if plain(name) in [plain(n) for n in v["names"]]), plain(name))
    for row, p in read.items():
        plan = order.get(row)
        if not plan:
            continue
        b, mine = branches[plan], plans[plan]
        where = f"{row} {plan}"
        same(where, "survival group", b["TCS"], p["tcs"][:1])
        same(where, "risk", b["riskClassification"], p["risk"])
        same(where, "stage", b["stage"], p["stage"])
        same(where, "age", plain(b["age"].replace("Any age", "Any").replace(" months", "")), plain(p["age"]))
        same(where, "marker", plain(b["histology"]).strip("."), plain(p["marker"]).strip("."))
        given = [cid for c in mine for cid in json.loads(c["chemoCycles"])]
        # "with": another course that must be in the plan, "without": one that must not (a drug given alone is no short form of the whole regimen)
        fits = lambda v: (not v.get("with") or any(re.search(v["with"], x) for x in given)) and not (v.get("without") and any(re.search(v["without"], x) for x in given))
        ours = Counter(g for cid in given for g, v in groups.items() if re.search(v["courses"], cid) and fits(v))
        theirs = Counter()
        for c in p["chemo"]:
            theirs[group_of(c["regimen"])] += int(c["cycles_max"] or 1)  # steps under different conditions add up: the most a patient can get. No number: one, with an open end
        for g in sorted(set(ours) | set(theirs)):
            same(where, f"cycles of {g}", ours.get(g, 0), theirs.get(g, 0))
        kinds = [c["cardType"] for c in mine]
        same(where, "surgery", "Surgery" in kinds, p["surgery"] != "no")
        same(where, "radiotherapy", "Radiotherapy" in kinds, p["radiotherapy"] != "no")
        same(where, "transplant", "Autologous Stem Cell Transplant" in kinds, bool(p["transplant"]))
        rt = " ".join(c["cardDescription"] for c in mine if c["cardType"] == "Radiotherapy")
        # The dose of the card against the reading's; sizes of one fraction are no dose. What else to leave out: regimens.json, "radiotherapyIgnore"
        def gray(t):
            text = str(t)
            for pattern in [r"(?i)fractions? of [\d.]+ ?Gy", *settings.get("radiotherapyIgnore", [])]:
                text = re.sub(pattern, "", text)
            return sorted(set(re.findall(r"([\d.]+) ?Gy(?! ?(?:/|per))", text)))
        same(where, "dose of radiotherapy", gray(rt), gray(p.get("radiotherapy_dose")))

    # ---- cycles: both in the order of the guideline's tables
    theirs = [(r, c) for r in reading["regimens"] for c in r["cycles"]]
    same("courses", "number", len(rows), len(theirs))
    courses = [cid for cid in cycles["courses"]]
    for cid, (regimen, cycle) in zip(courses, theirs):
        mine = rows[cid]
        same(cid, "length", int(re.sub(r"\D", "", mine[0].get("cycleLength", "")) or 0), int(cycle.get("length_days") or 0))
        same(cid, "drugs", [drug(r["drugName"]) for r in mine], [drug(d["drug"]) for d in cycle["drugs"]])
        for r, d in zip(mine, cycle["drugs"]):
            where, dose = f"{cid} {r['drug']}", r.get("dose") or {}
            same(where, "route", plain(r["route"]), plain(d["route"]))
            same(where, "dose", number(dose.get("amount")), number(d.get("dose")))
            if dose:
                same(where, "unit", f"{dose['unit']}/{dose['per']}", str(d["unit"]).replace("²", "2"))
            same(where, "times", r.get("divide") or (2 if r.get("frequency") == "twice daily" else 1), int(re.sub(r"\D.*", "", str(d.get("times_a_day") or 1)) or 1))
            same(where, "days", r.get("dayList") or "words", d.get("days") or "words")
            if not r.get("dayList"):
                same(where, "first day in words", re.findall(r"\d+", r["days"]), re.findall(r"\d+", str(d["days_text"]))[:1])
            same(where, "maximum", number((r.get("max") or {}).get("amount")), number("".join(re.findall(r"[\d.]+", str(d.get("max") or ""))[:1])))
            same(where, "dose band", bool(r.get("bands")), bool(d.get("dose_band")))
            same(where, "weight rule", bool(r.get("byWeight")), bool(d.get("weight_rule")) and d.get("dose") is None)
    key = lambda name, amount: (drug(name), float(amount))
    mine = {key(b["drug"], b["amount"]): b for b in tables["bands"]}
    other = {key(b["drug"], b["per_m2"]): b for b in reading["bands"]}
    same("bands", "tables", sorted(mine), sorted(other))
    for k, b in other.items():
        if k in mine:
            size = lambda t: "-".join(f"{float(n):g}" for n in re.findall(r"[\d.]+", re.sub("m²|m2", "", str(t))))
            same(f"band {k}", "rows", [(size(r[0]), float(re.findall(r"[\d.]+", r[1])[0])) for r in mine[k]["rows"] if re.match(r"\d", r[0])], [(size(r[0]), float(re.findall(r"[\d.]+", str(r[1]))[0])) for r in b["rows"] if not re.search("≥|max", str(r[0]), re.I)])

    open_points, why = [], Counter()
    for line in lines:
        hit = next((n for n, s in enumerate(settled) if re.search(s["match"], line)), None)
        if hit is None:
            open_points.append(line)
        else:
            why[hit] += 1
    if len(read) < len(ids) or not theirs or done["equal"] == 0:
        open_points.append("nothing was compared, or not every plan")
    stale = [s["match"] for n, s in enumerate(settled) if not why[n]]
    open_points += [f"explained, but no longer different: {s}" for s in stale]
    print(f"{len(read)} plans, {len(theirs)} courses and {len(other)} tables of bands read twice: {done['all']} fields compared, {done['equal']} equal, {sum(why.values())} explained, {len(open_points)} open")
    for n, s in enumerate(settled):
        print(f"   {why[n]:3}  {s['why']}")
    print("\n".join(open_points))
    return 1 if open_points else 0
