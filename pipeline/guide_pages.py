"""Pre-evaluations, staging and risk, surgery, radiotherapy and the details behind the cards, straight from the guideline (no ARIA template).

    python3 pipeline/guide_pages.py <CODE> --word GUIDELINE.docx --pdf GUIDELINE.pdf

Which chapters go where: sources/<CODE>/guide-plan.json. The words are the guideline's own; nothing is rewritten. Spelling slips and
sentences that need a page or a figure we do not show are changed only by corrections/<CODE>.json, each with its reason.
The background page (definition, age range, criteria for using) is made from the chapters named in "background", or else
from every chapter whose heading says so.
Every block is looked up in the PDF for its page. What is not there word for word is listed: the Word file is followed.
Writes content/<CODE>/<CODE>_PREEVALUATIONS, _DISEASE_SURGERY, _RADIOTHERAPY, _RISK, _TREATMENT_POPUPS and sources/<CODE>/card-texts.json.
"""
import argparse
import json
import re
import sys
from pathlib import Path

from amg_tables import numbers_of, pattern_of, squash
from word_text import W, blocks, for_reading, text_of

ROOT = Path(__file__).resolve().parent.parent
PLAIN = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹⁻", "0123456789-")
FIGURE = re.compile(r"^(Figure \d+\.|Images? courtesy|Image courtesy|Used with permission|Reprinted from)")  # more: guide-plan.json "figureLines"
# The chapters that say what the disease is, at which ages, and when the guideline is to be used
BACKGROUND = re.compile(r"^(\d+(\.\d+)*\.?\s*)?(Background|Introduction|Definitions?|Eligibility|Inclusion|Scope|Age range|Criteria (for|of) us|Who (can|should) use)", re.I)


