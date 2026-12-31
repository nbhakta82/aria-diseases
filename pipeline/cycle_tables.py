"""Step 1 for a guideline with one table for each kind of cycle (Drug | Route | Dose | Day | Notes).

    python3 pipeline/cycle_tables.py <CODE> --word GUIDELINE.docx --pdf GUIDELINE.pdf --version "..."

Reads the regimens, the tables of dose bands and the tables that say which patient gets which plan. Nothing is interpreted.
Every cell is looked up in the PDF, each number with its decimals. What differs stands in the output under "differences":
ask the lead which file wins, and write it in the record.
Which chapters: sources/<CODE>/layout.json. Writes sources/<CODE>/amg-tables.json.
"""
import argparse
import json
import re
import sys
from pathlib import Path

from amg_tables import numbers_of, pattern_of, squash
from word_text import blocks, for_reading

ROOT = Path(__file__).resolve().parent.parent
HEAD = ("drug", "medication")
PLAIN = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹⁻", "0123456789-")
NOTE = re.compile(r"^([*†‡§¶#ǂ]|\|\||Note\b)")


def title_of(regimen, before, pattern, fallback=False):
    """The line above the table that names it. pattern: layout.json "tableTitle", a regular expression for such a line.
    fallback: layout.json "titleFromHeading": a regimen whose table has no title line of its own is named by its heading."""
    named = [line for line in before if re.search(pattern, line) and len(line) < 130 and not line.endswith(".")]
    if not named and fallback:
        return regimen["name"]
    if not named:
        sys.exit(f"{regimen['name']}: a table without a title. The lines above it: {before}")
    return named[-1]


def spans_of(path):
    """How many columns each cell of each table spans: {table number: [[span, ...] for each row]}. word_text keeps a merged cell once."""
    import docx

    out = {}
    for n, table in enumerate(docx.Document(str(path)).tables, 1):
        rows = []
        for row in table.rows:
            seen, spans = [], []
            for cell in row.cells:
                if any(cell._tc is x for x in seen):
                    spans[seen.index(next(x for x in seen if x is cell._tc))] += 1
                    continue
                seen.append(cell._tc)
                spans.append(1)
            rows.append(spans)
        out[n] = rows
    return out


def expand(row, spans):
    """A merged cell stands in its first column; the columns it covers are empty."""
    if len(row) != len(spans):
        return row
    return [x for cell, span in zip(row, spans) for x in [cell] + [""] * (span - 1)]


