#!/usr/bin/env python3
"""Two things that must be said in words with a change: were the instructions reviewed, and what does it change for readers?

Rules R9 and R10. Used by "work.py save", and by GitHub on every pull request:
    python3 tools/instructions.py --base origin/main
The pairs are in .github/instructions-map.json. Standard library only.
"""
import argparse
import json
import re
import sys
from pathlib import Path

from work import Stop, glob_re, run

MAP = ".github/instructions-map.json"
TRAILER = "Instructions-reviewed"
EFFECT = "Effect"


def load_rules(root):
    file = Path(root) / MAP
    return json.loads(file.read_text(encoding="utf-8"))["rules"] if file.exists() else []


def content_globs(root):
    file = Path(root) / ".github" / "rules.json"
    return json.loads(file.read_text(encoding="utf-8")).get("content", []) if file.exists() else []


def to_review(files, rules):
    """The documents to look at: {document: [files that made it necessary]}, without those already updated."""
    found = {}
    for path in files:
        for rule in rules:
            if any(re.fullmatch(glob_re(glob), path) for glob in rule["changed"]):
                for document in rule["review"]:
                    found.setdefault(document, []).append(path)
    return {document: paths for document, paths in found.items() if document not in files}


def explained(text):
    """A reason, not just 'ok' or 'none'."""
    return len(re.findall(r"\w+", text or "")) >= 4


def listing(open_items):
    return "\n".join(f"  {document}   (because of {', '.join(paths[:3])}{' and others' if len(paths) > 3 else ''})"
                     for document, paths in sorted(open_items.items()))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--base", default="origin/main")
    ap.add_argument("--root", default=str(Path(__file__).resolve().parent.parent))
    args = ap.parse_args()

    def git(*command):
        p = run(["git", *command], cwd=args.root)
        if p.returncode:
            raise Stop(p.stderr.strip())
        return p.stdout

    try:
        files = [f for f in git("diff", "--name-only", "--no-renames", "-z", f"{args.base}...HEAD").split("\0") if f]
        open_items = to_review(files, load_rules(args.root))
        messages = git("log", "--no-merges", "--format=%B", f"{args.base}..HEAD")
    except Stop as stop:
        print(f"The instructions could not be checked: {stop}")
        return 1
    said = lambda trailer: [r for r in re.findall(rf"^{trailer}: (.+)$", messages, re.M) if explained(r)]
    failed = False
    if not open_items:
        print("Instructions: every document that this change could affect was updated, or none is affected.")
    elif said(TRAILER):
        print("Instructions reviewed. Not every document was changed, with this explanation:\n  " + "\n  ".join(said(TRAILER)))
    else:
        failed = True
        print("FAILED: these instructions may no longer be right, and nobody has said that they were reviewed:\n"
              + listing(open_items)
              + '\n\nRead them, update what has changed, and save again:\n'
                '  python3 tools/work.py save "what you changed" --instructions "what you updated, or why nothing needs changing"')
    content = [f for f in files if any(re.fullmatch(glob_re(g), f) for g in content_globs(args.root))]
    if content and said(EFFECT):
        print("What this changes for readers:\n  " + "\n  ".join(said(EFFECT)))
    elif content:
        failed = True
        print("FAILED: content changed, but nobody has said what a reader or patient would now be told differently:\n  "
              + "\n  ".join(content[:10])
              + '\n\nSave again and say it (also when the answer is that nothing changes for them, and why):\n'
                '  python3 tools/work.py save "what you changed" --effect "what changes, for whom, and why"')
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
