"""Step 2. Turn the text of a phase into rows: drug, dose, infant dose, days, and the condition under which it is given.

Every line of the guideline ends up in exactly one row (tests/test_pipeline.py checks this), and a line that is not
understood as a drug stays as a note in the guideline's own words. Nothing is guessed.
"""
import re

DRUGS = [  # pattern at the start of a line, key, name as ARIA writes it, usual route
    (r"VCR\b", "vincristine", "vinCRIStine", "IV"),
    (r"DexAMETHasone", "dexamethasone", "dexAMETHasone", "PO/IV"),
    (r"PredniSONE", "prednisone", "predniSONE", "PO"),
    (r"DAUNOrubicin", "daunorubicin", "DAUNOrubicin", "IV"),
    (r"DOXOrubicin", "doxorubicin", "DOXOrubicin", "IV"),
    (r"PEG-asp", "pegaspargase", "Pegaspargase", "IM/IV"),
    (r"CycloPHOSphamide", "cyclophosphamide", "cycloPHOSphamide", "IV"),
    (r"Cytarabine", "cytarabine", "Cytarabine", "IV"),
    (r"IT Cytarabine \(higher dose\)|IT Cytarabine(?= Day)", "it-cytarabine-high", "IT Cytarabine", "IT"),
    (r"IT Cytarabine \(lower dose\)", "it-cytarabine-low", "IT Cytarabine (lower dose)", "IT"),
    (r"Triple Intrathecal", "it-triple", "IT Triple (Methotrexate, Hydrocortisone, Cytarabine)", "IT"),
    (r"Instead of IT MTX, give Triple", "it-triple", "IT Triple (Methotrexate, Hydrocortisone, Cytarabine)", "IT"),
    (r"IT MTX(?! NOT held)", "it-methotrexate", "IT Methotrexate", "IT"),
    (r"(HDMTX|IDMTX)\b(?! dose)", "methotrexate-iv", "Methotrexate (high dose)", "IV"),
    (r"MTX IV", "methotrexate-escalating", "Methotrexate (escalating)", "IV"),
    (r"MTX‡? ?PO", "methotrexate-po", "Methotrexate", "PO"),
    (r"MP\b", "mercaptopurine", "Mercaptopurine", "PO"),
    (r"TG\b|TG##", "thioguanine", "Thioguanine", "PO"),
    (r"Nelarabine", "nelarabine", "Nelarabine", "IV"),
    (r"Blinatumomab \d", "blinatumomab", "Blinatumomab", "IV"),
    (r"Imatinib", "imatinib", "Imatinib", "PO"),
    (r"Etoposide", "etoposide", "Etoposide", "IV"),
    (r"Ifosfamide", "ifosfamide", "Ifosfamide", "IV"),
    (r"Mesna", "mesna", "Mesna", "IV"),
    (r"G-CSF", "filgrastim", "Filgrastim (G-CSF)", "SC"),
    (r"Calcium folinate", "calcium-folinate", "Calcium folinate", "IV/PO"),
    (r"cRT \d", "crt", "Cranial radiotherapy", "RT"),
]
AMOUNT = r"(\d[\d.]*(?:-\d[\d.]*)?)[§¶]*\s*(mg|mcg|IU|cGy)(?:/(m2|kg))?(/dose|/DAY)?"
PART = re.compile(r"^(Part (?:1|2|I|II)|IIIA|IIIB|Cycles 1-3 \(12 weeks each\)|Cycles ≥4 \(12 weeks each\))$")


def join_broken(lines):
    """A sentence that Word broke over lines becomes one line again."""
    out = []
    for line in lines:
        previous = out[-1] if out else ""
        # A line that starts with a drug is never the rest of the sentence before it
        broken = previous and line and not (read_drug(line) and not re.search(r"(,|\bDays?|\band)$", previous)) and (
            previous.count("[") > previous.count("]") or previous.count("(") > previous.count(")")
            or re.search(r"(,|\bDays?|\band|\bx \d,|\bdo|\bnot|MOVE TO COG|T-CELL|HIGH RISK|STRATUM [A-E]|DOWN SYNDROME|resources|appropriate|substitute|cGy)$", previous)
            or (re.match(r"^(and|or|omit|not|to|daily|based|during|be|transfer|move|option A|\d+ (and|\[))\b", line) and not re.search(r"[.:]$", previous))
            or re.match(r"^\[\d", line) or re.match(r"^(TREATMENT|T-CELL|STRATUM [A-E])\b", line)
            or (re.search(r"Omit [Dd]ays?", previous) and re.match(r"^\d", line)))
        if broken:
            out[-1] = f"{previous} {line}"
        else:
            out.append(line)
    return out


