"""Step 5. Write the documents of a disease in the format that ARIA reads.

    python3 pipeline/build.py ALL

Input: sources/<CODE>/amg-tables.json (what is given), plans.json (codes and branches), review.json (open points).
Output: content/<CODE>/<CODE>_TREATMENT_STRATUM.json, _TREATMENT_BUNDLE_CARDS, _TREATMENT_CARDS_DETAIL, _CHEMOTHERAPY_CYCLES.
Fields that ARIA 6.3.0 does not know are added under their own names; it ignores them.
"""
import json
import re
import sys
from collections import Counter, OrderedDict
from pathlib import Path

import plans as resolver
from codes import code_for

ROOT = Path(__file__).resolve().parent.parent
MARKS = r"(?:[@*†‡$§¶|&¢^]|#(?!\d))+"  # "IM #1" keeps its sign
bare = lambda t: re.sub(r"[^a-z0-9<>≥≤%]+", "", t.lower())
sup = lambda t: t.replace("/m2", "/m^2^")
PHASES = [(r"Interim Maintenance|^IM\b", "IM"), (r"Delayed Intensification", "DI"), (r"Blinatumomab Block", "BLIN"), (r"HR [Bb]lock ", "HR"),
          (r"Re-intensification( \(II\))?", "Re-intensification"), (r"Capizzi", "Protocol M"), (r" \((IA|IB)\)", "")]
KNOWN_SLIPS = {"Maintenance – Day 57 Interim Maintenance #": "Maintenance – Day 57 Interim Maintenance #2"}  # page 238: the number is missing in the guideline


def plain(text):
    """The guideline's words without its footnote marks."""
    text = re.sub(r"(?<=[A-Za-z0-9%)/ ])\|\|", "", text)
    return re.sub(r"\s+", " ", re.sub(MARKS, "", text)).replace(" :", ":").strip()


def phase_name(text):
    for pattern, short in PHASES:
        text = re.sub(pattern, short, text)
    return re.sub(r"\bHR (\d)", r"HR\1", re.sub(r"\s+", " ", text)).strip(" .")


def timing_of(tables, section, row):
    """From the lines under the regimen tables: {phase: (day, phase before, words)}, for the row's own group of patients."""
    blocks = [re.sub(r"\n\(", " (", b) for b in tables["timing"].get(section, [])]
    lines = [line for line in tables["notes"].get(section, []) if re.match(r"^[A-Z][\w #()-]+ ?[–-] (Day|As early)", line)]
    titled = [b for b in blocks if not re.search(r" [–-] ", b.split("\n")[0])]
    if titled:
        risk, lineage = re.sub(r"[\^&]", "", row).lower().rpartition(" ")[::2]
        chosen = [b for b in titled if b.split("\n")[0].lower().endswith(lineage) and (b.split("\n")[0].lower() == lineage or risk in b.split("\n")[0].lower().rsplit(" ", 1)[0].split("/"))]
        if not chosen and lineage == "t-cell":
            chosen = [b for b in titled if b.split("\n")[0].lower() == "t-cell"]
        if len(chosen) != 1:
            sys.exit(f"No timing for {section} {row}: {[b.split(chr(10))[0] for b in titled]}")
        blocks = chosen
    for block in blocks:
        lines += block.split("\n")
    starts = {}
    for line in filter(None, map(str.strip, lines)):
        found = re.match(r"^(.+?)\s*[–-]\s+((?:Day (\d+) (.+?))|As early.+?)$", KNOWN_SLIPS.get(line, line))
        if found:
            before = phase_name(re.sub(r"\(.*?\)|;.*", "", found.group(4))) if found.group(3) else None
            starts[phase_name(found.group(1))] = (int(found.group(3) or 0), before, found.group(2))
    return starts


def day_words(row):
    if row.get("days"):
        return row["days"]
    text = plain(row["text"])
    for pattern in (r"(every 6 weeks x 6 total doses.*)$", r"(weekly.*)$", r"(twice weekly.*)$", r"(pre- and at hours.*)$", r"(daily from Day.*)$",
                    r"(as per guidelines.*)$", r"(to be given.*)$", r"(during (?:the )?(?:first|weeks).*)$", r"(between Days.*)$", r"(starting Day.*)$"):
        found = re.search(pattern, text)
        if found:
            return found.group(1)
    return "daily" if "daily" in text else "see comments"


def dose_words(row, infant):
    if row["kind"] == "radiotherapy":
        return re.search(r"\d[\d-]* ?cGy", plain(row["text"])).group(0)
    if row["drug"].startswith("it-"):
        return "By age"
    dose = row.get("infantDose") if infant and row.get("infantDose") else row.get("dose") or {}
    if dose.get("table"):
        return "2500 IU/m2, reduced by age"
    if dose.get("fromIM1"):
        words = "2/3 of the maximum tolerated dose in IM #1"
    else:
        amount = dose["amount"]
        words = "-".join(f"{a:g}" for a in amount) if isinstance(amount, list) else f"{amount:g}"
        words += f" {dose['unit']}/{dose['per']}" if dose.get("per") else f" {dose['unit']}"
        words += "/dose" if dose.get("each") else ""
    if row.get("step"):
        words += ", then escalate by 1.7 mg/kg per dose" if infant else f", then escalate by {row['step']['amount']:g} mg/m2 per dose"
    return words


