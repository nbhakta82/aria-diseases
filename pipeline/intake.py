"""Step 0. Look at the files a person handed over, before anything is built. Writes nothing.

    python3 pipeline/intake.py --pdf "Guideline.pdf" --word "Guideline.docx" "Section 12.docx"

Says what is there, what still has to be asked for, and which parts of the pipeline will need work for this disease.
Ends with an error while something has to be asked for.
"""
import argparse
import re
import sys
from pathlib import Path

from amg_tables import W, cell_text, pattern_of, read_word, squash, text_of
from interpret import interpret, read_drug

DOSE = re.compile(r"\d ?(mg|mcg|IU|units?|g)(/| per )(m2|m²|kg)", re.I)
# A line that begins like a drug with its dose: "Vinblastine 6 mg/m2 Days 1, 15"
DRUG_LINE = re.compile(r"^([A-Za-z][A-Za-z-]{1,})\W{0,4}\s(?:\([^)]*\)\s)?\d[\d.,-]*\s?(?:mg|mcg|IU|units?|g)(?:/| per )(?:m2|m²|kg)", re.I)


def look_at_pdf(path):
    import fitz

    pdf = fitz.open(str(path))
    text = [page.get_text() for page in pdf]
    return {"pages": len(pdf), "letters": sum(len(t.strip()) for t in text), "plain": squash(" ".join(text))}