def number(text):
    return [float(x) for x in text.split("-")] if "-" in text else float(text)


def dose_of(match):
    amount, unit, per, how = match.groups()
    return {"amount": number(amount), "unit": unit, "per": per or None, "each": bool(how and how == "/dose")}


def day_list(text):
    days = []
    for a, b in re.findall(r"(\d+)(?:\s*-\s*(\d+))?", text):
        days += range(int(a), int(b or a) + 1)
    return days


def read_drug(line):
    bare = line.replace("\u00a0", " ")
    for pattern, key, name, route in DRUGS:
        if re.match(pattern, bare):
            break
    else:
        return None
    swapped = re.search(r"(mg/m2) (\d[\d.]*) (?=\[)", bare)  # "VCR mg/m2 1.5 [": amount and unit exchanged, PDF page 243
    if swapped:
        bare = bare.replace(swapped.group(0), f"{swapped.group(2)} {swapped.group(1)} ")
    row = {"kind": "radiotherapy" if key == "crt" else "drug", "drug": key, "name": name, "route": route, "text": line}
    rest = bare
    infant = re.search(r"\[\s*" + AMOUNT + r"[^\]]*?age ?<12 months\s*\]", rest)
    if infant:
        row["infantDose"] = dose_of(infant)
    if "see dosing table for age" in rest:
        row["infantDose"] = {"table": "asparaginase"}
    rest = re.sub(r"\[[^\]]*\]", " ", rest)
    maximum = re.search(r"\(maximum dose (\d[\d.]*) (mg|mcg)(?:/(day))?\)", rest, re.I)
    if maximum:
        row["max"] = {"amount": float(maximum.group(1)), "unit": maximum.group(2), "perDay": bool(maximum.group(3))}
        rest = rest.replace(maximum.group(0), " ")
    dose = re.search(AMOUNT, rest)
    if dose:
        row["dose"] = dose_of(dose)
    if key == "methotrexate-escalating":
        step = re.search(r"escalate\S* by (\d+) mg/m2", rest)
        row["step"] = {"amount": float(step.group(1)), "unit": "mg", "per": "m2"} if step else None
        if "2/3 MTD" in rest:
            row["dose"] = {"fromIM1": "2/3 of the maximum tolerated dose in IM #1", "unit": "mg", "per": "m2"}
            row.pop("infantDose", None)  # the only number in brackets here is the infant step, not a dose
    if key == "methotrexate-iv":
        row["name"] = "Methotrexate (high dose)" if bare.startswith("HD") else "Methotrexate (intermediate dose)"
    if key in ("cytarabine", "mesna", "calcium-folinate") and re.search(r"IV/SC", rest):
        row["route"] = "IV/SC"
    said = re.split(r"\. If dose is above", rest)[0]  # "daily. If dose is above 600 mg, divide dose into twice daily" is once a day
    for words, value in (("twice daily", "twice daily"), ("twice weekly", "twice a week"), ("every 12 hours", "every 12 hours"), ("every 6 hours x 2", "every 6 hours x 2"),
                         ("weekly", "once a week"), ("continuous infusion", "continuous infusion"), ("daily", "once daily")):
        if words in said:
            row["frequency"] = value
            break
    row["instructions"] = instructions_of(bare, key)
    if key == "imatinib":
        divide = re.search(r"If dose is above (\d+) mg, divide dose into twice daily", rest)
        if divide:
            row["divideAbove"] = int(divide.group(1))
    skipped = re.search(r"\(except Days? [^)]*\)", rest)
    rest = re.sub(r"\(except Days? [^)]*\)", " ", rest)  # days on which it is NOT given
    day = re.search(r"(?:on )?\b(Days?) ((?:\d+(?:\s*-\s*\d+)?(?:\s*,\s*)?)+)(?: or (Day \d+))?", rest)
    if day and (key == "crt" or "from Day" in rest):
        day = None  # "between Days 8-22 of cycle 1" and "from Day 11 until ..." are periods, not days of giving
    if day:
        row["days"] = re.sub(r"\s*,\s*", ", ", day.group(2)).strip(" ,") + (f" or {day.group(3)[4:]}" if day.group(3) else "")
        row["dayList"] = day_list(day.group(2))
    elif skipped:
        exact = re.search(r"\b(\w+ weekly) (\(except Days? [\d, and]+)[^)]*\)(.*)$", bare)
        row["days"] = re.sub(r"\s+", " ", f"{exact.group(1)} {exact.group(2).strip()}){exact.group(3)}").strip()
    total = re.search(r"\(total \d+ doses\)|x 2 doses", rest)
    if total:
        row["total"] = total.group(0).strip("()")
    after = rest[day.end():] if day else ""
    limit = re.search(r"\b(during .*|for patients .*|until .*|only)$", after) if day else None
    if limit and key != "crt":
        row["limit"] = limit.group(1).strip()
    if not dose and not row["drug"].startswith("it-") and "fromIM1" not in row.get("dose", {}):
        return None
    return row


