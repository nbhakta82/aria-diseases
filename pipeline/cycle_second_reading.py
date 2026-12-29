"""Rule R8 for a guideline with one table for each kind of cycle. Run through second_reading.py.

The blind reader reads everything, not a sample: every row of patients, every cycle and every dose band. Compared are survival group,
radiotherapy, principal and alternate regimens; length of a cycle; drug, route, dose, unit, days, maximum, times a day, doses by age;
and every band. What differs is looked up on the page and explained in second-reading-settled.json, or repaired.
Names that differ from guideline to guideline come from regimens.json: a regimen's "as", and "readerNames" for drugs.
"""
import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
plain = lambda t: re.sub(r"[^a-z0-9<>≥≤.]+", "", str(t or "").lower().replace("²", "2").replace("chemotherapy", ""))


def regimen_names(settings):
    """Every way a regimen is written -> its one name."""
    known = {plain(a): r["name"] for r in settings["regimens"] for a in [r["name"], *r["as"]]}
    return lambda text: known.get(plain(text), plain(text))


def numbers(x):
    return tuple(float(n) for n in (x if isinstance(x, list) else [x])) if x not in (None, "") else ()


def ages(d):
    if isinstance(d, dict):
        d = [(k, v) for k, v in d.items()]
    return tuple(sorted((plain(re.sub(r"\b(mo|mos)\b", "months", k)), numbers(re.findall(r"[\d.]+", str(v)))) for k, v in d))


def often(text):
    t = str(text or "").lower()
    every = re.search(r"every \d+ hours", t)
    return every.group(0) if every else "parts" if re.search(r"\d (equal )?(divided|bolus)", t) else ""


def radiotherapy(text):
    t = str(text or "")
    if re.search("option", t, re.I):
        return "palliative"
    if re.search("salvage", t, re.I):
        return "salvage"
    return ",".join(re.findall(r"([\d.]+) ?Gy", t)[:1])


