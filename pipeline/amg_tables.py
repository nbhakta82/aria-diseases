"""Step 1. Read the regimen tables of an ARIA guideline (Word) and keep every line, with its page in the published PDF.

    python3 pipeline/amg_tables.py ALL --word "Section 12.docx" --pdf "ARIA Guide ALL AMG.pdf"

Writes sources/<CODE>/amg-tables.json. Nothing is interpreted here: the next step does that, and its tests
compare every line with this file.
"""
import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
FIRST = ("risk", "stratum")


def text_of(node):
    out = []
    for part in node.iter():
        if part.tag == W + "t":
            out.append(part.text or "")
        elif part.tag in (W + "br", W + "cr"):
            out.append("\n")
        elif part.tag == W + "tab":
            out.append(" ")
    return "".join(out)


def clean(text):
    return re.sub(r"[ \t\u00a0\u202f]+", " ", text).strip()


def cell_text(cell):
    lines = "\n".join(text_of(p) for p in cell._tc.iter(W + "p")).split("\n")
    return "\n".join(clean(line) for line in lines).strip("\n")


def unique_cells(row):
    """Merged cells are repeated by python-docx: keep each once, with its column."""
    seen = set()
    for column, cell in enumerate(row.cells):
        if id(cell._tc) not in seen:
            seen.add(id(cell._tc))
            yield column, cell


def read_word(path):
    import docx

    document = docx.Document(str(path))
    tables = iter(document.tables)
    heading, page_mark, rows, notes, timing = None, "", [], {}, {}
    for node in document.element.body.iterchildren():
        if node.tag == W + "p":
            line = clean(text_of(node))
            found = re.match(r"^(\d+\.\d+(?:\.\d+)?)\s*(.*)", line)
            if found:
                page_mark = (re.search(r"Page (\d+) of (\d+)", line) or [""])[0]
                title = re.sub(r"\s*,?\s*(continued)?\s*Page \d+ of \d+\s*$", "", found.group(2)).strip(" ,")
                heading = (found.group(1), title)
            elif line and heading and line not in notes.setdefault(heading[0], []):
                notes[heading[0]].append(line)
        elif node.tag == W + "tbl":
            table = next(tables)
            header = [clean(c.text.replace("\n", " ")) for c in table.rows[0].cells]
            first = header[0].lower()
            whole = first == "induction"  # a table of one regimen has no column for the risk group
            if first not in FIRST and not whole:
                content = [cell_text(c) for r in table.rows for _, c in unique_cells(r)]
                if heading and any("– Day" in c for c in content):
                    timing[heading[0]] = [c for c in content if c]
                continue
            if len(set(header)) < 3 or not any(re.search(r"\d ?(mg|IU|mcg)/(m2|kg)", c.text) for r in table.rows[1:] for c in r.cells):
                continue  # a table about strata or risk groups, not a regimen
            for row in table.rows[1:]:
                cells = list(unique_cells(row))
                titles = [clean(c.text.replace("\n", " ")) for _, c in unique_cells(table.rows[0])]
                if len(titles) != len(cells):
                    sys.exit(f"{heading[0]}: a row has {len(cells)} cells under {len(titles)} headings. Look at the table in Word.")
                # By order, not by position: merged cells can shift the columns of a row against its headings
                cells = [(title, cell_text(c)) for title, (_, c) in zip(titles, cells)]
                label = "All" if whole else clean(cells[0][1].replace("\n", " "))
                if label:
                    rows.append({"section": heading[0], "title": heading[1], "pageMark": page_mark, "row": label,
                                 "phases": [{"phase": h, "text": t} for h, t in (cells if whole else cells[1:])]})
    return rows, notes, timing


def squash(text):
    """Letters, digits and comparison signs only."""
    return re.sub(r"[^a-z0-9<>≥≤%]+", "", text.lower().replace("ﬁ", "fi").replace("ﬂ", "fl"))


def pattern_of(text):
    """The PDF's fonts draw "ti", "tt" and "ft" as one sign, which is read as any letter or as nothing. Allow for that, for nothing else."""
    pieces = re.split(r"(ti|tt|ft)", squash(text))
    return re.compile("".join(f"(?:{x}|[a-z%]?)" if i % 2 else re.escape(x) for i, x in enumerate(pieces)))


NUMBER = re.compile(r"\d+(?:\.\d+)?(?:[-,]\d+(?:\.\d+)?)*")


