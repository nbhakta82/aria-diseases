"""Backs every "the guideline gives no ..." on the pages with a search of the whole guideline, appendices included.

    python3 pipeline/absences.py <CODE> --pdf "Guideline.pdf" --word "Guideline.docx" ["Treatment tables.docx"]

Writes sources/<CODE>/absences.json: for each statement the pages show or make up (scripts/guards.mjs lists them), the words
searched for and every line of the guideline that came up. Correct a statement that a line answers. For every other line,
write in "why" why it does not answer it. Add search words in "terms", or other names of the regimen in "about", and run
again. The content check fails on a statement without this search, and on a line without "why". The guideline files stay
where they are: only the lines found are saved.
"""
import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOPICS = {t["name"]: [re.compile(p, re.I) for p in t["find"]] for t in json.loads((ROOT / "scripts" / "absence-topics.json").read_text(encoding="utf-8"))}
plain = lambda t: re.sub(r"\s*([/-])\s*", r"\1", " ".join(t.lower().split()))
squash = lambda t: re.sub(r"\W", "", t.lower())


def search(blocks, about, terms, topics):
    """Every line with one of the search words, and every line of a topic near a name the statement is about.
    blocks: [{"where", "text", "near"}]; "near" holds the headings above the line and the sentences beside it."""
    patterns = [p for t in topics for p in TOPICS[t]]
    found, seen = [], []
    for b in blocks:
        text = plain(b["text"])
        near = plain(f"{b.get('near', '')} {b['text']}")
        if not (any(plain(t) in text for t in terms) or any(plain(a) in near for a in about) and any(p.search(b["text"]) for p in patterns)):
            continue
        key = squash(b["text"])
        if any(key in x for x in seen):  # the same line in the Word file and in the PDF
            continue
        seen.append(key)
        found.append({"where": b["where"], "text": " ".join(b["text"].split())[:400], "why": ""})
    return found


def sentences(text):
    return [s for s in re.split(r"(?<=[.!?])\s+(?=[A-Z0-9*†‡§¶#(])", " ".join(text.split())) if s]


def read_pdf(path):
    import fitz

    document = fitz.open(str(path))
    out = []
    for n, page in enumerate(document, 1):
        lines = sentences(page.get_text())
        out += [{"where": f"page {n}", "text": s, "near": " ".join(lines[max(0, k - 1) : k + 2])} for k, s in enumerate(lines)]
    return out, len(document)


def read_word(path, layout):
    """Paragraphs, table rows and footnotes, each with the headings above it and the title of its table."""
    from zipfile import ZipFile
    from xml.etree import ElementTree

    from word_text import W, blocks, for_reading, text_of

    out, headings, before, name = [], {}, "", Path(path).name
    for b in blocks(path, True, layout.get("headings"), layout.get("lists", ())):
        if b["kind"] == "heading":
            headings = {level: t for level, t in headings.items() if level < b["level"]}
            headings[b["level"]] = b["text"]
        above = " / ".join(headings[k] for k in sorted(headings))
        if b["kind"] == "table":
            rows = [" | ".join(for_reading(c.replace("\n", " ")) for c in r) for r in b["rows"]]
            # Sentence by sentence, so that the line that is shown is the one that was found; the names may stand elsewhere in the row
            out += [{"where": f"{name}, table {b['number']}", "text": s, "near": f"{above} {before} {rows[0]} {r}"} for r in rows for s in sentences(r)]
        else:
            out += [{"where": f"{name}, {above or 'start'}", "text": s, "near": above} for s in sentences(for_reading(b["text"]))]
            before = b["text"]
    with ZipFile(path) as z:
        if "word/footnotes.xml" in z.namelist():
            for p in ElementTree.fromstring(z.read("word/footnotes.xml")).iter(W + "p"):
                out += [{"where": f"{name}, footnote", "text": s, "near": ""} for s in sentences(text_of(p))]
    return out


def record_of(statements, old, blocks, guideline):
    """The new record: what a person wrote ("terms", more names in "about", "why" beside a line) stays."""
    earlier = {e["says"]: e for e in old.get("statements", [])}
    out = []
    for s in statements:
        e = earlier.get(s["says"], {})
        about = sorted(set(s["about"]) | set(e.get("about", [])))
        terms = e.get("terms", [])
        why = {h["text"]: h["why"] for h in e.get("hits", [])}
        entry = {"says": s["says"], "about": about, "terms": terms, "hits": []}
        if terms or (s["topics"] and about):
            entry["searched"] = {"about": about, "terms": terms, "topics": s["topics"], "version": guideline["version"]}
            entry["hits"] = [{**h, "why": why.get(h["text"], "")} for h in search(blocks, about, terms, s["topics"])]
        out.append(entry)
    return {"comment": "Every statement of the pages on what the guideline does not say, with the search of the whole guideline behind it (pipeline/absences.py). 'why': why a line found does not answer the statement.",
            "guideline": guideline, "statements": out}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("code")
    parser.add_argument("--pdf", required=True)
    parser.add_argument("--word", required=True, nargs="+")
    parser.add_argument("--root", default=str(ROOT), help=argparse.SUPPRESS)
    options = parser.parse_args(argv)
    root = Path(options.root)
    listed = subprocess.run(["node", str(ROOT / "scripts" / "absences.mjs"), options.code], cwd=root, capture_output=True, text=True, encoding="utf-8")
    if listed.returncode:
        sys.exit(listed.stderr or "Could not list the statements (scripts/absences.mjs)")
    statements = json.loads(listed.stdout)
    layout_path = root / "sources" / options.code / "layout.json"
    layout = json.loads(layout_path.read_text(encoding="utf-8")) if layout_path.exists() else {}
    pdf, pages = read_pdf(options.pdf)
    word = [b for path in options.word for b in read_word(path, layout)]
    disease = json.loads((root / "content" / options.code / "disease.json").read_text(encoding="utf-8"))
    guideline = {"version": disease["guideline"]["version"], "files": {Path(p).name: hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in [options.pdf, *options.word]},
                 "pdfPages": pages, "wordBlocks": len(word)}
    path = root / "sources" / options.code / "absences.json"
    old = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    record = record_of(statements, old, word + pdf, guideline)
    path.write_text(json.dumps(record, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    hits = [h for e in record["statements"] for h in e["hits"]]
    print(f"{len(record['statements'])} statements searched in {pages} pages of the PDF and {len(word)} lines of Word: {len(hits)} lines found, {sum(not h['why'] for h in hits)} not yet answered")
    bare = [e["says"] for e in record["statements"] if "searched" not in e]
    if bare:
        print("Write search words (terms) for:", *bare, sep="\n  ")


if __name__ == "__main__":
    main()
