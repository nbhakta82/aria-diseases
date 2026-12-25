"""Write the documents that come from the team's Excel template: pre-evaluations, radiotherapy, surgery, pop-ups, resources.

    python3 pipeline/template.py ALL --template "ALL Data Template Draft.xlsx"

Input: the template (only read), content/<CODE>/disease.json (names, backbones and their strata), corrections/<CODE>-template.json.
Output: content/<CODE>/<CODE>_PREEVALUATIONS.json, _RADIOTHERAPY, _DISEASE_SURGERY, _TREATMENT_POPUPS, _DISEASE_STRATA_RESOURCE_MAP.
Notes, names and dates of the template are never read into the output.

A correction finds and replaces text in one row, written as "section | subsection | text", or "cell | cell | cell" in a table.
" || " in the replacement starts a new row. A correction that finds nothing stops the run.
"""
import argparse
import json
import re
from itertools import groupby
from pathlib import Path

import openpyxl

ROOT = Path(__file__).resolve().parent.parent
TABS = ("Clinical", "Lab", "Imaging", "Other")
KINDS = {"bullets": "Bullet", "numerical order": "OrderedList", "tableheader": "Table Header"}
# Columns of the guideline's strata table that mean the same as a resource of RESOURCE_MASTER. The others have no equal there.
RESOURCES = {"US": "I5", "Platelets": "SC10", "CT": "I1", "HSCT": "ST1"}


def clean(value):
    """Cell text without padding, line wraps of the PDF, and marks that ARIA would misread."""
    if value is None:
        return ""
    text = re.sub(r"[\u00a0\u202f\t]", " ", str(value).replace("_x0002_", "-"))
    text = re.sub(r"\n {2,}(?=\S)", "\n– ", text)
    lines = [re.sub(r" +", " ", line).strip() for line in text.strip().split("\n")]
    out = [lines[0]]
    for before, line in zip(lines, lines[1:]):
        if len(before) >= 35 and line[:1].isalpha():
            out[-1] += " " + line
        elif line:
            out.append(line)
    text = re.sub(r"\*\*\s*(.+?)\s*\*\*", r"**\1**", "\n".join(out))
    return re.sub(r"\^(\d+)(?![\d^])", r"^\1^", text)


def title(value):
    return clean(value).replace("**", "").replace("\n", " ")


def marked(text):
    return bool(re.search(r"\*\*.+?\*\*|\^.+?\^", text))


