"""Read a guideline in Word as if every tracked change were accepted, in the order of the page.

python-docx leaves out inserted text and does not know moved text, so a Word file that still holds tracked changes must be read here.
"""
import re

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
GONE = (W + "del", W + "moveFrom", W + "pPrChange", W + "rPrChange", W + "tcPrChange", W + "trPrChange")
RAISED = str.maketrans("0123456789-+", "⁰¹²³⁴⁵⁶⁷⁸⁹⁻⁺")


def text_of(node, raise_numbers=False):
    """The text of a paragraph or cell. raise_numbers: Word's superscript digits become ² ³ ⁶, so that 10⁶ is not read as 106."""
    out = []

    def walk(x, raised):
        if x.tag in GONE:
            return
        if x.tag == W + "r":
            align = x.find(W + "rPr/" + W + "vertAlign")
            raised = align is not None and align.get(W + "val") == "superscript"
        if x.tag == W + "t":
            words = x.text or ""
            out.append(words.translate(RAISED) if raise_numbers and raised and re.fullmatch(r"\s*[-–+]?\d+\s*", words) else words)
        elif x.tag in (W + "br", W + "cr"):
            out.append("\n")
        elif x.tag == W + "tab":
            out.append(" ")
        elif x.tag == W + "noBreakHyphen":
            out.append("-")
        for child in x:
            walk(child, raised)

    walk(node, False)
    return re.sub(r"[ \t\u00a0\u202f\u200b\ufeff]+", " ", "".join(out)).strip()


def for_reading(text):
    """Without the codes of the reference program; units and powers as people write them."""
    code = r"\{[^{}]*(?:#\s?\d+|\d{4}|Organization)[^{}]*\}"
    text = re.sub(rf"{code}(?:\s*,?\s*{code})*(?:\s*,(?=\s+[A-Z]|\s*$))?", "", text)
    text = re.sub(r"(?<=[a-z][.,])[⁰¹²³⁴⁵⁶⁷⁸⁹][⁰¹²³⁴⁵⁶⁷⁸⁹,]*(?=\s|$)", "", text)  # a raised number after the end of a sentence is a reference, not a power
    text = re.sub(r"\s+([.,;])(?=\s|$)", r"\1", text)
    text = re.sub(r"\bmm3\b", "mm³", re.sub(r"\bcm2\b", "cm²", re.sub(r"\bmm2\b", "mm²", re.sub(r"\bm2\b", "m²", text))))
    text = re.sub(r"\b(\d+) x 106(?=\b|/)", r"\1 × 10⁶", text)
    text = re.sub(r"\b1 x 10[-⁻]7\b", "1 × 10⁻⁷", text).replace("10-7 M", "10⁻⁷ M").replace("× 10-3 mm", "× 10⁻³ mm")
    return re.sub(r" {2,}", " ", text).strip()


def cells_of(row, raise_numbers=False):
    """Each cell once, in order. Lines of a cell are kept."""
    seen, out = [], []
    for cell in row.cells:
        if any(cell._tc is s for s in seen):
            continue
        seen.append(cell._tc)
        out.append("\n".join(filter(None, (text_of(p, raise_numbers) for p in cell._tc.iter(W + "p")))))
    return out


def blocks(path, raise_numbers=False, headings=None, lists=()):
    """[{kind: heading|text|list|table, level, text, rows}] from the first page to the last.
    headings: {name of a style: level} and lists: names of styles, for a guideline that has styles of its own instead of Word's."""
    import docx

    document = docx.Document(str(path))
    tables, names = iter(document.tables), {s.style_id: s.name for s in document.styles}
    number = 0
    for node in document.element.body:
        if node.tag == W + "tbl":
            number += 1
            yield {"kind": "table", "number": number, "rows": [cells_of(r, raise_numbers) for r in next(tables).rows]}
        elif node.tag == W + "p":
            text = text_of(node, raise_numbers)
            if not text:
                continue
            style = node.find(W + "pPr/" + W + "pStyle")
            style = names.get(style.get(W + "val"), "") if style is not None else ""
            heading = re.match(r"heading (\d)", style, re.I)
            level = (headings or {}).get(style) or (int(heading.group(1)) if heading else None)
            listed = node.find(W + "pPr/" + W + "numPr")
            if level:
                yield {"kind": "heading", "level": level, "text": text}
            elif listed is not None or "List" in style or style in lists:
                depth = listed.find(W + "ilvl") if listed is not None else None
                yield {"kind": "list", "level": int(depth.get(W + "val")) + 1 if depth is not None else 1, "text": text}
            else:
                yield {"kind": "text", "text": text}