class Guideline:
    def __init__(self, word, pdf, code):
        import docx
        import fitz

        self.pages = [squash(p.get_text().translate(PLAIN)) for p in fitz.open(str(pdf))]
        self.raw = [re.sub(r"\{[^{}]*\}", "", p.get_text().translate(PLAIN)) for p in fitz.open(str(pdf))]
        lines = [{squash(x) for x in p.get_text().translate(PLAIN).split("\n")} for p in fitz.open(str(pdf))]
        path = ROOT / "sources" / code / "layout.json"
        layout = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
        self.blocks, self.lost, self.used = list(blocks(word, True, layout.get("guideHeadings", layout.get("headings")), layout.get("lists", ()))), [], set()
        grids = [self.grid(t) for t in docx.Document(str(word)).tables]
        for b in self.blocks:
            if b["kind"] == "table":
                b["grid"] = grids[b["number"] - 1]
        # The page of a heading: the last place where its words stand after the heading before it, not the table of contents
        page = self.first = json.loads((ROOT / "sources" / code / "guide-plan.json").read_text(encoding="utf-8"))["firstPage"]
        for i, b in enumerate(self.blocks):
            if b["kind"] == "heading":
                # as a line of its own, else among the words of the next pages
                name = squash(b["text"].translate(PLAIN))
                page = next((n for n in range(page, len(lines) + 1) if name in lines[n - 1]), None) or self.find(b["text"], page) or page
            b["near"] = page

    @staticmethod
    def grid(table):
        """The cells under their headings. A cell that spans columns stands in each of them: "every 3 months" counts for every year it spans.
        Word's own columns do not always line up: a row with as many cells as the heading is read in order."""
        def distinct(row):
            out = []
            for at, cell in enumerate(row.cells):
                if not out or out[-1][0] is not cell._tc:
                    out.append([cell._tc, at, at, "\n".join(filter(None, (text_of(p, True) for p in cell._tc.iter(W + "p"))))])
                out[-1][2] = at
            return out

        rows = [distinct(r) for r in table.rows]
        head = next((r for r in rows if len({c[3] for c in r if c[3]}) > 1), rows[0])
        # A first line that is narrower than the lines below it spans their columns: the columns are those of the widest line
        head = max(rows[:4], key=len) if len(head) < max(map(len, rows[:4])) else head
        out = []
        for r in rows:
            if len(r) == len(head):
                out.append([c[3] for c in r])
            else:
                middle = [(h[1] + h[2]) / 2 for h in head]
                out.append([next((c[3] for c in r if c[1] <= m <= c[2] + 0.5), "") for m in middle])
                if len(r) == len(head) - 1 and not r[-1][3] and out[-1][0] == out[-1][1]:
                    out[-1] = [c[3] for c in r] + [""]
                if len(out[-1]) > 2 and out[-1][0] == out[-1][1] and len(set(out[-1])) > 1:
                    out[-1][1] = ""  # the name of the row, not a value
        return out

    def find(self, text, start, most=12):
        """The PDF page on which these words begin."""
        words = squash(text.translate(PLAIN))[:70]
        if len(words) < 4:
            return None
        wanted = pattern_of(words)
        for n in range(start, min(start + most, len(self.pages)) + 1):
            here = self.pages[n - 1]
            if wanted.search(here + (self.pages[n][:400] if n < len(self.pages) else "")):
                # On this page, or broken over two pages; else it begins on the next one
                return n if wanted.search(here) or not wanted.search(self.pages[n]) else n + 1
        return None

    def section(self, heading, chapter=None, deep=False):
        """The blocks under a heading, to the next heading (deep: to the next one of the same level)."""
        inside, top = chapter is None, None
        exact = any(b["kind"] == "heading" and b["text"].strip() == heading for b in self.blocks)
        for i, b in enumerate(self.blocks):
            if b["kind"] != "heading":
                continue
            if chapter and b["level"] == 1:
                inside = b["text"].startswith(chapter)
            if inside and (b["text"].strip() == heading if exact else b["text"].strip().startswith(heading)):
                top = i
                break
        if top is None:
            sys.exit(f"No heading '{heading}' in {chapter or 'the guideline'}")
        return self.blocks_of(top, deep)

    def blocks_of(self, top, deep=True):
        """The blocks under the heading at this place in the guideline."""
        out = [self.blocks[top]]
        for b in self.blocks[top + 1:]:
            if b["kind"] == "heading" and (not deep or b["level"] <= out[0]["level"]):
                break
            out.append(b)
        return out

    def background(self):
        """Every background chapter, found by its heading: [{at}] for Pages.items, none inside another."""
        uses, done = [], -1
        for i, b in enumerate(self.blocks):
            if i > done and b["kind"] == "heading" and b["near"] >= self.first and BACKGROUND.match(b["text"].strip()):
                uses.append({"at": i})
                done = i + len(self.blocks_of(i)) - 1
        return uses


def in_one_line(text):
    """Lines of a cell: a list keeps its parts apart, a sentence that was broken becomes one again."""
    out = ""
    for line in dict.fromkeys(x.strip() for x in text.split("\n")):
        broken = re.search(r"(\bor|\bOR|\band|\bto|\bof|\bwith|,|:|-|increase|least|[.;])$", out) or re.match(r"[a-z(]", line) or len(out) > 200
        out = f"{out}{' ' if broken else '; '}{line}" if out else line
    return out


