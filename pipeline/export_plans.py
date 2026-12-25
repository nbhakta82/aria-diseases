"""Step 2b. Take from the team's workbook only what the guideline does not have: plan codes, decision branches, survival group
(TCS) and course IDs. The result is public and is reviewed like other content; the workbook stays with the team.

    python3 pipeline/export_plans.py ALL --workbook "ALL_ARIA_Guide_Combined.xlsx"
"""
import argparse
import json
from pathlib import Path

import workbook

ROOT = Path(__file__).resolve().parent.parent


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("code")
    parser.add_argument("--workbook", required=True)
    options = parser.parse_args()
    book = workbook.read(options.workbook)
    groups = {}
    for (tab, risk, plan, _), tcs in book["tcs"].items():
        groups[(tab, risk, plan)] = tcs
    branches = []
    for branch in book["branches"]:
        tcs = groups.get((branch["tab"], branch["risk"], branch["plan"]), "")
        branches.append({**{k: v for k, v in branch.items() if k != "tab"}, "tcs": tcs})
    courses = {plan: [{"id": i, "name": n} for i, n in listed] for plan, listed in book["plans"].items()}
    lengths = {i: c["length"] for i, c in book["cycles"].items() if c["length"]}
    out = {"from": Path(options.workbook).name, "branches": branches, "courses": courses, "defined": sorted(book["cycles"]), "lengths": lengths}
    target = ROOT / "sources" / options.code / "plans.json"
    target.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{len(branches)} branches, {len(courses)} plans -> {target.relative_to(ROOT)}; without TCS: {sum(not b['tcs'] for b in branches)}")


if __name__ == "__main__":
    main()