def read(path, layout):
    regimens, bands, assign, others, reductions = [], [], [], [], []
    approach_line = None
    chapter = regimen = table = caption = drug = band_line = None
    pending = []
    spans = spans_of(path) if layout.get("spanned") else {}
    for b in blocks(path, True, layout.get("headings"), layout.get("lists", ())):
        if b["kind"] == "heading":
            caption = None
            if b["level"] == 1:
                chapter = next((k for k in ("regimens", "bands") if b["text"].startswith(layout[k])), None)
                table = None
            elif b["level"] == 2 and chapter == "regimens":
                regimen, table, pending = {"name": b["text"], "intro": [], "tables": []}, None, []
                regimens.append(regimen)
            elif b["level"] == 2 and chapter == "bands":
                drug = b["text"]
            continue
        if b["kind"] != "table":
            text = b["text"]
            found = re.match(r"^Table (\d+)[.:] (.+)", text)
            if found and not re.search(r"\s\d+$", text):
                caption = [int(found.group(1)), found.group(2), 0]
            if chapter == "bands":
                band_line = text
                if re.match(layout.get("approachLine", r"^$a"), text):
                    approach_line = text
            if chapter == "regimens" and regimen is not None:
                if re.match(layout.get("notNotes", r"^(References?:|Abbreviations:)"), text):
                    continue
                if table is not None and (NOTE.match(text) or (table["notes"] and re.match(r"^[a-z]", text))):
                    if re.match(r"^[a-z]", text):
                        table["notes"][-1] += " " + for_reading(text)  # one note over two lines
                    else:
                        table["notes"].append(for_reading(text))
                else:
                    pending.append(for_reading(text))
            elif caption and assign and assign[-1]["table"] == caption[0] and (NOTE.match(text)):
                assign[-1]["notes"].append(for_reading(text))
            continue
        rows = [expand(r, s) for r, s in zip(b["rows"], spans[b["number"]])] if spans else b["rows"]
        first = re.sub(r"\W", "", rows[0][0]).lower()
        if chapter == "regimens" and first in HEAD:
            width = len(rows[0])
            if width not in (5, 6) or (width == 6 and not layout.get("weekColumn")) or any(len(r) != width for r in rows):
                sys.exit(f"{regimen['name']}: a row without {width if width == 6 and layout.get('weekColumn') else 5} cells. Look at the table in Word.")
            names = ("drug", "route", "dose", "day", "week", "notes") if width == 6 else ("drug", "route", "dose", "day", "notes")
            table = {"title": title_of(regimen, pending, layout.get("tableTitle", r"."), layout.get("titleFromHeading")), "before": pending, "rows": [dict(zip(names, map(for_reading, r))) for r in rows[1:]], "notes": [], "raw": rows}
            regimen["tables"].append(table)
            pending = []
        elif chapter == "bands" and layout.get("approachLine") and first == "medication":
            reductions.append({"approach": approach_line, "title": band_line, "head": [for_reading(c) for c in rows[0]], "rows": [[for_reading(c) for c in r] for r in rows[1:]], "raw": rows})
        elif chapter == "bands" and layout.get("bandLine"):
            found = re.search(layout["bandLine"], band_line or "")
            if found and re.match(r"^BSA", rows[0][0]):
                bands.append({"drug": found.group("drug"), "amount": float(found.group("amount")), "rows": [[for_reading(c) for c in r] for r in rows[1:]], "raw": rows, "heading": band_line.translate(PLAIN)})
        elif chapter == "bands":
            title = re.match(r"^(\w+)[*]?,? ([\d.]+) (mg)/m[2²](?:/dose)?$", rows[0][0])
            named = layout.get("bandTitles", {}).get(drug)  # a table without a title: its drug and dose are in layout.json
            if named and rows[0] in (["BSA", "Dose"], ["BSA band", "Dose"]):
                bands.append({**named, "rows": [[for_reading(c) for c in r] for r in rows[1:]], "raw": rows, "heading": drug})
                continue
            if not title or rows[1] not in (["BSA", "Dose"], ["BSA band", "Dose"]):
                sys.exit(f"Dose bands of {drug}: another layout, {rows[0]}")
            bands.append({"drug": title.group(1), "amount": float(title.group(2)), "rows": [[for_reading(c) for c in r] for r in rows[2:]], "raw": rows})
        elif caption and str(caption[0]) in layout.get("others", []):
            others.append({"table": caption[0], "title": caption[1], "rows": [[for_reading(c) for c in r] for r in rows], "raw": rows})
        elif caption and caption[0] in layout["assign"] and re.match(layout.get("patientHead", r"^age"), first):
            part = next((a for a in assign if a["table"] == caption[0]), None)
            if not part:
                group = layout["assign"][caption[0]]
                group = group if isinstance(group, dict) else {"stratum": group}
                part = {"table": caption[0], "title": for_reading(caption[1]), **group, "rows": [], "notes": [], "raw": []}
                assign.append(part)
            head = None
            for r in rows:
                if re.match(layout.get("patientHead", r"^age"), r[0], re.I):
                    head = [re.sub(r"/\s+", "/", re.sub(r"[*†‡§ǂ¶#]", "", h)).strip() for h in r]
                    continue
                if len(r) != len(head):
                    sys.exit(f"Table {caption[0]}: a row of {len(r)} cells under {len(head)} headings")
                part["rows"].append(dict(zip(head, ("\n".join(map(for_reading, c.split("\n"))) if layout.get("treatmentInWords") else for_reading(c.replace("\n", " ")) for c in r))))
            part["raw"] += rows
    return regimens, bands, assign, others, reductions


def nums(text):
    """numbers_of, with a list of days or weeks kept whole however many numbers it has (a list of three was cut in two)."""
    return numbers_of(re.sub(r"(\d)\s*,\s*(?=\d)", r"\1,", text))