class Template:
    def __init__(self, code, path):
        self.code = code
        self.book = openpyxl.load_workbook(path, data_only=True, read_only=True)
        self.disease = json.loads((ROOT / "content" / code / "disease.json").read_text(encoding="utf-8"))
        self.corrections = json.loads((ROOT / "corrections" / f"{code}-template.json").read_text(encoding="utf-8"))
        self.used = set()
        self.report = []

    def sheet(self, name):
        """Rows of this disease as {column: text}. A row without a disease code belongs to the row above."""
        rows = self.book[name].iter_rows(values_only=True)
        head = [re.sub(r"[^a-z0-9]", "", str(h or "").lower()) for h in next(rows)]
        for values in rows:
            row = {h: v for h, v in zip(head, values) if h}
            content = [v for h, v in row.items() if h not in ("diseasecode", "sno", "lang") and clean(v)]
            if content and clean(row["diseasecode"]) in (self.code, ""):
                yield row

    def correct(self, document, cells):
        text = " | ".join(cells)
        for number, c in enumerate(self.corrections):
            if c["document"] == document and c["find"] in text:
                text = text.replace(c["find"], c["replace"])
                self.used.add(number)
        return [part.split(" | ") for part in text.split(" || ")]

    def texts(self, sheet, document):
        """Text rows with their place, kind and level. Returns them corrected, without repeated rows."""
        rows, last, count = [], {}, 0
        for r in self.sheet(sheet):
            count += 1
            place = ("evaluationtype", "evaluationsubtype", "section", "subsection")
            if not clean(r["diseasecode"]) and not clean(r.get("section")):
                r.update({k: last[k] for k in place if k in last})
            last = r
            kind = clean(r.get("displaytype")) or "Paragraph"
            kind = KINDS.get(kind.lower(), kind)
            level = clean(r.get("bullethierarchy"))
            if kind == "Paragraph" and level:
                kind = "OrderedList"
            level = "1" if kind == "OrderedList" else level or "1" if kind == "Bullet" else ""
            for cells in self.correct(document, [title(r.get("section")), title(r.get("subsection")), clean(r["description"])]):
                section, sub, text = cells if len(cells) == 3 else [rows[-1]["section"], rows[-1]["sub"], *cells]
                rows.append({"type": title(r.get("evaluationtype")), "tab": title(r.get("evaluationsubtype")), "section": section, "sub": sub,
                             "kind": kind, "level": level, "text": text})
        unique = [r for i, r in enumerate(rows) if not i or r != rows[i - 1]]
        self.report.append(f"{document}: {count} text rows in the template, {len(rows) - count} added by corrections, "
                           f"{len(rows) - len(unique)} repeated row left out, {len(unique)} written")
        return unique

    def tables(self, sheet, document):
        """{table name: [(display code, cells)]}. A header without a name belongs to the table below it."""
        found, waiting, count, added = {}, [], 0, 0
        for r in self.sheet(sheet):
            cells = [clean(r.get(f"tablecol{n}")) for n in range(1, 7)]
            while cells and not cells[-1]:
                cells.pop()
            name = title(r.get("tablename"))
            if not cells:
                self.report.append(f"{document}: a row without text left out in the table '{name}' ({clean(r.get('displaycode'))})")
                continue
            count += 1
            kind = clean(r.get("displaycode"))
            kind = KINDS.get(kind.lower(), kind)
            if clean(r.get("specialformatdisplaytype")) == "merge row":
                kind = "Merge record"
            if kind == "Table Header":
                cells = [title(c) for c in cells]
            parts = self.correct(document, cells)
            added += len(parts) - 1
            rows = [(kind, p) if len(parts) == 1 or len(p) > 1 else ("Footnote" if re.match(r"\*|Abbreviations", p[0]) else "Merge record", p) for p in parts]
            if not name:
                waiting += rows
                continue
            found.setdefault(name, []).extend(waiting + rows)
            waiting = []
        self.report.append(f"{document}: {count} table rows in the template, {added} added by corrections, {sum(map(len, found.values()))} written")
        return found

    def preevaluations(self):
        document = f"{self.code}_PREEVALUATIONS"
        tables = self.tables("PreEvaluation Diagnosis_Table", document)
        rows = self.texts("PreEvaluations_Data", document)
        for r in rows:
            if r["tab"] == "Other" and r["section"] in TABS:
                r["tab"] = r["section"]
        out, number = [], 0
        for (kind, tab), group in groupby(rows, lambda r: (r["type"], r["tab"])):
            sections = []
            for section, inside in groupby(group, lambda r: r["section"]):
                descriptions = []
                for sub, items in groupby(inside, lambda r: r["sub"]):
                    details = []
                    for r in items:
                        number += 1
                        if r["kind"] == "Table":
                            details += self.table(tables.pop(r["text"]), r["text"], number)
                            continue
                        item = {"displayType": r["kind"], "sNo": number, "Description": r["text"]}
                        if "\n" in r["text"]:
                            item["Description"] = r["text"].replace("\n", "\n\n")
                        if r["level"]:
                            item["bulletHierarchy"] = r["level"]
                        if marked(r["text"]) or "\n" in r["text"]:
                            item["specialFormatFlag"] = "Y"
                        details.append(item)
                    descriptions.append({"subSection": sub or str(number), "subSectionsNo": number, "subSectionDetails": details})
                sections.append({"section": section or str(number), "sectionGrpSNo": len(sections) + 1, "evalDescriptions": descriptions})
            out.append({"evaluationType": kind, "evaluationSubType": tab, "evalSections": sections})
        if tables:
            raise SystemExit(f"Tables that no text row asks for: {list(tables)}")
        names = sorted({r["type"] for r in rows}, reverse=True)
        if names[0] != "Recommended Tests":
            raise SystemExit(f"'{names[0]}' would take the place of 'Recommended Tests' in the menu")
        self.write("PREEVALUATIONS", {"preEvaluation": out})

    @staticmethod
    def table(rows, name, number):
        """A table and, after it, its footnotes: the page does not draw footnotes inside a table."""
        lines = []
        for kind, cells in rows:
            if kind != "Footnote":
                line = {"sNo": len(lines) + 1, "tableTitle": name, "displayType": "Table", "displayCode": kind}
                line.update({f"tableCol{n}": c for n, c in enumerate(cells, 1) if c})
                if kind == "Record" and any(marked(c) or "\n" in c for c in cells):
                    line["specialformatFlag"] = "Y"
                    for key, text in line.items():  # A cell that starts with ">" would be drawn as a quotation, without the sign.
                        if isinstance(text, str) and text.startswith(">"):
                            line[key] = "&gt;" + text[1:]
                lines.append(line)
        notes = [{"displayType": "Footnote", "sNo": number, "Description": cells[0]} for kind, cells in rows if kind == "Footnote"]
        return [{"displayType": "Table", "sNo": number, "Description": name, "tableName": name, "tableDetail": lines}] + notes

    def radiotherapy(self):
        rows, out, number = self.texts("Disease Radiotherapy_Data", f"{self.code}_RADIOTHERAPY"), [], 0
        for section, group in groupby(rows, lambda r: r["section"]):
            parts = []
            for sub, items in groupby(group, lambda r: r["sub"]):
                details = []
                for r in items:
                    number += 1
                    item = {"sNo": str(number), "displayType": r["kind"], "description": r["text"]}
                    if r["level"]:
                        item["bulletHierarchy"] = r["level"]
                    if marked(r["text"]):
                        item["specialFormatFlag"] = "Y"
                    details.append({"details": item})
                parts.append({"subSection": sub or str(number), "subSectionsNo": number, "subSectionDetails": details})
            out.append({"sectionSNo": len(out) + 1, "section": section, "sectionDisplayType": "Accordion", "radioTherapyDetails": parts})
        self.write("RADIOTHERAPY", {"radioTherapy": out})

    def surgery(self):
        sheet = next(s for s in ("Disease Testicular_Data", "Disease Surgery_Data") if s in self.book.sheetnames)
        rows, out, number = self.texts(sheet, f"{self.code}_DISEASE_SURGERY"), [], 0
        if len({r["section"] for r in rows}) == 1:  # The page shows nothing for a single section: its subsections become the sections.
            for r in rows:
                r["section"], r["sub"] = r["sub"], r["section"]
        for section, group in groupby(rows, lambda r: r["section"]):
            parts = []
            for sub, inside in groupby(group, lambda r: r["sub"]):
                blocks = []
                for kind, items in groupby(inside, lambda r: r["kind"]):
                    lines = []
                    for r in items:
                        number += 1
                        line = {"sNo": str(number), "description": r["text"]}
                        if r["level"]:
                            line["bulletHierarchy"] = r["level"]
                        if re.fullmatch(r"\*\[.*\]\(\w+\)\*", r["text"]):
                            line.update(specialFormatFlag="Y", attachmentType="Hyperlink")
                        elif marked(r["text"]):
                            line["specialFormatFlag"] = "Y"
                        lines.append({"details": line})
                    blocks.append({"displayType": kind, "subSectionDisplaysNo": number, "subSectionsNo": str(len(out) + 1), "subSectionDisplayDetails": lines})
                parts.append({"sectionSNo": len(out) + 1, "subSection": sub or str(number), "subSectionSno": str(len(parts) + 1), "subSectionDetails": blocks})
            out.append({"sectionSNo": len(out) + 1, "section": section, "sectionDisplayType": "Accordion", "diseaseSurgeryDetails": parts})
        self.write("DISEASE_SURGERY", {"diseaseSurgery": out})

    def popups(self):
        """Only the survival groups: ARIA opens one pop-up per heading, with three columns at most. The tables per stratum have six."""
        rows = [(title(r["hyperlinkcategory"]), title(r["tabletitle"]), clean(r["displaycode"]), [clean(r.get(f"tablecol{n}")) for n in range(1, 4)])
                for r in self.sheet("TreatmentTableHyperLinks_Data")]
        lines = []
        for category, name, kind, cells in rows:
            if category == "TCS-EFS":
                kind = KINDS.get(kind.lower(), kind)
                cells = [title(c) if kind == "Table Header" else c for c in cells if c]
                lines.append({"sNo": len(lines) + 1, "displayType": "Table", "displayCode": kind, "tableTitle": name,
                              **{f"tableCol{n}": c for n, c in enumerate(cells, 1)}})
        others = [c for c, *_ in rows if c != "TCS-EFS"]
        self.report.append(f"{self.code}_TREATMENT_POPUPS: {len(rows)} rows in the template, {len(lines)} written; {len(others)} rows of the survival "
                           f"tables per stratum ({', '.join(sorted(set(others)))}) not written: no such pop-up in ARIA")
        self.write("TREATMENT_POPUPS", {"popupsData": [{"hyperLinkCategory": "TCS", "renderStyle": "Table", "tableTitle": lines[0]["tableTitle"], "RenderDetails": lines}]})

    def resources(self):
        """What each stratum needs, from the guideline's table (copied below the codes in the sheet), not from the team's codes."""
        rows = [[clean(v) for v in r] for r in self.book["StrataResourceCodes_Data"].iter_rows(values_only=True)]
        top = next(i for i, r in enumerate(rows) if r[0] == "Strata")
        head = [h.strip("* ") for h in rows[top]]
        needs = {}
        for r in rows[top + 1:]:
            if re.fullmatch("[A-Z]", r[0]):
                needs[r[0]] = {h for h, v in zip(head[1:], r[1:]) if v == "Y"}
        for name in filter(None, head[1:]):
            if name not in RESOURCES:
                self.report.append(f"{self.code}_DISEASE_STRATA_RESOURCE_MAP: '{name}' (strata {', '.join(s for s in needs if name in needs[s])}) has no equal in RESOURCE_MASTER, not written")
        codes = {s: ",".join(i for n, i in RESOURCES.items() if n in needs[s]) for s in needs}
        out, number = [], 0
        for backbone in self.disease["subtypes"]:
            table = []
            for stratum in backbone["strata"]:
                table.append({"strataCode": stratum, "stratum": f"Stratum {stratum}", "resourceList": codes[stratum]})
            shown = [i for i in RESOURCES.values() if any(i in t["resourceList"].split(",") for t in table)]
            table.append({"strataCode": "SD", "stratum": "Stratum Order", "resourceList": ",".join(shown)})
            for t in table:
                number += 1
                t["sNo"] = number
            out.append({"diseaseSubCode": backbone["code"], "stratumTable": table})
        for r in rows[1:top]:
            backbone, _, stratum, given = r[:4]
            backbone = backbone.replace(f"{self.code}-", "")
            if not stratum:
                continue
            strata = next(b["strata"] for b in self.disease["subtypes"] if b["code"] == backbone)
            wanted = codes[stratum] if stratum in strata else "no row, the guideline has no such plans"
            if set(re.findall(r"\w+", given)) != set(re.findall(r"[A-Z]+\d+", wanted)) or stratum not in strata:
                self.report.append(f"{self.code}_DISEASE_STRATA_RESOURCE_MAP: {backbone} {stratum}: template '{given}', guideline '{wanted}'")
        self.write("DISEASE_STRATA_RESOURCE_MAP", {"headerTitle": "Stratum-Resource Definition", "diseaseSubCodes": out})

    def write(self, name, body):
        document = f"{self.code}_{name}"
        content = {"_id": document, "_rev": "1", "type": "ref-data", f"{document.lower()}_val": [{**self.disease["head"], **body}]}
        text = json.dumps(content, ensure_ascii=False, indent=1) + "\n"
        (ROOT / "content" / self.code / f"{document}.json").write_text(text, encoding="utf-8")

    def build(self):
        self.preevaluations()
        self.radiotherapy()
        self.surgery()
        self.popups()
        self.resources()
        unused = [c["find"] for n, c in enumerate(self.corrections) if n not in self.used]
        if unused:
            raise SystemExit("Corrections that found nothing:\n" + "\n".join(unused))
        print("\n".join(self.report + [f"{len(self.corrections)} corrections applied"]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("code")
    parser.add_argument("--template", required=True)
    options = parser.parse_args()
    Template(options.code, options.template).build()
