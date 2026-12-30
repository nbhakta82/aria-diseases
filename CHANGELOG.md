# Changes

## Not yet released

**Who may add a disease** (the director's decision, 29 December 2026; nothing changes on the pages): a publisher he trusts may start a new disease and put it live without his yes. Rule R7 now lets through one file, the doses of made-up test children (`sources/<CODE>/answer-key.csv`), so that no override is needed for it. The other fixed rules and the checks apply as before. GitHub and the publishing tool no longer ask him to approve a trusted publisher's work: only trusted publishers are named as code owners.

**What the second trial disease taught, made general** (no plan of leukemia is different). Guidelines that give treatments as sentences; ages with "≤" and ">"; doses by weight or surface; dose bands twice daily; tables whose first line spans them, and band tables without a title; better trees, risk tables, print and phone; a browser check for every disease after leukemia. New checks for every disease: "the guideline gives no ..." needs a search of the whole guideline; the calendar says how many times a day; a strict age limit leaves its boundary out; a later course needs a child old enough to have had the earlier ones; a stated rounding rule is applied; the survival cut-offs stand with the tree; a shortened label never turns a finding round; dose bands, course links, cycle lengths and the dose in words. On leukemia's pages: the cut-offs stand under each tree, the calendar says how often in a day, a tree scrolls on a tablet, drug rows are blocks on a tablet, and a child under 5 years of over 40 kg or 130 cm is questioned as a typing error.

**Ready for a second disease** (no clinical content changes for leukemia: no plan is different). Guidelines with one table for each kind of cycle, dose bands, doses by age, alternative regimens, one button for each cycle, Word files with tracked changes, a question form for each disease. New checks for every disease: kinds of page, age limits, stated numbers of doses, radiotherapy of alternative regimens, raw marks. On leukemia's pages, an age typed outside a limit of the plan is now asked about also in later courses, and superscripts inside bold text show as superscripts.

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