def instructions_of(line, key):
    """Words of a drug line that are neither dose nor days nor condition, but tell how to give the drug."""
    out = []
    for pattern, words in ((r"If dose is above (\d+) mg, divide dose into twice daily", "If dose is above {0} mg, divide dose into twice daily"),
                           (r"(Start as soon as .+? is received)", "{0}"), (r"(\d+-\d+) mins prior to START of BLIN infusion", "{0} minutes before the START of the blinatumomab infusion"),
                           (r"^Instead of (IT) MTX, give", "Instead of {0} methotrexate"), (r"continuous infusion over (\d+ days)", "Over {0}"),
                           (r"(Start hour .+? courses?[^)]*)\)", "{0}")):
        found = re.search(pattern, line)
        if found:
            out.append(words.format(*found.groups()))
    return out


COUNTED = r"^(?:(?P<who>[^:]*?)(?: only)?: )?(?P<do>Also give on|Omit) [Dd]ays? (?P<days>\d+(?:(?:,| and|, and) \d+)*)(?: \[(?P<but>[^\]]*)\])?$"


START = r"^(?:(?P<if>If concern .+?)[,)]? consider starting|Start) at (?P<dose>\d+(?:-\d+)?) mg/m ?2\s*(?:\[(?P<infant>[\d.]+(?: ?- ?[\d.]+)?) mg/kg for age ?<12 months\])? then escalate"


def apply_exceptions(rows):
    """"CNS 3 only: Omit Days 15 and 22 [except ...]" changes the days of the drug above it. It belongs into the drug's own line."""
    out = []
    for row in rows:
        found = re.match(COUNTED, row["text"].strip(" .")) if row["kind"] == "note" else None
        base = next((r for r in reversed(out) if r["kind"] == "drug"), None)
        if found:
            who = " ".join([re.sub(r" only:?$", "", w) for w in row["when"]] + ([found.group("who")] if found.group("who") else []))
            days = [int(d) for d in re.findall(r"\d+", found.group("days"))]
            if not base or not base["drug"].startswith("it-methotrexate") or not who:
                raise SystemExit(f"Cannot apply: {row['text']}")
            place = out.index(base) + 1
            if found.group("do") == "Omit":
                if not set(days) <= set(base.get("dayList", [])):
                    raise SystemExit(f"Days not given above: {row['text']} / {base['text']}")
                left = [d for d in base["dayList"] if d not in days]
                out[place - 1] = {**base, "days": ", ".join(map(str, left)), "dayList": left}
                words = who + (f" [{found.group('but')}]" if found.group("but") else "")
                out.insert(place, {**base, "days": ", ".join(map(str, days)), "dayList": days, "omitIf": words, "headers": [], "text": f"{base['text']} | {row['text']}"})
            else:
                out.insert(place, {**base, "days": ", ".join(map(str, days)), "dayList": days, "when": base["when"] + [who], "headers": [], "text": f"{base['text']} | {row['text']}"})
            continue
        start = re.match(START, row["text"]) if row["kind"] == "note" else None
        if start:
            # The dose in the line of the drug is the goal, not the first dose. Both belong into its line.
            if not base or base["drug"] != "mercaptopurine" or row["when"]:
                raise SystemExit(f"Starting dose of which drug? {row['text']}")
            many = lambda text: number(text.replace(" ", ""))
            base["start"] = {"amount": many(start.group("dose")), "unit": "mg", "per": "m2", **({"infant": many(start.group("infant"))} if start.group("infant") else {}),
                             **({"if": start.group("if").rstrip(" ,)")} if start.group("if") else {})}
            base["startWords"] = row["text"]
            continue
        if row["kind"] == "note" and not row["text"].startswith(("**", "If ")) and (re.search(AMOUNT + r"(?!\w)", row["text"]) and re.search(r"m2|kg", row["text"]) or "then escalate" in row["text"]):
            raise SystemExit(f"A dose in a line that is not read as a drug: {row['text']}")
        if row["kind"] == "note" and "No TG for patients receiving cRT" in row["text"]:
            drug = next(r for r in reversed(out) if r.get("drug") == "thioguanine")
            drug["omitIf"] = " ".join([re.sub(r" only:?$", "", w) for w in row["when"]] + ["and receiving cranial radiotherapy"])
        if row["kind"] == "note" and any(re.match(r"If (any|one) of the following is present", w) for w in row["when"]):
            head = next(w for w in row["when"] if w.startswith("If "))
            text = re.sub(r" (transfer at|transfer to|move to)", r": \1", row["text"]) if not row["text"].startswith(("transfer", "move")) else row["text"]
            row = {**row, "text": text}
            if out and out[-1]["kind"] == "note" and out[-1]["text"].startswith(head):
                joint = ": " if row["text"].startswith(("transfer", "move")) else "; "
                out[-1]["text"] += joint + row["text"]
            else:
                out.append({**row, "text": f"{head} {row['text']}", "when": []})
            continue
        if row.get("drug") == "it-triple":
            # It replaces the methotrexate of the same days: "Instead of IT MTX, give ...", or "substitute option A"
            replaced = next((r for r in out if r.get("drug") == "it-methotrexate" and not r["when"] and set(r.get("dayList", [])) <= set(row["dayList"])), None)
            if not replaced:
                raise SystemExit(f"No methotrexate that this could replace: {row['text']}")
            replaced["omitIf"] = "triple intrathecal treatment is given on these days instead (CNS 3)"
            if not any(i.startswith("Instead of") for i in row["instructions"]):
                row["instructions"].append("Instead of IT methotrexate")
        if row["kind"] == "drug" and out and out[-1]["kind"] == "note" and out[-1]["text"].endswith(":"):
            raise SystemExit(f"This looks like a condition for the drug below it, and is not read as one: {out[-1]['text']}")
        out.append(row)
    return out