def meaning(row, infant):
    """What a row says for this patient group, whatever its spelling: two courses with the same meanings are one course."""
    when = bare(re.sub(r"\bonly\b|^For\b|\[.*?\]", "", " ".join(row["when"]))).replace("andage", "age")
    if row.get("start"):
        return (meaning({k: v for k, v in row.items() if k != "start"}, infant), bare(row["startWords"].split("Actual doses")[0]) if infant else bare(re.sub(r"\[[^\]]*\]", "", row["startWords"].split("Actual doses")[0])))
    if row["kind"] == "note":
        text = row["text"] if infant else re.sub(r"\[[^\]]*\]", "", row["text"])
        text = re.sub(r"Actual doses based upon blood counts\.?|of treatment at (initial|time of) diagnosis|\(Part 2\)|\(IIIB\)", "", text)
        return ("note", when, bare(re.sub(r"Capizzi I\b", "Capizzi", text)))
    dose = row.get("infantDose") if infant and row.get("infantDose") else row.get("dose")
    amount = json.dumps(dose, sort_keys=True)
    return (row["drug"], when, amount, day_words(row) if not row.get("dayList") else tuple(row["dayList"]), row.get("frequency"), bare(row.get("limit", "")), bare(row.get("omitIf", "")), tuple(row.get("instructions", [])))


def signature(course, plan):
    infant = plan["age"] == "Infant"
    label = re.sub(r"\s*\((IA|IB)\)", "", course["label"])
    drugs = sorted({meaning(r, infant) for r in course["rows"] if r["kind"] != "note"}, key=str)
    notes = sorted({meaning(r, infant) for r in course["rows"] if r["kind"] == "note"}, key=str)
    return (label, infant, course.get("transfer") or "", bool(course.get("omitNelarabine")), tuple(drugs), tuple(notes))


def new_id(label, infant, used):
    """An ID for a course that the team has not numbered, in the team's own way: CC-, the course, the next number, -INF."""
    words = {"induction": "IND", "consolidation": "CON", "maintenance": "MNT"}
    name, _, part = re.sub(r"[^\w –]", "", label).partition(" – ")
    short = words.get(name.split()[0].lower()) or "".join(w if w.isupper() or w.isdigit() else w[0] for w in name.split()).upper()
    short += "P" + part[-1] if part.startswith("Part") else ""
    numbers = [int(m.group(1)) for u in used if (m := re.match(rf"CC-{short}-(\d+)", u))]
    return f"CC-{short}-{max(numbers, default=0) + 1:03d}{'-INF' if infant else ''}"


def match_ids(courses, listed):
    """The team's course ID for each of our courses, by name and order."""
    key = lambda n: re.sub(r"[^a-z0-9]", "", n.lower().replace("capizzi mtx", "protocol m").replace("part 1/2", ""))
    pool, out = list(listed), []
    for course in courses:
        label = key(course["label"])
        hit = next((c for c in pool if key(c["name"]) == label), None) or next((c for c in pool if key(c["name"]).startswith(label) or label.startswith(key(c["name"]))), None)
        if hit and len(courses) == len(listed):
            pool.remove(hit)
        out.append(hit["id"] if hit else None)
    return out


def start_words(text, counts):
    """"Day 36 Induction; if not ..." -> "Day 36 of induction, or as soon as possible after it. <counts> If not ..."."""
    main, _, extra = re.sub(r"\s+", " ", text).strip(" .").partition("; ")
    found = re.match(r"^Day (\d+) (.+)$", main)
    if not found:
        return f"{text.strip(' .')}. {counts}"
    phase = re.sub(r"^(Induction|Consolidation|Interim Maintenance|Delayed Intensification|Re-intensification|Blinatumomab Block)", lambda m: m.group(0).lower(), found.group(2))
    return f"Day {found.group(1)} of {phase}, or as soon as possible after it. {counts}" + (f" {extra[0].upper()}{extra[1:]}." if extra else "")


PART_START = r"^\(Part 2\) Day (\d+):? count- ?dependent (.+)$|^Day (\d+) \(IIIB\) start count- ?dependent (.+)$"