def compare(code, root=ROOT):
    root = Path(root)
    load = lambda p: json.loads(p.read_text(encoding="utf-8"))
    body = lambda n: next(v for v in load(root / "content" / code / f"{code}_{n}.json").values() if isinstance(v, list))[0]
    base = root / "sources" / code
    reading, settings, tables = load(base / "second-reading.json"), load(base / "regimens.json"), load(base / "amg-tables.json")
    path = base / "second-reading-settled.json"
    settled = load(path)["settled"] if path.exists() else []
    name_of = regimen_names(settings)
    drug_names = settings.get("readerNames", {})
    ours_only = {r["name"] for r in settings["regimens"] if r.get("offeredWith")}  # choices of ours inside another regimen
    cycles, cards = body("CHEMOTHERAPY_CYCLES"), body("TREATMENT_BUNDLE_CARDS")
    rows, plans, tcs = {}, {}, {r["bundle"]: r["TCS"] for r in body("TREATMENT_STRATUM")["diseaseSubCodes"][0]["stratumTable"]}
    for r in cycles["diseaseSubCodes"][0]["chemoCycles"]:
        rows.setdefault(r["cycle"], []).append(r)
    for c in cards["diseaseSubCodes"][0]["treatmentBundleCards"]:
        plans.setdefault(c["bundle"], []).append(c)
    regimen_of = {cid: c["regimen"] for items in plans.values() for c in items if c.get("regimen") for cid in json.loads(c["chemoCycles"])}
    lines, done = [], Counter()

    def same(where, what, ours, theirs):
        done["all"] += 1
        if ours == theirs:
            done["equal"] += 1
        else:
            lines.append(f"{where} | {what} | ours {ours} | second reader {theirs}")

    read = {p["plan"]: p for p in reading["plans"]}
    same("plans", "list", sorted(plans), sorted(read))
    for name, p in read.items():
        mine = plans.get(name, [])
        of = lambda kind: [name_of(c.get("regimen") or c["cardDescription"]) for c in mine if c["cardType"] == kind and c.get("regimen") not in ours_only]
        same(name, "survival group", tcs.get(name), str(p.get("tcs") or "")[:1])
        if not [c for c in mine if c.get("noCourse")]:
            same(name, "principal", of("Principal Chemotherapy"), [name_of(p["principal"])])
        same(name, "alternates", of("Alternative Chemotherapy"), [name_of(a) for a in p["alternates"]])
        rt = " ".join(c["cardDescription"] for c in mine if c["cardType"] == "Radiotherapy" and not c.get("regimen"))
        same(name, "radiotherapy", radiotherapy(rt), radiotherapy(p.get("radiotherapy")))
    order = list(rows)
    theirs = [(r, c) for r in reading["regimens"] for c in r["cycles"]]
    same("courses", "number", len(order), len(theirs))
    for cid, (regimen, cycle) in zip(order, theirs):
        mine = rows[cid]
        same(cid, "regimen", regimen_of.get(cid), name_of(regimen["name"]))
        same(cid, "length", int(re.sub(r"\D", "", mine[0].get("cycleLength", "")) or 0), int(cycle.get("length_days") or 0))
        same(cid, "drugs", [drug_names.get(r["drug"], r["drug"]) for r in mine], [d["drug"] for d in cycle["drugs"]])
        for r, d in zip(mine, cycle["drugs"]):
            where = f"{cid} {r['drug']}"
            dose = r.get("dose") or {}
            unit = f"{dose.get('unit', '')}/{dose.get('per', '')}" if dose else ""
            same(where, "route", plain(r["route"]), plain(d["route"]))
            same(where, "dose", numbers(dose.get("amount")), numbers(d.get("dose")))
            if dose and "cells" not in dose.get("unit", ""):
                same(where, "unit", unit, re.sub(r"/(dose|day)", "", str(d.get("unit") or "").replace("²", "2")))
            same(where, "days", r.get("dayList") or "words", d.get("days") or "words")
            if not r.get("dayList"):
                same(where, "days in words", re.sub(r"from|on|days?", "", plain(r["days"])), re.sub(r"from|on|days?", "", plain(str(d.get("days_text") or "").replace("+", ""))))
            limit = numbers(re.findall(r"[\d.]+", str(d.get("max") or "")))
            if "g" in str(d.get("max")) and not re.search("mg", str(d.get("max"))):
                limit = tuple(x * 1000 for x in limit)
            same(where, "maximum", numbers((r.get("max") or {}).get("amount")), limit)
            same(where, "times", "parts" if r.get("divide") else r["frequency"] if str(r.get("frequency", "")).startswith("every") else "", often(f"{d.get('schedule')} {d.get('notes')} {d.get('unit')}"))
            same(where, "by age", ages([(a["words"], a["dose"]) for a in r.get("ages", [])]), ages(d.get("dose_by_age") or {}))
            same(where, "dose band", bool(r.get("bands")), bool(d.get("small_children")))
    key = lambda b, n: (b["drug"].lower(), float(b[n]))
    mine = {key(b, "amount"): b for b in tables["bands"]}
    other = {key(b, "per_m2"): b for b in reading["bands"]}
    same("bands", "tables", sorted(mine), sorted(other))
    used = {}
    for r in cycles["diseaseSubCodes"][0]["chemoCycles"]:
        if r.get("bands"):
            used[(drug_names.get(r["drug"], r["drug"]), float(r["dose"]["amount"]))] = r["bands"]
    for k, b in other.items():
        same(f"band {k}", "rows", [(f"{x['from']:g}-{x['to']:g}", float(x["dose"])) for x in used.get(k, [])],
             [("-".join(f"{float(n):g}" for n in re.findall(r"[\d.]+", str(size))), float(re.sub(r"[^\d.]", "", str(dose)))) for size, dose in b["rows"] if not re.search("≥|>=|max", str(size), re.I)])
    open_points, why = [], Counter()
    for line in lines:
        hit = next((n for n, s in enumerate(settled) if re.search(s["match"], line)), None)
        if hit is None:
            open_points.append(line)
        else:
            why[hit] += 1
    if not read or not theirs or len(read) < len(plans) or done["equal"] == 0:  # not to be explained away: an empty reading is no reading
        open_points.append("nothing was compared")
    print(f"{len(read)} plans, {len(theirs)} courses and {len(other)} tables of bands read twice: {done['all']} fields compared, {done['equal']} equal, {sum(why.values())} explained, {len(open_points)} open")
    for n, s in enumerate(settled):
        print(f"   {why[n]:3}  {s['why']}")
    print("\n".join(open_points))
    return 1 if open_points else 0