def is_header(line):
    if read_drug(line) or PART.match(line):
        return False
    return bool(re.match(r"^(CNS [13]|For |Patients [<≥]|If nelarabine NOT|Age |Option |If cRT|\[|If IT Cyt|Alternative Option|Or$|If any of|If one of|IF SITE CANNOT)", line)) \
        and not re.search(r"Omit|Also give", line)


def level_of(line):
    """Conditions are nested: 0 patient group, 1 CNS status, 2 age or radiotherapy, 3 option. A new one replaces its own level and below."""
    if re.match(r"^CNS [13]", line):
        return 1
    if re.match(r"^(Option|\[|If IT Cyt|Alternative Option|Or$)", line):
        return 3
    if re.match(r"^(Age (?!≥2 years only)|If cRT)", line):
        return 2
    return 0


def interpret(text):
    """-> [{part, rows: [{kind, when, headers, text, ...}]}]"""
    parts, part, when, pending, fresh = [], {"part": None, "rows": []}, [], [], True

    def close():
        if pending:
            part["rows"].append({"kind": "note", "text": pending[-1], "when": [], "headers": pending[:-1]})
        if part["rows"]:
            parts.append(part)

    # "CN3" is a typing slip on page 235
    text = re.sub(r"\s*\n\s*(If dose is above \d+ mg, divide dose)", r" \1", text)  # page 239: the sentence of imatinib on a line of its own
    lines = join_broken([re.sub(r"\s+", " ", x).strip().replace("CN3 only", "CNS 3 only") for x in text.split("\n")])
    for line in lines:
        if not line:
            fresh = True
            continue
        if PART.match(line):
            close()
            part, when, pending, fresh = {"part": line, "rows": []}, [], [], True
            continue
        inline = re.match(r"^(Patients <10 years:)\s*(DexA.*)$", line)
        if inline:
            part["rows"].append(dict(read_drug(inline.group(2)), when=[inline.group(1)], headers=pending + [inline.group(1)]))
            when, pending, fresh = [(0, inline.group(1))], [], False
            continue
        if is_header(line):
            level = level_of(line)
            if line.startswith("[") and when:
                when.append((3, line))
            else:
                complete = level == 1 and re.search(r"only:?$", line)  # "CNS 3 and age >=2 years only:" stands by itself
                when = [w for w in when if w[0] < level and not (complete and fresh)] + [(level, line)]
            pending.append(line)
            fresh = False
            continue
        if fresh and not pending:
            when = []
        fresh = False
        row = read_drug(line) or {"kind": "note", "text": line}
        row["when"] = [w for _, w in when]
        row["headers"], pending = pending, []
        part["rows"].append(row)
        if row["kind"] == "note" and re.match(COUNTED, line.strip(" .")):
            when = []  # "CNS 3 only: / Omit Days 15 and 22 / Calcium folinate ...": the condition is about the days, not about what follows
    close()
    for p in parts:
        p["rows"] = apply_exceptions(p["rows"])
    return parts
