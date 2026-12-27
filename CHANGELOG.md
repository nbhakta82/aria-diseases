# Changes

## Not yet released

**Look** (nothing changes for patients): the test site is in St. Jude Sans, ARIA's own font, on the approval of the ARIA director, with ARIA's rule for the words in the decision trees. Heading spacing, accordions, plan tabs, course buttons, side menus, the header and the surgery and radiotherapy pages have ARIA's sizes; on a tablet the pages use the full width; on a phone the header is arranged as ARIA's. The Open Sans stand-in is removed.

**Recommendations change for patients** (the content expert's answers of 25 December 2026; each place where the pages now differ from guideline 1.4 says so on the page):

- Infants with T-cell ALL: high risk only. Six BFM non-high risk plans are marked "not to be used" and left the tree.
- BFM stratum E, high risk T-cell ALL, CNS 1 or 2: cranial radiotherapy only with a presenting white cell count of 100,000/µL or more.
- Standard risk B-cell ALL with Down syndrome, stratum E: no intrathecal methotrexate on day 29 of maintenance.
- Infants: mercaptopurine 0.8 mg/kg where 0.83 stood; cytarabine 2.5 mg/kg, calcium folinate and dexamethasone before blinatumomab are now calculated.
- Favorable high risk: maintenance starts on day 64 of delayed intensification.
- Notes on radiotherapy listed twice, on nelarabine, on counts after Protocol III and on intrathecal methotrexate with and without radiotherapy.
- Plans that are not to be used show no doses, days or calendar.
- Questions form: 29 answered; 2 new ones open (30, radiotherapy listed twice; 31, intrathecal methotrexate without radiotherapy in BFM stratum E).
- Every new disease is compared with ARIA page by page before approval: [docs/COMPARE-WITH-ARIA.md](docs/COMPARE-WITH-ARIA.md). A check asks for the written record. Nothing changes on the pages.
- Adding the next disease is repeatable: what to ask for, a first look at the files (`pipeline/intake.py`), every lesson so far ([docs/LESSONS.md](docs/LESSONS.md)), and checks that run for every disease, not only leukemia. Nothing changes on the pages.

## 0.1.1, December 2026

Nothing changes for patients: plans, branches and doses are unchanged. Still not reviewed, not for clinical use.

- Decision trees drawn as ARIA draws its own: lines, boxes, colors, legend, and "TCS" explains the survival groups. Each tree is also an SVG file in `content/ALL/trees/`.
- Pages matched to the ARIA house style seen in production: dark side panel, step chips, windows, calculator, "View details" on its own step, "Beta" label, floating Feedback button.
- Fixed: Table View stayed open after going to a plan; a mistyped address could give a blank page.

## 0.1.0, December 2026

First version: acute lymphoblastic leukemia from guideline version 1.4. Not reviewed, not for clinical use.