def look_at_word(path, pdf_plain):
    """What one Word file holds: regimen tables the pipeline can read, other tables with doses, and whether it is the PDF's text."""
    import docx

    found = {"name": Path(path).name, "regimens": 0, "strata": 0, "doseTables": 0, "headings": [], "lines": [], "stops": [], "samples": 0, "inPdf": 0, "problem": "", "cycleTables": 0, "changes": 0}
    document = docx.Document(str(path))
    found["changes"] = sum(1 for x in document.element.body.iter(W + "ins", W + "del"))
    for table in document.tables:
        head = [re.sub(r"\W", "", c.text).lower() for c in table.rows[0].cells]
        found["cycleTables"] += head[:1] in (["drug"], ["medication"]) and {"route", "dose", "day"} <= set(head)
        lines = [line for row in table.rows for cell in row.cells for line in cell_text(cell).split("\n")]
        if any(DOSE.search(line) for line in lines):
            found["doseTables"] += 1
            found["headings"].append(" ".join(c.text for c in table.rows[0].cells)[:60].replace("\n", " "))
            found["lines"] += lines
    try:
        rows = read_word(path)[0]
    except SystemExit as stop:
        found["problem"], rows = str(stop), []
    if rows:
        found["regimens"] = len(rows)
        found["strata"] = sum(bool(re.search(r"Stratum [A-E]", r["title"])) for r in rows)
        phases = [p["text"] for r in rows for p in r["phases"]]
        found["lines"] = [line for text in phases for line in text.split("\n")]
        for text in phases:  # the same reader as the build's, so that it stops here and not later
            try:
                interpret(text)
            except SystemExit as stop:
                found["stops"].append(str(stop))
    long = [text_of(p) for p in document.element.body.iter(W + "p")]
    long = [t for t in long if len(squash(t)) > 80]
    sample = long[:: max(1, len(long) // 100)]
    found["samples"] = len(sample)
    found["inPdf"] = sum(bool(pattern_of(t).search(pdf_plain)) for t in sample)
    return found


def judge(pdf, words):
    """-> (what to ask for, what is there, what needs work). Plain sentences: they are passed on to the person."""
    ask, there, work = [], [], []
    if pdf is None:
        ask.append("The published guideline as a PDF.")
    elif pdf["letters"] < 200 * pdf["pages"]:
        ask.append("A PDF with real text: this one looks scanned (pictures of pages), so numbers cannot be compared.")
    else:
        there.append(f"Published PDF, {pdf['pages']} pages.")
    if not words:
        ask.append("Every Word file the PDF was made from, above all the one with the treatment tables.")
        return ask, there, work
    for w in words:
        share = f", {w['inPdf']} of {w['samples']} sampled paragraphs found in the PDF" if pdf and w["samples"] else ""
        there.append(f"{w['name']}: {w['regimens']} regimen rows the pipeline can read, {w['doseTables']} tables with doses{share}.")
        if w.get("changes"):
            work.append(f"{w['name']} still holds {w['changes']} tracked changes that nobody accepted. Ask the lead whether it is final. The scripts of pipeline/word_text.py read it as if all were accepted; python-docx alone loses the inserted words.")
        if pdf and pdf["letters"] >= 200 * pdf["pages"] and w["samples"] >= 10 and w["inPdf"] < 0.6 * w["samples"]:
            ask.append(f"The Word file that matches the published PDF: of {w['samples']} sentences from {w['name']}, only {w['inPdf']} are in the PDF. Is it an earlier draft?")
    if not any(w["doseTables"] for w in words):
        ask.append("The Word file with the treatment tables: none of these files has a table with doses. It is often a file of its own.")
    elif any(w.get("cycleTables") for w in words):
        work.append(f"The treatment tables are laid out with one table for each kind of cycle ({sum(w.get('cycleTables', 0) for w in words)} of them). Read them with pipeline/cycle_tables.py and build with pipeline/cycle_build.py; write sources/<CODE>/layout.json, regimens.json and guide-plan.json for the disease (docs/ADD-A-DISEASE.md).")
    elif not any(w["regimens"] for w in words):
        headings = sorted({h for w in words for h in w["headings"]})[:8]
        work.append("THE PIPELINE CANNOT READ THESE TREATMENT TABLES YET, so there is no draft without new code: they are laid out differently and pipeline/amg_tables.py finds no regimen table. First cells of the tables with doses: " + " | ".join(headings))
    for w in words:
        if w["problem"]:
            work.append(f"{w['name']}: a table needs a look in Word ({w['problem']})")
    regimens = sum(w["regimens"] for w in words)
    if regimens and sum(w["strata"] for w in words) < regimens:
        work.append("The tables are not all titled by stratum, as leukemia's are: pipeline/plan_list.py and section_of in pipeline/plans.py need this disease's own rules.")
    # Where no regimen table is read at all, every table with doses is looked at, to name the drugs
    lines = [line for w in words if w["regimens"] or not regimens for line in w["lines"]]
    drugs = {}
    for line in lines:
        found = DRUG_LINE.match(line.strip())
        if found and found.group(1).lower() not in ("max", "maximum", "dose", "total", "or", "to", "of", "at", "by") and not read_drug(line.strip()):
            drugs.setdefault(found.group(1).lower(), line.strip()[:70])
    if drugs:
        work.append(f"Drugs, or ways of writing them, that pipeline/interpret.py does not know: {', '.join(sorted(drugs))}. Add them there and in codes.py; a new drug needs its code from the ARIA team. There may be more: only drugs written on one line with their dose are seen.")
    stops = sorted({s.split("\n")[0][:160] for w in words for s in w["stops"]})
    if stops:
        work.append(f"The build would stop at {len(stops)} places, for example: " + " | ".join(stops[:3]))
    work.append("Always written anew for a disease: disease.json, plans.json, risk-plan.json, the questions, the clinical tests and the two readings (docs/ADD-A-DISEASE.md).")
    return ask, there, work


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--pdf")
    parser.add_argument("--word", nargs="*", default=[])
    options = parser.parse_args()
    ask, unusable = [], []
    for path, kind in [(options.pdf, ".pdf"), *((w, ".docx") for w in options.word)]:
        if not path:
            continue
        if not Path(path).is_file():
            unusable.append(f"A file that can be opened: {path} is not there.")
        elif Path(path).suffix.lower() != kind:
            unusable.append(f"The right kind of file: {Path(path).name} is not a {kind}. --pdf takes the published PDF, --word takes Word files saved as .docx.")
    if unusable:
        print("Ask for:\n  - " + "\n  - ".join(unusable))
        return 1
    pdf = look_at_pdf(options.pdf) if options.pdf else None
    words = [look_at_word(path, pdf["plain"] if pdf else "") for path in options.word]
    ask, there, work = judge(pdf, words)
    for title, lines in (("Ask for", ask), ("There", there), ("Will need work for this disease", work)):
        if lines:
            print(f"{title}:\n  - " + "\n  - ".join(lines))
    print("Nothing was written. Read the files yourself too: this check sees layout, not content.")
    return 1 if ask else 0


if __name__ == "__main__":
    sys.exit(main())
