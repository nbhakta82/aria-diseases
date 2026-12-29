"""Step 5 for a guideline whose tables of patients give the treatment as sentences ("treatmentInWords" in sources/<CODE>/layout.json). Run through build.py:

    python3 pipeline/build.py <CODE>
    python3 pipeline/build.py <CODE> --assign-ids     # only when the guideline has a new row of patients

One plan for each row of patients, under the backbone of its table. What the sentences of a row mean as steps (evaluation, surgery,
cycles, radiotherapy, transplant) stands in sources/<CODE>/treatments.json, beside the sentences themselves: the build stops at a
sentence that is not there, at a footnote mark without its note, and at a treatment in the settings that no row has.
Doses, days and drugs are read by the same code as for the other cycle guidelines (cycle_build.py).
"""
import json
import re
from collections import OrderedDict

from cycle_build import MARKS, RADIOTHERAPY, ROOT, Builder, age_of, bare, negates, row_of, stop

NOTE_MARKS = re.compile(r"\|\||[*†‡§¶#]+")
RISKS = {"LR": "low risk", "IR": "intermediate risk", "HR": "high risk"}


def label_of(short, full):
    """The words in a box of the tree. A shortened label that carries or drops a "no" can be read the wrong way round: then the guideline's own words."""
    return full if len(short) < len(full) and (negates(short) or negates(full)) else short


def signature(text):
    """The sentences of a cell without footnote marks, spaces and signs: the same treatment is written with other marks in other strata."""
    return bare(NOTE_MARKS.sub(" ", text).replace("×", "x"))


def marks_of(text):
    """"surgery¶||" -> ["¶", "||"]; "**" is one mark, not two."""
    out = []
    for run in re.findall(r"\|\||\*+|†+|‡+|§+|¶|#", text):
        if run not in out:
            out.append(run)
    return out