class Builder:
    def __init__(self, code):
        self.code, base = code, ROOT / "sources" / code
        self.tables = json.loads((base / "amg-tables.json").read_text(encoding="utf-8"))
        self.team = json.loads((base / "plans.json").read_text(encoding="utf-8"))
        self.review = json.loads((base / "review.json").read_text(encoding="utf-8"))
        # Where the content expert's answers depart from the guideline, or fill a gap in it
        decided = base / "decisions.json"
        self.decisions = json.loads(decided.read_text(encoding="utf-8")) if decided.exists() else {}
        self.retired = {plan: {"instead": instead, "note": d["why"], "question": d["question"]} for d in self.decisions.get("retired", []) for plan, instead in d["plans"].items()}
        self.disease = json.loads((ROOT / "content" / code / "disease.json").read_text(encoding="utf-8"))
        self.head = self.disease["head"]
        self.plans = OrderedDict()
        for branch in self.team["branches"]:
            if not branch["pointer"] and branch["plan"] not in self.plans:
                self.plans[branch["plan"]] = dict(branch, backbone="COG" if branch["subtype"].startswith("Ph") else branch["backbone"])
        self.resolved, self.course_ids, self.note_ids = {}, {}, OrderedDict()

    def resolve(self):
        claims = OrderedDict()
        for name, plan in self.plans.items():
            source, courses = resolver.courses_of(self.tables, plan)
            self.add_conditions(name, courses)
            ids = match_ids(courses, self.team["courses"].get(name, []))
            self.resolved[name] = (source, courses)
            arm = {"≥10 years": "-GE10", "<10 years": "-LT10"}.get(plan["age"], "-LT10" if "Fav" in plan["risk"] else "")
            for course, team_id in zip(courses, ids):
                if not course["rows"]:
                    continue
                if team_id and team_id not in self.team["defined"] and arm:
                    team_id += arm
                claims.setdefault(signature(course, plan), Counter())[team_id or "CC-NEW"] += 1
        taken, self.split = {}, []
        # A course without its nelarabine is never the original
        for sig, wanted in sorted(claims.items(), key=lambda x: (x[0][3], -sum(x[1].values()))):
            base = wanted.most_common(1)[0][0]
            free = next((w for w, _ in wanted.most_common() if w not in taken and w != "CC-NEW"), None)
            if free:
                chosen = free
            elif base == "CC-NEW":
                chosen = new_id(sig[0], sig[1], [*taken, *self.team["defined"]])
            else:
                stem, inf = (base[:-4], "-INF") if base.endswith("-INF") else (base, "")
                chosen = next(f"{stem}{letter}{inf}" for letter in "bcdefghijkl" if f"{stem}{letter}{inf}" not in taken)
                self.split.append({"course": base, "new": chosen, "name": sig[0]})
            assert chosen not in taken, f"{chosen} would stand for two courses"
            taken[chosen] = sig
            self.course_ids[sig] = chosen

    # ------------------------------------------------------------ the expert's decisions (sources/<CODE>/decisions.json)

    def add_conditions(self, name, courses):
        """A condition that a decision adds. Before the courses get their IDs: a course that now differs gets an ID of its own."""
        for d in self.decisions.get("condition", []):
            if name not in d["plans"]:
                continue
            hit = [r for c in courses for r in c["rows"] if r.get("drug") == d["drug"] and any(d["cns"] in w for w in r["when"])]
            assert hit, f"{name}: nothing for question {d['question']}"
            for r in hit:
                if d["add"] not in r["when"]:
                    r["when"] = [*r["when"], d["add"]]

    def removed(self, row, label, users):
        for d in self.decisions.get("remove", []):
            if row.get("drug") == d["drug"] and row.get("dayList") == [d["day"]] and re.search(d["course"], label) and set(users) & set(d["plans"]):
                assert set(users) <= set(d["plans"]), f"Question {d['question']} would also change {set(users) - set(d['plans'])}"
                return True
        return False

    def decided_dose(self, row, infant):
        for d in self.decisions.get("infantDose", []):
            if row.get("drug") != d["drug"] or d.get("words", "") not in row["text"]:
                continue
            printed = row.get("infantDose") or {}
            if d["from"] is None and infant and not printed and (row.get("dose") or {}).get("per") == "m2":
                return {**row, "infantDose": dict(row["dose"]) if d["to"] == "printed" else d["to"]}
            if d["from"] is not None and printed.get("amount") == d["from"]:
                return {**row, "infantDose": d["to"]}
        return row

    def decided_text(self, text):
        for d in self.decisions.get("text", []):
            if text.startswith(d["starts"]):
                assert d["from"] in text, f"Question {d['question']}: '{d['from']}' is not in '{text}'"
                text = text.replace(d["from"], d["to"])
        return text

    # ------------------------------------------------------------ courses

    def in_plan(self, name):
        """What belongs to a course in this plan and not to the course itself: when it starts, how long the phase lasts, notes and open points.
        Many plans share a course, but it may start on another day in each."""
        plan, (source, courses) = self.plans[name], self.resolved[name]
        starts, counts = timing_of(self.tables, source["section"], source["row"]), self.disease["counts"]["text"]
        decided = {d["phase"]: (d["day"], d["after"], d["words"]) for d in self.decisions.get("start", []) if name in d["plans"]}
        starts.update(decided)
        radiotherapy = set()
        order, walk = [], []  # the phases of this plan: (name, number among those with the same name)
        for course in courses:
            phase = phase_name(course["phase"])
            if not walk or walk[-1][0] != phase or course["label"] in ("IM", "Protocol IIIA"):
                walk.append((phase, sum(p == phase for p, _ in walk) + 1))
            order.append(len(walk) - 1)
        keys = [p if p in starts or f"{p} #{n}" not in starts else f"{p} #{n}" for p, n in walk]
        out = []
        for course, at in zip(courses, order):
            if not course["rows"]:
                continue
            here, before = keys[at], keys[at - 1] if at else None
            info = {"id": self.course_ids[signature(course, plan)], "phase": here}
            if here in decided:
                info["decidedStart"] = True
            # The same radiotherapy on two pages is one course: on the two parts of a phase, or repeated with the second interim maintenance
            crt = {(r["text"], tuple(r["when"])) for r in course["rows"] if r["kind"] == "radiotherapy"}
            if crt and re.search(r"Part \d", course["label"]) and (crt & radiotherapy or any(r.get("wholePhase") for r in course["rows"] if r["kind"] == "radiotherapy")):
                info["twoParts"] = True
            elif crt & radiotherapy:
                info["repeatedRadiotherapy"] = True
            radiotherapy |= crt
            part = next((re.match(PART_START, plain(r["text"])) for r in course["rows"] if r["kind"] == "note" and re.match(PART_START, plain(r["text"]))), None)
            start = starts.get(here)
            if part:
                words = [g for g in part.groups() if g]
                first = min(d for r in course["rows"] for d in r.get("dayList", []) if r["kind"] == "drug")
                if first != int(words[0]):
                    info["partStart"] = True
                    self.unfit.append((name, course["label"], f"Day {words[0]}", f"first drug on day {first}"))
                info["criteria"] = f"Day {first} of this phase, or as soon as possible after it. {words[1].strip(' .')}."
            elif "≥4" in course["label"]:
                info["criteria"] = "After maintenance cycle 3."
            elif at:
                if re.search(r"Part 2|IIIB", course["label"]):
                    sys.exit(f"{name}, {course['label']}: no start for the second part")
                if not start and here != "Maintenance":
                    sys.exit(f"{name}, {course['label']}: the guideline gives no start ({list(starts)})")
                if start and start[1] and start[1] != before and not (start[1] == "Protocol M" and before == "Protocol M"):
                    # Example: favorable high risk has no IM #2, but maintenance is said to start after it
                    self.unfit.append((name, course["label"], start[2], before))
                    start = None
                info["criteria"] = start_words(self.exact(start[2], plan, source["row"], courses), counts) if start else f"The guideline gives no start day for this plan. {counts}"
                if not start:
                    info["noStart"] = True
            following = next((v for v in starts.values() if v[1] == here), None)
            if following and at + 1 < len(keys) and starts.get(keys[at + 1]) is following:
                info["phaseDays"] = int(re.match(r"Day (\d+)", self.exact(following[2], plan, source["row"], courses)).group(1)) - 1
            info["reviews"] = self.reviews(plan, course, at > 0, before, info)
            info["footnotes"] = [self.note_id(f) for f in self.footnotes(source["section"], course["rows"])]
            out.append(info)
        return out

    @staticmethod
    def exact(words, plan, row, courses):
        """Two start days in one line: "(Day 57 if omitting nelarabine weeks)", "(except Day 57 for Non-HR T-cell)". Only one fits the plan."""
        other = re.search(r" \((Day \d+) if omitting nelarabine weeks\)", words)
        if other:
            main = words.replace(other.group(0), "")
            if any(c.get("omitNelarabine") for c in courses):
                return re.sub(r"^Day \d+", other.group(1), main) + "; day " + re.search(r"\d+", main).group(0) + " would be with nelarabine"
            return main
        other = re.search(r" \(except (Day \d+) for (.+?)\)", words)
        if other:
            main = words.replace(other.group(0), "")
            return re.sub(r"^Day \d+", other.group(1), main) if other.group(2).lower() == row.lower() else main
        return words

    def cycles(self):
        rows, seen, number = [], OrderedDict(), 0
        self.unfit, uses = [], OrderedDict()
        self.per_plan = OrderedDict((name, self.in_plan(name)) for name in self.plans)
        for name, infos in self.per_plan.items():
            times = Counter(i["id"] for i in infos)
            count = Counter()
            for i in infos:
                count[i["id"]] += 1
                uses.setdefault(i["id"], []).append((name + (f" cycle {count[i['id']]}" if times[i["id"]] > 1 else ""), i))
        for name, plan in self.plans.items():
            source, courses = self.resolved[name]
            for course in courses:
                if not course["rows"]:
                    continue
                cid = self.course_ids[signature(course, plan)]
                if cid in seen:
                    seen[cid]["usedBy"] += [] if name in seen[cid]["usedBy"] else [name]
                    if source["page"] not in seen[cid]["guidelinePages"]:
                        seen[cid]["guidelinePages"].append(source["page"])
                    continue
                infant = plan["age"] == "Infant"
                rescue = any("5 mg/m2 every 6 hours" in r["text"] for r in course["rows"])
                users = [u.split(" cycle ")[0] for u, _ in uses[cid]]
                items = [self.decided_dose(r, infant) for r in course["rows"] if r["kind"] != "note" and not self.removed(r, course["label"], users)]
                notes = [r for r in course["rows"] if r["kind"] == "note" and not re.match(PART_START, plain(r["text"]))]
                seen[cid] = {"usedBy": [name], "guidelinePages": [source["page"]], "cycleName": course["label"], "phase": course["phase"], "infant": infant,
                             "notes": [{"when": [plain(w) for w in r["when"]], "text": self.decided_text(plain(r["text"]))} for r in notes]}
                criteria, days = OrderedDict(), OrderedDict()
                for user, info in uses[cid]:
                    criteria.setdefault(info.get("criteria", ""), []).append(user)
                    days.setdefault(info.get("phaseDays"), []).append(user)
                for r in items:  # every dose of methotrexate into the spinal fluid needs its rescue, where the guideline has one
                    if r["drug"] in ("it-methotrexate", "it-triple") and any(re.search("(after|following) each IT", x["text"]) for x in items) \
                            and not any(re.search("(after|following) each IT", x["text"]) and set(x["when"]) <= set(r["when"]) for x in items):
                        sys.exit(f"{name}, {course['label']}: folinate would not follow every dose: {r['text']}")
                comment = [("" if not r["when"] else plain(" ".join(r["when"])) + " ") + self.decided_text(plain(r["text"])) for r in notes]
                for r in items:
                    if r.get("startWords"):
                        comment.append(f"{r['name']}: {plain(r['startWords'])}")
                    for text in r.get("instructions", []):
                        comment.append(f"{r['name']} {day_words(r)}: {text}")
                    if r.get("omitIf"):
                        comment.append(f"{r['name']} {day_words(r)}: omit if {plain(r['omitIf'])}")
                    elif r["when"] or r.get("limit"):
                        comment.append(f"{r['name']} {day_words(r)}: {plain(' '.join(r['when'])) or r.get('limit')}")
                for index, r in enumerate(items):
                    number += 1
                    code = "cRT" if r["kind"] == "radiotherapy" else code_for(r, infant, rescue)
                    if r.get("drug") == "calcium-folinate" and "every 6 hours" in r["text"]:
                        code = "FA5"
                    if not code:
                        sys.exit(f"No drug code for: {r['text']} ({name}, {course['label']})")
                    out = {"sNo": str(number), "cycle": cid, "cycleName": course["label"], "drugCode": code, "drugName": r["name"],
                           "drugdose": sup(dose_words(r, infant)), "route": r["route"], "days": day_words(r)}
                    if index == 0:
                        if len(criteria) == 1 and next(iter(criteria)):
                            out["criteriatoStart"] = next(iter(criteria))
                        elif len(criteria) > 1:
                            out["criteriatoStart"] = "Depends on the plan.\n" + "\n".join(f"{', '.join(users)}: {text}" for text, users in criteria.items())
                        length = next(iter(days))
                        if len(days) == 1 and length and not re.search(r"Part|Protocol III|Cycles", course["label"]):
                            out["cycleLength"] = f"{length} days"
                        elif course["phase"] == "Maintenance" and any("84" in n["text"] for n in notes):
                            out["cycleLength"] = "84 days"
                        if comment:
                            out["additionalComment"] = sup("\n".join(dict.fromkeys(comment)))
                    out["specialFormatFlag"] = "S"
                    for key in ("dose", "infantDose", "max", "step", "frequency", "dayList", "total", "limit", "omitIf", "instructions", "divideAbove", "start"):
                        if r.get(key):
                            out[key] = r[key]
                    if r["when"]:
                        out["when"] = [plain(w) for w in r["when"]]
                    if r.get("wholePhase"):
                        out["wholePhase"] = True
                    if course.get("omitNelarabine") and r.get("drug") == "nelarabine":
                        out["omit"] = "Nelarabine is not available"
                    out["drug"], out["guidelineText"] = r["drug"], plain(r["text"])
                    rows.append(out)
        shared = sum(len({i.get("criteria") for _, i in u}) > 1 for u in uses.values())
        print(f"{shared} courses start on another day in some of their plans; no fitting start day: {len(self.unfit)}")
        for line in OrderedDict.fromkeys((n[:9], *rest) for n, *rest in self.unfit):
            print("   ", line)
        return rows, seen

    def note_id(self, text):
        return self.note_ids.setdefault(text, f"n{len(self.note_ids) + 1}")

    def footnotes(self, section, rows):
        text = " ".join(r["text"] for r in rows)
        out = []
        lines = []
        for line in self.tables["notes"].get(section, []):
            if lines and re.match(r"^[a-z]", line):
                lines[-1] += " " + line  # one note over two lines
            else:
                lines.append(line)
        for line in lines:
            # Sentences for everybody, without a mark: "Chemotherapy should NOT be held ...", "See Section 13.2.1 for recommended substitutions ..."
            for general in re.findall(r"(Chemotherapy should NOT be held[^.]*|See Section 13\.2\.1 for recommended substitutions[^(]*(?:\([^)]*\))?)", line):
                out.append(plain(general).rstrip(" .") + ".")
            found = re.match(r"^(\^\^|\|\||II|¶¶|§§|††|‡‡|##|[@*†‡$§¶&¢#^])\s+(.*)", line)
            if not found:
                continue
            mark = "||" if found.group(1) == "II" else found.group(1)
            if re.search(r"(?<!" + re.escape(mark[0]) + ")" + re.escape(mark) + r"(?!" + re.escape(mark[0]) + ")", text):
                out.append(plain(found.group(2)))
        return out

    def reviews(self, plan, course, after, before, info):
        out = []
        for point in self.review["points"]:
            match = point["match"]
            if match.get("afterInduction") and (not after or self.disease["counts"]["text"] not in info.get("criteria", "") or re.match("Consolidation|Protocol III", info["phase"])):
                continue
            if "before" in match and not (before or "").startswith(match["before"]) or any(match.get(k) and not info.get(k) for k in ("noStart", "partStart", "decidedStart", "twoParts", "repeatedRadiotherapy")):
                continue
            if "plan" in match and plan["plan"] not in match["plan"]:
                continue
            if "noteText" in match and not any(r["kind"] == "note" and plain(r["text"]).startswith(match["noteText"]) for r in course["rows"]):
                continue
            if "infantAmount" in match and not any(r.get("drug") == match["infantAmount"]["drug"] and (r.get("infantDose") or {}).get("amount") == match["infantAmount"]["amount"] for r in course["rows"]):
                continue
            if "age" in match and plan["age"] != match["age"]:
                continue
            if "anyDrug" in match and not any(r["drug"] in match["anyDrug"] or r["drug"] == "dexamethasone" and "prior to START of BLIN" in r["text"] and "dexamethasone-premedication" in match["anyDrug"]
                                              for r in course["rows"] if r["kind"] == "drug" and not r.get("infantDose")):
                continue
            if match.get("before") and re.search(r"Part 2|IIIB|≥4", course["label"]):
                continue
            if match.get("omitNelarabine") and not course.get("omitNelarabine"):
                continue
            if "stratum" in match and plan["stratum"] not in match["stratum"] or "risk" in match and match["risk"] not in plan["risk"]:
                continue
            if "label" in match and not re.search(match["label"], course["label"]) or "drug" in match and not any(r.get("drug") == match["drug"] for r in course["rows"]):
                continue
            if match.get("earlierRadiotherapy") and not any(r["drug"] == "crt" and "CNS 1" in " ".join(r["when"]) for c in self.resolved[plan["plan"]][1] for r in c["rows"] if r["kind"] == "radiotherapy"):
                continue
            if "subtype" in match and plan["subtype"] != match["subtype"]:
                continue
            if "backbone" in match and plan["backbone"] != match["backbone"] or "down" in match and plan["down"] != match["down"]:
                continue
            out.append(point["id"])
        return out

    # ------------------------------------------------------------ plans

    def transfer_targets(self, plan):
        lineage = plan["subtype"]
        return [n for n, p in self.plans.items() if p["backbone"] == "COG" and p["stratum"] == plan["stratum"] and p["subtype"] == lineage and p["down"] == plan["down"]
                and (p["age"] == "Infant") == (plan["age"] == "Infant") and p["blinatumomab"] == plan["blinatumomab"]
                and (lineage == "T-cell" or (p["risk"].startswith("High") and "Fav" not in p["risk"]))]

    def eligibility(self, plan):
        age = {"Infant": "age under 12 months", "Child": "age 12 months or older", "<10 years": "age 1 to under 10 years", "≥10 years": "age 10 years or older"}[plan["age"]]
        parts = [plan["subtype"].replace("Ph positive B-cell", "Philadelphia chromosome-positive (or other ABL-class fusion)") + " " + self.disease["code"], age]
        if any(c["field"] == "downSyndrome" for c in self.disease["tree"]["columns"]):
            parts.insert(1, "Down syndrome" if plan["down"] else "no Down syndrome")
        risk = re.sub(r"\s*\(.*\)|<10 years|≥10 years", "", plan["risk"]).replace("Fav", "risk favorable").strip()
        if risk and risk != "All":
            parts.insert(0, risk if "risk" in risk.lower() else risk + " risk")
        if plan["blinatumomab"]:
            parts.append("blinatumomab " + plan["blinatumomab"].lower())
        if "nelarabine" in plan["risk"]:
            parts.append(re.search(r"nelarabine (not )?available", plan["risk"]).group(0))
        text = ", ".join(parts)
        # Patients whom the tree sends to a plan without blinatumomab: somebody who opens this plan by its ID does not see the tree
        away = [b for b in self.team["branches"] if b["pointer"] and plan["blinatumomab"] == "Available" and plan["age"] in ("Child", "<10 years") and plan["subtype"] == b["subtype"]
                and (b["stratum"], b["backbone"], b["down"], b["risk"].split()[0]) == (plan["stratum"], plan["backbone"], plan["down"], plan["risk"].split()[0])]
        for b in away:
            text += f". **Not for {b['risk'].split()[0].lower()} risk favorable:** these patients get {b['plan']}, also when blinatumomab is available"
        if plan["age"] == "Infant" and plan["backbone"] == "BFM" and plan["subtype"] == "B-cell" and plan["risk"].startswith("Intermediate"):
            text += ". **Only if KMT2A-g (no KMT2A rearrangement) is known;** all other infants are high risk"
        return text[0].upper() + text[1:]

    def group_of(self, plan):
        """What the guideline says to one group of patients before any plan, for example infants with few resources."""
        return next((g for g in self.disease["cards"].get("groups", []) if g["ageGroup"] == ("Infant" if plan["age"] == "Infant" else "Child") and plan["stratum"] in g["strata"]), None)

    def cards(self):
        cards, details, radiotherapy, number = OrderedDict(), OrderedDict(), OrderedDict(), 0
        words = self.disease["cards"]
        for name, plan in self.plans.items():
            source, courses = self.resolved[name]
            ids = [self.course_ids.get(signature(c, plan)) for c in courses]
            first = [i for i, c in zip(ids, courses) if c["phase"].startswith("Induction")]
            later = [(i, c) for i, c in zip(ids, courses) if not c["phase"].startswith("Induction")]
            move = next((c for _, c in later if c.get("transfer")), None)
            given = [i for i, c in later if c["rows"]]
            extra = {"guidelinePage": source["page"], "guidelineSection": source["section"]}
            out = [{"card": "E1", "cardType": "Evaluation", "cardDescription": "Eligibility: " + self.eligibility(plan) + ".", **({"viewDetails": "Y"} if words.get("eligibilityDetail") else {})},
                   {"card": "C1", "cardType": "Principal Chemotherapy", "cardDescription": "Induction", "chemoCycles": first},
                   {"card": "E2", "cardType": "Evaluation", "cardDescription": words["endOfInduction"], "viewDetails": "Y"}]
            group = self.group_of(plan)
            if group:
                out[0].update(card=group["code"], cardDescription=group["description"] + " " + out[0]["cardDescription"], viewDetails="Y")
            if move:
                targets = self.transfer_targets(plan)
                text = f"Continue with {move['transfer'].replace('MOVE TO ', '').title().replace('Cog', 'COG').replace('T-Cell', 'T-cell')}: " + " or ".join(targets) + "."
                if move.get("choice"):
                    text += " Or continue below, only where the high risk blocks can be given safely."
                out.append({"card": "E3", "cardType": "Transfer to the COG plan", "cardDescription": text, "transferTo": targets})
            if given:
                out.append({"card": "C2", "cardType": "Principal Chemotherapy", "cardDescription": "After induction", "chemoCycles": given})
            crt = list(OrderedDict.fromkeys((" ".join(plain(w) for w in r["when"]) + " " + plain(r["text"])).strip() for c in courses for r in c["rows"] if r["kind"] == "radiotherapy"))
            notes = " ".join(self.tables["notes"].get(source["section"], []) + self.tables["timing"].get(source["section"], []))
            if move and re.search("not in complete remission at end of induction, can proceed with consolidation without awaiting count recovery", notes):
                card = next(c for c in out if c["card"] == "E3")
                card["cardDescription"] += " **If not in complete remission at the end of induction, consolidation can start without waiting for the blood counts.** The COG plan does not say this."
            if crt:
                code = radiotherapy.setdefault(tuple(crt), f"R{len(radiotherapy) + 1}")
                details.setdefault(code, (crt, []))[1].append(name)
                out.append({"card": code, "cardType": "Radiotherapy", "cardDescription": words["radiotherapy"], "viewDetails": "Y"})
            out.append({"card": "ETE1", "cardType": "End of Therapy Evaluation", "cardDescription": words["endOfTherapy"], "viewDetails": "Y"})
            if name in self.retired:
                # ARIA reads only the cards: the warning has to stand in them too
                out[0]["cardDescription"] = f"**Not to be used.** {self.retired[name]['note']} Use {self.retired[name]['instead']}. " + out[0]["cardDescription"]
            for card in out:
                number += 1
                cards.setdefault(name, []).append({"SNO": str(number), "bundle": name, **card, "chemoCycles": json.dumps(card.get("chemoCycles", []), ensure_ascii=False), **extra})
        return cards, details

    def write(self, name, key, body):
        document = {"_id": f"{self.code}_{name}", "_rev": "1", "type": "ref-data", key: [{**self.head, **body}]}
        path = ROOT / "content" / self.code / f"{self.code}_{name}.json"
        # One record a line: small, and a change shows as one line in a comparison
        text = json.dumps(document, ensure_ascii=False, separators=(",", ":"))
        text = re.sub(r'(\},)(?=\{"(?:sNo|SNO|bundle)")', r"\1\n", re.sub(r'(,)(?="CC-[^"]+":\{)', r"\1\n", text))
        path.write_text(text + "\n", encoding="utf-8")
        print(f"  {path.relative_to(ROOT)}  {path.stat().st_size // 1024} kB")

    def build(self):
        self.resolve()
        low, subs = self.code.lower(), self.disease["subtypes"]
        rows, info = self.cycles()
        points = {p["id"]: {k: p[k] for k in ("question", "note", "heading", "kind") if k in p} for p in self.review["points"]}
        self.write("CHEMOTHERAPY_CYCLES", f"{low}_chemo_cycles_val",
                   {"diseaseSubCodes": [{"diseaseSubCode": ", ".join(s["code"] for s in subs), "chemoCycles": rows}], "courses": info,
                    "footnotes": {i: t for t, i in self.note_ids.items()}, "reviewPoints": points})
        cards, details = self.cards()
        shown = {s["code"]: list(OrderedDict.fromkeys(b["plan"] for b in self.team["branches"] if b["backbone"] == s["code"])) for s in subs}
        self.write("TREATMENT_BUNDLE_CARDS", f"{low}_treatment_bundle_cards_val",
                   {"planReviews": self.review.get("planPoints", []), "retiredPlans": self.retired, "planCourses": {n: [{k: v for k, v in i.items() if v and k not in ("phase", "noStart", "partStart", "decidedStart", "twoParts", "repeatedRadiotherapy")} for i in c] for n, c in self.per_plan.items()}, "diseaseSubCodes": [{"diseaseSubCode": s["code"], "treatmentBundleCards": [c for p in shown[s["code"]] for c in cards[p]]} for s in subs]})
        everyone = list(self.plans)
        views = []
        for s in subs:
            mine = [p for p in everyone if p in shown[s["code"]]]
            first = self.disease["cards"].get("eligibilityDetail")
            records = [self.detail("E1", [p for p in mine if not self.group_of(self.plans[p])], first)] if first else []
            for g in self.disease["cards"].get("groups", []):
                users = [p for p in mine if self.group_of(self.plans[p]) is g]
                records += [self.detail(g["code"], users, g["detail"] + (first or []))] if users else []
            records += [self.detail("E2", mine, self.disease["cards"]["endOfInductionDetail"]), self.follow_up(mine)]
            records += [self.detail(code, [p for p in users if p in mine], lines) for code, (lines, users) in details.items() if any(p in mine for p in users)]
            views.append({"diseaseSubCode": s["code"], "cardViewDetails": records})
        self.write("TREATMENT_CARDS_DETAIL", f"{low}_treatment_cards_detail_val", {"diseaseSubCodes": views})
        table = []
        for s in subs:
            lines, retired = [], []
            for b in (b for b in self.team["branches"] if b["backbone"] == s["code"]):
                # A plan that is no longer to be used leaves the tree; its branch is kept apart, so that the plan still opens and says so
                (retired if b["plan"] in self.retired else lines).append({"sNo": len(lines) + len(retired) + 1, "stratum": f"Stratum {b['stratum']}", "TCS": b["tcs"][:1] or "N/A",
                              "riskClassification": b["risk"] or "Any", "age": self.age_words(b), "histology": b["subtype"],
                              "bioMarkerClinical": ("Down syndrome" if b["down"] else "No Down syndrome") + (f"; blinatumomab {b['blinatumomab'].lower()}" if b["blinatumomab"] else ""),
                              "bundle": b["plan"], "ageGroup": "Infant" if b["age"] == "Infant" else "Child", "downSyndrome": "Yes" if b["down"] else "No", "subtype": b["subtype"],
                              "blinatumomab": b["blinatumomab"], **self.risk_parts(b), "pointer": b["pointer"], "regimen": b["regimen"]})
            table.append({"diseaseSubCode": s["code"], "stratumTable": lines, **({"retiredTable": retired} if retired else {})})
        self.write("TREATMENT_STRATUM", f"{low}_treatment_stratum_val", {"diseaseSubCodes": table})
        report = ROOT / "sources" / self.code / "course-ids.json"
        report.write_text(json.dumps({"comment": "Courses that share one ID in the team's workbook but differ in the guideline. The second gets a letter.", "split": self.split}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(f"{len(self.plans)} plans, {len(info)} courses, {len(rows)} rows; {len(self.split)} course IDs had to be split")

    @staticmethod
    def age_words(b):
        return {"Infant": "<12 months", "Child": "≥12 months", "<10 years": "1 to <10 years", "≥10 years": "≥10 years"}[b["age"]]

    @staticmethod
    def risk_parts(b):
        """The tree has a column of its own for the age at diagnosis and for nelarabine."""
        risk, age, drug = b["risk"], "", ""
        if "10 years" in risk:
            age, risk = re.search(r"[<≥]10 years", risk).group(0), re.sub(r"\s*\(?[<≥]10 years\)?", "", risk)
        if "nelarabine" in risk:
            drug, risk = ("Not available" if "not available" in risk else "Available"), re.sub(r"\s*\(nelarabine.*\)", "", risk)
        risk = re.sub(r"\s*\(no blinatumomab\)", "", risk).replace(" Risk", "")
        names = {"Standard Fav": "Standard, favorable", "High Fav": "High, favorable", "All": "", "Non-High": "Non-high"}
        return {"riskGroup": names.get(risk, risk), "ageAtDiagnosis": age, "nelarabine": drug}

    @staticmethod
    def detail(card, users, lines):
        return {"bundle": ",".join(users), "card": card, "cardViewSection": [{"section": "1", "SectionSNo": 1, "cardViewSubSection": [{"subSection": "1", "subSectionSNo": 1,
                "cardViewSubSectionDtl": [{"sNo": i, "displayType": "Bullet", "bulletHierarchy": "1", "description": line} for i, line in enumerate(lines, 1)]}]}]}

    def follow_up(self, users):
        table = self.disease["cards"]["followUp"]
        rows = [{"displayCode": "Table Header" if i == 0 else "Record", "tableTitle": table["title"], **{f"col{n}": v for n, v in enumerate(r, 1)}} for i, r in enumerate(table["rows"])]
        return {"bundle": ",".join(users), "card": "ETE1", "cardViewSection": [{"section": "1", "SectionSNo": 1, "cardViewSubSection": [{"subSection": "1", "subSectionSNo": 1,
                "cardViewSubSectionDtl": [{"sNo": 1, "displayType": "Table", "CardViewExtension": rows}]}]}]}


if __name__ == "__main__":
    import cycle_build
    if len(sys.argv) > 1 and cycle_build.is_cycle_layout(sys.argv[1]):
        import words_build
        builder = words_build.WordsBuilder if words_build.in_words(sys.argv[1]) else cycle_build.Builder
        builder(sys.argv[1]).build(assign="--assign-ids" in sys.argv)
        sys.exit()
    Builder(sys.argv[1] if len(sys.argv) > 1 else sys.exit(__doc__)).build()
