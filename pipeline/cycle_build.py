"""Step 5 for a guideline with one table for each kind of cycle (sources/<CODE>/layout.json says so). Run through build.py:

    python3 pipeline/build.py <CODE>
    python3 pipeline/build.py <CODE> --assign-ids     # only when the guideline has a new row of patients: gives it the next ID

One plan for each row of the tables that say which patient gets what. Its principal and alternate regimens are cards of their own:
they are choices, never a sequence. The build stops at a dose, a day, a drug or a regimen that it cannot read.
Nothing here knows a disease: what differs from guideline to guideline stands in sources/<CODE>/regimens.json (docs/ADD-A-DISEASE.md).
"""
import json
import re
import sys
from collections import OrderedDict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MARKS = "*†‡§¶#ǂ"
COLUMNS = {"age": "Age", "survival": "TCS", "plan": "Treatment Plan", "principal": "Principal Chemotherapy", "alternate": "Alternate Chemotherapy", "radiotherapy": "RT"}
RADIOTHERAPY = re.compile(r"(?i:radio[- ]?therapy|irradiat|radiation)|\b(RT|CSI|XRT)\b")
bare = lambda t: re.sub(r"[^a-z0-9<>≥≤%.]+", "", t.lower().translate(str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹⁻", "0123456789-")))


def names_of(value):
    """A column of the tables of patients has one name, or a list of names when the tables call it differently."""
    return list(value) if isinstance(value, (list, tuple)) else [value]


def pick(cells, value):
    """The first cell with text among the names of a column; empty when the table has no such column (an age is then not asked for)."""
    return next((cells[n] for n in names_of(value) if cells.get(n)), "")


def stop(*words):
    sys.exit(" ".join(map(str, words)))


def number(text):
    return float(text) if "." in text else int(text)


# A word that turns a finding round; engine/tree.js has the same list
NEGATION = re.compile(r"(?i)\b(no|not|non|without|none|neither|nor|never|absent|absence|cannot)\b|\bnon-?[a-z]|\bun-?(?:favou?rable|differentiated|resect|amplif)|\bincomplete")
# "Round the dose to the nearest 10 mg". "May be rounded ... per institutional policy" leaves it to the hospital and is no rule
ROUNDING = re.compile(r"(?i)\bround(?:ed)?\b(?:\s+(?:the|each)\s+(?:calculated\s+)?doses?)?(?:\s+(?:of\s+)?[\w-]+){0,3}?(?:\s+(up|down))?\s+to\s+(?:the\s+)?(?:nearest\s+)(\d+(?:\.\d+)?)\s*(mg|mcg|g|units?|IU)\b")


def negates(text):
    return bool(NEGATION.search(text or ""))


def rounding_in(text):
    """{(to, unit, mode)} of the rounding rules that a text states."""
    out = set()
    for found in ROUNDING.finditer(text):
        if re.search(r"(?i)\bmay\b[^.;]*$", text[: found.start()]):
            continue
        to, unit = number(found.group(2)), found.group(3).lower()
        unit = {"iu": "IU", "unit": "units"}.get(unit, unit)
        if unit == "g":
            to, unit = to * 1000, "mg"
        out.add((to, unit, (found.group(1) or "nearest").lower()))
    return out


def age_of(text):
    """"<36 mos", "≥10 years", "1 to <10 years" -> months: {"below": 36}, {"from": 120}, {"from": 12, "below": 120}. {} for any age.
    A strict lower limit leaves its boundary out: ">18 months" is {"from": 19, "over": 18}."""
    t = text.strip(MARKS + " ")
    size = lambda unit: 12 if unit.startswith("y") else 1
    one = re.fullmatch(r"(<|≤|<=|>|≥|>=)\s*(\d+)\s*(mos?|months?|years?)", t)
    if one:
        months = int(one.group(2)) * size(one.group(3))
        if one.group(1) == ">":
            return {"from": months + 1, "over": months}
        # "≤18 months": to the last day before 19 months
        return {"below": months + (one.group(1) != "<")} if one.group(1)[0] in "<≤" else {"from": months}
    two = re.fullmatch(r"(\d+)\s*(?:to|-|–)\s*(?:(<)|≤)?\s*(\d+)\s*(mos?|months?|years?)", t)
    if two:
        unit = size(two.group(4))
        return {"from": int(two.group(1)) * unit, "below": (int(two.group(3)) + (0 if two.group(2) else 1)) * unit}
    # ">6 months and <10 years": a lower and an upper limit, each as written alone
    both = re.fullmatch(r"(>|≥)\s*(\d+)\s*(mos?|months?|years?)\s+and\s+(<|≤)\s*(\d+)\s*(mos?|months?|years?)", t)
    if both:
        low, high = int(both.group(2)) * size(both.group(3)), int(both.group(5)) * size(both.group(6))
        out = {"from": low + 1, "over": low} if both.group(1) == ">" else {"from": low}
        return {**out, "below": high + (both.group(4) == "≤")}
    if t.lower() in ("", "any", "all"):
        return {}
    stop("Another way of writing an age:", text)


def age_words(limits, cell):
    unit, size = ("years", 12) if "year" in cell else ("months", 1)
    lower = f"over {limits['over'] // size}" if "over" in limits else f"{limits['from'] // size}" if "from" in limits else None
    if lower and "below" in limits:
        return f"{lower} to under {limits['below'] // size} {unit}"
    if "below" in limits:
        return f"under {limits['below'] // size} {unit}"
    if "over" in limits:
        return f"{lower} {unit}"
    return f"{lower} {unit} or older" if "from" in limits else "any age"


def days_of(text, row):
    """"1, 8, 15", "2-15, 30-44" -> the days as numbers. "5+", "A*, B" and "Once weekly ..." keep their words."""
    plain = text.strip(MARKS + " ")
    if re.fullmatch(r"\d+(-\d+)?(,\s*\d+(-\d+)?)*", plain):
        out = []
        for part in plain.split(","):
            a, _, b = part.strip().partition("-")
            out += range(int(a), int(b or a) + 1)
        return re.sub(r"\s*,\s*", ", ", plain), out
    if re.fullmatch(r"\d+\+", plain):
        return f"From day {plain[:-1]} on", None
    if re.fullmatch(r"[A-D]\*?(, [A-D])*|D\+", plain):
        letters = plain.replace("*", "")
        return ("From day D on" if letters == "D+" else f"Day {letters}" if len(letters) == 1 else f"Days {letters}"), None
    if re.match(r"(Once weekly|Daily)[ ,]", plain):
        return plain, None
    stop("Days that are not understood:", row)


def drug_row(table, name):
    """The row of a table of reduced doses for a drug, named as the regimen names it."""
    plain = lambda x: re.sub(r"[*†‡§¶ ]", "", x).lower()
    return next((r for r in table["rows"] if plain(r[0]) == plain(name)), None)


def reduced_dose(text, row):
    """\"0.033 mg/kg\", \"3.3 mg/kg/dose\" -> a dose; \"Omit\" -> None."""
    plain = re.sub(r"[*†‡§¶]", "", text).strip()
    if plain.lower() == "omit":
        return None
    found = re.fullmatch(r"([\d.]+) (mg|mcg)/(kg|m²)(/dose)?", plain)
    if not found:
        stop("A reduced dose that is not understood:", plain, row)
    return {"amount": number(found.group(1)), "unit": found.group(2), "per": found.group(3).replace("²", "2"), "each": bool(found.group(4))}


def confirmed_in(confirmed, kind, *key):
    """Has the content expert confirmed this departure from what the build expects? (regimens.json, "confirmed")"""
    return list(key) in [x["for"] for x in (confirmed or {}).get(kind, [])]


def small_children(row, cut, dose, reductions, confirmed=None):
    """What a child below the limit gets: the weight (SIOP) or age (COG, AHOPCA) table of the guideline, looked up by the drug.
    Nothing is worked out here: every number is the guideline's own."""
    name = row["drug"]
    tables = [t for t in reductions if t["approach"].startswith(cut["approach"] + " Approach")]
    if not tables:
        stop("No table of reduced doses for", cut["approach"], row)
    if cut["approach"] == "SIOP":
        t, line = tables[0], drug_row(tables[0], name)
        if not line:
            given = next((x for x in (confirmed or {}).get("reducedDoseFrom", []) if x["for"] == ["SIOP", re.sub(r"[*†‡§¶ ]", "", name)]), None)
            if given:  # the content expert named a source for the dose of the drug that the guideline's table lacks
                return {"by": "weight", "unit": "kg", "limit": 12, "table": "SIOP", "source": given["source"], "steps": [{"below": s["below"], "dose": {"amount": s["amount"], "unit": s["unit"], "per": s["per"], "each": False}} for s in given["steps"]]}
            if confirmed_in(confirmed, "noReducedDose", "SIOP", re.sub(r"[*†‡§¶ ]", "", name)):
                return {"by": "weight", "unit": "kg", "limit": 12, "table": "SIOP", "steps": [], "gap": "The guideline's table of reduced doses has no row for this drug"}
            stop("The drug is not in the table of reduced doses:", row)
        steps = [{"below": 5, "dose": reduced_dose(line[1], row)}, {"below": 12, "dose": reduced_dose(line[2], row)}]
        if cut["unit"] != "kg" or cut["limit"] != 12 or not re.fullmatch(r"<5 kg", t["head"][1]) or t["head"][2] != "5-12 kg":
            stop("The limits do not fit the table of reduced doses:", row)
        instead = next((x for x in (confirmed or {}).get("reducedDoseInstead", []) if x["for"] == ["SIOP", re.sub(r"[*†‡§¶ ]", "", name)]), None)
        if instead:  # the content expert replaced the figure of the guideline's table by that of a named source
            return {"by": "weight", "unit": "kg", "limit": 12, "table": "SIOP", "source": instead["source"], "steps": [{"below": s["below"], "dose": {"amount": s["amount"], "unit": s["unit"], "per": s["per"], "each": False}} for s in instead["steps"]]}
        return {"by": "weight", "unit": "kg", "limit": 12, "table": "SIOP", "steps": steps}
    if cut["approach"] == "COG":
        t = next(x for x in tables if x["head"][1].startswith("Dose for infants"))
        line = drug_row(t, name)
        if not line:
            stop("The drug is not in the table of reduced doses:", row)
        if cut["unit"] != "year" or cut["limit"] != 1 or reduced_dose(line[1], row) is None:
            stop("The limits do not fit the table of reduced doses:", row)
        above = reduced_dose(line[1], row)
        if (above["amount"] != dose["amount"] or above["per"] != dose["per"]) and not confirmed_in(confirmed, "tableAbove", "COG", re.sub(r"[*†‡§¶ ]", "", name)):
            stop("The dose of the infants over 1 year is not the dose of the regimen:", line, row)
        return {"by": "age", "unit": "months", "limit": 12, "table": "COG", "steps": [{"below": 12, "dose": reduced_dose(line[2], row)}], **({"tableAbove": above} if above != dose else {})}
    steps = []
    for limit, table in ((12, next(t for t in tables if t["title"].strip() == "<1 year")), (36, next(t for t in tables if t["title"].startswith("Children >1 year")))):
        if limit > cut["limit"] * 12:
            continue
        line = drug_row(table, name)
        if not line:
            stop("The drug is not in the AHOPCA table of reduced doses:", name, limit, row)
        steps.append({"below": limit, "dose": reduced_dose(line[1], row)})
    return {"by": "age", "unit": "months", "limit": int(cut["limit"] * 12), "table": "AHOPCA", "steps": steps}


def dose_of(row, bands, reductions=(), confirmed=None):
    """The dose of a cell, as numbers. Stops at anything else."""
    text = " ".join(row["dose"].split("\n"))
    plain = re.sub(r"[‡§†*¶]", "", text)
    out, shown = {}, None
    ages = re.match(r"Age-based dosing: (.+)$", plain)
    if ages:
        out["ages"] = []
        for words, dose in re.findall(r"((?:\d+-\d+|>\d+|<\d+) (?:months|years?)): (\d+ mg)", ages.group(1)):
            low, high = (re.findall(r"\d+", words) + [None])[:2]
            year = 12 if "year" in words else 1
            if words.startswith(">"):
                limit = None
            elif words.startswith("<"):
                limit = int(low) * year
            else:
                limit = (int(high) + 1) if year == 1 else int(high) * year  # "0-5 months": to the last day before 6 months; "1-2 years": from birthday to birthday
            out["ages"].append({"below": limit, "dose": dose, "words": words})
        if len(out["ages"]) != ages.group(1).count(":"):
            stop("Ages that are not understood:", row)
        return out, "; ".join(f"{a['words']}: {a['dose']}" for a in out["ages"])
    top = re.search(r"\s*\(?Maximum dose: ([\d.]+) (mg|grams)\)?", plain)
    if top:
        out["max"] = {"amount": number(top.group(1)) * (1000 if top.group(2) == "grams" else 1), "unit": "mg", "perDay": False}
        plain = plain.replace(top.group(0), "")
    # "Weight >12 kg: 10 mg/m²/day Weight ≤12 kg: 0.33 mg/kg/day": one drug, dosed by surface or by weight
    two = re.fullmatch(r"Weight >(\d+) kg: ([\d.]+) mg/m²/day Weight ≤(\d+) kg: ([\d.]+) mg/kg/day", plain)
    if two:
        if two.group(1) != two.group(3):
            stop("Two limits:", row)
        out["byWeight"] = [{"upTo": number(two.group(1)), "dose": {"amount": number(two.group(4)), "unit": "mg", "per": "kg", "each": False}},
                           {"upTo": None, "dose": {"amount": number(two.group(2)), "unit": "mg", "per": "m2", "each": False}}]
        out["wholeDay"] = True
        return out, plain.replace(" Weight ≤", "; weight ≤")
    banded = re.match(r"<([\d.]+)(?: m²)? BSA: (?:Refer to|See) .*?dose banding\.? ≥([\d.]+)(?: m²)? BSA: ", plain)
    band_limit = None
    if banded:
        if banded.group(1) != banded.group(2):
            stop("Two limits:", row)
        plain, band_limit = plain[banded.end():], banded.group(1)
    # one row of the guideline gives its dose first and names no table; it is a dose by surface area, so its bands (the user's answer, 29 December 2026)
    late = re.fullmatch(r"(.+?) Refer to Appendix II for COG dosing of children with BSA <([\d.]+) m²\.?", plain)
    if late:
        plain, band_limit = late.group(1), late.group(2)
    # below a weight or an age, the table of the guideline that the row names
    cut = re.match(r"<([\d.]+) (kg|years? of age): Refer to Appendix II for (SIOP|COG|AHOPCA) weight-based dose reductions\.? ≥([\d.]+) (kg|years? of age): ", plain)
    if cut:
        if cut.group(1) != cut.group(4):
            stop("Two limits:", row)
        plain = plain[cut.end():]
    every = re.search(r" every (\d+) hours$", plain)
    if every:
        out["frequency"] = every.group(0).strip()
        plain = plain[:every.start()]
    if plain.endswith("/dose twice daily"):
        out["frequency"] = "twice daily"
        plain = plain[:-len(" twice daily")]
    cells = re.fullmatch(r"(\d+) x 10⁶/kg", plain)
    found = re.fullmatch(r"([\d.]+)(?: to ([\d.]+))? (mg|mcg)/(m²|kg)(/dose|/day)?", plain)
    if cells:
        out["dose"], shown = {"amount": number(cells.group(1)), "unit": "× 10⁶ cells", "per": "kg", "each": False}, plain.replace(" x ", " × ")
    elif found:
        amount = [number(x) for x in found.groups()[:2] if x]
        out["dose"] = {"amount": amount if len(amount) > 1 else amount[0], "unit": found.group(3), "per": found.group(4).replace("²", "2"), "each": found.group(5) == "/dose"}
        if found.group(5) == "/day":
            out["wholeDay"] = True
        shown = plain
    else:
        stop("A dose that is not understood:", row)
    if cut:
        unit = "kg" if cut.group(2) == "kg" else "year"
        out["small"] = small_children(row, {"approach": cut.group(3), "limit": number(cut.group(1)), "unit": unit}, out["dose"], reductions, confirmed)
        shown = f"{shown}; below {cut.group(1)} {cut.group(2)}: the {cut.group(3)} table of reduced doses"
    if band_limit is not None:
        table = next((b for b in bands if b["drug"].lower() == re.sub(r"[*†‡]", "", row["drug"]).lower() and b["amount"] == out["dose"]["amount"]), None)
        if not table:
            stop("No table of dose bands for:", row)
        out["bands"], limit = [], None
        for size, dose in ((r + [""])[:2] for r in table["rows"]):
            if size.startswith("Maximum dose"):
                if "max" not in out or f"{out['max']['amount']} mg" not in size:
                    stop("Another maximum in the dose bands:", row)
            elif size.startswith("≥"):
                limit = float(re.findall(r"[\d.]+", size)[0])
                if bare(dose) != bare(shown.replace("/dose", "")) and dose != table.get("contradicts") and float(re.findall(r"[\d.]+", dose)[0]) != out["dose"]["amount"] and not confirmed_in(confirmed, "aboveBands", table["drug"], f"{table['amount']:g}", dose):
                    stop("Another dose above the bands:", dose, row)
            else:
                low, high = map(float, re.fullmatch(r"([\d.]+)-([\d.]+)(?: m²)?", size).groups())
                out["bands"].append({"from": low, "to": high, "dose": float(re.fullmatch(r"([\d.]+) mg(?: twice daily)?", dose).group(1))})
                if ("twice daily" in dose) and out.get("frequency") != "twice daily":
                    stop("The bands say twice daily, the regimen does not:", row)
        gaps = [b for a, b in zip(out["bands"], out["bands"][1:]) if round(b["from"] - a["to"], 2) != 0.01]
        if limit != float(band_limit) or gaps or round(limit - out["bands"][-1]["to"], 2) != 0.01:
            stop("The dose bands do not fit the table of the regimen:", row, limit, gaps)
        out["bandPage"] = table["page"]
        shown = f"BSA ≥{limit:g} m²: {shown}. BSA <{limit:g} m²: dose band"
    return out, shown


def drug_of(row, drugs):
    """The settings of a drug, as the guideline writes its name; "byRoute" says what another route changes."""
    name = " ".join(row["drug"].split()).rstrip(MARKS + " ")
    if name not in drugs:
        stop("A drug that is not known (regimens.json, drugs):", row)
    drug = drugs[name]
    if "byRoute" in drug:
        drug = {**drug, **drug["byRoute"].get(row["route"], {})}
    if not drug.get("key") or not drug.get("name"):
        stop("No key and name for this drug and route:", row)
    return drug


def slice_cycles(source, r):
    """A regimen of cycles that differ one from another: r["cycles"] = [{"table": k, "start": week}, ...] in the order they are given, each of
    r.get("cycleWeeks", 3) weeks. The rows of the guideline's table are cut to the weeks of the cycle and counted from its first week; cycles that
    come out the same share one course. -> (the table of each different cycle, the sequence of those, the tables of the guideline used)"""
    length, seen, tables, sequence = r.get("cycleWeeks", 3), OrderedDict(), [], []
    for cycle in r["cycles"]:
        t, first = source["tables"][cycle["table"]], cycle["start"]
        rows = []
        for row in t["rows"]:
            if row.get("week", "").strip():
                inside = [w - first + 1 for w in weeks_of(row["week"], row) if first <= w < first + length]
                if inside:
                    rows.append({**row, "week": ", ".join(map(str, inside))})
            else:
                rows.append(dict(row))  # a row without weeks (G-CSF after the chemotherapy) belongs to every cycle
        key = json.dumps([[x["drug"], x["route"], x["dose"], x["day"], x.get("week", "")] for x in rows], ensure_ascii=False)
        if key not in seen:
            seen[key] = len(tables) + 1
            tables.append({**t, "rows": rows})
        sequence.append(seen[key])
    return tables, sequence, sorted({c["table"] for c in r["cycles"]})


def days_text(days):
    """The days of a course written as ARIA writes them: separate days as a list ("1, 8, 15"), a run of three or more as a range ("1-5, 29-33")."""
    parts, i = [], 0
    days = sorted(set(days))
    while i < len(days):
        j = i
        while j + 1 < len(days) and days[j + 1] == days[j] + 1:
            j += 1
        parts += [f"{days[i]}-{days[j]}"] if j - i >= 2 else [str(x) for x in days[i:j + 1]]
        i = j + 1
    return ", ".join(parts)


def weeks_of(text, row):
    """\"1, 3, 5\", \"1-6\", \"1-8, 11, 12\" (a list may run over two lines) -> the weeks as numbers."""
    plain = re.sub(r"[*†‡§¶#\s]+", "", text)
    if not re.fullmatch(r"\d+(-\d+)?(,\d+(-\d+)?)*", plain):
        stop("Weeks that are not understood:", row)
    out = []
    for part in plain.split(","):
        a, _, b = part.partition("-")
        out += range(int(a), int(b or a) + 1)
    return out


def row_of(row, bands, drugs, table_notes=(), reductions=(), confirmed=None, ignore_weeks=False):
    drug = drug_of(row, drugs)
    key = drug["key"]
    fields, dosage = dose_of(row, bands, reductions, confirmed)
    weeks = None
    if drug.get("dayInText"):  # a drug whose day column holds an instruction (G-CSF)
        begin = re.search(r"Begin (\d+) hours after", row["day"])
        if not begin:
            stop("A day column that is not understood:", row)
        days, day_list = f"Daily, from {begin.group(1)} hours after chemotherapy", None
    else:
        days, day_list = days_of(row["day"], row)
        if row.get("week", "").strip() and not ignore_weeks:  # Day 2 of weeks 2, 5, 8 (ignore_weeks: the cycles of the regimen give the timeline, the week list of the table is not used): the days of the course are counted from its first day
            weeks = weeks_of(row["week"], row)
            if not day_list:
                stop("A week without days:", row)
            day_list = [(w - 1) * 7 + d for w in weeks for d in day_list]
            days = days_text(day_list)  # plain day numbers from the first day of the course, as in leukemia ("1, 15, 29"); the weeks stay in the row as `weeks`
    notes = " ".join(row["notes"].split("\n"))
    out = {"drug": key, "drugName": drug["name"], "drugdose": dosage, "route": row["route"], "days": days, **fields}
    if day_list:
        out["dayList"] = day_list
    if weeks:
        out["weeks"] = weeks
    if drug.get("goesOn") and re.search(r"(?i)every 6 hours", row["dose"] + notes):
        out["frequency"] = "every 6 hours"
    elif re.search(r"Given once daily|with RT daily", notes) or days.startswith("Daily"):
        out["frequency"] = "once daily"
    elif days.startswith("Once weekly"):
        out["frequency"] = "once a week"
    if drug.get("divide"):
        if drug["divide"]["requires"] not in notes or not fields.get("wholeDay"):
            stop("A dose in parts that is written in another way:", row)
        out["divide"] = drug["divide"]["parts"]
    out.pop("wholeDay", None)
    if notes and notes != "See footnote":
        out["instructions"] = [notes]
    if drug.get("goesOn"):
        if not re.search(r"for (?:a minimum of )?\d+ doses|until ", notes) or not day_list or len(day_list) != 1:
            stop("A drug that goes on, without an end:", row)
        out["days"], out["goesOn"] = f"From day {day_list[0]} on", True  # printed is the first day only
    # A mark beside the day, or beside a range of doses, leads to a condition: it stands with the drug, not only at the end of the table
    spread = isinstance(fields.get("dose", {}).get("amount"), list)
    for mark in dict.fromkeys(re.findall(f"[{MARKS}]", row["day"]) + (re.findall(f"[{MARKS}]", row["dose"]) if spread else [])):
        out.setdefault("instructions", []).extend(n.lstrip(MARKS) for n in table_notes if n.startswith(mark))
    if spread:
        later = drug.get("later")
        if not later or not any(later["requires"] in i for i in out.get("instructions", [])):
            stop("A range of doses without a known condition:", row)
        out["later"] = later["words"]
    out["guidelineText"] = "; ".join(filter(None, (" ".join(row[k].split("\n")) for k in ("drug", "route", "dose", "day", "notes"))))
    amount = fields.get("dose", {}).get("amount", "AGE")
    amount = "-".join(map(str, amount)) if isinstance(amount, list) else amount
    out["drugCode"] = f"NEW-{key.upper()}-{amount}{'' if 'dose' not in fields else '-' + fields['dose']['per'].upper()}"
    return out


def split_tables(assign, settings):
    """A table of patients whose row holds a regimen before and a regimen after the operation (COG, Tables 29 and 30) gives two views: the plans
    before the operation (the conditions up to the first regimen; rows that come out the same make one plan) and the plans after it.
    settings["splitTables"]: {table number: {"pre": {"keep": [columns], "regimen": column}, "post": {"drop": [columns], "regimen": column}}}"""
    splits = settings.get("splitTables", {})
    for table in assign:
        added = [a for a in settings.get("addedRows", []) if a["table"] == table["table"]]
        if added:  # a row that the guideline gives in words, with its page: it stands among the rows of its table
            table = {**table, "rows": [*table["rows"], *(a["row"] for a in added)], "rowPages": [*table["rowPages"], *(a["page"] for a in added)]}
        cfg = splits.get(str(table["table"]))
        if not cfg:
            yield table
            continue
        for part in ("pre", "post"):
            c, rows, pages, seen = cfg[part], [], [], set()
            for row, page in zip(table["rows"], table["rowPages"]):
                new = {}
                for k, v in row.items():
                    name = " ".join(k.split())
                    if name in c.get("drop", []) or (c.get("keep") and name not in c["keep"] and name != c["regimen"]):
                        continue
                    new["Chemotherapy Regimen" if name == c["regimen"] else name] = v
                sign = json.dumps(new, ensure_ascii=False)
                if sign not in seen:
                    seen.add(sign)
                    rows.append(new)
                    pages.append(page)
            yield {**table, "phase": part, "part": part, "rows": rows, "rowPages": pages}


def branches_of(tables, settings):
    """Every row of the tables of patients, with its branches for the tree. The words are the guideline's."""
    columns, names = settings.get("columns", {}), {**COLUMNS, **settings.get("names", {})}
    marks = settings.get("markNote") or []
    marks = [marks] if isinstance(marks, dict) else marks
    out, fixed = [], set()
    for table in split_tables(tables["assign"], settings):
        if settings.get("onlyStrata") and table["stratum"] not in settings["onlyStrata"]:
            continue  # a disease built in steps: the strata of the first step
        if settings.get("onlyApproaches") and table.get("approach") not in settings["onlyApproaches"]:
            continue  # ... and the approaches (backbones) of the step
        if table["table"] in settings.get("skipTables", []):
            continue  # ... and the tables of patients that a later step builds
        for row, on_page in zip(table["rows"], table["rowPages"]):
            printed = row  # the key of a plan keeps the printed words: an ID never changes (R6)
            # cellFills: an empty cell that the guideline's own words fill ({table, column, set, when: {column: value}, page, why})
            for fill in settings.get("cellFills", []):
                if fill["table"] == table["table"] and not row.get(fill["column"], "").strip() and all(row.get(k, "").strip() == v for k, v in fill["when"].items()):
                    row = {**row, fill["column"]: fill["set"]}
            # cellFixes: a printed cell that the content expert has ruled an error of the guideline ({table, column, find, replace, page, why, question})
            for n, fix in enumerate(settings.get("cellFixes", [])):
                if fix["table"] == table["table"] and fix["find"] in row.get(fix["column"], ""):
                    row = {**row, fix["column"]: row[fix["column"]].replace(fix["find"], fix["replace"], 1)}
                    fixed.add(n)
            cell = {k: v.rstrip(MARKS) if k not in names_of(names["radiotherapy"]) else re.sub(r"[¶§]", "", v) for k, v in row.items()}
            age = pick(cell, names["age"])
            text_only = table["table"] in settings.get("ageNotParsed", [])  # the content expert: no age limits from this table
            read_as = settings.get("ageAs", {}).get(str(table["table"]), {}).get(age, age)  # the expert reads an age limit another way than it is printed
            limits = age_of(read_as) if age and not text_only else {}
            if read_as != age:  # the words of the page say what the expert ruled, not the printed limit; the key of the plan keeps the printed one
                for name in names_of(names["age"]):
                    if cell.get(name):
                        cell[name] = read_as
            b = {"table": table["table"], "page": on_page, "stratum": table["stratum"], "age": limits, "tcs": pick(cell, names["survival"]), "cells": cell, "ageText": age if text_only else "",
                 **{k: table[k] for k in ("approach", "phase") if k in table}}
            for title, field in columns.items():
                b[field] = cell.get(title, "").replace("/ ", "/")
                # the guideline's sentence in place of a regimen is for the chemotherapy card, not for a box of the tree
                if title in settings.get("sentenceCells", []) and not pick(cell, names["principal"]):
                    b[field] = ""
            # treeBlank: a value that says "does not apply" is no box of the tree: the line goes straight on (as in ARIA's Neuroblastoma tree)
            for field in columns.values():
                if str(b.get(field, "")).strip().lower() in settings.get("treeBlank", []):
                    b[field] = ""
            # treeSkip: a column with one value for all plans of a group cannot branch, and the tree needs a spine at the diagnosis box
            for skip in settings.get("treeSkip", []):
                if table["stratum"].split()[-1] == skip["stratum"] and table.get("approach") == skip["approach"] and table.get("phase") == skip["phase"] and skip.get("table", table["table"]) == table["table"]:
                    for field in skip["fields"]:
                        b[field] = ""
            for split in settings.get("splits", []):
                if b.get(split["field"], "").endswith(split["ending"]):
                    b[split["field"]] = b[split["field"]][: -len(split["ending"])]
                    b[split["to"]] = split["as"]
                b.setdefault(split["to"], "")
            for field, values in settings.get("replace", {}).items():
                b[field] = values.get(b.get(field, ""), b.get(field, ""))
            for field, values in settings.get("allowed", {}).items():
                if b.get(field, "") not in values:
                    stop(f"Another value of {field}:", row)
            # A mark in a cell leads to a footnote that changes the treatment: it must not get lost with the mark
            b["markText"] = next((n[len(m["mark"]):] for m in marks if m["mark"] in row.get(m["column"], "") for n in table["notes"] if n.startswith(m["mark"])), "")
            # rowNotes: a note that the tables print for a whole column but that holds for some rows only (the guideline's own sentence)
            b["rowNote"] = next((next((n[1:] for n in table["notes"] if n.startswith(rn["mark"])), "") for rn in settings.get("rowNotes", []) if rn["table"] == table["table"] and re.search(rn["match"], row.get(rn["column"], ""))), "")
            kept = {k: v.rstrip(MARKS) if k not in names_of(names["radiotherapy"]) else re.sub(r"[¶§]", "", v) for k, v in printed.items()}
            b["key"] = " | ".join([f"Table {b['table']}{' ' + table['part'] if table.get('part') else ''}", age.replace("mos", "months"), *(kept.get(t, "") for t in columns)]).strip(" |")
            out.append(b)
    keys = [b["key"] for b in out]
    if len(set(keys)) != len(keys):
        stop("Two rows for the same patients:", {k for k in keys if keys.count(k) > 1})
    unused = [f["find"] for n, f in enumerate(settings.get("cellFixes", [])) if n not in fixed and f.get("applies", True)]
    if unused:
        stop("A fix of a cell of the guideline (regimens.json, cellFixes) matches nothing, the guideline has changed:", unused)
    return out


def limited(rule, b):
    """A rule of the settings for some patients: {"below": 36, "strata": ["A"]}. Any one of them is enough."""
    if not rule:
        return False
    return "below" in rule and b["age"].get("below", 10**6) <= rule["below"] or b["stratum"] in rule.get("strata", [])


class Builder:
    def __init__(self, code, root=ROOT):
        self.code, self.root = code, Path(root)
        base = self.root / "sources" / code
        load = lambda p: json.loads(p.read_text(encoding="utf-8"))
        self.tables, self.settings, self.review = load(base / "amg-tables.json"), load(base / "regimens.json"), load(base / "review.json")
        self.texts, self.disease = load(base / "card-texts.json")["cards"], load(self.root / "content" / code / "disease.json")
        self.ids = load(base / "plans.json") if (base / "plans.json").exists() else {"plans": []}
        self.names = {**COLUMNS, **self.settings.get("names", {})}
        self.head, self.low = self.disease["head"], code.lower()

    def text(self, key):
        if key not in self.texts:
            stop("No card text of this name (guide-plan.json, cards):", key)
        return self.texts[key]

    # ------------------------------------------------------------ plans

    def plan_ids(self, assign=False):
        rows, known = branches_of(self.tables, self.settings), {p["patients"]: p["plan"] for p in self.ids["plans"]}
        if assign:
            for b in rows:
                if b["key"] not in known:
                    ids = self.settings.get("planIds")  # {"approach": {...}, "phase": {...}}: the approach and the phase of the row stand in the ID
                    stem = f"{self.code}-{b['stratum']}-" + (f"{ids['approach'][b['approach']]}-{ids['phase'][b['phase']]}" if ids else "")  # ARIA's pattern
                    if not ids:
                        stem = f"{self.code}-{b['stratum']}-"  # ARIA's pattern for a disease without backbones
                    used = [int(p[len(stem):]) for p in known.values() if p.startswith(stem)]
                    known[b["key"]] = f"{stem}{max(used, default=0) + 1}"
            path = self.root / "sources" / self.code / "plans.json"
            path.write_text(json.dumps({"comment": "The plan ID of every row of patients. Provisional until the ARIA team confirms them; after that never renamed or reused. ARIA's pattern: disease, stratum, number, in the order of the guideline's tables.",
                                        "plans": [{"plan": known[b["key"]], "patients": b["key"]} for b in rows]}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        missing = [b["key"] for b in rows if b["key"] not in known]
        gone = set(known) - {b["key"] for b in rows}
        if missing or gone:
            stop("The guideline and plans.json differ.", "Only in the guideline:", missing, "Only in plans.json:", gone)
        for b in rows:
            b["plan"] = known[b["key"]]
        return rows

    def rounding(self, item, row, table_notes=()):
        """A rounding rule that the guideline states for this drug, wherever it stands, goes with the dose: the pages apply it."""
        name = item["drugName"].lower()
        texts = [item["drugdose"], item["guidelineText"], *item.get("instructions", []), *(n for n in table_notes if name in n.lower())]

        def walk(x):
            if isinstance(x, str):
                if name in x.lower():
                    texts.append(x)
            elif isinstance(x, (list, tuple, dict)):
                for v in x.values() if isinstance(x, dict) else x:
                    walk(v)
        walk(self.texts)
        flat = lambda t: re.sub(r"\W", "", t).lower()
        for table in self.tables["bands"]:
            if flat(table["drug"]) == flat(item["drugName"]) and item.get("dose", {}).get("amount") == table["amount"]:
                texts += [" ".join(r) for r in table["rows"]] + [table.get("contradicts", "")]
        found = set().union(*(rounding_in(t) for t in texts))
        if not found:
            return
        if len(found) > 1:
            stop("Two rounding rules for one drug:", item["drugName"], found)
        to, unit, mode = found.pop()
        if unit != item.get("dose", {}).get("unit"):
            stop("A rounding rule in another unit than the dose:", item["drugName"], row)
        item["round"] = {"to": to, "unit": unit, "mode": mode}

    def spread_rounding(self):
        """A rule found beside one row of a drug holds for that drug in every table."""
        rules = {}
        for row in self.rows:
            if "round" in row:
                rules.setdefault(row["drugName"].lower(), set()).add(tuple(sorted(row["round"].items())))
        for row in self.rows:
            found = rules.get(row["drugName"].lower(), set())
            if len(found) > 1:
                stop("Two rounding rules for one drug:", row["drugName"], found)
            if found and dict(next(iter(found)))["unit"] == row.get("dose", {}).get("unit"):
                row["round"] = dict(next(iter(found)))

    # ------------------------------------------------------------ courses

    def courses(self):
        self.regimens, self.rows, self.info, notes = OrderedDict(), [], OrderedDict(), OrderedDict()
        note_id = lambda t: notes.setdefault(t, f"n{len(notes) + 1}")
        skip = re.compile(self.settings.get("skipLines", r"^(Strat|Refer to)"))
        once = self.settings.get("onceOnly")
        tested = self.settings.get("testsBeforeCycle")
        read = {}
        for r in self.settings["regimens"]:
            source = [x for x in self.tables["regimens"] if re.search(r["match"], x["name"])]
            if len(source) != 1:
                stop(f"{r['name']}: {len(source)} regimens in the guideline")
            source = source[0]
            if r.get("cycles"):  # every cycle that differs is a course of its own
                cut, order, used = slice_cycles(source, r)
                r = {**r, "tables": used, "sequence": order}
            else:
                cut = [source["tables"][k] for k in r["tables"]]
            if len(cut) != len(r["courses"]):
                stop(f"{r['name']}: {len(cut)} different courses in the guideline's tables, {len(r['courses'])} in regimens.json")
            read.setdefault(source["name"], set()).update(r["tables"])
            said = bare(" ".join(line for t in source["tables"] for line in t["before"]))
            for sentence in [r.get("aboutFrom", "")] + [q for c in r["courses"] for q in c["from"]]:
                if bare(sentence) not in said:
                    stop(f"{r['name']}: this sentence is not in the guideline: {sentence}")
            out = {"name": r["name"], "as": r["as"], "onlyPhase": r.get("onlyPhase"), "rt": r.get("rt"), "cycleWeeks": r.get("cycleWeeks", 3), "about": r.get("about", ""), "open": r.get("open", ""), "with": r.get("offeredWith"), "startWithoutRadiotherapy": r.get("startWithoutRadiotherapy"),
                   "radiotherapy": r.get("radiotherapy"), "monitor": r.get("monitor"), "strata": source["strata"] + r.get("alsoStrata", []), "page": source["page"], "drugs": set(), "bands": set(), "courses": []}
            general = [x for x in source["tables"][0]["before"] if not skip.match(x) and x.endswith(".") and not (once and re.match(once, x))]
            own = []
            for c, t in zip(r["courses"], cut):
                items = [row_of(x, self.tables["bands"], self.settings["drugs"], t["notes"], self.tables.get("reductions", ()), self.settings.get("confirmed"), r.get("ignoreWeeks", False)) for x in t["rows"]]
                for item, x in zip(items, t["rows"]):
                    self.rounding(item, x, t["notes"])
                days = re.search(r"\((\d+)-Day Cycle\)", t["title"])
                if days and int(days.group(1)) != c.get("days"):
                    stop(f"{c['id']}: the table says {days.group(1)} days")
                out["drugs"] |= {x["drug"] for x in items}
                out["bands"] |= {(x["drug"], x["dose"]["amount"]) for x in items if x.get("bands")}
                tests = [n for n in t["notes"] if tested and re.search(tested, n)]
                if self.settings.get("cycleLabels") and (r.get("cycles") or r.get("ignoreWeeks")):  # the pill of a cycle says what it holds: "DACT VCR VCR VCR"
                    c["label"] = " ".join(self.tokens_of(items)) or c["label"]
                # a dose that the content expert took from a named source stands as a footnote of the course too: what a child below the weight gets, and where it is from
                infant = []
                for x in items:
                    cut_off = x.get("small") or {}
                    if cut_off.get("source"):
                        steps, before = [], None
                        for step in cut_off["steps"]:
                            amount = f"{step['dose']['amount']:g} {step['dose']['unit']}/{step['dose']['per']}"
                            steps.append(f"{amount} under {step['below']} kg" if before is None else f"{amount} from {before} to {step['below']} kg")
                            before = step["below"]
                        infant.append(note_id(f"Children under {cut_off['limit']} kg: {x['drugName']} {', '.join(steps)} ({cut_off['source']})."))
                own.append([note_id(n) for n in t["notes"] if n not in tests] + infant)
                if c["id"] in self.info:
                    continue
                lines = list(OrderedDict.fromkeys(general + [x for x in t["before"] if x.endswith(".") and not skip.match(x)]))
                self.info[c["id"]] = {"usedBy": [], "guidelinePages": [t["page"]], "cycleName": c["name"], "phase": c["phase"], "infant": False, "notes": [{"when": [], "text": re.sub(r"\b(\d{2,3}) ?000/mm³", r"\1,000/mm³", x)} for x in lines]}
                comment = [f"{x['drugName']}: {i}" for x in items for i in x.get("instructions", [])] + t["notes"]
                for k, x in enumerate(items):
                    row = {"sNo": str(len(self.rows) + 1), "cycle": c["id"], "cycleName": c["name"], "drugCode": x.pop("drugCode"), **x, "specialFormatFlag": "S"}
                    if k == 0:
                        if c.get("days"):
                            row["cycleLength"] = f"{c['days']} days"
                        if tests:  # what is done before the cycle stands above the doses, as in ARIA
                            row["RecommendedEvaluation"] = tests[0].lstrip(MARKS)
                        if comment and not self.settings.get("noAdditionalComments"):  # the content expert: no additional comments on the rows of Wilms
                            row["additionalComment"] = "\n".join(OrderedDict.fromkeys(comment))
                    self.rows.append(row)
            out["courses"] = self.sequence(r, own)
            said_of = [out["about"], r.get("start", "")] + [w for c in r["courses"] for w in (c["name"], c["phase"], c["label"], c.get("start", ""), *c["from"])]
            out["speaksOfRadiotherapy"] = any(RADIOTHERAPY.search(w) for w in said_of)
            for i in out["courses"]:  # ARIA's own page has one text for the start of a course: the first one
                first = next(x for x in self.rows if x["cycle"] == i["id"])
                first.setdefault("criteriatoStart", i["criteria"])
            self.regimens[r["name"]] = out
        for x in self.tables["regimens"]:
            if self.settings.get("onlyStrata") and not set(x["strata"]) & set(self.settings["onlyStrata"]):
                continue
            if any(re.match(later, x["name"]) for later in self.settings.get("laterRegimens", [])):
                continue  # chapters of an approach that a later step builds
            if read.get(x["name"], set()) | {t for n in self.settings.get("tablesNotUsed", []) if n["regimen"] == x["name"] for t in n["tables"]} != set(range(len(x["tables"]))):
                stop(f"{x['name']}: not every table of its chapter is used")
        self.notes = {i: t for t, i in notes.items()}
        self.spread_rounding()

    @staticmethod
    def sequence(r, footnotes):
        """Every cycle that is given, one after the other, as ARIA shows them: its name on the button, and when it starts."""
        out, cycle, seen = [], 0, set()
        kinds = len(r["courses"])
        phase = None
        for n, k in enumerate(r["sequence"], 1):
            c = r["courses"][k - 1]
            if c["phase"] != phase and c["phase"] != "Chemotherapy":
                cycle = 0 if c["phase"] in ("Induction", "Maintenance", "Consolidation") else cycle
            phase = c["phase"]
            cycle += c.get("counts") is not False
            label = c["label"].format(n=cycle, r=(n - 1) // kinds + 1)
            before = r["courses"][r["sequence"][n - 2] - 1] if n > 1 else None
            if n == 1:
                start = r["start"]
            elif c.get("start") and c["id"] not in seen:
                start = c["start"]
            else:
                start = f"After {out[-1]['label'][0].lower()}{out[-1]['label'][1:]}, which lasts {before['days']} days."
            counts = "" if c.get("counts") is False or n == 1 and r.get("firstWithoutCounts") else c.get("counts") if isinstance(c.get("counts"), str) else "To start: " + r["counts"]
            after = r["courses"][r["sequence"][n] - 1] if n < len(r["sequence"]) else {}
            if after.get("mayBeSkipped") and after["id"] != c["id"]:
                counts += " After this cycle: " + after["mayBeSkipped"]
            if r.get("open"):
                counts += " " + r["open"]
            if r.get("optionalFrom") and n >= r["optionalFrom"]:
                counts += " " + r["optional"]
            seen.add(c["id"])
            counts = re.sub(r"\b(\d{2,3}) ?000/mm³", r"\1,000/mm³", counts)  # five zeros are easily misread
            out.append({"id": c["id"], "label": label, "criteria": f"{start} {counts}".strip(), **({"phaseDays": c["days"]} if c.get("days") else {}), **({"open": True} if r.get("open") else {}), "footnotes": footnotes[k - 1],
                        # the course before says that this one may be left out: it is not counted for the earliest age (engine/ages.js)
                        **({"mayBeSkipped": True} if c.get("mayBeSkipped") and n > 1 and before["id"] != c["id"] else {})})
        return out

    def regimen(self, words, stratum, phase=None):
        # onlyPhase: two regimens can carry the same name in the tables of patients ("SIOP AVD" before and after the operation)
        found = [r for r in self.regimens.values() if words.lower() in [a.lower() for a in r["as"]] and r.get("onlyPhase") in (None, phase)]
        if len(found) != 1:
            stop("A regimen that is not known:", words)
        if stratum not in found[0]["strata"]:
            stop(f"{words} is given in stratum {stratum}, but its own chapter names only {found[0]['strata']}")
        return found[0]

    def offered(self, b):
        """The regimens of a row of patients, principal first. A row that says "Referral" has none."""
        out = []
        for kind in ("principal", "alternate"):
            for name in filter(None, (x.strip() for x in re.split(r",\s*| or ", pick(b["cells"], self.names[kind])))):
                name = re.sub(r"[*†‡§¶#ǂ|]+$", "", name)  # a mark in the middle of a cell ("COG UH-3|| or COG UH-2")
                said = self.settings.get("noRegimenNames", {}).get(name)
                if said:
                    if said not in b.setdefault("noRegimenNames", []):
                        b["noRegimenNames"].append(said)
                    continue
                if not name.startswith("Referral") and not re.match(self.settings.get("noRegimen", r"^$a"), name):
                    # chain: "Continue COG EE-4A", "Switch to COG DD-4A", "If SIR of lung metastases: switch to COG Regimen M" name the regimen of the final column; the words stay on the card
                    bare_name = re.sub(self.settings.get("chain", r"^$a"), "", name)
                    r = self.regimen(bare_name, b["stratum"], b.get("phase"))
                    if bare_name != name:
                        r = {**r, "cellWords": name}
                    out += [r] + [x for x in self.regimens.values() if x["with"] == r["name"]]
        return out

    # ------------------------------------------------------------ cards

    def at(self, b):
        ages = self.settings.get("ageAt", {})
        return ages.get(b["stratum"], ages.get("default", "diagnosis"))

    def words_of(self, b):
        """Who gets this plan, in words."""
        cell = b["cells"]
        when = " on the day of first surgery" if self.at(b) == "first surgery" else " at diagnosis"
        age = pick(cell, self.names["age"])
        parts = [f"{self.disease['name']}, {age_words(b['age'], age)}{when if b['age'] else ''}" if age and not b.get("ageText") else self.disease["name"]]
        if b.get("ageText") and b["ageText"].strip().lower() not in self.settings.get("treeBlank", []):  # an age that gives no limits: its words, as the guideline writes them
            parts.append(f"age {b['ageText']}")
        if self.settings.get("tableScope", {}).get(str(b["table"])):  # what the guideline's table is for, from its title
            parts.append(self.settings["tableScope"][str(b["table"])])
        for title, field in self.settings.get("columns", {}).items():
            value = cell.get(title, "").replace("/ ", "/")
            # a cell that holds the guideline's sentence in place of a regimen is shown on the chemotherapy card, not among the conditions
            if title in self.settings.get("sentenceCells", []) and not pick(cell, self.names["principal"]):
                continue
            if value.strip().lower() in self.settings.get("treeBlank", []):  # "N/A", "Any": a condition that does not apply is no word of the line
                continue
            # wordsExcept: columns that are a recommendation of the table, not a condition of the patient (the radiotherapy of strata C and D)
            if field in self.settings.get("wordsExcept", {}).get(b["stratum"].split()[-1], []):
                continue
            # a stage written as a bare numeral ("II, III") gets its word; "Localized, stage II" already has it
            if field in self.settings.get("stageField", []) and re.fullmatch(r"[IV]+[ab]?(?:,\s*[IV]+[ab]?)*\W*", value):
                value = "stage " + value
            if field in self.settings.get("lower", []):
                value = value.lower()
            for pattern, to in self.settings.get("words", []):
                value = re.sub(pattern, to, value)
            if value:
                parts.append(self.settings.get("prefix", {}).get(field, "") + value)
        return ", ".join(parts)

    def modifications(self, drugs):
        out = [x for k in self.settings.get("modifyAlways", []) for x in self.text(k)]
        keys = OrderedDict.fromkeys(k for d in sorted(drugs) for k in self.drug(d).get("modify", []))
        return out + [x for k in keys for x in self.text(k)]

    def giving(self, drugs):
        keys = OrderedDict.fromkeys(k for d in sorted(drugs) for k in self.drug(d).get("give", []))
        return [x for k in keys for x in self.text(k)]

    def drug(self, key):
        for entry in self.settings["drugs"].values():
            for d in [entry] + [{**entry, **v} for v in entry.get("byRoute", {}).values()]:
                if d.get("key") == key:
                    return d
        return {}

    def band_tables(self, regimen):
        """The tables of dose bands that a regimen needs: for a child whose size is not typed in, and for paper."""
        out = []
        for t in self.tables["bands"]:
            if any(self.drug(d).get("name", "").lower() == t["drug"].lower() or d == t["drug"].lower() for d, a in regimen["bands"] if float(a) == t["amount"]):
                out += [{"type": "Table", "title": f"{t['drug']}, {t['amount']:g} mg/m²/dose", "rows": [("Table Header", ["BSA", "Dose"])] + [("Record", (r + [""])[:2]) for r in t["rows"]]},
                        {"type": "Footnote", "text": f"Guideline page {t['page']}."}]
        return out

    def tokens_of(self, rows, first=0, last=10**6):
        """The drugs of a cycle: a drug once for each week of the cycle in which it is given, vincristine last; mesna and G-CSF once, where the tables have them."""
        abbr = {v["key"]: v.get("abbr", v["key"][:4].upper()) for v in self.settings["drugs"].values()}
        extras, counts, more = {"mesna", "filgrastim"}, OrderedDict(), []
        for x in rows:
            if x["drug"] in extras:
                if x["drug"] not in more:
                    more.append(x["drug"])
                continue
            weeks = {(d - 1) // 7 + 1 for d in x["dayList"] if first < (d - 1) // 7 + 1 <= last}
            if weeks:
                counts[x["drug"]] = counts.get(x["drug"], 0) + len(weeks)
        return [t for k, n in sorted(counts.items(), key=lambda kn: kn[0].startswith("vincristine")) for t in [abbr[k]] * n] + [abbr[k] for k in sorted(more, key=lambda k: k != "mesna")]

    def cycle_list(self, r):
        """A regimen broken into cycles of three or four weeks, one line each: the number of the cycle, then its drugs, a drug once for each week of
        the cycle in which it is given ("1 DACT VCR VCR VCR"). A regimen of several courses has one cycle for each course (a course is one cycle there);
        a regimen of one long course is cut every three weeks, every four weeks when its course lasts four weeks. -> the lines of the card, or []"""
        tokens = self.tokens_of
        by_course = lambda cid: [x for x in self.rows if x["cycle"] == cid]
        ids = [c["id"] for c in r["courses"]]
        if len(ids) > 1:
            cycles, size = [tokens(by_course(cid)) for cid in ids], 3
        else:
            rows = by_course(ids[0])
            length = next((int(re.match(r"\d+", x["cycleLength"]).group()) for x in rows if x.get("cycleLength")), max((d for x in rows for d in x["dayList"]), default=0))
            size = 4 if length == 28 else 3
            weeks = -(-max((d for x in rows for d in x["dayList"]), default=0) // 7)
            cycles = [tokens(rows, w, w + size) for w in range(0, weeks, size)]
        lines = [f"{n} {' '.join(t)}" for n, t in enumerate((c for c in cycles if c), 1)]
        return [f"Cycles of {'three' if size == 3 else 'four'} weeks (a drug is written once for each week of the cycle in which it is given):", *lines] if lines else []  # in words: a number of weeks on a card reads as the length of the course

    def regimen_cards(self, r, kind, number_):
        """A regimen with what belongs to it alone: changes of dose, monitoring, how to give it. ARIA shows one regimen at a time."""
        letter = chr(65 + list(self.regimens).index(r["name"]))
        own = {"regimen": r["name"], "of": r}
        text = f"**{r['name']}.**" + (f" The guideline says: \u201c{r['cellWords']}\u201d." if r.get("cellWords") else "") + (f" {r['about']}" if r["about"] else "") + (f" **{r['open']}**" if r["open"] else "")
        if self.settings.get("cycleList"):  # the regimen in cycles of three or four weeks, as the content expert asked
            text += "\n" + "\n".join(self.cycle_list(r))
        cards = [{"card": f"C{number_}", "cardType": kind, "cardDescription": text.rstrip("\n"), "chemoCycles": [x["id"] for x in r["courses"]], **own}]
        changes = self.modifications(r["drugs"])
        if changes:
            cards.append({"card": f"D{letter}", "cardType": "Dose Modifications", "cardDescription": f"{r['name']}: when to reduce, delay or leave out a dose. The doses calculated on these pages are not changed for these reasons.", "detail": changes, **own})
        if r["monitor"]:
            cards.append({"card": f"M{letter}", "cardType": "Monitoring", "cardDescription": f"{r['name']}: what is monitored during this regimen.", "detail": self.text(r["monitor"]), **own})
        bands, giving = self.band_tables(r), self.giving(r["drugs"])
        if bands or giving:
            cards.append({"card": f"G{letter}", "cardType": "Chemotherapy Administration", "cardDescription": f"{r['name']}: how to give the drugs" + (", and the dose bands for a small body surface area." if bands else "."),
                          "detail": giving + ([{"type": "header", "text": "Dose bands"}] + bands if bands else []), **own})
        return cards

    def radiotherapy_card(self, b):
        """The card of the radiotherapy column of the tables of patients."""
        rt = pick(b["cells"], self.names["radiotherapy"])
        if not rt:
            return None
        rule = next((x for x in self.settings.get("radiotherapy", []) if re.search(x["match"], rt)), None)
        if not rule:
            stop("Another radiotherapy (regimens.json, radiotherapy):", rt)
        text = re.sub(r"\s*[*†‡#|]+(?=[\s,.]|$)", "", rt)  # the marks of the table are footnotes, not words of the page (markNote gives the note of a mark)
        for short, long in self.settings.get("expand", {}).items():
            text = text.replace(short, long, 1)
        text += "."
        if rule.get("add"):
            text += " " + rule["add"]
        if b["markText"]:
            text += f" **{b['markText']}**"
        return {"card": rule["card"], "cardType": "Radiotherapy", "cardDescription": text, "detail": [x for k in rule.get("texts", []) for x in self.text(k)]}

    def plan_cards(self, b):
        c, cards = b["cells"], []
        stratum = b["stratum"]
        before = self.disease["cards"].get("beforePlan", {}).get(stratum)
        named = pick(c, self.names["plan"])
        first = (f"**{named}** {before} " if named else f"{before} ") if before else ""
        cards.append({"card": "E1", "cardType": "Evaluation", "cardDescription": f"{first}Eligibility: {self.words_of(b).rstrip('.')}." + (f" **{b['rowNote']}**" if b.get("rowNote") else ""), "detail": self.text("eligibility")})
        if self.disease["cards"].get("surgery") and stratum not in self.settings.get("noSurgeryCard", []) and not re.match(self.settings.get("noSurgeryCardWhen", r"^$a"), pick(c, self.names["principal"])):  # a plan that sends the patient away has no surgery card
            cards.append({"card": "S1", "cardType": "Surgery", "cardDescription": self.disease["cards"]["surgery"], "detail": self.text("surgery")})
        chosen = self.offered(b)
        b["regimens"] = chosen
        radio = [x for x in [self.radiotherapy_card(b)] if x]
        chemo = self.regimen_cards(chosen[0], "Principal Chemotherapy", 1) if chosen else [{"card": "C1", "cardType": "Principal Chemotherapy", "cardDescription": f"{(pick(c, self.names['principal']) or next((c[t] for t in self.settings.get('sentenceCells', []) if c.get(t)), '')).rstrip('.')}. " + (self.settings.get('sentenceAdd', '') + ' ' if not pick(c, self.names['principal']) and any(c.get(t) for t in self.settings.get('sentenceCells', [])) else '') + ("" if re.match(self.settings.get("noRegimen", r"^$a"), pick(c, self.names["principal"])) or (not pick(c, self.names["principal"]) and any(c.get(t) for t in self.settings.get("sentenceCells", []))) else "The guideline gives no regimen and no dose for this."), "noCourse": (f"The guideline gives no chemotherapy for these patients (Table {b['table']}, page {b['page']})." if re.match(self.settings.get("noRegimen", r"^$a"), pick(c, self.names["principal"])) else f"The guideline names no regimen for these patients (Table {b['table']}, page {b['page']}).")}]
        rt_cell = pick(c, self.names["radiotherapy"])
        if radio and chemo and chosen and chosen[0].get("rt") and rt_cell and not re.match(r"(?i)^(not available|no rt|not indicated)", rt_cell):  # RT is indicated: when, by the regimen's own note
            rt, size = chosen[0]["rt"], chosen[0]["cycleWeeks"]
            first, last = -(-rt["from"] // size), -(-rt.get("to", rt["from"]) // size)
            chemo[0]["cardDescription"] += f"\nRadiotherapy, when the plan indicates it: {rt['says'].rstrip('.')} " + (f"(cycle {first})." if first == last else f"(cycles {first}-{last}).")
        if b.get("noRegimenNames") and chemo:  # the guideline names a regimen that it does not give (COG UH-2): said once, on the first chemotherapy card
            head, _, rest = chemo[0]["cardDescription"].partition("\n")  # after the name of the regimen, before its cycles
            chemo[0]["cardDescription"] = head + " " + " ".join(b["noRegimenNames"]) + ("\n" + rest if rest else "")
        later = []
        for n, r in enumerate(chosen[1:], 2):
            later += self.regimen_cards(r, "Alternative Chemotherapy", n)
            # What an alternative regimen plans as radiotherapy must be said on a radiotherapy card, not only beside its cycles
            said = r["radiotherapy"]
            if not said:
                if r["speaksOfRadiotherapy"]:
                    stop(f"{r['name']} is an alternative that speaks of radiotherapy: write \"radiotherapy\" for it in regimens.json (its own words, or \"as the plan\")")
            elif said == "as the plan":
                if not radio:
                    stop(f"{r['name']}: \"as the plan\", but the plan of {b['plan']} has no radiotherapy")
                radio[0].setdefault("alsoFor", []).append(r["name"])
            else:
                radio.append({"card": f"R{chr(65 + list(self.regimens).index(r['name']))}", "cardType": "Radiotherapy", "cardDescription": f"**{r['name']}.** {said}", "regimen": r["name"], "of": r})
        after = limited(self.settings.get("radiotherapyAfterChemo"), b)
        cards += (chemo + radio if after else radio + chemo) + later
        cards.append({"card": "ETE1", "cardType": "End of Therapy Evaluation", "cardDescription": self.disease["cards"]["endOfTherapy"], "detail": self.text("followUp")})
        return cards

    @staticmethod
    def detail(card, users, items):
        sections, at = [], 0
        for x in items:
            if x["type"] == "header" or not sections:
                sections.append({"subSection": x["text"] if x["type"] == "header" else str(len(sections) + 1), "subSectionSNo": len(sections) + 1, "cardViewSubSectionDtl": []})
            if x["type"] == "header":
                continue
            at += 1
            line = {"sNo": at, "displayType": x["type"]}
            if x["type"] == "Table":
                line["CardViewExtension"] = [{"displayCode": code, "tableTitle": x["title"], **{f"col{n}": v for n, v in enumerate(cells, 1)}} for code, cells in x["rows"]]
            else:
                text = x["text"] + (f" (page {x['page']})" if x["type"] == "Bullet" and x.get("quoted") else "")
                line.update(description=text, **({"bulletHierarchy": str(x.get("level", 1))} if x["type"] == "Bullet" else {}))
            sections[-1]["cardViewSubSectionDtl"].append(line)
        return {"bundle": ",".join(users), "card": card, "cardViewSection": [{"section": "1", "SectionSNo": 1, "cardViewSubSection": sections}]}

    # ------------------------------------------------------------ writing

    def write(self, name, body):
        key = {"CHEMOTHERAPY_CYCLES": "chemo_cycles", "TREATMENT_BUNDLE_CARDS": "treatment_bundle_cards", "TREATMENT_CARDS_DETAIL": "treatment_cards_detail", "TREATMENT_STRATUM": "treatment_stratum"}[name]
        document = {"_id": f"{self.code}_{name}", "_rev": "1", "type": "ref-data", f"{self.low}_{key}_val": [{**self.head, **body}]}
        path = self.root / "content" / self.code / f"{self.code}_{name}.json"
        text = re.sub(r'(\},)(?=\{"(?:sNo|SNO|bundle)")', r"\1\n", re.sub(r'(,)(?="CC-[^"]+":\{)', r"\1\n", json.dumps(document, ensure_ascii=False, separators=(",", ":"))))
        path.write_text(text + "\n", encoding="utf-8")
        print(f"  {path.relative_to(self.root)}  {path.stat().st_size // 1024} kB")

    def matches(self, point, b, course=None):
        m = point["match"]
        if "plan" in m and not re.search(m["plan"], b["plan"]):
            return False
        return bool(course and re.search(m["course"], course)) if "course" in m else course is None

    def build(self, assign=False):
        plans = self.plan_ids(assign)
        self.courses()
        cards, details, plan_courses, reviews, used, serial = OrderedDict(), OrderedDict(), OrderedDict(), OrderedDict(), set(), 0
        for b in plans:
            plan_courses[b["plan"]], cards[b["plan"]] = [], []
            for card in self.plan_cards(b):
                items, regimen = card.pop("detail", None), card.pop("of", None)
                serial += 1
                courses = card.pop("chemoCycles", [])
                record = {"SNO": str(serial), "bundle": b["plan"], **card, "chemoCycles": json.dumps(courses), "guidelinePage": b["page"], "guidelineSection": f"Table {b['table']}"}
                if items:
                    record["viewDetails"] = "Y"
                    details.setdefault((card["card"], json.dumps(items, ensure_ascii=False)), []).append(b["plan"])
                cards[b["plan"]].append(record)
                for n, x in enumerate(regimen["courses"] if regimen and courses else []):
                    if n == 0 and regimen["startWithoutRadiotherapy"] and limited(self.settings.get("startWithoutRadiotherapy"), b):
                        x = {**x, "criteria": regimen["startWithoutRadiotherapy"] + " " + x["criteria"].split(". ", 1)[1]}
                    points = [p["id"] for p in self.review["points"] if self.matches(p, b, x["id"])]
                    used |= set(points)
                    plan_courses[b["plan"]].append({**x, **({"reviews": points} if points else {})})
                    if b["plan"] not in self.info[x["id"]]["usedBy"]:
                        self.info[x["id"]]["usedBy"].append(b["plan"])
            for p in self.review["points"]:
                if self.matches(p, b):
                    used.add(p["id"])
                    reviews.setdefault(p["id"], []).append(b["plan"])
        unused = {p["id"] for p in self.review["points"]} - used
        if unused:
            stop("Open points that match no plan and no course:", unused)
        later = {c["id"] for r in self.settings["regimens"] if r.get("notYetUsed") for c in r["courses"]}  # a regimen of a stratum that is built in a later step
        idle = [c for c, i in self.info.items() if not i["usedBy"] and c not in later]
        if idle:
            stop("Courses that no plan uses:", idle)
        points = {p["id"]: {k: p[k] for k in ("question", "note", "heading", "kind", "onOrders") if k in p} for p in self.review["points"]}
        # Backbones: the website groups plans by the code of the document group. A disease with approaches (Wilms) writes one group for each; a course that serves several is listed under "A, B"
        approaches = (self.settings.get("planIds") or {}).get("approach", {})
        sub_of = (lambda b: approaches[b["approach"]]) if approaches else (lambda b: "NA")
        sub_plan = {b["plan"]: sub_of(b) for b in plans}
        later_sub = {c["id"]: next((code for name, code in approaches.items() if r["name"].startswith(name)), "NA") for r in self.settings["regimens"] for c in r["courses"]}
        course_sub = {c: ", ".join(OrderedDict.fromkeys(sub_plan[x] for x in i["usedBy"])) or later_sub.get(c, "NA") for c, i in self.info.items()}
        by_sub = OrderedDict()
        for row in self.rows:
            by_sub.setdefault(course_sub[row["cycle"]], []).append(row)
        self.write("CHEMOTHERAPY_CYCLES", {"diseaseSubCodes": [{"diseaseSubCode": sub, "chemoCycles": rows} for sub, rows in by_sub.items()], "courses": self.info, "footnotes": self.notes, "reviewPoints": points})
        cards_by_sub = OrderedDict()
        for plan, group in cards.items():
            cards_by_sub.setdefault(sub_plan[plan], []).extend(group)
        self.write("TREATMENT_BUNDLE_CARDS", {"planReviews": [{"id": i, **points[i], "plans": p} for i, p in reviews.items()], "retiredPlans": {}, "planCourses": plan_courses,
                                              "diseaseSubCodes": [{"diseaseSubCode": sub, "treatmentBundleCards": group} for sub, group in cards_by_sub.items()]})
        self.write("TREATMENT_CARDS_DETAIL", {"diseaseSubCodes": [{"diseaseSubCode": "NA", "cardViewDetails": [self.detail(card, users, json.loads(items)) for (card, items), users in details.items()]}]})
        tree = self.settings.get("tree", {})
        table = []
        for n, b in enumerate(plans, 1):
            limits, cell = b["age"], pick(b["cells"], self.names["age"]).replace("mos", "months")
            row = {"sNo": n, "stratum": f"Stratum {b['stratum']}", "TCS": b["tcs"], "riskClassification": ", ".join(filter(None, (b.get(f, "") for f in tree.get("riskClassification", [])))) or "Any", "age": cell,
                   "histology": b.get(tree.get("histology"), "") or "Any", "bioMarkerClinical": b.get(tree.get("bioMarkerClinical"), ""), "bundle": b["plan"], "pointer": False,
                   "ageGroup": f"Under{limits['below']}" if "below" in limits and "from" not in limits else f"From{limits['from']}" if "from" in limits else "Any", "subtype": self.disease["name"], "ageBox": "" if cell.strip().lower() in self.settings.get("treeBlank", []) else cell}
            fields = [*self.settings.get("columns", {}).values(), *(s["to"] for s in self.settings.get("splits", []))]
            row.update({k: b[k] for k in fields if b.get(k)})
            row.update({k: b[k] for k in self.settings.get("rowFields", []) if b.get(k)})  # for example the phase (pre or post nephrectomy), which the Category filter reads
            if self.settings.get("treeBlank"):  # a field that this table does not give is empty, not the "Any" that leukemia's template starts with
                row.update({k: "" for k in fields if not b.get(k) and k in row})
            if limits:
                row["ageLimits"] = {**limits, "at": self.at(b)}
            row["regimen"] = ", ".join(r["name"] for r in b.get("regimens", []))
            table.append(row)
        table_by_sub = OrderedDict()
        for row in table:
            table_by_sub.setdefault(sub_plan[row["bundle"]], []).append(row)
        self.write("TREATMENT_STRATUM", {"diseaseSubCodes": [{"diseaseSubCode": sub, "stratumTable": rows} for sub, rows in table_by_sub.items()]})
        report = self.root / "sources" / self.code / "course-ids.json"
        report.write_text(json.dumps({"comment": "Course IDs are given in regimens.json. None had to be split.", "split": []}, indent=1) + "\n", encoding="utf-8")
        print(f"{len(plans)} plans, {len(self.info)} courses, {len(self.rows)} rows, {len(self.review['points'])} open points")


def is_cycle_layout(code):
    return (ROOT / "sources" / code / "layout.json").exists()


def check_plans(code, root=ROOT):
    """The guideline's rows of patients against the list of plan IDs, both directions, and each regimen against the strata of its own chapter."""
    b = Builder(code, root)
    rows = b.plan_ids()
    b.courses()
    offered = {}
    for row in rows:
        for r in b.offered(row):
            offered.setdefault(r["name"], set()).add(row["stratum"])
    scope = set(b.settings.get("onlyStrata") or "ABCDE")  # a disease built in steps: only the strata of the step
    entries = {e["name"]: e for e in b.settings["regimens"]}
    for name, r in b.regimens.items():
        if r["with"]:
            continue
        # usedOnlyIn: the chapter names more strata than the tables of patients use; written down with the question to the content expert
        expected = set(entries[name]["usedOnlyIn"]) if "usedOnlyIn" in entries.get(name, {}) else set(r["strata"]) & scope
        if expected != offered.get(name, set()) & scope:
            stop(f"{name}: its chapter says strata {r['strata']}, the tables of patients {sorted(offered.get(name, set()))}")
    print(f"{len(rows)} from the guideline, {len(b.ids['plans'])} in the list, all the same; {len(b.regimens)} regimens stand in the strata of their own chapters")
    return 0