class WordsBuilder(Builder):
    def __init__(self, code, root=ROOT):
        super().__init__(code, root)
        self.treatments = json.loads((self.root / "sources" / code / "treatments.json").read_text(encoding="utf-8"))
        self.others = {o["table"]: o for o in self.tables.get("others", [])}

    # ------------------------------------------------------------ rows of patients

    def rows_of_patients(self):
        s, out = self.settings, []
        slips = {x["from"]: x["to"] for x in s.get("ageSlips", [])}
        for table in self.tables["assign"]:
            notes = OrderedDict()
            for n in table["notes"]:
                notes[marks_of(n)[0]] = n[len(marks_of(n)[0]):].strip()
            for at, (row, page) in enumerate(zip(table["rows"], table["rowPages"]), 1):
                cell = {k: re.sub(r"\s*\n\s*", "\n", v).strip() for k, v in row.items()}
                age = slips.get(cell[s["age"]], cell[s["age"]])
                words = "Any age" if age == "Any" else f"{age} {s['ageUnit']}"
                treatment = "\n".join([cell[s["treatment"]]] + [f"{name}: {cell[k]}" for k in cell for name in [re.split(r"\s*\(", k)[0]] if name in s["more"]])
                marker = re.sub(r"\s*\n\s*", "; ", re.sub(r",\s*\n\s*|\s*\n\s*(?=[a-z])", lambda m: ", " if "," in m.group(0) else " ", cell[s["marker"]])).rstrip(".")
                marks = marks_of(cell[s["treatment"]]) + marks_of(cell[s["marker"]]) + marks_of(cell[s["risk"]])
                heads = s.get("headMarks", {}).get(str(table["table"]), [])
                lost = [m for m in marks + heads if m not in notes]
                if lost:
                    stop(f"Table {table['table']}, row {at}: footnote marks without a note:", lost)
                b = {"table": table["table"], "row": at, "page": page, "stratum": table["stratum"], "backbone": table["backbone"], "tcs": cell["TCS"], "risk": cell[s["risk"]], "stage": cell[s["stage"]],
                     "age": {} if age == "Any" else age_of(words), "ageWords": words, "marker": re.sub(r"\|\||[¶#]|\*+$", "", marker).strip(), "treatment": treatment,
                     "notes": [notes[m] for m in dict.fromkeys(marks + heads)]}
                b["key"] = f"Table {b['table']} | {b['risk']} | {b['stage']} | {words} | {b['marker']}"
                short = s["shortMarkers"]
                b["short"] = label_of(short.get(f"{b['table']}.{at}", short.get(b["marker"], b["marker"])), b["marker"])
                out.append(b)
        keys = [b["key"] for b in out]
        if len(set(keys)) != len(keys):
            stop("Two rows for the same patients:", {k for k in keys if keys.count(k) > 1})
        return out

    def plan_ids(self, assign=False):
        rows, known = self.rows_of_patients(), {p["patients"]: p["plan"] for p in self.ids["plans"]}
        if assign:
            for b in rows:
                if b["key"] not in known:
                    stem = f"{self.code}-{b['stratum']}-{b['backbone']}-"
                    used = [int(p[len(stem):]) for p in known.values() if p.startswith(stem)]
                    known[b["key"]] = f"{stem}{max(used, default=0) + 1}"
            path = self.root / "sources" / self.code / "plans.json"
            path.write_text(json.dumps({"comment": f"The plan ID of every row of patients. Provisional until the ARIA team confirms them; after that never renamed or reused. Pattern: disease, stratum and backbone ({self.code}-A-<backbone>), then a number in the order of the table.",
                                        "plans": [{"plan": known[b["key"]], "patients": b["key"]} for b in rows]}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        ours = {b["key"] for b in rows}
        if ours != set(known):
            stop("The guideline and plans.json differ.", "Only in the guideline:", ours - set(known), "Only in plans.json:", set(known) - ours)
        for b in rows:
            b["plan"] = known[b["key"]]
        return rows

    # ------------------------------------------------------------ courses

    def courses(self):
        self.rows, self.info, notes, self.kinds = [], OrderedDict(), OrderedDict(), OrderedDict()
        note_id = lambda t: notes.setdefault(t, f"n{len(notes) + 1}")
        thousands = lambda t: re.sub(r"(?<!\d)(\d{2,3}) ?000/ ?mm³", r"\1,000/mm³", t)  # five zeros are easily misread
        skip = re.compile(self.settings["skipLines"])
        for r in self.settings["regimens"]:
            source = next((x for x in self.tables["regimens"] if x["name"] == r["match"]), None) or stop("No such regimen in the guideline:", r["match"])
            if len(source["tables"]) != len(r["courses"]):
                stop(f"{r['name']}: another number of tables")
            said = bare(" ".join([source["name"]] + [line for t in source["tables"] for line in t["before"] + [t["title"]]]))
            general = [x for x in source["tables"][0]["before"] if x.endswith(".") and not skip.match(x)]
            for sentence in r["from"]:
                if bare(sentence) not in said:
                    stop(f"{r['name']}: this sentence is not in the guideline: {sentence}")
            for c, t in zip(r["courses"], source["tables"]):
                items, attached = [], set()
                for x in t["rows"]:
                    item = row_of(x, self.tables["bands"], self.settings["drugs"], [])
                    # A mark beside the drug, the route, the dose or the note leads to a footnote: it stands with the drug
                    for m in marks_of("".join(x[k] for k in ("drug", "route", "dose", "day", "notes"))):
                        note = next((n for n in t["notes"] if marks_of(n)[0] == m), None)
                        if not note:  # the guideline prints the footnote once, under another cycle of this regimen: the same mark at the same drug
                            note = next((n for o in source["tables"] if any(y["drug"] == x["drug"] for y in o["rows"]) for n in o["notes"] if marks_of(n)[0] == m), None) or stop("A mark without its footnote:", x)
                        attached.add(note)
                        item.setdefault("instructions", []).append(note.lstrip(MARKS).strip())
                    also = self.settings["drugs"].get(x["drug"].rstrip(MARKS + " "), {})
                    if also.get("say"):
                        item.setdefault("instructions", []).append(also["say"])
                    if also.get("route"):  # the regimen's own words stay in guidelineText and in the note under review
                        if x["route"] != also["route"]["from"]:
                            stop("Another route than the one that is under review:", x)
                        item["route"] = also["route"]["to"]
                    for k in ("route", "instructions"):
                        if k in item:
                            item[k] = re.sub(r"[*†‡§]", "", item[k]) if k == "route" else [re.sub(r"[*†‡§]", "", i) for i in item[k]]
                    item["drugdose"] = re.sub(r"[*†‡§]", "", item["drugdose"])
                    self.rounding(item, x, t["notes"])
                    items.append(item)
                left = [n for n in t["notes"] if n not in attached]
                lines = list(OrderedDict.fromkeys(general + [x for x in t["before"] if x.endswith(".") and not skip.match(x)]))
                self.kinds[c["id"]] = {**c, "drugs": {x["drug"] for x in items}, "bands": {(x["drug"], x["dose"]["amount"]) for x in items if x.get("bands")}, "footnotes": [note_id(n) for n in left], "counts": r["counts"], "family": r["name"], "youngest": r.get("youngest")}
                self.info[c["id"]] = {"usedBy": [], "guidelinePages": [t["page"]], "cycleName": c["name"], "phase": c["phase"], "infant": False, "notes": [{"when": [], "text": thousands(x)} for x in lines]}
                for k, x in enumerate(items):
                    row = {"sNo": str(len(self.rows) + 1), "cycle": c["id"], "cycleName": c["name"], "drugCode": x.pop("drugCode"), **x, "specialFormatFlag": "S"}
                    if k == 0 and c.get("days"):
                        row["cycleLength"] = f"{c['days']} days"
                    comment = [f"{y['drugName']}: {i}" for y in items for i in y.get("instructions", [])]
                    if k == 0 and comment:
                        row["additionalComment"] = "\n".join(OrderedDict.fromkeys(comment))
                    self.rows.append(row)
        self.notes = {i: t for t, i in notes.items()}
        self.spread_rounding()

    def cycles(self, step):
        """The cycles of a step, one after the other: their name on the button, and when each starts."""
        out, before = [], None
        lower = lambda t: t[0].lower() + t[1:] if t[1:2].islower() else t  # "cycle 1", but a name in capitals stays
        for n, entry in enumerate(step["cycles"], 1):
            cid, label, *own = entry  # own: the guideline's words for the start of this cycle
            kind = self.kinds.get(cid) or stop("No such course:", cid)
            if own:
                start = own[0]
            elif n == 1:
                start = step["start"]
            elif before.get("days"):
                start = f"{before['days']} days after the start of {lower(out[-1]['label'])}."
            else:
                start = f"After {lower(out[-1]['label'])}. The guideline gives no length for this cycle."
            words = [start, step.get("always", "") if n > 1 else "", "To start: " + kind["counts"] if kind["counts"] else ""]
            if step.get("optionalFrom") and n >= step["optionalFrom"]:
                words.append(f"**{step['optional']}**")
            if step.get("open"):
                words.append(f"**{step['open']}**")
            out.append({"id": cid, "label": label, "criteria": " ".join(filter(None, words)), **({"phaseDays": kind["days"]} if kind.get("days") else {}), **({"open": True} if step.get("open") else {}), "footnotes": kind["footnotes"],
                        **({"ageCap": {"below": kind["youngest"]["below"] + step.get("before", 0) + n - 1, "words": kind["youngest"]["words"]}} if kind.get("youngest") else {}), **({"notFor": step["notFor"]} if step.get("notFor") else {})})
            before = kind
        return out

    # ------------------------------------------------------------ cards

    def radiotherapy_row(self, b, rule):
        """The words of the radiotherapy table for this stratum: looked up, not typed again."""
        name = f"{self.code}-{b['stratum']}-{b['backbone']}"
        hit = [r for r in self.others[rule["table"]]["rows"] if len(r) == 5 and name in re.split(r"[,\s]+", r[0]) and r[1].startswith(rule["for"])]
        if len(hit) != 1:
            stop(f"{b['plan']}: {len(hit)} rows of radiotherapy for {rule['for']}")
        r = [re.sub(r"\*", "", re.sub(r"\s*\n\s*", " ", c)) for c in hit[0]]
        return f"{r[2].rstrip('.')}: {r[4]} (Table {rule['table']}, guideline page {self.others[rule['table']]['page']})."

    def group_cards(self, letter, steps, kind):
        """Changes of dose and how to give the drugs: once for all steps that are given together."""
        names = [s["name"] for s in steps]
        drugs, bands = set(), set()
        for s in steps:
            for cid, *_ in s["cycles"]:
                drugs |= self.kinds[cid]["drugs"]
                bands |= self.kinds[cid]["bands"]
        own = {"regimen": names[0], "forRegimens": names}
        cards = [{"card": f"D{letter}", "cardType": "Dose Modifications", "cardDescription": f"{kind}: when to reduce, delay or leave out a dose. The doses calculated on these pages are not changed for these reasons.", "detail": self.modifications(drugs), **own}]
        tables, giving = self.band_tables({"bands": bands}), self.giving(drugs)
        if tables or giving:
            cards.append({"card": f"G{letter}", "cardType": "Chemotherapy Administration", "cardDescription": f"{kind}: how to give the drugs" + (", and the dose bands for a small body surface area." if tables else "."),
                          "detail": giving + ([{"type": "header", "text": "Dose bands"}] + tables if tables else []), **own})
        return cards

    def plan_cards(self, b):
        wanted = signature(b["treatment"])
        found = [t for t in self.treatments["treatments"] if any(signature(x) == wanted for x in t["words"]) and (not t.get("rows") or f"{b['table']}.{b['row']}" in t["rows"])]
        if len(found) != 1:
            stop(f"Table {b['table']}, row {b['row']}: {len(found)} entries in treatments.json for: {b['treatment']}")
        found[0]["used"] = True
        steps = [{**self.treatments["steps"].get(s, {}), **({} if isinstance(s, str) else {**self.treatments["steps"].get(s.get("as"), {}), **s})} if not isinstance(s, str) else self.treatments["steps"].get(s) or stop("No such step:", s) for s in found[0]["steps"]]
        texts = lambda s: [x for k in s.get("texts", []) for x in self.text(k)]
        quoted = re.sub(r"\s*\n\s*", " / ", re.sub(r"\s+([.;,])", r"\1", re.sub(r"\|\||[*†‡§¶#]+", " ", b["treatment"]))).replace("  ", " ").strip()
        named = self.settings.get("riskWords", RISKS).get(b["risk"], b["risk"])
        who = f"{self.disease['name']}, stage {b['stage']}, {named}, {'any age' if not b['age'] else 'age ' + b['ageWords'] + ' at diagnosis'}, {'any biomarker or histology' if b['marker'] == 'Any' else b['marker']}"
        long = len(quoted) > 160  # long sentences stand first in the details, short ones on the card
        words = f"**The guideline's words for these patients (Table {b['table']}):** “{quoted}”"
        detail = ([{"type": "header", "text": "The guideline's words"}, {"type": "Paragraph", "text": words}] if long else []) + ([{"type": "header", "text": f"Notes to this row of Table {b['table']}"}] + [{"type": "Bullet", "text": n, "level": 1, "page": b["page"], "quoted": True} for n in b["notes"]] if b["notes"] else []) + self.text("eligibility")
        cards = [{"card": "E1", "cardType": "Evaluation", "cardDescription": (f"The steps below follow Table {b['table']} of the guideline. Its own sentences for these patients are in the details." if long else words) + f" Eligibility: {who}.", "detail": detail}]
        count, groups, b["regimens"] = {}, OrderedDict([("Principal", []), ("Alternative", [])]), []
        for s in steps:
            letter = {"evaluation": "E", "surgery": "S", "chemo": "C", "alternative": "C", "radiotherapy": "R", "transplant": "T"}[s["do"]]
            count[letter] = count.get(letter, 1 if letter == "E" else 0) + 1
            card = {"card": f"{letter}{count[letter]}", **({"instead": True} if s.get("instead") else {})}
            if s["do"] in ("chemo", "alternative"):
                kind = "Principal" if s["do"] == "chemo" else "Alternative"
                groups[kind].append(s)
                b["regimens"].append(s["name"])
                card.update(cardType=f"{kind} Chemotherapy", cardDescription=f"**{s['name']}.** {s['say']}", chemoCycles=self.cycles(s), regimen=s["name"])
            else:
                say = s["say"]
                if s["do"] == "radiotherapy":
                    say = f"{say} {self.radiotherapy_row(b, s['dose'])}"
                    if any(x["do"] == "alternative" for x in steps) and not s.get("only"):
                        card["alsoFor"] = [x["name"] for x in steps if x["do"] == "alternative"]
                card.update(cardType=s.get("title") or {"evaluation": "Evaluation", "surgery": "Surgery", "radiotherapy": "Radiotherapy", "transplant": "Autologous Stem Cell Transplant"}[s["do"]], cardDescription=say)
                # A step of one regimen only is hidden while the other one is on the screen
                if s.get("only"):
                    card["regimen"] = next(x["name"] for x in steps if x["do"] == {"principal": "chemo", "alternative": "alternative"}[s["only"]])
                if texts(s):
                    card["detail"] = texts(s)
            cards.append(card)
        if not groups["Principal"]:
            cards[0]["noCourse"] = f"The guideline names no regimen for these patients (Table {b['table']}, page {b['page']})."
        for k, (kind, members) in enumerate(g for g in groups.items() if g[1]):
            cards += self.group_cards("AB"[k], members, "This treatment" if kind == "Principal" else "The alternative regimen")
        cards.append({"card": "ETE1", "cardType": "End of Therapy Evaluation", "cardDescription": self.disease["cards"]["endOfTherapy"], "detail": self.text(f"followUp{b['risk']}")})
        return cards

    # ------------------------------------------------------------ writing

    def build(self, assign=False):
        plans = self.plan_ids(assign)
        self.courses()
        codes = [s["code"] for s in self.disease["subtypes"]]
        cards, details, plan_courses, reviews, used, serial, on = {c: [] for c in codes}, {c: OrderedDict() for c in codes}, OrderedDict(), OrderedDict(), set(), 0, {c: OrderedDict() for c in codes}
        for b in plans:
            plan_courses[b["plan"]] = []
            for card in self.plan_cards(b):
                items, courses = card.pop("detail", None), card.pop("chemoCycles", [])
                serial += 1
                record = {"SNO": str(serial), "bundle": b["plan"], **card, "chemoCycles": json.dumps([x["id"] for x in courses]), "guidelinePage": b["page"], "guidelineSection": f"Table {b['table']}"}
                if items:
                    record["viewDetails"] = "Y"
                    details[b["backbone"]].setdefault((card["card"], json.dumps(items, ensure_ascii=False)), []).append(b["plan"])
                cards[b["backbone"]].append(record)
                for x in courses:
                    points = [p["id"] for p in self.review["points"] if self.matches(p, b, x["id"])]
                    used |= set(points)
                    plan_courses[b["plan"]].append({**x, **({"reviews": points} if points else {})})
                    on[b["backbone"]][x["id"]] = True
                    next(r for r in self.rows if r["cycle"] == x["id"]).setdefault("criteriatoStart", x["criteria"])  # ARIA's own page has one text for the start of a course: the first one
                    if b["plan"] not in self.info[x["id"]]["usedBy"]:
                        self.info[x["id"]]["usedBy"].append(b["plan"])
            for p in self.review["points"]:
                if self.matches(p, b):
                    used.add(p["id"])
                    reviews.setdefault(p["id"], []).append(b["plan"])
        idle = [t["words"][0] for t in self.treatments["treatments"] if not t.pop("used", False)]
        unused = {p["id"] for p in self.review["points"]} - used
        lonely = [c for c, i in self.info.items() if not i["usedBy"]]
        if idle or unused or lonely:
            stop("Treatments that no row has:", idle, "| Open points that match nothing:", unused, "| Courses that no plan uses:", lonely)
        points = {p["id"]: {k: p[k] for k in ("question", "title", "note", "heading", "kind", "onOrders", "principalOnly") if k in p} for p in self.review["points"]}
        both = [c for c in self.info if sum(c in on[k] for k in codes) > 1]
        if both:
            stop("A course in two backbones:", both)
        self.write("CHEMOTHERAPY_CYCLES", {"diseaseSubCodes": [{"diseaseSubCode": k, "chemoCycles": [r for r in self.rows if r["cycle"] in on[k]]} for k in codes], "courses": self.info, "footnotes": self.notes, "reviewPoints": points})
        self.write("TREATMENT_BUNDLE_CARDS", {"planReviews": [{"id": i, **points[i], "plans": p} for i, p in reviews.items()], "retiredPlans": {}, "planCourses": plan_courses,
                                              "diseaseSubCodes": [{"diseaseSubCode": k, "treatmentBundleCards": cards[k]} for k in codes]})
        self.write("TREATMENT_CARDS_DETAIL", {"diseaseSubCodes": [{"diseaseSubCode": k, "cardViewDetails": [self.detail(card, users, json.loads(items)) for (card, items), users in details[k].items()]} for k in codes]})
        table = {c: [] for c in codes}
        stages = list(OrderedDict.fromkeys(b["stage"] for b in plans))
        for b in sorted(plans, key=lambda b: (b["stratum"], stages.index(b["stage"]))):  # one box for each stage in the tree; inside a stage the order of the table
            limits = b["age"]
            row = {"sNo": len(table[b["backbone"]]) + 1, "stratum": f"Stratum {b['stratum']}", "TCS": b["tcs"], "riskClassification": b["risk"], "stage": b["stage"], "age": b["ageWords"], "histology": b["marker"], "bioMarkerClinical": b["marker"], "marker": b["short"],
                   "bundle": b["plan"], "pointer": False, "subtype": self.disease["name"], "regimen": ", ".join(b["regimens"])}
            if limits:
                row["ageLimits"] = {**limits, "at": "diagnosis"}
            table[b["backbone"]].append(row)
        self.write("TREATMENT_STRATUM", {"diseaseSubCodes": [{"diseaseSubCode": k, "stratumTable": table[k]} for k in codes]})
        (self.root / "sources" / self.code / "course-ids.json").write_text(json.dumps({"comment": "Course IDs are given in regimens.json. None had to be split.", "split": []}, indent=1) + "\n", encoding="utf-8")
        print(f"{len(plans)} plans, {len(self.info)} courses, {len(self.rows)} rows, {len(self.review['points'])} open points")


def in_words(code, root=ROOT):
    path = root / "sources" / code / "layout.json"
    return path.exists() and bool(json.loads(path.read_text(encoding="utf-8")).get("treatmentInWords"))


def check_plans(code, root=ROOT):
    """The guideline's rows of patients against the list of plan IDs, both directions, and radiotherapy wherever the guideline plans it."""
    b = WordsBuilder(code, root)
    rows = b.plan_ids()
    b.courses()
    for row in rows:
        kinds = [c["cardType"] for c in b.plan_cards(row)]
        # Columns that mean radiotherapy without naming it: regimens.json, "radiotherapyAlso" (for example "Consolidation: Yes")
        planned = bool(RADIOTHERAPY.search(row["treatment"])) or any(re.search(p, row["treatment"]) for p in b.settings.get("radiotherapyAlso", []))
        if planned != ("Radiotherapy" in kinds):
            stop(f"{row['plan']}: radiotherapy in the guideline {planned}, on the cards {'Radiotherapy' in kinds}")
    print(f"{len(rows)} from the guideline, {len(b.ids['plans'])} in the list, all the same; radiotherapy stands wherever the guideline plans it")
    return 0
