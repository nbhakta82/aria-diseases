"""The questions for experts as one page of text, for people who prefer a form to fill in on paper or as a PDF.

    python3 pipeline/questions_page.py --out QUESTIONS.md

Same questions and numbers as on the website (src/host/review-form.json). The page can be made into a fillable PDF.
"""
import argparse
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def page(form, site):
    items = form["items"]
    out = ["# Acute lymphoblastic leukemia in the ARIA Guide: questions for you", "",
           f"We built the web pages for acute lymphoblastic leukemia from the guideline and compared them with your course list. {len(items)} points need a decision by somebody who knows both.", "",
           f"You can also answer on the website, with a link from each question to the page it is about: {site}/#/review", "",
           "## How to answer", "",
           "Type the letter of your choice in the box under a question, and a few words if you like. If a question is unclear, write \"explain\". Leave out what you cannot answer. Save the file and send it back.", "",
           "## Which questions matter most", "",
           "Please start with these. They change what a child would get, or when: " + ", ".join(str(i["number"]) for i in items if i["matters"]) + ".", "",
           "## Words", ""] + [f"- **{w['term']}:** {w['meaning']}" for w in form["words"]] + ["", "## The questions", ""]
    for i in items:
        out += [f"### {i['number']}. {i['title']}", "", f"**Now:** {i['now']}", "", f"**Question:** {i['ask']}", ""]
        for n, o in enumerate(i["options"]):
            mark = " (we suggest this)" if n == i["recommended"] else ""
            out.append(f"- **{'ABCDEF'[n]}. {o['text']}**{mark}: {o['changes']}" + (f" {o['note']}." if o.get("note") else ""))
        out += [f"- **{'ABCDEF'[len(i['options'])]}. Something else:** please say what.", "", f"**Why we ask or suggest this:** {i['why']}", "", f"**Example:** {i['example']}", ""]
    out += ["## For information, nothing to answer", ""] + [f"- {x['text']}" for x in form["information"]]
    text = re.sub(r"(\d+) cGy", lambda m: f"{int(m.group(1)) / 100:g} Gy", "\n".join(out) + "\n")
    return re.sub(r"≥ ?", "at least ", re.sub(r"≤ ?", "at most ", re.sub(r"< ?(?=\d)", "under ", text)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", required=True)
    parser.add_argument("--site", default="https://nbhakta82.github.io/aria-diseases")
    options = parser.parse_args()
    form = json.loads((ROOT / "src/host/review-form.json").read_text(encoding="utf-8"))
    Path(options.out).write_text(page(form, options.site), encoding="utf-8")
    print(f"{len(form['items'])} questions written to {options.out}")