def table_rows(b, title, heads={}, once=False):
    """ARIA's records of a table: header, rows, and lines over the whole width."""
    lines = [[in_one_line(for_reading(c)) for c in r] for r in b["grid"]]
    width = max(len(r) for r in lines)
    head = next((i for i, r in enumerate(lines) if len({c for c in r if c}) > 1), 0)
    if number := re.match(r"Table (\d+)", title):
        if number.group(1) in heads:
            head = heads[number.group(1)]
            lines = [r for i, r in enumerate(lines) if i >= head or r[0] != lines[head][0]]  # a narrower heading above gives way
            head -= len(b["grid"]) - len(lines)
    after = lines[head + 1] if head + 1 < len(lines) else []
    if len(after) == len(lines[head]) > 3 and sum(a == b for a, b in zip(lines[head], after)) > len(after) / 2:  # a heading in two lines
        lines[head:head + 2] = [[a if a == b else f"{a}: {b}" for a, b in zip(lines[head], after)]]
    out = []
    for i, r in enumerate(lines):
        filled = [c for c in r if c]
        if not filled:
            continue
        remark = next((c for c in r[1:] if re.match(r"^(\*|# )", c) and len(c) > 25 and r.count(c) > 1), None)
        if remark:  # a note that spans columns under a row is a line of its own, not a second row of values
            out.append(("Sub Header", [remark]))
            continue
        whole = len(r) > 1 and len(filled) == len(r) and len(set(r)) == 1
        r = r + [""] * (width - len(r))
        # Only where guide-plan.json says so ("sayOnce"): in a table of follow-up, a blank cell would read as "not in this year"
        if once and len(r) > 3 and i != head and not whole and len(set(r[1:])) == 1 and len(r[1]) > 30:
            r = r[:2] + [""] * (len(r) - 2)  # one text over all columns but the first: said once
        if i == head and width > 1:
            out.append(("Table Header", r))
        elif whole or len(filled) == 1 and r[0] and width > 1:
            out.append(("Sub Header", [r[0]]))
        else:
            out.append(("Record", r))
    return sorted(out, key=lambda x: x[0] != "Table Header") if head == 0 else [out[head]] + [x for i, x in enumerate(out) if i != head]


