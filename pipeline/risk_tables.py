"""Step 1b. Take the numbered tables of the risk section of a guideline (Word), with their notes and PDF pages.

    python3 pipeline/risk_tables.py ALL --word GUIDELINE.docx --pdf GUIDELINE.pdf

Which tables: sources/<CODE>/risk-plan.json. Writes content/<CODE>/<CODE>_RISK.json.
"""
import argparse
import json
import re
from pathlib import Path

from amg_tables import W, clean, pattern_of, squash, text_of

ROOT = Path(__file__).resolve().parent.parent


def plain(text):
    text = clean(re.sub(r"\{[^{}]*#\d+[^{}]*\}", "", text).replace("\n", " "))  # without EndNote codes
    return re.sub(r"x 10(9|6)\b", r"x 10^\1^", text)  # Word's superscripts are lost in plain text: 109 would be read as a number


def words_of(node):
    """The text of a paragraph with Word's symbol characters, which plain text loses: "<50k/" + mu + "L"."""
    text = text_of(node)
    symbols = [n.get(W + "char", "")[-2:].lower() for n in node.iter(W + "sym")]
    return text if not symbols else re.sub(r"(\d+k?)/L\b", "\\1/µL", text) if "6d" in symbols else text


def read(path):
    import docx

    document = docx.Document(str(path))
    tables, found, caption, notes = iter(document.tables), {}, None, None
    for node in document.element.body.iterchildren():
        if node.tag == W + "p":
            line = plain(words_of(node))
            head = re.match(r"^Table (\d+)\.\s*(.+)", line)
            if head and not re.search(r"\s\d+$", line):
                caption, notes = (int(head.group(1)), head.group(2)), None
            elif notes is not None and line:
                if re.match(r"^(Abbreviation|[*†‡§^#¶&~]|\d+\.\d|Table)", line) or notes:
                    if re.match(r"^(\d+\.\d|\d+\. |Figure|[A-Z][a-z]+ [A-Z].{0,40}$)", line):
                        notes = None
                    else:
                        notes.append(line)
                else:
                    notes = None
        elif node.tag == W + "tbl":
            table = next(tables)
            if caption:
                rows = [[plain(c.text) for c in r.cells] for r in table.rows]
                notes = []
                found[caption[0]] = {"number": caption[0], "title": caption[1], "rows": rows, "notes": notes,
                                     "lines": [["\n".join(plain(p.text) for p in c.paragraphs if p.text.strip()) for c in r.cells] for r in table.rows]}
                caption = None
    return found


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("code")
    parser.add_argument("--word", required=True)
    parser.add_argument("--pdf", required=True)
    options = parser.parse_args()
    import fitz

    pages = [squash(p.get_text()) for p in fitz.open(options.pdf)]
    plan = json.loads((ROOT / "sources" / options.code / "risk-plan.json").read_text(encoding="utf-8"))
    found, cells, missing = read(options.word), 0, []
    for section in plan["sections"]:
        section["tables"] = []
        for wanted in section.pop("use"):
            table = found[wanted["number"]]
            page = wanted["page"]
            near = pages[page - 1] + pages[page]
            head = wanted.get("headRows", 1)
            if wanted.get("turn"):  # one scenario in each column: a row is easier to read
                table["rows"] = [list(r) for r in zip(*table["rows"])]
            if wanted.get("lists"):  # cells that hold a list keep their lines
                table["rows"] = table["lines"]
            top = table["rows"][:head]
            columns = [" ".join(dict.fromkeys(r[i] for r in top if r[i])) for i in range(len(top[0]))] if top else []
            columns = wanted.get("columns") or columns
            rows = [r for r in table["rows"][head:] if any(r)]
            for value in {v for r in table["rows"] for v in r if v}:
                cells += 1
                if not all(pattern_of(word).search(near) for word in value.split() if squash(word)):
                    missing.append((table["number"], value[:90]))
            if wanted.get("condition"):
                cells += 1
                if not all(pattern_of(w).search(near) for w in wanted["condition"].split() if squash(w)):
                    missing.append((table["number"], wanted["condition"]))
            section["tables"].append({"number": table["number"], "title": table["title"], **({"condition": wanted["condition"]} if wanted.get("condition") else {}), "page": page, **({"bands": True} if wanted.get("bands") else {}), "columns": columns, "rows": rows, "notes": table["notes"]})
        near = pages[section["page"] - 1] + pages[section["page"]] if section.get("page") else ""
        for line in section.get("important", []) + section.get("text", []) + [i for b in section.get("lists", []) for i in b["items"]]:
            cells += 1
            lost = [w for w in line.split() if squash(w) and not pattern_of(w).search(near)]
            if lost:
                missing.append((section["id"], line[:60], lost))
    path = ROOT / "content" / options.code / f"{options.code}_RISK.json"
    path.write_text(json.dumps(plan, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{sum(len(s['tables']) for s in plan['sections'])} tables, {cells} different cells, {len(missing)} not found on their PDF page", missing[:12])


if __name__ == "__main__":
    main()