def look_up(pdf, pages, raw, titles, start):
    """The page of a table, found by its own title, and the cells that are not there or have other numbers. Tables that repeat look alike: their titles do not."""
    wanted = [c for r in raw for c in r if squash(c)]
    marks = [squash(t) for t in titles if t]
    n = next((i for i in range(start, len(pages) + 1) if all(pattern_of(m).search(pages[i - 1]) for m in marks)), None)
    if n is None:
        sys.exit(f"Not found in the PDF from page {start} on: {titles}")
    missing = []
    cells = pdf[n] + pdf.get(n + 1, [])
    joined = squash("".join(cells))
    numbers = [nums(c) for c in cells]
    everything = [x for c in numbers for x in c]
    on_page = nums(" ".join(cells))  # a list of days that wraps over two lines of the PDF is whole here
    for w in dict.fromkeys(wanted):
        plain = w.translate(PLAIN)
        there = any(pattern_of(plain).search(squash(c)) for c in cells)
        lines = all(pattern_of(line).search(joined) for line in plain.split("\n") if squash(line))
        exact = nums(plain) in numbers or all(x in everything or x in on_page for x in nums(plain))
        if not (there or lines) or not exact:
            missing.append(w)
    return n, missing


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("code")
    parser.add_argument("--word", required=True)
    parser.add_argument("--pdf", required=True)
    parser.add_argument("--version", default="")
    options = parser.parse_args()
    import fitz

    layout = json.loads((ROOT / "sources" / options.code / "layout.json").read_text(encoding="utf-8"))
    layout["assign"] = {int(k): v for k, v in layout["assign"].items()}
    regimens, bands, assign, others, reductions = read(options.word, layout)
    document = fitz.open(options.pdf)
    # lineNumbers: a draft with numbers of lines in the margin (x < 45): the text of a page is read to the right of them
    page_text = (lambda q: q.get_text(clip=fitz.Rect(45, 0, q.rect.width, q.rect.height))) if layout.get("lineNumbers") else (lambda q: q.get_text())
    # textFallback: a PDF whose tables have no ruling is not read as tables: the lines of the page stand in for the cells
    pdf = {i: [(c or "").translate(PLAIN) for t in p.find_tables().tables for line in t.extract() for c in line] + ([x for x in page_text(p).translate(PLAIN).split("\n") if x.strip()] if layout.get("textFallback") else []) for i, p in enumerate(document, 1)}
    lines_of = {i: [[squash(c or "") for c in line] for t in p.find_tables().tables for line in t.extract()] for i, p in enumerate(document, 1) if any(squash(f"Table {k}.") in squash(q.get_text()) for k in layout["assign"] for q in document.pages(max(0, i - 2), i))}
    differences, cells = [], 0
    everything = [("Table %s" % a["table"], a) for a in assign] + [(r["name"], t) for r in regimens for t in r["tables"]] + [("Dose bands " + b["drug"], b) for b in bands]
    everything[len(assign):len(assign)] = [(f"Table {o['table']}", o) for o in others]
    everything += [("Dose reductions " + (x["title"] or ""), x) for x in reductions]
    pages, at = [squash(page_text(p).translate(PLAIN)) for p in document], layout["firstPage"]
    for name, t in everything:
        raw = t.pop("raw")
        cells += len({c for r in raw for c in r})
        if "head" in t:  # a table of reduced doses: from the page where the dose chapter starts, named by its approach and its own line
            at = layout.get("reductionsFrom", at)
        titles = [x.translate(PLAIN) for x in (t["approach"], t["title"]) if x] if "head" in t else ([t["title"]] if t in others else [f"Table {t['table']}. {t['title']}"] if "table" in t else [t["title"]] if "drug" not in t else [t.pop("heading", raw[0][0].translate(PLAIN))])
        if t in others:  # its title can be named earlier in the text: from the page in layout.json on
            at = layout["others"][str(t["table"])]
        t["page"], missing = look_up(pdf, pages, raw, titles, at)
        at = t["page"]
        if "table" in t and t not in others:  # a table of patients can run on to the next page: which page has this row?
            for row in t["rows"]:
                want = [squash(c) for c in row.values() if len(squash(c)) > 1]
                fit = {p: max((sum(any(w == c for c in line) for w in want) for line in lines_of.get(p, [])), default=0) for p in range(at, at + 3)}
                row_page = max(fit, key=lambda p: (fit[p], -p))
                t.setdefault("rowPages", []).append(row_page if row_page >= (t["rowPages"][-1] if t.get("rowPages") else at) else t["rowPages"][-1])
        differences += [{"where": name, "page": t["page"], "word": for_reading(m)} for m in missing]
    for r in regimens:
        if layout.get("regimenStrata"):
            r["strata"] = list(next((letters for pattern, letters in layout["regimenStrata"] if re.match(pattern, r["name"])), ""))
        else:
            r["strata"] = [] if layout.get("treatmentInWords") else re.findall(r"\b([A-E])\b", r["tables"][0]["before"][0])
        r["page"] = r["tables"][0]["page"]
    target = ROOT / "sources" / options.code / "amg-tables.json"
    target.write_text(json.dumps({"guideline": options.version, "regimens": regimens, "bands": bands, **({"reductions": reductions} if reductions else {}), "assign": assign, **({"others": others} if others else {}), "differences": differences}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{len(regimens)} regimens with {sum(len(r['tables']) for r in regimens)} tables, {len(bands)} tables of dose bands, {sum(len(a['rows']) for a in assign)} rows of patients")
    print(f"{cells} different cells looked up in the PDF, {len(differences)} not the same there")
    for d in differences:
        print("  page", d["page"], d["where"], "|", d["word"][:150])


if __name__ == "__main__":
    main()