def numbers_of(text):
    """Every number with its decimals, and every range and list of days: "1.5" is not "15", "1-28" is not "1, 28"."""
    text = re.sub(r"(\d)\s*[-–]\s*(\d)", r"\1-\2", text)
    return NUMBER.findall(re.sub(r"(\d)\s*,\s*(\d)", r"\1,\2", text))


def compare_numbers(rows, pdf_path):
    """The numbers of each phase, in order, against the cell of the PDF. Returns the phases that no cell matches exactly."""
    import fitz

    pdf, kept, open_points = fitz.open(str(pdf_path)), {}, []

    def cells(n):
        if n not in kept:
            kept[n] = [c or "" for t in pdf[n - 1].find_tables().tables for line in t.extract() for c in line] if 0 < n <= len(pdf) else []
        return kept[n]

    for row in rows:
        here, after = cells(row["page"]), cells(row["page"] + 1)
        found = [numbers_of(c) for c in here + after] + [numbers_of(a + "\n" + b) for a in here for b in after]
        for phase in row["phases"]:
            wanted = numbers_of(phase["text"])
            if wanted and wanted not in found:
                open_points.append(f"{row['section']} {row['row']}, {phase['phase'].strip()[:30]}, page {row['page']}")
    return open_points


def add_pages(rows, pdf_path):
    """Find every phase as a cell of a table on its page of the PDF. Returns the phases whose text is not the same there."""
    import fitz

    pdf = fitz.open(str(pdf_path))
    plain = [squash(page.get_text()) for page in pdf]
    differences, cells = [], {}

    def cells_of(number):
        if number not in cells and 0 < number <= len(pdf):
            cells[number] = [squash(c) for t in pdf[number - 1].find_tables().tables for line in t.extract() for c in line if c]
        return cells.get(number, [])

    for row in rows:
        head, mark = squash(row["section"] + row["title"])[:45], squash(row["pageMark"])
        found = [n for n, text in enumerate(plain, 1) if head in text and mark and mark in text and "abbreviaonslist" not in text]
        texts = [p for p in row["phases"] if len(squash(p["text"])) > 3]

        def score(n):
            near = cells_of(n) + cells_of(n + 1)
            return sum(any(pattern_of(p["text"]).search(cell) for cell in near) for p in texts)

        row["page"] = max(found, key=lambda n: (score(n), -n)) if found else None
        if not found:
            differences.append((row["section"], row["row"], "page not found", None, row["pageMark"], ""))
            continue
        near = cells_of(row["page"]) + cells_of(row["page"] + 1)
        for p in texts:
            if any(pattern_of(p["text"]).search(cell) for cell in near):
                continue
            missing = [line for line in p["text"].split("\n")
                       if squash(line) and not any(pattern_of(line).search(cell) for cell in near + ["".join(near)])]
            differences.append((row["section"], row["row"], p["phase"], row["page"], missing, ""))
    return differences


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("code")
    parser.add_argument("--word", required=True)
    parser.add_argument("--pdf", required=True)
    parser.add_argument("--version", default="")
    options = parser.parse_args()
    rows, notes, timing = read_word(options.word)
    if not rows:
        sys.exit("No regimen table found in this Word file. Are the treatment tables in a file of their own? The first cell of a regimen table must be Risk, Stratum or Induction.")
    differences = add_pages(rows, options.pdf)
    settled = ROOT / "sources" / options.code / "number-differences.json"
    settled = json.loads(settled.read_text(encoding="utf-8"))["settled"] if settled.exists() else {}
    unsettled = [x for x in compare_numbers(rows, options.pdf) if x not in settled]
    target = ROOT / "sources" / options.code / "amg-tables.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps({
        "guideline": options.version, # no file names: they can hold initials of staff
       
        "rows": rows, "notes": notes, "timing": timing}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{len(rows)} regimens, {sum(len(r['phases']) for r in rows)} phases -> {target.relative_to(ROOT)}")
    print(f"Word and PDF: {len(differences)} phases are not the same text")
    for section, row, phase, page, missing, _ in differences:
        print(f"  PDF page {page}, {section} {row}, {phase[:30]}: {missing or 'same lines, other order or a cell over two pages'}")

    print(f"Every number, decimal and range the same in Word and PDF, except {len(settled)} settled by reading; {len(unsettled)} open")
    if unsettled:
        sys.exit("Look these up in the PDF, then record them with the reason in number-differences.json:\n  " + "\n  ".join(unsettled))


if __name__ == "__main__":
    main()