class Pages:
    def __init__(self, code, guide):
        base = ROOT / "sources" / code
        self.code, self.guide = code, guide
        self.plan = json.loads((base / "guide-plan.json").read_text(encoding="utf-8"))
        path = ROOT / "corrections" / f"{code}.json"
        self.corrections = json.loads(path.read_text(encoding="utf-8"))["changes"]
        self.corrected = set()
        self.disease = json.loads((ROOT / "content" / code / "disease.json").read_text(encoding="utf-8"))
        self.head = self.disease["head"]
        why = base / "pages.json"
        self.not_built = json.loads(why.read_text(encoding="utf-8")).get("notBuilt", {}) if why.exists() else {}

    def words(self, text):
        text = for_reading(text)
        for k, c in enumerate(self.corrections):
            if c["from"] in text:
                self.corrected.add(k)
                text = text.replace(c["from"], c["to"])
        return text

    def items(self, use):
        """[{type, text | rows, level, page}] for one entry of the plan."""
        if "table" in use:  # a figure of boxes and arrows, written as a table; its words are looked up on its page
            near = squash("".join(self.guide.raw[use["page"] - 1:use["page"] + 1]))
            rows = [("Record" if i else "Table Header", r) for i, r in enumerate(use["table"])]
            words = [w for r in use["table"] for c in r for w in c.split()] + use["note"].split() if use.get("cellsInText") else []
            for line in use.get("inFigure", []) + words:
                if squash(line) and not pattern_of(line).search(near):
                    sys.exit(f"Not in the figure on page {use['page']}: {line}")
            return ([{"type": "header", "text": use["title"]}] if "title" in use else []) + [{"type": "Table", "title": use["caption"], "rows": rows, "page": use["page"]}, {"type": "Footnote", "text": use["note"]}, {"type": "Footnote", "text": f"Guideline page {use['page']}."}]
        if "ours" in use:  # a note of this project, never the guideline's words: an open point beside the text it is about
            return [{"type": "Paragraph", "text": f"**Under review.** {use['ours']}"}]
        if "rowsOf" in use:
            return self.part_of_table(use)
        if "rowsWith" in use:
            return self.rows_with(use)
        found = self.guide.blocks_of(use["at"]) if "at" in use else self.guide.section(use["heading"], use.get("in"), use.get("deep", False))
        out, pages, figures, title, left_out = [], [], False, "", False
        page = found[0]["near"]
        skip = [re.compile(s) for s in use.get("skip", [])]
        only = [re.compile(s) for s in use.get("only", [])]
        seen = {s.pattern: 0 for s in skip + only}
        if use.get("title", True):
            out.append({"type": "header", "text": self.words(use.get("title") if isinstance(use.get("title"), str) else found[0]["text"])})
        for b in found[1:]:
            text = self.words(b["text"]) if b["kind"] != "table" else ""
            hit = [s for s in skip if s.search(text or " ".join(b["grid"][0]))]
            wanted = [s for s in only if s.search(text or " ".join(b["grid"][0]))]
            for s in hit + wanted:
                seen[s.pattern] += 1
            if hit or only and not wanted:
                continue
            if b["kind"] == "heading":
                page = b["near"]
                out.append({"type": "header", "text": text})
                continue
            if b["kind"] == "table" and "tables" in use and not re.match(rf"Table ({'|'.join(map(str, use['tables'])) or 'none'})[.:] ", title):
                title, left_out = "", True
                continue
            if left_out and re.match(r"^([*†‡§¶#ǂ]|[a-e] |Abbreviations?:|References?:|Note[: ])", text):
                continue  # the notes of a table that stands on another page
            left_out = False
            if b["kind"] == "table":
                page = self.guide.find(title, page) or page if title else page
                probe = title or next((c for r in b["grid"] for c in r if len(squash(c)) > 12), b["grid"][0][0])
                page = self.guide.find(probe, page) or page
                rows = [(code, [self.words(c) for c in r]) for code, r in table_rows(b, title, self.plan.get("headRows", {}), self.plan.get("sayOnce", False))]
                self.check_table(b, page)
                out.append({"type": "Table", "title": title, "rows": rows, "page": page})
                pages.append(page)
                title = ""
                continue
            if text in self.plan["titles"]:  # a title that is not a heading in Word
                out.append({"type": "header", "text": text})
                continue
            if FIGURE.match(text) or any(re.match(p, text) for p in self.plan.get("figureLines", [])):
                figures = True
                named = re.match(r"^(Figure \d+)\. (.+)", text)
                if named and use.get("legends"):
                    out.append({"type": "Paragraph", "text": f"**{named.group(1)}, in the guideline: {named.group(2).rstrip('.')}.**", "page": page})
                continue
            if re.match(r"^[a-z]", text) and out and out[-1]["type"] in ("Paragraph", "Footnote") and not out[-1]["text"].endswith("."):
                out[-1]["text"] += " " + text  # Word broke a line of a legend
                continue
            if re.match(r"^Table \d+[.:] ", text):
                title = text
                continue
            if re.match(r"^Abbreviations?:", text):
                if any(x["type"] == "Table" for x in out[-3:]):  # a note can stand between the table and its abbreviations
                    out.append({"type": "Footnote", "text": text})
                continue
            at = self.guide.find(b["text"], page)
            if at:
                page = at
            whole = squash(re.sub(r"\{[^{}]*\}", "", b["text"].translate(PLAIN)))
            near = "".join(re.sub(r"\{[^{}]*\}", "", p) for p in self.guide.pages[page - 1:page + 1])
            numbers = set(numbers_of(" ".join(self.guide.raw[page - 1:page + 1])))
            gone = [n for n in numbers_of(re.sub(r"\{[^{}]*\}", "", b["text"].translate(PLAIN))) if n not in numbers and n.replace(",", "") not in near]
            words = [w for w in re.sub(r"\{[^{}]*\}", " ", b["text"].translate(PLAIN)).split() if squash(w) and not pattern_of(w).search(near)]
            if not at or gone or words or not pattern_of(whole[-60:]).search(near):
                text_ = f"{gone} {words} | " if gone or words else ""
                self.guide.lost.append((page, text_ + text))
            pages.append(page)
            note = re.match(r"^([*†‡§¶#ǂ]|[a-e] (?=[A-Z])|SI Unit|St\. Jude eGFR|This calculation is not|Note \d)", text) and out and out[-1]["type"] in ("Table", "Footnote")
            kind = "Footnote" if note else "Bullet" if b["kind"] == "list" else "Paragraph"
            out.append({"type": kind, "text": re.sub(r"^ARIA Guide Global Representative Panel: Recommendation Statements?$", "**Recommendation statement of the ARIA Guide Global Representative Panel**", text), "level": b.get("level", 1), "page": page})
        unused = [k for k, n in seen.items() if not n]
        if unused:
            sys.exit(f"{use['heading']}: nothing matches {unused}")
        if use.get("tablesFirst"):  # what is looked up stands before what is read once
            last = max(i for i, x in enumerate(out) if x["type"] in ("Table", "Footnote"))
            head = [x for x in out[:last + 1] if x["type"] in ("header", "Table", "Footnote")]
            out = head + [x for x in out if x not in head]
        if pages:
            low, high = min(pages), max(pages)
            out.append({"type": "Footnote", "text": f"Guideline page{'s' if high > low else ''} {low}{f' to {high}' if high > low else ''}." + (" The figures of this part are in the guideline." if figures else "")})
        return out

    def part_of_table(self, use):
        """Rows of a table that is a list with titles: Table 4, initial evaluation."""
        table = next(b for i, b in enumerate(self.guide.blocks) if b["kind"] == "table" and squash(b["grid"][0][0]).startswith(squash(use["rowsOf"])))
        at = self.guide.blocks.index(table)
        rows = [self.words(next(c for c in r if c)) for r in table["grid"] if any(r)]
        first = next(i for i, r in enumerate(rows) if r.startswith(use["from"]))
        last = next((i for i, r in enumerate(rows) if use.get("to") and i > first and r.startswith(use["to"])), len(rows))
        lines = [x for r in rows[first + 1:last] for x in r.split("\n")]
        page = self.guide.find(rows[0], table["near"]) or table["near"]
        self.check_table(table, page)
        marks = set(re.findall(r"[*†‡§]", rows[first] + "".join(lines)))
        notes = []
        for b in self.guide.blocks[at + 1:]:
            if b["kind"] != "text" or not re.match(r"^(Abbreviations|[*†‡§])", b["text"]):
                break
            if b["text"][0] in marks:
                notes.append(self.words(b["text"]))
        head = [{"type": "header", "text": rows[first]}] if "*" in rows[first] else []
        return head + [{"type": "Bullet", "text": x, "level": 1, "page": page} for x in lines] + [{"type": "Footnote", "text": n} for n in notes] + [{"type": "Footnote", "text": f"Guideline page {page}."}]

    def rows_with(self, use):
        """A list with titles whose last column says where each line belongs (Clinical, Lab, ...): the lines of one kind, under their titles."""
        at = next((i for i, b in enumerate(self.guide.blocks) if b["kind"] != "table" and b["text"].startswith(use["rowsWith"] + ". ")), None)
        if at is None:
            sys.exit(f"No table {use['rowsWith']}")
        table = next(b for b in self.guide.blocks[at:] if b["kind"] == "table")
        page = self.guide.find(self.guide.blocks[at]["text"], table["near"]) or table["near"]
        self.check_table(table, page)
        out, title, marks, kinds = [], "", "", set()
        for r in table["grid"]:
            cells = [self.words(c) for c in r]
            if not cells[-1] or cells[-1] == cells[0] or r is table["grid"][0]:
                title = cells[0]
                continue
            kinds.add(cells[-1])
            if cells[-1] == use["value"]:
                if title:
                    out.append({"type": "header", "text": title})
                    title = ""
                out.append({"type": "Bullet", "text": cells[0], "level": 1, "page": page})
                marks += "".join(re.findall(r"[*†‡§]", cells[0]))
        if use["value"] not in kinds:
            sys.exit(f"{use['rowsWith']} has no lines of the kind {use['value']}, only {kinds}")
        notes = []
        for b in self.guide.blocks[self.guide.blocks.index(table) + 1:]:
            if b["kind"] != "text" or not re.match(r"^(Abbreviations|[*†‡§])", b["text"]):
                break
            if b["text"][0] in marks or b["text"].startswith("Abbreviations"):
                notes.append(self.words(b["text"]))
        return out + [{"type": "Footnote", "text": n} for n in notes] + [{"type": "Footnote", "text": f"Guideline page {page}."}]

    def check_table(self, b, page):
        near = "".join(re.sub(r"\{[^{}]*\}", "", p) for p in self.guide.pages[page - 1:page + 8])
        for r in b["grid"]:
            for c in r:
                for line in re.sub(r"\{[^{}]*\}", "", c.translate(PLAIN)).split("\n"):
                    if squash(line) and not all(pattern_of(w).search(near) for w in line.split() if squash(w)):
                        self.guide.lost.append((page, "table: " + line[:140]))

    def records(self, uses):
        return [x for use in uses for x in self.items(use)]

    # ------------------------------------------------------------ ARIA's formats

    def table_records(self, x, stem):
        return [{"sNo": n, "displayType": "Table", "displayCode": code, "tableTitle": x["title"], **{f"{stem}{k}": c for k, c in enumerate(cells, 1)}} for n, (code, cells) in enumerate(x["rows"], 1)]

    def write(self, name, body):
        document = {"_id": f"{self.code}_{name}", "_rev": "1", "type": "ref-data", f"{self.code.lower()}_{name.lower()}_val": [{**self.head, **body}]}
        path = ROOT / "content" / self.code / f"{self.code}_{name}.json"
        path.write_text(json.dumps(document, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(f"  {path.relative_to(ROOT)}  {path.stat().st_size // 1024} kB")

    @staticmethod
    def parts(items):
        """Cut at the headers: [(header, items)]"""
        out = []
        for x in items:
            if x["type"] == "header" or not out:
                out.append((x["text"] if x["type"] == "header" else "", []))
            if x["type"] != "header":
                out[-1][1].append(x)
        return out

    def pre_evaluation_pages(self):
        """The pages of the plan, with the background page first: the plan's own, or else made from the guideline's background chapters."""
        pages = list(self.plan["preEvaluations"])
        if not any(p["type"] == "Background Information" for p in pages):
            uses = self.plan.get("background") or self.guide.background()
            if uses:
                pages.insert(0, {"type": "Background Information", "use": uses})
            elif not self.not_built.get("background"):
                sys.exit('No background page (definition, age range, criteria for using): name its chapters in guide-plan.json "background", or write in sources/<CODE>/pages.json notBuilt.background why there is none')
        return pages

    def recommended_tests(self, spec, number):
        """ARIA's Recommended Tests pages (one tab each for Clinical, Lab, Imaging and Other) from the guideline's table of pre-treatment studies:
        a table whose rows are the name of a group (written in both columns) and then the tests, each with its subtype in the second column.
        A mark of a test (*, †, ...) is kept and its footnote stands under the bullets, as in ARIA's pages. -> (the pages, the last number)"""
        top, caption, grid, notes = self.guide.section(spec["heading"], None, True), "", None, []
        for b in top:
            if b["kind"] == "table":
                if caption.startswith(f"Table {spec['table']}.") and grid is None:
                    grid = b["grid"]
                    continue
            elif grid is not None and (b["text"][:1] in "*†‡§¶#|" or b["text"].startswith("||")):
                notes.append(b["text"].strip())
            elif grid is not None and not b["text"].startswith("Abbreviations"):
                break
            if b["kind"] != "table" and b["text"].startswith("Table "):
                caption = b["text"].strip()
        if grid is None:
            sys.exit(f"Recommended tests: Table {spec['table']} not found in {spec['heading']}")
        groups = []
        for first, second in ((r[0].strip(), r[1].strip()) for r in grid[1:]):
            if first == second:
                groups.append([first, []])
            else:
                groups[-1][1].append((first, second))
        pages = []
        for subtype in spec.get("subtypes", ["Clinical", "Lab", "Imaging", "Other"]):
            rows, marks = [], []
            for name, tests in groups:
                mine = [t for t, st in tests if st == subtype]
                if not mine:
                    continue
                number += 1
                rows.append({"displayType": "Paragraph", "sNo": number, "Description": f"**{name}**", "specialFormatFlag": "Y"})
                for test in mine:
                    number += 1
                    rows.append({"displayType": "Bullet", "sNo": number, "Description": test, "bulletHierarchy": "1"})
                    marks += [m for m in re.findall(r"\|\||[*†‡§¶#]", test) if m not in marks]
            for mark in marks:
                note = next((n for n in notes if n.startswith(mark)), None)
                if not note:
                    sys.exit(f"Recommended tests: the mark {mark} of {subtype} has no footnote in the guideline")
                number += 1
                rows.append({"displayType": "Footnote", "sNo": number, "Description": note})
            if rows:
                pages.append({"evaluationType": "Recommended Tests", "evaluationSubType": subtype, "evalSections": [{"section": "1", "sectionGrpSNo": 1, "evalDescriptions": [{"subSection": "1", "subSectionsNo": 1, "subSectionDetails": rows}]}]})
        return pages, number

    def pre_evaluations(self):
        out, number = [], 0
        if self.plan.get("recommendedTests"):
            out, number = self.recommended_tests(self.plan["recommendedTests"], number)
        for page in self.pre_evaluation_pages():
            details = []
            for k, (title, items) in enumerate(self.parts(self.records(page["use"])), 1):
                rows = []
                for x in items:
                    number += 1
                    rows.append({"displayType": x["type"], "sNo": number, **({"Description": x["text"], "bulletHierarchy": str(x.get("level", 1))} if x["type"] != "Table" else {"tableDetail": self.table_records(x, "tableCol")})})
                details.append({"subSection": title or str(k), "subSectionsNo": k, "subSectionDetails": rows})
            out.append({"evaluationType": page["type"], "evaluationSubType": page.get("tab", "1"), "evalSections": [{"section": "1", "sectionGrpSNo": 1, "evalDescriptions": details}]})
        self.write("PREEVALUATIONS", {"preEvaluation": out})

    def accordion(self, key, name, detail, extra):
        out, number = [], 0
        for s, page in enumerate(self.plan[key], 1):
            details = []
            for k, (title, items) in enumerate(self.parts(self.records(page["use"])), 1):
                rows = []
                for x in items:
                    number += 1
                    rows.append(extra(x, str(number)))
                details.append({"subSection": title or str(k), "subSectionsNo": k, "subSectionDetails": rows})
            out.append({"sectionSNo": s, "section": page["section"], "sectionDisplayType": "Accordion", detail: details})
        self.write(name, {{"surgery": "diseaseSurgery", "radiotherapy": "radioTherapy"}[key]: out})

    def surgery(self):
        self.accordion("surgery", "DISEASE_SURGERY", "diseaseSurgeryDetails", lambda x, n: {"displayType": x["type"], "subSectionDisplaysNo": 1, "subSectionsNo": "1",
                       "subSectionDisplayDetails": [{"details": {"sNo": n, "description": x["text"], "bulletHierarchy": str(x.get("level", 1))}}]})

    def radiotherapy(self):
        self.accordion("radiotherapy", "RADIOTHERAPY", "radioTherapyDetails", lambda x, n: {"details": {"sNo": n, "displayType": x["type"], "description": x["text"], "bulletHierarchy": str(x.get("level", 1))}}
                       if x["type"] != "Table" else {"details": {"sNo": n, "displayType": "Table"}, "tableDetails": self.table_records(x, "tableCol")})

    def risk(self):
        sections = []
        for s in self.plan["risk"]:
            out = {k: s[k] for k in ("id", "title", "intro", "important", "ours", "tablesFirst") if k in s}
            tables, text = [], []
            for x in self.records(s["use"]):
                if x["type"] == "Table":
                    number, _, title = x["title"].partition(". ") if x["title"].startswith("Table ") else ("", "", x["title"])
                    rows = [c for code, c in x["rows"] if code != "Table Header"]
                    head = next((c for code, c in x["rows"] if code == "Table Header"), None) or [title or s["title"]]  # a table of one column has no heading of its own
                    tables.append({"number": int(number.split()[1]) if number else None, "title": title or s["title"], "page": x["page"], "bands": True, "columns": head,
                                   "rows": [c if len(c) == len(head) else [c[0]] * len(head) for c in rows], "notes": []})
                elif x["type"] == "Footnote" and tables and not x["text"].startswith("Guideline page"):
                    tables[-1]["notes"].append(x["text"])
                elif x["type"] in ("Paragraph", "Bullet"):
                    text.append(x["text"])
                    out["page"] = out.get("page", x["page"])
            sections.append({**out, **({"text": text} if text else {}), "tables": tables})
        path = ROOT / "content" / self.code / f"{self.code}_RISK.json"
        path.write_text(json.dumps({"guideline": self.plan["guideline"], "sections": sections}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(f"  {path.relative_to(ROOT)}  {path.stat().st_size // 1024} kB")

    def popups(self):
        every = self.items(self.plan["survival"])
        x = next(i for i in every if i["type"] == "Table")
        title = x["title"].partition(". ")[2]
        notes = [{"sNo": n, "displayType": "Table", "displayCode": "Footnote", "tableTitle": title, "tableCol1": i["text"]} for n, i in enumerate((i for i in every if i["type"] == "Footnote"), len(x["rows"]) + 1)]
        self.write("TREATMENT_POPUPS", {"popupsData": [{"hyperLinkCategory": "TCS", "renderStyle": "Table", "tableTitle": title, "RenderDetails": self.table_records({**x, "title": title}, "tableCol") + notes}]})

    def cards(self):
        """The texts behind the cards: chapters, and single sentences with their page."""
        every = [(squash(re.sub(r"\{[^{}]*\}", "", b["text"].translate(PLAIN))), b) for b in self.guide.blocks if b["kind"] in ("text", "list")]
        every += [(squash(re.sub(r"\{[^{}]*\}", "", c.translate(PLAIN))), b) for b in self.guide.blocks if b["kind"] == "table" for r in b["grid"] for c in r if len(c) > 80]
        out = {}
        for key, c in self.plan["cards"].items():
            items = self.records(c.get("use", []))
            for q in c.get("quotes", []):
                if isinstance(q, dict):  # a title of ours, which says for whom the sentences below are
                    items.append({"type": "header", "text": q["header"]})
                    continue
                hit = next((b for plain, b in every if squash(q.translate(PLAIN)) in plain), None)
                if not hit:
                    sys.exit(f"Card {key}: this sentence is not in the guideline: {q}")
                page = self.guide.find(q, hit["near"]) or self.guide.find(q, max(1, hit["near"] - 3), 25)
                if not page:
                    self.guide.lost.append((hit["near"], "quote: " + q))
                items.append({"type": "Bullet", "text": self.words(q), "level": 1, "page": page or hit["near"], "quoted": True})
            out[key] = items
        path = ROOT / "sources" / self.code / "card-texts.json"
        path.write_text(json.dumps({"comment": "Written by pipeline/guide_pages.py from the guideline; not by hand.", "cards": out}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(f"  {path.relative_to(ROOT)}  {path.stat().st_size // 1024} kB")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("code")
    parser.add_argument("--word", required=True)
    parser.add_argument("--pdf", required=True)
    options = parser.parse_args()
    pages = Pages(options.code, Guideline(options.word, options.pdf, options.code))
    pages.pre_evaluations(); pages.risk(); pages.surgery(); pages.radiotherapy()
    if "survival" in pages.plan:
        pages.popups()
    pages.cards()
    unused = [c["from"] for k, c in enumerate(pages.corrections) if k not in pages.corrected]
    lost = list(dict.fromkeys(pages.guide.lost))
    print(f"{len(lost)} passages are not word for word in the PDF (the Word file is followed):")
    for page, text in lost:
        print(f"  page {page}: {text[:170]}")
    if unused:
        sys.exit(f"Corrections that match nothing: {unused}")


if __name__ == "__main__":
    main()
